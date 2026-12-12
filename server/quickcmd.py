"""Órdenes simples sin IA, fase 1 (0.38.2): silenciar/activar/solo, efectos con paso fijo, elegir una opción A/B/C/D y tempo relativo.

Todo es determinista (ningún modelo decide un argumento): hace falta UNA pista entendida (nombre aproximado, singular/plural o id), UNA
dirección y un mensaje corto sin otra petición mezclada. Ante la duda devuelve None y decide Maestro. Respeta los candados.
Comparte buscador de pista y filtro de «¿pide otra cosa?» con volume.py.
"""
import re

import volume

_norm, MAX_WORDS, _MIXED = volume._norm, volume.MAX_WORDS, volume._MIXED


def _clean(text):
    t = _norm(text).strip()
    if not t or len(t.split()) > MAX_WORDS or _MIXED.search(t):
        return None
    return re.sub(r"[.!¡¿]", " ", t)


def _locked(tr):
    return isinstance(tr.get("lock"), dict) and any(tr["lock"].values())


def _L(lang):
    return lambda a, b: a if not str(lang or "es").startswith("en") else b


def _strip(t, *rxs):
    for rx in rxs:
        t = rx.sub(" ", t)
    return t


# ---------------------------------------------------------------- silenciar · activar · solo
_MUTE = re.compile(r"\b(?:silencia|silenciar|silenciala|silencialo|apaga|apagar|apagala|apagalo|mutea|mutear|mute|turn off|switch off|silence)\b")
_UNMUTE = re.compile(r"\b(?:enciende|encender|encendela|encendelo|activa|activar|activala|activalo|unmute|turn on|switch on|desilencia|reactiva)\b")
_SOLO = re.compile(r"^(?:pon\s+(?:en\s+)?solo|solo|escucha\s+solo|escuchar\s+solo|haz\s+solo\s+(?:de|a)|solo\s+de|solo\s+the|play\s+only|only|solo\s+mode\s+for)\s+(.+)$")


def mute(text, session, lang="es"):
    t = _clean(text)
    if not t:
        return None
    m = _SOLO.match(t)
    mode = None
    if m:
        mode, body = "solo", m.group(1)
    else:
        a, b = bool(_MUTE.search(t)), bool(_UNMUTE.search(t))
        if a == b:
            return None
        mode, body = ("mute" if a else "unmute"), _strip(t, _MUTE, _UNMUTE)
    tr = volume.find_track(body, (session or {}).get("tracks") or [])
    if not tr or volume.leftover(_strip(body, volume._BIG), tr):
        return None
    L, tid, name = _L(lang), str(tr["id"]), str(tr.get("name") or tr["id"])
    if _locked(tr):
        return ({"mensaje": L(f"La pista {tid} está bloqueada: desbloquéala para cambiarla.", f"Track {tid} is locked: unlock it to change it.")}, 1.0, 0, "set-mute")
    cur_m, cur_s = bool(tr.get("muted")), bool(tr.get("solo"))
    if mode == "solo":
        est, msg = {"solo": True}, L(f"Solo «{name}». Puedes deshacerlo.", f"Solo “{name}”. You can undo it.")
        if cur_s:
            return ({"mensaje": L(f"«{name}» ya está en solo.", f"“{name}” is already soloed.")}, 1.0, 0, "set-mute")
    elif mode == "mute":
        est, msg = {"muted": True}, L(f"Silencio «{name}». Puedes deshacerlo.", f"Muting “{name}”. You can undo it.")
        if cur_m:
            return ({"mensaje": L(f"«{name}» ya está silenciada.", f"“{name}” is already muted.")}, 1.0, 0, "set-mute")
    else:
        est, msg = {"muted": False}, L(f"Activo «{name}». Puedes deshacerlo.", f"Turning “{name}” on. You can undo it.")
        if not cur_m:
            return ({"mensaje": L(f"«{name}» ya suena.", f"“{name}” is already playing.")}, 1.0, 0, "set-mute")
    return ({"mensaje": msg, "cambios": {"pistas": [], "eliminar": [], "estado": {tid: est}}}, 1.0, 1, "set-mute")


