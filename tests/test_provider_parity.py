"""0.38 [A0] Paridad entre proveedores: mapa rol -> modelo (con una config antigua de 0.37), prompt que cabe en la ventana,
<think> fuera del JSON, reintentos con espera, cancelar a mitad de una llamada, reparaciones por proveedor y salida
estructurada con marcha atrás si el servidor la rechaza."""
import json
import os
import sys
import tempfile
import threading
import time
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
os.environ["TIDAL_STUDIO_USERDATA"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "server"))
sys.path.insert(0, os.path.join(HERE, "fakes"))
import agents  # noqa: E402
import app  # noqa: E402
import assistant  # noqa: E402
import llm  # noqa: E402
import mock_providers as mp  # noqa: E402
import promptfit  # noqa: E402
import providers  # noqa: E402

OLD_037 = {   # config.json de 0.37: sin «models»; con claves que 0.38 no conoce
    "provider": "anthropic",
    "anthropic": {"api_key": "sk-old", "model": "claude-opus-5-5", "effort": "low", "mi_clave_rara": 7},
    "openai": {"base_url": "http://localhost:11434/v1", "api_key": "", "model": "qwen3:8b"},
    "agents": {"enabled": True, "profile": "balanced", "roles": {"bombo_caja": {"engines": ["haiku", "maestro"]}}},
    "ajuste_futuro": {"a": [1, 2]},
    "temperature": 0.4,
}


class RoleMap(unittest.TestCase):
    def load(self, saved):
        old = app.CONFIG_PATH
        with tempfile.TemporaryDirectory() as d:
            app.CONFIG_PATH = os.path.join(d, "config.json")
            with open(app.CONFIG_PATH, "w") as f:
                json.dump(saved, f)
            try:
                return app.load_config()
            finally:
                app.CONFIG_PATH = old

    def test_old_037_config_keeps_working_and_loses_nothing(self):
        cfg = self.load(OLD_037)
        self.assertEqual(cfg["ajuste_futuro"], {"a": [1, 2]})
        self.assertEqual(cfg["anthropic"]["mi_clave_rara"], 7)
        self.assertEqual(cfg["agents"]["roles"]["bombo_caja"]["engines"], ["haiku", "maestro"])
        self.assertEqual(cfg["temperature"], 0.4)
        self.assertEqual(cfg["models"]["anthropic"]["roles"], {})
        # el modelo de siempre es el rol «maestro»; los motores de la red salen de serie
        self.assertEqual(providers.model_for(cfg, "maestro"), "claude-opus-5-5")
        self.assertEqual(providers.model_for(cfg, "haiku"), "claude-haiku-5-5")
        self.assertEqual(agents.engine_cfg(cfg, "sonnet")["anthropic"]["model"], "claude-sonnet-5-5")
        self.assertEqual(agents.engine_cfg(cfg, "maestro")["anthropic"]["model"], "claude-opus-5-5")

    def test_openai_compatible_never_invents_a_model(self):
        cfg = self.load(dict(OLD_037, provider="openai"))
        for role in providers.ROLES:
            self.assertEqual(agents.engine_cfg(cfg, role)["openai"]["model"], "qwen3:8b")

    def test_user_map_per_provider_and_roundtrip(self):
        cfg = self.load(dict(OLD_037, provider="openai"))
        providers.clean_models({"openai": {"roles": {"haiku": "qwen3:1.7b", "bogus": "x"}, "context_window": 16384},
                                "nope": {"roles": {"haiku": "x"}}}, cfg)
        self.assertEqual(agents.engine_cfg(cfg, "haiku")["openai"]["model"], "qwen3:1.7b")
        self.assertEqual(agents.engine_cfg(cfg, "sonnet")["openai"]["model"], "qwen3:8b")
        self.assertNotIn("bogus", cfg["models"]["openai"]["roles"])
        self.assertEqual(providers.role_table(cfg)["context_window"], 16384)
        again = self.load(cfg)                                   # guardar y volver a cargar no cambia nada
        self.assertEqual(again["models"], cfg["models"])
        providers.clean_models({"openai": {"roles": {"haiku": ""}}}, cfg)   # vacío = valor de serie
        self.assertEqual(providers.model_for(cfg, "haiku"), "qwen3:8b")

    def test_role_table_for_the_settings_card(self):
        cfg = self.load(OLD_037)
        t = providers.role_table(cfg)
        self.assertEqual([r["role"] for r in t["roles"]], list(providers.ROLES))
        self.assertEqual({r["role"]: r["source"] for r in t["roles"]}, {"maestro": "main", "haiku": "default", "sonnet": "default", "opus": "default"})
        self.assertEqual((t["kind"], t["context_window"], t["repairs"]), ("anthropic", 200000, 2))
        loc = providers.role_table(cfg, "openai")
        self.assertEqual((loc["kind"], loc["context_window"], loc["repairs"], loc["attempts"]), ("local", 8192, 1, 2))
        json.dumps(t)

    def test_unreadable_models_value_is_kept_aside(self):
        cfg = self.load(dict(OLD_037, models="raro"))
        self.assertEqual(cfg["models_unreadable"], "raro")
        self.assertEqual(cfg["models"]["openai"]["roles"], {})

    def test_defaults_per_provider_kind(self):
        self.assertEqual(providers.context_window({"provider": "anthropic", "anthropic": {"model": "x"}}), 200000)
        self.assertEqual(providers.context_window({"provider": "claudecode", "claudecode": {"model": "opus[1m]"}}), 1000000)
        local = {"provider": "openai", "openai": {"base_url": "http://127.0.0.1:8080/v1", "model": "m"}}
        self.assertEqual(providers.kind(local), "local")
        self.assertEqual(providers.context_window(local), 8192)
        self.assertEqual(providers.repairs(local), 1)
        self.assertEqual(providers.repairs({"provider": "anthropic"}), 2)
        self.assertLessEqual(providers.output_budget(local, 100000), 4096)    # nunca más de media ventana
        self.assertGreaterEqual(providers.output_budget({"provider": "anthropic"}, 100), 8000)


