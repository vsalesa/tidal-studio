"""Órdenes simples de volumen sin IA (0.38.2): «sube el volumen de las trompetas», «demasiado alto el kick, mucho más bajo».

Es un analizador determinista, no un modelo: solo actúa si entiende UNA pista (por nombre aproximado, singular/plural o id) y
UNA dirección, y el mensaje es corto y sin otra petición mezclada. Si algo es dudoso devuelve None y decide Maestro.
(Lección 0.36.1: nada que dependa de que un modelo pequeño no se invente el argumento.)
"""
import re
import unicodedata

STEP = {"small": 1.12, "normal": 1.3, "big": 1.6}   # factor del gain al subir; al bajar se usa su inverso
GAIN_MIN, GAIN_MAX = 0.1, 2.0
MAX_WORDS = 14
_GENERIC = {"track", "pista", "layer", "capa", "the", "del", "las", "los", "una", "uno", "con", "for", "and"}

_UP = re.compile(r"\b(?:sube|subir|sube?le|aumenta|aumentar|incrementa|sub[ei]|raise|rise|increase|turn up|louder|more volume|mas volumen|mas fuerte|mas alto|mas presencia)\b")
_DOWN = re.compile(r"\b(?:baja|bajar|bajale|reduce|reducir|disminuye|lower|decrease|reduce|turn down|quieter|softer|less volume|menos volumen|mas suave|mas bajo|mas flojo)\b")
_TOO_LOUD = re.compile(r"\b(?:demasiado|muy|too)\s+(?:alto|fuerte|loud|high)\b")
_TOO_QUIET = re.compile(r"\b(?:demasiado|muy|too)\s+(?:bajo|flojo|suave|quiet|low|soft)\b")
_BIG = re.compile(r"\b(?:mucho|muchisimo|bastante|a lot|much|way)\b")
_SMALL = re.compile(r"\b(?:un poco|poquito|poco|algo|slightly|a bit|a little|little)\b")
_MIXED = re.compile(r"(?:,|;|\by\b|\be\b|\band\b|\bpero\b|\bbut\b|\bporque\b|\bbecause\b|\btambien\b|\balso\b|\bademas\b|\bluego\b|\bthen\b|\?)")
_FILLER = {"el", "la", "los", "las", "un", "una", "de", "del", "al", "a", "en", "que", "se", "me", "te", "lo", "le", "es", "esta", "esto", "ese", "esa",
           "pista", "track", "layer", "capa", "volumen", "volume", "of", "the", "it", "its", "bit", "little", "lot", "much", "more", "so", "por", "favor", "please",
           "mas", "muy", "ya", "pon", "ponlo", "ponle", "dale", "give", "make", "para", "con", "como", "poco", "poquito", "algo", "mucho", "bastante", "demasiado", "too"}
_GAIN = re.compile(r"#\s*gain\s+(-?\d+(?:\.\d+)?)(?![\w(.])")


def _norm(s):
    t = unicodedata.normalize("NFKD", str(s or "").lower())
    return "".join(c for c in t if not unicodedata.combining(c))


def _stem(w):
    for suf in ("es", "s"):
        if len(w) > 4 and w.endswith(suf):
            return w[:-len(suf)]
    return w


def _tokens(s):
    return [_stem(w) for w in re.findall(r"[a-z0-9]+", _norm(s)) if len(w) >= 3 and w not in _GENERIC]


def find_track(text, tracks):
    """La única pista que nombra el mensaje (id, o palabras de su nombre con singular/plural y prefijo de 5 letras), o None."""
    tn = _norm(text)
    words = _tokens(text)
    best, best_sc, tie = None, 0, False
    for tr in tracks:
        if not isinstance(tr, dict) or not tr.get("id"):
            continue
        sc = 0
        if re.search(rf"\b{re.escape(str(tr['id']).lower())}\b", tn):
            sc += 10
        nt = _tokens(tr.get("name"))
        for w in nt:
            if any(w == x or (len(w) >= 5 and len(x) >= 5 and (w.startswith(x[:5]) and x.startswith(w[:5]))) for x in words):
                sc += 2 if w not in ("electronic",) else 1
        if sc > best_sc:
            best, best_sc, tie = tr, sc, False
        elif sc == best_sc and sc > 0:
            tie = True
    return None if tie or best_sc == 0 else best


