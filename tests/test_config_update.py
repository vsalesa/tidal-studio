"""0.38.4: lectura-modificación-escritura de config.json bajo un solo cerrojo; migraciones idempotentes; sin secretos en exportaciones.
Ejecuta: python3 -m unittest tests.test_config_update"""
import json
import os
import sqlite3
import sys
import tempfile
import threading
import types
import unittest

TMP = tempfile.mkdtemp()
os.environ["TIDAL_STUDIO_USERDATA"] = TMP
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import app  # noqa: E402
app.ARGS = types.SimpleNamespace(allow_remote=False, port_file="", insecure_ssl=False, check=False)
import agentquality  # noqa: E402
import aiexport  # noqa: E402
import ledger  # noqa: E402
import paramversions  # noqa: E402
import tunables  # noqa: E402
from autotune_helpers import Env  # noqa: E402

SECRETS = ("sk-SECRET-openai", "sk-ant-SECRET", "ghp_SECRET", "SECRET-freesound")


class ConfigRace(unittest.TestCase):
    def test_parallel_updates_lose_nothing(self):
        N = 40
        errs = []

        def worker(i):
            try:
                app.update_config(lambda c: c.setdefault("race", {}).__setitem__(f"k{i}", i), "user", f"w{i}")
            except Exception as e:  # noqa: BLE001
                errs.append(e)
        ts = [threading.Thread(target=worker, args=(i,)) for i in range(N)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(errs, [])
        self.assertEqual(app.load_config()["race"], {f"k{i}": i for i in range(N)})

    def test_user_save_and_autotune_writers_do_not_overwrite_each_other(self):
        eng = app.AT
        if eng is None:
            self.skipTest("sin disco escribible")
        N = 15
        errs = []

        def user(i):
            try:
                app.update_config(lambda c: c.setdefault("race2", {}).__setitem__(f"u{i}", i), "user", "settings")
            except Exception as ex:  # noqa: BLE001
                errs.append(ex)

        def tune(i):
            try:
                eng.mute(f"R{i}-key")
                eng.unmute("never-there")
                eng.set_config({"max_changes_per_run": 1 + i % 3})
            except Exception as ex:  # noqa: BLE001
                errs.append(ex)
        ts = [threading.Thread(target=user, args=(i,)) for i in range(N)] + [threading.Thread(target=tune, args=(i,)) for i in range(N)]
        [t.start() for t in ts]
        [t.join() for t in ts]
        self.assertEqual(errs, [])
        cfg = app.load_config()
        self.assertEqual(set(cfg["race2"]), {f"u{i}" for i in range(N)})              # ningún guardado del usuario se perdió
        self.assertEqual({m.partition("|")[0] for m in cfg["autotune"]["muted"]}, {f"R{i}-key" for i in range(N)})   # ni silenciados de Autotune

    def test_abort_saves_nothing(self):
        before = app.load_config().get("race3")

        def boom(c):
            c["race3"] = "x"
            raise app.ConfigAbort("no")
        self.assertEqual(app.update_config(boom), "no")
        self.assertEqual(app.load_config().get("race3"), before)
        with self.assertRaises(ValueError):
            app.update_config(lambda c: (_ for _ in ()).throw(ValueError("bad")))

    def test_reentrant_with_save_config(self):
        app.update_config(lambda c: app.save_config(c, "user", "nested"))   # no se bloquea

    def test_save_keys_only_replaces_given_sections(self):
        app.update_config(lambda c: c.__setitem__("sec_a", {"v": 1}))
        stale = app.load_config()
        app.update_config(lambda c: c.__setitem__("sec_a", {"v": 2}))
        stale["sec_b"] = {"v": 9}
        app.save_keys(stale, ["sec_b"])
        cfg = app.load_config()
        self.assertEqual((cfg["sec_a"], cfg["sec_b"]), ({"v": 2}, {"v": 9}))


class Idempotent(unittest.TestCase):
    def test_baseline_twice_is_one_version(self):
        d = tempfile.mkdtemp()
        old = paramversions.STORE
        try:
            paramversions.init(os.path.join(d, "at.db"), "t")
            self.assertIsNotNone(paramversions.ensure_baseline({}))
            self.assertIsNone(paramversions.ensure_baseline({}))
            paramversions.init(os.path.join(d, "at.db"), "t")   # reabrir
            self.assertIsNone(paramversions.ensure_baseline({}))
            self.assertEqual(paramversions.current_n(), 1)
        finally:
            paramversions.STORE = old

    def test_agents_and_ledger_migrations_run_once(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "a.db")
        db = sqlite3.connect(p)
        db.executescript("CREATE TABLE events(id TEXT PRIMARY KEY, ts REAL NOT NULL, request_id TEXT, role TEXT, dept TEXT, engine TEXT, who TEXT, reason TEXT,"
                         "confidence REAL, tracks TEXT, params TEXT, text TEXT, tokens_in INTEGER, tokens_out INTEGER, free_tokens INTEGER,"
                         "escalated INTEGER DEFAULT 0, schema_ok INTEGER DEFAULT 1, ms INTEGER, applied INTEGER DEFAULT 0, net INTEGER DEFAULT 0);"
                         "INSERT INTO events(id,ts,role) VALUES('e1',1,'x');")
        db.commit()
        db.close()
        calls = []
        agentquality.Store(p, on_migrate=lambda: calls.append(1))
        agentquality.Store(p, on_migrate=lambda: calls.append(1))
        self.assertEqual(calls, [1])
        lp = os.path.join(d, "l.db")
        ledger.Ledger(lp, "t")
        calls2 = []
        ledger.Ledger(lp, "t", on_migrate=lambda: calls2.append(1))
        self.assertEqual(calls2, [])

    def test_proposal_migration_second_run_is_noop(self):
        e = Env()
        e.agents.db.execute("INSERT INTO proposals(id,ts,role,from_engine,to_engine,reason,kind,status) VALUES('p1',1,'bombo_caja','claude','local','r','try_local','pending')")
        e.agents.db.commit()
        calls = []
        self.assertEqual(e.store.migrate_proposals(e.agents, lambda: calls.append(1), "t"), 1)
        self.assertEqual(e.store.migrate_proposals(e.agents, lambda: calls.append(1), "t"), 0)
        self.assertEqual(calls, [1])
        self.assertEqual(e.store.db.execute("SELECT COUNT(*) FROM tune_changes WHERE legacy_id='p1'").fetchone()[0], 1)


class NoSecrets(unittest.TestCase):
    CFG = {"openai": {"api_key": SECRETS[0]}, "anthropic": {"api_key": SECRETS[1]}, "github": {"token": SECRETS[2]},
           "samples": {"freesound_key": SECRETS[3]}, "data_repo": {"token": SECRETS[2]}}

    def test_param_versions_and_export_contain_no_secrets(self):
        d = tempfile.mkdtemp()
        old = paramversions.STORE
        try:
            st = paramversions.init(os.path.join(d, "at.db"), "t")
            cfg = json.loads(json.dumps(self.CFG))
            st.record_cfg(cfg, "migration", "baseline")
            tunables.set(cfg, "limits.lm_conf", 0.9)
            st.record_cfg(cfg, "user", "x")
            blob = json.dumps(st.all_versions())
            led = ledger.Ledger(os.path.join(d, "l.db"), "t")
            ag = agentquality.Store(os.path.join(d, "a.db"))
            led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,layers) VALUES('a',?,'t','mi clave es sk-SECRET-openai','rules','{}')", (__import__("time").time(),))
            led.db.commit()
            files, summ = aiexport.build(led, ag, cfg, 30, "full", "t")
            blob += json.dumps(summ) + "\n".join(files.values())
            for s in SECRETS[1:]:
                self.assertNotIn(s, blob)
            self.assertNotIn("sk-SECRET-openai", blob)   # ni siquiera la clave escrita en un mensaje
        finally:
            paramversions.STORE = old

    def test_tunable_snapshot_has_no_secret_keys(self):
        snap = tunables.snapshot(json.loads(json.dumps(self.CFG)))
        self.assertNotIn("SECRET", json.dumps(snap))


if __name__ == "__main__":
    unittest.main()
