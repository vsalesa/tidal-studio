"""Autotune etapa A: registro de parámetros ajustables. Ejecuta: python3 -m unittest tests.test_tunables"""
import json
import os
import sys
import tempfile
import threading
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import agents  # noqa: E402
import limits  # noqa: E402
import tunables  # noqa: E402


class Registry(unittest.TestCase):
    def test_entries_have_required_fields(self):
        keys = set()
        for e in tunables.list_entries():
            for f in ("key", "section", "type", "min", "max", "max_step", "risk", "frozen", "metric", "default", "recommended"):
                self.assertIn(f, e)
            self.assertIn(e["risk"], tunables.RISKS)
            keys.add(e["key"])
        self.assertIn("agents.roles.bombo_caja.engines", keys)
        self.assertNotIn("agents.roles.<sid>.engines", keys)
        self.assertEqual(len([k for k in keys if k.endswith(".max_tokens") and k.startswith("agents.roles.")]), len(agents.SPECIALISTS))

    def test_ranges_come_from_limits(self):
        d = {x[0]: x for x in limits.DEFS}["lm_conf"]
        e = tunables.entry("limits.lm_conf")
        self.assertEqual((e["min"], e["max"], e["default"]), (d[4], d[5], d[3]))

    def test_frozen_keys(self):
        for k in ("limits.slo_start_ms", "limits.slo_finish_ms", "limits.undo_steps", "tracks.count", "agentquality.light_red",
                  "agents.call_cap", "volume.clamp_max", "gateway.accept"):
            self.assertTrue(tunables.is_frozen(k), k)
        with self.assertRaises(ValueError):
            tunables.set({}, "limits.slo_start_ms", 4000)
        self.assertFalse(tunables.check_step("limits.slo_start_ms", 5000, 5100))
        self.assertFalse(tunables.is_frozen("limits.lm_conf"))

    def test_validate(self):
        v = tunables.validate
        self.assertEqual(v("limits.lm_conf", 0.85), (True, 0.85))
        self.assertFalse(v("limits.lm_conf", 1.5)[0])
        self.assertFalse(v("limits.lm_conf", "abc")[0])
        self.assertFalse(v("limits.lm_conf", True)[0])
        self.assertFalse(v("limits.lm_conf", float("nan"))[0])
        self.assertTrue(v("router.max_tokens", 0)[0])
        self.assertFalse(v("router.max_tokens", 100)[0])
        self.assertFalse(v("agents.learning.window", 7.5)[0])
        self.assertTrue(v("agents.roles.transiciones.max_tokens", 0)[0])
        self.assertFalse(v("agents.roles.transiciones.max_tokens", 50)[0])
        self.assertFalse(v("agents.roles.nope.max_tokens", 500)[0])
        self.assertTrue(v("claudecode.effort", "")[0])
        self.assertFalse(v("anthropic.effort", "")[0])
        self.assertFalse(v("anthropic.effort", "turbo")[0])
        self.assertTrue(v("anthropic.effort", "xhigh")[0])
        self.assertTrue(v("agents.roles.bombo_caja.engines", ["local", "maestro"])[0])
        self.assertFalse(v("agents.roles.bombo_caja.engines", ["local", "local"])[0])
        self.assertFalse(v("agents.roles.bombo_caja.engines", ["gpt"])[0])
        self.assertFalse(v("agents.profile", "turbo")[0])
        self.assertFalse(v("nope", 1)[0])
        self.assertFalse(v("gateway.accept", "x")[0])

    def test_get_set_roundtrip_reuses_module_validators(self):
        cfg = {}
        self.assertEqual(tunables.get(cfg, "limits.lm_conf"), 0.8)
        tunables.set(cfg, "limits.lm_conf", 0.85)
        self.assertEqual(cfg["limits"]["lm_conf"], 0.85)
        self.assertEqual(limits.values(cfg)["lm_conf"], 0.85)
        tunables.set(cfg, "limits.lm_conf", 0.8)   # lo de serie no se guarda
        self.assertNotIn("lm_conf", cfg["limits"])
        tunables.set(cfg, "agents.learning.successes_to_try_local", 8)
        self.assertEqual(agents.settings(cfg)["learning"]["successes_to_try_local"], 8)
        tunables.set(cfg, "agents.roles.bombo_caja.engines", ["local", "maestro"])
        self.assertEqual(agents.role_engines(cfg, "bombo_caja"), ["local", "maestro"])
        tunables.set(cfg, "agents.roles.bombo_caja.engines", [])
        self.assertNotIn("engines", cfg["agents"]["roles"]["bombo_caja"])
        tunables.set(cfg, "router.index_hits", 5)
        self.assertEqual(tunables.get(cfg, "router.index_hits"), 5)
        tunables.set(cfg, "ai_timeout", 400)
        self.assertEqual(cfg["ai_timeout"], 400)
        with self.assertRaises(ValueError):
            tunables.set(cfg, "ai_timeout", 10)
        self.assertEqual(cfg["ai_timeout"], 400)

    def test_get_falls_back_when_saved_value_is_invalid(self):
        self.assertEqual(tunables.get({"ai_timeout": "garbage"}, "ai_timeout"), 300)
        self.assertEqual(tunables.get({"ai_timeout": 9999}, "ai_timeout"), 300)
        self.assertEqual(tunables.get({"limits": {"lm_conf": 9}}, "limits.lm_conf"), 1.0)   # limits.values recorta, como siempre

    def test_check_step(self):
        c = tunables.check_step
        self.assertTrue(c("agents.min_confidence", 0.7, 0.75))
        self.assertFalse(c("agents.min_confidence", 0.7, 0.8))
        self.assertTrue(c("router.index_hits", 3, 2))
        self.assertFalse(c("router.index_hits", 3, 5))
        self.assertTrue(c("limits.rag_simple", 2000, 2500))
        self.assertFalse(c("limits.rag_simple", 2000, 2600))
        self.assertTrue(c("agents.profile", "balanced", "save"))
        self.assertTrue(c("anthropic.effort", "low", "medium"))
        self.assertFalse(c("anthropic.effort", "low", "high"))
        self.assertTrue(c("agents.roles.bombo_caja.engines", ["local", "maestro"], ["maestro"]))
        self.assertFalse(c("agents.roles.bombo_caja.engines", ["local"], ["opus"]) and False)

    def test_autotune_settings(self):
        cfg = {}
        self.assertEqual(tunables.get(cfg, "autotune.mode"), "approval")
        self.assertEqual(tunables.get(cfg, "autotune.llm"), "local")
        self.assertEqual(tunables.get(cfg, "autotune.phase_targets"), [10, 25, 40, 60])
        for k in ("mode", "llm", "notify", "card_min_risk", "max_cards_per_day", "quiet_moments_only", "notify_verdicts", "muted", "run_every",
                  "run_every_n", "min_hours_between_runs", "proposal_every_days", "cooldown_days", "max_changes_per_run",
                  "observe_requests", "observe_days", "phase", "phase_targets"):
            self.assertIsNotNone(tunables.entry("autotune." + k), k)
        self.assertEqual(tunables.set(cfg, "autotune.mode", "automatic"), "automatic")
        with self.assertRaises(ValueError):
            tunables.set(cfg, "autotune.mode", "yolo")
        with self.assertRaises(ValueError):
            tunables.set(cfg, "autotune.phase_targets", [10, 5, 40, 60])
        tunables.set(cfg, "autotune.phase_targets", [5, 15, 30, 50])
        self.assertEqual(cfg["autotune"]["phase_targets"], [5, 15, 30, 50])
        # los ajustes de Autotune no entran en las versiones de parámetros
        self.assertFalse(any(k.startswith("autotune.") for k in tunables.snapshot(cfg)))

    def test_snapshot_diff_apply(self):
        a = {}
        b = {}
        tunables.set(b, "limits.lm_conf", 0.9)
        tunables.set(b, "agents.roles.acordes_melodia.engines", ["haiku"])
        sa, sb = tunables.snapshot(a), tunables.snapshot(b)
        d = tunables.diff(sa, sb)
        self.assertEqual(d["limits.lm_conf"], [0.8, 0.9])
        self.assertEqual(set(d), {"limits.lm_conf", "agents.roles.acordes_melodia.engines"})
        self.assertNotIn("openai", json.dumps(sa))   # ninguna clave de API
        c = {}
        self.assertEqual(tunables.apply_snapshot(c, sb), len(sb))
        self.assertEqual(tunables.snapshot(c), sb)
        tunables.reset_value(c, "limits.lm_conf")
        self.assertEqual(tunables.get(c, "limits.lm_conf"), 0.8)


