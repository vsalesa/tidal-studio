"""Red de agentes de Maestro (0.35): router sin IA, directores de departamento y especialistas.

Un solo camino atiende cada petición. Con «Red de agentes» apagada (por defecto) todo va como siempre por el Maestro
de un solo prompt. Encendida:

  petición → router (reglas, 0 tokens)
             ├─ clara   → director del departamento (reglas) → especialista (prompt corto, su motor)
             └─ grande / ambigua / de enseñanza / varios departamentos → Maestro (el prompt de siempre, director general)

Un especialista recibe SOLO sus pistas, un prompt corto y un esquema de salida acotado; el resto del camino
(esquema, realidad, candados, deshacer, ledger, monitor) es el mismo código que usa el Maestro: no se duplica.
Cada especialista tiene una lista de motores («local» = modelo local gratis, «haiku», «sonnet», «maestro» = el modelo
que tengas configurado). Si el motor falla (JSON inválido, modelo local ausente, tiempo) se prueba UNA vez el siguiente
y, si no queda ninguno, se vuelve al Maestro: tope de 2 llamadas por petición.
"""
import copy
import re
import unicodedata

import guard
import llm as llmmod
import promptfit
import providers

# ------------------------------------------------------------------ catálogo
DEPARTMENTS = {
    "ritmo": {"es": "Ritmo", "en": "Rhythm", "specialists": ["bombo_caja", "percusion_bajo"]},
    "armonia": {"es": "Armonía y melodía", "en": "Harmony & melody", "specialists": ["acordes_melodia"]},
    "sonido": {"es": "Sonido", "en": "Sound", "specialists": ["sintesis_samples"]},
    "mezcla": {"es": "Mezcla y espacio", "en": "Mix & space", "specialists": ["eq_volumen_reverb"]},
    "estructura": {"es": "Estructura y energía", "en": "Structure & energy", "specialists": ["transiciones"]},
}