# ---------------------------------------------------------------- efectos con paso fijo
_UPW = re.compile(r"\b(?:mas|mucha mas|mucho mas|anade|anadir|agrega|agregar|pon|ponle|aumenta|aumentar|sube|subir|more|add|increase|raise|abre|open)\b")
_DOWNW = re.compile(r"\b(?:menos|baja|bajar|reduce|reducir|disminuye|less|lower|decrease|cierra|cerrar|close)\b")
_REMOVEW = re.compile(r"\b(?:quita|quitale|quitar|elimina|eliminar|borra|borrar|remove|delete|sin|without|cut)\b")
_REVERB = re.compile(r"\b(?:reverb|reverberacion|reverbs|sala|room)\b")
_DELAY = re.compile(r"\b(?:delay|eco|echo)\b")
_BRIGHT = re.compile(r"\b(?:brillo|brillante|brillantes|bright|brightness|agudos|filtro|filter)\b")
_DARK = re.compile(r"\b(?:oscuro|oscura|apagado|apagada|dark|dull|opaco|opaca|mate)\b")
_STEPS = {"small": 0.08, "normal": 0.15, "big": 0.3}
_NUM = r"-?\d+(?:\.\d+)?"


def _param_get(code, p):
    """('num', valor, span) · ('none',) · ('hard',) si está como patrón, en un comentario o varias veces."""
    if re.search(rf"\{{-[^}}]*#\s*{p}\b", code):
        return ("hard",)
    ms = list(re.finditer(rf"#\s*{p}\s+({_NUM})(?![\w(.])", code))
    if re.search(rf"#\s*{p}\b", code) and len(ms) != len(re.findall(rf"#\s*{p}\b", code)):
        return ("hard",)
    if len(ms) > 1:
        return ("hard",)
    return ("num", float(ms[0].group(1)), ms[0].span()) if ms else ("none",)


def _fmt(v):
    return f"{round(v, 2):g}"


def _effect_code(code, kind, d, size, remove):
    """→ (nuevo código, descripción) o (None, motivo)."""
    step = _STEPS[size]
    if kind == "reverb":
        params = [("room", 0.3, 0.0, 1.0, 1), ("size", 0.6, 0.0, 1.0, 0)]
    elif kind == "delay":
        params = [("delay", 0.3, 0.0, 1.0, 1), ("delaytime", 0.25, 0.01, 1.0, 0), ("delayfeedback", 0.4, 0.0, 0.95, 0)]
    else:
        params = [("lpf", 2500.0, 100.0, 12000.0, 1)]
    main = params[0]
    g = {p[0]: _param_get(code, p[0]) for p in params}
    if any(v[0] == "hard" for v in g.values()):
        return None, "hard"
    new = code
    if remove:
        if g[main[0]][0] == "none":
            return None, "absent"
        for name, *_ in params:
            if g[name][0] == "num":
                new = re.sub(rf"\s*#\s*{name}\s+{_NUM}(?![\w(.])", "", new)
        return new, "quitado"
    if kind == "lpf" or main[0] == "lpf":
        cur = g["lpf"]
        if cur[0] == "none":
            if d > 0:
                return None, "absent"   # abrir un filtro que no existe no cambia nada
            return new.rstrip() + " # lpf 2500", "añadido"
        mult = {"small": 1.25, "normal": 1.5, "big": 2.0}[size]
        v = max(100.0, min(12000.0, cur[1] * (mult if d > 0 else 1 / mult)))
        a, b = cur[2]
        return new[:a] + f"# lpf {_fmt(v)}" + new[b:], "lpf"
    cur = g[main[0]]
    if cur[0] == "none":
        if d < 0:
            return None, "absent"
        add = "".join(f" # {n} {_fmt(v)}" for n, v, *_ in params if g[n][0] == "none")
        return new.rstrip() + add, "añadido"
    v = max(main[2], min(main[3], cur[1] + d * step))
    a, b = cur[2]
    return new[:a] + f"# {main[0]} {_fmt(v)}" + new[b:], "paso"


