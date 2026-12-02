#!/usr/bin/env python3
"""Doble de prueba de llama-server: /health y /v1/chat/completions, con las mismas opciones de línea de órdenes.
El contrato que devuelve lo decide FAKE_REPLY (JSON) o, si no hay, reconoce «tempo N» y «quita dN» sin más."""
import json
import os
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

args = sys.argv[1:]
port = int(args[args.index("--port") + 1])
delay = float(os.environ.get("FAKE_DELAY", "0"))
load = float(os.environ.get("FAKE_LOAD", "0"))
time.sleep(load)


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, obj):
        b = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        self._send(200, {"status": "ok"}) if self.path == "/health" else self._send(404, {})

    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        time.sleep(delay)
        text = body["messages"][-1]["content"]
        fixed = os.environ.get("FAKE_REPLY")
        if fixed:
            out = fixed
        else:
            m, d = re.search(r"tempo\D*(\d+)", text), re.search(r"\b([a-z]\d{1,2})\b", text)
            if m:
                out = {"speech_act": "command", "abstain": False, "intents": [{"type": "set_tempo", "args": {"bpm": int(m.group(1))}, "evidence": m.group(0), "confidence": 0.95}]}
            elif d and re.search(r"quita|remove", text):
                out = {"speech_act": "command", "abstain": False, "intents": [{"type": "remove_track", "args": {"track": d.group(1)}, "evidence": d.group(0), "confidence": 0.95}]}
            else:
                out = {"speech_act": "creative", "abstain": True, "intents": [{"type": "creative", "args": {}, "evidence": text[:20], "confidence": 0.9}]}
            out = json.dumps(out)
        self._send(200, {"choices": [{"message": {"content": out}}], "usage": {"completion_tokens": 30}})


HTTPServer(("127.0.0.1", port), H).serve_forever()
