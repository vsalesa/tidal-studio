"""Enrutador por capas de Maestro y monitor RAG (Maestro v2, release 0.14).

Cada petición al chat baja por capas, de la más barata a la más cara, y solo llega al LLM si las de arriba no
bastan:

  1 rules    reglas y respuestas locales (sin LLM): «¿qué canciones mías usan güira?», «mis canciones»…
  2 index    índice de canciones en SQLite (FTS5): canciones tuyas relacionadas con lo que pides
  3 library  tu biblioteca real (samples, instrumentos, loops) leída del disco
  4 skills   conocimiento experto (skills y plugins)
  5 llm      el modelo de IA, solo para lo creativo o ambiguo
  6 validate candados y versión de la canción antes de devolver nada

Todo se puede ajustar en config.json → "router" (y en la ventana Monitor RAG de la app). El monitor guarda las
últimas peticiones con lo que hizo cada capa: si respondió, cuánto tardó, cuántos aciertos, tokens y caché.
"""
import re
import threading
import time
import uuid

import quickcmd
import volume

LAYERS = [
    {"id": "rules", "es": "Reglas locales", "en": "Local rules"},
    {"id": "index", "es": "Índice de canciones (SQLite)", "en": "Song index (SQLite)"},
    {"id": "library", "es": "Tu biblioteca", "en": "Your library"},
    {"id": "skills", "es": "Skills", "en": "Skills"},
    {"id": "local_model", "es": "Modelo local (gratis)", "en": "Local model (free)"},
    {"id": "llm", "es": "LLM", "en": "LLM"},
    {"id": "schema", "es": "Formato (esquema JSON)", "en": "Format (JSON schema)"},
    {"id": "reality", "es": "Realidad (anti-alucinación)", "en": "Reality (anti-hallucination)"},
    {"id": "validate", "es": "Validación (candados)", "en": "Validation (locks)"},
]
LAYER_IDS = [x["id"] for x in LAYERS]

DEFAULT = {
    "local_answers": True,   # capa 1: responder sin LLM lo que se puede responder con datos locales
    "layers": {"index": True, "library": True, "skills": True, "loops": True},
    "max_tokens": 0,         # 0 = automático (1800, o 3500 con opciones/plan)
    "max_candidates": 4,     # opciones como mucho por respuesta (1-4)
    "index_hits": 3,         # pistas de tus canciones que se pasan a Maestro como contexto (0 = ninguna)
    "confidence": 0.8,       # una respuesta local con menos confianza que esto sigue hacia el LLM
}


def config(cfg):
    """Ajustes del enrutador con valores por defecto y límites sanos."""
    r = dict(DEFAULT)
    src = cfg.get("router") if isinstance(cfg.get("router"), dict) else {}
    r["local_answers"] = bool(src.get("local_answers", DEFAULT["local_answers"]))
    layers = dict(DEFAULT["layers"])
    for k, v in (src.get("layers") or {}).items():
        if k in layers:
            layers[k] = bool(v)
    r["layers"] = layers
    r["max_tokens"] = _clamp(src.get("max_tokens", 0), 0, 16000, int)
    if r["max_tokens"] and r["max_tokens"] < 300:
        r["max_tokens"] = 300
    r["max_candidates"] = _clamp(src.get("max_candidates", 4), 1, 4, int)
    r["index_hits"] = _clamp(src.get("index_hits", 3), 0, 10, int)
    r["confidence"] = _clamp(src.get("confidence", 0.8), 0.0, 1.0, float)
    return r


def update(cfg, data):
    """Mezcla en cfg["router"] lo que manda la web (solo claves conocidas)."""
    cur = cfg.get("router") if isinstance(cfg.get("router"), dict) else {}
    cur = dict(cur)
    for k in ("local_answers", "max_tokens", "max_candidates", "index_hits", "confidence"):
        if k in data:
            cur[k] = data[k]
    if isinstance(data.get("layers"), dict):
        cur["layers"] = {**(cur.get("layers") or {}), **{k: bool(v) for k, v in data["layers"].items() if k in DEFAULT["layers"]}}
    cfg["router"] = cur
    cfg["router"] = config(cfg)
    return cfg["router"]


def _clamp(v, lo, hi, typ):
    try:
        return max(lo, min(hi, typ(v)))
    except (TypeError, ValueError):
        return lo


# ---------------------------------------------------------------- capa 1: respuestas locales sin LLM

