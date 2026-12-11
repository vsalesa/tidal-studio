"""Registro de acciones (server/tools.py) y modelo de eventos AG-UI: esquemas, coincidencia con web/actions.js."""
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import schemalite  # noqa: E402
import tools  # noqa: E402

TRACKS = {"d1", "d2"}
GOOD = {
    "track.set_param": {"id": "d1", "param": "lpf", "value": 900},
    "track.set_code": {"id": "d1", "code": 's "bd*4"'},
    "track.mute": {"id": "d1", "on": True},
    "track.solo": {"id": "d2", "on": False},
    "track.open_card": {"id": "d1"},
    "transport.set_bpm": {"bpm": 120},
    "mix.set": {"id": "master", "vol": -3, "high": 2},
    "mix.reset": {},
    "variants.audition": {"k": 1},
    "variants.pick": {"k": 0},
    "ideas.try": {"id": "idea"},
    "ideas.keep": {"id": "idea"},
    "ideas.undo": {"id": "idea"},
    "chat.restore_card": {"message": 3},
}
BAD = {
    "track.set_param": {"id": "d1", "param": "volume", "value": 1},
    "track.set_code": {"id": "d9", "code": "x"},
    "track.mute": {"id": "d1"},
    "track.solo": {"id": "d1", "on": "yes"},
    "track.open_card": {},
    "transport.set_bpm": {"bpm": 500},
    "mix.set": {"id": "d1", "vol": "loud"},
    "mix.reset": {"id": "zz"},
    "variants.audition": {"k": 9},
    "variants.pick": {"k": "a"},
    "ideas.try": {},
    "ideas.keep": {},
    "ideas.undo": {},
    "chat.restore_card": {"message": -1},
}


class Actions(unittest.TestCase):
    def test_every_action_has_name_schema_and_flags(self):
        for n, a in tools.ACTIONS.items():
            self.assertEqual(a["name"], n)
            self.assertTrue(a["description"], n)
            self.assertIsInstance(a["undoable"], bool)
            self.assertIsInstance(a["needs_confirm"], bool)
            self.assertEqual(a["schema"]["type"], "object")
            self.assertIn(a["kind"], ("edit", "view", "system"))
        self.assertEqual(set(GOOD), set(tools.ACTIONS), "falta un caso de prueba para una acción")

    def test_schema_valid_and_invalid_calls(self):
        for n in tools.ACTIONS:
            with self.subTest(n):
                self.assertEqual(tools.validate_call(n, GOOD[n], TRACKS), [])
                self.assertTrue(tools.validate_call(n, BAD[n], TRACKS), BAD[n])

    def test_unknown_action(self):
        self.assertIn("no existe", tools.validate_call("track.explode", {})[0])

    def test_catalog_is_json(self):
        import json
        self.assertEqual(len(json.loads(json.dumps(tools.action_catalog()))), len(tools.ACTIONS))

    def test_web_registry_matches(self):
        js = open(os.path.join(os.path.dirname(HERE), "web", "actions.js"), encoding="utf-8").read()
        names = set(re.findall(r'defineAction\("([\w.]+)"', js))
        self.assertEqual(names, set(tools.ACTIONS))

    def test_param_list_matches_the_component_registry(self):
        import components
        self.assertEqual(tools.PARAM_NAMES, list(components.PARAMS))


class Events(unittest.TestCase):
    def test_names_follow_ag_ui(self):
        for t in ("RUN_STARTED", "RUN_FINISHED", "RUN_ERROR", "TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END",
                  "TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END", "TOOL_CALL_RESULT", "STATE_DELTA", "CUSTOM"):
            self.assertIn(t, tools.EVENT_TYPES)
        with self.assertRaises(ValueError):
            tools.event("NOPE")

    def test_tool_call_sequence(self):
        ev = tools.tool_call("c1", "track.set_param", {"id": "d1"}, {"ok": True})
        self.assertEqual([e["type"] for e in ev], ["TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END", "TOOL_CALL_RESULT"])
        self.assertEqual(ev[0]["toolCallName"], "track.set_param")
        self.assertEqual(ev[3]["toolCallId"], "c1")

    def test_reply_events_order_and_state_delta(self):
        reply = {"mensaje": "Hola", "cambios": {"bpm": 90, "pistas": [{"id": "d1", "codigo": 's "bd"'}], "eliminar": ["d2"]}}
        ev = tools.reply_events(reply, "t1", "r1", [{"event": "a2ui", "messages": [{"x": 1}]}])
        self.assertEqual([e["type"] for e in ev], ["RUN_STARTED", "TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT", "TEXT_MESSAGE_END", "CUSTOM", "STATE_DELTA", "RUN_FINISHED"])
        self.assertEqual(ev[0]["runId"], "r1")
        self.assertEqual(ev[2]["delta"], "Hola")
        self.assertEqual(ev[4]["name"], "a2ui")
        ops = {(o["op"], o["path"]) for o in ev[5]["delta"]}
        self.assertEqual(ops, {("replace", "/bpm"), ("add", "/pistas/d1/code"), ("remove", "/pistas/d2")})

    def test_error_event(self):
        self.assertEqual(tools.run_error("fallo", "x")["message"], "fallo")


class Lite(unittest.TestCase):
    def test_validator_basics(self):
        s = {"type": "object", "required": ["a"], "properties": {"a": {"enum": [1, 2]}, "b": {"type": "array", "items": {"type": "string"}, "minItems": 1}}}
        self.assertEqual(schemalite.validate({"a": 1, "b": ["x"], "extra": 1}, s), [])
        self.assertEqual(len(schemalite.validate({"b": []}, s)), 2)
        self.assertTrue(schemalite.validate({"a": 3}, s))


if __name__ == "__main__":
    unittest.main()