# kinds = tipos de pista (tipo del JSON de Maestro) que ve cada especialista; words = palabras que lo activan (sin tildes)
SPECIALISTS = {
    "bombo_caja": {
        "dept": "ritmo", "es": "Bombo, caja y hi-hat", "en": "Kick, snare & hi-hat",
        "kinds": ["percusion", "drums", "bateria"], "tracks": ["bombo", "kick", "caja", "snare", "hat", "hihat", "bateria", "drum"],
        "words": ["bombo", "kick", "caja", "snare", "hi-hat", "hihat", "hat", "platillo", "bateria", "drum", "groove", "clap", "palmas", "cymbal", "beat pattern"],
        "engines": ["local", "haiku", "maestro"],
        "know": "Sonidos que existen: bd, sn, hh, hh27, cp, ho (hi-hat abierto; «oh» NO existe), lt, mt, ht, cr, rm, 808bd, 808sd, 808hc, 808oh, 808cy, clubkick, techno, house. "
                "Patrones: s \"bd*4\", s \"~ cp ~ cp\", s \"hh*8\" # gain (range 0.8 1 sine); ~ silencio, [ ] subdividir, * repetir, ? aleatorio.",
    },
    "percusion_bajo": {
        "dept": "ritmo", "es": "Percusión latina y bajo", "en": "Latin percussion & bass",
        "kinds": ["percusion", "bajo", "bass"], "tracks": ["perc", "conga", "bongo", "clave", "tabla", "shaker", "bajo", "bass"],
        "words": ["percusion", "percussion", "conga", "bongo", "clave", "timbal", "tabla", "shaker", "cascabel", "guiro", "bajo", "bass", "tumbao", "contrabajo"],
        "engines": ["haiku", "maestro"],
        "know": "Sonidos: perc, tabla, bass, bass1, bass3, jvbass, bassdm, 808bd; bajo con n y s \"bass3\" # lpf 800. Ritmos latinos: usa mask, off 0.25, every N (...), \"<a b>\" para alternar por ciclo.",
    },
    "acordes_melodia": {
        "dept": "armonia", "es": "Acordes y melodía", "en": "Chords & melody",
        "kinds": ["armonia", "melodia", "acordes", "chords", "melody", "lead", "pad"], "tracks": ["acorde", "chord", "melod", "lead", "pad", "piano", "arp"],
        "words": ["acorde", "acordes", "chord", "melodia", "melody", "nota", "notas", "notes", "escala", "scale", "tonalidad", "key of", "armonia", "harmony", "progresion", "progression", "arpegio", "arpeggio", "arp", "mayor", "menor", "major", "minor", "octava", "octave", "piano", "lead"],
        "engines": ["maestro"],
        "know": "Notas: n \"c a f e\", n \"0 .. 7\", n (scale \"minor\" \"0 2 4 7\"), acordes n \"c'maj e'min7\", arp \"updown\". Sube una octava con |+ n 12. Sintes: superpiano, supersaw, superpwm, superchip, sawtooth, square, triangle, sine.",
    },
    "sintesis_samples": {
        "dept": "sonido", "es": "Síntesis y samples", "en": "Synthesis & samples",
        "kinds": ["textura", "sonido", "synth", "samples"], "tracks": ["textura", "synth", "sample", "fx"],
        "words": ["sintetizador", "sinte", "synth", "sample", "samples", "timbre", "sonido", "sound of", "instrumento", "instrument", "textura", "texture", "suena como", "cambia el sonido", "change the sound"],
        "engines": ["haiku", "maestro"],
        "know": "Samples de Dirt-Samples: bd, sn, hh, cp, drum, house, techno, jazz, breaks125, amencutup, perc, tabla, bass, pad, padlong, arpy, pluck, gtr. "
                "Sintes de SuperDirt: superpiano, supersaw, superpwm, supersquare, superhammond, superchip, supergong, superfm, superhoover, supermandolin.",
    },
    "eq_volumen_reverb": {
        "dept": "mezcla", "es": "EQ, volumen y reverb", "en": "EQ, volume & reverb",
        "kinds": [], "tracks": [],   # ve todas las pistas: la mezcla las toca todas
        "words": ["volumen", "volume", "gain", "fuerte", "flojo", "louder", "quieter", "bajalo", "subelo", "mas alto", "mas bajo", "eq", "ecualiz", "reverb", "eco", "echo", "delay", "room", "brillo", "brighter", "grave", "agudo",
                  "panoramica", "pan ", "lpf", "hpf", "filtro", "filter", "distors", "crush", "espacio", "sucio", "limpio", "muddy"],
        "engines": ["local", "haiku", "maestro"],
        "know": "Efectos válidos: # gain (0.8-1.2), # room, # size, # delay, # delaytime, # delayfeedback, # lpf, # hpf, # resonance, # crush, # coarse, # shape, # pan, # speed, # legato. "
                "Negativos SIEMPRE entre paréntesis: # speed (-1). No uses # orbit. Cambia solo parámetros: no reescribas el patrón ni los sonidos.",
    },
    "transiciones": {
        "dept": "estructura", "es": "Transiciones y drops", "en": "Transitions & drops",
        "kinds": [], "tracks": [],
        "words": ["transicion", "transition", "drop", "build", "subida", "caida", "intro", "final", "estribillo", "chorus", "estructura", "structure", "seccion", "section", "compas", "bar ", "break", "silencio", "crescendo"],
        "engines": ["maestro"],
        "know": "Estructura con mask \"<f!12 t!4>\" (suena solo en los compases marcados con t), whenmod 8 6 (...), every N (...), degradeBy 0.3, rev, jux rev, chop, striate.",
    },
}

MODIFIERS = {"mezcla", "estructura", "sonido"}   # actúan sobre las pistas que nombras (volumen, sonido, estructura); los demás departamentos son «el instrumento»

