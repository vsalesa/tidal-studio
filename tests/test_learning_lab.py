"""0.30: Learning Lab — pruebas (evidencia) de cada candidata, duplicadas fusionadas y puerta «nada se activa sin aprobación».
Ejecuta: python3 -m unittest tests.test_learning_lab"""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import memory  # noqa: E402


class LabTest(unittest.TestCase):
    def setUp(self):
        self.m = memory.Store(os.path.join(tempfile.mkdtemp(), "memory.db"))

    def test_gate_nothing_activates_without_approval(self):
        r = self.m.add("Prefiero el bajo muy grave", "global", source="chat", clear=True, auto_approve=False, by="maestro", excerpt="prefiero el bajo muy grave")
        self.assertEqual((r["status"], r["auto"]), ("pending", 0))
        self.assertEqual(self.m.lab()["funnel"]["approved"], 0)
        self.assertEqual(self.m.relevant("x", "", "", 20), [])

    def test_evidence_is_kept_per_candidate(self):
        r = self.m.add("Prefiero los hats suaves", "global", source="chat", by="maestro", excerpt="hazlos más suaves", song_id="s1")
        self.m.add("Prefiero los hats suaves", "global", source="chat", by="maestro", excerpt="otra vez suaves", song_id="s2")
        ev = self.m.evidence_of(r["id"])
        self.assertEqual([e["excerpt"] for e in ev], ["otra vez suaves", "hazlos más suaves"])
        lab = self.m.lab()
        self.assertEqual(lab["candidates"][0]["evidence"], 2)
        self.assertEqual(len(lab["candidates"][0]["evidence_rows"]), 2)
        self.assertEqual(lab["funnel"]["observed"], 2)

    def test_near_duplicate_reinforces_instead_of_duplicating(self):
        a = self.m.add("Quiero el bombo muy seco y corto", "global", source="chat", by="maestro")
        b = self.m.add("Quiero el bombo seco y corto siempre", "global", source="chat", by="maestro")
        self.assertEqual(a["id"], b["id"])
        self.assertEqual(self.m.stats()["pending"], 1)
        self.assertEqual(self.m.memories()[0]["evidence"], 2)

    def test_negation_is_never_a_duplicate(self):
        a = self.m.add("Quiero reverb larga en la caja", "global", source="chat", by="maestro")
        b = self.m.add("Nunca quiero reverb larga en la caja", "global", source="chat", by="maestro")
        self.assertNotEqual(a["id"], b["id"])

    def test_scopes_are_not_mixed(self):
        a = self.m.add("Bajo grave y redondo", "genre", "house", source="chat", by="maestro")
        b = self.m.add("Bajo grave y redondo", "genre", "salsa", source="chat", by="maestro")
        self.assertNotEqual(a["id"], b["id"])

    def test_suggested_duplicates_and_merge_with_undo(self):
        a = self.m.add("Las cajas con mucha reverb y eco", "global", source="manual")
        b = self.m.add("Quiero la caja con reverb larga", "global", source="chat", by="maestro")
        self.assertNotEqual(a["id"], b["id"])
        dups = self.m.duplicates()
        self.assertEqual(len(dups), 1)
        self.assertEqual((dups[0]["keep"], dups[0]["drop"]), (a["id"], b["id"]))   # se conserva la aprobada
        kept = self.m.merge(a["id"], b["id"])
        self.assertEqual(kept["evidence"], 2)
        self.assertEqual(self.m.stats()["rejected"], 1)
        self.assertEqual(self.m.duplicates(), [])
        self.assertEqual(self.m.lab()["funnel"]["merged"], 1)
        entry = next(e for e in self.m.log() if e["action"] == "reject" and str(e["obj_id"]) == str(b["id"]))
        self.m.revert(entry["id"])
        self.assertEqual(self.m.stats()["pending"], 1)

    def test_merge_needs_two_different(self):
        a = self.m.add("Algo cualquiera sobre bombos", "global", source="manual")
        with self.assertRaises(ValueError):
            self.m.merge(a["id"], a["id"])

    def test_similarity_basics(self):
        self.assertGreaterEqual(memory.similarity("bajo grave y redondo", "bajo muy grave"), 0.75)
        self.assertEqual(memory.similarity("quiero reverb", "nunca quiero reverb"), 0.0)
        self.assertEqual(memory.similarity("", "algo"), 0.0)


if __name__ == "__main__":
    unittest.main()
