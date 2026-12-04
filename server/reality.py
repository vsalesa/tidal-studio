"""Etapa 2 del validador de Maestro (0.35): «realidad», contra las alucinaciones del LLM.

El esquema (etapa 1) solo comprueba la FORMA. Aquí se comprueba que lo que dice el modelo existe y es razonable:
- parámetros de Tidal/SuperDirt (`# lpf 800`) que existen de verdad (lista cerrada); los inventados se piden de nuevo
  o se quitan;
- valores dentro de un rango sensato (se ajustan al límite y se cuenta);
- enlaces: el modelo NO puede inventar URLs; las que escribe en sus textos se quitan (las descargas reales las
  resuelve la app con Freesound/GitHub, nunca el modelo) y cualquier "url"/"descargar" con enlace se descarta;
- código: comillas y paréntesis balanceados (un código roto no llega a la canción).
Todo es determinista y sin red.
"""
import re

# Parámetros reales de Tidal (Sound.Tidal.Params) / SuperDirt que usa Maestro
KNOWN_PARAMS = frozenset("""
s sound n note up midinote octave accelerate gain amp pan speed unit begin end loop legato sustain attack release hold
cut orbit room size dry delay delaytime delayfeedback delayAmp lock shape coarse crush squiz hpf hcutoff hpq hresonance
lpf cutoff lpq resonance bpf bandf bpq bandq djf vowel cps nudge channel offset detune voice semitone slide
distort triode krush kcutoff ring ringf ringdf freeze comb smear scram binshift hbrick lbrick waveloss enhance phaserrate
phaserdepth tremolorate tremolodepth leslie lrate lsize fshift fshiftnote fshiftphase eqlow eqmid eqhigh eqmidf eqmidq
legato pF pI pS pN velocity expression sustainpedal toArg array fadeTime fadeInTime attack decay rel
""".split())