def effect(text, session, lang="es"):
    t = _clean(text)
    if not t:
        return None
    kinds = [k for k, rx in (("reverb", _REVERB), ("delay", _DELAY), ("lpf", _BRIGHT), ("lpf", _DARK)) if rx.search(t)]
    kinds = list(dict.fromkeys(kinds))
    if len(kinds) != 1:
        return None
    kind = kinds[0]
    up, down, rem = bool(_UPW.search(t)), bool(_DOWNW.search(t)), bool(_REMOVEW.search(t))
    if kind == "lpf":
        dark, bright = bool(_DARK.search(t)), bool(_BRIGHT.search(t))
        if rem or (dark and bright):
            return None
        d = -1 if (down or dark) else 1 if (up or bright) else 0
        if down and up:
            d = -1 if re.search(r"\b(?:menos|less|cierra|close)\b", t) else 0
        remove = False
    else:
        if (up and down) or (rem and (up or down)):
            return None
        d, remove = (1 if up else -1 if down else 0), rem
        if rem:
            d = -1
    if d == 0:
        return None
    body = _strip(t, _UPW, _DOWNW, _REMOVEW, _REVERB, _DELAY, _BRIGHT, _DARK, volume._BIG, volume._SMALL)
    tr = volume.find_track(body, (session or {}).get("tracks") or [])
    if not tr or volume.leftover(body, tr):
        return None
    size = "big" if volume._BIG.search(t) else "small" if volume._SMALL.search(t) else "normal"
    L, tid, name = _L(lang), str(tr["id"]), str(tr.get("name") or tr["id"])
    label = {"reverb": L("reverb", "reverb"), "delay": L("eco", "delay"), "lpf": L("brillo", "brightness")}[kind]
    if _locked(tr):
        return ({"mensaje": L(f"La pista {tid} está bloqueada: desbloquéala para cambiarla.", f"Track {tid} is locked: unlock it to change it.")}, 1.0, 0, "set-effect")
    old = str(tr.get("code") or "")
    if not old.strip():
        return None
    code, how = _effect_code(old, kind, d, size, remove)
    if code is None:
        if how == "absent":
            return ({"mensaje": L(f"«{name}» no tiene {label} que {'quitar' if d < 0 else 'abrir'}.", f"“{name}” has no {label} to {'remove' if d < 0 else 'open'}.")}, 1.0, 0, "set-effect")
        return None   # el efecto es un patrón o está comentado: que decida Maestro
    if code == old:
        return None
    verb = L("Quito", "Removing") if remove else L("Subo", "Raising") if d > 0 else L("Bajo", "Lowering")
    return ({"mensaje": L(f"{verb} {label} en «{name}». Puedes deshacerlo.", f"{verb} {label} on “{name}”. You can undo it."),
             "cambios": {"pistas": [{"id": tid, "nombre": name, "tipo": str(tr.get("kind") or ""), "codigo": code}], "eliminar": []}}, 1.0, 1, "set-effect")


# ---------------------------------------------------------------- tempo relativo
_FASTER = re.compile(r"\b(?:mas rapido|mas rapida|acelera|acelerar|mas velocidad|faster|speed up)\b")
_SLOWER = re.compile(r"\b(?:mas lento|mas lenta|mas despacio|frena|frenar|ralentiza|ralentizar|slower|slow down|menos velocidad)\b")
_TEMPOW = re.compile(r"\b(?:tempo|bpm|velocidad|speed|pulso|ritmo)\b")
_RELSTEP = {"small": 5, "normal": 10, "big": 20}


