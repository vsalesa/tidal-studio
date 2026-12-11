#!/usr/bin/env python3
"""Fake GitHub Release for app-update.js: python3 fake-release.py <port> <dir>
Writes <dir>/release.json (the answer of releases/latest, tag v0.38.0) and serves a slow installer (_amd64.deb,
macOS and Windows names too) so the download progress bar can be photographed.
Start the studio with TIDAL_STUDIO_RUNTIME=<dir with VERSION 0.37.0> TIDAL_STUDIO_UPDATE_FEED=<dir>/release.json."""
import hashlib, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

port, d = int(sys.argv[1]), sys.argv[2]
os.makedirs(d, exist_ok=True)
blob = (b"tidal-studio-fake-installer" * 1024) * 300  # ~8 MB
names = ["TidalStudio-0.38.0-macOS-AppleSilicon.pkg", "TidalStudio-0.38.0-Windows-x64-Setup.exe", "tidal-studio_0.38.0_amd64.deb"]
body = ("## 0.38.0 Foundations\n\n- Maestro works the same with any provider (Settings → Models per role).\n- A mix card in the chat, volume per option and Match loudness.\n"
        "- Songs from older versions are updated when you open them, with a backup and Undo.\n\n**Español:**\n\n- Maestro funciona igual con cualquier proveedor (Ajustes → Modelos por rol).\n"
        "- Tarjeta de mezcla en el chat, volumen por opción e Igualar volumen.\n- Las canciones de versiones anteriores se actualizan al abrirlas, con copia y Deshacer.\n")
rel = {"tag_name": "v0.38.0", "html_url": "https://github.com/vsalesa/tidal-studio/releases/tag/v0.38.0", "published_at": "2026-12-11T10:00:00Z", "body": body,
       "assets": [{"name": n, "size": len(blob), "digest": "sha256:" + hashlib.sha256(blob).hexdigest(), "browser_download_url": f"http://127.0.0.1:{port}/{n}"} for n in names]}
json.dump(rel, open(os.path.join(d, "release.json"), "w"))

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        self.send_response(200); self.send_header("Content-Length", str(len(blob))); self.end_headers()
        for i in range(0, len(blob), 262144):
            self.wfile.write(blob[i:i + 262144]); self.wfile.flush(); time.sleep(0.35)

ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
