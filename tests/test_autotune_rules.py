"""Autotune etapa B: recetario R1-R8 con libros sintéticos, puerta determinista y revisor LLM.
Ejecuta: python3 -m unittest tests.test_autotune_rules"""
import copy
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from autotune_helpers import DAY, NOW, Env  # noqa: E402
import autotune_rules as R  # noqa: E402
import tunables  # noqa: E402


def ctx(e):
    return R.Ctx(e.load(), e.ledger, e.agents, e.store, "0.38.4", NOW, provider="claudecode")


def by(cands, rule):
    return [c for c in cands if c["rule"] == rule]


class Rules(unittest.TestCase):
    def test_r1_try_local_after_streak(self):
        e = Env()
        for _ in range(5):
            e.event(e.req(), role="acordes_melodia", fb=["accept"])
        c = by(R.candidates(ctx(e)), "R1")
        self.assertEqual(len(c), 1)
        self.assertEqual(c[0]["key"], "agents.roles.acordes_melodia.engines")
        self.assertEqual(c[0]["new"][0], "local")
        self.assertEqual(c[0]["risk"], "high")

    def test_r1_abstains_on_undo_or_bad_json(self):
        e = Env()
        for i in range(5):
            e.event(e.req(), role="acordes_melodia", fb=["undo" if i == 2 else "accept"])
        self.assertFalse(by(R.candidates(ctx(e)), "R1"))
        e2 = Env()
        for i in range(5):
            e2.event(e2.req(), role="acordes_melodia", schema_ok=i != 1, fb=["accept"])
        self.assertFalse(by(R.candidates(ctx(e2)), "R1"))

    def test_r1_uses_registry_threshold(self):
        e = Env()
        tunables.set(e.cfg, "agents.learning.successes_to_try_local", 3)
        for _ in range(3):
            e.event(e.req(), role="acordes_melodia", fb=["accept"])
        self.assertTrue(by(R.candidates(ctx(e)), "R1"))

    def test_r2_move_up_on_failures(self):
        e = Env()
        for _ in range(3):
            e.event(e.req(), role="bombo_caja", engine="local", fb=["undo"])
        c = by(R.candidates(ctx(e)), "R2")
        self.assertEqual((c[0]["old"], c[0]["new"]), (["local", "haiku", "maestro"], ["haiku", "local", "maestro"]))

    def test_r3_trim_and_r4_raise(self):
        e = Env()
        e.fill(25, gen_out=400)
        c = by(R.candidates(ctx(e)), "R3")
        self.assertEqual(c[0]["key"], "router.max_tokens")
        self.assertEqual((c[0]["old"], c[0]["step_from"], c[0]["new"]), (0, 1800, 1350))
        e2 = Env()
        e2.fill(25, gen_out=500)
        e2.req(gen_out=1750)
        e2.req(gen_out=1800)
        self.assertFalse(by(R.candidates(ctx(e2)), "R3"))        # hay cortes: no recortar
        r4 = by(R.candidates(ctx(e2)), "R4")
        self.assertEqual(r4[0]["new"], 2250)

    def test_r3_needs_sample(self):
        e = Env()
        e.fill(5, gen_out=100)
        self.assertFalse(by(R.candidates(ctx(e)), "R3"))

    def test_r5_context_diet(self):
        e = Env()
        e.fill(25, ttft=7000, total=45000, tin=9000)
        c = by(R.candidates(ctx(e)), "R5")
        self.assertEqual(c[0]["key"], "limits.skills_loaded")
        self.assertEqual(c[0]["new"], c[0]["old"] - 1)
        e2 = Env()
        e2.fill(25, ttft=700, total=2000, tin=9000)               # a tiempo: nada
        self.assertFalse(by(R.candidates(ctx(e2)), "R5"))

    def test_r6_timeout(self):
        e = Env()
        e.fill(3, outcome="cancelled", gen_out=120)
        c = by(R.candidates(ctx(e)), "R6")
        self.assertEqual((c[0]["old"], c[0]["new"]), (300, 375))
        e2 = Env()
        e2.fill(3, outcome="cancelled")                            # sin progreso: no es el tiempo
        self.assertFalse(by(R.candidates(ctx(e2)), "R6"))

    def test_r7_local_strictness(self):
        e = Env()
        for _ in range(2):
            e.event(e.req(engine="local"), role="bombo_caja", engine="local", fb=["undo"])
        c = by(R.candidates(ctx(e)), "R7")
        self.assertEqual((c[0]["key"], c[0]["new"]), ("limits.lm_conf", round(tunables.get(e.cfg, "limits.lm_conf") + 0.05, 2)))
        e2 = Env()
        e2.event(e2.req(engine="local"), engine="local", fb=["undo"])
        self.assertFalse(by(R.candidates(ctx(e2)), "R7"))

    def test_all_candidates_pass_their_own_gate(self):
        e = Env()
        e.fill(25, gen_out=400)
        c = ctx(e)
        cands = R.candidates(c)
        self.assertTrue(cands)
        for x in cands:
            ok, why = R.gate(c, x, {"accepted": 0, "traced": cands})
            self.assertTrue(ok, why)