def tempo_rel(text, session, lang="es"):
    t = _clean(text)
    if not t or re.search(r"\d", t):   # con número manda router._TEMPO
        return None
    sess = session or {}
    f, s = bool(_FASTER.search(t)), bool(_SLOWER.search(t))
    if not f and not s:   # «sube el tempo» / «baja la velocidad»
        up = bool(re.search(r"\b(?:sube|subir|aumenta|aumentar|increase|raise)\b", t))
        down = bool(re.search(r"\b(?:baja|bajar|reduce|reducir|lower|decrease|disminuye)\b", t))
        if not _TEMPOW.search(t) or up == down:
            return None
        f, s = up, down
    if f == s:
        return None
    leftover = [w for w in re.findall(r"[a-z]+", _strip(t, _FASTER, _SLOWER, _TEMPOW, volume._BIG, volume._SMALL, _UPW, _DOWNW))
                if w not in volume._FILLER and w not in ("tempo", "bpm", "velocidad", "speed", "pulso", "ritmo", "rapido", "despacio", "lento", "the", "song", "cancion")]
    if leftover:
        return None
    bpm = sess.get("bpm")
    if not isinstance(bpm, (int, float)) or isinstance(bpm, bool):
        return None
    size = "big" if volume._BIG.search(t) else "small" if volume._SMALL.search(t) else "normal"
    new = int(round(max(40, min(220, bpm + (_RELSTEP[size] if f else -_RELSTEP[size])))))
    import router
    if new == int(round(bpm)):
        return ({"mensaje": _L(lang)(f"El tempo ya está en el {'máximo' if f else 'mínimo'} ({new} BPM).", f"The tempo is already at the {'maximum' if f else 'minimum'} ({new} BPM).")}, 1.0, 0, "set-tempo")
    return router.cmd_set_tempo(new, sess, lang)


# ---------------------------------------------------------------- elegir una opción
_PICK = re.compile(r"^(?:(?:me\s+quedo\s+con|elijo|escojo|prefiero|quiero|pon|aplica|dame|vamos\s+con|i\s+(?:choose|pick|prefer|want)|(?:let'?s\s+)?(?:go\s+with|pick|choose|take|keep)|i'?ll\s+(?:take|keep|go\s+with))\s+)?"
                   r"(?:la\s+|el\s+|the\s+)?(?:opci[oó]n\s+|option\s+)?([abcd1-4])\s*[.!]?$", re.I)


def pick_option(text, session, lang="es"):
    t = str(text or "").strip()[:80]
    m = _PICK.match(t)
    if not m or len(t.split()) > 6:
        return None
    k = m.group(1).upper()
    idx = "ABCD".index(k) if k in "ABCD" else int(k) - 1
    opts = [o for o in (session or {}).get("opciones_recientes") or [] if isinstance(o, dict)]
    if idx >= len(opts):
        return None
    o = opts[idx]
    c = o.get("cambios") if isinstance(o.get("cambios"), dict) else {}
    if not (c.get("pistas") or c.get("eliminar") or c.get("bpm")) or o.get("volumen_db") or o.get("mezcla"):
        return None   # sin cambios, o con ajustes de mezcla propios que solo aplica el botón «Elegir»
    L = _L(lang)
    title = str(o.get("titulo") or "")[:60]
    return ({"mensaje": L(f"Me quedo con la opción {'ABCD'[idx]}{(' (' + title + ')') if title else ''}. Puedes deshacerlo.", f"Going with option {'ABCD'[idx]}{(' (' + title + ')') if title else ''}. You can undo it."),
             "cambios": c}, 1.0, 1, "pick-option")


def command(text, session, lang="es"):
    """Primera regla que acierta: opción · silenciar/solo · efecto · tempo relativo. None = que decida Maestro."""
    for fn in (pick_option, mute, effect, tempo_rel):
        r = fn(text, session, lang)
        if r:
            return r
    return None
