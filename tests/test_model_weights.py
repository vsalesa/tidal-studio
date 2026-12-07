import importlib.util, json, os, tempfile, unittest

ROOT = os.path.join(os.path.dirname(__file__), "..")
spec = importlib.util.spec_from_file_location("weights", os.path.join(ROOT, ".claude/skills/model-weights/weights.py"))
w = importlib.util.module_from_spec(spec)
spec.loader.exec_module(w)


class WeightsTest(unittest.TestCase):
    def test_docs_in_sync_with_json(self):
        cfg = w.load()
        for lang, path in w.DOCS.items():
            s = open(path, encoding="utf-8").read()
            self.assertIn(w.table(cfg, lang), s)

    def test_usage_dedup_and_families(self):
        def line(mid, model, i, o, ts="2026-12-07T10:00:00Z"):
            return json.dumps({"type": "assistant", "sessionId": "s1", "requestId": "r" + mid, "timestamp": ts,
                               "message": {"id": mid, "model": model, "usage": {"input_tokens": i, "output_tokens": o,
                                           "cache_creation_input_tokens": 5, "cache_read_input_tokens": 10}}})
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, "a.jsonl"), "w") as f:
                f.write(line("m1", "claude-sonnet-5-5", 100, 50) + "\n")
                f.write(line("m1", "claude-sonnet-5-5", 100, 50) + "\n")  # streamed duplicate
                f.write(line("m2", "claude-opus-5-5", 1, 2) + "\n")
                f.write("not json\n")
            data = w.collect(d)
            self.assertEqual(data[("sonnet", "s1")], [100, 50, 5, 10, 1])
            self.assertEqual(data[("opus", "s1")][4], 1)
            self.assertIn("sonnet", w.render(data, True))


if __name__ == "__main__":
    unittest.main()
