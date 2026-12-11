"""Registro de componentes (server/components.py): prompt generado (snapshot), validación en el servidor por tipo
(válido, inválido -> reparación, inválido -> texto de reserva), traducción A2UI validada contra el esquema vendido.
Regenerar los snapshots: python3 tests/test_components.py --update"""
import json
import os
import re
import sys
import tempfile
import threading
import types
import unittest
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
TMP = tempfile.mkdtemp()
os.environ["TIDAL_STUDIO_USERDATA"] = TMP
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import assistant  # noqa: E402
import components as C  # noqa: E402
import app  # noqa: E402
app.ARGS = types.SimpleNamespace(allow_remote=False, port_file="", insecure_ssl=False, check=False)

FIX = os.path.join(HERE, "fixtures", "components")
PROMPT_SNAP = os.path.join(HERE, "fixtures", "controls_prompt.txt")
CONTROLS = json.load(open(os.path.join(FIX, "controls_v0_37.json"), encoding="utf-8"))
SONG = json.load(open(os.path.join(FIX, "song_v0_37.json"), encoding="utf-8"))
TRACKS = {"d1", "d2", "d3", "d4", "d5", "d6"}

# Un control inválido por tipo (lo que un modelo flojo podría escribir)
INVALID = {
    "deslizador": {"tipo": "deslizador", "pista": "d1", "param": "volume"},
    "bpm": {"tipo": "bpm", "min": "mucho"},
    "selector": {"tipo": "selector", "pista": "d1", "opciones": []},
    "pasos": {"tipo": "pasos", "pista": "d1", "pasos": 5},
    "cada": {"tipo": "cada", "pista": "d99"},
    "azar": {"tipo": "azar", "pista": "d1", "funcion": "random"},
    "swing": {"tipo": "swing"},
    "euclides": {"tipo": "euclides", "pista": "zz"},
    "filtro_mov": {"tipo": "filtro_mov", "pista": "d1", "param": "room"},
    "notas": {"tipo": "notas", "pista": "d1", "explica": 3},
    "acordes": {"tipo": "acordes"},
    "mezcla": {"tipo": "mezcla", "etiqueta": 5},
    "tarjeta": {"tipo": "tarjeta", "pista": "d77"},
    "tarjeta_mezcla": {"tipo": "tarjeta_mezcla", "pista": "d77", "foco": "brillo"},
}
# Tarjetas de mezcla dinámica (0.38): de una pista y del master
MIXCARDS = [{"tipo": "tarjeta_mezcla", "pista": "d4"}, {"tipo": "tarjeta_mezcla", "pista": "master", "foco": "vol"}]


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


class Prompt(unittest.TestCase):
    def test_snapshot(self):
        self.assertEqual(C.controls_prompt(), read(PROMPT_SNAP).rstrip("\n"), "prompt de controles cambiado: python3 tests/test_components.py --update")

    def test_in_system_prompt_and_every_type_listed(self):
        self.assertIn(C.controls_prompt(), assistant.SYSTEM_PROMPT)
        self.assertNotIn("@@CONTROLES@@", assistant.SYSTEM_PROMPT)
        for t in C.CONTROL_TYPES:
            self.assertIn(f'"tipo": "{t}"', C.controls_prompt(), t)
        self.assertIn("tarjeta_mezcla", C.controls_prompt())   # 0.38: la tarjeta de mezcla dinámica ya se pide a Maestro

    def test_params_match_the_web(self):
        js = read(os.path.join(os.path.dirname(HERE), "web", "controls.js"))
        found = re.findall(r"^  (\w+): \{ min: ([-\d.]+), max: ([-\d.]+), step: ([-\d.]+), def: ([-\d.]+)", js, re.M)
        self.assertEqual({n: tuple(float(x) for x in v) for n, *v in found}, {k: tuple(float(x) for x in v) for k, v in C.PARAMS.items()})


