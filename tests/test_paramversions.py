"""Autotune etapa A: versiones de parámetros, sellado de peticiones y exportación v2.
Ejecuta: python3 -m unittest tests.test_paramversions"""
import json
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import agentquality  # noqa: E402
import aiexport  # noqa: E402
import backup  # noqa: E402
import ledger  # noqa: E402
import paramversions as pv  # noqa: E402
import paths  # noqa: E402
import tunables  # noqa: E402


class Versions(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.st = pv.Store(os.path.join(self.d, "autotune", "autotune.db"), "0.38.3")
        self.cfg = {}

    def test_create_only_on_change(self):
        v1 = self.st.record_cfg(self.cfg, "migration", "baseline")
        self.assertEqual((v1["n"], v1["parent"]), (1, None))
        self.assertIsNone(self.st.record_cfg(self.cfg))   # sin cambios
        tunables.set(self.cfg, "limits.lm_conf", 0.9)
        v2 = self.st.record_cfg(self.cfg, "R3", "raise")
        self.assertEqual((v2["n"], v2["parent"], v2["author"], v2["app_version"]), (2, 1, "R3", "0.38.3"))
        self.assertEqual(v2["diff"], {"limits.lm_conf": [0.8, 0.9]})
        self.assertEqual(self.st.current_n(), 2)
        self.assertEqual(len(v2["hash"]), 12)
        self.assertNotEqual(v1["hash"], v2["hash"])

    def test_snapshot_has_only_tunables(self):
        cfg = {"openai": {"api_key": "sk-secret"}, "github": {"token": "ghp_x"}}
        v = self.st.record_cfg(cfg)
        blob = json.dumps(v)
        self.assertNotIn("sk-secret", blob)
        self.assertNotIn("ghp_x", blob)
        self.assertEqual(set(v["snapshot"]), set(tunables.snapshot({})))

    def test_restore_is_new_version_append_only(self):
        self.st.record_cfg(self.cfg)                       # v1
        tunables.set(self.cfg, "router.index_hits", 5)
        self.st.record_cfg(self.cfg, "user")               # v2
        tunables.set(self.cfg, "router.index_hits", 7)
        self.st.record_cfg(self.cfg, "user")               # v3
        v4 = self.st.restore(1, self.cfg, "undo")
        self.assertEqual(v4["n"], 4)
        self.assertEqual(v4["parent"], 3)
        self.assertEqual(v4["message"], "restore v1")
        self.assertEqual(tunables.get(self.cfg, "router.index_hits"), 3)
        self.assertEqual(v4["snapshot"], self.st.get(1)["snapshot"])
        self.assertEqual(self.st.get(2)["snapshot"]["router.index_hits"], 5)   # nada reescrito
        self.assertIsNone(self.st.restore(99, self.cfg))
        self.assertIsNone(self.st.restore(1, self.cfg))    # ya igual: sin versión nueva

    def test_diff_and_list_and_label(self):
        self.st.record_cfg(self.cfg)
        tunables.set(self.cfg, "limits.skills_loaded", 3)
        self.st.record_cfg(self.cfg)
        tunables.set(self.cfg, "limits.rag_simple", 2500)
        self.st.record_cfg(self.cfg)
        self.assertEqual(self.st.diff(1, 3), {"limits.skills_loaded": [2, 3], "limits.rag_simple": [2000, 2500]})
        self.assertEqual(self.st.diff(3, 1)["limits.skills_loaded"], [3, 2])
        self.assertIsNone(self.st.diff(1, 9))
        page = self.st.list_versions(1, 2)
        self.assertEqual((page["total"], [x["n"] for x in page["versions"]], page["current"]), (3, [3, 2], 3))
        self.assertNotIn("snapshot", page["versions"][0])
        self.assertEqual([x["n"] for x in self.st.list_versions(2, 2)["versions"]], [1])
        self.assertTrue(self.st.label(2, "good for latin"))
        self.assertEqual(self.st.get(2)["label"], "good for latin")
        self.assertFalse(self.st.label(99, "x"))

    def test_survives_reopen(self):
        self.st.record_cfg(self.cfg)
        tunables.set(self.cfg, "ai_timeout", 400)
        self.st.record_cfg(self.cfg)
        again = pv.Store(os.path.join(self.d, "autotune", "autotune.db"))
        self.assertEqual(again.current_n(), 2)

    def test_module_helpers_without_store(self):
        old = pv.STORE
        pv.STORE = None
        try:
            self.assertEqual(pv.current_n(), 0)
            self.assertIsNone(pv.record_cfg({}))
            self.assertEqual(pv.list_versions()["total"], 0)
            self.assertEqual(pv.all_versions(), [])
        finally:
            pv.STORE = old

    def test_backup_includes_autotune_and_agents_dbs(self):
        folders = {f: os.path.basename(p) for f, p in backup.DBS}
        self.assertEqual(folders["autotune"], "autotune.db")
        self.assertEqual(folders["agents"], "agents.db")
        self.assertEqual(paths.AUTOTUNE_DB[-len("autotune/autotune.db"):], "autotune/autotune.db")


class Stamping(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.old = pv.STORE
        pv.init(os.path.join(self.d, "at.db"), "t")

    def tearDown(self):
        pv.STORE = self.old

    def _legacy_ledger(self, path):
        db = sqlite3.connect(path)
        db.executescript("CREATE TABLE executions(id TEXT PRIMARY KEY, ts REAL NOT NULL, version TEXT, text TEXT, answered_by TEXT, total_ms INTEGER,"
                         "llm_calls INTEGER, tokens_in INTEGER, tokens_out INTEGER, tokens_cached INTEGER, provider TEXT, layers TEXT, steps TEXT, local_ms INTEGER);"
                         "INSERT INTO executions(id,ts,version,text,answered_by) VALUES('old1',1e9,'0.30','hola','rules');")
        db.commit()
        db.close()

    def test_ledger_migration_backs_up_first_and_keeps_old_rows_as_v0(self):
        p = os.path.join(self.d, "e", "executions.db")
        os.makedirs(os.path.dirname(p))
        self._legacy_ledger(p)
        calls = []
        led = ledger.Ledger(p, "0.38.3", on_migrate=lambda: calls.append(sqlite3.connect(p).execute("PRAGMA table_info(executions)").fetchall()))
        self.assertEqual(len(calls), 1)
        self.assertNotIn("param_version", [c[1] for c in calls[0]])   # la copia se hizo ANTES de añadir la columna
        self.assertIn("param_version", [r[1] for r in led.db.execute("PRAGMA table_info(executions)")])
        self.assertIsNone(led.db.execute("SELECT param_version FROM executions WHERE id='old1'").fetchone()[0])   # NULL = v0
        ledger.Ledger(p, "0.38.3", on_migrate=lambda: calls.append(1))   # segunda apertura: ya migrada
        self.assertEqual(len(calls), 1)

    def test_ledger_fresh_db_needs_no_backup(self):
        calls = []
        ledger.Ledger(os.path.join(self.d, "new", "e.db"), "x", on_migrate=lambda: calls.append(1))
        self.assertEqual(calls, [])

    def test_ledger_and_events_are_stamped(self):
        import router
        led = ledger.Ledger(os.path.join(self.d, "l.db"), "t")
        ag = agentquality.Store(os.path.join(self.d, "a.db"))
        mon = router.Monitor(on_done=led.record)
        cfg = {}
        pv.record_cfg(cfg)   # baseline v1
        tunables.set(cfg, "limits.lm_conf", 0.9)
        pv.record_cfg(cfg, "user")   # v2
        led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by) VALUES('x',1,'t','t','rules')")
        r2 = mon.start("otra")
        led.record(r2)
        ag.record("rq", {"specialist": "bombo_caja", "dept": "ritmo", "who": "specialist"}, None, [])
        self.assertEqual(led.db.execute("SELECT param_version FROM executions WHERE id=?", (r2.public()["id"],)).fetchone()[0], 2)
        self.assertEqual(ag.db.execute("SELECT param_version FROM events").fetchone()[0], 2)
        self.assertIsNone(led.db.execute("SELECT param_version FROM executions WHERE id='x'").fetchone()[0])

    def test_agents_db_migration(self):
        p = os.path.join(self.d, "a", "agents.db")
        os.makedirs(os.path.dirname(p))
        db = sqlite3.connect(p)
        db.executescript("CREATE TABLE events(id TEXT PRIMARY KEY, ts REAL NOT NULL, request_id TEXT, role TEXT, dept TEXT, engine TEXT, who TEXT, reason TEXT,"
                         "confidence REAL, tracks TEXT, params TEXT, text TEXT, tokens_in INTEGER, tokens_out INTEGER, free_tokens INTEGER,"
                         "escalated INTEGER DEFAULT 0, schema_ok INTEGER DEFAULT 1, ms INTEGER, applied INTEGER DEFAULT 0, net INTEGER DEFAULT 0);"
                         "INSERT INTO events(id,ts,role) VALUES('e1',1,'bombo_caja');")
        db.commit()
        db.close()
        calls = []
        st = agentquality.Store(p, on_migrate=lambda: calls.append(1))
        self.assertEqual(calls, [1])
        self.assertIsNone(st.db.execute("SELECT param_version FROM events WHERE id='e1'").fetchone()[0])


class ExportV2(unittest.TestCase):
    def test_v2_files_and_fields(self):
        d = tempfile.mkdtemp()
        old = pv.STORE
        st = pv.init(os.path.join(d, "at.db"), "0.38.3")
        try:
            cfg = {}
            st.record_cfg(cfg, "migration", "baseline")
            tunables.set(cfg, "limits.lm_conf", 0.9)
            st.record_cfg(cfg, "R3", "raise lm_conf")
            led = ledger.Ledger(os.path.join(d, "l.db"), "0.38.3")
            ag = agentquality.Store(os.path.join(d, "a.db"))
            led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,layers,param_version) VALUES('a',?,'0.38.3','x','rules','{}',2)", (__import__("time").time(),))
            led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,layers) VALUES('b',?,'0.37','y','rules','{}')", (__import__("time").time(),))
            led.db.commit()
            files, s = aiexport.build(led, ag, {}, 30, "full", "0.38.3", tune_changes=[{"id": "t1", "ts": 1.7e9, "key": "limits.lm_conf", "old": 0.8, "new": 0.9}])
            self.assertEqual(aiexport.FORMAT_VERSION, 2)
            self.assertEqual(s["format"], 2)
            self.assertIn("formato 2", files["ai-usage/FORMAT.md"])
            self.assertIn("param-versions.jsonl", files["ai-usage/FORMAT.md"])
            rows = {r["id"]: r for r in map(json.loads, files["ai-usage/requests.jsonl"].splitlines())}
            self.assertEqual((rows["a"]["param_version"], rows["b"]["param_version"]), (2, 0))   # v1 antiguas = v0
            versions = list(map(json.loads, files["ai-usage/param-versions.jsonl"].splitlines()))
            self.assertEqual([v["n"] for v in versions], [1, 2])
            self.assertEqual(versions[1]["diff"], {"limits.lm_conf": [0.8, 0.9]})
            self.assertEqual(versions[1]["author"], "R3")
            self.assertIn("snapshot", versions[1])
            tc = list(map(json.loads, files["ai-usage/tune-changes.jsonl"].splitlines()))
            self.assertEqual(tc[0]["key"], "limits.lm_conf")
            self.assertTrue(tc[0]["ts"].endswith("Z") or "T" in tc[0]["ts"])
            # los lectores de v1 siguen viendo los campos de siempre
            for k in ("id", "ts", "engine", "tokens_in", "layers"):
                self.assertIn(k, rows["a"])
            self.assertEqual((s["param_versions"], s["tune_changes"]), (2, 1))
        finally:
            pv.STORE = old


if __name__ == "__main__":
    unittest.main()
