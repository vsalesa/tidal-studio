"""0.31: repositorio privado de datos. Puerta: restaurar TODO en otro ordenador, y nunca subir a un repositorio público.
Usa un GitHub falso en memoria (se sustituyen commit_files, read_folder y test de server/github.py).
Ejecuta: python3 -m unittest tests.test_datarepo"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import datarepo  # noqa: E402
import github  # noqa: E402
import ledger  # noqa: E402
import memory  # noqa: E402

CFG = {"github": {"token": "ghp_songs_token", "repo": "me/songs"},
       "data_repo": {"enabled": True, "repo": "me/data", "executions": True}}


class FakeGitHub:
    def __init__(self, private=True, exists=True, push=True):
        self.files, self.private, self.exists, self.push, self.commits = {}, private, exists, push, 0

    def install(self):
        self._old = (github.test, github.commit_files, github.read_folder)
        github.test = lambda cfg: {"login": "me", "repo_exists": self.exists, "private": self.private, "can_push": self.push}
        github.commit_files = self.commit
        github.read_folder = lambda cfg, folder: {p: t for p, t in self.files.items() if p.startswith(folder + "/")}
        return self

    def uninstall(self):
        github.test, github.commit_files, github.read_folder = self._old

    def commit(self, cfg, files, message, delete=()):
        assert cfg["github"]["repo"] == "me/data"
        before = dict(self.files)
        self.files.update(files)
        if self.files == before:
            return {"unchanged": True}
        self.commits += 1
        return {"sha": "abc", "commit_url": "https://github.com/me/data/commit/abc"}


def _computer():
    d = tempfile.mkdtemp()
    return memory.Store(os.path.join(d, "memory.db")), ledger.Ledger(os.path.join(d, "exec", "executions.db"), "0.31.0")


def _seed(mem, led):
    mem.add("Prefiero el bajo grave", "global", source="manual")
    mem.add("Quiero los hats suaves", "global", source="chat", by="maestro", excerpt="hazlos más suaves", song_id="s1")
    mem.add("Género house con bombo seco", "genre", "house", source="manual")
    with led.lock, led.db:
        for i in range(3):
            led.db.execute("INSERT INTO executions (id, ts, version, text, answered_by, total_ms, llm_calls) VALUES (?,?,?,?,?,?,?)",
                           (f"r{i}", 1000 + i, "0.31.0", f"petición {i}", "rules", 5, 0))


class DataRepoTest(unittest.TestCase):
    def setUp(self):
        self.gh = FakeGitHub().install()
        self.addCleanup(self.gh.uninstall)

    def test_check_requires_private_existing_writable(self):
        self.assertTrue(datarepo.check(CFG)["ok"])
        for kw, word in (({"private": False}, "NO es privado"), ({"exists": False}, "No encuentro"), ({"push": False}, "no puede escribir")):
            self.gh.private, self.gh.exists, self.gh.push = kw.get("private", True), kw.get("exists", True), kw.get("push", True)
            r = datarepo.check(CFG)
            self.assertFalse(r["ok"])
            self.assertIn(word, r["reason"])
        self.assertFalse(datarepo.check({"github": {}, "data_repo": {"repo": "me/data"}})["ok"])

    def test_public_repo_never_gets_data(self):
        mem, led = _computer()
        _seed(mem, led)
        self.gh.private = False
        r = datarepo.push(CFG, mem, led)
        self.assertIn("error", r)
        self.assertEqual(self.gh.files, {})

    def test_disabled_does_nothing(self):
        mem, led = _computer()
        self.assertTrue(datarepo.push({"data_repo": {"enabled": False, "repo": "me/data"}}, mem, led).get("skipped"))
        self.assertEqual(self.gh.commits, 0)

    def test_executions_on_by_default_and_no_secrets_uploaded(self):
        mem, led = _computer()
        _seed(mem, led)
        cfg = {"github": CFG["github"], "data_repo": {"enabled": True, "repo": "me/data"}}
        datarepo.push(cfg, mem, led)
        self.assertTrue([p for p in self.gh.files if p.startswith("executions/")])
        datarepo.push(CFG, mem, led)
        self.assertTrue([p for p in self.gh.files if p.startswith("executions/")])
        blob = "\n".join(self.gh.files.values())
        self.assertNotIn("ghp_songs_token", blob)
        self.assertFalse([p for p in self.gh.files if "config" in p])

    def test_restore_everything_on_another_computer(self):
        a_mem, a_led = _computer()
        _seed(a_mem, a_led)
        r = datarepo.push(CFG, a_mem, a_led)
        self.assertTrue(r["ok"], r)
        self.assertEqual(set(r["counts"]), {"memory", "learning", "executions", "prompts"})
        b_mem, b_led = _computer()      # el ordenador nuevo: vacío
        prev = datarepo.restore(CFG, b_mem, b_led, apply=False)
        self.assertFalse(prev["applied"])
        self.assertEqual(b_mem.stats()["approved"], 0)                      # la vista previa no cambia nada
        done = datarepo.restore(CFG, b_mem, b_led, apply=True)
        texts = lambda m: sorted((x["text"], x["scope"], x["scope_key"], x["status"]) for x in m.memories(status="approved"))   # noqa: E731
        self.assertEqual(texts(b_mem), texts(a_mem))
        self.assertEqual(len(datarepo.evidence_export(b_mem)), len(datarepo.evidence_export(a_mem)))
        self.assertEqual([c["text"] for c in datarepo.candidates_export(b_mem)], ["Quiero los hats suaves"])   # la candidata vuelve PENDIENTE
        self.assertEqual(b_mem.stats()["approved"], 2)                                                           # y nada se aprueba solo
        self.assertEqual(sorted(r["id"] for r in datarepo.executions_export(b_led)), ["r0", "r1", "r2"])
        self.assertEqual(done["areas"]["prompts"].get("different", 0), 0)
        again = datarepo.restore(CFG, b_mem, b_led, apply=True)           # volver a restaurar no duplica nada
        self.assertEqual(again["areas"]["executions"].get("added", 0), 0)
        self.assertEqual(len(datarepo.executions_export(b_led)), 3)
        self.assertEqual(len(datarepo.evidence_export(b_mem)), len(datarepo.evidence_export(a_mem)))

    def test_restore_never_overwrites_or_deletes_local(self):
        a_mem, a_led = _computer()
        _seed(a_mem, a_led)
        datarepo.push(CFG, a_mem, a_led)
        b_mem, b_led = _computer()
        b_mem.add("Algo mío que no está en GitHub", "global", source="manual")
        datarepo.restore(CFG, b_mem, b_led, apply=True)
        self.assertIn("Algo mío que no está en GitHub", [m["text"] for m in b_mem.memories()])

    def test_restore_refused_if_repo_not_private(self):
        mem, led = _computer()
        self.gh.private = False
        self.assertIn("error", datarepo.restore(CFG, mem, led, apply=True))

    def test_second_push_is_unchanged(self):
        mem, led = _computer()
        _seed(mem, led)
        datarepo.push(CFG, mem, led)
        self.assertTrue(datarepo.push(CFG, mem, led)["unchanged"])

    def test_prompt_manifest_lists_modules(self):
        names = [m["name"] for m in datarepo.prompt_manifest()["modules"]]
        self.assertIn("SYSTEM_PROMPT", names)


if __name__ == "__main__":
    unittest.main()
