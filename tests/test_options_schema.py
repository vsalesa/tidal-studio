import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import assistant

GOOD = '{"mensaje": "Mira", "variantes": [{"titulo": "A", "descripcion": "x", "cambios": {"pistas": [{"id": "d1", "nombre": "B", "tipo": "bajo", "codigo": "s \\"bd*4\\""}]}}], "opciones": ["a", "b"]}'


class OptionsSchema(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(assistant.check_reply(GOOD), ([], False))

    def test_trailing_comma_and_truncated_repaired(self):
        bad = GOOD.replace('"b"]}', '"b",]}')
        errs, rep = assistant.check_reply(bad)
        self.assertEqual(errs, [])
        self.assertTrue(rep)
        cut = GOOD[:-3]  # cortada
        self.assertEqual(assistant.check_reply(cut)[0], [])
        self.assertEqual(len(assistant.parse_reply(cut)["variantes"]), 1)

    def test_smart_quotes_and_newline_in_string(self):
        raw = '{"mensaje": "hola\nmundo", "opciones": ["a"]}'
        self.assertEqual(assistant.parse_reply(raw)["mensaje"], "hola\nmundo")

    def test_schema_errors(self):
        errs, _ = assistant.check_reply('{"mensaje": "x", "opciones": "a", "variantes": ["hola"]}')
        self.assertTrue(errs)
        self.assertIn("NO es válida", assistant.repair_prompt(errs))
        self.assertTrue(assistant.check_reply("sin json")[0])

    def test_never_raw_json(self):
        raw = '{"mensaje": "Te propongo esto", "variantes": [ {{{ roto'
        self.assertEqual(assistant.parse_reply(raw)["mensaje"], "Te propongo esto")
        raw2 = '{"variantes": [{"titulo": ]]]'
        self.assertNotIn("{", assistant.parse_reply(raw2)["mensaje"])
        self.assertEqual(assistant.parse_reply("Hola normal")["mensaje"], "Hola normal")

if __name__ == "__main__":
    unittest.main()
