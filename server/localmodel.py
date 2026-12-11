"""Modelo local de la Pasarela (0.28): un llama-server de llama.cpp en este mismo equipo.

La app lo instala y lo sirve ella misma (0.33: descarga con hash y recomendación según tu GPU, ver localsetup.py) y se enciende o apaga con UN botón (Ajustes → Maestro).
Solo entiende lo que pides (devuelve el contrato de intención de gateway.py); nunca compone música ni cuenta como
llamada a Claude. Reglas del diseño:
  · solo escucha en 127.0.0.1, en un puerto libre al azar, y lo detiene la propia app al salir;
  · se carga la primera vez que hace falta y se descarga solo tras un rato sin uso (RAM libre);
  · corre con prioridad baja y la mitad de los núcleos para no cortar el audio (SuperCollider va primero);
  · si falta el programa o el modelo, o tarda más del tope, la petición sigue como siempre (reglas → Claude).
"""
import atexit
import json
import os
import platform
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

import paths
import llm

DEFAULT_MODEL = "qwen2.5-1.5b-instruct-q4_k_m"
CTX = 2048              # tokens de contexto del modelo (Ajustes → Límites)
TIMEOUT = 8.0           # segundos como mucho por petición (Ajustes → Límites)
IDLE_UNLOAD = 600       # segundos sin uso antes de descargar el modelo de la memoria
MIN_CONF = 0.8          # confianza mínima del contrato para actuar sin Claude (Ajustes → Límites)
_EXE = "llama-server.exe" if sys.platform.startswith("win") else "llama-server"


def find_binary():
    env = (os.environ.get("TIDAL_LLAMA_SERVER") or "").strip()
    # el motor bajado por la app (puede ser la versión GPU) va antes que el CPU incluido en el instalador
    for p in ([env] if env else []) + [os.path.join(paths.MODELS, "engine", _EXE), os.path.join(paths.ROOT, "bin", _EXE),
                                       os.path.join(paths.ROOT, "models", _EXE)]:
        if p and os.path.isfile(p):
            return p
    return ""


def engine_backend():
    """metal · vulkan · cpu: qué motor está en uso (lo anota el instalador junto al motor; el incluido es Metal en Mac ARM, CPU en el resto)."""
    b = find_binary()
    if not b:
        return ""
    try:
        if os.path.dirname(b) == os.path.join(paths.MODELS, "engine"):
            with open(os.path.join(os.path.dirname(b), "backend.txt")) as f:
                v = f.read().strip()
            if v in ("metal", "vulkan", "cpu"):
                return v
    except OSError:
        pass
    return "metal" if (sys.platform == "darwin" and platform.machine().lower() in ("arm64", "aarch64")) else "cpu"


def find_model(model_id):
    for d in (os.path.join(paths.ROOT, "models"), paths.MODELS):
        p = os.path.join(d, model_id + ".gguf")
        if os.path.isfile(p):
            return p
    return ""


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def settings(cfg):
    c = (cfg or {}).get("local_model")
    c = c if isinstance(c, dict) else {}
    return {"enabled": bool(c.get("enabled", False)), "model_id": str(c.get("model_id") or DEFAULT_MODEL)[:80]}


