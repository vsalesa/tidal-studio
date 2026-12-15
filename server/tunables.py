"""Registro central de parámetros ajustables (Autotune, etapa A).

Una sola tabla con la clave, la sección, el tipo, el rango, el paso máximo por cambio, el riesgo, si está congelada
(Autotune nunca la toca), la métrica que mueve y el valor recomendado. NO duplica validadores: los rangos de
`limits.DEFS`, los motores de `agents.ENGINE_IDS`/`PROFILES` y los de `router` se leen de sus módulos.

Claves = rutas con puntos dentro de config.json (`limits.lm_conf`, `agents.learning.window`, `ai_timeout`…).
Las de rol son plantillas que se expanden por especialista: `agents.roles.<sid>.max_tokens`.
`versioned=False` = ajuste de Autotune o constante de solo lectura: no entra en las versiones de parámetros.

API: get/set/validate/list_entries/entry/snapshot/diff/check_step/is_frozen/recommended/reset_value.
Solo biblioteca estándar.
"""
import copy

import agents
import limits
import router
import tracklimit

RISKS = ("low", "medium", "high")
EFFORTS = ("low", "medium", "high", "xhigh", "max")
_SENTINEL = object()

# Valores de serie de los ajustes de Autotune (cfg["autotune"]). Etapa B los lee con tunables.get().
AUTOTUNE_DEFAULTS = {
    "mode": "approval", "llm": "local", "notify": "balanced", "card_min_risk": "medium", "max_cards_per_day": 1,
    "card_style": "digest", "quiet_moments_only": True, "notify_verdicts": "reverts_only", "muted": [],
    "run_every": "requests", "run_every_n": 50, "min_hours_between_runs": 24, "proposal_every_days": 1,
    "cooldown_days": 7, "max_changes_per_run": 2, "observe_requests": 50, "observe_days": 7,
    "run_at_hour": 9, "run_weekday": 0, "phase": 1, "phase_targets": [10, 25, 40, 60],
}
PHASE_TARGETS = tuple(AUTOTUNE_DEFAULTS["phase_targets"])

_ENTRIES = {}      # clave (con <sid> si es plantilla) -> ficha


def _add(key, type_, default, *, section, lo=None, hi=None, choices=None, max_step=None, step="abs", risk="low",
         frozen=False, metric="", recommended=_SENTINEL, versioned=True, const=False, note=""):
    _ENTRIES[key] = {"key": key, "section": section, "type": type_, "min": lo, "max": hi, "choices": list(choices) if choices else None,
                     "max_step": max_step, "step": step, "risk": risk, "frozen": frozen, "metric": metric, "default": default,
                     "recommended": default if recommended is _SENTINEL else recommended, "versioned": versioned,
                     "const": const, "note": note, "template": "<sid>" in key}