_SONGS_WITH = [
    re.compile(r"(?:qu[eé]|cu[aá]les)\s+(?:de\s+)?(?:mis\s+)?canciones(?:\s+m[ií]as)?\s+(?:usan|llevan|tienen|suenan con|con)\s+(?:el\s+|la\s+|los\s+|las\s+|un\s+|una\s+)?(?:sonido\s+)?[«\"']?([a-z0-9_]+)", re.I),
    re.compile(r"(?:en\s+)?qu[eé]\s+canciones\s+(?:he\s+usado|uso|us[eé])\s+(?:el\s+|la\s+)?(?:sonido\s+)?[«\"']?([a-z0-9_]+)", re.I),
    re.compile(r"(?:which|what)\s+(?:of\s+)?(?:my\s+)?songs\s+(?:use|have|contain|with)\s+(?:the\s+|a\s+)?(?:sound\s+)?[\"']?([a-z0-9_]+)", re.I),
    re.compile(r"(?:where|in which songs)\s+(?:did\s+i\s+use|do\s+i\s+use)\s+(?:the\s+)?(?:sound\s+)?[\"']?([a-z0-9_]+)", re.I),
]
_MY_SONGS = re.compile(r"^\s{0,3}(?:¿\s{0,3})?(?:qu[eé]\s{1,3}canciones\s{1,3}tengo|mis\s{1,3}canciones|lista(?:r)?\s{1,3}(?:de\s{1,3})?mis\s{1,3}canciones|"
                       r"what\s{1,3}songs\s{1,3}do\s{1,3}i\s{1,3}have|my\s{1,3}songs|list\s{1,3}my\s{1,3}songs)\s{0,3}\??\s{0,3}$", re.I)
_SEARCH = re.compile(r"^\s{0,3}(?:busca(?:r)?\s{1,3}en\s{1,3}mis\s{1,3}canciones|search\s{1,3}my\s{1,3}songs\s{1,3}for)\s{1,3}(.{2,60})$", re.I)


def local_answer(text, index, lang="es"):
    """Respuesta sin LLM si la pregunta es sobre tus propias canciones. Devuelve (respuesta, confianza, aciertos, regla) o None."""
    es = not str(lang or "es").startswith("en")
    L = (lambda a, b: a if es else b)
    t = str(text or "").strip()[:500]  # tope: las regex de abajo no se atascan con texto larguísimo
    if not t or index is None:
        return None
    if _MY_SONGS.match(t):
        songs = index.songs(50)
        if not songs:
            return ({"mensaje": L("Todavía no tengo ninguna canción tuya en el índice: se añaden solas cada vez que guardas.",
                                  "I don't have any of your songs in the index yet: they're added each time you save.")}, 1.0, 0, "my-songs")
        lines = [f"- {s['name'] or L('(sin título)', '(untitled)')} · {int(s['bpm'] or 0)} BPM · "
                 f"{s['n_tracks']} {L('pistas', 'tracks')}" for s in songs[:20]]
        return ({"mensaje": L(f"Tienes {len(songs)} canciones en el índice:\n", f"You have {len(songs)} songs in the index:\n")
                 + "\n".join(lines)}, 1.0, len(songs), "my-songs")
    for rx in _SONGS_WITH:
        m = rx.search(t)
        if m:
            snd = m.group(1).lower()
            hits = index.with_sound(snd, 30)
            if not hits:
                return ({"mensaje": L(f"Ninguna de tus canciones guardadas usa «{snd}».", f"None of your saved songs use «{snd}».")}, 1.0, 0, "songs-with-sound")
            by = {}
            for h in hits:
                by.setdefault(h["song"] or L("(sin título)", "(untitled)"), []).append(f"{h['track_id']} {h['name']}")
            lines = [f"- {song}: {', '.join(tr)}" for song, tr in by.items()]
            return ({"mensaje": L(f"«{snd}» suena en {len(by)} de tus canciones:\n", f"«{snd}» plays in {len(by)} of your songs:\n")
                     + "\n".join(lines)}, 1.0, len(hits), "songs-with-sound")
    m = _SEARCH.match(t)
    if m:
        hits = index.search(m.group(1), 10)
        if not hits:
            return ({"mensaje": L("No encuentro nada parecido en tus canciones.", "I can't find anything like that in your songs.")}, 1.0, 0, "search-songs")
        lines = [f"- {h['song'] or '?'} · {h['track_id']} {h['name']}: {str(h['code'])[:90]}" for h in hits]
        return ({"mensaje": L("Esto es lo que he encontrado en tus canciones:\n", "This is what I found in your songs:\n")
                 + "\n".join(lines)}, 0.9, len(hits), "search-songs")
    return None


