"""Importar una canción larga entera (0.28.1): antes solo se convertían 4-16 compases. Ejecuta: python3 -m unittest discover tests"""
import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import songimport  # noqa: E402


def varlen(v):
    out = [v & 0x7F]
    v >>= 7
    while v:
        out.insert(0, (v & 0x7F) | 0x80)
        v >>= 7
    return bytes(out)


def long_midi(bars, ppq=480):
    ev = b""
    for b in range(bars):
        for k in range(4):
            n = 60 + (b % 12)
            ev += varlen(0) + bytes([0x90, n, 90]) + varlen(ppq) + bytes([0x80, n, 0])
    ev += varlen(0) + b"\xff\x2f\x00"
    return b"MThd" + struct.pack(">IHHH", 6, 1, 1, ppq) + b"MTrk" + struct.pack(">I", len(ev)) + ev


class FullSongTest(unittest.TestCase):
    def test_default_is_the_whole_song(self):
        r = songimport.analyse(long_midi(64), "en")
        self.assertEqual(r["summary"]["window"]["bars"], 64)
        self.assertEqual(r["summary"]["window"]["start"], 1)

    def test_no_cap_on_long_songs(self):
        r = songimport.analyse(long_midi(400), "en")
        self.assertEqual(r["summary"]["window"]["bars"], 400)

    def test_whole_song_from_a_later_bar_goes_to_the_end(self):
        r = songimport.analyse(long_midi(64), "en", 10, 0)
        self.assertEqual((r["summary"]["window"]["start"], r["summary"]["window"]["bars"]), (10, 55))

    def test_a_piece_is_still_possible(self):
        r = songimport.analyse(long_midi(64), "en", 1, 4)
        self.assertEqual(r["summary"]["window"]["bars"], 4)

    def test_whole_song(self):
        r = songimport.analyse(long_midi(64), "en", None, 0)
        w = r["summary"]["window"]
        self.assertEqual((w["start"], w["bars"]), (1, 64))
        code = r["tracks"][0]["codigo"]
        self.assertGreaterEqual(code.count("*4"), 64)  # los 64 compases están en el patrón

    def test_more_than_sixteen_bars(self):
        r = songimport.analyse(long_midi(64), "en", 1, 40)
        self.assertEqual(r["summary"]["window"]["bars"], 40)



class NoStyleTest(unittest.TestCase):
    def test_generate_without_style_keeps_the_whole_midi(self):
        import midigen
        for st in ("none", "midi"):
            r = midigen.generate(long_midi(40), st, (), 1, "en")
            self.assertEqual(r["generated"]["style"], "none")
            self.assertEqual(r["summary"]["window"]["bars"], 40)
            self.assertTrue(all(t["origen"] == "midi" for t in r["tracks"]))

    def test_default_style_is_none(self):
        import midigen
        self.assertEqual(midigen.generate(long_midi(8))["generated"]["style"], "none")


if __name__ == "__main__":
    unittest.main()
