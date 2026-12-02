"""0.27.2: órdenes exactas sin IA («pon el tempo a 100», «quita la pista d3»).
Ejecuta: python3 -m unittest tests.test_exact_commands"""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import router  # noqa: E402

S = {"bpm": 120, "tracks": [{"id": "d1", "name": "Bombo"}, {"id": "d2", "name": "Bajo", "lock": {"all": True}},
                                  {"id": "d4", "name": "Piano", "lock": {"all": False, "notes": True}}]}


class ExactTest(unittest.TestCase):
    def test_tempo_es_en(self):
        for t in ("pon el tempo a 100", "Pon el bpm a 100", "set tempo to 100", "tempo 100", "cambia el tempo a 100 bpm", "pon a 100 bpm"):
            r = router.exact_command(t, S)
            self.assertIsNotNone(r, t)
            self.assertEqual(r[0]["cambios"]["bpm"], 100)
            self.assertEqual((r[1], r[3]), (1.0, "set-tempo"))

    def test_tempo_out_of_range_or_creative_goes_on(self):
        for t in ("pon el tempo a 400", "hazlo más lento", "pon un tempo más tranquilo y un bajo funky", "cambia el tempo a 100 y añade un bajo"):
            self.assertIsNone(router.exact_command(t, S), t)

    def test_tempo_locked(self):
        r = router.exact_command("pon el tempo a 100", dict(S, bpm_lock=True))
        self.assertNotIn("cambios", r[0])

    def test_delete_track(self):
        r = router.exact_command("quita la pista d1", S)
        self.assertEqual(r[0]["cambios"]["eliminar"], ["d1"])
        self.assertEqual(router.exact_command("remove d1", S)[0]["cambios"]["eliminar"], ["d1"])
        self.assertNotIn("cambios", router.exact_command("quita d2", S)[0])      # bloqueada
        self.assertNotIn("cambios", router.exact_command("quita d4", S)[0])      # bloqueo de una parte
        self.assertNotIn("cambios", router.exact_command("quita d9", S)[0])      # no existe
        self.assertIsNone(router.exact_command("quita el bombo y pon un hi-hat", S))


if __name__ == "__main__":
    unittest.main()
