"""0.38.2 fase 1: silenciar/solo, efectos con paso fijo, tempo relativo y elegir opción, sin IA y sin órdenes inventadas.
Ejecuta: python3 -m unittest tests.test_quickcmd"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import router  # noqa: E402

S = {"bpm": 100, "tracks": [
    {"id": "d1", "name": "Trompeta", "kind": "melodia", "code": 's "sh" # gain 0.8 # room 0.3 # size 0.6'},
    {"id": "d2", "name": "Kick", "kind": "percusion", "code": 's "bd*4"'},
    {"id": "d3", "name": "Hat", "kind": "percusion", "code": 's "hh*8" # lpf (range 500 2000 sine)'},
    {"id": "d4", "name": "Bajo", "kind": "bajo", "code": 's "x"', "muted": True},
    {"id": "d5", "name": "Pad", "kind": "x", "code": 's "p"', "lock": {"all": True}}],
    "opciones_recientes": [{"titulo": "Fuerte", "cambios": {"pistas": [{"id": "d2", "codigo": 's "bd*8"'}]}}, {"titulo": "Vacía", "cambios": {}},
                           {"titulo": "Con mezcla", "cambios": {"pistas": [{"id": "d1", "codigo": "x"}]}, "volumen_db": -3}]}


def cmd(t, s=S, lang="es"):
    return router.exact_command(t, s, lang)


class MuteTest(unittest.TestCase):
    def test_mute_unmute_solo(self):
        self.assertEqual(cmd("silencia el kick")[0]["cambios"]["estado"], {"d2": {"muted": True}})
        self.assertEqual(cmd("apaga las trompetas")[0]["cambios"]["estado"], {"d1": {"muted": True}})
        self.assertEqual(cmd("enciende el bajo")[0]["cambios"]["estado"], {"d4": {"muted": False}})
        self.assertEqual(cmd("solo el kick")[0]["cambios"]["estado"], {"d2": {"solo": True}})
        self.assertEqual(cmd("mute the kick", S, "en")[3], "set-mute")

    def test_noop_and_lock(self):
        self.assertNotIn("cambios", cmd("silencia el bajo")[0])      # ya silenciado
        self.assertNotIn("cambios", cmd("silencia el pad")[0])       # bloqueado
        self.assertIn("bloqueada", cmd("silencia el pad")[0]["mensaje"])

    def test_declines(self):
        for t in ["apaga todo", "silencia el kick y el hat", "solo quiero bajar el kick", "apaga la luz"]:
            self.assertIsNone(cmd(t), t)


class EffectTest(unittest.TestCase):
    def code(self, t):
        return cmd(t)[0]["cambios"]["pistas"][0]["codigo"]

    def test_reverb(self):
        self.assertIn("# room 0.45", self.code("más reverb en las trompetas"))
        self.assertIn("# room 0.15", self.code("menos reverb a la trompeta"))
        self.assertNotIn("room", self.code("quita la reverb de la trompeta"))
        self.assertIn("# room 0.3 # size 0.6", self.code("más reverb en el kick"))       # no existía: se añade
        self.assertIn("# room 0.6", self.code("mucho más reverb en las trompetas"))     # paso grande

    def test_delay_and_filter(self):
        self.assertIn("# delay 0.3 # delaytime 0.25 # delayfeedback 0.4", self.code("más delay en el kick"))
        self.assertIn("# lpf 2500", self.code("más oscuro el kick"))

    def test_declines(self):
        for t in ["más brillante el hat",           # lpf es un patrón
                  "más reverb",                      # sin pista
                  "más reverb y menos delay en el kick", "sube la reverb y baja la trompeta", "más reverb en el kick porque suena seco",
                  "menos reverb del kick"]:          # el kick no tiene reverb: no hay nada que bajar → mensaje, sin cambios
            r = cmd(t)
            self.assertTrue(r is None or "cambios" not in r[0], t)

    def test_no_volume_hijack(self):
        self.assertEqual(cmd("sube la reverb del bajo")[3], "set-effect")      # no es «sube el volumen del bajo»
        self.assertEqual(cmd("sube el bajo")[3], "set-volume")


class TempoOptionTest(unittest.TestCase):
    def test_tempo_rel(self):
        self.assertEqual(cmd("más rápido")[0]["cambios"]["bpm"], 110)
        self.assertEqual(cmd("baja la velocidad")[0]["cambios"]["bpm"], 90)
        self.assertEqual(cmd("sube el tempo un poco")[0]["cambios"]["bpm"], 105)
        self.assertEqual(cmd("mucho más lento")[0]["cambios"]["bpm"], 80)
        self.assertEqual(cmd("pon el tempo a 90")[0]["cambios"]["bpm"], 90)   # con número manda la regla de siempre
        self.assertIsNone(cmd("más rápido el kick y sube la trompeta"))

    def test_tempo_lock_and_range(self):
        self.assertNotIn("cambios", cmd("más rápido", {**S, "bpm_lock": True})[0])
        self.assertIn("máximo", cmd("más rápido", {**S, "bpm": 220})[0]["mensaje"])

    def test_pick_option(self):
        r = cmd("me quedo con la A")
        self.assertEqual(r[3], "pick-option")
        self.assertEqual(r[0]["cambios"]["pistas"][0]["codigo"], 's "bd*8"')
        self.assertEqual(cmd("A")[3], "pick-option")
        self.assertIsNone(cmd("la B"))                                  # opción sin cambios
        self.assertIsNone(cmd("la C"))                                  # lleva ajustes de mezcla propios
        self.assertIsNone(cmd("la D"))                                  # no existe
        self.assertIsNone(cmd("me quedo con la A", {"tracks": []}))     # no hay opciones
        self.assertIsNone(cmd("me quedo con la A pero más fuerte"))


if __name__ == "__main__":
    unittest.main()
