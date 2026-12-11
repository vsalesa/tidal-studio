"""
Conexión con la IA.

Dos tipos de proveedor:
  - "openai":    cualquier API compatible con OpenAI (/v1/chat/completions):
                 OpenAI, OpenRouter, Groq, Mistral, DeepSeek, Together, Ollama, LM Studio, vLLM…
  - "anthropic": Claude, usando la Messages API de Anthropic.
  - "claudecode": Claude a través del comando `claude` (Claude Code) instalado en el ordenador:
                 usa la sesión iniciada con tu suscripción Pro/Max, sin clave de API.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request

import net
import promptfit
import providers


ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"


class LLMError(Exception):
    pass


class LLMTimeout(LLMError):
    """La IA se quedó callada demasiado tiempo. Maestro propone entonces partir la petición en un plan."""


class LLMCancelled(LLMError):
    """El alumno pulsó Cancelar: se corta la llamada a la IA y no se aplica nada."""


# Evento de cancelación de la petición en curso en este hilo (lo pone app.py antes de llamar a la IA)
import threading as _threading
_local = _threading.local()


def set_cancel(ev):
    _local.cancel = ev


def _cancelled():
    ev = getattr(_local, "cancel", None)
    return bool(ev and ev.is_set())


def _check_cancel():
    if _cancelled():
        raise LLMCancelled("Cancelado")


def set_json_mode(on):
    """Maestro espera un objeto JSON: app.py lo activa para la petición de chat (salida estructurada si el proveedor la tiene)."""
    _local.json_mode = bool(on)


def _json_mode():
    return bool(getattr(_local, "json_mode", False))


# «response_format» / esquema que un servidor ya rechazó (se recuerda para no volver a pedirlo)
_NO_FORMAT = set()
RETRY_CODES = (429, 500, 502, 503, 504, 529)
_FORMAT_REJECT = re.compile(r"response_format|json_object|json_schema|output_config|json mode|grammar", re.I)


def _sleep(seconds, ev):
    """Reposo que se corta al cancelar. True si se canceló."""
    if ev is None:
        time.sleep(seconds)
        return False
    return ev.wait(seconds)


def _open(req, timeout, pol=None, ev=None):
    """net.urlopen con reintentos y reposo creciente en 429/5xx y cortes de conexión; se corta al cancelar."""
    pol = pol or getattr(_local, "policy", None) or {"attempts": 1, "base": 1.0}
    ev = ev if ev is not None else getattr(_local, "cancel", None)
    n = 0
    while True:
        if ev is not None and ev.is_set():
            raise LLMCancelled("Cancelado")
        try:
            return net.urlopen(req, timeout=timeout)
        except urllib.error.HTTPError as e:
            if e.code not in RETRY_CODES or n + 1 >= pol["attempts"]:
                raise
            try:
                delay = float(e.headers.get("Retry-After")) if e.headers and e.headers.get("Retry-After") else None
            except (TypeError, ValueError):
                delay = None
            why = f"HTTP {e.code}"
            e.close()
        except urllib.error.URLError as e:
            if isinstance(e.reason, TimeoutError) or not isinstance(e.reason, ConnectionError) or n + 1 >= pol["attempts"]:
                raise
            delay, why = None, "conexión cortada / connection dropped"
        delay = min(30.0, delay if delay is not None else pol["base"] * (2 ** n))
        n += 1
        log(f"  {why}: reintento / retry {n}/{pol['attempts'] - 1} en/in {delay:.1f}s")
        if _sleep(delay, ev):
            raise LLMCancelled("Cancelado")


def _cancellable(fn):
    """Ejecuta una llamada bloqueante en otro hilo para poder cortarla al cancelar (la conexión se abandona)."""
    ev = getattr(_local, "cancel", None)
    if ev is None:
        return fn(None)
    box = {}

    def work():
        try:
            box["v"] = fn(ev)
        except BaseException as e:  # noqa: BLE001  se relanza en el hilo que llamó
            box["e"] = e
    t = _threading.Thread(target=work, daemon=True)
    t.start()
    while t.is_alive():
        t.join(0.15)
        if ev.is_set():
            raise LLMCancelled("Cancelado")
    if "e" in box:
        raise box["e"]
    return box["v"]


class _watch:
    """Mientras se lee un stream: si se cancela, cierra la conexión para que la lectura bloqueada termine."""
    def __init__(self, resp):
        self.resp, self.done, self.ev = resp, _threading.Event(), getattr(_local, "cancel", None)

    def __enter__(self):
        if self.ev is not None:
            _threading.Thread(target=self._run, daemon=True).start()
        return self

    def _run(self):
        while not self.done.wait(0.25):
            if self.ev.is_set():
                try:
                    self.resp.close()
                except Exception:  # noqa: BLE001
                    pass
                return

    def __exit__(self, *a):
        self.done.set()


DEFAULT_TIMEOUT = 300  # segundos que la IA puede estar SIN mandar nada (si va respondiendo, no se corta)


def timeout_for(cfg, provider=None):
    c = cfg.get(provider or cfg.get("provider") or "") or {}
    try:
        return max(30, int(c.get("timeout") or cfg.get("ai_timeout") or DEFAULT_TIMEOUT))
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT


def join_system(system):
    """El prompt de sistema puede venir en trozos [fijo, variable] para la caché de prompts; junto para quien no la usa."""
    if isinstance(system, (list, tuple)):
        return "\n".join(x for x in system if x)
    return system


_usage = _threading.local()


def note_usage(usage):
    """Suma los tokens de una respuesta al contador del hilo (para el monitor RAG). Sirve para todos los proveedores."""
    if not isinstance(usage, dict):
        return
    def num(*keys):
        for k in keys:
            try:
                v = int(usage.get(k) or 0)
            except (TypeError, ValueError):
                v = 0
            if v:
                return v
        return 0
    cur = getattr(_usage, "v", None) or _blank()
    cur["in"] += num("input_tokens", "prompt_tokens")
    cur["out"] += num("output_tokens", "completion_tokens")
    _usage.v = cur


def _blank():
    # ttft_ms / first_text_ms = None → no medido (llamada sin streaming): nunca un 0 inventado
    return {"in": 0, "out": 0, "cached": 0, "ttft_ms": None, "first_text_ms": None, "gen_ms": 0, "gen_out": 0}


def take_usage():
    """Tokens y tiempos contados en este hilo desde la última llamada ({"in", "out", "cached", "ttft_ms", "first_text_ms",
    "gen_ms", "gen_out"}), y pone el contador a cero. ttft_ms = primera señal de vida (primer razonamiento o texto);
    first_text_ms = primer texto de la respuesta; gen_out/gen_ms = tokens y milisegundos de escritura (tok/s = gen_out/gen_ms)."""
    cur = getattr(_usage, "v", None) or _blank()
    _usage.v = None
    return cur


def mark_first(text=False):
    """Los analizadores de streaming lo llaman con cada trozo recibido: la primera vez fija el TTFT de la llamada en curso."""
    c = getattr(_usage, "call", None)
    if c is None:
        return
    now = time.time()
    if c["first"] is None:
        c["first"] = now
    if text and c["text"] is None:
        c["text"] = now


def _call_begin():
    cur = getattr(_usage, "v", None)
    _usage.call = {"t0": time.time(), "first": None, "text": None, "out0": (cur or {}).get("out", 0)}


def _call_end(ok):
    c, _usage.call = getattr(_usage, "call", None), None
    if not c or c["first"] is None:       # sin streaming: no hay dato (no se inventa)
        return
    cur = getattr(_usage, "v", None)
    if cur is None:
        cur = _usage.v = _blank()
    if cur.get("ttft_ms") is None:
        cur["ttft_ms"] = int((c["first"] - c["t0"]) * 1000)
        if c["text"] is not None:
            cur["first_text_ms"] = int((c["text"] - c["t0"]) * 1000)
    out, ms = cur["out"] - c["out0"], int((time.time() - c["first"]) * 1000)
    if ok and out > 0 and ms > 0:
        cur["gen_out"] += out
        cur["gen_ms"] += ms


def _cache_note(usage, on_event):
    """Cuántos tokens de instrucciones ha reutilizado el proveedor de su caché (no se vuelven a procesar)."""
    note_usage(usage)
    try:
        n = int((usage or {}).get("cache_read_input_tokens") or ((usage or {}).get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    except (TypeError, ValueError):
        n = 0
    if n:
        cur = getattr(_usage, "v", None)
        if cur is not None:
            cur["cached"] += n
        log(f"  caché de prompt / prompt cache: {n} tokens reutilizados / reused")
        if on_event:
            on_event("cache", str(n))
    return n


def _post(url, headers, body, timeout=120):
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "tidal-studio/0.1")
    for k, v in headers.items():
        req.add_header(k, v)
    pol = getattr(_local, "policy", None)
    try:
        def go(ev):
            with _open(req, timeout, pol, ev) as resp:
                return json.loads(resp.read().decode("utf-8"))
        return _cancellable(go)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise LLMError(f"La IA respondió con error {e.code}: {detail}")
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise LLMTimeout("La IA tardó demasiado en responder")
        raise LLMError(f"No se pudo conectar con la IA ({url}): {e.reason}{net.ssl_hint(e.reason)}")
    except TimeoutError:
        raise LLMTimeout("La IA tardó demasiado en responder")


def _structured_ok(cfg, provider, key):
    return _json_mode() and providers.structured_mode(cfg, provider) != "off" and key not in _NO_FORMAT


def _with_format_fallback(key, run):
    """run(fmt): con salida estructurada y, si el servidor la rechaza (400/422 por response_format…), sin ella una vez."""
    try:
        return run(True)
    except LLMError as e:
        m = str(e)
        if re.search(r"error 4(00|22)\b", m) and _FORMAT_REJECT.search(m):
            _NO_FORMAT.add(key)
            log(f"  {key}: el servidor no admite salida estructurada, sigo sin ella / structured output not supported, continuing without")
            return run(False)
        raise


def _openai(cfg, system, messages, max_tokens, on_event=None):
    key = "openai:" + str(cfg["openai"].get("base_url"))
    if not _structured_ok(cfg, "openai", key):
        return _openai_call(cfg, system, messages, max_tokens, on_event, False)
    return _with_format_fallback(key, lambda fmt: _openai_call(cfg, system, messages, max_tokens, on_event, fmt))


def _openai_call(cfg, system, messages, max_tokens, on_event, fmt):
    c = cfg["openai"]
    base = c["base_url"].rstrip("/")
    url = base + "/chat/completions" if not base.endswith("/chat/completions") else base
    headers = {}
    if c.get("api_key"):
        headers["Authorization"] = "Bearer " + c["api_key"]
    body = {
        "model": c["model"],
        # el prompt de sistema va primero y entero: los proveedores con caché automática (OpenAI, DeepSeek…)
        # reutilizan ese prefijo de un mensaje a otro
        "messages": [{"role": "system", "content": join_system(system)}] + messages,
        "max_tokens": max_tokens,
        "temperature": cfg.get("temperature", 0.7),
    }
    if fmt:
        # JSON mode: OpenAI, DeepSeek, Ollama, llama.cpp (gramática JSON)… Si el servidor no lo conoce, se reintenta sin él
        body["response_format"] = {"type": "json_object"}
    timeout = timeout_for(cfg, "openai")
    if c.get("stream", True) is not False:
        # En streaming el tiempo de espera cuenta SIN noticias de la IA, no el total: una respuesta larga no se corta
        try:
            return _openai_stream(url, headers, body, on_event, timeout)
        except _NoStream:
            pass
    data = _post(url, headers, body, timeout)
    _cache_note(data.get("usage") if isinstance(data, dict) else None, on_event)
    try:
        msg = data["choices"][0]["message"]
        # Algunos modelos (DeepSeek, OpenRouter, Ollama…) devuelven su razonamiento aparte
        why = msg.get("reasoning_content") or msg.get("reasoning") or ""
        if on_event and isinstance(why, str) and why.strip():
            on_event("thinking", why.strip())
        return msg["content"] or ""
    except (KeyError, IndexError, TypeError):
        raise LLMError(f"Respuesta inesperada de la IA: {str(data)[:300]}")


class _NoStream(Exception):
    pass


def _guard_iter(resp):
    """Itera un stream; si la conexión se cerró porque se canceló, lo dice como cancelación y no como fallo de red."""
    try:
        yield from resp
    except (OSError, ValueError, AttributeError):
        _check_cancel()
        raise


def _openai_stream(url, headers, body, on_event, timeout):
    body = dict(body, stream=True, stream_options={"include_usage": True})
    req = urllib.request.Request(url, data=json.dumps(body).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "tidal-studio/0.1")
    for k, v in headers.items():
        req.add_header(k, v)
    text, usage = [], None
    try:
        with _open(req, timeout) as resp, _watch(resp):
            ctype = (resp.headers.get("Content-Type") or "").lower()
            if "event-stream" not in ctype:
                # el servidor no hace streaming: devolvió la respuesta entera
                try:
                    data = json.loads(resp.read().decode("utf-8"))
                    msg = data["choices"][0]["message"]
                    _cache_note(data.get("usage"), on_event)
                    return msg.get("content") or ""
                except (ValueError, KeyError, IndexError, TypeError):
                    raise _NoStream()
            for raw in _guard_iter(resp):
                _check_cancel()
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if payload == "[DONE]":
                    break
                try:
                    ev = json.loads(payload)
                except ValueError:
                    continue
                if ev.get("usage"):
                    usage = ev["usage"]
                if ev.get("error"):
                    raise LLMError(f"La IA respondió con error: {str(ev['error'])[:300]}")
                for ch in ev.get("choices") or []:
                    d = ch.get("delta") or {}
                    if d.get("content"):
                        mark_first(True)
                        text.append(d["content"])
                    why = d.get("reasoning_content") or d.get("reasoning")
                    if isinstance(why, str) and why:
                        mark_first()
                    if on_event and isinstance(why, str) and why:
                        on_event("thinking", why)
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        if e.code in (400, 422) and "stream" in detail.lower():
            raise _NoStream()
        raise LLMError(f"La IA respondió con error {e.code}: {detail}")
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise LLMTimeout("La IA tardó demasiado en responder")
        raise LLMError(f"No se pudo conectar con la IA ({url}): {e.reason}{net.ssl_hint(e.reason)}")
    except TimeoutError:
        raise LLMTimeout("La IA tardó demasiado en responder")
    _cache_note(usage, on_event)
    return "".join(text)


def _anthropic(cfg, system, messages, max_tokens, on_event=None):
    if not _structured_ok(cfg, "anthropic", "anthropic"):
        return _anthropic_call(cfg, system, messages, max_tokens, on_event, False)
    return _with_format_fallback("anthropic", lambda fmt: _anthropic_call(cfg, system, messages, max_tokens, on_event, fmt))


def _anthropic_call(cfg, system, messages, max_tokens, on_event, fmt):
    c = cfg["anthropic"]
    headers = {
        "x-api-key": c["api_key"],
        "anthropic-version": "2023-06-01",
    }
    # La Messages API exige que los turnos alternen y empiecen por "user"
    clean = []
    for m in messages:
        if m["role"] not in ("user", "assistant"):
            continue
        if clean and clean[-1]["role"] == m["role"]:
            clean[-1]["content"] += "\n\n" + m["content"]
        else:
            clean.append({"role": m["role"], "content": m["content"]})
    if not clean or clean[0]["role"] != "user":
        clean.insert(0, {"role": "user", "content": "Hola"})
    # Caché de prompts: las instrucciones de Maestro (fijas) y las skills cargadas se guardan en Anthropic
    # unos minutos; los pasos de un plan y los mensajes seguidos las reutilizan sin volver a procesarlas.
    parts = [x for x in (system if isinstance(system, (list, tuple)) else [system]) if x]
    blocks = [{"type": "text", "text": x} for x in parts]
    for b in (blocks[:1] + blocks[-1:]) if len(blocks) > 1 else blocks:
        b["cache_control"] = {"type": "ephemeral"}
    body = {
        "model": c["model"],
        "system": blocks,
        "messages": clean,
        # Los modelos actuales de Claude razonan solos (thinking adaptativo) y no aceptan
        # "temperature"; "effort" bajo hace que el chat responda rápido.
        "max_tokens": max(max_tokens, 1),     # el mínimo por proveedor lo pone providers.output_budget
        "output_config": {"effort": c.get("effort", "low")},
    }
    if fmt:   # salida estructurada de Claude: un objeto JSON (los campos de Maestro los valida assistant.check_reply)
        body["output_config"]["format"] = {"type": "json_schema", "schema": providers.REPLY_SCHEMA}
    if on_event and "haiku-4" not in str(c["model"]) and "3-" not in str(c["model"]):
        # Con alguien mirando, pedimos el razonamiento resumido y lo vamos pasando según llega
        body["thinking"] = {"type": "adaptive", "display": "summarized"}
        data = _anthropic_stream(headers, body, on_event, timeout_for(cfg, "anthropic"))
    else:
        data = _post(ANTHROPIC_URL, headers, body, timeout_for(cfg, "anthropic"))
        _cache_note(data.get("usage"), on_event)
    if data.get("stop_reason") == "refusal":
        raise LLMError("Claude no ha querido responder a esta petición. Prueba a reformularla.")
    try:
        return "".join(b.get("text", "") for b in data["content"] if b.get("type") == "text")
    except (KeyError, TypeError):
        raise LLMError(f"Respuesta inesperada de Claude: {str(data)[:300]}")


def _anthropic_stream(headers, body, on_event, timeout=180):
    """Messages API en streaming (SSE): pasa el razonamiento (thinking_delta) a on_event y devuelve el
    mensaje completo con la misma forma que la respuesta normal."""
    body = dict(body, stream=True)
    req = urllib.request.Request(ANTHROPIC_URL, data=json.dumps(body).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("User-Agent", "tidal-studio/0.1")
    for k, v in headers.items():
        req.add_header(k, v)
    blocks, stop = {}, None
    try:
        with _open(req, timeout) as resp, _watch(resp):
            for raw in _guard_iter(resp):
                _check_cancel()
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                try:
                    ev = json.loads(line[5:].strip())
                except ValueError:
                    continue
                t = ev.get("type")
                if t == "message_start":
                    _cache_note((ev.get("message") or {}).get("usage"), on_event)
                elif t == "content_block_start":
                    cb = ev.get("content_block") or {}
                    blocks[ev.get("index", 0)] = {"type": cb.get("type"), "text": cb.get("text", ""), "thinking": cb.get("thinking", "")}
                elif t == "content_block_delta":
                    d = ev.get("delta") or {}
                    b = blocks.setdefault(ev.get("index", 0), {"type": "text", "text": "", "thinking": ""})
                    if d.get("type") == "text_delta":
                        if d.get("text"):
                            mark_first(True)
                        b["text"] += d.get("text", "")
                    elif d.get("type") == "thinking_delta":
                        b["thinking"] += d.get("thinking", "")
                        if d.get("thinking"):
                            mark_first()
                            on_event("thinking", d["thinking"])
                elif t == "message_delta":
                    stop = (ev.get("delta") or {}).get("stop_reason") or stop
                    note_usage({"output_tokens": (ev.get("usage") or {}).get("output_tokens")})
                elif t == "error":
                    raise LLMError(f"La IA respondió con error: {str(ev.get('error'))[:300]}")
    except urllib.error.HTTPError as e:
        detail = e.read().decode("utf-8", errors="replace")[:500]
        raise LLMError(f"La IA respondió con error {e.code}: {detail}")
    except urllib.error.URLError as e:
        if isinstance(e.reason, TimeoutError):
            raise LLMTimeout("La IA tardó demasiado en responder")
        raise LLMError(f"No se pudo conectar con la IA: {e.reason}{net.ssl_hint(e.reason)}")
    except TimeoutError:
        raise LLMTimeout("La IA tardó demasiado en responder")
    content = [{"type": b["type"], "text": b["text"]} for _, b in sorted(blocks.items()) if b["type"] == "text"]
    return {"content": content, "stop_reason": stop}


# ---------------------------------------------------------------- Claude Code (suscripción)
LOGGER = None  # app.py lo conecta a la pestaña Log


def log(line):
    if LOGGER:
        try:
            LOGGER(line)
        except Exception:  # noqa: BLE001
            pass


FAMILIES = ("opus", "sonnet", "haiku", "fable")
ALIASES = ["opus", "sonnet", "haiku", "fable"]


def normalize_cli_model(name):
    """Convierte lo que ves en Claude Desktop («Opus 5.5», «Claude Sonnet 5.5 (1M)»…) en algo que el
    comando `claude` entiende: un alias (opus, sonnet…) o un id (claude-opus-5-5). Devuelve (modelo, nota)."""
    raw = (name or "").strip()
    if not raw:
        return "", ""
    low = raw.lower().strip()
    one_m = "1m" in low and ("[1m]" in low or "(1m" in low or " 1m" in low)
    core = re.sub(r"\(.*?\)|\[.*?\]", " ", low)
    core = re.sub(r"\b(1m|context|contexto|extended|thinking)\b", " ", core).strip()
    m = re.fullmatch(r"(?:claude)?[\s\-_]*(opus|sonnet|haiku|fable)(?:[\s\-_]*v?(\d+(?:[.\-_]\d+)?))?", core)
    if not m:
        return raw, ""
    fam, ver = m.group(1), m.group(2)
    out = f"claude-{fam}-{re.sub(r'[._]', '-', ver)}" if ver else fam
    if one_m:
        out += "[1m]"
    return out, ("" if out == raw else f"«{raw}» → «{out}»")


def _cli_candidates():
    home = os.path.expanduser("~")
    dirs = [os.path.join(home, ".local", "bin"), os.path.join(home, ".claude", "local"),
            "/opt/homebrew/bin", "/usr/local/bin", os.path.join(home, ".npm-global", "bin"),
            os.path.join(home, ".volta", "bin"), os.path.join(home, ".bun", "bin"),
            os.path.join(home, ".asdf", "shims"), os.path.join(home, "bin")]
    dirs += sorted(glob.glob(os.path.join(home, ".nvm", "versions", "node", "*", "bin")), reverse=True)
    dirs += sorted(glob.glob(os.path.join(home, ".fnm", "node-versions", "*", "installation", "bin")), reverse=True)
    for d in dirs:
        for n in ("claude", "claude.exe", "claude.cmd"):
            f = os.path.join(d, n)
            if os.path.isfile(f) and os.access(f, os.X_OK):
                yield f


def find_claude(cfg):
    """(ruta, cómo la hemos encontrado)"""
    c = cfg.get("claudecode") or {}
    p = os.path.expanduser((c.get("path") or "").strip())
    if p:
        return p, "config"
    w = shutil.which("claude")
    if w:
        return w, "PATH"
    for f in _cli_candidates():
        return f, "search"
    return "", ""


def claude_cli(cfg):
    return find_claude(cfg)[0]


SUB_STRIP = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "ANTHROPIC_BASE_URL")
AUTO = {}  # lo rellena ccdetect: {"mode": "subscription"|"terminal", "reason": "..."}


def auth_mode(cfg):
    """Cómo se conecta `claude`: subscription (tu plan, como Claude Desktop), api (clave/endpoint propio)
    o terminal (igual que en tu terminal). «auto» decide con lo detectado."""
    c = cfg.get("claudecode") or {}
    m = c.get("auth_mode") or "auto"
    if m == "auto" and c.get("use_subscription") is False:
        m = "terminal"  # ajuste antiguo
    if m == "auto":
        m = AUTO.get("mode") or "terminal"
    return m


_FLAGS = {}
ISOLATION_MODES = ("auto", "safe_mode", "disable_cli_skills", "off")


def cli_flags(exe):
    """Opciones que entiende ESTA versión de `claude` (se mira `claude --help` una vez por ejecutable y fecha)."""
    try:
        key = (exe, os.path.getmtime(exe))
    except (OSError, TypeError):
        key = (exe, 0)
    if key not in _FLAGS:
        try:
            r = subprocess.run([exe, "--help"], capture_output=True, text=True, timeout=20, encoding="utf-8", errors="replace")
            text = (r.stdout or "") + (r.stderr or "")
        except (OSError, subprocess.TimeoutExpired):
            text = ""
        _FLAGS[key] = {f for f in ("--safe-mode", "--disable-slash-commands", "--setting-sources", "--effort") if f in text}
    return _FLAGS[key]


def isolation_args(cfg, exe):
    """(opciones, nota) para que el `claude -p` de Maestro no use las skills, plugins, hooks ni CLAUDE.md globales del
    usuario: Maestro ya manda sus propias skills (las de la app, sus plugins y my-skills). No toca nada de tu Claude
    Code: solo cómo se lanza esta llamada. Si tu versión no tiene esas opciones se dice en el diagnóstico."""
    mode = str(((cfg.get("claudecode") or {}).get("skill_isolation")) or "auto")
    if mode not in ISOLATION_MODES:
        mode = "auto"
    if mode == "off":
        return [], "off"
    have = cli_flags(exe) if exe else set()
    want = {"auto": ["--safe-mode", "--disable-slash-commands"], "safe_mode": ["--safe-mode"],
            "disable_cli_skills": ["--disable-slash-commands"]}[mode]
    args = [f for f in want if f in have]
    missing = [f for f in want if f not in have]
    note = mode + (" · " + " ".join(args) if args else "") + (f" · tu claude no tiene {' '.join(missing)}" if missing else "")
    return args, note


EFFORTS = ("low", "medium", "high", "xhigh", "max")


def cli_effort(cfg, exe):
    """Esfuerzo de `claude -p` (por defecto «low»: piensa menos y contesta antes, con menos tokens de salida).
    "" = el de tu Claude Code. Solo se pasa si tu versión de claude tiene --effort."""
    eff = str(((cfg.get("claudecode") or {}).get("effort", "low")) or "").strip().lower()
    if eff not in EFFORTS:
        return ""
    return eff if exe and "--effort" in cli_flags(exe) else ""


def cli_env(cfg, exe):
    """Entorno para `claude`: su carpeta en el PATH (node de nvm vive ahí) y las credenciales según el modo."""
    c = cfg.get("claudecode") or {}
    env = dict(os.environ)
    if exe and os.path.dirname(exe):
        env["PATH"] = os.path.dirname(exe) + os.pathsep + env.get("PATH", "")
    removed = []
    mode = auth_mode(cfg)
    if mode == "subscription":
        # con ANTHROPIC_API_KEY Claude Code la usaría en vez de tu plan
        for k in SUB_STRIP:
            if env.pop(k, None) is not None:
                removed.append(k)
    elif mode == "api":
        if (c.get("base_url") or "").strip():
            env["ANTHROPIC_BASE_URL"] = c["base_url"].strip()
        if (c.get("api_key") or "").strip():
            env["ANTHROPIC_API_KEY"] = c["api_key"].strip()
    env.pop("CLAUDECODE", None)  # si el estudio se abrió desde dentro de Claude Code
    return env, removed


def _cli_event(line, on_event):
    """Una línea de `claude -p --output-format stream-json`: pasa el razonamiento y los pasos."""
    try:
        d = json.loads(line)
    except ValueError:
        return
    if not isinstance(d, dict):
        return
    if d.get("type") == "stream_event":
        ev = d.get("event") or {}
        delta = ev.get("delta") or {}
        if ev.get("type") == "content_block_delta" and delta.get("type") == "text_delta" and delta.get("text"):
            mark_first(True)
        if ev.get("type") == "content_block_delta" and delta.get("type") == "thinking_delta" and delta.get("thinking"):
            mark_first()
            on_event("thinking", delta["thinking"])
    elif d.get("type") == "system" and d.get("subtype") == "init":
        on_event("step", f"Claude Code · {d.get('model') or ''}".strip(" ·"))


def claude_run(cfg, system, prompt, model=None, timeout=None, on_event=None):
    """Ejecuta `claude -p` y devuelve todo lo necesario para depurar."""
    import time
    c = cfg.get("claudecode") or {}
    exe, how = find_claude(cfg)
    asked = c.get("model", "") if model is None else model
    resolved, note = normalize_cli_model(asked)
    res = {"exe": exe, "found_by": how, "model_input": asked, "model": resolved, "model_note": note,
           "cmd": [], "rc": None, "stdout": "", "stderr": "", "data": {}, "seconds": 0, "error": "", "env_removed": []}
    if not exe:
        res["error"] = "not_found"
        return res
    env, res["env_removed"] = cli_env(cfg, exe)
    t0 = time.time()
    with tempfile.TemporaryDirectory(prefix="tidal-studio-") as tmp:
        sp = os.path.join(tmp, "system.txt")
        with open(sp, "w", encoding="utf-8") as f:
            f.write(join_system(system))
        fmt = ["--output-format", "stream-json", "--verbose", "--include-partial-messages"] if on_event else ["--output-format", "json"]
        iso, res["isolation"] = isolation_args(cfg, exe)
        cmd = [exe, "-p"] + fmt + ["--tools", "", "--no-session-persistence",
                                   "--strict-mcp-config"] + iso + ["--system-prompt-file", sp]
        if resolved:
            cmd += ["--model", resolved]
        eff = cli_effort(cfg, exe)
        if eff:
            cmd += ["--effort", eff]
        res["effort"] = eff or ""
        res["cmd"] = ["<system.txt>" if a == sp else a for a in cmd]
        try:
            # cwd temporal: así no lee CLAUDE.md ni ajustes de ninguna carpeta del usuario
            limit = int(timeout or timeout_for(cfg, "claudecode"))
            if on_event:  # línea a línea, para enseñar el razonamiento en directo
                _run_streaming(cmd, prompt, tmp, env, limit, on_event, res)
            else:
                r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=limit, cwd=tmp, env=env)
                res.update(rc=r.returncode, stdout=r.stdout or "", stderr=r.stderr or "")
        except subprocess.TimeoutExpired:
            res["error"] = "timeout"
        except OSError as e:
            res["error"] = f"oserror: {e}"
    res["seconds"] = round(time.time() - t0, 1)
    out = res["stdout"].strip()
    for line in reversed(out.splitlines()):
        try:
            d = json.loads(line)
            if isinstance(d, dict):
                res["data"] = d
                break
        except ValueError:
            continue
    d = res["data"]
    res["used_models"] = list((d.get("modelUsage") or {}).keys())
    res["cached_tokens"] = _cache_note(d.get("usage"), on_event) if isinstance(d.get("usage"), dict) else 0
    if not res["error"]:
        if not d:
            res["error"] = "no_json"
        elif d.get("is_error"):
            res["error"] = "is_error"
    st = "ok" if not res["error"] else res["error"]
    log(f"claude {('--model ' + resolved) if resolved else '(modelo por defecto / default model)'}" + (f" --effort {res['effort']}" if res.get("effort") else "")
        + (f" [{note}]" if note else "") + f" -> {st} {res['seconds']}s"
        + (f" · {', '.join(res['used_models'])}" if res["used_models"] else "")
        + (f" · rc={res['rc']}" if res["rc"] not in (0, None) else "")
        + (f" · sin/without {', '.join(res['env_removed'])}" if res["env_removed"] else ""))
    if res["error"]:
        detail = str(d.get("result") or "") or res["stderr"].strip() or out
        log("  " + detail.strip().replace("\n", " ")[:600])
    return res


HARD_CAP = 3  # con streaming, como mucho HARD_CAP veces el tiempo de espera en total


def _run_streaming(cmd, prompt, cwd, env, timeout, on_event, res):
    """Como subprocess.run, pero leyendo la salida línea a línea para enseñar el razonamiento en directo.
    El tiempo de espera cuenta desde la ÚLTIMA noticia de Claude: mientras va pensando o escribiendo
    no se corta (antes se cortaba a los 180 s aunque estuviera a mitad de una respuesta larga)."""
    import threading
    import time
    try:
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                             encoding="utf-8", errors="replace", cwd=cwd, env=env)
    except OSError as e:
        res["error"] = f"oserror: {e}"
        return
    err = []
    t_err = threading.Thread(target=lambda: err.append(p.stderr.read()), daemon=True)
    t_err.start()
    start = last = time.time()
    killed = []
    done = threading.Event()
    cancel_ev = getattr(_local, "cancel", None)

    def watchdog():
        while not done.wait(0.3):
            now = time.time()
            if cancel_ev is not None and cancel_ev.is_set():
                killed.append("cancel")
                try:
                    p.kill()
                except OSError:
                    pass
                return
            if now - last > timeout or now - start > timeout * HARD_CAP:
                killed.append("idle" if now - last > timeout else "total")
                try:
                    p.kill()
                except OSError:
                    pass
                return
    threading.Thread(target=watchdog, daemon=True).start()
    out = []
    try:
        try:
            p.stdin.write(prompt)
            p.stdin.close()
        except OSError:
            pass
        for line in p.stdout:
            last = time.time()
            out.append(line)
            _cli_event(line, on_event)
        p.wait()
    finally:
        done.set()
    timed_out = bool(killed) and killed[0] != "cancel"
    t_err.join(timeout=2)
    if killed and killed[0] == "cancel":
        res.update(rc=p.returncode, stdout="".join(out), stderr="".join(err), error="cancelled")
        return
    res.update(rc=p.returncode, stdout="".join(out), stderr="".join(err))
    if timed_out:
        res["error"] = "timeout"


MODEL_HINT = (" · Usa un alias (opus, sonnet, haiku, fable) o un id como claude-opus-5-5, no el nombre que "
              "ves en Claude Desktop. Ajustes → Diagnóstico te dice cuáles funcionan.")


def _claudecode(cfg, system, messages, max_tokens, on_event=None):
    # Claude Code recibe la conversación como texto; las instrucciones de Maestro van como system prompt
    turns = []
    for m in messages:
        who = "Alumno" if m["role"] == "user" else "Maestro"
        turns.append(f"[{who}]\n{m['content']}")
    prompt = ("Conversación hasta ahora (responde SOLO al último mensaje del alumno, como Maestro, "
              "con el formato JSON indicado y nada más):\n\n" + "\n\n".join(turns))
    r = claude_run(cfg, system, prompt, on_event=on_event)
    d = r["data"]
    if r["error"] == "not_found":
        raise LLMError("No encuentro el comando «claude». Instala Claude Code (https://claude.com/claude-code), "
                       "ejecuta «claude» una vez para iniciar sesión con tu suscripción y vuelve a probar. "
                       "Si ya lo tienes, pon su ruta en Ajustes (en una terminal: which claude).")
    if r["error"] == "cancelled":
        raise LLMCancelled("Cancelado")
    if r["error"] == "timeout":
        raise LLMTimeout("Claude Code tardó demasiado en responder")
    if r["error"].startswith("oserror"):
        raise LLMError(f"No se pudo ejecutar «claude» ({r['exe']}): {r['error'][9:]}")
    if r["error"] == "no_json":
        err = (r["stderr"] or r["stdout"] or "").strip()[:400]
        raise LLMError("Claude Code no respondió bien. ¿Has iniciado sesión? Ejecuta «claude» en una terminal y escribe /login. "
                       "Ajustes → Diagnóstico muestra el detalle. " + err)
    if r["error"] == "is_error":
        msg = str(d.get("result") or d.get("subtype") or "error")[:400]
        if "model" in msg.lower() or d.get("api_error_status") == 404:
            msg += MODEL_HINT
            if r["model_note"]:
                msg += f" (probé {r['model_note']})"
        raise LLMError("Claude Code: " + msg)
    return d.get("result") or ""


def chat_completion(cfg, system, messages, max_tokens=1500, on_event=None):
    """on_event(tipo, texto), opcional: recibe el razonamiento de la IA («thinking») y pasos («step»)
    mientras responde, para enseñarlo en el chat."""
    p = cfg["provider"]
    _check_cancel()
    # 0.38: un presupuesto de salida por proveedor, el prompt recortado a la ventana del modelo y reintentos HTTP según el proveedor
    max_tokens = providers.output_budget(cfg, max_tokens)
    system, messages, fitted = promptfit.fit(cfg, system, messages, max_tokens)
    if fitted["trimmed"]:
        n = fitted["window"]
        log(f"  prompt recortado a la ventana de {n} tokens / trimmed to the {n}-token window: {fitted['before']} -> {fitted['after']}"
            + (f" · {fitted['dropped_messages']} mensajes antiguos fuera" if fitted["dropped_messages"] else ""))
        if on_event:
            on_event("step", f"Prompt recortado para la ventana de {n} tokens / Prompt trimmed to fit the {n}-token window")
    _local.policy = providers.policy(cfg)
    _call_begin()
    ok = False
    try:
        try:
            if p == "claudecode":
                r = _claudecode(cfg, system, messages, max_tokens, on_event)
            elif p == "anthropic":
                r = _anthropic(cfg, system, messages, max_tokens, on_event)
            else:
                r = _openai(cfg, system, messages, max_tokens, on_event)
            ok = True
            return providers.strip_reasoning(r)
        finally:
            _call_end(ok)
    except LLMError as e:
        if p != "claudecode":  # claude_run ya lo ha apuntado con más detalle
            log(f"{p} ({(cfg.get(p) or {}).get('model', '')}) -> {e}")
        raise