# Peticiones que NO se delegan: las atiende el Maestro (director general)
BIG_WORDS = ["cancion", "song", "composicion", "composition", "hazme", "make me", "crea una", "crear una", "create a", "empecemos", "let's start", "desde cero", "from scratch", "nuevo proyecto", "new project", "plan ", "proyecto", "estilo ", "style ", "tipo jazz", "tipo salsa", "like jazz", "like salsa"]
TEACH_WORDS = ["que es", "que significa", "por que", "explica", "ensena", "como funciona", "no entiendo", "aprender", "ayudame", "ideas", "sugier", "recomiend", "que me", "que puedo",
              "what is", "what does", "why ", "explain", "teach", "how does", "i don't understand", "learn", "suggest", "recommend", "help me"]

# ------------------------------------------------------------------ configuración (recomendada + cambios del usuario)
ENGINE_IDS = ("local", "haiku", "sonnet", "opus", "maestro")
PROFILES = {
    "balanced": {"es": "Equilibrado", "en": "Balanced", "engines": {}},
    "save": {"es": "Ahorro máximo", "en": "Maximum saving",
             "engines": {"bombo_caja": ["local", "haiku", "maestro"], "percusion_bajo": ["local", "haiku", "maestro"],
                         "sintesis_samples": ["local", "haiku", "maestro"], "eq_volumen_reverb": ["local", "haiku", "maestro"],
                         "acordes_melodia": ["haiku", "maestro"], "transiciones": ["haiku", "maestro"]}},
    "quality": {"es": "Calidad máxima", "en": "Maximum quality",
                "engines": {k: ["maestro"] for k in SPECIALISTS}},
}
DEFAULTS = {
    "enabled": False,              # «Red de agentes»: apagada por defecto; el Maestro de un solo prompt atiende todo
    "profile": "balanced",
    "roles": {},                   # {id: {"enabled": bool, "engines": [...], "max_tokens": int}} solo lo que cambia el usuario
    "min_confidence": 0.7,         # por debajo, atiende el Maestro
    "learning": {
        "mode": "propose",         # propose (Inbox) · auto (cambia y avisa) · log (solo registra)
        "failures_to_propose": 3,
        "window": 20,
        "max_proposals_per_role_week": 1,
        "attribution_confidence": 0.7,
        "successes_to_try_local": 10,
    },
}


def _num(v, lo, hi, default):
    try:
        return max(lo, min(hi, type(default)(v)))
    except (TypeError, ValueError):
        return default


def settings(cfg):
    """Configuración efectiva de la red: lo recomendado + lo que cambió el usuario (siempre válida)."""
    raw = (cfg or {}).get("agents")
    raw = raw if isinstance(raw, dict) else {}
    out = copy.deepcopy(DEFAULTS)
    out["enabled"] = bool(raw.get("enabled", False))
    out["profile"] = raw.get("profile") if raw.get("profile") in PROFILES or raw.get("profile") == "custom" else "balanced"
    out["min_confidence"] = _num(raw.get("min_confidence"), 0.3, 0.99, DEFAULTS["min_confidence"])
    lr = raw.get("learning") if isinstance(raw.get("learning"), dict) else {}
    L = out["learning"]
    L["mode"] = lr.get("mode") if lr.get("mode") in ("propose", "auto", "log") else "propose"
    L["failures_to_propose"] = _num(lr.get("failures_to_propose"), 1, 50, 3)
    L["window"] = _num(lr.get("window"), 5, 200, 20)
    L["max_proposals_per_role_week"] = _num(lr.get("max_proposals_per_role_week"), 1, 20, 1)
    L["attribution_confidence"] = _num(lr.get("attribution_confidence"), 0.3, 0.99, 0.7)
    L["successes_to_try_local"] = _num(lr.get("successes_to_try_local"), 3, 200, 10)
    roles = raw.get("roles") if isinstance(raw.get("roles"), dict) else {}
    out["roles"] = {}
    for sid in SPECIALISTS:
        r = roles.get(sid) if isinstance(roles.get(sid), dict) else {}
        eng = [e for e in (r.get("engines") or []) if e in ENGINE_IDS]
        out["roles"][sid] = {"enabled": bool(r.get("enabled", True)), "engines": eng, "max_tokens": _num(r.get("max_tokens"), 200, 6000, 0) if r.get("max_tokens") else 0}
    return out


