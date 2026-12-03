"""0.33: el modelo local es una capa aparte, gratis: no suma al gasto del LLM y sí al ahorro total."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import router  # noqa: E402

LM = {"status": "pass", "tokens_in": 300, "tokens_out": 40}
LLM = {"status": "hit", "tokens_in": 1000, "tokens_out": 200}


class FreeModel(unittest.TestCase):
    def test_layer_exists(self):
        self.assertIn("local_model", router.LAYER_IDS)

    def test_savings_counts_free_tokens_not_sent(self):
        s = router.savings([({"local_model": LM, "llm": LLM}, "llm")])
        self.assertEqual(s["sent"], 1200)
        self.assertEqual(s["free_local_model"], 340)
        self.assertGreaterEqual(s["avoided"], 340)

    def test_by_layer_marks_free(self):
        t = router.layer_tokens({"local_model": LM, "llm": LLM}, "llm", 500)
        self.assertEqual(t["local_model"], {"sent": 0, "local": 340, "est": False, "free": True})
        self.assertEqual(t["llm"]["sent"], 1200)

    def test_monitor_summary_excludes_free_from_paid(self):
        m = router.Monitor()
        r = m.start("sube el tempo")
        r.record("local_model", "pass", 120, tokens_in=300, tokens_out=40)
        r.add_tokens("llm", 1000, 200)
        r.finish()
        self.assertEqual(m.summary()["tokens"], 1200)


if __name__ == "__main__":
    unittest.main()