class Registry(unittest.TestCase):
    def test_every_entry_is_complete(self):
        for n, c in C.REGISTRY.items():
            self.assertTrue(c["description"], n)
            self.assertEqual(c["schema"]["type"], "object", n)
            self.assertTrue(c["fallback"]["es"] and c["fallback"]["en"], n)
            self.assertTrue(c["renderer"], n)
            if c["kind"] != "reply":
                self.assertIn(c["a2ui"], list(C._CUSTOM) + ["Slider", "ChoicePicker"], n)
            if c["maestro"] and c["kind"] != "reply":
                self.assertIsNotNone(c["example"], n)
                self.assertEqual(C.validate_control(c["example"], TRACKS), [], n)   # el ejemplo del prompt es válido

    def test_every_action_a_component_names_exists(self):
        import tools
        for n, c in C.REGISTRY.items():
            for a in c["actions"]:
                self.assertIn(a, tools.ACTIONS, f"{n} -> {a}")

    def test_the_web_adapter_knows_every_custom_component(self):
        js = read(os.path.join(os.path.dirname(HERE), "web", "a2ui-adapter.js"))
        for name in C._CUSTOM:
            self.assertRegex(js, rf"\b{name}:", name)


class PerType(unittest.TestCase):
    """Por cada tipo: válido, inválido -> mensaje de reparación, inválido -> texto de reserva."""

    def test_valid(self):
        for c in CONTROLS:
            self.assertEqual(C.validate_control(c, TRACKS), [], c)

    def test_invalid_names_the_problem_for_the_repair(self):
        for t in C.CONTROL_TYPES:
            with self.subTest(t):
                bad = C.validate_controls([INVALID[t]], TRACKS)
                self.assertEqual(len(bad), 1)
                self.assertTrue(bad[0]["errors"])
                prompt = C.repair_prompt(bad)
                self.assertIn("controles[0]", prompt)
                self.assertIn("JSON", prompt)

    def test_param_error_lists_the_valid_params(self):
        e = C.validate_controls([INVALID["deslizador"]], TRACKS)[0]["errors"][0]
        self.assertIn('"volume" no es válido', e)
        self.assertIn("gain, lpf, hpf", e)

    def test_invalid_falls_back_to_text_never_silently(self):
        for t in C.CONTROL_TYPES:
            with self.subTest(t):
                reply = {"mensaje": "Hola", "controles": [INVALID[t], {"tipo": "bpm", "min": 70, "max": 160}]}
                rep = C.apply_fallbacks(reply, TRACKS, "es")
                self.assertEqual(len(rep), 1)
                self.assertEqual([c["tipo"] for c in reply["controles"]], ["bpm"])   # el bueno se queda
                self.assertEqual(len(reply["controles_texto"]), 1)
                self.assertTrue(reply["controles_texto"][0].strip())
                self.assertIn(reply["controles_texto"][0], reply["mensaje"])        # el alumno lo ve
        self.assertGreaterEqual(C.stats()["fallbacks"], len(C.CONTROL_TYPES))

    def test_unknown_type_is_rejected(self):
        self.assertTrue(C.validate_control({"tipo": "hologram"}, TRACKS))
        self.assertTrue(C.validate_control("deslizador", TRACKS))

    def test_mix_card_valid_and_repair(self):
        for c in MIXCARDS:
            self.assertEqual(C.validate_control(c, TRACKS), [], c)
        self.assertEqual(C.validate_control({"tipo": "tarjeta_mezcla", "pista": "cancion"}, TRACKS), [])
        bad = C.validate_controls([{"tipo": "tarjeta_mezcla", "pista": "d77"}, {"tipo": "tarjeta_mezcla"}, {"tipo": "tarjeta_mezcla", "pista": "d1", "foco": "x"}], TRACKS)
        self.assertEqual([b["index"] for b in bad], [0, 1, 2])
        self.assertIn("controles[0]", C.repair_prompt(bad[:1]))
        reply = {"mensaje": "Hola", "controles": [{"tipo": "tarjeta_mezcla", "pista": "d77"}]}
        C.apply_fallbacks(reply, TRACKS, "en")
        self.assertEqual(reply["controles"], [])
        self.assertIn("Mix of d77", reply["mensaje"])   # texto de reserva, nunca en silencio

    def test_track_created_in_the_same_reply_is_valid(self):
        reply = {"cambios": {"pistas": [{"id": "d7", "codigo": 's "bd"'}]}}
        self.assertIn("d7", C.track_ids({"tracks": [{"id": "d1"}]}, reply))

    def test_fallback_text_in_both_languages(self):
        c = {"tipo": "deslizador", "pista": "d1", "param": "lpf", "min": 1, "max": 2, "etiqueta": "Brillo"}
        self.assertIn("Brillo", C.fallback_text(c, "es"))
        self.assertIn("from 1 to 2", C.fallback_text(c, "en"))