class LocalRuntime(unittest.TestCase):
    def test_n_ctx_known_from_the_launched_model_and_from_props(self):
        import localmodel
        old = (localmodel.CTX, localmodel.RUNTIME.port)
        try:
            localmodel.CTX, localmodel.RUNTIME.port = 32768, 5599
            cfg = {"provider": "openai", "openai": {"base_url": "http://127.0.0.1:5599/v1", "model": "m"}}
            self.assertEqual(providers.context_window(cfg), 32768)
            localmodel.RUNTIME.port = 0
            cfg["openai"]["base_url"] = "http://127.0.0.1:1/v1"
            self.assertEqual(providers.context_window(cfg), 8192)         # no se sabe: 8K
        finally:
            localmodel.CTX, localmodel.RUNTIME.port = old

    def test_runtime_chat_retries_strips_think_and_falls_back_from_json_mode(self):
        import localmodel
        srv = mp.Mock(think=True, fail=[503], reject_format=True)
        rt = localmodel.Runtime()
        rt.start = lambda cfg, wait=True: True
        rt.port = srv.port
        try:
            raw = agents.local_chat({}, ["Instrucciones", ""], [{"role": "user", "content": "sube el tempo"}], 500, rt)
            self.assertNotIn("<think>", raw)
            self.assertEqual(json.loads(raw.strip().strip("`").replace("json\n", "", 1))["cambios"]["bpm"], 140)
            self.assertTrue(rt.no_json_mode)
            self.assertEqual(len(srv.requests), 3)    # 503, 400 por response_format, y la buena
        finally:
            srv.close()

    def test_local_prompt_is_fitted_to_n_ctx(self):
        import localmodel
        srv = mp.Mock()
        rt = localmodel.Runtime()
        rt.start = lambda cfg, wait=True: True
        rt.port = srv.port
        old = localmodel.CTX
        try:
            localmodel.CTX = 1024
            msgs = [{"role": "user", "content": "x" * 600}, {"role": "assistant", "content": "y" * 600}, {"role": "user", "content": "sube el tempo"}]
            agents.local_chat({}, ["Instrucciones", "skill " * 2000], msgs, 800, rt)
            sent = json.dumps(srv.requests[0]["body"]["messages"])
            self.assertLess(promptfit.tokens(sent), 1024)
            self.assertIn("sube el tempo", sent)
        finally:
            localmodel.CTX = old
            srv.close()


