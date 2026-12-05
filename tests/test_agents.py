"""Red de agentes (0.35): router, directores, motores con escalada, atribución de quejas y reajuste.
Ejecuta: python3 -m unittest tests.test_agents"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import agentquality  # noqa: E402
import agents  # noqa: E402
import llm  # noqa: E402

SESS = {"bpm": 100, "tracks": [
    {"id": "d1", "name": "Bombo", "kind": "percusion", "code": 's "bd*4"'},
    {"id": "d2", "name": "Bajo", "kind": "bajo", "code": 'n "0 3" # s "bass3"'},
    {"id": "d3", "name": "Acordes", "kind": "armonia", "code": 'n "c\'maj" # s "superpiano"'}]}
ON = {"agents": {"enabled": True}}


class RouterTest(unittest.TestCase):
    def test_off_by_default(self):
        self.assertEqual(agents.route("sube el volumen del bajo", SESS, {})["who"], "maestro")
        self.assertFalse(agents.enabled({}))

    def test_clear_request_goes_to_specialist(self):
        d = agents.route("baja el volumen del bombo y ponle más reverb", SESS, ON)
        self.assertEqual(d["who"], "specialist")
        self.assertEqual(d["specialist"], "eq_volumen_reverb")
        self.assertEqual(d["dept"], "mezcla")
        self.assertEqual(d["engines"], ["local", "haiku", "maestro"])
        self.assertEqual(sorted(d["tracks"]), ["d1", "d2", "d3"])   # la mezcla ve todas las pistas

    def test_drums_specialist_sees_only_drum_tracks(self):
        d = agents.route("cambia el patrón del bombo, quiero otro groove", SESS, ON)
        self.assertEqual(d["who"], "specialist")
        self.assertEqual(d["tracks"], ["d1"])

    def test_big_teaching_and_plan_steps_stay_with_maestro(self):
        self.assertEqual(agents.route("hazme una canción de salsa", SESS, ON)["reason"], "big")
        self.assertEqual(agents.route("qué es una reverb", SESS, ON)["reason"], "teach")
        self.assertEqual(agents.route("baja el volumen", {**SESS, "plan_paso": {"i": 0}}, ON)["reason"], "plan_step")
        self.assertEqual(agents.route("hmm", SESS, ON)["reason"], "no_match")

    def test_cross_department_goes_to_maestro(self):
        d = agents.route("sube el volumen del bombo y cambia los acordes y la melodía", SESS, ON)
        self.assertEqual(d["who"], "maestro")
        self.assertEqual(d["reason"], "multi_dept")

    def test_role_can_be_disabled(self):
        cfg = {"agents": {"enabled": True, "roles": {"eq_volumen_reverb": {"enabled": False}}}}
        d = agents.route("sube el volumen del bombo", SESS, cfg)
        self.assertEqual((d["who"], d["reason"]), ("maestro", "role_off"))   # no lo hace otro rol por él

    def test_profiles_and_overrides(self):
        self.assertEqual(agents.role_engines({"agents": {"profile": "quality"}}, "bombo_caja"), ["maestro"])
        self.assertEqual(agents.role_engines({"agents": {"profile": "save"}}, "acordes_melodia"), ["haiku", "maestro"])
        cfg = {"agents": {"roles": {"bombo_caja": {"engines": ["sonnet", "bad", "sonnet"]}}}}
        self.assertEqual(agents.role_engines(cfg, "bombo_caja"), ["sonnet"])

    def test_settings_are_always_valid(self):
        s = agents.settings({"agents": {"enabled": "x", "min_confidence": 9, "learning": {"failures_to_propose": -4, "mode": "zzz"}, "profile": "nope"}})
        self.assertTrue(s["enabled"])
        self.assertEqual((s["profile"], s["min_confidence"], s["learning"]["failures_to_propose"], s["learning"]["mode"]), ("balanced", 0.99, 1, "propose"))

    def test_role_prompt_is_short_and_guarded(self):
        d = agents.route("baja el volumen del bombo", SESS, ON)
        self.assertEqual(d["who"], "specialist")
        system = agents.role_system(d)
        import assistant
        self.assertLess(len(system), len(assistant.SYSTEM_PROMPT) * 0.45)
        self.assertIn("necesita_contexto", system)
        s = agents.role_session(SESS, d)
        self.assertEqual(len(s["tracks"]), 3)


class CallerTest(unittest.TestCase):
    def test_local_failure_escalates_once_then_succeeds(self):
        calls = []
        def base(cfg, system, messages, max_tokens=1500, on_event=None):
            calls.append(cfg.get("claudecode", {}).get("model"))
            return "{}"
        def local(cfg, system, messages, max_tokens):
            raise RuntimeError("modelo local no disponible")
        d = {"engines": ["local", "haiku", "maestro"]}
        switched = []
        call = agents.make_caller({"provider": "claudecode", "claudecode": {"model": ""}}, d, base, local, on_switch=lambda a, b, r: switched.append((a, b)))
        self.assertEqual(call({"provider": "claudecode", "claudecode": {"model": ""}}, "s", []), "{}")
        self.assertEqual(calls, ["haiku"])
        self.assertEqual(switched, [("local", "haiku")])
        self.assertTrue(call.state["escalated"])

    def test_cap_of_two_calls(self):
        n = []
        def base(cfg, system, messages, max_tokens=1500, on_event=None):
            n.append(1)
            raise llm.LLMError("boom")
        def local(cfg, system, messages, max_tokens):
            n.append(1)
            raise RuntimeError("x")
        call = agents.make_caller({}, {"engines": ["local", "haiku", "maestro"]}, base, local)
        with self.assertRaises(llm.LLMError):
            call({}, "s", [])
        self.assertEqual(len(n), 2)

    def test_cancel_is_not_swallowed(self):
        def base(cfg, system, messages, max_tokens=1500, on_event=None):
            raise llm.LLMCancelled("c")
        call = agents.make_caller({}, {"engines": ["haiku", "maestro"]}, base, None)
        with self.assertRaises(llm.LLMCancelled):
            call({}, "s", [])

    def test_escalate_on_bad_json_only_once(self):
        call = agents.make_caller({}, {"engines": ["local", "haiku", "maestro"]}, None, None)
        self.assertTrue(call.escalate("json"))
        self.assertEqual(call.current(), "haiku")
        self.assertFalse(call.escalate("json"))

    def test_engine_cfg_never_invents_models(self):
        c = agents.engine_cfg({"provider": "openai", "openai": {"model": "gpt-4o-mini"}}, "haiku")
        self.assertEqual(c["openai"]["model"], "gpt-4o-mini")
        c = agents.engine_cfg({"provider": "claudecode", "claudecode": {"model": "opus"}}, "sonnet")
        self.assertEqual(c["claudecode"]["model"], "sonnet")


class QualityTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.q = agentquality.Store(os.path.join(self.tmp.name, "agents.db"))
        self.cfg = {"agents": {"enabled": True}}

    def tearDown(self):
        self.tmp.cleanup()

    def _event(self, role, tracks, params, engine="local", text="x"):
        spec = {"who": "specialist", "specialist": role, "dept": agents.SPECIALISTS[role]["dept"], "confidence": 0.9, "reason": "rules"}
        caller = type("C", (), {"state": {"used": [engine], "escalated": False}})()
        prov = [{"track": t, "params": params, "role": role, "dept": spec["dept"], "engine": engine} for t in tracks]
        return self.q.record("r1", spec, caller, prov, text=text)

    def test_attribution_picks_the_right_agent(self):
        self._event("bombo_caja", ["d1"], [], text="el bombo")
        e2 = self._event("eq_volumen_reverb", ["d2"], ["room", "gain"], text="reverb al bajo")
        a = self.q.attribute("el bajo suena sucio, mucha reverb", SESS, self.cfg)
        self.assertTrue(a["complaint"])
        self.assertEqual(a["best"]["id"], e2)
        self.assertFalse(a["ask"])

    def test_ambiguous_complaint_asks_with_chip(self):
        self._event("percusion_bajo", ["d2"], [], text="notas del bajo")
        self._event("eq_volumen_reverb", ["d2"], ["room"], text="reverb del bajo")
        a = self.q.attribute("el bajo no me gusta", SESS, self.cfg)
        self.assertTrue(a["complaint"])
        self.assertTrue(a["ask"])
        self.assertEqual(len(a["candidates"]), 2)

    def test_complaint_without_subject_blames_the_last_answer(self):
        self._event("bombo_caja", ["d1"], [])
        a = self.q.attribute("no me gusta", SESS, self.cfg)
        self.assertTrue(a["complaint"])
        self.assertEqual(a["best"]["role"], "bombo_caja")
        self.assertFalse(a["ask"])
        self._event("percusion_bajo", ["d2"], [])
        self.assertTrue(self.q.attribute("no me gusta", SESS, self.cfg)["ask"])   # dos roles distintos: chip

    def test_same_role_twice_is_not_a_doubt(self):
        self._event("eq_volumen_reverb", ["d1"], ["gain"])
        self._event("eq_volumen_reverb", ["d2"], ["gain"])
        a = self.q.attribute("el bajo suena demasiado flojo", SESS, self.cfg)
        self.assertFalse(a["ask"])
        self.assertEqual(a["best"]["role"], "eq_volumen_reverb")

    def test_english_complaint(self):
        self._event("eq_volumen_reverb", ["d3"], ["room"])
        self.assertTrue(self.q.attribute("too much reverb on the chords", SESS, self.cfg)["complaint"])

    def test_praise_and_neutral_are_not_complaints(self):
        self._event("bombo_caja", ["d1"], [])
        self.assertFalse(self.q.attribute("me gusta, queda perfecto", SESS, self.cfg)["complaint"])
        self.assertFalse(self.q.attribute("ahora añade un hi-hat", SESS, self.cfg)["complaint"])

    def test_proposal_needs_consistent_failures_and_is_configurable(self):
        eid = self._event("eq_volumen_reverb", ["d1"], ["gain"], engine="local")
        self.assertIsNone(self.q.feedback(eid, "complaint", cfg=self.cfg))
        self.assertIsNone(self.q.feedback(eid, "undo", cfg=self.cfg))
        p = self.q.feedback(eid, "complaint", cfg=self.cfg)          # el tercer fallo (3 por defecto)
        self.assertEqual((p["role"], p["from"], p["to"]), ("eq_volumen_reverb", "local", "haiku"))
        self.assertIsNone(self.q.feedback(eid, "complaint", cfg=self.cfg))   # ya hay una pendiente / tope semanal

    def test_threshold_from_config(self):
        cfg = {"agents": {"enabled": True, "learning": {"failures_to_propose": 1}}}
        eid = self._event("bombo_caja", ["d1"], [], engine="local")
        self.assertIsNotNone(self.q.feedback(eid, "complaint", cfg=cfg))

    def test_log_mode_never_proposes(self):
        cfg = {"agents": {"enabled": True, "learning": {"failures_to_propose": 1, "mode": "log"}}}
        eid = self._event("bombo_caja", ["d1"], [], engine="local")
        self.assertIsNone(self.q.feedback(eid, "complaint", cfg=cfg))

    def test_successes_block_a_proposal(self):
        cfg = {"agents": {"enabled": True, "learning": {"failures_to_propose": 2}}}
        eid = self._event("bombo_caja", ["d1"], [], engine="local")
        for _ in range(3):
            self.q.feedback(eid, "accept", cfg=cfg)
        self.q.feedback(eid, "complaint", cfg=cfg)
        self.assertIsNone(self.q.feedback(eid, "complaint", cfg=cfg))

    def test_apply_and_revert_engine_change(self):
        cfg = agentquality.apply_engine_change(self.cfg, "eq_volumen_reverb", "haiku")
        self.assertEqual(agents.role_engines(cfg, "eq_volumen_reverb")[0], "haiku")
        self.assertEqual(cfg["agents"]["profile"], "custom")
        back = agentquality.apply_engine_change(cfg, "eq_volumen_reverb", "local", revert_to=[])
        self.assertEqual(agents.role_engines(back, "eq_volumen_reverb"), ["local", "haiku", "maestro"] if back["agents"]["profile"] != "balanced" else ["local", "haiku", "maestro"])

    def test_quality_summary(self):
        eid = self._event("bombo_caja", ["d1"], [], engine="local")
        self.q.feedback(eid, "accept", cfg=self.cfg)
        self.q.feedback(eid, "accept", cfg=self.cfg)
        self.q.feedback(eid, "undo", cfg=self.cfg)
        out = self.q.quality(self.cfg)
        row = next(r for r in out["roles"] if r["role"] == "bombo_caja")
        self.assertEqual((row["n"], row["accept"], row["undo"], row["signals"]), (1, 2, 1, 3))
        self.assertAlmostEqual(row["accept_rate"], 0.67, places=2)
        self.assertEqual(row["status"], "amber")

    def test_vocabulary_learns_from_confirmed_chip(self):
        eid = self._event("eq_volumen_reverb", ["d2"], ["room"])
        for _ in range(2):
            self.q.confirm_attribution("el bajo suena turbio", eid)
        self.assertIn(("turbio", "eq_volumen_reverb"), self.q._vocab())


if __name__ == "__main__":
    unittest.main()