def leftover(t, tr):
    """Palabras del mensaje (ya sin las de dirección) que no son relleno ni el nombre de la pista: si queda alguna, pide otra cosa y decide Maestro."""
    names = {_stem(w) for w in re.findall(r"[a-z0-9]+", _norm(tr.get("name")))} | {str(tr.get("id") or "").lower()}
    left = []
    for w in re.findall(r"[a-z0-9]+", t):
        if w in _FILLER or _stem(w) in names or w in names or _stem(w) in _FILLER:
            continue
        left.append(w)
    return left


def parse(text, session):
    """→ {"track": pista, "dir": 1|-1, "size": small|normal|big} o None si no es una orden de volumen inequívoca."""
    t = _norm(text).strip()
    if not t or len(t.split()) > MAX_WORDS or _MIXED.search(t):
        return None
    t = re.sub(r"[.!¡¿]", " ", t)
    quiet, loud = bool(_TOO_QUIET.search(t)), bool(_TOO_LOUD.search(t))
    t2 = _TOO_LOUD.sub(" ", _TOO_QUIET.sub(" ", t))
    up, down = bool(_UP.search(t2)) or quiet, bool(_DOWN.search(t2)) or loud
    if "volumen" not in t and "volume" not in t and not (up or down):
        return None
    if up == down:   # ninguna dirección, o dos contrarias
        return None
    for rx in (_UP, _DOWN, _TOO_LOUD, _TOO_QUIET):   # «más bajo» es dirección, no la pista «Bajo»
        t = rx.sub(" ", t)
    tr = find_track(t, [x for x in (session or {}).get("tracks") or []])
    if not tr:
        return None
    t = _BIG.sub(" ", _SMALL.sub(" ", t))
    if leftover(t, tr):   # «sube la reverb del bajo», «baja el kick a la izquierda»: no es solo volumen
        return None
    size = "big" if _BIG.search(text and _norm(text)) else "small" if _SMALL.search(_norm(text)) else "normal"
    return {"track": tr, "dir": 1 if up else -1, "size": size}


def _apply(code, factor):
    """Nuevo código con el gain cambiado. Si ya hay un «# gain» numérico lo escala; si no hay ninguno lo añade; si es un patrón → None."""
    ms = list(_GAIN.finditer(code or ""))
    if re.search(r"#\s*gain\s*[(\"<\[$]", code or ""):
        return None, None
    if ms:
        m = ms[-1]
        old = float(m.group(1))
        new = round(max(GAIN_MIN, min(GAIN_MAX, old * factor)), 2)
        return code[:m.start()] + f"# gain {new}" + code[m.end():], (old, new)
    new = round(max(GAIN_MIN, min(GAIN_MAX, 1.0 * factor)), 2)
    return (code or "").rstrip() + f" # gain {new}", (1.0, new)


def command(text, session, lang="es"):
    """Respuesta sin IA con los mismos «cambios» que daría Maestro, o None. Misma forma que router.cmd_* (respuesta, conf, aciertos, regla)."""
    p = parse(text, session)
    if not p:
        return None
    L = (lambda a, b: a if not str(lang or "es").startswith("en") else b)
    tr, tid = p["track"], str(p["track"]["id"])
    name = str(tr.get("name") or tid)
    if isinstance(tr.get("lock"), dict) and any(tr["lock"].values()):
        return ({"mensaje": L(f"La pista {tid} está bloqueada: desbloquéala para cambiar el volumen.", f"Track {tid} is locked: unlock it to change the volume.")}, 1.0, 0, "set-volume")
    step = STEP[p["size"]]
    code, g = _apply(str(tr.get("code") or ""), step if p["dir"] > 0 else 1 / step)
    if code is None or not str(tr.get("code") or "").strip():
        return None   # el gain es un patrón o no hay código: que decida Maestro
    if g[0] == g[1]:
        return ({"mensaje": L(f"«{name}» ya está en el {'máximo' if p['dir'] > 0 else 'mínimo'} de volumen.", f"“{name}” is already at the {'maximum' if p['dir'] > 0 else 'minimum'} volume.")}, 1.0, 0, "set-volume")
    word = L("Subo", "Raising") if p["dir"] > 0 else L("Bajo", "Lowering")
    return ({"mensaje": L(f"{word} el volumen de «{name}» (gain {g[0]:g} → {g[1]:g}). Puedes deshacerlo.", f"{word} the volume of “{name}” (gain {g[0]:g} → {g[1]:g}). You can undo it."),
             "cambios": {"pistas": [{"id": tid, "nombre": name, "tipo": str(tr.get("kind") or ""), "codigo": code}], "eliminar": []}}, 1.0, 1, "set-volume")