# 0.27.2: órdenes exactas que no necesitan ninguna IA: se aplican con los mismos «cambios» que devolvería Maestro
_TEMPO = re.compile(r"^\s{0,3}(?:¿\s{0,3})?(?:(?:pon|poner|cambia|cambiar|sube|baja|ajusta|deja|set|change|make)\s{1,3})?(?:(?:el|la|the)\s{1,3})?"
                    r"(?:tempo|bpm|velocidad|speed)\s{0,3}(?:a|en|to|at|=|:)?\s{0,3}(\d{2,3})(?:\s{0,3}bpm)?\s{0,3}[.!]?\s{0,3}$", re.I)
_TEMPO2 = re.compile(r"^\s{0,3}(?:pon|poner|cambia|set|change)\s{1,3}(?:a|to)?\s{0,3}(\d{2,3})\s{0,3}bpm\s{0,3}[.!]?\s{0,3}$", re.I)
_DELETE = re.compile(r"^\s{0,3}(?:quita|quitar|elimina|eliminar|borra|borrar|remove|delete)\s{1,3}(?:la\s{1,3}|el\s{1,3}|the\s{1,3})?(?:pista\s{1,3}|track\s{1,3})?([a-z]\d{1,2})\s{0,3}[.!]?\s{0,3}$", re.I)


def cmd_set_tempo(bpm, sess, lang="es"):
    L = (lambda a, b: a if not str(lang or "es").startswith("en") else b)
    if sess.get("bpm_lock"):
        return ({"mensaje": L("El tempo está bloqueado: desbloquéalo para cambiarlo.", "The tempo is locked: unlock it to change it.")}, 1.0, 0, "set-tempo")
    return ({"mensaje": L(f"Tempo a {bpm} BPM.", f"Tempo set to {bpm} BPM."), "cambios": {"bpm": bpm, "pistas": [], "eliminar": []}}, 1.0, 1, "set-tempo")


def cmd_remove_track(tid, sess, lang="es"):
    L = (lambda a, b: a if not str(lang or "es").startswith("en") else b)
    tracks = [x for x in sess.get("tracks") or [] if isinstance(x, dict)]
    tr = next((x for x in tracks if str(x.get("id")) == tid), None)
    if not tr:
        return ({"mensaje": L(f"No hay ninguna pista {tid} en la canción.", f"There is no track {tid} in the song.")}, 1.0, 0, "delete-track")
    if isinstance(tr.get("lock"), dict) and any(tr["lock"].values()):   # bloqueo total o de alguna parte
        return ({"mensaje": L(f"La pista {tid} está bloqueada: desbloquéala para quitarla.", f"Track {tid} is locked: unlock it to remove it.")}, 1.0, 0, "delete-track")
    return ({"mensaje": L(f"Quito la pista {tid} ({tr.get('name') or ''}). Puedes deshacerlo.", f"Removing track {tid} ({tr.get('name') or ''}). You can undo it."),
             "cambios": {"pistas": [], "eliminar": [tid]}}, 1.0, 1, "delete-track")


LEARNED_HOOK = None   # Autotune: función (texto, sesión, idioma) -> (respuesta, conf, aciertos, regla) | None


def exact_command(text, session, lang="es"):
    """Orden exacta y sin margen creativo («pon el tempo a 100», «quita la pista d3»): respuesta sin IA con los mismos
    «cambios» que daría Maestro, comprobando antes los candados. Devuelve (respuesta, confianza, aciertos, regla) o None."""
    t = str(text or "").strip()[:500]  # tope: las regex de abajo no se atascan con texto larguísimo
    sess = session or {}
    m = _TEMPO.match(t) or _TEMPO2.match(t)
    if m:
        bpm = int(m.group(1))
        return cmd_set_tempo(bpm, sess, lang) if 40 <= bpm <= 220 else None   # fuera de rango: que decida Maestro
    m = _DELETE.match(t)
    if m:
        return cmd_remove_track(m.group(1).lower(), sess, lang)
    # 0.38.2: sin IA, pista por nombre aproximado: volumen, silenciar/solo, efectos con paso fijo, tempo relativo, elegir opción
    r = volume.command(t, sess, lang) or quickcmd.command(t, sess, lang)
    if r or not LEARNED_HOOK:
        return r
    try:   # Autotune: recetas aprendidas de tu uso y caché de respuestas de enseñanza (0 tokens); un fallo aquí nunca rompe el chat
        return LEARNED_HOOK(t, sess, lang)
    except Exception as e:  # noqa: BLE001
        print(f"[autotune] {e}")
        return None


