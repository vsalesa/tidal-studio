import glob, json, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import migrate, songfiles, github

FIX = os.path.join(os.path.dirname(__file__), "fixtures", "v0_37")


def fixtures():
    out = []
    for p in sorted(glob.glob(os.path.join(FIX, "*.json"))):
        with open(p, encoding="utf-8") as f:
            out.append((os.path.basename(p), json.load(f)))
    return out


def codes(p):
    return [(t["id"], t["code"]) for t in p.get("tracks", [])]


class Chain(unittest.TestCase):
    def test_missing_v_is_zero(self):
        self.assertEqual(migrate.version_of({}), 0)
        self.assertEqual(migrate.version_of({"v": "x"}), 0)
        self.assertEqual(migrate.version_of({"v": 1}), 1)

    def test_every_fixture_migrates_same_code_and_is_pure(self):
        for name, p in fixtures():
            before = json.dumps(p, sort_keys=True)
            new, rep = migrate.migrate_project(p)
            self.assertEqual(json.dumps(p, sort_keys=True), before, name)  # no muta la entrada
            self.assertTrue(rep["migrated"] and not rep["failed"], name)
            self.assertEqual(new["v"], migrate.CURRENT)
            self.assertEqual(codes(new), codes(p), name)
            for a, b in zip(p.get("chat", []), new.get("chat", [])):
                self.assertEqual({k: v for k, v in b.items() if k != "v"}, a, name)  # JSON de Maestro intacto
                self.assertEqual(b["v"], migrate.CURRENT)
            # idempotente y round-trip por JSON
            again, rep2 = migrate.migrate_project(json.loads(json.dumps(new)))
            self.assertEqual(again, new)
            self.assertFalse(rep2["migrated"])

    def test_newer_song_kept_with_warning(self):
        p = {"v": 99, "tracks": [{"id": "d1", "code": "x"}], "future": {"a": 1}}
        new, rep = migrate.migrate_project(p)
        self.assertIs(new, p)
        self.assertTrue(rep["newer"])
        self.assertFalse(rep["migrated"])

    def test_failure_opens_unmodified(self):
        old = dict(migrate.SONG_STEPS)
        migrate.SONG_STEPS[0] = lambda s: 1 / 0
        try:
            p = {"tracks": []}
            new, rep = migrate.migrate_project(p)
        finally:
            migrate.SONG_STEPS.update(old)
        self.assertIs(new, p)
        self.assertTrue(rep["failed"])


class SameSound(unittest.TestCase):
    def test_identical_passes_without_engine(self):
        self.assertTrue(migrate.same_sound('s "bd"', 's "bd"')[0])

    def test_different_without_queryarc_rejected(self):
        self.assertFalse(migrate.same_sound('s "bd"', 's "bd bd"')[0])

    def test_fake_queryarc(self):
        fake = lambda c: sorted(set(c.replace(" ", "")))  # eventos «ficticios»
        self.assertTrue(migrate.same_sound('s "bd"', 's  "bd"', fake)[0])
        self.assertFalse(migrate.same_sound('s "bd"', 's "sn"', fake)[0])
        self.assertFalse(migrate.same_sound("a", "b", lambda c: 1 / 0)[0])

    def test_guard_keeps_old_code_per_track(self):
        old = [{"id": "d1", "code": "A"}, {"id": "d2", "code": "B"}]
        new = [{"id": "d1", "code": "A2"}, {"id": "d2", "code": "B"}]
        tr, rej, ch = migrate.guard_tracks(old, new, None)
        self.assertEqual([t["code"] for t in tr], ["A", "B"])
        self.assertEqual((rej, ch), (["d1"], []))
        tr, rej, ch = migrate.guard_tracks(old, new, lambda c: [1])
        self.assertEqual(([t["code"] for t in tr], rej, ch), (["A2", "B"], [], ["d1"]))


def jload(p):
    with open(p, encoding="utf-8") as f:
        return json.load(f)


