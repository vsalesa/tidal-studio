"""Capacidades híbridas (0.29): bajo, ritmo y armonía se construyen EN LOCAL a partir de plantillas de género; el LLM solo
rellena los huecos creativos (y solo si los pides), nunca escribe la pista entera.

Flujo de una capacidad (decisión 3 del plan Maestro v2: gastar lo mínimo):
  detect()  → ¿es una petición simple de «bajo/ritmo/acordes de <género>»? si no, sigue el camino de siempre (Claude).
  build()   → borrador determinista con el mismo formato de «cambios» que da Maestro. Estados:
                complete  todo resuelto en local → 0 llamadas a la IA;
                partial   quedan huecos creativos (pediste «más interesante»…) → 1 llamada MÍNIMA con solo los huecos;
                blocked   candados o sin pistas libres → se explica y no se toca nada.
  El anfitrión es dueño del resultado: valida que el modelo solo cambie los huecos pedidos y dentro de un rango.
Solo biblioteca estándar.
"""
import json
import os
import re
import threading

import tracklimit

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "capabilities.json")
CAPS = ("bass", "rhythm", "harmony")
SLOT_RANGE = (-12, 12)            # semitonos respecto a la tónica que puede escribir el modelo en un hueco
MAX_REQUEST_CHARS = 140           # una petición larga o compuesta es creativa de verdad: va a Maestro
MAX_FILL_TOKENS = 60
NAMES = ["c", "cs", "d", "ds", "e", "f", "fs", "g", "gs", "a", "as", "b"]
_ES_NOTES = {"do": 0, "re": 2, "mi": 4, "fa": 5, "sol": 7, "la": 9, "si": 11}
_EN_NOTES = {"c": 0, "d": 2, "e": 4, "f": 5, "g": 7, "a": 9, "b": 11}

_NOUN = {
    "bass": re.compile(r"\b(bajo|bass|bassline|línea de bajo|linea de bajo)\b", re.I),
    "rhythm": re.compile(r"\b(ritmo|beat|batería|bateria|drums?|percusi[oó]n|base rítmica|base ritmica)\b", re.I),
    "harmony": re.compile(r"\b(acordes?|chords?|armon[ií]a|harmony|progresi[oó]n)\b", re.I),
}
_VERB = re.compile(r"\b(haz(me)?|pon(me)?|a[nñ]ade|crea(me)?|dame|quiero|necesito|genera|make|add|create|give|write|need|build|put)\b", re.I)
_QUESTION = re.compile(r"[?¿]|\b(c[oó]mo|por qu[eé]|qu[eé] es|explica|how|why|what is|explain)\b", re.I)
_CREATIVE = re.compile(r"(interesante|creativ|variaci[oó]n|sorprend|relleno|m[aá]s movimiento|final|remate|picante|"
                       r"interesting|surpris|variation|spice|fill|ending|livelier)", re.I)
_KEY = re.compile(r"\b(?:en|in)\s{1,3}(do|re|mi|fa|sol|la|si|[a-g])\s{0,3}(#|♯|b|♭|sostenido|bemol|sharp|flat)?\s{0,3}(menor|mayor|minor|major|m)?\b", re.I)

STATS = {"complete": 0, "hybrid": 0, "defaults": 0, "blocked": 0, "llm_calls": 0, "tokens_in": 0, "tokens_out": 0}
BY_CAP = {c: 0 for c in CAPS}
_lock = threading.Lock()
_cache = {}


def data():
    if "d" not in _cache:
        with open(DATA, encoding="utf-8") as f:
            _cache["d"] = json.load(f)
    return _cache["d"]


def genres():
    return data()["genres"]


def stats():
    with _lock:
        s = dict(STATS)
    done = s["complete"] + s["hybrid"] + s["defaults"]
    with _lock:
        by = dict(BY_CAP)
    return {**s, "by_capability": by, "handled": done, "genres": len(genres()), "capabilities": list(CAPS)}


def _bump(**kw):
    with _lock:
        for k, v in kw.items():
            STATS[k] += v


# ------------------------------------------------------------------ detección

def _genre_of(text):
    low = text.lower()
    best, hit = None, 0
    for gid, g in genres().items():
        for a in g["aliases"]:
            if re.search(r"(?<![a-z0-9áéíóúñ])" + re.escape(a) + r"(?![a-z0-9áéíóúñ])", low) and len(a) > hit:
                best, hit = gid, len(a)
    return best


def _key_of(text):
    m = _KEY.search(str(text)[:1000])
    if not m:
        return None
    n = m.group(1).lower()
    base = _ES_NOTES.get(n, _EN_NOTES.get(n))
    if base is None:
        return None
    acc = (m.group(2) or "").lower()
    if acc in ("#", "♯", "sostenido", "sharp"):
        base += 1
    elif acc in ("b", "♭", "bemol", "flat"):
        base -= 1
    mode = (m.group(3) or "").lower()
    return {"tonic": base % 12, "mode": "minor" if mode in ("menor", "minor", "m") else "major" if mode else None}


