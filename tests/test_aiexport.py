"""0.38.1: exportar el uso de IA de Maestro. Ejecuta: python3 -m unittest tests.test_aiexport"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import aiexport  # noqa: E402
import agentquality  # noqa: E402
import datarepo  # noqa: E402
import github  # noqa: E402
import ledger  # noqa: E402


def mk(tmp):
    led = ledger.Ledger(os.path.join(tmp, "l.db"), "0.38.1")
    ag = agentquality.Store(os.path.join(tmp, "a.db"))
    for i, (txt, kind) in enumerate([("sube el bajo sk-abcdefghijklmnop1234 a@b.com", "llm"), ("tempo 100", "rules"), ("hazlo suave", "local")]):
        led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,layers,steps,outcome) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                       (f"r{i}", 1e9 + i + __import__("time").time() - 1e9, "0.38.1", txt, "llm" if kind == "llm" else "rules" if kind == "rules" else "local_model", 100, 1 if kind == "llm" else 0,
                        500 if kind == "llm" else None, 90 if kind == "llm" else None,
                        json.dumps({"llm": {"status": "hit", "tokens_in": 500, "tokens_out": 90, "repair_count": 1}} if kind == "llm" else
                                   {"local_model": {"status": "hit", "ttft_ms": 80}} if kind == "local" else {"rules": {"status": "hit", "ms": 2}}), "[]", "ok"))
    led.db.commit()
    return led, ag


class AiExport(unittest.TestCase):
    def test_scrub(self):
        t = aiexport.scrub("key sk-abcdefghijklmnop1234 mail a@b.com /Users/victor/x token=abc123 ghp_" + "a" * 20)
        for bad in ("sk-abc", "a@b.com", "victor", "abc123", "ghp_aaaa"):
            self.assertNotIn(bad, t)

    def test_build_paths_and_privacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            led, ag = mk(tmp)
            files, s = aiexport.build(led, ag, {}, 30, "full", "0.38.1")
            self.assertEqual(sorted(os.path.basename(p) for p in files), ["FORMAT.md", "SUMMARY.md", "agent-events.jsonl", "param-versions.jsonl", "requests.jsonl", "summary.json", "tune-changes.jsonl"])
            self.assertEqual({k: v["requests"] for k, v in s["by_path"].items()}, {"claude": 1, "local": 1, "rules": 1})
            blob = "".join(files.values())
            self.assertNotIn("sk-abcdefghijklmnop1234", blob)
            self.assertNotIn("a@b.com", blob)
            rows = [json.loads(x) for x in files["ai-usage/requests.jsonl"].splitlines()]
            claude = [r for r in rows if r["engine"] == "claude"][0]
            self.assertEqual(claude["layers"]["llm"]["repair_count"], 1)   # fallos de validación/reparación viajan
            files2, _ = aiexport.build(led, ag, {}, 30, "none", "0.38.1")
            self.assertNotIn("sube el bajo", "".join(files2.values()))
            self.assertIn("text_sha8", files2["ai-usage/requests.jsonl"])

    def test_save_and_push(self):
        with tempfile.TemporaryDirectory() as tmp:
            led, ag = mk(tmp)
            files, s = aiexport.build(led, ag, {}, 30, "full", "0.38.1")
            d = aiexport.save_local(files, tmp)
            self.assertTrue(os.path.exists(os.path.join(d, "summary.json")))
            self.assertIn("error", aiexport.push({"data_repo": {"enabled": False}}, files, s))
            sent = {}
            old = (github.test, github.commit_files)
            github.test = lambda cfg: {"login": "me", "repo_exists": True, "private": False, "can_push": True}
            github.commit_files = lambda cfg, f, message: sent.update(f) or {"sha": "x"}
            cfg = {"github": {"token": "t"}, "data_repo": {"enabled": True, "repo": "me/data"}}
            try:
                self.assertIn("error", aiexport.push(cfg, files, s))   # público: no sube
                self.assertFalse(sent)
                github.test = lambda cfg: {"login": "me", "repo_exists": True, "private": True, "can_push": True}
                self.assertTrue(aiexport.push(cfg, files, s)["ok"])
                self.assertIn("ai-usage/summary.json", sent)
            finally:
                github.test, github.commit_files = old


if __name__ == "__main__":
    unittest.main()
