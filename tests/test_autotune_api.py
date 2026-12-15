"""Autotune etapa B: migración de propuestas antiguas, /api/agents/proposal compatible, API /api/autotune/*, exportación y autores de versión.
Ejecuta: python3 -m unittest tests.test_autotune_api"""
import json
import os
import sys
import tempfile
import threading
import types
import unittest
import urllib.error
import urllib.request
import uuid
from http.server import ThreadingHTTPServer

TMP = tempfile.mkdtemp()
os.environ["TIDAL_STUDIO_USERDATA"] = TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import app  # noqa: E402
app.ARGS = types.SimpleNamespace(allow_remote=False, port_file="", insecure_ssl=False, check=False)
import aiexport  # noqa: E402
import autotune  # noqa: E402
import paramversions  # noqa: E402
import tunables  # noqa: E402
import tunechanges  # noqa: E402
from autotune_helpers import Env  # noqa: E402


class Migration(unittest.TestCase):
    def test_migrates_existing_proposals_with_backup_once_and_keeps_old_table(self):
        e = Env()
        p1 = e.agents._add_proposal({}, "acordes_melodia", "haiku", "local", "5 aciertos", "try_local")
        p2 = e.agents._add_proposal({}, "bombo_caja", "local", "haiku", "3 fallos", "downgrade")
        e.agents.resolve(p2["id"], "dismissed")
        e.saved.clear()
        st = tunechanges.Store(os.path.join(e.d, "autotune", "autotune.db"))
        autotune.Engine(st, e.learn, e.ledger, e.agents, e.load, e.save, "0.38.4", backup=lambda: e.saved.append("backup"))
        self.assertEqual(e.saved, ["backup"])                                     # copia de seguridad antes de migrar
        rows = {c["legacy_id"]: c for c in st.list(per=50)["changes"]}
        self.assertEqual(set(rows), {p1["id"], p2["id"]})
        c = rows[p1["id"]]
        self.assertEqual((c["key"], c["old"], c["new"], c["rule"], c["status"], c["risk"]), ("agents.roles.acordes_melodia.engines", ["haiku"], ["local"], "R1", "proposed", "high"))
        self.assertEqual((rows[p2["id"]]["status"], rows[p2["id"]]["rule"]), ("dismissed", "R2"))
        self.assertEqual(len(e.agents.proposals()), 2)                            # la tabla vieja sigue intacta
        e.saved.clear()
        autotune.Engine(st, e.learn, e.ledger, e.agents, e.load, e.save, "0.38.4", backup=lambda: e.saved.append("backup"))
        self.assertEqual((e.saved, st.list()["total"]), ([], 2))                  # idempotente y sin copia si no hay nada nuevo

    def test_no_backup_when_nothing_to_migrate(self):
        e = Env()
        self.assertNotIn("backup", e.saved)

    def test_migrated_legacy_proposal_applies_with_old_semantics_and_syncs_back(self):
        e = Env()
        p = e.agents._add_proposal({}, "acordes_melodia", "haiku", "local", "5 aciertos", "try_local")
        st = tunechanges.Store(os.path.join(e.d, "autotune", "autotune.db"))
        eng = autotune.Engine(st, e.learn, e.ledger, e.agents, e.load, e.save, "0.38.4", backup=lambda: None)
        cid = st.list()["changes"][0]["id"]
        r, code = eng.act(cid, "approve")
        self.assertEqual(code, 200)
        self.assertEqual(e.cfg["agents"]["roles"]["acordes_melodia"]["engines"][0], "local")
        self.assertEqual(e.cfg["agents"]["profile"], "custom")
        self.assertEqual(e.agents.proposals()[0]["status"], "approved")
        self.assertEqual(paramversions.current()["author"], "R1")
        eng.act(cid, "undo")
        self.assertEqual(e.agents.proposals()[0]["status"], "reverted")
        self.assertEqual(e.cfg["agents"]["roles"]["acordes_melodia"]["engines"], ["haiku"])