def role_engines(cfg, sid):
    """Lista de motores del especialista: lo que ha puesto el usuario, si no la del perfil, si no la recomendada."""
    s = settings(cfg)
    mine = s["roles"][sid]["engines"]
    if mine:
        return _dedupe(mine)
    prof = PROFILES.get(s["profile"]) or PROFILES["balanced"]
    return _dedupe(prof["engines"].get(sid) or SPECIALISTS[sid]["engines"])


def _dedupe(seq):
    out = []
    for x in seq:
        if x not in out:
            out.append(x)
    return out


def enabled(cfg):
    return settings(cfg)["enabled"]


# ------------------------------------------------------------------ router
def _norm(text):
    t = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _hits(text, words):
    """Palabras distintas encontradas: «acorde» y «acordes» cuentan una sola vez (la más larga manda)."""
    found = []
    for w in sorted(words, key=len, reverse=True):
        if w in text and not any(w in f for f in found):
            found.append(w)
    return len(found)


def route(text, session, cfg):
    """Decide quién atiende. Devuelve {"who": "specialist"|"maestro", "reason", "confidence", "dept", "specialist",
    "scores", "engines", "tracks"}. Sin llamadas a la IA: reglas y palabras."""
    s = settings(cfg)
    t = _norm(text)
    if not s["enabled"]:
        return {"who": "maestro", "reason": "off", "confidence": 1.0, "scores": {}}
    if not t.strip():
        return {"who": "maestro", "reason": "empty", "confidence": 0.0, "scores": {}}
    if (session or {}).get("plan_paso"):
        return {"who": "maestro", "reason": "plan_step", "confidence": 1.0, "scores": {}}
    if len(t.split()) > 60 or any(w in t for w in BIG_WORDS):
        return {"who": "maestro", "reason": "big", "confidence": 1.0, "scores": {}}
    if any(w in t for w in TEACH_WORDS):
        return {"who": "maestro", "reason": "teach", "confidence": 1.0, "scores": {}}
    tracks = [x for x in ((session or {}).get("tracks") or []) if isinstance(x, dict)]
    scores = {}
    for sid, sp in SPECIALISTS.items():
        w = _hits(t, sp["words"]) * (1.5 if sp["dept"] in MODIFIERS else 1.0)   # «sube el volumen del bombo» es mezcla, no batería
        sc = w
        if w:   # nombrar una pista que este especialista conoce («el bombo») solo desempata
            for tr in tracks:
                nm = _norm(tr.get("name"))
                if nm and nm in t and any(k in nm for k in sp["tracks"]):
                    sc += 0.3
        if sc:
            scores[sid] = sc
    if not scores:
        return {"who": "maestro", "reason": "no_match", "confidence": 0.0, "scores": {}}
    ranked = sorted(scores.items(), key=lambda kv: -kv[1])
    best, top = ranked[0]
    if not s["roles"][best]["enabled"]:   # lo apagaste: no lo hace otro rol por él, lo atiende Maestro
        return {"who": "maestro", "reason": "role_off", "confidence": 1.0, "scores": scores}
    rivals = [v for sid, v in ranked[1:] if not (SPECIALISTS[best]["dept"] in MODIFIERS and SPECIALISTS[sid]["dept"] not in MODIFIERS)]
    second = rivals[0] if rivals else 0.0
    conf = round(top / (top + second + 0.25), 2)
    dept = SPECIALISTS[best]["dept"]
    # cruza departamentos: si manda un departamento «modificador» (mezcla, estructura) los instrumentos solo dicen sobre qué pista actúa
    other_dept = [sid for sid, v in ranked[1:] if SPECIALISTS[sid]["dept"] != dept and v >= top * 0.4
                  and not (dept in MODIFIERS and SPECIALISTS[sid]["dept"] not in MODIFIERS)]
    if other_dept:   # cruza departamentos («hazlo más bailable»): decide el Maestro
        return {"who": "maestro", "reason": "multi_dept", "confidence": conf, "scores": scores}
    if conf < s["min_confidence"]:
        return {"who": "maestro", "reason": "low_confidence", "confidence": conf, "scores": scores}
    return {"who": "specialist", "reason": "rules", "confidence": conf, "dept": dept, "specialist": best, "scores": scores,
            "engines": role_engines(cfg, best), "tracks": director_tracks(best, text, session)}


