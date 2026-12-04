import os
import struct
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import filetype  # noqa: E402


def wav(ch=1, rate=44100, bits=16):
    fmt = struct.pack("<HHIIHH", 1, ch, rate, rate * ch * bits // 8, ch * bits // 8, bits)
    body = b"WAVE" + b"fmt " + struct.pack("<I", 16) + fmt + b"data" + struct.pack("<I", 4) + b"\0\0\0\0"
    return b"RIFF" + struct.pack("<I", len(body)) + body


class FileTypeTest(unittest.TestCase):
    def test_good_wav(self):
        self.assertEqual(filetype.check_audio("a.wav", wav()), "wav")

    def test_wav_with_impossible_header(self):
        for bad in (wav(ch=0), wav(ch=99), wav(rate=5), wav(bits=7)):
            with self.assertRaises(filetype.FileTypeError):
                filetype.check_audio("a.wav", bad)

    def test_spoofed_extension_and_executables(self):
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_audio("a.wav", b"MZ\x90\x00" + b"\0" * 100)
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_audio("a.mp3", wav())
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_audio("a.exe", wav())

    def test_zip_names(self):
        filetype.check_zip_names(["kick.wav", "inst/snare.ogg", "x.sfz"])
        for n in ("../x.wav", "/etc/passwd", "C:/x.wav", "a/run.sh", "setup.EXE"):
            with self.assertRaises(filetype.FileTypeError):
                filetype.check_zip_names([n])

    def test_security_panel_counts_checked_and_rejected_files(self):
        import guard
        before = guard.STATS.public()["counts"]
        filetype.check_audio("a.wav", wav())
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_audio("a.wav", b"MZ" + b"\0" * 60)
        after = guard.STATS.public()["counts"]
        self.assertEqual(after["files_checked"] - before["files_checked"], 2)
        self.assertEqual(after["blocked_file"] - before["blocked_file"], 1)

    def test_midi_and_images(self):
        filetype.check_midi(b"MThd\x00\x00\x00\x06\x00\x01\x00\x01\x01\xe0")
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_midi(b"MThd\x00\x00\x00\x01")
        self.assertEqual(filetype.check_image("a.png", b"\x89PNG\r\n\x1a\n" + b"0" * 8), "png")
        with self.assertRaises(filetype.FileTypeError):
            filetype.check_image("a.jpg", b"\x89PNG\r\n\x1a\n")


try:
    from hypothesis import given, settings, strategies as st
except ImportError:  # optional dev dependency (installed in CI)
    st = None

if st:
    class FuzzFileType(unittest.TestCase):
        @settings(max_examples=200, deadline=None)
        @given(st.binary(max_size=3000), st.sampled_from([".wav", ".aif", ".flac", ".ogg", ".mp3", ".png"]))
        def test_only_raises_file_type_error(self, data, ext):
            for fn in (lambda: filetype.check_audio("x" + ext, data), lambda: filetype.check_image("x" + ext, data), lambda: filetype.check_midi(data)):
                try:
                    fn()
                except filetype.FileTypeError:
                    pass

        @settings(max_examples=200, deadline=None)
        @given(st.binary(min_size=12, max_size=200))
        def test_headered_garbage_never_crashes(self, tail):
            for head, ext in ((b"RIFF\0\0\0\0WAVE", ".wav"), (b"FORM\0\0\0\0AIFF", ".aif"), (b"fLaC", ".flac"), (b"OggS", ".ogg"), (b"ID3", ".mp3")):
                try:
                    filetype.check_audio("x" + ext, head + tail)
                except filetype.FileTypeError:
                    pass


if __name__ == "__main__":
    unittest.main()