class Gate(unittest.TestCase):
    def setUp(self):
        self.e = Env()
        self.e.fill(25, gen_out=400)
        self.c = ctx(self.e)
        self.cands = R.candidates(self.c)
        self.cand = by(self.cands, "R3")[0]
        self.state = {"accepted": 0, "traced": self.cands}

    def g(self, cand, **st):
        return R.gate(self.c, cand, {**self.state, **st})

    def test_hallucinated_evidence_is_rejected(self):
        bad = copy.deepcopy(self.cand)
        bad["evidence"][0]["value"] = 111          # el p95 real es 400
        ok, why = self.g(bad)
        self.assertFalse(ok)
        self.assertIn("evidence", why)
        bad2 = copy.deepcopy(self.cand)
        bad2["evidence"] = [{"metric": "made_up_metric", "value": 1}]
        self.assertFalse(self.g(bad2)[0])
        bad3 = copy.deepcopy(self.cand)
        bad3["evidence"] = []
        self.assertEqual(self.g(bad3), (False, "no evidence"))

    def test_llm_value_out_of_range_rejected(self):
        for v in (100000, 1000, 299, 1000.5):
            c = copy.deepcopy(self.cand)
            c["new"], c["source"] = v, "llm"
            self.assertFalse(self.g(c)[0], v)
        ok = copy.deepcopy(self.cand)
        ok["new"], ok["source"] = 1500, "llm"
        self.assertTrue(self.g(ok)[0])

    def test_frozen_and_unknown_and_untraced(self):
        c = copy.deepcopy(self.cand)
        c["key"] = "limits.slo_start_ms"
        self.assertEqual(self.g(c), (False, "key is frozen"))
        c["key"] = "nope.nothing"
        self.assertEqual(self.g(c), (False, "key not in registry"))
        c["key"] = "autotune.mode"
        self.assertFalse(self.g(c)[0])
        d = copy.deepcopy(self.cand)
        d["rule"] = "R9"
        self.assertEqual(self.g(d)[1], "does not trace to a rule candidate")
        self.assertEqual(self.g(self.cand, traced=[])[1], "does not trace to a rule candidate")

    def test_step_cooldown_cap_observing_failed(self):
        big = copy.deepcopy(self.cand)
        big["new"] = 700
        self.assertEqual(self.g(big)[1], "step larger than allowed")
        self.assertEqual(self.g(self.cand, accepted=2)[1], "run cap reached")
        cid = self.e.store.add("router.max_tokens", 0, 1500, "R3", [], status="observing")
        self.assertFalse(self.g(self.cand)[0])
        self.e.store.set_status(cid, "kept")
        self.e.store.update(cid, resolved_ts=NOW - DAY)
        ok, why = self.g(self.cand)
        self.assertIn("cooldown", why)
        self.e.store.update(cid, resolved_ts=NOW - 30 * DAY, ts=NOW - 30 * DAY)
        self.assertTrue(self.g(self.cand)[0])
        bad = self.e.store.add("router.max_tokens", 0, 1350, "R3", [], status="reverted", observe={"ctx": {"app": "0.38.4", "provider": "claudecode"}})
        self.e.store.update(bad, resolved_ts=NOW - 30 * DAY, ts=NOW - 30 * DAY)
        self.assertEqual(self.g(self.cand)[1], "tried and failed before in the same context")
        self.c.app_version = "0.39.0"                      # el contexto cambió: se puede volver a intentar
        self.assertTrue(self.g(self.cand)[0])

    def test_sample_too_small(self):
        c = copy.deepcopy(self.cand)
        c["n"] = 3
        self.assertEqual(self.g(c)[1], "sample too small")