def index_context(index, text, song_id, n):
    """Capa 2 como contexto: pistas de OTRAS canciones tuyas relacionadas con la petición (para inspirarse, no copiar)."""
    if not index or n <= 0:
        return [], 0
    hits = [h for h in index.search(text, n * 3) if h.get("song_id") != song_id][:n]
    lines = [f"«{h.get('song') or '?'}» {h['track_id']} {h.get('name') or ''} ({h.get('kind') or ''}): {str(h.get('code') or '')[:300]}"
             for h in hits]
    return lines, len(hits)


# ---------------------------------------------------------------- monitor

LOCAL_FALLBACK_TOKENS = 3000   # sin ninguna llamada medida aún: lo que se estima que habría costado una respuesta con IA
CHARS_PER_TOKEN = 3.6          # la misma estimación que knowledge_store.estimate_tokens


def savings(rows):
    """Ahorro del LLM EN TOKENS (0.32). rows = [(layers, answered_by), …] de peticiones terminadas.
    enviados = tokens reales de entrada+salida de las llamadas con IA (medidos por el proveedor);
    evitados = (a) skills recortadas: (caracteres de las skills enteras − los enviados) ÷ 3,6, y
    (b) respuestas locales: tokens medios (reales) de una respuesta con IA por cada una que no la necesitó.
    (a) y (b) son estimaciones («~»). ahorro % = evitados / (enviados + evitados)."""
    sent = 0
    free = 0
    measured = []
    skills_av = 0
    local_n = 0
    for lay, ans in rows:
        llm = lay.get("llm") or {}
        if ans in ("rules", "index"):
            local_n += 1
        elif llm.get("tokens_in") is not None:
            t = (llm.get("tokens_in") or 0) + (llm.get("tokens_out") or 0)
            sent += t
            measured.append(t)
        lm = lay.get("local_model") or {}
        free += (lm.get("tokens_in") or 0) + (lm.get("tokens_out") or 0)   # 0.33: el modelo local no cuesta dinero
        sk = lay.get("skills") or {}
        if sk.get("whole_chars") is not None and sk.get("chars") is not None:
            skills_av += max(0, sk["whole_chars"] - sk["chars"]) / CHARS_PER_TOKEN
    avg = round(sum(measured) / len(measured)) if measured else LOCAL_FALLBACK_TOKENS
    local_av = local_n * avg
    avoided = round(skills_av) + local_av + free
    total = sent + avoided
    return {"sent": sent, "avoided": avoided, "avoided_skills": round(skills_av), "avoided_local": local_av, "free_local_model": free,
            "local_requests": local_n, "avg_llm_tokens": avg, "avg_is_measured": bool(measured),
            "share": round(avoided / total, 3) if total else 0}


TOKEN_LAYERS = ("rules", "index", "library", "skills", "local_model", "llm")


def layer_tokens(lay, ans, avg):
    """Dónde fueron los tokens de UNA petición, por capa (0.32): «local» = resuelto/recortado sin llamada (~estimado) y
    «sent» = viajó en una llamada al LLM. llm: tokens reales del proveedor; skills: lo enviado (~) y lo recortado (~);
    reglas/índice/biblioteca: si respondieron ellas, lo que habría costado la llamada (media real de tus respuestas)."""
    out = {}
    for k in TOKEN_LAYERS:
        x = lay.get(k) or {}
        if k == "llm":
            if x.get("tokens_in") is not None:
                out[k] = {"sent": (x.get("tokens_in") or 0) + (x.get("tokens_out") or 0), "local": 0, "est": False}
        elif k == "local_model":
            if x.get("tokens_in") is not None:
                out[k] = {"sent": 0, "local": (x.get("tokens_in") or 0) + (x.get("tokens_out") or 0), "est": False, "free": True}
        elif k == "skills":
            if x.get("whole_chars") is not None and x.get("chars") is not None:
                out[k] = {"sent": int(x.get("tokens_est") or x["chars"] / CHARS_PER_TOKEN),
                          "local": round(max(0, x["whole_chars"] - x["chars"]) / CHARS_PER_TOKEN), "est": True}
        elif x.get("status") == "hit" or (k == "rules" and ans in ("rules", "index")):
            out[k] = {"sent": 0, "local": avg, "est": True}
    return out