def _build():
    L = {d[0]: d for d in limits.DEFS}

    def lim(key, **kw):
        d = L[key]
        _add("limits." + key, "int" if isinstance(d[3], int) else "float", d[3], section="limits", lo=d[4], hi=d[5], **kw)

    # ---- bajo riesgo
    _add("router.max_tokens", "int", 0, section="router", lo=300, hi=16000, max_step=0.25, step="pct", risk="low",
         metric="tokens per answer", note="0 = automatic; otherwise 300-16000")
    _add("router.index_hits", "int", router.DEFAULT["index_hits"], section="router", lo=0, hi=10, max_step=1, metric="tokens in, ttft")
    _add("router.max_candidates", "int", router.DEFAULT["max_candidates"], section="router", lo=1, hi=4, max_step=1, metric="tokens out")
    _add("router.confidence", "float", router.DEFAULT["confidence"], section="router", lo=0.0, hi=1.0, max_step=0.05, risk="medium",
         metric="local answer acceptance")
    lim("skills_loaded", max_step=1, metric="tokens in, ttft")
    lim("rag_simple", max_step=0.25, step="pct", metric="tokens in")
    lim("rag_multi", max_step=0.25, step="pct", metric="tokens in")
    lim("memory_budget", max_step=0.25, step="pct", metric="tokens in")
    _add("agents.roles.<sid>.max_tokens", "int", 0, section="agents", lo=200, hi=6000, max_step=0.25, step="pct", risk="low",
         metric="tokens per answer, truncations", note="0 = automatic")
    # ---- riesgo medio
    _add("agents.learning.successes_to_try_local", "int", 5, section="agents", lo=3, hi=200, max_step=1, risk="medium", metric="local share")
    _add("agents.learning.failures_to_propose", "int", 3, section="agents", lo=1, hi=50, max_step=1, risk="medium", metric="role downgrades")
    _add("agents.learning.window", "int", 20, section="agents", lo=5, hi=200, max_step=5, risk="medium", metric="role downgrades")
    _add("agents.learning.max_proposals_per_role_week", "int", 1, section="agents", lo=1, hi=20, max_step=1, risk="medium", metric="proposal volume")
    _add("agents.learning.attribution_confidence", "float", 0.7, section="agents", lo=0.3, hi=0.99, max_step=0.05, risk="medium", metric="attribution accuracy")
    _add("agents.min_confidence", "float", 0.7, section="agents", lo=0.3, hi=0.99, max_step=0.05, risk="medium", metric="router accuracy")
    lim("lm_conf", max_step=0.05, risk="medium", metric="local acceptance, declines")
    lim("lm_timeout", max_step=2, risk="medium", metric="local declines, ttft")
    _add("ai_timeout", "int", 300, section="ai", lo=30, hi=1800, max_step=0.25, step="pct", risk="medium", metric="cancellations")
    # ---- riesgo alto (siempre con aprobación)
    _add("agents.roles.<sid>.engines", "engines", [], section="agents", max_step=1, risk="high", metric="acceptance, cost",
         note="empty = follow the profile")
    _add("agents.profile", "enum", "balanced", section="agents", choices=list(agents.PROFILES) + ["custom"], max_step=1, risk="high", metric="everything")
    _add("claudecode.effort", "enum", "low", section="ai", choices=("",) + EFFORTS, max_step=1, risk="high", metric="quality, latency")
    _add("anthropic.effort", "enum", "low", section="ai", choices=EFFORTS, max_step=1, risk="high", metric="quality, latency")
    # ---- congeladas (Autotune nunca las cambia; el usuario sí desde Ajustes)
    lim("slo_start_ms", frozen=True, risk="high", metric="goodput")
    lim("slo_finish_ms", frozen=True, risk="high", metric="goodput")
    lim("undo_steps", frozen=True, risk="high", metric="user data")
    _add("tracks.count", "int", tracklimit.DEFAULT, section="user-data", lo=tracklimit.MIN, hi=tracklimit.MAX, frozen=True, risk="high", metric="user data")
    for k, v, n in (("agentquality.light_amber", 0.25, "quality cut-off"), ("agentquality.light_red", 0.5, "quality cut-off"),
                    ("agents.call_cap", 2, "2-call cap per request"), ("volume.clamp_min", 0.1, "volume clamp"),
                    ("volume.clamp_max", 2.0, "volume clamp")):
        _add(k, "float" if isinstance(v, float) else "int", v, section="constants", frozen=True, risk="high", versioned=False, const=True, note=n)
    _add("gateway.accept", "const", "rules", section="constants", frozen=True, risk="high", versioned=False, const=True,
         note="gateway.accept rules (0.36.1): literal evidence, executable types only")
    # ---- ajustes de Autotune (cfg["autotune"]; del usuario, no versionados)
    A = AUTOTUNE_DEFAULTS

    def au(k, type_, **kw):
        _add("autotune." + k, type_, A[k], section="autotune", versioned=False, **kw)

    au("mode", "enum", choices=("off", "approval", "automatic"))
    au("llm", "enum", choices=("off", "local", "haiku"))
    au("notify", "enum", choices=("silent", "balanced", "detailed", "custom"))
    au("card_min_risk", "enum", choices=RISKS)
    au("max_cards_per_day", "int", lo=0, hi=50)
    au("card_style", "enum", choices=("digest", "each"))
    au("quiet_moments_only", "bool")
    au("notify_verdicts", "enum", choices=("none", "reverts_only", "all"))
    au("muted", "str_list")
    au("run_every", "enum", choices=("requests", "daily", "weekly", "manual"))
    au("run_every_n", "int", lo=1, hi=100000)
    au("run_at_hour", "int", lo=0, hi=23)
    au("run_weekday", "int", lo=0, hi=6)
    au("min_hours_between_runs", "int", lo=0, hi=720)
    au("proposal_every_days", "int", lo=0, hi=90)
    au("cooldown_days", "int", lo=0, hi=90)
    au("max_changes_per_run", "int", lo=1, hi=10)
    au("observe_requests", "int", lo=10, hi=5000)
    au("observe_days", "int", lo=1, hi=60)
    au("phase", "int", lo=1, hi=4)
    au("phase_targets", "int_list", lo=1, hi=100)
    # ---- umbrales del recetario de reglas (Autotune etapa B): valores del usuario, no versionados; Autotune no los toca
    for k, v, t, lo, hi in (("accept_min", 0.85, "float", 0.5, 1.0), ("min_requests", 20, "int", 5, 10000), ("min_signals", 5, "int", 2, 1000),
                            ("trim_ratio", 0.5, "float", 0.1, 0.9), ("trim_headroom", 1.3, "float", 1.05, 3.0), ("truncations_to_raise", 2, "int", 1, 100),
                            ("goodput_min", 80.0, "float", 10.0, 100.0), ("bad_to_strict", 2, "int", 1, 100), ("revert_drop_points", 10.0, "float", 1.0, 50.0),
                            ("phase_hold_days", 14, "int", 1, 365), ("recipe_min_accepted", 5, "int", 2, 100), ("recipe_backtest_min", 0.9, "float", 0.5, 1.0),
                            ("fewshot_cap", 6, "int", 0, 50), ("cache_max", 200, "int", 0, 5000), ("cancel_min", 3, "int", 1, 100), ("ctx_tokens_in", 4000, "int", 500, 200000)):
        _add("autotune.rules." + k, t, v, section="autotune-rules", lo=lo, hi=hi, versioned=False)
    # ---- umbrales de la exportación del uso de IA (antes fijos en aiexport.summarize); un paso por cambio, riesgo medio
    _add("aiexport.min_responses", "int", 5, section="aiexport", lo=1, hi=1000, max_step=1, risk="medium", metric="export quality")
    _add("aiexport.min_signals", "int", 3, section="aiexport", lo=1, hi=1000, max_step=1, risk="medium", metric="export quality")
    _add("aiexport.accept_min", "float", 0.85, section="aiexport", lo=0.5, hi=1.0, max_step=0.05, risk="medium", metric="export quality")
    _add("aiexport.max_bad_json", "int", 0, section="aiexport", lo=0, hi=100, max_step=1, risk="medium", metric="export quality")


