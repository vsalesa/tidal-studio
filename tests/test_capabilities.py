"""0.29: capacidades híbridas (bajo, ritmo, armonía): local primero, la IA solo rellena huecos.
Ejecuta: python3 -m unittest tests.test_capabilities"""
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import capabilities as C  # noqa: E402


class DetectTest(unittest.TestCase):
    def test_simple_requests(self):
        for text, cap, genre in [("hazme un bajo de salsa en re menor", "bass", "salsa"), ("add a house chord progression in C major", "harmony", "house"),
                                 ("pon un ritmo de reggaetón", "rhythm", "reggaeton"), ("make a lo-fi beat", "rhythm", "lofi")]:
            r = C.detect(text)
            self.assertEqual((r["cap"], r["genre"]), (cap, genre), text)

    def test_key_parsing(self):
        self.assertEqual(C.detect("hazme un bajo de salsa en re menor")["key"], {"tonic": 2, "mode": "minor"})
        self.assertEqual(C.detect("add a funk bass in F# minor")["key"], {"tonic": 6, "mode": "minor"})

    def test_not_for_us(self):
        for text in ["explícame el bajo de salsa", "hazme un bajo y acordes de jazz", "hazme un bajo", "un ritmo de salsa", "what is a house beat?",
                     "hazme un bajo de salsa " + "muy largo " * 20, "make a beat in a genre nobody knows"]:
            self.assertIsNone(C.detect(text), text)

    def test_creative_flag(self):
        self.assertTrue(C.detect("hazme un bajo de funk más interesante")["creative"])
        self.assertFalse(C.detect("hazme un bajo de funk")["creative"])


class BuildTest(unittest.TestCase):
    def build(self, text, sess=None, fill=None, lang="es"):
        return C.build(C.detect(text), sess if sess is not None else {"tracks": []}, lang, fill)

    def test_complete_is_free_and_valid_tidal_shape(self):
        for g in C.genres():
            for cap, noun in (("bass", "bajo"), ("rhythm", "ritmo"), ("harmony", "acordes")):
                r = self.build(f"hazme un {noun} de {g}")
                self.assertEqual(r[4]["status"], "complete", (g, cap))
                self.assertEqual(r[4]["tokens_used"], 0)
                for p in r[0]["cambios"]["pistas"]:
                    self.assertRegex(p["id"], r"^d\d+$")
                    self.assertEqual(p["codigo"].count('"') % 2, 0)
                    self.assertNotRegex(p["codigo"], r"^\s*d\d")

    def test_bass_notes_in_range_and_follow_key(self):
        r = self.build("hazme un bajo de salsa en re menor")[0]["cambios"]["pistas"][0]["codigo"]
        notes = [int(x) for x in re.search(r'n "([^"]+)"', r).group(1).split() if x != "~"]
        self.assertTrue(all(-48 <= n <= -12 for n in notes))

    def test_empty_song_sets_genre_tempo_only_then(self):
        self.assertEqual(self.build("pon un ritmo de salsa")[0]["cambios"]["bpm"], 96)
        self.assertNotIn("bpm", self.build("pon un ritmo de salsa", {"tracks": [{"id": "d1", "kind": "bajo"}]})[0]["cambios"])

    def test_reuses_unlocked_same_kind_and_skips_locked(self):
        s = {"tracks": [{"id": "d3", "kind": "bajo"}, {"id": "d4", "kind": "bajo", "lock": {"all": True}}]}
        self.assertEqual(self.build("hazme un bajo de house", s)[0]["cambios"]["pistas"][0]["id"], "d3")
        s = {"tracks": [{"id": "d1", "kind": "bajo", "lock": {"notes": True}}]}
        self.assertEqual(self.build("hazme un bajo de house", s)[0]["cambios"]["pistas"][0]["id"], "d2")

    def test_blocked_when_no_free_tracks(self):
        s = {"max_tracks": 12, "tracks": [{"id": f"d{i}", "kind": "melodia"} for i in range(1, 13)]}
        r = self.build("hazme un bajo de house", s)
        self.assertEqual(r[4]["status"], "blocked")
        self.assertNotIn("cambios", r[0])

    def test_hybrid_fills_only_asked_slots_in_range(self):
        r = self.build("hazme un bajo de funk más interesante", fill=lambda p: ('{"slot-1": 3, "slot-2": 99, "extra": 1}', 40, 10))
        t = r[4]
        self.assertEqual((t["llm"], t["tokens_used"], t["filled"], t["unresolved"]), (True, 50, ["slot-1"], ["slot-2"]))
        self.assertEqual(t["slots"], {"slot-1": 3, "slot-2": 7})    # lo fuera de rango se descarta: queda el valor por defecto

    def test_hybrid_survives_model_failure(self):
        def boom(p):
            raise RuntimeError("timeout")
        r = self.build("hazme un bajo de funk más interesante", fill=boom)
        self.assertFalse(r[4]["llm"])
        self.assertEqual(r[4]["status"], "partial-defaults")
        self.assertIn("cambios", r[0])

    def test_parse_fill_rejects_garbage(self):
        self.assertEqual(C.parse_fill("nada"), {})
        self.assertEqual(C.parse_fill('{"slot-1": 2.5, "slot-2": true}'), {})
        self.assertEqual(C.parse_fill('texto {"slot-1": -3, "slot-2": 12} fin'), {"slot-1": -3, "slot-2": 12})

    def test_stats_counts(self):
        before = C.stats()["handled"]
        self.build("hazme un bajo de house")
        self.assertEqual(C.stats()["handled"], before + 1)


if __name__ == "__main__":
    unittest.main()