class Monitor:
    """Últimas peticiones con lo que hizo cada capa (para el diagrama en vivo de la app)."""

    def __init__(self, keep=60, on_done=None):
        self.keep = keep
        self.on_done = on_done   # 0.26: el registro persistente recibe cada petición al terminar
        self.items = []
        self.lock = threading.Lock()

    def start(self, text, trace_id=""):
        req = Request(self, text, trace_id)
        with self.lock:
            self.items.append(req)
            del self.items[:-self.keep]
        return req

    def public(self, since=0):
        with self.lock:
            return [r.public() for r in self.items if r.t0 > since][-self.keep:]

    def summary(self):
        with self.lock:
            done = [r for r in self.items if r.done]
        n = len(done)
        local = sum(1 for r in done if r.answered_by in ("rules", "index"))
        toks = sum((x.get("tokens_in") or 0) + (x.get("tokens_out") or 0) for r in done for k, x in r.layers.items() if k != "local_model")
        # Skills a la carta (0.20): caracteres de skills enviados y los que habría costado mandarlas enteras
        sk = [r.layers.get("skills") or {} for r in done]
        sent = sum(x.get("chars") or 0 for x in sk if x.get("whole_chars") is not None)
        whole = sum(x.get("whole_chars") or 0 for x in sk if x.get("whole_chars") is not None)
        # 0.21: tokens ESTIMADOS de skills, segundas llamadas por «mas_skills» (cuentan en el coste total) y respaldos
        est = sum(x.get("tokens_est") or 0 for x in sk)
        follow = sum(1 for x in sk if x.get("extra"))
        fallback = sum(1 for x in sk if x.get("fallback"))
        return {"requests": n, "without_llm": local, "share_without_llm": round(local / n, 3) if n else 0, "tokens": toks,
                "skills_chars": sent, "skills_whole": whole, "skills_saved": round(1 - sent / whole, 3) if whole else 0,
                "skills_tokens_est": est, "skills_followups": follow, "skills_fallbacks": fallback,
                "savings": savings([(r.layers, r.answered_by) for r in done])}


def preview(text, n=300):
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[:n - 1] + "…"