_build()


# ------------------------------------------------------------------ fichas
def entry(key):
    """Ficha de una clave (acepta una clave concreta de rol: agents.roles.bombo_caja.max_tokens). None si no existe."""
    if key in _ENTRIES:
        return dict(_ENTRIES[key])
    p = key.split(".")
    if len(p) == 4 and p[:2] == ["agents", "roles"] and p[2] in agents.SPECIALISTS:
        e = _ENTRIES.get(f"agents.roles.<sid>.{p[3]}")
        if e:
            e = dict(e)
            e.update(key=key, template=False)
            return e
    return None


def list_entries(include_constants=True):
    """Todas las fichas con las plantillas de rol ya expandidas, ordenadas por sección y clave."""
    out = []
    for k, e in _ENTRIES.items():
        if e["const"] and not include_constants:
            continue
        if e["template"]:
            out += [entry(k.replace("<sid>", sid)) for sid in agents.SPECIALISTS]
        else:
            out.append(dict(e))
    return sorted(out, key=lambda e: (e["section"], e["key"]))


def is_frozen(key):
    e = entry(key)
    return bool(e and e["frozen"])


def recommended(key):
    e = entry(key)
    if not e:
        raise KeyError(key)
    return copy.deepcopy(e["recommended"])


# ------------------------------------------------------------------ lectura / escritura
def _walk(d, parts):
    for p in parts:
        if not isinstance(d, dict) or p not in d:
            return _SENTINEL
        d = d[p]
    return d


def get(cfg, key):
    """Valor efectivo (el guardado si es válido, si no el de serie), reutilizando los validadores de cada módulo."""
    e = entry(key)
    if not e:
        raise KeyError(key)
    cfg = cfg or {}
    if e["const"]:
        return copy.deepcopy(e["default"])
    if key.startswith("limits."):
        return limits.values(cfg)[key[7:]]
    if key.startswith("router."):
        return router.config(cfg)[key[7:]]
    if key.startswith("agents."):
        v = _walk(agents.settings(cfg), key.split(".")[1:])
        return copy.deepcopy(e["default"] if v is _SENTINEL else v)
    if key == "tracks.count":
        return tracklimit.count(cfg)
    raw = _walk(cfg, key.split("."))
    if raw is _SENTINEL:
        return copy.deepcopy(e["default"])
    ok, v = validate(key, raw)
    return v if ok else copy.deepcopy(e["default"])