class Fit(unittest.TestCase):
    def prompt(self):
        core = "INSTRUCCIONES DE MAESTRO. " * 40
        skills = "".join(f"\n## Sección {i}\n" + "texto de skill " * 60 for i in range(30))
        state = "BPM actual: 120\n" + "\n".join(f"- d{i} · Pista{i} (percusion): s \"bd*4\" # gain 1 " + "x" * 80 for i in range(1, 9))
        hist = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"mensaje {i} " + "y" * 300} for i in range(12)]
        hist.append({"role": "user", "content": "AÑADE UN BAJO" + promptfit.STATE_MARK + state})
        return core, skills, state, hist

    def cfg(self, window):
        return {"provider": "openai", "openai": {"base_url": "http://127.0.0.1:1/v1", "model": "m"},
                "models": {"openai": {"context_window": window}}}

    def test_untouched_when_it_fits(self):
        core, skills, state, hist = self.prompt()
        s, m, rep = promptfit.fit(self.cfg(1000000), [core, skills], hist, 1000)
        self.assertFalse(rep["trimmed"])
        self.assertEqual((s, m), ([core, skills], hist))

    def test_small_window_trims_skills_then_state_then_history_never_core_or_user(self):
        core, skills, state, hist = self.prompt()
        total = sum(promptfit.tokens(x) for x in (core, skills, state)) + sum(promptfit.tokens(h["content"]) for h in hist[:-1])
        for window in (total // 2, 3000, 1800, 900):
            s, m, rep = promptfit.fit(self.cfg(window), [core, skills], hist, 400)
            self.assertEqual(s[0], core, "las instrucciones no se tocan")
            self.assertTrue(m[-1]["content"].startswith("AÑADE UN BAJO"), "el mensaje del alumno no se toca")
            self.assertEqual(m[-1]["role"], "user")
            self.assertEqual(m[0]["role"], "user")
            if not rep["over"]:
                after = sum(rep["after"].values())
                self.assertLessEqual(after, rep["available"], f"ventana {window}")
        # orden: con un recorte pequeño solo se tocan las skills
        s, m, rep = promptfit.fit(self.cfg(total - 400), [core, skills], hist, 400)
        self.assertLess(promptfit.tokens(s[1]), promptfit.tokens(skills))
        self.assertEqual(rep["dropped_messages"], 0)
        self.assertIn("BPM actual: 120", m[-1]["content"])
        # ventana muy pequeña: el historial y el estado también se recortan, el BPM se queda
        s, m, rep = promptfit.fit(self.cfg(1800), [core, skills], hist, 400)
        self.assertGreater(rep["dropped_messages"], 0)
        self.assertIn("BPM actual: 120", m[-1]["content"])
        self.assertEqual(s[1], "")

    def test_chat_completion_sends_the_trimmed_prompt(self):
        srv = mp.Mock()
        try:
            core, skills, state, hist = self.prompt()
            cfg = {"provider": "openai", "openai": {"base_url": srv.openai_base, "model": "m"}, "models": {"openai": {"context_window": 2500}}}
            llm.chat_completion(cfg, [core, skills], hist, max_tokens=300)
            sent = srv.requests[0]["body"]["messages"]
            text = json.dumps(sent)
            self.assertLess(promptfit.tokens(text), 2500)
            self.assertIn("INSTRUCCIONES DE MAESTRO", sent[0]["content"])
            self.assertIn("AÑADE UN BAJO", sent[-1]["content"])
        finally:
            srv.close()


class Reasoning(unittest.TestCase):
    def test_strip(self):
        s = providers.strip_reasoning
        self.assertEqual(s('<think>{"a":1}</think>{"b":2}'), '{"b":2}')
        self.assertEqual(s('antes <thinking>x</thinking> {"b":2}'), 'antes  {"b":2}')
        self.assertEqual(s('pensando {…} </think>{"b":2}'), '{"b":2}')          # plantilla que ya abrió el bloque
        self.assertEqual(s('{"b":2}<think>sin cerrar'), '{"b":2}')
        self.assertEqual(s("sin etiquetas"), "sin etiquetas")
        self.assertEqual(assistant._extract_json('<think>mira {"x": 1}</think>\n{"mensaje": "hola"}'), {"mensaje": "hola"})


class Http(unittest.TestCase):
    def cfg(self, srv, **kw):
        return dict({"provider": "openai", "openai": {"base_url": srv.openai_base, "model": "m"}, "retry": {"attempts": 3, "base": 0}}, **kw)

    def test_retries_429_and_5xx_then_succeeds(self):
        srv = mp.Mock(fail=[429, 503])
        try:
            out = llm.chat_completion(self.cfg(srv), "s", [{"role": "user", "content": "sube el tempo"}])
            self.assertIn("140", out)
            self.assertEqual(len(srv.requests), 3)
        finally:
            srv.close()

    def test_gives_up_after_the_attempts_and_does_not_retry_4xx(self):
        srv = mp.Mock(fail=[500, 500, 500, 500])
        try:
            with self.assertRaises(llm.LLMError):
                llm.chat_completion(self.cfg(srv), "s", [{"role": "user", "content": "x"}])
            self.assertEqual(len(srv.requests), 3)
        finally:
            srv.close()
        srv = mp.Mock(fail=[401])
        try:
            with self.assertRaises(llm.LLMError):
                llm.chat_completion(self.cfg(srv), "s", [{"role": "user", "content": "x"}])
            self.assertEqual(len(srv.requests), 1)
        finally:
            srv.close()

    def test_cancel_interrupts_a_slow_call(self):
        srv = mp.Mock(delay=5)
        ev = threading.Event()
        try:
            llm.set_cancel(ev)
            threading.Timer(0.3, ev.set).start()
            t0 = time.time()
            with self.assertRaises(llm.LLMCancelled):
                llm.chat_completion(dict(self.cfg(srv), openai={"base_url": srv.openai_base, "model": "m", "stream": False}), "s", [{"role": "user", "content": "x"}])
            self.assertLess(time.time() - t0, 3)
        finally:
            llm.set_cancel(None)
            srv.close()

    def test_cancel_during_backoff(self):
        srv = mp.Mock(fail=[503, 503, 503])
        ev = threading.Event()
        try:
            llm.set_cancel(ev)
            threading.Timer(0.3, ev.set).start()
            t0 = time.time()
            with self.assertRaises(llm.LLMCancelled):
                llm.chat_completion(dict(self.cfg(srv), retry={"attempts": 3, "base": 10}), "s", [{"role": "user", "content": "x"}])
            self.assertLess(time.time() - t0, 3)
        finally:
            llm.set_cancel(None)
            srv.close()

    def test_server_without_json_mode_falls_back_once_and_remembers(self):
        srv = mp.Mock(reject_format=True)
        try:
            llm.set_json_mode(True)
            cfg = self.cfg(srv)
            out = llm.chat_completion(cfg, "s", [{"role": "user", "content": "sube el tempo"}])
            self.assertIn("140", out)
            self.assertEqual(len(srv.requests), 2)
            self.assertIn("response_format", srv.requests[0]["body"])
            self.assertNotIn("response_format", srv.requests[1]["body"])
            llm.chat_completion(cfg, "s", [{"role": "user", "content": "sube el tempo"}])
            self.assertEqual(len(srv.requests), 3)               # ya no vuelve a pedirlo
            self.assertNotIn("response_format", srv.requests[2]["body"])
        finally:
            llm.set_json_mode(False)
            llm._NO_FORMAT.clear()
            srv.close()

    def test_structured_can_be_turned_off(self):
        srv = mp.Mock()
        try:
            llm.set_json_mode(True)
            cfg = self.cfg(srv, models={"openai": {"structured": "off"}})
            llm.chat_completion(cfg, "s", [{"role": "user", "content": "sube el tempo"}])
            self.assertNotIn("response_format", srv.requests[0]["body"])
        finally:
            llm.set_json_mode(False)
            srv.close()


if __name__ == "__main__":
    unittest.main()