class Reviewer(unittest.TestCase):
    def test_parse_strict_json(self):
        cands = [{"rule": "R3", "key": "router.max_tokens", "old": 0, "new": 1350, "evidence": [{"metric": "gen_out_p95", "value": 400, "window_days": 30}], "explanation": "x", "source": "rule"},
                 {"rule": "R6", "key": "ai_timeout", "old": 300, "new": 375, "evidence": [], "explanation": "y", "source": "rule"}]
        from autotune import Engine
        self.assertIsNone(Engine.parse_review("not json", cands))
        self.assertIsNone(Engine.parse_review('{"items": 3}', cands))
        out = Engine.parse_review(json.dumps({"items": [{"idx": 1, "rank": 1, "explanation": "Raise it"}, {"idx": 0, "rank": 2, "value": 1400}, {"idx": 9, "rank": 3}]}), cands)
        self.assertEqual([c["key"] for c in out], ["ai_timeout", "router.max_tokens"])
        self.assertEqual(out[0]["explanation"], "Raise it")
        self.assertEqual((out[1]["new"], out[1]["source"]), (1400, "llm"))

    def run_with(self, replies, llm="local"):
        e = Env()
        e.set_autotune(llm=llm)
        e.fill(25, gen_out=400)
        e.llm_replies = replies
        return e, e.engine.run("manual")

    def test_local_reviewer_accepts_value_in_range_and_costs_ledger(self):
        reply = {"items": [{"idx": 0, "rank": 1, "explanation": "Output is far below the cap.", "value": 1400,
                            "evidence": [{"metric": "gen_out_p95", "value": 400}, {"metric": "cap_effective", "value": 1800}, {"metric": "truncations", "value": 0}]}]}
        e, r = self.run_with([reply])
        self.assertEqual((r["status"], r["reviewer"], r["proposed"]), ("ok", "local", 1))
        ch = e.store.list(("proposed", "queued_in_inbox"))["changes"][0]
        self.assertEqual((ch["new"], ch["source"], ch["explanation"]), (1400, "llm", "Output is far below the cap."))
        n = e.ledger.db.execute("SELECT COUNT(*), SUM(tokens_in) FROM executions WHERE answered_by='autotune'").fetchone()
        self.assertEqual(n, (1, 1500))
        self.assertEqual(e.engine.status()["tokens_spent"]["in"], 1500)

    def test_llm_hallucinated_evidence_and_range_dropped_by_gate(self):
        reply = {"items": [{"idx": 0, "rank": 1, "value": 1400, "evidence": [{"metric": "gen_out_p95", "value": 250}]}]}
        e, r = self.run_with([reply])
        self.assertEqual(r["proposed"], 0)
        rej = e.store.list(("rejected_by_gate",))["changes"]
        self.assertTrue(rej and "evidence" in rej[0]["reason"])
        reply2 = {"items": [{"idx": 0, "rank": 1, "value": 5000}]}
        e2, r2 = self.run_with([reply2])
        self.assertEqual(r2["proposed"], 0)
        self.assertIn("step", e2.store.list(("rejected_by_gate",))["changes"][0]["reason"])

    def test_llm_failure_falls_back_to_rules_and_haiku_second(self):
        e, r = self.run_with([RuntimeError("no local model")])
        self.assertEqual((r["reviewer"], r["proposed"]), (None, 1))            # reglas solas
        self.assertEqual(len(e.llm_calls), 1)
        e2, r2 = self.run_with([RuntimeError("down"), {"items": [{"idx": 0, "rank": 1, "explanation": "ok"}]}], llm="haiku")
        self.assertEqual([c[0] for c in e2.llm_calls], ["local", "haiku"])
        self.assertEqual(r2["reviewer"], "haiku")

    def test_llm_off_makes_no_call(self):
        e, r = self.run_with([], llm="off")
        self.assertEqual(e.llm_calls, [])
        self.assertEqual(r["proposed"], 1)


if __name__ == "__main__":
    unittest.main()