class Runtime:
    def __init__(self):
        self.lock = threading.RLock()
        self.proc = None
        self.port = 0
        self.no_json_mode = False
        self.state = "off"          # off · missing · stopped · loading · ready · error
        self.error = ""
        self.model_id = DEFAULT_MODEL
        self.load_ms = None
        self.last_ms = None
        self.tok_per_s = None
        self.stats = {"calls": 0, "ok": 0, "errors": 0, "timeouts": 0}
        self.last_used = 0.0
        self.device = ""
        self._gpu_name = ""
        self._timing = {}
        self.prompt_tok_s = None    # lectura del prompt (timings de llama-server)
        self.gen_tok_s = None       # escritura de la respuesta
        self.last_usage = (0, 0)    # tokens del último chat (gratis: corre en tu equipo)
        self._timer = None
        atexit.register(self.stop)

    # ------------------------------------------------------------ estado
    def status(self, cfg):
        st = settings(cfg)
        binary, model = find_binary(), find_model(st["model_id"])
        state = self.state
        if not st["enabled"]:
            state = "off"
        elif not binary or not model:
            state = "missing"
        elif state in ("off", "missing"):
            state = "stopped"
        size = os.path.getsize(model) // (1024 * 1024) if model else None
        return {"enabled": st["enabled"], "state": state, "model_id": st["model_id"], "model_mb": size, "binary": bool(binary),
                "model_found": bool(model), "device": self._device(), "backend": engine_backend(),
                "load_ms": self.load_ms, "last_ms": self.last_ms, "tokens_per_s": self.tok_per_s, "prompt_tokens_per_s": self.prompt_tok_s, "gen_tokens_per_s": self.gen_tok_s, "error": self.error or None,
                "stats": dict(self.stats), "idle_unload_s": IDLE_UNLOAD}

    def _device(self):
        """El dispositivo REAL del motor instalado: Metal, Vulkan (con el nombre de la GPU) o CPU."""
        b = engine_backend()
        if b == "metal":
            return "Metal"
        if b == "vulkan":
            if not self._gpu_name:
                try:
                    import localsetup
                    self._gpu_name = localsetup.detect_hardware().get("gpu_name") or ""
                except Exception:  # noqa: BLE001
                    self._gpu_name = ""
            return "Vulkan" + (f" · {self._gpu_name}" if self._gpu_name else "")
        return "CPU"

    def last_timing(self):
        """Tiempos reales del último chat según llama-server (leer el prompt = primer token): para el Monitor."""
        t = self._timing
        return {"ttft_ms": int(t["ttft_ms"]), "gen_ms": int(t.get("gen_ms") or 0), "gen_out": int(t.get("gen_out") or 0)} if t.get("ttft_ms") else {}

    # ------------------------------------------------------------ ciclo de vida
    def _cmd(self, binary, model):
        threads = max(1, (os.cpu_count() or 2) // 2)
        cmd = [binary, "-m", model, "--host", "127.0.0.1", "--port", str(self.port), "-c", str(int(CTX)), "-t", str(threads), "--no-webui"]
        if engine_backend() in ("metal", "vulkan"):
            cmd += ["-ngl", "99"]    # toda la red en la GPU: Metal (Mac), Vulkan (NVIDIA/AMD/Intel en Windows y Linux)
        return cmd

    def start(self, cfg, wait=True):
        """Lo arranca si hace falta. Devuelve True si queda listo."""
        st = settings(cfg)
        with self.lock:
            if not st["enabled"]:
                return False
            if self.state == "ready" and self.proc and self.proc.poll() is None and self.model_id == st["model_id"]:
                return True
            self.stop()
            binary, model = find_binary(), find_model(st["model_id"])
            if not binary or not model:
                self.state, self.error = "missing", "falta el programa o el modelo"
                return False
            self.model_id, self.port, self.state, self.error = st["model_id"], _free_port(), "loading", ""
            kw = {}
            if sys.platform.startswith("win"):
                kw["creationflags"] = 0x00004000 | 0x08000000   # BELOW_NORMAL_PRIORITY_CLASS | CREATE_NO_WINDOW
            else:
                kw["preexec_fn"] = lambda: os.nice(10)
            try:
                self.proc = subprocess.Popen(self._cmd(binary, model), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)
            except OSError as e:
                self.state, self.error = "error", str(e)[:200]
                return False
            t0 = time.time()
        ok = self._wait_ready(t0, timeout=120 if wait else 0)
        return ok

    def _wait_ready(self, t0, timeout):
        end = t0 + timeout
        while True:
            if self.proc is None or self.proc.poll() is not None:
                with self.lock:
                    self.state, self.error = "error", "el modelo se cerró al arrancar"
                return False
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/health", timeout=1) as r:
                    if r.status == 200:
                        with self.lock:
                            self.state, self.load_ms = "ready", int((time.time() - t0) * 1000)
                            self.last_used = time.time()
                        self._arm_idle()
                        return True
            except Exception:  # noqa: BLE001  aún cargando
                pass
            if time.time() > end:
                return self.state == "ready"
            time.sleep(0.15)

    def _arm_idle(self):
        if self._timer:
            self._timer.cancel()
        self._timer = threading.Timer(60, self._idle_check)
        self._timer.daemon = True
        self._timer.start()

    def _idle_check(self):
        with self.lock:
            if self.state == "ready" and time.time() - self.last_used > IDLE_UNLOAD:
                self.stop()
                self.state = "stopped"
                return
        if self.state == "ready":
            self._arm_idle()

    def stop(self):
        with self.lock:
            p, self.proc = self.proc, None
            if self._timer:
                self._timer.cancel()
                self._timer = None
            if self.state in ("ready", "loading"):
                self.state = "stopped"
        if p and p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=5)
            except Exception:  # noqa: BLE001
                try:
                    p.kill()
                except Exception:  # noqa: BLE001
                    pass

    # ------------------------------------------------------------ uso
    def chat(self, cfg, messages, schema=None, max_tokens=200, json_mode=False):
        """Una respuesta JSON del modelo. Devuelve (texto, ms) o lanza RuntimeError (la Pasarela sigue sin modelo)."""
        if not self.start(cfg):
            raise RuntimeError(self.error or "modelo local no disponible")
        body = {"messages": messages, "temperature": 0, "max_tokens": max_tokens, "stream": False}
        if json_mode and not schema and not self.no_json_mode:
            body["response_format"] = {"type": "json_object"}     # llama.cpp: gramática JSON
        if schema:
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "intent", "strict": True, "schema": schema}}
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        t0 = time.time()
        self.stats["calls"] += 1
        try:
            def go(ev):   # reintenta 503 (cargando) / 5xx y se puede cancelar (0.38)
                with llm._open(req, float(TIMEOUT), {"attempts": 2, "base": 0.5}, ev) as r:
                    return json.loads(r.read().decode("utf-8"))
            data = llm._cancellable(go)
        except llm.LLMCancelled:
            self.stats["calls"] -= 1
            raise
        except urllib.error.HTTPError as e:
            if e.code in (400, 422) and "response_format" in body and not schema:
                self.no_json_mode = True       # este llama-server no admite JSON mode: se recuerda y se repite sin él
                self.stats["calls"] -= 1
                return self.chat(cfg, messages, schema, max_tokens, False)
            self.stats["errors"] += 1
            raise RuntimeError(f"modelo local: HTTP {e.code}")
        except socket.timeout:
            self.stats["timeouts"] += 1
            raise RuntimeError("el modelo local tardó demasiado")
        except Exception as e:  # noqa: BLE001
            self.stats["errors"] += 1
            raise RuntimeError(f"modelo local: {str(e)[:120]}")
        ms = int((time.time() - t0) * 1000)
        self.last_used = time.time()
        self.last_ms = ms
        tm = data.get("timings") or {}
        toks = (data.get("usage") or {}).get("completion_tokens")
        self._timing = {k: v for k, v in (("ttft_ms", tm.get("prompt_ms")), ("gen_ms", tm.get("predicted_ms")), ("gen_out", tm.get("predicted_n"))) if v}
        if tm.get("predicted_per_second"):    # velocidad real de llama-server, sin contar la lectura del prompt
            self.gen_tok_s = round(float(tm["predicted_per_second"]), 1)
            self.tok_per_s = self.gen_tok_s
            if tm.get("prompt_per_second"):
                self.prompt_tok_s = round(float(tm["prompt_per_second"]), 1)
        elif toks and ms:
            self.tok_per_s = round(1000 * toks / ms, 1)
        self.stats["ok"] += 1
        u = data.get("usage") or {}
        self.last_usage = (int(u.get("prompt_tokens") or 0), int(u.get("completion_tokens") or 0))
        self.stats["tokens_in"] = self.stats.get("tokens_in", 0) + self.last_usage[0]
        self.stats["tokens_out"] = self.stats.get("tokens_out", 0) + self.last_usage[1]
        try:
            return llm.providers.strip_reasoning(data["choices"][0]["message"]["content"] or ""), ms
        except (KeyError, IndexError, TypeError):
            raise RuntimeError("respuesta vacía del modelo local")


RUNTIME = Runtime()
