"""0.27 «Recuperar mejor»: suelo absoluto, memorias y casos por relevancia, rastro de recuperación en el registro.
Ejecuta: python3 -m unittest tests.test_rag_trace"""
import importlib.util
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
import knowledge_store as ks  # noqa: E402
import ledger  # noqa: E402
import memory  # noqa: E402
import plugins  # noqa: E402
import router  # noqa: E402
import skills  # noqa: E402


def _bench():
    spec = importlib.util.spec_from_file_location("knowledge_bench", os.path.join(ROOT, "tools", "knowledge_bench.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class GateTest(unittest.TestCase):
    """La puerta de la 0.27 sobre las ~100 consultas: Recall@5 no peor que la línea base de la 0.26.3 y menos texto
    de skills en lo que no es música."""
    BASE_RECALL5, BASE_COVERAGE, BASE_OOD_CLEAN = 90.4, 95.9, 40.9   # medidos con el código de la 0.26.3

    def test_gate(self):
        b = _bench()
        tmp = tempfile.mkdtemp()
        plugins.PLUGIN_DIR = os.path.join(tmp, "np")
        skills.USER_DIR = os.path.join(tmp, "nu")
        ks.configure(os.path.join(tmp, "b.sqlite"))
        with open(b.GOLD, encoding="utf-8") as f:
            gold = json.load(f)["queries"]
        self.assertGreaterEqual(len(gold), 95)
        r = b.run_mode("D", "smart", gold, {"skills": {}})
        self.assertGreaterEqual(r["recall5"], self.BASE_RECALL5)
        self.assertGreaterEqual(r["coverage"], self.BASE_COVERAGE)
        self.assertEqual(r["critical_fail"], [])
        self.assertGreaterEqual(r["ood_clean_pct"], 80.0)
        self.assertGreater(r["ood_clean_pct"], self.BASE_OOD_CLEAN)
        ks.close()


class FloorMetaTest(unittest.TestCase):
    def test_bypassed_floor_is_reported(self):
        tmp = tempfile.mkdtemp()
        plugins.PLUGIN_DIR = os.path.join(tmp, "np")
        skills.USER_DIR = os.path.join(tmp, "nu")
        ks.configure(os.path.join(tmp, "b.sqlite"))
        skills.select({"skills": {}}, "snare", "", ())      # una palabra de música: puntúa poco pero no se corta
        m = skills.last_meta()
        self.assertFalse(m["below_floor"])
        self.assertTrue(m["floor_bypassed"] or m["top_score"] >= m["abs_floor"])
        skills.select({"skills": {}}, "cuál es la capital de Francia", "", ())
        self.assertFalse(skills.last_meta().get("floor_bypassed"))
        ks.close()


class MemoryRelevanceTest(unittest.TestCase):
    def setUp(self):
        self.m = memory.Store(os.path.join(tempfile.mkdtemp(), "m.db"))
        self.old = memory.BUDGET_TOKENS

    def tearDown(self):
        memory.BUDGET_TOKENS = self.old

    def add(self, text, scope="global", key="", **kw):
        return self.m.add(text, scope, key, source="manual", auto_approve=True, by="user", **kw)

    def test_old_but_relevant_memory_beats_recent_irrelevant_ones(self):
        self.add("Nunca uses reverb largo en el bombo")
        for i in range(15):
            self.add(f"Me gusta el color azul número {i} en la interfaz")
        ids = [m["text"] for m in self.m.relevant("", "", "", text="quita la reverb del bombo")]
        self.assertTrue(any("reverb" in t for t in ids))
        self.assertLess(len(ids), 6)   # no manda las 12 más recientes

    def test_song_and_course_always_and_recent_fallback(self):
        self.add("Esta canción va en re menor", "song", "p1")
        for i in range(5):
            self.add(f"preferencia general {i}")
        got = self.m.relevant("p1", "", "", text="hazlo mejor")
        self.assertEqual([m["_why"] for m in got].count("scope"), 1)
        self.assertEqual([m["_why"] for m in got].count("recent"), memory.MIN_RECENT)

    def test_budget_caps_tokens(self):
        memory.BUDGET_TOKENS = 40
        for i in range(10):
            self.add(f"el bajo cumbia nunca sincopado variante {i} " + "x" * 60)
        got = self.m.relevant("", "", "", text="bajo de cumbia")
        self.assertLessEqual(sum(max(1, len(m["text"]) // 3) for m in got), 40)

    def test_index_follows_changes(self):
        m = self.add("el güiro suena seco")
        self.assertEqual(len(self.m.relevant("", "", "", text="güiro")), 1)
        self.m.delete(m["id"])
        self.add("la clave va en 3-2")
        self.assertTrue(any("clave" in x["text"] for x in self.m.relevant("", "", "", text="clave")))

    def test_edited_text_in_place_reindexes(self):
        self.add("el güiro suena seco")
        self.assertEqual(len(self.m.relevant("", "", "", text="güiro")), 1)
        with self.m.lock, self.m.db:   # como hace la sincronización: cambia el texto sin tocar `updated`
            self.m.db.execute("UPDATE memories SET text = 'la clave va en tres dos' ")
        self.assertTrue(any("clave" in x["text"] for x in self.m.relevant("", "", "", text="clave")))

    def test_same_length_case_edit_reindexes(self):
        self.m.add_case({"title": "t", "problem": "bass clashes kick", "before": "a", "after": "b", "why": "x"})
        self.assertTrue(self.m.cases_for("bass kick"))
        with self.m.lock, self.m.db:
            self.m.db.execute("UPDATE cases SET data = REPLACE(data, 'bass clashes kick', 'snare clashes hats')")
        self.assertEqual(self.m.cases_for("bass kick"), [])
        self.assertTrue(self.m.cases_for("snare clashes hats"))

    def test_cases_ranked_and_private(self):
        for t, p in (("Bajo pisa el bombo", "el bajo choca con el bombo en el estribillo"),
                     ("Hi-hat cansino", "los hi-hats repiten sin variación")):
            self.m.add_case({"title": t, "problem": p, "before": "d1 $ s \"bd\"", "after": "d1 $ s \"bd*2\"", "why": "respira", "genre": "cumbia"})
        got = self.m.cases_for("el bajo choca con el bombo", "cumbia")
        self.assertEqual(got[0]["title"], "Bajo pisa el bombo")
        self.assertEqual(self.m.cases_for("receta de tortilla"), [])


class LedgerTraceTest(unittest.TestCase):
    def test_steps_and_local_p95_are_stored(self):
        d = tempfile.mkdtemp()
        led = ledger.Ledger(os.path.join(d, "e", "e.db"), "0.27.0")
        mon = router.Monitor(on_done=led.record)
        r = mon.start("baja el bombo")
        r.begin("rules")
        r.end("rules", "pass", reason="no local rule matched")
        r.note("memories", sent=[{"id": 3, "scope": "global", "why": "match", "score": 1.2, "text": "nunca reverb"}])
        r.note("skills", sent=[{"id": 845, "skill": "music-composition", "file": "x.md", "heading": "A › B", "lines": [1, 9], "score": 12.3}],
               top_score=12.3, floor=10.0, below_floor=False)
        r.begin("llm")
        r.add_tokens("llm", 900, 100, 600)
        r.end("llm", "hit")
        r.finish()
        row = led.get(r.id)
        self.assertEqual([s["kind"] for s in row["steps"]], ["parser", "memories", "skills"])
        self.assertEqual(row["steps"][2]["sent"][0]["id"], 845)
        self.assertIsNotNone(row["local_ms"])
        self.assertIsNotNone(led.baseline()[0]["local_ms_p95"])
        self.assertIsNone(led.get("nope"))

    def test_old_database_is_migrated(self):
        import sqlite3
        d = tempfile.mkdtemp()
        path = os.path.join(d, "e.db")
        db = sqlite3.connect(path)
        db.execute("CREATE TABLE executions(id TEXT PRIMARY KEY, ts REAL NOT NULL, version TEXT, text TEXT, answered_by TEXT, total_ms INTEGER, "
                   "llm_calls INTEGER, tokens_in INTEGER, tokens_out INTEGER, tokens_cached INTEGER, provider TEXT, layers TEXT)")
        db.execute("INSERT INTO executions VALUES('a',1,'0.26.0','hola','rules',5,0,NULL,NULL,NULL,NULL,'{}')")
        db.commit()
        db.close()
        led = ledger.Ledger(path, "0.27.0")
        self.assertEqual(led.get("a")["steps"], [])
        self.assertEqual(len(led.recent()), 1)


if __name__ == "__main__":
    unittest.main()