class Request:
    def __init__(self, mon, text, trace_id):
        self.mon = mon
        self.id = uuid.uuid4().hex[:12]
        self.trace = trace_id
        self.text = str(text or "")[:160]
        self.t0 = time.time()
        self.layers = {k: {"status": "idle"} for k in LAYER_IDS}
        self.answered_by = ""
        self.done = False
        self.total_ms = 0
        self._open = {}
        self.trace_steps = []   # 0.27: qué encontró cada paso y de dónde (ids incluidos), para el monitor y el registro

    def begin(self, layer):
        self._open[layer] = time.time()
        with self.mon.lock:
            self.layers[layer] = {**self.layers[layer], "status": "running"}

    def end(self, layer, status="pass", **info):
        """status: hit (respondió) · pass (aportó y siguió) · skip (no hacía falta) · off (desactivada) · error · blocked."""
        t = self._open.pop(layer, None)
        ms = int((time.time() - t) * 1000) if t else 0
        with self.mon.lock:
            cur = self.layers[layer]
            cur.update({k: v for k, v in info.items() if v is not None})
            cur["status"] = status
            cur["ms"] = cur.get("ms", 0) + ms
        if status == "hit" and not self.answered_by:
            self.answered_by = layer
        if layer == "rules":   # el analizador: qué regla (o ninguna) y con qué datos
            self.note("parser", matched=status == "hit", rule=info.get("rule"), source=info.get("source"), conf=info.get("conf"),
                      hits=info.get("hits"), reason=info.get("reason"))

    def record(self, layer, status, ms=0, **info):
        """Capa que se resolvió fuera de begin/end (p. ej. el modelo local, que mide su propio tiempo)."""
        with self.mon.lock:
            cur = self.layers[layer]
            cur.update({k: v for k, v in info.items() if v is not None})
            cur["status"], cur["ms"] = status, cur.get("ms", 0) + int(ms or 0)

    def detail(self, layer, **info):
        """Detalle extra de una capa (regla, fuente, respuesta devuelta) sin cambiar su estado."""
        with self.mon.lock:
            self.layers[layer].update({k: v for k, v in info.items() if v is not None})

    def note(self, kind, **info):
        """Un paso del rastro de recuperación: kind = parser · memories · cases · skills · cache · llm …"""
        with self.mon.lock:
            self.trace_steps.append({"kind": kind, **{k: v for k, v in info.items() if v is not None}})

    def add_tokens(self, layer, tin=0, tout=0, cached=0):
        with self.mon.lock:
            cur = self.layers[layer]
            cur["tokens_in"] = cur.get("tokens_in", 0) + int(tin or 0)
            cur["tokens_out"] = cur.get("tokens_out", 0) + int(tout or 0)
            cur["calls"] = cur.get("calls", 0) + 1
            if cached:
                cur["cached"] = cur.get("cached", 0) + int(cached)

    def add_usage(self, layer, u):
        """Tokens + tiempos de una llamada (llm.take_usage()). Sin streaming no hay tiempos: se quedan sin dato, nunca 0."""
        self.add_tokens(layer, u.get("in"), u.get("out"), u.get("cached"))
        with self.mon.lock:
            cur = self.layers[layer]
            if u.get("ttft_ms") is not None and cur.get("ttft_ms") is None:
                cur["ttft_ms"], cur["first_text_ms"] = u["ttft_ms"], u.get("first_text_ms")
            if u.get("gen_ms"):
                cur["gen_ms"] = cur.get("gen_ms", 0) + int(u["gen_ms"])
                cur["gen_out"] = cur.get("gen_out", 0) + int(u.get("gen_out") or 0)

    def finish(self):
        for layer in list(self._open):
            self.end(layer, "error")
        with self.mon.lock:
            for v in self.layers.values():
                if v["status"] == "idle":
                    v["status"] = "skip"
            self.total_ms = int((time.time() - self.t0) * 1000)
            self.done = True
        if self.mon.on_done:
            self.mon.on_done(self)

    def public(self):
        return {"id": self.id, "trace": self.trace, "text": self.text, "t": round(self.t0, 3), "done": self.done,
                "answered_by": self.answered_by, "total_ms": self.total_ms if self.done else int((time.time() - self.t0) * 1000),
                "layers": {k: dict(v) for k, v in self.layers.items()}, "steps": [dict(x) for x in self.trace_steps]}


# ---------------------------------------------------------------- capa 6: validación en el servidor

def _strip_locked(cambios, locked, bpm_lock, blocked):
    if not isinstance(cambios, dict):
        return cambios
    out = dict(cambios)
    if bpm_lock and out.get("bpm"):
        out.pop("bpm", None)
        blocked.append("bpm")
    if out.get("pistas"):
        keep = []
        for p in out["pistas"]:
            if isinstance(p, dict) and p.get("id") in locked:
                blocked.append(p["id"])
            else:
                keep.append(p)
        out["pistas"] = keep
    if out.get("eliminar"):
        keep = []
        for i in out["eliminar"]:
            if i in locked:
                blocked.append(i)
            else:
                keep.append(i)
        out["eliminar"] = keep
    return out


def validate(reply, session, max_candidates=4):
    """Quita de la respuesta lo que toca pistas BLOQUEADAS enteras o el BPM bloqueado (los candados por partes los
    comprueba la app, que tiene la canción). Devuelve la lista de lo bloqueado. La app vuelve a comprobarlo todo."""
    tracks = [t for t in (session or {}).get("tracks") or [] if isinstance(t, dict)]
    locked = {t.get("id") for t in tracks if isinstance(t.get("lock"), dict) and t["lock"].get("all")}
    bpm_lock = bool((session or {}).get("bpm_lock"))
    blocked = []
    if reply.get("cambios"):
        reply["cambios"] = _strip_locked(reply["cambios"], locked, bpm_lock, blocked)
    if reply.get("variantes"):
        keep = []
        for v in reply["variantes"][:max(1, int(max_candidates or 4))]:
            before = len(blocked)
            v["cambios"] = _strip_locked(v.get("cambios") or {}, locked, bpm_lock, blocked)
            c = v["cambios"]
            # Una opción que solo tocaba cosas bloqueadas se queda vacía: no tiene sentido ofrecerla
            if len(blocked) > before and not (c.get("pistas") or c.get("eliminar") or c.get("bpm")):
                continue
            keep.append(v)
        reply["variantes"] = keep
    return sorted(set(blocked))
