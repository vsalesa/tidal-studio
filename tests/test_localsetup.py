import hashlib
import http.server
import os
import sys
import tempfile
import threading
import unittest
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import localsetup  # noqa: E402

HW = lambda **k: {"os": "linux", "arch": "x86_64", "cpu_threads": 4, "ram_gb": 16, "gpu": "none", "gpu_name": "", "vram_mb": 0, **k}  # noqa: E731


class Recommend(unittest.TestCase):
    def test_metal(self):
        self.assertEqual(localsetup.recommend(HW(os="macos", arch="arm64", gpu="metal")), ("enable", "metal"))

    def test_cuda(self):
        self.assertEqual(localsetup.recommend(HW(gpu="cuda", vram_mb=8000))[0], "enable")

    def test_no_gpu(self):
        self.assertEqual(localsetup.recommend(HW()), ("no", "no_gpu"))

    def test_fast_cpu_optional(self):
        self.assertEqual(localsetup.recommend(HW(cpu_threads=16, ram_gb=32))[0], "optional")

    def test_low_ram_never(self):
        self.assertEqual(localsetup.recommend(HW(gpu="metal", ram_gb=4)), ("no", "low_ram"))

    def test_engine_pattern(self):
        self.assertIn("macos-arm64", localsetup.engine_pattern(HW(os="macos", arch="arm64", gpu="metal")))
        self.assertIn("win-cpu", localsetup.engine_pattern(HW(os="windows")))
        self.assertEqual(localsetup.engine_pattern(HW(arch="riscv")), "")

    def test_gpu_picks_vulkan_per_os_and_arch(self):
        self.assertEqual(localsetup.backend(HW(gpu="cuda")), "vulkan")
        self.assertEqual(localsetup.backend(HW(gpu="vulkan", os="windows")), "vulkan")
        self.assertEqual(localsetup.backend(HW(os="macos", arch="arm64", gpu="metal")), "metal")
        self.assertEqual(localsetup.backend(HW(os="macos", arch="x86_64")), "cpu")
        self.assertIn("vulkan-x64", localsetup.engine_patterns(HW(os="windows", gpu="vulkan"))[0])
        self.assertIn("win-cpu-x64", localsetup.engine_patterns(HW(os="windows", gpu="vulkan"))[-1])
        self.assertEqual(len(localsetup.engine_patterns(HW(gpu="none"))), 1)

    def test_linux_arm64(self):
        pats = localsetup.engine_patterns(HW(arch="arm64"))
        self.assertTrue(pats and "ubuntu-arm64" in pats[-1])
        self.assertEqual(localsetup.asset_backend("llama-b1-bin-ubuntu-vulkan-x64.zip", HW()), "vulkan")

    def test_vulkan_verdict(self):
        self.assertEqual(localsetup.recommend(HW(gpu="vulkan"))[0], "optional")


class Download(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.payload = os.urandom(300000)

        payload = self.payload

        class H(http.server.BaseHTTPRequestHandler):
            def do_GET(self):
                start = int((self.headers.get("Range") or "bytes=0-").split("=")[1].split("-")[0])
                self.send_response(206 if start else 200)
                self.send_header("Content-Length", str(len(payload) - start))
                self.end_headers()
                self.wfile.write(payload[start:])

            def log_message(self, *a):
                pass
        self.srv = http.server.HTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.srv.server_port}/x"
        localsetup._cancel.clear()

    def tearDown(self):
        self.srv.shutdown()

    def test_ok_and_resume(self):
        dest = os.path.join(self.d, "m.gguf")
        with open(dest + ".part", "wb") as f:
            f.write(self.payload[:1000])
        localsetup._download(self.url, dest, hashlib.sha256(self.payload).hexdigest(), 0)
        self.assertEqual(open(dest, "rb").read(), self.payload)

    def test_bad_hash_discards(self):
        dest = os.path.join(self.d, "m.gguf")
        with self.assertRaises(RuntimeError):
            localsetup._download(self.url, dest, "0" * 64, 0)
        self.assertFalse(os.path.exists(dest) or os.path.exists(dest + ".part"))

    def test_extract_zip_flattens(self):
        z = os.path.join(self.d, "e.zip")
        with zipfile.ZipFile(z, "w") as f:
            f.writestr("build/bin/llama-server", "x")
            f.writestr("../evil.txt", "y")
        out = os.path.join(self.d, "eng")
        localsetup._extract(z, out)
        self.assertTrue(os.path.isfile(os.path.join(out, "llama-server")))
        self.assertFalse(os.path.exists(os.path.join(self.d, "evil.txt")))


if __name__ == "__main__":
    unittest.main()
