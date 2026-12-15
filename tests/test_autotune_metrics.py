"""Autotune etapa B: métricas, intervalos e impacto por versión.
Ejecuta: python3 -m unittest tests.test_autotune_metrics"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from autotune_helpers import DAY, NOW, Env  # noqa: E402
import autotune_metrics as M  # noqa: E402
import tunables  # noqa: E402


class Stats(unittest.TestCase):
    def test_wilson(self):
        lo, hi = M.wilson(90, 100)
        self.assertTrue(0.82 < lo < 0.84 and 0.94 < hi < 0.96, (lo, hi))
        self.assertEqual(M.wilson(0, 0), (None, None))
        lo, hi = M.wilson(5, 5)
        self.assertTrue(hi == 1.0 and 0.5 < lo < 0.6)

    def test_bootstrap_is_reproducible_and_brackets_median(self):
        vals = list(range(100, 200))
        a, b = M.bootstrap_median(vals), M.bootstrap_median(vals)
        self.assertEqual(a, b)
        self.assertTrue(a[0] <= 150 <= a[1])
        self.assertEqual(M.bootstrap_median([1, 2]), (None, None))


class Compute(unittest.TestCase):
    def test_metrics_from_ledger_and_agents(self):
        e = Env()
        for i in range(10):
            rid = e.req(tin=3000, tout=500, ttft=600, total=2000)
            e.event(rid, fb=["accept"] if i < 8 else ["undo"])
        e.req(engine="rules")
        e.req(engine="local")
        e.req(ttft=9000, total=40000)                      # fuera del objetivo
        e.req(outcome="cancelled")
        rows = M.fetch(e.ledger, e.agents, NOW - 5 * DAY)
        m = M.compute(rows)
        self.assertEqual(m["n"], 14)
        self.assertEqual(m["acceptance"]["accept"], 8)
        self.assertEqual(m["acceptance"]["bad"], 2)
        self.assertAlmostEqual(m["acceptance"]["rate"], 0.8)
        self.assertEqual(m["counts"]["claude"], 12)
        self.assertEqual(m["counts"]["rules"], 1)
        self.assertEqual(m["counts"]["local"], 1)
        self.assertEqual(m["cancelled"], 1)
        self.assertEqual(m["tokens_per_accepted"], round(sum((r["tin"] or 0) + (r["tout"] or 0) for r in rows if r["engine"] == "claude") / 8, 1))
        self.assertLess(m["goodput"]["rate"], 1.0)
        self.assertAlmostEqual(m["remote_share"] + m["local_share"], 1.0, places=3)

    def test_autotune_rows_never_count(self):
        e = Env()
        e.fill(5)
        e.ledger.record_autotune("review", 1500, 200, "local", 900)
        m = M.compute(M.fetch(e.ledger, e.agents, NOW - 5 * DAY))
        self.assertEqual(m["n"], 5)
        self.assertEqual(e.ledger.goodput(3650)["requests"], 5)

    def test_recipe_and_cache_engines(self):
        e = Env()
        e.req(engine="recipe", rule="recipe:abc")
        e.req(engine="rules", rule="answer-cache")
        c = M.compute(M.fetch(e.ledger, e.agents, NOW - DAY))["counts"]
        self.assertEqual((c["recipe"], c["cache"]), (1, 1))


class Impact(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        e = self.e
        e.fill(40, pv=1, tin=4000)
        for r in e.fill(40, pv=1):
            e.event(r, fb=["accept"])
        tunables.set(e.cfg, "router.index_hits", 1)
        e.pv.record_cfg(e.cfg, "R5", "diet")                   # v2
        for r in e.fill(40, pv=2, tin=2000):
            e.event(r, fb=["accept"])

    def test_better_tokens_with_bands_and_sample(self):
        r = M.impact(self.e.ledger, self.e.agents, 2)
        self.assertEqual((r["version"], r["vs"]), (2, 1))
        t = r["metrics"]["tokens_per_request"]
        self.assertEqual(t["verdict"], "better")
        self.assertEqual((t["n_a"], t["n_b"]), (40, 80 - 40 + 40))
        self.assertIn("router.index_hits", r["diff"])

    def test_inconclusive_under_min_sample(self):
        e = Env()
        e.fill(3, pv=1)
        tunables.set(e.cfg, "router.index_hits", 1)
        e.pv.record_cfg(e.cfg, "user")
        e.fill(3, pv=2, tin=1)
        r = M.impact(e.ledger, e.agents, 2)
        self.assertEqual(r["metrics"]["tokens_per_request"]["verdict"], "inconclusive")
        self.assertIsNone(M.impact(e.ledger, e.agents, 99))

    def test_confounders_flagged(self):
        e = Env()
        a = [e.req(pv=1, app="0.38.3", provider="openai") for _ in range(25)]
        b = [e.req(pv=2, app="0.38.4", provider="claudecode", engine="local") for _ in range(25)]
        e.pv.record_cfg({"limits": {"lm_conf": 0.9}}, "user")
        ra, rb = M.fetch(e.ledger, e.agents, None, version=2), M.fetch(e.ledger, e.agents, None, version=1)
        kinds = {c["kind"] for c in M.confounders(ra, rb)}
        self.assertIn("app_version", kinds)
        self.assertIn("request_mix", kinds)
        self.assertEqual(len(a) + len(b), 50)

    def test_health_series_and_markers(self):
        e = self.e
        h = M.health(e.ledger, e.agents, 30, 25)
        self.assertEqual(h["requests"], 120)
        self.assertTrue(h["series"])
        self.assertTrue(any(m["kind"] == "param_version" and m["n"] == 2 for m in h["markers"]))
        self.assertTrue(h["provisional"] or h["days_of_data"] >= 14)
        self.assertEqual(h["tiles"]["local_share"]["target"], 25)


if __name__ == "__main__":
    unittest.main()