# ------------------------------------------------------------------ de punta a punta: chat con una IA de mentira
REPLIES = []
CALLS = []


class FakeAI(BaseHTTPRequestHandler):
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)))
        CALLS.append(body["messages"][-1]["content"])
        text = REPLIES.pop(0) if REPLIES else json.dumps({"mensaje": "ok"})
        out = json.dumps({"choices": [{"message": {"content": text}}], "usage": {"prompt_tokens": 10, "completion_tokens": 5}}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def ai(ctrls, msg="Mira"):
    return json.dumps({"mensaje": msg, "controles": ctrls}, ensure_ascii=False)


class EndToEnd(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ai = ThreadingHTTPServer(("127.0.0.1", 0), FakeAI)
        threading.Thread(target=cls.ai.serve_forever, daemon=True).start()
        cls.srv = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.srv.server_address[1]}"
        c = app.load_config()
        c["provider"] = "openai"
        c["openai"] = {"base_url": f"http://127.0.0.1:{cls.ai.server_address[1]}/v1", "api_key": "x", "model": "m", "stream": False}
        c["agents"] = {"enabled": False}
        app.save_config(c)

    @classmethod
    def tearDownClass(cls):
        cls.ai.shutdown()
        cls.srv.shutdown()

    def setUp(self):
        REPLIES.clear()
        CALLS.clear()
        C.reset_stats()

    def post(self, path, data):
        req = urllib.request.Request(self.base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())

    def chat(self):
        sess = {"bpm": 100, "tracks": [{"id": f"d{i}", "name": f"T{i}", "kind": "percusion", "code": 's "bd*4"'} for i in range(1, 7)]}
        return self.post("/api/chat", {"messages": [{"role": "user", "content": "enséñame un ajuste"}], "session": sess, "lang": "es"})

    def test_valid_widget_passes_without_extra_calls(self):
        REPLIES.append(ai([CONTROLS[0]]))
        r = self.chat()
        self.assertEqual(len(CALLS), 1)
        self.assertEqual(r["controles"][0]["param"], "lpf")
        self.assertNotIn("controles_texto", r)
        self.assertEqual(C.stats()["repairs"], 0)

    def test_every_type_invalid_then_repaired(self):
        good = {t: next(c for c in CONTROLS + MIXCARDS if c["tipo"] == t) for t in C.CONTROL_TYPES}
        for t in C.CONTROL_TYPES:
            with self.subTest(t):
                REPLIES[:] = [ai([INVALID[t]]), ai([good[t]], "Corregido")]
                CALLS.clear()
                r = self.chat()
                self.assertEqual(len(CALLS), 2)
                self.assertIn("controles[0]", CALLS[1])               # la IA recibe qué campo estaba mal
                self.assertEqual(r["controles"][0]["tipo"], t)
                self.assertEqual(r["mensaje"], "Corregido")
                self.assertNotIn("controles_texto", r)
        st = C.stats()
        self.assertEqual((st["repairs"], st["repairs_ok"], st["fallbacks"]), (len(C.CONTROL_TYPES),) * 2 + (0,))

    def test_every_type_invalid_twice_falls_back_to_text(self):
        for t in C.CONTROL_TYPES:
            with self.subTest(t):
                REPLIES[:] = [ai([INVALID[t]]), ai([INVALID[t]])]
                CALLS.clear()
                r = self.chat()
                self.assertEqual(len(CALLS), 2)                         # UN solo reintento
                self.assertEqual(r["controles"], [])
                self.assertEqual(len(r["controles_texto"]), 1)
                self.assertIn(r["controles_texto"][0], r["mensaje"])
                self.assertTrue(any(e["type"] == "CUSTOM" and e["name"] == "widget_fallback" for e in r["eventos"]))
        self.assertEqual(C.stats()["fallbacks"], len(C.CONTROL_TYPES))

    def test_events_carry_the_a2ui_and_state(self):
        REPLIES.append(json.dumps({"mensaje": "Hecho", "controles": [CONTROLS[0]],
                                   "cambios": {"bpm": 90, "pistas": [{"id": "d1", "nombre": "B", "tipo": "percusion", "codigo": 's "bd*2"'}]}}))
        r = self.chat()
        types_ = [e["type"] for e in r["eventos"]]
        self.assertEqual(types_[0], "RUN_STARTED")
        self.assertEqual(types_[-1], "RUN_FINISHED")
        for t in ("TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END", "STATE_DELTA", "CUSTOM"):
            self.assertIn(t, types_)
        a2 = next(e for e in r["eventos"] if e["type"] == "CUSTOM" and e["name"] == "a2ui")
        self.assertEqual(a2["value"]["messages"][0]["version"], "v0.9")

    def test_endpoints(self):
        d = json.loads(urllib.request.urlopen(self.base + "/api/components", timeout=10).read())
        self.assertEqual({c["name"] for c in d["components"]}, set(C.REGISTRY))
        self.assertIn("stats", d)
        a = json.loads(urllib.request.urlopen(self.base + "/api/tools", timeout=10).read())
        self.assertIn("track.set_param", {x["name"] for x in a["actions"]})
        r = self.post("/api/a2ui", {"batch": [CONTROLS[:3], []], "song": SONG})
        self.assertEqual(len(r["surfaces"]), 2)
        self.assertEqual(r["surfaces"][1], [])
        self.assertIn("updateComponents", r["surfaces"][0][1])
        v = self.post("/api/a2ui", {"kind": "variantes", "batch": [[{"titulo": "A", "descripcion": "x"}]]})
        self.assertEqual(v["surfaces"][0], C.variants_to_a2ui([{"titulo": "A", "descripcion": "x"}]))
        i = self.post("/api/a2ui", {"kind": "sugerencias", "batch": [[{"titulo": "T", "porque": "P", "concepto": "C"}], []]})
        self.assertEqual(len(i["surfaces"][0]), 2)
        self.assertEqual(i["surfaces"][1], [])


# ------------------------------------------------------------------ A2UI contra el esquema vendido
try:
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource
    HAVE_JS = True
except ImportError:  # pragma: no cover
    HAVE_JS = False


def a2ui_validator():
    d = os.path.join(os.path.dirname(HERE), "server", "a2ui_schema")
    res = []
    for f in ("server_to_client.json", "common_types.json", "basic_catalog.json"):
        j = json.load(open(os.path.join(d, f), encoding="utf-8"))
        res.append((j["$id"], Resource.from_contents(j)))
    cat = C.a2ui_catalog()
    res += [(cat["$id"], Resource.from_contents(cat)), ("https://a2ui.org/specification/v0_9/catalog.json", Resource.from_contents(cat))]
    schema = json.load(open(os.path.join(d, "server_to_client.json"), encoding="utf-8"))
    return Draft202012Validator(schema, registry=Registry().with_resources(res)), cat


@unittest.skipUnless(HAVE_JS, "falta jsonschema")
class A2UI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v, cls.cat = a2ui_validator()

    def errors(self, msgs):
        return [e.message[:160] for m in msgs for e in self.v.iter_errors(m)]

    def test_catalog_is_a_valid_schema(self):
        Draft202012Validator.check_schema(self.cat)

    def test_each_control_translates_to_valid_a2ui(self):
        for c in CONTROLS:
            with self.subTest(c["tipo"], pista=c.get("pista")):
                msgs = C.to_a2ui([c], SONG)
                self.assertEqual([next(k for k in m if k != "version") for m in msgs], ["createSurface", "updateComponents", "updateDataModel"])
                self.assertEqual(self.errors(msgs), [])

    def test_whole_message_and_variants(self):
        self.assertEqual(self.errors(C.to_a2ui(CONTROLS, SONG)), [])
        self.assertEqual(self.errors(C.to_a2ui(CONTROLS, SONG, "en")), [])
        var = [{"titulo": "A", "descripcion": "x"}, {"titulo": "B", "descripcion": ""}]
        self.assertEqual(self.errors(C.variants_to_a2ui(var)), [])
        ideas = [{"titulo": "Claps", "porque": "backbeat", "concepto": "Backbeat"}, {"titulo": "Jazz?", "porque": "", "concepto": ""}]
        self.assertEqual(self.errors(C.ideas_to_a2ui(ideas, "en")), [])
        self.assertEqual(C.ideas_to_a2ui([]), [])

    def test_every_custom_component_has_a_text_fallback_and_is_exercised(self):
        used = set()
        for c in CONTROLS:
            for comp in C.to_a2ui([c], SONG)[1]["updateComponents"]["components"]:
                if comp["component"] in C._CUSTOM:
                    used.add(comp["component"])
                    self.assertTrue(comp["fallback"].strip(), comp)
        for c in MIXCARDS:
            comp = C.to_a2ui([c], SONG)[1]["updateComponents"]["components"][1]
            self.assertTrue(comp["fallback"].strip())
            used.add(comp["component"])
        self.assertEqual(used, set(C._CUSTOM))
        # un componente propio SIN texto de reserva no vale
        bad = {"version": "v0.9", "updateComponents": {"surfaceId": "s", "components": [{"id": "root", "component": "Swing", "track": "d1"}]}}
        self.assertTrue(self.errors([bad]))
        extra = {"version": "v0.9", "updateComponents": {"surfaceId": "s", "components": [{"id": "root", "component": "Swing", "fallback": "x", "html": "<b>"}]}}
        self.assertTrue(self.errors([extra]))

    def test_mix_card_is_valid_a2ui_bound_to_song_state(self):
        for c in MIXCARDS:
            msgs = C.to_a2ui([c], SONG)
            self.assertEqual(self.errors(msgs), [], c)
            comp = msgs[1]["updateComponents"]["components"][1]
            self.assertEqual(comp["component"], "MixCard")
            want = "/master" if c["pista"] == "master" else f"/pistas/{c['pista']}/mix"
            self.assertEqual(comp["mix"], {"path": want})   # el valor no viaja en el componente
            self.assertNotIn("vol", comp)
        bad = {"version": "v0.9", "updateComponents": {"surfaceId": "s", "components": [{"id": "root", "component": "MixCard", "track": "d1"}]}}
        self.assertTrue(self.errors([bad]))   # sin texto de reserva no vale

    def test_values_are_bound_to_song_paths_not_stored_in_components(self):
        msgs = C.to_a2ui([CONTROLS[0]], SONG)
        sl = next(c for c in msgs[1]["updateComponents"]["components"] if c["component"] == "Slider")
        self.assertEqual(sl["value"], {"path": "/pistas/d1/lpf"})
        self.assertEqual(msgs[2]["updateDataModel"]["value"]["pistas"]["d1"]["lpf"], 800.0)   # del código de la canción, no del LLM (valor 1200)
        card = C.to_a2ui([CONTROLS[-2]], SONG)[1]["updateComponents"]["components"][1]
        self.assertEqual(card["code"], {"path": "/pistas/d2/code"})

    def test_invalid_control_becomes_text_component_in_the_same_slot(self):
        msgs = C.to_a2ui([CONTROLS[0], INVALID["deslizador"], CONTROLS[2]], SONG)
        comps = {c["id"]: c for c in msgs[1]["updateComponents"]["components"]}
        self.assertEqual(comps["root"]["children"], ["w0", "w1", "w2"])
        self.assertEqual(comps["w1"]["component"], "Text")
        self.assertEqual(self.errors(msgs), [])

    def test_a2ui_snapshot_for_the_node_adapter_test(self):
        self.assertEqual(json.loads(read(os.path.join(FIX, "a2ui_controls.json"))), json.loads(json.dumps(C.to_a2ui(CONTROLS, SONG))),
                         "A2UI cambiado: python3 tests/test_components.py --update")


def update():
    with open(PROMPT_SNAP, "w", encoding="utf-8") as f:
        f.write(C.controls_prompt() + "\n")
    with open(os.path.join(FIX, "a2ui_controls.json"), "w", encoding="utf-8") as f:
        json.dump(C.to_a2ui(CONTROLS, SONG), f, indent=1, ensure_ascii=False)
        f.write("\n")
    print("snapshots actualizados")


if __name__ == "__main__":
    if "--update" in sys.argv:
        update()
    else:
        unittest.main()
