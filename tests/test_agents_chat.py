"""Red de agentes (0.35) de punta a punta: el chat real con un servidor OpenAI de mentira.
Comprueba que apagada todo va por el Maestro de siempre, que encendida un especialista usa un prompt mucho más corto,
que un fallo del especialista lo recoge Maestro (tope de llamadas) y que una queja se atribuye a quien la cometió."""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

TMP = tempfile.mkdtemp()
os.environ["TIDAL_STUDIO_USERDATA"] = TMP
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import app  # noqa: E402
import types  # noqa: E402
app.ARGS = types.SimpleNamespace(allow_remote=False, port_file="", insecure_ssl=False, check=False)
import agents  # noqa: E402

CALLS = []
REPLIES = []   # cola de respuestas de la IA de mentira (texto crudo)


class FakeAI(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        system = body["messages"][0]["content"]
        CALLS.append({"system_len": len(system), "specialist": "necesita_contexto" in system})
        text = REPLIES.pop(0) if REPLIES else json.dumps({"mensaje": "ok", "cambios": {}})
        out = json.dumps({"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


SESS = {"bpm": 100, "tracks": [{"id": "d1", "name": "Bombo", "kind": "percusion", "code": 's "bd*4"'},
                               {"id": "d2", "name": "Bajo", "kind": "bajo", "code": 'n "0 3" # s "bass3"'}]}


def reply(mensaje, code='s "bd*4" # gain 0.9', tid="d1"):
    return json.dumps({"mensaje": mensaje, "cambios": {"pistas": [{"id": tid, "nombre": "Bombo", "tipo": "percusion", "codigo": code}]}})


class ChatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ai = ThreadingHTTPServer(("127.0.0.1", 0), FakeAI)
        threading.Thread(target=cls.ai.serve_forever, daemon=True).start()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.ai.shutdown()
        cls.srv.shutdown()

    def setUp(self):
        for t in ("events", "feedback", "proposals", "vocab"):   # cada prueba parte de un registro limpio
            app.AGENTS.db.execute(f"DELETE FROM {t}")
        app.AGENTS.db.commit()
        CALLS.clear()
        REPLIES.clear()
        self.cfg({"enabled": False})

    def cfg(self, ag):
        c = app.load_config()
        c["provider"] = "openai"
        c["openai"] = {"base_url": f"http://127.0.0.1:{self.ai.server_address[1]}/v1", "api_key": "x", "model": "m", "stream": False}
        c["agents"] = ag
        app.save_config(c)

    def post(self, path, data):
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return json.loads(e.read())

    def chat(self, text):
        return self.post("/api/chat", {"messages": [{"role": "user", "content": text}], "session": json.loads(json.dumps(SESS)), "lang": "es"})

    def test_off_uses_the_normal_maestro(self):
        REPLIES.append(reply("Hecho."))
        r = self.chat("baja el volumen del bombo, suena fuerte")
        self.assertEqual(len(CALLS), 1)
        self.assertFalse(CALLS[0]["specialist"])
        self.assertNotIn("agente", r)
        self.assertEqual(r["cambios"]["pistas"][0]["id"], "d1")

    def test_on_a_specialist_answers_with_a_much_shorter_prompt(self):
        self.chat("baja el volumen del bombo, suena fuerte")        # prompt del Maestro (apagada)
        big = CALLS[-1]["system_len"]
        CALLS.clear()
        self.cfg({"enabled": True})
        REPLIES.append(reply("Bajé el volumen."))
        r = self.chat("baja el volumen del bombo, suena fuerte")
        self.assertEqual(len(CALLS), 1)               # el modelo local no está: salta al siguiente motor sin gastar una llamada
        self.assertTrue(CALLS[0]["specialist"])
        self.assertLess(CALLS[0]["system_len"], big * 0.4)
        self.assertEqual(r["agente"]["role"], "eq_volumen_reverb")
        self.assertEqual(r["agente"]["engine"], "haiku")
        self.assertTrue(r["agente"]["escalated"])
        self.assertEqual(r["cambios"]["pistas"][0]["id"], "d1")

    def test_big_request_stays_with_maestro(self):
        self.cfg({"enabled": True})
        REPLIES.append(json.dumps({"mensaje": "ok", "cambios": {}}))
        r = self.chat("hazme una canción de salsa")
        self.assertFalse(CALLS[0]["specialist"])
        self.assertEqual(r["agente"]["who"], "maestro")

    def test_invalid_json_falls_back_to_maestro_within_two_calls(self):
        self.cfg({"enabled": True})
        REPLIES.extend(["esto no es json {{{", reply("Lo hago yo.")])
        r = self.chat("baja el volumen del bombo, suena fuerte")
        self.assertEqual([c["specialist"] for c in CALLS], [True, False])
        self.assertEqual(r["agente"]["who"], "maestro")
        self.assertEqual(r["agente"]["reason"], "fallback")
        self.assertEqual(r["cambios"]["pistas"][0]["id"], "d1")

    def test_needs_context_falls_back(self):
        self.cfg({"enabled": True})
        REPLIES.extend([json.dumps({"mensaje": "no veo la pista", "necesita_contexto": True}), reply("Hecho por Maestro.")])
        r = self.chat("sube el volumen del bombo, no se oye")
        self.assertEqual([c["specialist"] for c in CALLS], [True, False])
        self.assertEqual(r["agente"]["who"], "maestro")

    def test_complaint_is_attributed_to_the_agent_who_did_it(self):
        self.cfg({"enabled": True})
        REPLIES.append(reply("Bajé el volumen.", 's "bd*4" # gain 0.5'))
        first = self.chat("baja el volumen del bombo, suena fuerte")
        REPLIES.append(reply("Lo subo un poco.", 's "bd*4" # gain 0.8'))
        second = self.chat("el bombo suena mal, no me gusta")
        self.assertEqual(second["agentes_atribuido"]["id"], first["agente"]["id"])
        self.assertEqual(second["agentes_atribuido"]["role"], "eq_volumen_reverb")

    def test_api_config_and_status(self):
        st = self.post("/api/agents/config", {"enabled": True, "learning": {"failures_to_propose": 5},
                                              "roles": {"bombo_caja": {"engines": ["sonnet", "maestro"]}}})
        self.assertTrue(st["settings"]["enabled"])
        self.assertEqual(st["settings"]["learning"]["failures_to_propose"], 5)
        self.assertEqual(next(r for r in st["roles"] if r["id"] == "bombo_caja")["engines"], ["sonnet", "maestro"])
        st = self.post("/api/agents/config", {"profile": "quality", "apply_profile": True})
        self.assertEqual(next(r for r in st["roles"] if r["id"] == "bombo_caja")["engines"], ["maestro"])
        st = self.post("/api/agents/reset", {})
        self.assertEqual(st["settings"]["profile"], "balanced")
        self.assertIn("quality", st)


if __name__ == "__main__":
    unittest.main()
