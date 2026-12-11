#!/usr/bin/env python3
"""A fake OpenAI-compatible LLM for screenshots (v014, v015, v020, v021): python3 fake-llm.py <port>
Point config.json to it: {"provider":"openai","openai":{"base_url":"http://127.0.0.1:<port>/v1","api_key":"x","model":"fake","stream":false}}
It answers Maestro's JSON contract with fixed replies chosen by the student's last message."""
import json, os, re, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


def is_es(t):
    return bool(re.search(r"[áéíóúñ¿¡]|\b(dame|haz|escríbeme|evalúa|opciones|bajo)\b", t, re.I))


def var(es, t_es, t_en, d_es, d_en, c, track, name, kind, code):
    return {"titulo": t_es if es else t_en, "descripcion": d_es if es else d_en, "concepto": c,
            "cambios": {"pistas": [{"id": track, "nombre": name, "tipo": kind, "codigo": code}]}}


def reply(messages):
    last = next((m["content"] for m in reversed(messages) if m.get("role") == "user"), "")
    last = last.split("\n\n---\n")[0]   # the app appends the session state after the student's text
    es = "interface in ENGLISH" not in str(messages[0].get("content"))
    L = lambda a, b: a if es else b
    if re.search(r"bajo ácido|acid bass", last, re.I):
        if any(m.get("role") == "assistant" and "mas_skills" in str(m.get("content")) for m in messages):
            return {"mensaje": L("Bajo ácido al estilo 303: un filtro que se abre y se cierra con resonancia alta.", "A 303-style acid bass: a resonant filter that opens and closes."),
                    "opciones": [], "cambios": {"pistas": [{"id": "d4", "nombre": L("Bajo ácido", "Acid bass"), "tipo": "bajo", "codigo": 'n "c2 c3 c2 eb2" # s "supersaw" # lpf (range 400 2000 sine) # resonance 0.3'}]},
                    "decisiones": [{"regla": L("Receta 303", "303 recipe"), "aplicado": L("filtro con barrido", "filter sweep")}]}
        return {"mensaje": "", "mas_skills": ["strudel:references/recipes.md#Acid bassline (303-style)"]}
    if re.search(r"evalúa|evaluate", last, re.I):
        return {"mensaje": L("He evaluado el estribillo y te propongo un gancho corto que se repite.", "I evaluated the chorus and I suggest a short hook that repeats."),
                "opciones": [], "skills": ["music-evaluate", "hook-writer"],
                "decisiones": [{"regla": L("Gancho corto", "Short hook"), "aplicado": L("motivo de 4 notas", "4-note motif")}],
                "cambios": {"pistas": [{"id": "d6", "nombre": L("Gancho", "Hook"), "tipo": "melodia", "codigo": 'n "e5 g5 a5 g5" # s "superpiano" # room 0.3'}]}}
    if re.search(r"opciones para el bajo|options for the bass", last, re.I):
        v = lambda *a: var(es, *a)
        return {"mensaje": L("Te propongo tres bajos distintos: escúchalos sobre tu canción y elige.", "Here are three different basses: listen to them over your song and pick one."), "opciones": [],
                "variantes": [v("Bajo saltarín", "Bouncy bass", "Notas a contratiempo que empujan el groove.", "Off-beat notes that push the groove.", "groove", "d4", L("Bajo", "Bass"), "bajo", 'n "~ c2 ~ c3" # s "supersaw" # lpf 1200'),
                              v("Sub profundo", "Deep sub", "Un bajo grave y redondo.", "A round low bass.", "bajo", "d4", L("Bajo", "Bass"), "bajo", 'n "c1 ~ ~ c1" # s "superfm" # lpf 300'),
                              v("Bajo funky", "Funky bass", "Notas cortas con síncopa.", "Short syncopated notes.", "funk", "d4", L("Bajo", "Bass"), "bajo", 'n "c2 ~ c2 eb2 ~ g2 ~ c3" # s "supersaw" # legato 0.4')]}
    if re.search(r"melodía|melody", last, re.I):
        return {"mensaje": L("Te escribo una melodía de pregunta y respuesta y un bajo que la acompaña.", "I wrote a call-and-response melody and a bass that goes with it."), "opciones": [],
                "cambios": {"partitura": {"clave": "Am", "compas": "4/4", "partes": [
                    {"id": "melodia", "pista": "t6", "nombre": L("Melodía", "Melody"), "rol": "melodia", "sonido": "superpiano", "efectos": "# room 0.3",
                     "compases": "e5:1 ~:1/2 g5:1/2 a5:2 | c6:2 b5:1 a5:1 | e5:1 ~:1/2 g5:1/2 a5:2 | g5:1 e5:1 d5:1 c5:1"},
                    {"id": "bajo", "pista": "d4", "nombre": L("Bajo", "Bass"), "rol": "bajo", "sonido": "supersaw", "efectos": "# lpf 900",
                     "compases": "a2:2 e3:2 | f2:2 c3:2 | a2:2 e3:2 | g2:2 g2:2"}]}}}
    return {"mensaje": L("Hecho.", "Done."), "opciones": []}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, obj):
        raw = json.dumps(obj).encode(); self.send_response(200); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        self._send({"data": [{"id": "fake"}]})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
        if os.environ.get('FAKE_LLM_DUMP'): open(os.environ['FAKE_LLM_DUMP'], 'a').write(json.dumps({'system': str(body['messages'][0].get('content'))[-600:], 'last': body['messages'][-1]}, ensure_ascii=False) + '\n')
        text = json.dumps(reply(body.get("messages") or []), ensure_ascii=False)
        self._send({"id": "x", "object": "chat.completion", "model": "fake", "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": text}}],
                    "usage": {"prompt_tokens": 1200, "completion_tokens": 160, "total_tokens": 1360}})

ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), H).serve_forever()
