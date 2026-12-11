"""
0.38 [A0] Paridad entre proveedores: lo que NO depende de qué IA hay detrás.

  - Mapa rol -> modelo por proveedor (Maestro y los motores de la red de agentes), guardado en config.json → "models".
    Los ajustes antiguos (claudecode.model, anthropic.model, openai.model) siguen mandando para el rol «maestro»:
    nada se migra a ciegas ni se pierde; lo que no se reconoce se conserva tal cual.
  - Ventana de contexto y tope de tokens de salida coherentes por proveedor.
  - Política de reintentos y de reparación del JSON (los modelos locales: una sola reparación).
  - Quitar el razonamiento (<think>…</think>) antes de buscar el JSON.

config.json → "models": {"<proveedor>": {"roles": {"haiku": "id", ...}, "context_window": 0, "max_tokens": 0,
                                         "structured": "auto|off"}}   (0 = el valor de serie del proveedor)
Todo en la biblioteca estándar.
"""
import re

PROVIDERS = ("claudecode", "anthropic", "openai")
# Motores de la red de agentes que son «un modelo de la nube» (agents.ENGINE_IDS menos «local», que usa su propio runtime)
ROLES = ("maestro", "haiku", "sonnet", "opus")

# Modelo de serie de cada rol cuando el usuario no ha elegido otro. None = «el modelo configurado del proveedor»
# (en proveedores OpenAI-compatibles nunca se inventa un nombre de modelo).
ROLE_DEFAULTS = {
    "claudecode": {"maestro": None, "haiku": "haiku", "sonnet": "sonnet", "opus": "opus"},
    "anthropic": {"maestro": None, "haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"},
    "openai": {"maestro": None, "haiku": None, "sonnet": None, "opus": None},
}

# Ventana de contexto de serie (tokens). «local» = OpenAI-compatible en este ordenador (llama.cpp, Ollama, LM Studio…)
CONTEXT_DEFAULT = {"claudecode": 200000, "anthropic": 200000, "openai": 128000, "local": 8192}
# Tokens de salida mínimos por proveedor: Claude razona solo y necesita sitio; un modelo local, no
OUT_MIN = {"claudecode": 8000, "anthropic": 8000, "openai": 2000, "local": 1024}
# Intentos HTTP por llamada (1 = sin reintentos) y reparaciones de JSON permitidas
ATTEMPTS = {"claudecode": 1, "anthropic": 4, "openai": 4, "local": 2}
REPAIRS = {"claudecode": 2, "anthropic": 2, "openai": 2, "local": 1}


def provider_of(cfg):
    p = (cfg or {}).get("provider")
    return p if p in PROVIDERS else "openai"


def is_local(cfg, provider=None):
    """OpenAI-compatible apuntando a este mismo ordenador (o a la red local)."""
    if (provider or provider_of(cfg)) != "openai":
        return False
    base = str(((cfg or {}).get("openai") or {}).get("base_url") or "").lower()
    return bool(re.match(r"https?://(localhost|127\.|0\.0\.0\.0|\[::1\]|192\.168\.|10\.|172\.(1[6-9]|2\d|3[01])\.)", base))


def kind(cfg, provider=None):
    """claudecode · anthropic · openai (nube) · local."""
    p = provider or provider_of(cfg)
    return "local" if is_local(cfg, p) else p


def _pmodels(cfg, provider):
    m = (cfg or {}).get("models")
    m = m.get(provider) if isinstance(m, dict) else None
    return m if isinstance(m, dict) else {}


def _int(v, default=0):
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return default