class Export(unittest.TestCase):
    def test_thresholds_from_cfg_and_tune_changes_exported(self):
        e = Env()
        e.fill(3)
        for i in range(6):
            e.event(e.req(), role="bombo_caja", engine="haiku", fb=["accept"] * 3)
        files, summ = aiexport.build(e.ledger, e.agents, {}, 30, "full", "x", tune_changes=[{"id": "a", "ts": 1.8e9, "key": "k"}])
        self.assertTrue(summ["local_candidates"])
        files, summ = aiexport.build(e.ledger, e.agents, {"aiexport": {"min_responses": 50}}, 30, "full", "x")
        self.assertEqual(summ["local_candidates"], [])
        self.assertEqual(tunables.entry("aiexport.accept_min")["risk"], "medium")
        self.assertFalse(tunables.is_frozen("aiexport.accept_min"))
        rows = [json.loads(x) for x in aiexport.build(e.ledger, e.agents, {}, 30, "full", "x", tune_changes=e.engine.export_rows())[0]["ai-usage/tune-changes.jsonl"].splitlines()]
        self.assertEqual(rows, [])


class Api(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        import time
        now = time.time()
        for i in range(30):
            app.LEDGER.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,provider,layers,gen_out,outcome,ttft_ms,param_version) "
                                  "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", (uuid.uuid4().hex[:10], now - 7200 + i, app.APP_VERSION, "x", "llm", 2000, 1, 3000, 400, "claudecode",
                                                                              json.dumps({"llm": {"status": "hit", "calls": 1}}), 400, "ok", 800, paramversions.current_n()))
        app.LEDGER.db.commit()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def call(self, path, data=None):
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode() if data is not None else None, headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=20) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_get_endpoints_shapes(self):
        code, s = self.call("/api/autotune")
        self.assertEqual(code, 200)
        for k in ("settings", "mode", "last_run", "next_run", "inbox", "pending_cards", "observing", "muted", "badge", "tokens_spent", "phase_target", "param_version"):
            self.assertIn(k, s)
        self.assertEqual(s["mode"], "approval")
        code, h = self.call("/api/autotune/health?days=7")
        self.assertEqual(code, 200)
        for k in ("tiles", "series", "markers", "provisional", "ladder", "slo", "phase_target"):
            self.assertIn(k, h)
        code, lad = self.call("/api/autotune/ladder")
        self.assertEqual({"roles", "phase", "target", "next_phase"} <= set(lad), True)
        self.assertEqual(lad["roles"][0]["step"] in (1, 2, 3, 4), True)
        code, rc = self.call("/api/autotune/recipes")
        self.assertEqual(set(rc) >= {"active", "proposed", "demoted", "code_rule_suggestions", "cache"}, True)
        code, rg = self.call("/api/autotune/registry")
        self.assertTrue(any(x["key"] == "limits.slo_start_ms" and x["frozen"] for x in rg["entries"]))
        code, hi = self.call("/api/autotune/history?page=1&per=5")
        self.assertEqual((code, hi["page"]), (200, 1))
        code, c = self.call("/api/autotune/cards?quiet=1")
        self.assertEqual((code, c["cards"]), (200, []))

    def test_config_validation_and_preset(self):
        code, r = self.call("/api/autotune/config", {"mode": "bogus"})
        self.assertEqual((code, r["error"]), (400, "invalid"))
        code, r = self.call("/api/autotune/config", {"mode": "automatic", "lang": "en"})   # la UI añade «lang» a todo POST
        self.assertEqual(code, 200, r)
        code, r = self.call("/api/autotune/config", {"mode": "approval"})
        code, r = self.call("/api/autotune/config", {"notify": "detailed"})
        self.assertEqual((code, r["settings"]["card_style"]), (200, "each"))
        code, r = self.call("/api/autotune/config", {"notify": "balanced"})
        self.assertEqual(r["settings"]["card_style"], "digest")

    def test_run_change_versions_flow(self):
        with app.AT.store.lock, app.AT.store.db:   # en el discover completo otro módulo importa app antes y comparte la base: nada de cooldown ni cambios abiertos heredados
            app.AT.store.db.execute("DELETE FROM tune_changes WHERE key='router.max_tokens'")
        self.call("/api/autotune/config", {"mode": "approval", "llm": "off", "card_min_risk": "low"})
        import time
        for _ in range(100):                                     # una prueba anterior pudo lanzar una pasada con «Run autotune»
            if not app.AT.running:
                break
            time.sleep(0.05)
        code, r = self.call("/api/autotune/run", {"force": True})
        self.assertEqual(code, 200)
        self.assertTrue(r["started"], r)
        import time
        for _ in range(100):
            if not app.AT.running:
                break
            time.sleep(0.05)
        code, s = self.call("/api/autotune")
        self.assertTrue(s["inbox"], s)
        card = next(c for c in s["inbox"] if c["key"] == "router.max_tokens")
        self.assertEqual((card["from"], card["to"], card["risk"]), (0, 1350, "low"))
        code, r = self.call("/api/autotune/change", {"id": card["id"], "action": "approve"})
        self.assertEqual((code, r["change"]["state"]), (200, "observing"))
        self.assertEqual(r["change"]["observe"]["total"], 50)
        v = r["param_version"]
        code, vs = self.call("/api/autotune/versions?page=1&per=5")
        self.assertEqual(vs["versions"][0]["author"], "R3")
        code, imp = self.call(f"/api/autotune/versions/{v}/impact")
        self.assertEqual((code, imp["version"]), (200, v))
        self.assertIn("goodput", imp["metrics"])
        self.assertEqual(self.call("/api/autotune/versions/9999/impact")[0], 404)
        code, r = self.call("/api/autotune/versions/label", {"n": v, "label": "good for latin"})
        self.assertEqual(code, 200)
        self.assertEqual(paramversions.get(v)["label"], "good for latin")
        self.assertEqual(self.call("/api/autotune/versions/label", {"n": 9999, "label": "x"})[0], 404)
        code, r = self.call("/api/autotune/change", {"id": card["id"], "action": "undo"})
        self.assertEqual((code, r["change"]["state"]), (200, "reverted"))
        self.assertEqual(paramversions.current()["author"], "undo")
        self.assertEqual(self.call("/api/autotune/change", {"id": card["id"], "action": "bogus"})[0], 400)
        self.assertEqual(self.call("/api/autotune/change", {"id": "zzz", "action": "approve"})[0], 404)
        code, h = self.call("/api/autotune/history")
        self.assertTrue(any(c["state"] == "reverted" for c in h["changes"]))

    def test_registry_set_and_frozen_refused(self):
        self.assertEqual(self.call("/api/autotune/registry", {"key": "limits.slo_start_ms", "value": 1})[0], 403)
        self.assertEqual(self.call("/api/autotune/registry", {"key": "limits.lm_conf", "value": 5})[0], 400)
        code, r = self.call("/api/autotune/registry", {"key": "limits.lm_conf", "value": 0.9})
        self.assertEqual(code, 200)
        self.assertEqual(paramversions.current()["author"], "user")
        code, r = self.call("/api/autotune/reset", {"key": "limits.lm_conf"})
        self.assertEqual(paramversions.current()["author"], "reset")

    def test_chat_phrases_never_reach_the_llm(self):
        code, r = self.call("/api/chat", {"messages": [{"role": "user", "content": "Undo last tune"}], "session": {}, "lang": "en"})
        self.assertEqual(code, 200)
        self.assertTrue(r["local"])
        self.assertIn("mensaje", r)
        code, r = self.call("/api/chat", {"messages": [{"role": "user", "content": "ejecuta autotune"}], "session": {}, "lang": "es"})
        self.assertEqual(r["autotune"], {"kind": "run"})

    def test_feedback_endpoint(self):
        self.assertEqual(self.call("/api/autotune/feedback", {"request_id": "nope", "signal": "undo"})[0], 404)
        self.assertEqual(self.call("/api/autotune/feedback", {"request_id": "nope", "signal": "x"})[0], 400)

    def test_agents_proposal_endpoint_still_works_and_mirrors(self):
        ev = app.AGENTS.record("r-1", {"specialist": "acordes_melodia", "dept": "armonia", "who": "specialist", "confidence": 0.9}, None, [], "texto")
        p = app.AGENTS._add_proposal(load_cfg(), "acordes_melodia", "haiku", "local", "5 aciertos", "try_local")
        app.AT.mirror_proposal({**p, "status": "pending"})
        code, r = self.call("/api/agents/proposal", {"id": p["id"], "action": "approve"})
        self.assertEqual(code, 200)
        self.assertEqual(load_cfg()["agents"]["roles"]["acordes_melodia"]["engines"][0], "local")
        self.assertEqual(paramversions.current()["author"], "R1")
        ch = [c for c in app.AT.store.list(per=100)["changes"] if c["legacy_id"] == p["id"]][0]
        self.assertEqual(ch["status"], "applied")
        code, r = self.call("/api/agents/proposal", {"id": p["id"], "action": "revert"})
        self.assertEqual(paramversions.current()["author"], "undo")
        self.assertEqual(app.AT.store.get(ch["id"])["status"], "reverted")
        self.assertEqual(self.call("/api/agents/proposal", {"id": "nope", "action": "approve"})[0], 404)
        self.assertTrue(ev)


def load_cfg():
    return app.load_config()


if __name__ == "__main__":
    unittest.main()