def validate(key, value):
    """(True, valor limpio) o (False, motivo). Rechaza lo fuera de rango (no lo recorta) y no toca nada."""
    e = entry(key)
    if not e:
        return False, "unknown key"
    t, lo, hi = e["type"], e["min"], e["max"]
    if t == "const":
        return False, "read-only"
    if t == "bool":
        return (True, value) if isinstance(value, bool) else (False, "expected true/false")
    if t == "enum":
        return (True, value) if value in e["choices"] else (False, "one of " + ", ".join(map(repr, e["choices"])))
    if t in ("int", "float"):
        if isinstance(value, bool) or value is None or value == "":
            return False, "expected a number"
        try:
            v = float(value)
        except (TypeError, ValueError):
            return False, "expected a number"
        if v != v or v in (float("inf"), float("-inf")):
            return False, "expected a finite number"
        if t == "int":
            if v != int(v):
                return False, "expected a whole number"
            v = int(v)
        else:
            v = float(v)
        if key == "router.max_tokens" and v == 0:
            return True, 0
        if key == "agents.roles.<sid>.max_tokens" or key.startswith("agents.roles.") and key.endswith(".max_tokens"):
            if v == 0:
                return True, 0
        if lo is not None and v < lo or hi is not None and v > hi:
            return False, f"out of range {lo}..{hi}"
        return True, v
    if t == "engines":
        if not isinstance(value, (list, tuple)) or any(x not in agents.ENGINE_IDS for x in value) or len(frozenset(value)) != len(value):
            return False, "expected a list of distinct engines from " + ", ".join(agents.ENGINE_IDS)
        return True, list(value)
    if t == "str_list":
        if not isinstance(value, (list, tuple)) or any(not isinstance(x, str) for x in value):
            return False, "expected a list of strings"
        return True, list(value)
    if t == "int_list":
        if (not isinstance(value, (list, tuple)) or len(value) != len(PHASE_TARGETS) or any(isinstance(x, bool) or not isinstance(x, int) for x in value)
                or any(x < lo or x > hi for x in value) or list(value) != sorted(value)):
            return False, f"expected {len(PHASE_TARGETS)} increasing whole numbers {lo}..{hi}"
        return True, list(value)
    return False, "unsupported type"


def set(cfg, key, value, force_frozen=False):  # noqa: A001  (API pedida: tunables.set)
    """Valida y escribe en cfg (en memoria; guardar con save_config). ValueError si no vale o está congelada."""
    e = entry(key)
    if not e:
        raise ValueError(f"unknown key {key}")
    if e["frozen"] and not force_frozen:
        raise ValueError(f"{key} is frozen")
    ok, v = validate(key, value)
    if not ok:
        raise ValueError(f"{key}: {v}")
    parts = key.split(".")
    if parts[0] == "limits":
        lim = cfg.setdefault("limits", {})
        if v == e["default"]:
            lim.pop(parts[1], None)
        else:
            lim[parts[1]] = v
        return v
    if parts[0] == "tracks":
        cfg.setdefault("tracks", {})["count"] = v
        return v
    d = cfg
    for p in parts[:-1]:
        if not isinstance(d.get(p), dict):
            d[p] = {}
        d = d[p]
    if parts[:2] == ["agents", "roles"] and v == e["default"]:
        d.pop(parts[-1], None)   # lo recomendado no se guarda (igual que /api/agents/config)
    else:
        d[parts[-1]] = v
    return v


def reset_value(cfg, key):
    """Pone la clave en lo recomendado (para «Restablecer»)."""
    return set(cfg, key, recommended(key), force_frozen=True)


def check_step(key, old, new):
    """¿El salto old -> new respeta el paso máximo? Para las enum/motores el paso se mide en posiciones. Congeladas: nunca."""
    e = entry(key)
    if not e or e["frozen"] or e["max_step"] is None:
        return False
    if e["type"] in ("enum", "engines"):
        if e["type"] == "enum":
            ch = e["choices"]
            return old in ch and new in ch and abs(ch.index(old) - ch.index(new)) <= e["max_step"]
        return old != new and len(frozenset(old) ^ frozenset(new)) <= 2 * e["max_step"]
    try:
        old, new = float(old), float(new)
    except (TypeError, ValueError):
        return False
    if e["step"] == "pct":
        return abs(new - old) <= abs(old) * e["max_step"] + 1e-9 if old else abs(new) <= e["lo"] if e["lo"] else False
    return abs(new - old) <= e["max_step"] + 1e-9


def snapshot(cfg):
    """Subconjunto versionado (solo valores de la tabla, nunca claves ni tokens), con los valores efectivos."""
    return {e["key"]: get(cfg, e["key"]) for e in list_entries() if e["versioned"]}


def diff(old, new):
    """{clave: [antes, después]} de lo que cambia entre dos instantáneas (claves ausentes = None)."""
    return {k: [(old or {}).get(k), (new or {}).get(k)] for k in sorted(frozenset(old or {}) | frozenset(new or {}))
            if (old or {}).get(k) != (new or {}).get(k)}


def apply_snapshot(cfg, snap):
    """Escribe en cfg los valores de una instantánea (restaurar). Ignora claves que ya no existen o no validan."""
    n = 0
    for k, v in (snap or {}).items():
        e = entry(k)
        if e and e["versioned"] and validate(k, v)[0]:
            set(cfg, k, v, force_frozen=True)
            n += 1
    return n
