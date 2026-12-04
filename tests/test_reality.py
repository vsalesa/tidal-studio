import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "server"))
import assistant, reality

RAW = ('{"mensaje": "Mira https://evil.example/x y [aquí](https://evil.example/y)", "variantes": [{"titulo": "A", "descripcion": "d",'
       ' "cambios": {"pistas": [{"id": "d1", "nombre": "B", "tipo": "bajo", "codigo": "s \\"bd*4\\" # lpf 90000 # supergain 3 # gain 1"}]}},'
       ' {"titulo": "B", "descripcion": "d", "cambios": {"pistas": [{"id": "d2", "nombre": "C", "tipo": "fx", "codigo": "s \\"bd(3,8\\" # gain (1"}]}}]}')


class Reality(unittest.TestCase):
    def test_issues_found(self):
        reply = assistant.parse_reply(RAW)
        issues = reality.find_issues(reply)
        self.assertTrue(any("supergain" in i for i in issues))
        self.assertTrue(any("sin cerrar" in i for i in issues))

    def test_fix(self):
        reply = assistant.parse_reply(RAW)
        c = reality.fix_reply(reply)
        code = reply["variantes"][0]["cambios"]["pistas"][0]["codigo"]
        self.assertIn("# lpf 20000", code)
        self.assertNotIn("supergain", code)
        self.assertEqual(len(reply["variantes"]), 1)        # la opción con código roto se descarta
        self.assertNotIn("http", reply["mensaje"])
        self.assertEqual((c["clamped"], c["params_removed"], c["bad_code"]), (1, 1, 1))
        self.assertGreaterEqual(c["urls_removed"], 2)

    def test_allowed_url_kept(self):
        r = {"mensaje": "Mira https://freesound.org/s/1/ ya", "cambios": {}}
        reality.fix_reply(r, ["https://freesound.org/"])
        self.assertIn("freesound.org", r["mensaje"])

    def test_download_urls_dropped(self):
        r = {"mensaje": "x", "descargar": [{"consulta": "kick", "url": "http://evil/x.wav"}]}
        c = reality.fix_reply(r)
        self.assertNotIn("url", r["descargar"][0])
        self.assertEqual(c["urls_removed"], 1)

    def test_clean_reply_untouched(self):
        r = assistant.parse_reply(RAW.replace("supergain", "gain").replace("90000", "800").replace("(3,8", "(3,8)").replace("(1\"", "(1)\""))
        self.assertEqual(reality.find_issues(r), [])

if __name__ == "__main__":
    unittest.main()