def detect(text):
    """Petición simple de una capacidad en un género conocido → {"cap","genre","key","creative"}; si no, None."""
    t = str(text or "").strip()
    if not t or len(t) > MAX_REQUEST_CHARS or _QUESTION.search(t) or not _VERB.search(t):
        return None
    caps = [c for c, rx in _NOUN.items() if rx.search(t)]
    genre = _genre_of(t)
    if len(caps) != 1 or not genre:
        return None          # ninguna, o varias a la vez («bajo y acordes»): es una petición compuesta
    return {"cap": caps[0], "genre": genre, "key": _key_of(t), "creative": bool(_CREATIVE.search(t))}


# ------------------------------------------------------------------ pistas

def _locked(t):
    return isinstance(t.get("lock"), dict) and any(t["lock"].values())


def _targets(session, kinds, n):
    """Ids para escribir: primero pistas del mismo tipo sin candado (se reemplazan), luego ids libres. Devuelve (ids, motivo)."""
    tracks = [t for t in (session or {}).get("tracks") or [] if isinstance(t, dict)]
    used = {str(t.get("id")) for t in tracks}
    cap = int((session or {}).get("max_tracks") or tracklimit.DEFAULT)
    ids = [str(t["id"]) for t in tracks if str(t.get("kind") or "").lower() in kinds and not _locked(t)][:n]
    i = 1
    while len(ids) < n and i <= cap:
        tid = f"d{i}"
        if tid not in used and tid not in ids:
            ids.append(tid)
        i += 1
    if not ids:
        return [], "locked" if any(_locked(t) and str(t.get("kind") or "").lower() in kinds for t in tracks) else "full"
    return ids, ""


def _tonic_mode(req, g):
    k = req.get("key") or {}
    mode = k.get("mode") or g["mode"]
    tonic = k["tonic"] if k.get("tonic") is not None else (9 if mode == "minor" else 0)
    return tonic, mode


# ------------------------------------------------------------------ bajo
def _bass_notes(g, tonic, slots=None):
    """Una nota por cada «x» de la plantilla; los dos últimos golpes son los huecos creativos (si se piden)."""
    steps = g["bass"]["steps"].split()
    offs = g["bass"]["offs"]
    n_hits = sum(1 for s in steps if s == "x")
    seq = [offs[i % len(offs)] for i in range(n_hits)]
    slot_idx = {"slot-1": max(0, n_hits - 2), "slot-2": n_hits - 1}
    defaults = {"slot-1": 5, "slot-2": 7}
    vals = dict(defaults)
    vals.update({k: v for k, v in (slots or {}).items() if k in slot_idx})
    for k, i in slot_idx.items():
        seq[i] = vals[k]
    out, j = [], 0
    for s in steps:
        if s == "x":
            out.append(str(tonic + seq[j] - 36))
            j += 1
        else:
            out.append("~")
    return " ".join(out), slot_idx, vals


def _bass_code(g, tonic, slots=None):
    notes, _, _ = _bass_notes(g, tonic, slots)
    return f'n "{notes}" # s "{g["bass"]["sound"]}" {g["bass"]["fx"]}'


def _harmony_code(g, tonic):
    chords = " ".join(f"{NAMES[(tonic + off) % 12]}'{q}" for off, q in g["chords"])
    return f'n "<{chords}>" # s "superpiano" # room 0.3 # legato 1 # gain 0.85'


def fill_prompt(req, g, tonic, slot_idx):
    notes, _, _ = _bass_notes(g, tonic)
    seq = [int(x) - tonic + 36 if x != "~" else None for x in notes.split()]
    return (f"{req['genre']} bass, offsets in semitones from the tonic: {[x for x in seq if x is not None]}. "
            f"Fill slot-1 (a passing note before the end, index {slot_idx['slot-1']}) and slot-2 (the ending note, index {slot_idx['slot-2']}). "
            f'Reply ONLY JSON {{"slot-1": int, "slot-2": int}}, each from {SLOT_RANGE[0]} to {SLOT_RANGE[1]}.')


def parse_fill(raw, wanted=("slot-1", "slot-2")):
    """El modelo solo puede tocar los huecos pedidos y dentro del rango; cualquier otra cosa se descarta."""
    try:
        d = json.loads(raw) if isinstance(raw, str) else raw
        if isinstance(raw, str) and not isinstance(d, dict):
            return {}
    except ValueError:
        m = re.search(r"\{.*?\}", str(raw), re.S)
        try:
            d = json.loads(m.group(0)) if m else {}
        except ValueError:
            return {}
    out = {}
    for k in wanted:
        v = d.get(k) if isinstance(d, dict) else None
        if isinstance(v, bool) or not isinstance(v, (int, float)) or v != int(v):
            continue
        if SLOT_RANGE[0] <= int(v) <= SLOT_RANGE[1]:
            out[k] = int(v)
    return out


