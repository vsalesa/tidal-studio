"""0.38 [A0] Matriz entre proveedores: las MISMAS peticiones de Maestro contra un `claude` falso, una API de Anthropic
falsa, un endpoint OpenAI-compatible falso y un servidor local (estilo llama.cpp, con <think> y ```json). Todos deben dar
JSON válido y el mismo resultado ya interpretado."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
sys.path.insert(0, os.path.join(HERE, "fakes"))
import agents  # noqa: E402
import assistant  # noqa: E402
import localmodel  # noqa: E402
import llm  # noqa: E402
import mock_providers as mp  # noqa: E402

REQUESTS = list(mp.SCRIPT)


def parsed(raw):
    r = assistant.parse_reply(raw)
    return {k: r.get(k) for k in ("mensaje", "cambios", "opciones")}


class Matrix(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cloud = mp.Mock()
        cls.local = mp.Mock(think=True)
        cls.cli = mp.fake_claude()
        cls._url = llm.ANTHROPIC_URL
        llm.ANTHROPIC_URL = cls.cloud.anthropic_url
        llm._FLAGS.clear()
        base = {"temperature": 0.2, "retry": {"attempts": 2, "base": 0},
                "anthropic": {"api_key": "k", "model": "claude-sonnet-5-5"},
                "claudecode": {"path": cls.cli, "model": "sonnet"},
                "openai": {"base_url": cls.cloud.openai_base, "api_key": "k", "model": "gpt-x"}}
        cls.cfgs = {
            "claudecode": dict(base, provider="claudecode"),
            "anthropic": dict(base, provider="anthropic"),
            "openai": dict(base, provider="openai"),
            "local": dict(base, provider="openai", openai={"base_url": cls.local.openai_base, "api_key": "", "model": "local"}),
        }

    @classmethod
    def tearDownClass(cls):
        llm.ANTHROPIC_URL = cls._url
        cls.cloud.close()
        cls.local.close()

    def ask(self, name, text, json_mode=True):
        system, msgs = assistant.build_messages([{"role": "user", "content": text}], {"bpm": 120, "tracks": []})
        llm.set_json_mode(json_mode)
        try:
            return llm.chat_completion(self.cfgs[name], [system, ""], msgs, max_tokens=800)
        finally:
            llm.set_json_mode(False)

    def test_same_valid_json_and_same_parsed_result_everywhere(self):
        for text in REQUESTS:
            results = {}
            for name in self.cfgs:
                raw = self.ask(name, text)
                errs, _ = assistant.check_reply(raw)
                self.assertEqual(errs, [], f"{name}: {text}: {errs} {raw[:120]!r}")
                results[name] = parsed(raw)
            first = results["claudecode"]
            for name, got in results.items():
                self.assertEqual(got, first, f"{name} difiere en «{text}»")

    def test_app_served_local_model_gives_the_same_result(self):
        rt = localmodel.Runtime()
        rt.start = lambda cfg, wait=True: True
        rt.port = self.local.port
        for text in REQUESTS:
            system, msgs = assistant.build_messages([{"role": "user", "content": text}], {"bpm": 120, "tracks": []})
            raw = agents.local_chat({}, [system, ""], msgs, 800, rt)
            self.assertEqual(assistant.check_reply(raw)[0], [])
            self.assertEqual(parsed(raw), parsed(self.ask("claudecode", text)))
        self.assertEqual(self.local.requests[-1]["body"]["response_format"], {"type": "json_object"})

    def test_think_is_removed_before_the_json(self):
        raw = self.ask("local", "pon un bombo")
        self.assertNotIn("<think>", raw)
        self.assertIsNotNone(assistant._extract_json(raw))
        self.assertEqual(assistant.parse_reply(raw)["cambios"]["pistas"][0]["id"], "d1")

    def test_structured_output_is_requested_where_available(self):
        n = len(self.cloud.requests)
        self.ask("anthropic", "sube el tempo")
        self.ask("openai", "sube el tempo")
        a, o = self.cloud.requests[n:n + 2]
        self.assertEqual(a["body"]["output_config"]["format"]["type"], "json_schema")
        self.assertEqual(o["body"]["response_format"], {"type": "json_object"})
        n = len(self.cloud.requests)
        self.ask("openai", "sube el tempo", json_mode=False)       # una llamada que no es de Maestro: sin formato
        self.assertNotIn("response_format", self.cloud.requests[n]["body"])
        n = len(self.local.requests)
        self.ask("local", "sube el tempo")
        self.assertEqual(self.local.requests[n]["body"]["response_format"], {"type": "json_object"})


if __name__ == "__main__":
    unittest.main()