# ------------------------------------------------------------------ config: carga y migración
def upgrade_config(cfg):
    """Al cargar config.json: deja «models» con la forma nueva SIN tocar ni perder nada (claves desconocidas incluidas).
    Claves antiguas que se leen aparte (siguen funcionando): <proveedor>.model → rol «maestro»;
    <proveedor>.context_window / <proveedor>.max_tokens (puestas a mano en 0.37) → models.<proveedor>."""
    m = cfg.get("models")
    if not isinstance(m, dict):
        if m is not None:
            cfg["models_unreadable"] = m           # no se pierde: se aparta
        m = cfg["models"] = {}
    for p in PROVIDERS:
        pm = m.get(p)
        if not isinstance(pm, dict):
            pm = m[p] = {}
        if not isinstance(pm.get("roles"), dict):
            pm["roles"] = {}
        legacy = cfg.get(p) if isinstance(cfg.get(p), dict) else {}
        for k in ("context_window", "max_tokens"):
            if not pm.get(k) and _int(legacy.get(k)):
                pm[k] = _int(legacy.get(k))
        pm.setdefault("context_window", 0)
        pm.setdefault("max_tokens", 0)
    m.setdefault("v", 1)
    return cfg


def clean_models(data, cfg):
    """Valida lo que manda la interfaz (POST /api/config → models) y lo funde con lo guardado."""
    upgrade_config(cfg)
    for p, v in (data or {}).items():
        if p not in PROVIDERS or not isinstance(v, dict):
            continue
        pm = cfg["models"][p]
        if isinstance(v.get("roles"), dict):
            for r, mid in v["roles"].items():
                if r not in ROLES:
                    continue
                mid = str(mid or "").strip()[:120]
                if mid:
                    pm["roles"][r] = mid
                else:
                    pm["roles"].pop(r, None)          # vacío = volver al valor de serie
        for k in ("context_window", "max_tokens"):
            if k in v:
                pm[k] = min(_int(v[k]), 2000000)
        if v.get("structured") in ("auto", "off"):
            pm["structured"] = v["structured"]
    return cfg


# ------------------------------------------------------------------ rol -> modelo
def model_for(cfg, role="maestro", provider=None):
    """Modelo que atiende ese rol con ese proveedor: lo elegido por el usuario, si no el de serie del proveedor,
    si no el modelo configurado del proveedor (el ajuste de siempre)."""
    p = provider or provider_of(cfg)
    mine = str((_pmodels(cfg, p).get("roles") or {}).get(role) or "").strip()
    if mine:
        return mine
    base = str(((cfg or {}).get(p) or {}).get("model") or "")
    if role == "maestro":
        return base
    d = ROLE_DEFAULTS.get(p, {}).get(role)
    return d or base


def role_source(cfg, role, provider=None):
    p = provider or provider_of(cfg)
    if str((_pmodels(cfg, p).get("roles") or {}).get(role) or "").strip():
        return "custom"
    if role == "maestro" or not ROLE_DEFAULTS.get(p, {}).get(role):
        return "main"          # el modelo configurado del proveedor
    return "default"


def role_table(cfg, provider=None):
    """Para la tabla «Modelos por rol» de Ajustes."""
    p = provider or provider_of(cfg)
    return {"provider": p, "kind": kind(cfg, p), "context_window": context_window(cfg, p), "custom_window": _int(_pmodels(cfg, p).get("context_window")), "max_tokens": output_budget(cfg, 0, p),
            "attempts": policy(cfg, p)["attempts"], "repairs": repairs(cfg, p),
            "structured": structured_mode(cfg, p),
            "roles": [{"role": r, "model": model_for(cfg, r, p), "source": role_source(cfg, r, p)} for r in ROLES]}


# ------------------------------------------------------------------ ventana y presupuesto
def context_window(cfg, provider=None):
    p = provider or provider_of(cfg)
    n = _int(_pmodels(cfg, p).get("context_window"))
    if n:
        return n
    model = model_for(cfg, "maestro", p)
    if "[1m]" in model.lower():
        return 1000000
    if kind(cfg, p) == "local":
        return local_n_ctx(cfg) or CONTEXT_DEFAULT["local"]
    return CONTEXT_DEFAULT[kind(cfg, p)]


_PROBE = {}   # base_url -> (momento, n_ctx o 0)


