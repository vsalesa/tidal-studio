"""Dobles de prueba de los proveedores de IA (0.38 [A0]): un servidor HTTP que habla el formato de OpenAI
(/v1/chat/completions) y el de Anthropic (/v1/messages), y un `claude` falso. Todos contestan lo mismo a las mismas
peticiones (SCRIPT), así se puede comprobar que Maestro recibe el mismo resultado con cualquier proveedor."""
import json
import os
import stat
import tempfile
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# petición del alumno -> respuesta de Maestro (JSON)
SCRIPT = {
    "pon un bombo": {"mensaje": "Listo: bombo a negras.", "cambios": {"pistas": [
        {"id": "d1", "nombre": "Bombo", "tipo": "percusion", "codigo": 's "bd*4" # gain 1.1'}]}},
    "sube el tempo": {"mensaje": "Subo el tempo.", "cambios": {"bpm": 140}},
    "que es un patron": {"mensaje": "Un patrón es una secuencia que se repite cada ciclo.", "opciones": ["Ver ejemplo", "Seguir"]},
}


def reply_for(messages):
    text = ""
    for m in reversed(messages):
        if m.get("role") == "user":
            c = m.get("content")
            text = c if isinstance(c, str) else json.dumps(c)
            break
    low = text.lower()
    for k, v in SCRIPT.items():
        if k in low:
            return json.dumps(v, ensure_ascii=False)
    return json.dumps({"mensaje": "no entendí"})


class Mock:
    """Servidor falso. Opciones: think (envuelve la respuesta en <think>…</think> y ```json), fail (lista de códigos HTTP que
    devuelve antes de responder bien), reject_format (400 si llega response_format / output_config.format), delay (s)."""

    def __init__(self, think=False, fail=None, reject_format=False, delay=0.0):
        self.think, self.fail, self.reject_format, self.delay = think, list(fail or []), reject_format, delay
        self.requests = []
        mock = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, obj, headers=None):
                b = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                for k, v in (headers or {}).items():
                    self.send_header(k, v)
                self.end_headers()
                self.wfile.write(b)

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
                mock.requests.append({"path": self.path, "body": body, "headers": dict(self.headers)})
                if mock.delay:
                    import time
                    time.sleep(mock.delay)
                if mock.fail:
                    code = mock.fail.pop(0)
                    return self._send(code, {"error": {"message": "mock failure"}}, {"Retry-After": "0"} if code == 429 else None)
                anth = self.path.endswith("/messages")
                fmt = (body.get("output_config") or {}).get("format") if anth else body.get("response_format")
                if mock.reject_format and fmt:
                    return self._send(400, {"error": {"message": "unsupported parameter: " + ("output_config.format" if anth else "response_format")}})
                text = reply_for(body.get("messages") or [])
                if mock.think:
                    text = "<think>Voy a pensar { en llaves } primero.</think>\n```json\n" + text + "\n```"
                if anth:
                    return self._send(200, {"content": [{"type": "text", "text": text}], "stop_reason": "end_turn",
                                            "usage": {"input_tokens": 10, "output_tokens": 5}})
                self._send(200, {"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}})

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    @property
    def openai_base(self):
        return f"http://127.0.0.1:{self.port}/v1"

    @property
    def anthropic_url(self):
        return f"http://127.0.0.1:{self.port}/v1/messages"

    def close(self):
        self.server.shutdown()
        self.server.server_close()


CLI = """#!/usr/bin/env python3
import json, sys
if "--help" in sys.argv:
    sys.exit(0)
prompt = sys.stdin.read()
SCRIPT = %s
low = prompt.split("[Alumno]")[-1].lower()
out = json.dumps({"mensaje": "no entendí"})
for k, v in SCRIPT.items():
    if k in low:
        out = json.dumps(v, ensure_ascii=False)
        break
print(json.dumps({"type": "result", "result": out, "is_error": False, "usage": {}}))
"""


def fake_claude(directory=None):
    """Ruta de un `claude` falso que contesta con SCRIPT (lee la conversación por stdin como el real)."""
    d = directory or tempfile.mkdtemp()
    p = os.path.join(d, "claude")
    with open(p, "w") as f:
        f.write(CLI % repr(SCRIPT))
    os.chmod(p, os.stat(p).st_mode | stat.S_IEXEC)
    return p