class Files(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.root_was = songfiles._root
        songfiles._root = self.d
        self.addCleanup(setattr, songfiles, "_root", self.root_was)

    def put(self, name, data):
        os.makedirs(os.path.join(self.d, name))
        p = os.path.join(self.d, name, "song.json")
        with open(p, "w") as f:
            json.dump(data, f)
        return p

    def test_load_migrates_with_backup_and_undo(self):
        for fname, p in fixtures():
            if "chat" in p:
                continue
            slug = fname[:-5].replace("_", "-")
            path = self.put(slug, p)
            data = songfiles.load(slug)
            self.assertTrue(data["migration"]["migrated"])
            self.assertEqual(codes(data), codes(p))
            self.assertTrue(os.path.isfile(os.path.join(self.d, slug, "song.v0.37.bak.json")))
            self.assertEqual(jload(path)["v"], migrate.CURRENT)
            self.assertFalse(songfiles.load(slug)["migration"]["migrated"])  # una sola vez
            back = songfiles.undo_migration(slug)
            self.assertEqual(back, p)
            self.assertNotIn("v", jload(path))

    def test_write_stamps_version_and_keeps_unknown_fields(self):
        self.assertEqual(json.loads(github.song_files({"name": "x", "tracks": []})["song.json"])["v"], migrate.CURRENT)
        path = self.put("nueva", {"v": 7, "name": "Nueva", "projectId": "p9", "tracks": [{"id": "d1", "code": "s \"bd\""}], "arrangement": [1, 2]})
        data = songfiles.load("nueva")
        self.assertTrue(data["migration"]["newer"])
        songfiles.write({"id": "p9", "name": "Nueva", "bpm": 100, "tracks": [{"id": "d1", "name": "a", "kind": "x", "code": "s \"sn\""}]})
        out = jload(path)
        self.assertEqual(out["v"], 7)
        self.assertEqual(out["arrangement"], [1, 2])

    def test_browser_project_backup_and_undo(self):
        _, p = fixtures()[0]
        p = dict(p)
        new, rep = migrate.migrate_browser_project(p, self.d)
        self.assertTrue(rep["migrated"] and rep["backup"])
        self.assertEqual(migrate.browser_backup(p["projectId"], self.d), p)

    def test_backup_failure_writes_nothing(self):
        _, p = fixtures()[0]
        os.makedirs(os.path.join(self.d, "f"), exist_ok=True)
        open(os.path.join(self.d, "f", "x"), "w").close()  # «carpeta» que es archivo
        new, rep = migrate.migrate_browser_project(p, os.path.join(self.d, "f", "x"))
        self.assertTrue(rep["failed"])
        self.assertIs(new, p)


class Traversal(unittest.TestCase):
    def test_traversal_ids_stay_inside_folder(self):
        base = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, base, True)
        folder = os.path.join(base, "mig")
        p = dict(fixtures()[0][1])
        for evil in ("../x", "../../etc/passwd", "/tmp/abs", "a/../../b"):
            p["projectId"] = evil
            new, rep = migrate.migrate_browser_project(p, folder)
            if rep.get("backup"):
                self.assertEqual(os.path.dirname(os.path.realpath(rep["backup"])), os.path.realpath(folder))
            migrate.browser_backup(evil, folder)
        self.assertEqual(sorted(os.listdir(base)), ["mig"])
        self.assertIsNone(migrate.browser_backup("../..", folder))
        for bad in ("../x.json", "/etc/passwd", "a\0b.json", os.path.join(base, "x.txt")):
            self.assertIsNone(migrate.undo_file(bad))
            self.assertIsNone(migrate.migrate_file(bad)[0])
        self.assertRaises(ValueError, migrate._checked, "/etc/passwd")


if __name__ == "__main__":
    unittest.main()


class Remote(unittest.TestCase):
    def test_remote_migrates_in_memory_with_backup(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        p = fixtures()[0][1]
        slug_data = {k: v for k, v in p.items() if k != "projectId"}   # song.json de GitHub sin id
        new, rep = migrate.migrate_remote(slug_data, "casa", d)
        self.assertTrue(rep["migrated"] and rep["backupId"])
        self.assertEqual(new["v"], migrate.CURRENT)
        self.assertNotIn("projectId", new)
        self.assertEqual(codes(new), codes(p))
        self.assertEqual(migrate.browser_backup(rep["backupId"], d), {**slug_data, "projectId": "gh-casa"})
        again, rep2 = migrate.migrate_remote(new, "casa", d)
        self.assertFalse(rep2["migrated"])

    def test_remote_newer_and_github_load_song(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        new, rep = migrate.migrate_remote({"v": 9, "tracks": []}, "x", d)
        self.assertTrue(rep["newer"])
        import base64, github
        raw = json.dumps(fixtures()[0][1]).encode()
        calls = []
        orig, orig_cfg, orig_paths = github._req, github._cfg, github._paths
        github._cfg = lambda c: {"branch": "main", "folder": "songs", "repo": "u/r"}
        github._paths = lambda g, s: ("songs/" + s, "repos/u/r")
        github._req = lambda g, m, path, **k: {"content": base64.b64encode(raw).decode()} if "song.json" in path else None
        old_sd = github.paths.SONGS
        github.paths.SONGS = d
        try:
            data = github.load_song({}, "casa")
        finally:
            github._req, github._cfg, github._paths = orig, orig_cfg, orig_paths
            github.paths.SONGS = old_sd
        self.assertTrue(data["migration"]["migrated"])
        self.assertEqual(data["v"], migrate.CURRENT)
        self.assertTrue(os.path.isfile(os.path.join(d, ".migrations", fixtures()[0][1]["projectId"] + ".v0.37.bak.json")))
