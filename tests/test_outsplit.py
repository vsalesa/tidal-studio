"""0.38.2: reparto código/texto de la salida de Claude. Ejecuta: python3 -m unittest tests.test_outsplit"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import aiexport  # noqa: E402
import outsplit  # noqa: E402


class SplitTest(unittest.TestCase):
    def test_sum_and_share(self):
        reply = {"mensaje": "Hola", "cambios": {"pistas": [{"id": "d1", "codigo": 's "bd*4" # gain 1' * 10}], "eliminar": []}, "controles": ["no cuenta"]}
        sp = outsplit.split(reply, 1000)
        self.assertEqual(sp["out_code_est"] + sp["out_text_est"], 1000)
        self.assertGreater(sp["out_code_est"], sp["out_text_est"])

    def test_no_data(self):
        self.assertIsNone(outsplit.split({}, 100))
        self.assertIsNone(outsplit.split({"mensaje": "x"}, None))
        self.assertEqual(outsplit.split({"mensaje": "solo texto"}, 50)["out_code_est"], 0)

    def test_summary_has_split(self):
        reqs = [{"engine": "claude", "tokens_in": 1, "tokens_out": 100, "total_ms": 1, "ttft_ms": 1, "outcome": "ok", "out_code_est": 60, "out_text_est": 40}]
        s = aiexport.summarize(reqs, [])
        self.assertEqual(s["claude_out_split"]["code_share"], 0.6)
        self.assertIn("código", aiexport.summary_md(s, {"generated": "x", "app_version": "0"}))


if __name__ == "__main__":
    unittest.main()