def director_tracks(sid, text, session):
    """El director del departamento: qué pistas recibe el especialista (0 tokens). Mezcla y estructura ven todas."""
    sp = SPECIALISTS[sid]
    tracks = [x for x in ((session or {}).get("tracks") or []) if isinstance(x, dict)]
    if not sp["kinds"] and not sp["tracks"]:
        return [x.get("id") for x in tracks if x.get("id")]
    t = _norm(text)
    out = []
    for tr in tracks:
        kind, nm = _norm(tr.get("kind")), _norm(tr.get("name"))
        if any(k == kind for k in sp["kinds"]) or any(k in nm for k in sp["tracks"]) or (nm and nm in t):
            out.append(tr.get("id"))
    return [x for x in out if x]


# ------------------------------------------------------------------ prompt del especialista
COMMON = """Eres «Maestro» (parte {dept}), profesor de TidalCycles y productor; el alumno es principiante: español, frases cortas, sin jerga.
Tu trabajo es SOLO esta tarea: {spec}. Si lo pedido no es de tu tarea o necesitas ver más pistas, pon "necesita_contexto": true y explícalo en "mensaje".
{know}
SALIDA: SOLO un objeto JSON válido (sin texto fuera, sin ```):
{{"mensaje": "1-2 frases: qué has hecho y, si hace falta, UNA pregunta", "explicacion": [{{"fragmento": "código copiado exacto", "explicacion": "una frase"}}],
"cambios": {{"pistas": [{{"id": "d1", "nombre": "Bombo", "tipo": "percusion", "codigo": "s \\"bd*4\\" # gain 1.1"}}]}}, "opciones": ["2-3 textos cortos"], "necesita_contexto": false}}
- "cambios.pistas" solo con las pistas que cambias, reutilizando su id. Respeta los candados ([BLOQUEADA]) y el BPM bloqueado. No inventes funciones; si dudas, algo más sencillo.
- Números negativos entre paréntesis: # speed (-1). Efectos apagados {{- # room 0.5 -}} se respetan.
"""


def role_system(decision, lang=None):
    sp = SPECIALISTS[decision["specialist"]]
    dept = DEPARTMENTS[sp["dept"]]["es"]
    head = COMMON.format(dept=dept, spec=sp["es"], know=sp["know"])
    return head + guard.UNTRUSTED_PROMPT


def role_session(session, decision):
    """El resumen de la canción que ve el especialista: solo las pistas que le manda su director."""
    keep = set(decision.get("tracks") or [])
    s = dict(session or {})
    s["tracks"] = [t for t in (s.get("tracks") or []) if isinstance(t, dict) and t.get("id") in keep]
    for k in ("opciones_recientes", "canciones_relacionadas", "score", "memoria", "estilo"):
        s.pop(k, None)
    return s


# ------------------------------------------------------------------ motores
CLAUDE_ALIAS = {"haiku": "haiku", "sonnet": "sonnet", "opus": "opus"}
ANTHROPIC_IDS = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5", "opus": "claude-opus-5-5"}


def engine_cfg(cfg, engine):
    """Copia de la configuración con el modelo del motor. «maestro» = tu modelo configurado. En proveedores sin
    alias de Claude (OpenAI-compatible) el motor se queda con tu modelo: nunca inventa nombres de modelo."""
    c = copy.deepcopy(cfg)
    p = c.get("provider")
    if engine in providers.ROLES and p in providers.PROVIDERS:
        # 0.38: mapa rol -> modelo por proveedor (Ajustes → Modelos por rol). De serie: alias/ids de Claude en
        # claudecode y anthropic; en OpenAI-compatible, tu modelo (nunca se inventa un nombre)
        model = providers.model_for(c, engine, p)
        if model:
            c.setdefault(p, {})["model"] = model
    return c


