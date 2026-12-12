"""0.28: contrato de intención, ciclo de vida del modelo local y orden de la Pasarela.
Usa un llama-server falso (tests/fakes/fake_llama_server.py): el modelo real no hace falta para probar la lógica.
Ejecuta: python3 -m unittest tests.test_gateway"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
import gateway  # noqa: E402
import localmodel  # noqa: E402

FAKE = os.path.join(HERE, "fakes", "fake_llama_server.py")
SESS = {"bpm": 120, "tracks": [{"id": "d1", "name": "Bombo"}, {"id": "d3", "name": "Hat", "lock": {"all": True}}]}


def _touch(path, n):
    with open(path, "wb") as f:
        f.write(b"x" * n)


class ValidateTest(unittest.TestCase):
    def good(self, **kw):
        d = {"speech_act": "command", "abstain": False, "intents": [{"type": "set_tempo", "args": {"bpm": 90}, "evidence": "a 90", "confidence": 0.95}]}
        d.update(kw)
        return d

    def test_validate(self):
        self.assertIsNotNone(gateway.validate(json.dumps(self.good())))
        self.assertIsNone(gateway.validate("no json"))
        self.assertIsNone(gateway.validate({"speech_act": "x", "intents": []}))
        bad = self.good()
        bad["intents"][0]["type"] = "rm -rf"
        self.assertIsNone(gateway.validate(bad))

    def test_accept_rules(self):
        c = gateway.validate(self.good())
        self.assertEqual(gateway.accept(c, "ponlo a 90 de tempo", SESS, 0.8)[1], "")
        self.assertEqual(gateway.accept(c, "ponlo a 90 de tempo", SESS, 0.8)[0]["type"], "set_tempo")
        self.assertIn("evidencia", gateway.accept(c, "otra cosa", SESS, 0.8)[1])          # evidencia inventada
        self.assertIn("confianza", gateway.accept(gateway.validate(self.good(intents=[dict(self.good()["intents"][0], confidence=0.5)])), "a 90", SESS, 0.8)[1])
        self.assertIn("abstiene", gateway.accept(gateway.validate(self.good(abstain=True)), "a 90", SESS, 0.8)[1])
        two = self.good(intents=self.good()["intents"] * 2)
        self.assertIn("única", gateway.accept(gateway.validate(two), "a 90", SESS, 0.8)[1])
        far = self.good(intents=[dict(self.good()["intents"][0], args={"bpm": 900})])
        self.assertIn("rango", gateway.accept(gateway.validate(far), "a 90", SESS, 0.8)[1])
        guess = gateway.validate(self.good(intents=[{"type": "set_tempo", "args": {"bpm": 120}, "evidence": "tempo", "confidence": 0.95}]))
        self.assertIn("no está escrito", gateway.accept(guess, "sube el tempo", SESS, 0.8)[1])   # 120 inventado
        self.assertIn("tempo", gateway.accept(c, "a 90 de golpe", SESS, 0.8)[1])        # 90 sin hablar de tempo
        rm = self.good(intents=[{"type": "remove_track", "args": {"track": "d1"}, "evidence": "quítame la d1", "confidence": 0.9}])
        self.assertEqual(gateway.accept(gateway.validate(rm), "quítame la d1", SESS, 0.8)[1], "")


class PromptExampleTest(unittest.TestCase):
    def test_examples_do_not_teach_bpm_120(self):
        """0.36.1: los ejemplos del prompt llevaban "bpm": 120 en "cambios" y Maestro lo copiaba en cada respuesta."""
        import assistant
        for p in (assistant.SYSTEM_PROMPT, assistant.VARIANTS_PROMPT):
            self.assertNotIn('"bpm": 120', p)
        self.assertIn('"bpm" SOLO si', assistant.SYSTEM_PROMPT)


class RuntimeTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        _touch(os.path.join(self.d, "m.gguf"), 2048)
        os.environ["TIDAL_LLAMA_SERVER"] = FAKE
        self._find = localmodel.find_model
        localmodel.find_model = lambda mid: os.path.join(self.d, "m.gguf")
        self.cfg = {"local_model": {"enabled": True, "model_id": "m"}}
        self.rt = localmodel.Runtime()
        self.old = (localmodel.TIMEOUT,)

    def tearDown(self):
        self.rt.stop()
        localmodel.find_model = self._find
        os.environ.pop("TIDAL_LLAMA_SERVER", None)
        os.environ.pop("FAKE_DELAY", None)
        localmodel.TIMEOUT = self.old[0]

    def test_status_off_missing_ready(self):
        self.assertEqual(self.rt.status({})["state"], "off")
        self.assertEqual(self.rt.status(self.cfg)["state"], "stopped")
        localmodel.find_model = lambda mid: ""
        self.assertEqual(self.rt.status(self.cfg)["state"], "missing")
        localmodel.find_model = lambda mid: os.path.join(self.d, "m.gguf")
        self.assertTrue(self.rt.start(self.cfg))
        st = self.rt.status(self.cfg)
        self.assertEqual((st["state"], st["model_mb"]), ("ready", 0))
        self.assertIsNotNone(st["load_ms"])
        self.rt.stop()
        self.assertEqual(self.rt.status(self.cfg)["state"], "stopped")

    def test_loopback_only_and_chat(self):
        self.rt.start(self.cfg)
        self.assertTrue(self.rt.proc.args[self.rt.proc.args.index("--host") + 1] == "127.0.0.1")
        raw, ms = self.rt.chat(self.cfg, [{"role": "user", "content": "pon el tempo a 100"}], schema=gateway.SCHEMA)
        self.assertEqual(json.loads(raw)["intents"][0]["args"]["bpm"], 100)
        self.assertEqual(self.rt.stats["ok"], 1)

    def test_timeout_falls_back(self):
        os.environ["FAKE_DELAY"] = "2"
        localmodel.TIMEOUT = 0.3
        with self.assertRaises(RuntimeError):
            self.rt.chat(self.cfg, [{"role": "user", "content": "x"}])
        self.assertEqual(self.rt.stats["timeouts"], 1)

    def test_disabled_never_starts(self):
        self.assertFalse(self.rt.start({}))
        self.assertIsNone(self.rt.proc)


class ResolveTest(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        _touch(os.path.join(self.d, "m.gguf"), 1)
        os.environ["TIDAL_LLAMA_SERVER"] = FAKE
        self._find = localmodel.find_model
        localmodel.find_model = lambda mid: os.path.join(self.d, "m.gguf")
        self._rt = localmodel.RUNTIME
        localmodel.RUNTIME = localmodel.Runtime()
        self.cfg = {"local_model": {"enabled": True, "model_id": "m"}}

    def tearDown(self):
        localmodel.RUNTIME.stop()
        localmodel.RUNTIME = self._rt
        localmodel.find_model = self._find
        os.environ.pop("TIDAL_LLAMA_SERVER", None)
        os.environ.pop("FAKE_REPLY", None)

    def test_parser_first_no_model(self):
        r = gateway.resolve("pon el tempo a 100", SESS, {}, "es")
        self.assertEqual((r[3], r[4]), ("set-tempo", "command"))

    def test_local_model_understands_free_phrasing(self):
        r = gateway.resolve("ponlo a tempo 90 anda", SESS, self.cfg, "es")
        self.assertEqual((r[3], r[4], r[0]["cambios"]["bpm"]), ("set-tempo", "local-model", 90))
        self.assertTrue(r[5]["accepted"])

    def test_creative_goes_on_to_claude(self):
        r = gateway.resolve("hazme un bajo más funky", SESS, self.cfg, "es")
        self.assertIsInstance(r, dict)          # sin respuesta local: sigue hacia Claude
        self.assertFalse(r["trace"]["accepted"])

    def test_locked_track_never_removed(self):
        r = gateway.resolve("quítame la d3 porfa, quita d3", SESS, self.cfg, "es")
        self.assertNotIn("cambios", r[0])

    def test_model_off_returns_none(self):
        self.assertIsNone(gateway.resolve("hazme un bajo más funky", SESS, {}, "es"))

    def test_hallucinated_tempo_is_rejected(self):
        """0.36.1: el modelo local devolvía set_tempo 120 para casi cualquier petición («Tempo set to 120 BPM»)."""
        for text, ev in (("hazme un bajo más funky", "hazme"), ("add a jazzy piano", "add"), ("make the tempo feel groovier", "the tempo")):
            os.environ["FAKE_REPLY"] = json.dumps({"speech_act": "command", "abstain": False, "intents": [
                {"type": "set_tempo", "args": {"bpm": 120}, "evidence": ev, "confidence": 0.95}]})
            r = gateway.resolve(text, SESS, self.cfg, "en")
            self.assertIsInstance(r, dict, text)          # no responde «Tempo set to 120»: sigue hacia Claude
            self.assertFalse(r["trace"]["accepted"])

    def test_hallucinated_remove_is_rejected(self):
        os.environ["FAKE_REPLY"] = json.dumps({"speech_act": "command", "abstain": False, "intents": [
            {"type": "remove_track", "args": {"track": "d1"}, "evidence": "bombo", "confidence": 0.95}]})
        self.assertIsInstance(gateway.resolve("el bombo suena genial", SESS, self.cfg, "es"), dict)

    def test_garbage_from_model_is_rejected(self):
        os.environ["FAKE_REPLY"] = "not json at all"
        r = gateway.resolve("ponlo a tempo 90 anda", SESS, self.cfg, "es")
        self.assertFalse(r["trace"]["accepted"])


if __name__ == "__main__":
    unittest.main()


class BenchHarnessTest(unittest.TestCase):
    """El banco de 0.28 (tools/intent_bench.py) funciona con el servidor falso. La puerta real (precisión ≥ 99 %, 0 falsas
    ejecuciones, p95 ≤ 3 s) se mide con el modelo de verdad en CI/instalador; el falso solo prueba el arnés."""

    def test_gold_is_balanced_and_bench_runs(self):
        sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
        import intent_bench
        gold = json.load(open(intent_bench.GOLD, encoding="utf-8"))
        self.assertGreaterEqual(len(gold), 40)
        self.assertGreaterEqual(sum(1 for g in gold if g["expect"]), 15)
        self.assertGreaterEqual(sum(1 for g in gold if not g["expect"]), 15)
        d = tempfile.mkdtemp()
        _touch(os.path.join(d, "m.gguf"), 1)
        os.environ["TIDAL_LLAMA_SERVER"] = FAKE
        find, rt = localmodel.find_model, localmodel.RUNTIME
        localmodel.find_model = lambda mid: os.path.join(d, "m.gguf")
        localmodel.RUNTIME = localmodel.Runtime()
        try:
            r = intent_bench.run({"local_model": {"enabled": True, "model_id": "m"}}, gold[:12])
        finally:
            localmodel.RUNTIME.stop()
            localmodel.RUNTIME, localmodel.find_model = rt, find
            os.environ.pop("TIDAL_LLAMA_SERVER", None)
        self.assertEqual(r["n"], 12)
        self.assertGreaterEqual(r["executed"], 3)
        self.assertEqual(r["false_executions"], 0)