# límite (min, max) razonable de cada parámetro numérico
RANGES = {
    "gain": (0, 1.5), "amp": (0, 1.5), "pan": (0, 1), "room": (0, 1), "size": (0, 1), "dry": (0, 1), "delay": (0, 1),
    "delaytime": (0.0625, 1), "delayfeedback": (0, 0.95), "shape": (0, 0.9), "crush": (1, 16), "coarse": (1, 32),
    "lpf": (20, 20000), "cutoff": (20, 20000), "hpf": (0, 8000), "hcutoff": (0, 8000), "resonance": (0, 0.8),
    "lpq": (0, 0.8), "hpq": (0, 0.8), "legato": (0.05, 4), "speed": (-4, 8), "squiz": (1, 8), "distort": (0, 1),
    "eqlow": (-20, 20), "eqmid": (-20, 20), "eqhigh": (-20, 20), "djf": (0, 1),
}
_PARAM_RE = re.compile(r"#\s*([A-Za-z_]\w*)\s*((?:\(\s*-?[\d.]+\s*\)|-?\d[\d.]*|\"[^\"]*\")?)")
_URL_RE = re.compile(r"(?:https?://|www\.)[^\s)\]>\"']+", re.I)
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\((?:https?://|www\.)[^)\s]+\)", re.I)


def balanced(code):
    """Comillas, paréntesis, corchetes y llaves cerrados (ignorando lo que va entre comillas)."""
    stack, in_str = [], False
    pairs = {")": "(", "]": "[", "}": "{", ">": "<"}
    for ch in str(code or ""):
        if ch == '"':
            in_str = not in_str
        elif not in_str:
            if ch in "([{":
                stack.append(ch)
            elif ch in ")]}":
                if not stack or stack.pop() != pairs[ch]:
                    return False
    return not stack and not in_str


def unknown_params(code):
    seen = []
    for m in _PARAM_RE.finditer(str(code or "")):
        p = m.group(1)
        if p not in KNOWN_PARAMS and p not in seen:
            seen.append(p)
    return seen


def _num(tok):
    try:
        return float(re.sub(r"[()\s]", "", tok))
    except ValueError:
        return None


def clamp_ranges(code, counters):
    """# lpf 50000 → # lpf 20000 (solo valores numéricos sueltos)."""
    def fix(m):
        p, val = m.group(1), m.group(2)
        if p in RANGES and val and not val.startswith('"'):
            v = _num(val)
            if v is not None:
                lo, hi = RANGES[p]
                nv = min(hi, max(lo, v))
                if nv != v:
                    counters["clamped"] += 1
                    s = str(int(nv)) if float(nv).is_integer() else str(nv)
                    return f"# {p} ({s})" if nv < 0 else f"# {p} {s}"
        return m.group(0)
    return _PARAM_RE.sub(fix, str(code or ""))


def strip_unknown(code, counters):
    def fix(m):
        if m.group(1) in KNOWN_PARAMS:
            return m.group(0)
        counters["params_removed"] += 1
        return ""
    return re.sub(r"\s*" + _PARAM_RE.pattern, fix, str(code or "")).strip()


def strip_urls(text, counters, allowed=()):
    """Quita de un texto de la IA los enlaces que no vienen de una búsqueda real (`allowed`)."""
    if not isinstance(text, str) or not text:
        return text

    def keep(u):
        return any(u.startswith(a) for a in allowed)

    def md(m):
        full = m.group(0)
        url = re.search(r"\]\(([^)\s]+)\)", full).group(1)
        if keep(url):
            return full
        counters["urls_removed"] += 1
        return m.group(1)

    t = _MD_LINK_RE.sub(md, text)

    def bare(m):
        if keep(m.group(0)):
            return m.group(0)
        counters["urls_removed"] += 1
        return ""
    return re.sub(r"[ \t]{2,}", " ", _URL_RE.sub(bare, t)).strip()


def _tracks(reply):
    out = list((reply.get("cambios") or {}).get("pistas") or [])
    for key in ("variantes", "sugerencias"):
        for v in reply.get(key) or []:
            out += list((v.get("cambios") or {}).get("pistas") or [])
    return out


def find_issues(reply):
    """Problemas que merece la pena repetir con la IA (no los que se arreglan solos): parámetros inventados y código roto."""
    issues = []
    for p in _tracks(reply):
        code = p.get("codigo") or ""
        unk = unknown_params(code)
        if unk:
            issues.append(f"la pista {p.get('id')} usa parámetros que NO existen en Tidal/SuperDirt: {', '.join(unk)}")
        if not balanced(code):
            issues.append(f"el código de la pista {p.get('id')} tiene comillas o paréntesis sin cerrar")
    return issues[:6]


def fix_reply(reply, allowed_urls=()):
    """Arregla en sitio lo que se puede arreglar sin la IA y devuelve los contadores para el Monitor."""
    c = {"clamped": 0, "params_removed": 0, "urls_removed": 0, "bad_code": 0, "checked": 0}
    for p in _tracks(reply):
        c["checked"] += 1
        code = clamp_ranges(p.get("codigo"), c)
        code = strip_unknown(code, c)
        if not balanced(code):
            c["bad_code"] += 1
            p["_roto"] = True
        p["codigo"] = code

    def clean_changes(ch):
        if ch and ch.get("pistas"):
            ch["pistas"] = [p for p in ch["pistas"] if not p.pop("_roto", False)]

    clean_changes(reply.get("cambios"))
    for key in ("variantes", "sugerencias"):
        keep = []
        for v in reply.get(key) or []:
            clean_changes(v.get("cambios"))
            if key == "variantes" and not (v.get("cambios") or {}).get("pistas") and not (v.get("cambios") or {}).get("bpm"):
                continue  # la opción solo tenía código roto: no se ofrece
            for f in ("descripcion", "porque", "titulo"):
                if f in v:
                    v[f] = strip_urls(v[f], c, allowed_urls)
            keep.append(v)
        if key in reply:
            reply[key] = keep
    for f in ("mensaje", "reto"):
        if f in reply:
            reply[f] = strip_urls(reply[f], c, allowed_urls)
    for e in reply.get("explicacion") or []:
        if isinstance(e, dict) and "explicacion" in e:
            e["explicacion"] = strip_urls(e["explicacion"], c, allowed_urls)
    for d in reply.get("descargar") or []:
        if isinstance(d, dict) and d.pop("url", None) is not None:
            c["urls_removed"] += 1
    return c


def retry_prompt(issues):
    return ("Tu respuesta tiene datos que no son reales: " + "; ".join(issues) + ". Usa SOLO parámetros reales de Tidal/SuperDirt "
            "(gain, pan, lpf, hpf, room, size, delay, delaytime, delayfeedback, speed, shape, crush, coarse, legato, resonance, "
            "attack, release…), con el código bien cerrado. Responde otra vez con UN solo objeto JSON válido, el mismo formato.")