def engine_label(cfg, engine):
    if engine == "local":
        return "local"
    c = engine_cfg(cfg, engine)
    p = c.get("provider")
    return (c.get(p) or {}).get("model") or engine if p in ("claudecode", "anthropic") and engine in CLAUDE_ALIAS else engine


def make_caller(cfg, decision, base_call, local_call, on_switch=None):
    """Devuelve una función con la forma de chat_completion que prueba los motores del especialista por orden.
    Falla de verdad solo cuando se acaban. `local_call(cfg, system, messages, max_tokens)` → texto o RuntimeError.
    `state` dice qué motor respondió (para el ledger y el monitor de calidad)."""
    engines = list(decision.get("engines") or ["maestro"])
    state = {"engines": engines, "i": 0, "used": [], "escalated": False}

    def current():
        return engines[min(state["i"], len(engines) - 1)]

    def call(cfg_in, system, messages, max_tokens=1500, on_event=None):
        last_err = None
        while state["i"] < len(engines):
            eng = engines[state["i"]]
            try:
                if eng == "local":
                    out = local_call(cfg_in, system, messages, max_tokens)
                else:
                    out = base_call(engine_cfg(cfg_in, eng), system, messages, max_tokens=max_tokens, on_event=on_event)
                state["used"].append(eng)
                return out
            except llmmod.LLMCancelled:
                raise                          # cancelar es cancelar: no se prueba otro motor
            except (llmmod.LLMError, RuntimeError, OSError) as e:   # LLMTimeout es LLMError; el modelo local lanza RuntimeError
                last_err = e
                if state["i"] + 1 >= len(engines) or state["i"] >= 1:   # tope: 2 llamadas por petición
                    raise
                state["i"] += 1
                state["escalated"] = True
                if on_switch:
                    on_switch(eng, engines[state["i"]], str(e)[:120])
        raise last_err or RuntimeError("sin motor")

    def escalate(reason=""):
        """El JSON o el código del motor no sirven: pasa al siguiente (una sola vez). False si no queda ninguno."""
        if state["i"] + 1 >= len(engines) or state["i"] >= 1:
            return False
        prev = current()
        state["i"] += 1
        state["escalated"] = True
        if on_switch:
            on_switch(prev, engines[state["i"]], reason[:120])
        return True

    call.state, call.escalate, call.current = state, escalate, current
    return call


def local_chat(cfg, system, messages, max_tokens, runtime):
    """Un especialista en el modelo local (gratis). Devuelve el texto JSON; RuntimeError si no está disponible."""
    import localmodel
    window = int(getattr(localmodel, "CTX", 0) or 0) or None   # el n_ctx real con el que la app lanza el modelo
    max_tokens = max(1, min(int(max_tokens), (window or 8192) // 2))
    system, messages, _rep = promptfit.fit(cfg, system, messages, max_tokens, window=window)   # 0.38: cabe en n_ctx
    flat = []
    sysm = system if isinstance(system, str) else "\n\n".join(str(x) for x in system if x)
    flat.append({"role": "system", "content": sysm})
    flat.extend(messages)
    raw, _ms = runtime.chat(cfg, flat, schema=None, max_tokens=max_tokens, json_mode=True)
    return providers.strip_reasoning(raw)


def needs_context(reply):
    """El especialista pide más contexto: lo atiende el Maestro."""
    return bool(isinstance(reply, dict) and reply.get("necesita_contexto"))


def provenance(decision, caller, changes, session):
    """Quién hizo qué: una fila por pista cambiada (para atribuir quejas)."""
    state = getattr(caller, "state", {}) if caller else {}
    used = (state.get("used") or [None])[-1]
    rows = []
    for t in ((changes or {}).get("pistas") or []):
        if isinstance(t, dict) and t.get("id"):
            rows.append({"track": t["id"], "params": sorted(set(re.findall(r"#\s*([a-zA-Z]+)", str(t.get("codigo") or ""))))[:12],
                         "role": decision.get("specialist") or "maestro", "dept": decision.get("dept") or "maestro", "engine": used or "maestro"})
    return rows