def local_n_ctx(cfg):
    """El n_ctx REAL del servidor local, si se sabe: el modelo que lanza la app (localmodel.CTX) o, en un llama-server
    ajeno, lo que dice su /props (se mira una vez por minuto). 0 = no se sabe (entonces vale el valor de serie)."""
    import sys
    import time
    base = str(((cfg or {}).get("openai") or {}).get("base_url") or "").rstrip("/")
    lm = sys.modules.get("localmodel")
    if lm and getattr(lm.RUNTIME, "port", 0) and f":{lm.RUNTIME.port}/" in base + "/":
        return int(lm.CTX)
    hit = _PROBE.get(base)
    if hit and time.time() - hit[0] < 60:
        return hit[1]
    n = 0
    try:
        import json
        import urllib.request
        root = re.sub(r"/v1(/chat/completions)?$", "", base)
        with urllib.request.urlopen(root + "/props", timeout=1) as r:
            d = json.loads(r.read().decode("utf-8"))
        n = int(((d.get("default_generation_settings") or {}).get("n_ctx")) or d.get("n_ctx") or 0)
    except Exception:  # noqa: BLE001  no es llama-server o no contesta: no se sabe
        n = 0
    _PROBE[base] = (time.time(), n)
    return n


def output_budget(cfg, requested, provider=None):
    """Tokens de salida de una llamada: lo pedido, con el mínimo del proveedor y sin pasar de la mitad de la ventana."""
    p = provider or provider_of(cfg)
    n = _int(_pmodels(cfg, p).get("max_tokens"))
    if n:
        return n
    k = kind(cfg, p)
    return max(1, min(max(_int(requested), OUT_MIN[k]), context_window(cfg, p) // 2))


def policy(cfg, provider=None):
    """Reintentos HTTP: {"attempts", "base"} (base = segundos del primer reposo; luego se duplica). cfg["retry"] lo cambia."""
    p = provider or provider_of(cfg)
    ov = (cfg or {}).get("retry") if isinstance((cfg or {}).get("retry"), dict) else {}
    try:
        base = max(0.0, float(ov.get("base", 1.0)))
    except (TypeError, ValueError):
        base = 1.0
    return {"attempts": max(1, _int(ov.get("attempts"), 0) or ATTEMPTS[kind(cfg, p)]), "base": base}


def repairs(cfg, provider=None):
    """Cuántas veces se le pide a la IA que corrija un JSON inválido (un modelo local lento: una sola)."""
    return REPAIRS[kind(cfg, provider)]


def structured_mode(cfg, provider=None):
    p = provider or provider_of(cfg)
    return "off" if _pmodels(cfg, p).get("structured") == "off" else "auto"


# ------------------------------------------------------------------ razonamiento en el texto
_TAGS = r"(?:think|thinking|thought|reasoning|reflection)"
_THINK = re.compile(rf"<({_TAGS})>.*?</\1>", re.S | re.I)
_OPEN = re.compile(rf"<{_TAGS}>", re.I)
_CLOSE = re.compile(rf"</{_TAGS}>", re.I)


def strip_reasoning(text):
    """Quita bloques <think>…</think> (y variantes) del texto de un modelo antes de buscar el JSON. Un cierre sin apertura
    (la plantilla del modelo ya abrió el bloque) borra todo hasta él; una apertura sin cierre, desde ella hasta el final."""
    if not isinstance(text, str) or "<" not in text:
        return text
    out = _THINK.sub("", text)
    m = _CLOSE.search(out)
    if m and not _OPEN.search(out[:m.start()]):
        out = out[m.end():]
    m = _OPEN.search(out)
    if m:
        out = out[:m.start()]
    return out.strip()


# ------------------------------------------------------------------ salida estructurada
# Esquema deliberadamente flojo: garantiza «un objeto JSON» y el campo de texto; los campos de Maestro
# (cambios, variantes, plan…) los valida assistant.check_reply.
REPLY_SCHEMA = {"type": "object", "properties": {"mensaje": {"type": "string"}}, "additionalProperties": True}