# ------------------------------------------------------------------ construcción
def build(req, session, lang="es", fill=None):
    """Borrador → (respuesta, confianza, aciertos, regla, traza) o None si no es de esta capacidad.
    fill(prompt) → (texto, tokens_in, tokens_out) llama al modelo para los huecos; None = sin modelo (se usan valores por defecto)."""
    L = (lambda a, b: a if not str(lang or "es").startswith("en") else b)
    g = genres()[req["genre"]]
    cap = req["cap"]
    tonic, mode = _tonic_mode(req, g)
    key_txt = f"{NAMES[tonic].upper().replace('S', '#')} {L('menor' if mode == 'minor' else 'mayor', mode)}"
    trace = {"capability": cap, "genre": req["genre"], "key": key_txt, "status": "complete", "resolved": [], "unresolved": [],
             "llm": False, "tokens_in": 0, "tokens_out": 0}
    sess = session or {}
    n = 3 if cap == "rhythm" else 1
    kinds = {"bass": ("bajo", "bass"), "rhythm": ("percusion", "percusión", "drums"), "harmony": ("armonia", "armonía", "harmony")}[cap]
    ids, why = _targets(sess, kinds, n)
    if not ids:
        _bump(blocked=1)
        trace["status"] = "blocked"
        trace["reason"] = why
        msg = (L("Las pistas de ese tipo están bloqueadas: desbloquéalas para que las cambie.", "Tracks of that kind are locked: unlock them so I can change them.")
               if why == "locked" else L("No quedan pistas libres: quita alguna o sube el número de pistas en Ajustes.", "No free tracks left: remove one or raise the track count in Settings."))
        return ({"mensaje": msg}, 1.0, 0, "capability-" + cap, trace)
    pistas = []
    if cap == "bass":
        slots = {}
        _, slot_idx, defaults = _bass_notes(g, tonic)
        trace["resolved"] = ["instrument", "rhythm", "harmonic-anchors"]
        if req.get("creative"):
            trace["status"] = "partial"
            trace["unresolved"] = list(slot_idx)
            if fill:
                try:
                    raw, tin, tout = fill(fill_prompt(req, g, tonic, slot_idx))
                    slots = parse_fill(raw)
                    trace.update(llm=True, tokens_in=tin, tokens_out=tout)
                    _bump(llm_calls=1, tokens_in=tin, tokens_out=tout)
                except Exception as e:  # noqa: BLE001 — el modelo es opcional: sin él quedan los valores por defecto
                    trace["fill_error"] = str(e)[:120]
            trace["filled"] = sorted(slots)
            trace["unresolved"] = [k for k in slot_idx if k not in slots]
            trace["status"] = "complete" if not trace["unresolved"] else "partial-defaults"
            trace["slots"] = {k: slots.get(k, defaults[k]) for k in slot_idx}
        code = _bass_code(g, tonic, slots)
        pistas.append({"id": ids[0], "nombre": L("Bajo", "Bass"), "tipo": "bajo", "codigo": code})
    elif cap == "harmony":
        trace["resolved"] = ["instrument", "progression", "voicing"]
        pistas.append({"id": ids[0], "nombre": L("Acordes", "Chords"), "tipo": "armonia", "codigo": _harmony_code(g, tonic)})
    else:
        trace["resolved"] = ["kick", "backbeat", "hats"]
        for tid, (name, code) in zip(ids, g["drums"]):
            pistas.append({"id": tid, "nombre": name, "tipo": "percusion", "codigo": code})
    cambios = {"pistas": pistas, "eliminar": []}
    if not [t for t in sess.get("tracks") or [] if isinstance(t, dict)] and not sess.get("bpm_lock"):
        cambios["bpm"] = g["bpm"]
    trace["tracks"] = [p["id"] for p in pistas]
    with _lock:
        BY_CAP[cap] += 1
    trace["tokens_used"] = trace["tokens_in"] + trace["tokens_out"]
    if trace["status"] == "complete" and not trace["llm"]:
        _bump(complete=1)
    elif trace["llm"]:
        _bump(hybrid=1)
    else:
        _bump(defaults=1)
    what = {"bass": L("un bajo", "a bass line"), "rhythm": L("un ritmo", "a beat"), "harmony": L("una progresión de acordes", "a chord progression")}[cap]
    msg = L(f"He construido {what} de {req['genre']} en {key_txt} (pista {', '.join(trace['tracks'])}), sin gastar IA"
            + (" salvo los dos huecos creativos" if trace["llm"] else "") + ". Puedes deshacerlo.",
            f"I built {what} in {req['genre']} style in {key_txt} (track {', '.join(trace['tracks'])}) without spending AI"
            + (" except the two creative gaps" if trace["llm"] else "") + ". You can undo it.")
    return ({"mensaje": msg, "cambios": cambios}, 1.0, len(pistas), "capability-" + cap, trace)
