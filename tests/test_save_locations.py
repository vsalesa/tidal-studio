"""0.34.7: cambiar dónde se guardan las canciones (carpeta local, repo/rama/carpeta de GitHub) y renombrar una
canción que ya está en GitHub. GitHub se simula con un servidor HTTP local (varios repos)."""
import base64
import hashlib
import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import github  # noqa: E402
import songfiles  # noqa: E402


def sha(*p):
    return hashlib.sha1(json.dumps(p, sort_keys=True).encode()).hexdigest()


class Repo:
    def __init__(self):
        self.blobs, self.trees, self.commits, self.refs = {}, {}, {}, {}

    def put(self, branch, files, msg="init"):
        tree = {}
        for p, c in files.items():
            b = sha("b", c)
            self.blobs[b] = c
            tree[p] = b
        t = sha("t", tree)
        self.trees[t] = tree
        c = sha("c", t, msg, self.refs.get(branch))
        self.commits[c] = t
        self.refs[branch] = c

    def files(self, branch="main"):
        return {p: self.blobs[b] for p, b in self.trees[self.commits[self.refs[branch]]].items()}


REPOS = {"v/a": Repo(), "v/b": Repo()}


class H(BaseHTTPRequestHandler):
    def _do(self):
        n = int(self.headers.get("Content-Length") or 0)
        body = json.loads(self.rfile.read(n)) if n else None
        path = self.path.split("?")[0]
        parts = path.split("/")
        r = REPOS.get(f"{parts[2]}/{parts[3]}") if len(parts) > 3 and parts[1] == "repos" else None
        code, out = 404, {"message": "Not Found"}
        if r is not None:
            rest = "/".join(parts[4:])
            if rest.startswith("git/ref/heads/") or rest.startswith("git/refs/heads/") and self.command == "GET":
                b = rest.rsplit("/heads/", 1)[1]
                code, out = (200, {"object": {"sha": r.refs[b]}}) if b in r.refs else (404, {"message": "Not Found"})
            elif rest.startswith("git/refs/heads/") and self.command == "PATCH":
                r.refs[rest.rsplit("/heads/", 1)[1]] = body["sha"]
                code, out = 200, {}
            elif rest.startswith("git/trees/") and self.command == "GET":
                b = rest.split("/")[-1]
                code, out = (200, {"tree": [{"path": p, "type": "blob", "sha": s, "mode": "100644", "size": 1}
                                            for p, s in r.trees[r.commits[r.refs[b]]].items()]}) if b in r.refs else (404, {"message": "Not Found"})
            elif rest.startswith("git/blobs/"):
                code, out = 200, {"content": base64.b64encode(r.blobs[rest.split("/")[-1]].encode()).decode()}
            elif rest.startswith("git/commits/") and self.command == "GET":
                code, out = 200, {"tree": {"sha": r.commits[rest.split("/")[-1]]}}
            elif rest == "git/trees":
                tree = dict(r.trees[body["base_tree"]])
                for e in body["tree"]:
                    if e.get("sha") is None and "content" not in e:
                        tree.pop(e["path"], None)
                    elif "content" in e:
                        bs = sha("b", e["content"])
                        r.blobs[bs] = e["content"]
                        tree[e["path"]] = bs
                    else:
                        tree[e["path"]] = e["sha"]
                t = sha("t", tree)
                r.trees[t] = tree
                code, out = 201, {"sha": t}
            elif rest == "git/commits":
                c = sha("c", body["tree"], body["message"], body["parents"])
                r.commits[c] = body["tree"]
                r.msg = body["message"]
                code, out = 201, {"sha": c}
        raw = json.dumps(out).encode()
        self.send_response(code)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    do_GET = do_POST = do_PATCH = _do

    def log_message(self, *a):
        pass


PROJECT = {"name": "Nuevo Nombre", "bpm": 100, "tracks": [{"id": "d1", "name": "x", "kind": "drums", "code": 's "bd"'}]}


class RelocateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ["NO_PROXY"] = os.environ["no_proxy"] = "127.0.0.1,localhost"
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.url = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def cfg(self, repo="v/a", folder="songs", branch="main"):
        return {"github": {"token": "t", "repo": repo, "branch": branch, "folder": folder, "api_url": self.url}}

    def setUp(self):
        for r in REPOS.values():
            r.__init__()
        REPOS["v/a"].put("main", {"songs/viejo/song.tidal": "d1 $ s \"bd\"", "songs/viejo/song.json": "{}", "songs/otro/song.json": "{}"})
        REPOS["v/b"].put("main", {"README.md": "hi"})

    def test_rename_same_repo_one_commit_keeps_blobs(self):
        r = github.relocate_song(self.cfg(), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "viejo"}, "Mi Nueva")
        f = REPOS["v/a"].files()
        self.assertEqual(r["slug"], "mi-nueva")
        self.assertIn("songs/mi-nueva/song.tidal", f)
        self.assertNotIn("songs/viejo/song.tidal", f)
        self.assertIn("songs/otro/song.json", f)           # lo demás no se toca
        self.assertEqual(f["songs/mi-nueva/song.tidal"], 'd1 $ s "bd"')

    def test_rename_rewrites_files_with_project(self):
        github.relocate_song(self.cfg(), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "viejo"}, "nuevo-nombre", PROJECT)
        f = REPOS["v/a"].files()
        self.assertIn("Nuevo Nombre", f["songs/nuevo-nombre/song.tidal"])
        self.assertNotIn("songs/viejo/song.json", f)

    def test_conflict_does_not_overwrite(self):
        with self.assertRaises(github.GitHubError) as c:
            github.relocate_song(self.cfg(), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "viejo"}, "otro")
        self.assertEqual(c.exception.status, 409)
        self.assertIn("songs/viejo/song.tidal", REPOS["v/a"].files())

    def test_move_to_other_repo_and_folder_removes_source(self):
        r = github.relocate_song(self.cfg("v/b", "musica"), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "viejo"}, "viejo")
        self.assertTrue(r["moved"])
        self.assertEqual(REPOS["v/b"].files()["musica/viejo/song.tidal"], 'd1 $ s "bd"')
        self.assertNotIn("songs/viejo/song.tidal", REPOS["v/a"].files())
        self.assertIn("songs/otro/song.json", REPOS["v/a"].files())

    def test_missing_source(self):
        with self.assertRaises(github.GitHubError) as c:
            github.relocate_song(self.cfg(), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "nada"}, "x")
        self.assertEqual(c.exception.status, 404)

    def test_same_place_is_error(self):
        with self.assertRaises(github.GitHubError):
            github.relocate_song(self.cfg(), {"repo": "v/a", "branch": "main", "folder": "songs", "slug": "viejo"}, "viejo")

    def test_translate_bilingual(self):
        self.assertEqual(github.translate("hola|hello", "en"), "hello")
        self.assertEqual(github.translate("hola|hello", "es"), "hola")


class LocalFolderTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        songfiles._root = os.path.join(self.tmp, "a")
        os.makedirs(songfiles._root)
        self.addCleanup(lambda: setattr(songfiles, "_root", None))

    def song(self, name, pid="p1"):
        return {"id": pid, "name": name, "bpm": 90, "tracks": [{"id": "d1", "name": "x", "kind": "drums", "code": 's "bd"'}]}

    def test_rename_folder_and_name(self):
        songfiles.write(self.song("Primera"))
        new = songfiles.rename("p1", "Segunda Version")
        self.assertEqual(new, "segunda-version")
        self.assertEqual(songfiles.load(new)["name"], "Segunda Version")
        self.assertEqual([s["slug"] for s in songfiles.list_local()], ["segunda-version"])

    def test_rename_never_overwrites(self):
        songfiles.write(self.song("Uno", "p1"))
        songfiles.write(self.song("Dos", "p2"))
        self.assertEqual(songfiles.rename("p2", "Uno"), "uno-2")
        self.assertEqual(songfiles.load("uno")["name"], "Uno")

    def test_relocate_moves_songs_without_overwriting(self):
        songfiles.write(self.song("Uno"))
        dest = os.path.join(self.tmp, "b")
        songfiles.write(self.song("Tres", "p3"))
        r = songfiles.relocate(dest)
        self.assertEqual(r["dir"], dest)
        self.assertEqual(r["moved"], ["tres", "uno"])
        self.assertTrue(os.path.isfile(os.path.join(dest, "tres", "song.json")))

    def test_relocate_conflict_keeps_source(self):
        songfiles.write(self.song("Uno"))
        dest = os.path.join(self.tmp, "b")
        os.makedirs(os.path.join(dest, "uno"))
        r = songfiles.relocate(dest)
        self.assertEqual(r["skipped"], ["uno"])
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "a", "uno", "song.json")))

    def test_check_dir_rejects_system_and_files(self):
        for bad in ("/", "/etc", "/usr"):
            with self.assertRaises(ValueError):
                songfiles.check_dir(bad)
        f = os.path.join(self.tmp, "f")
        open(f, "w").close()
        with self.assertRaises(ValueError):
            songfiles.check_dir(f)

    def test_load_rejects_traversal(self):
        with self.assertRaises(ValueError):
            songfiles.load("../a")


if __name__ == "__main__":
    unittest.main()