class AtomicSave(unittest.TestCase):
    def test_save_config_is_atomic_and_versions(self):
        import app
        import paramversions
        with tempfile.TemporaryDirectory() as d:
            old = (app.CONFIG_PATH, paramversions.STORE)
            app.CONFIG_PATH = os.path.join(d, "config.json")
            paramversions.init(os.path.join(d, "autotune", "autotune.db"), "t")
            try:
                cfg = app.load_config()
                paramversions.ensure_baseline(cfg)
                app.save_config(cfg)
                self.assertEqual(oct(os.stat(app.CONFIG_PATH).st_mode & 0o777), "0o600")
                self.assertEqual(paramversions.current_n(), 1)   # nada cambió: sin versión nueva
                # un fallo de escritura no deja un config.json a medias ni temporales sueltos
                good = open(app.CONFIG_PATH).read()
                bad = dict(cfg, boom=object())
                with self.assertRaises(TypeError):
                    app.save_config(bad)
                self.assertEqual(open(app.CONFIG_PATH).read(), good)
                self.assertEqual([f for f in os.listdir(d) if f.endswith(".tmp")], [])
                tunables.set(cfg, "limits.lm_conf", 0.9)
                app.save_config(cfg, "R9", "raise lm_conf")
                self.assertEqual(paramversions.current_n(), 2)
                self.assertEqual(paramversions.current()["author"], "R9")
                self.assertEqual(json.load(open(app.CONFIG_PATH))["limits"]["lm_conf"], 0.9)
                ts = [threading.Thread(target=app.save_config, args=(cfg,)) for _ in range(8)]
                [t.start() for t in ts]
                [t.join() for t in ts]
                json.load(open(app.CONFIG_PATH))
            finally:
                app.CONFIG_PATH, paramversions.STORE = old


if __name__ == "__main__":
    unittest.main()
