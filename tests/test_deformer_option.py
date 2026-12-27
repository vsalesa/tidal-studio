"""DeFormer como motor de separación opcional (apagado por defecto). Ejecuta: python3 -m unittest discover tests"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import audioimport  # noqa: E402


class DeformerOptionTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.saved = (audioimport.TOOLS, audioimport.DEFORMER_DIR, audioimport.DEFORMER_MARKER, audioimport.MODELS, audioimport.MARKER)
        audioimport.TOOLS = self.tmp
        audioimport.MODELS = os.path.join(self.tmp, "models")
        audioimport.DEFORMER_DIR = os.path.join(audioimport.MODELS, "deformer")
        audioimport.DEFORMER_MARKER = os.path.join(self.tmp, "deformer-ready")
        audioimport.MARKER = os.path.join(self.tmp, "ready-v2")

    def tearDown(self):
        (audioimport.TOOLS, audioimport.DEFORMER_DIR, audioimport.DEFORMER_MARKER, audioimport.MODELS,
         audioimport.MARKER) = self.saved

    def test_off_by_default(self):
        st = audioimport.deformer_status(True)
        self.assertFalse(st["installed"])
        self.assertEqual(st["license"], "CC-BY-NC-4.0")
        self.assertEqual(len(st["stems"]), 12)
        self.assertIsNone(audioimport.deformer_ckpt())

    def test_install_needs_license_acceptance(self):
        with self.assertRaises(ValueError):
            audioimport.install_deformer("s", accepted=False)

    def test_install_needs_base_tools(self):
        with self.assertRaises(ValueError):
            audioimport.install_deformer("s", accepted=True)

    def test_unknown_model_rejected(self):
        with self.assertRaises(ValueError):
            audioimport.install_deformer("xl", accepted=True)

    def test_installed_when_marker_and_weights_exist(self):
        os.makedirs(audioimport.DEFORMER_DIR)
        open(os.path.join(audioimport.DEFORMER_DIR, "deformer_s.pt"), "wb").close()
        open(audioimport.DEFORMER_MARKER, "w").write("s")
        self.assertTrue(audioimport.deformer_status(True)["installed"])
        self.assertTrue(audioimport.deformer_ckpt().endswith("deformer_s.pt"))
        audioimport.remove_deformer()
        self.assertFalse(audioimport.deformer_status(True)["installed"])

    def test_marker_without_weights_is_not_installed(self):
        open(audioimport.DEFORMER_MARKER, "w").write("m")
        self.assertFalse(audioimport.deformer_status(True)["installed"])

    def test_job_refused_without_install(self):
        os.makedirs(os.path.join(self.tmp, "venv", "bin"), exist_ok=True)
        open(audioimport.tools_python(), "w").close()
        open(audioimport.MARKER, "w").close()
        with self.assertRaises(ValueError):
            audioimport.start_job("a.wav", b"x", "deformer")

    def test_job_stems_prefers_the_twelve_deformer_files(self):
        d = os.path.join(self.tmp, "stemsdir")
        os.makedirs(d)
        for n in ("drums.wav", "bass.wav", "deformer-drums.wav", "deformer-piano.wav", "deformer-sfx.wav"):
            open(os.path.join(d, n), "wb").close()
        audioimport._jobs["j1"] = {"id": "j1", "state": "done", "pct": 100, "msg": "", "name": "x", "error": None, "stems_dir": d}
        self.assertEqual([n for n, _ in audioimport.job_stems("j1")], ["drums", "piano", "sfx"])
        self.assertEqual(audioimport.job_public(audioimport._jobs["j1"])["stems"], ["drums", "piano", "sfx"])
        audioimport._jobs["j1"]["stems_dir"] = None
        self.assertEqual(audioimport.job_stems("j1"), [])

    def test_keep_stems_keeps_deformer_names(self):
        work = os.path.join(self.tmp, "w")
        os.makedirs(work)
        for n in ("deformer-piano.wav", "song.wav"):
            open(os.path.join(work, n), "wb").close()
        old = audioimport.STEMS
        audioimport.STEMS = os.path.join(self.tmp, "kept")
        try:
            dst = audioimport.keep_stems(work, "Mi canción", "abcdef123")
            self.assertEqual(os.listdir(dst), ["deformer-piano.wav"])
            self.assertIsNone(audioimport.keep_stems(os.path.join(self.tmp, "none"), "x", "zzzzzz"))
        finally:
            audioimport.STEMS = old


if __name__ == "__main__":
    unittest.main()
