"""0.38.2: órdenes de volumen sin IA (server/volume.py) y la regla exact_command.
Ejecuta: python3 -m unittest tests.test_volume"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import router  # noqa: E402
import volume  # noqa: E402

SESS = {"bpm": 120, "tracks": [
    {"id": "d1", "name": "Trompeta", "kind": "melodia", "code": 's "superhorn" # gain 0.8'},
    {"id": "d2", "name": "Kick", "kind": "percusion", "code": 's "bd*4"'},
    {"id": "d3", "name": "Vocal flamenco", "kind": "melodia", "code": 's "voice" # gain (range 0.8 1 sine)'},
    {"id": "d4", "name": "Bajo", "kind": "bajo", "code": 's "superpiano" # gain 1', "lock": {"all": True}},
    {"id": "d5", "name": "Electronic layer", "kind": "melodia", "code": 's "x"'},
    {"id": "d6", "name": "Electronic pad", "kind": "melodia", "code": 's "y"'}]}


class VolumeTest(unittest.TestCase):
    def test_up_plural_name(self):
        r = router.exact_command("sube el volumen de las trompetas", SESS)
        self.assertEqual(r[3], "set-volume")
        code = r[0]["cambios"]["pistas"][0]["codigo"]
        self.assertIn("# gain 1.04", code)   # 0.8 * 1.3

    def test_down_adds_gain_and_big(self):
        r = router.exact_command("demasiado alto el kick mucho más bajo", SESS)
        self.assertIn("# gain 0.62", r[0]["cambios"]["pistas"][0]["codigo"])   # 1 / 1.6

    def test_english(self):
        sess = {"tracks": [{"id": "d1", "name": "Vocal flamenco", "kind": "melodia", "code": 's "v" # gain 1'}]}
        r = router.exact_command("increase volume of Vocal flamenco", sess, "en")
        self.assertIn("Raising", r[0]["mensaje"])

    def test_declines(self):
        for t in ["mucho más bajo",                                   # sin pista
                  "sube el volumen de la trompeta y baja el kick",    # dos órdenes
                  "sube el volumen de las electronic",                # ambigua
                  "sube la trompeta porque no se oye bien",           # mezcla razones
                  "hazme una trompeta más alegre",                    # creativo
                  "sube el volumen del vocal flamenco"]:              # gain es un patrón: decide Maestro
            self.assertIsNone(router.exact_command(t, SESS), t)

    def test_lock_and_clamp(self):
        r = router.exact_command("sube el volumen del bajo", SESS)
        self.assertNotIn("cambios", r[0])
        self.assertIn("bloqueada", r[0]["mensaje"])
        s = {"tracks": [{"id": "d1", "name": "Pad", "kind": "x", "code": 's "p" # gain 2'}]}
        r = router.exact_command("sube el volumen del pad", s)
        self.assertIn("máximo", r[0]["mensaje"])


if __name__ == "__main__":
    unittest.main()
