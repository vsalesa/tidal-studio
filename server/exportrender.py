"""
Exportar a WAV con un render aislado.

La canción NO se graba de lo que suena en directo. En vez de eso:
  1. el GHCi de la línea de tiempo (timeline.py, no suena) calcula todas las notas de cada pista audible
     entre el ciclo 0 y el ciclo n (queryArc, con sus valores tipados);
  2. se escribe la lista de notas (segundos exactos = ciclo / cps) en un archivo;
  3. SuperCollider (supercollider/start_superdirt.scd, orden «exportrender») las programa en órbitas de
     exportación PROPIAS, cuya salida es un bus privado, y graba solo ese bus desde el mismo instante T0
     que el ciclo 0 (misma marca de tiempo OSC: sin silencio al principio, sin recortar el final).
Lo que suene en directo (otras pestañas, teclado MIDI, previsualizaciones, colas de reverb) no entra
y la reproducción en directo no se toca (ni resetCycles, ni setcps, ni hush).

También calcula cuántos ciclos dura la canción entera (el periodo de cada pista según Tidal).
"""
import ast
import bisect
import collections
import math
import operator
import os
import re
import threading
import time
import uuid
import wave

TAIL_BASE = 1.5          # segundos extra tras el último ciclo (reverb, eco)
TAIL_MAX = 8.0
PERIOD_CAP = 512         # el periodo de una pista se busca hasta aquí (ciclos)
PERIOD_WINDOW = 2 * PERIOD_CAP   # ciclos que se consultan para comprobar que se repite
MAX_CYCLES = 999         # tope de ciclos de una exportación (el mismo que el diálogo)
MAX_EVENTS = 600000
CHUNK = 16               # ciclos por consulta al exportar (así no hay límite de 6000 notas)
LENGTH_CHUNK = 64
_Q = 1 << 20             # cuantización de tiempos (potencia de 2: los racionales de Tidal caen justos)

# Pistas con azar: nunca se repiten con un periodo corto, así que no cuentan para la longitud de la canción
RANDOM_RE = re.compile(
    r"(?<![A-Za-z0-9])_?(rand\w*|irand|perlin\w*|choose\w*|wchoose\w*|cycleChoose|degrade\w*|unDegrade\w*|"
    r"sometimes\w*|somecycles\w*|someCycles\w*|shuffle|scramble|randcat|wrandcat)(?![A-Za-z0-9_'])"
    r"|\"[^\"]*[?|][^\"]*\"")


def tr(lang, es, en):
    return en if lang == "en" else es


# ---------------------------------------------------------------- código extra y tempo
_STMT_OK = re.compile(r"^(let\s|import\s|[a-z_][A-Za-z0-9_']*(\s+[a-z_][A-Za-z0-9_']*)*\s*(::|=(?!=)))")
_ACTION = re.compile(r"^(once|hush|panic|asap|d\d+|p\s|only|solo|unsolo|mute|unmute|setcps|resetCycles|all\b|nudgeAll|xfade|jumpIn|clutch)")
_SETCPS = re.compile(r"setcps\s*(\([^\n]*\)|[0-9.]+(?:\s*/\s*[0-9.]+)*)")


def split_extra(extra):
    """Parte el «código extra» en bloques de nivel superior y se queda con los que definen cosas (let, import, f x = …).
    Devuelve (bloques, descartados): las acciones en directo (once, hush, d1 $ …) no se ejecutan en el render."""
    blocks, cur = [], []
    for line in (extra or "").replace("\r\n", "\n").split("\n"):
        if line.strip() == "" or line.lstrip().startswith("--"):
            if cur:
                cur.append(line)
            continue
        if line[0] in " \t" and cur:
            cur.append(line)
        else:
            if cur:
                blocks.append("\n".join(cur).rstrip())
            cur = [line]
    if cur:
        blocks.append("\n".join(cur).rstrip())
    keep, skipped = [], []
    for b in blocks:
        first = b.lstrip()
        if _ACTION.match(first) or not _STMT_OK.match(first):
            skipped.append(first.split("\n")[0][:60])
        else:
            keep.append(b)
    return keep, skipped


_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}


def _arith(expr):
    """Cuenta sencilla (números, + - * / y paréntesis) sin eval: p. ej. "(140/60/4)"."""
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            return -ev(n.operand) if isinstance(n.op, ast.USub) else ev(n.operand)
        raise ValueError("expresión no admitida")
    return ev(ast.parse(expr.strip(), mode="eval"))


def extra_tempo(extra):
    """Si el código extra fija el tempo con setcps <número o cuenta>, devuelve (cps, True); si lo hace con algo que no sabemos
    leer, (None, True); si no lo toca, (None, False)."""
    found = False
    val = None
    for m in _SETCPS.finditer(extra or ""):
        found = True
        expr = m.group(1)
        if re.fullmatch(r"[0-9.()/*+\- \t]+", expr):
            try:
                v = float(_arith(expr))
                if 0.05 < v < 5:
                    val = v
            except Exception:  # noqa: BLE001
                pass
    return val, found


def tempo_warnings(tracks, extra, bpm, lang):
    """Avisos sobre todo lo que puede cambiar el tempo respecto a bpm/60/4. Devuelve (cps, avisos)."""
    cps = (bpm if bpm and bpm > 0 else 120) / 60.0 / 4.0
    warns = []
    v, found = extra_tempo(extra)
    if found:
        if v:
            warns.append(tr(lang, f"El código extra fija el tempo (setcps): se usa {v:.4f} ciclos/s en vez de {cps:.4f}.",
                            f"The extra code sets the tempo (setcps): using {v:.4f} cycles/s instead of {cps:.4f}."))
            cps = v
        else:
            warns.append(tr(lang, "El código extra llama a setcps con una cuenta que no sé leer: se usa el tempo de la canción.",
                            "The extra code calls setcps with an expression I can't read: the song tempo is used."))
    for t in tracks:
        if re.search(r"#\s*cps\b|\|[<>+*]*\s*cps\b", t.get("code") or ""):
            warns.append(tr(lang, f"{t.get('id')} usa «# cps»: Tidal Studio exporta con el tempo de la canción.",
                            f"{t.get('id')} uses «# cps»: Tidal Studio exports at the song tempo."))
    return cps, warns


# ---------------------------------------------------------------- notas
def onsets(events):
    """Solo las notas cuyo arco entero EMPIEZA dentro de lo consultado (como hace Tidal al enviar a SuperDirt)."""
    return [e for e in events if e.get("w0", -1) >= -1e-9 and abs(e["p0"] - e["w0"]) < 1e-9]


def orbit_for(track_id, index, base, count):
    m = re.fullmatch(r"d(\d+)", str(track_id))
    k = int(m.group(1)) - 1 if m else index
    return base + (k % count if count else 0)


def build_schedule(track_events, cps, base_orbit, n_orbits, cycles, order=None):
    """{id: eventos tipados} → lista de notas para SuperCollider, ordenada por instante.
    t = segundos desde el ciclo 0 (ciclo / cps); delta = duración en segundos; orbit = órbita de exportación (base + K-1)."""
    out = []
    ids = order or list(track_events)
    for i, tid in enumerate(ids):
        orb = orbit_for(tid, i, base_orbit, n_orbits)
        for e in onsets(track_events.get(tid, [])):
            if e["w0"] >= cycles - 1e-9:
                continue
            out.append({"t": e["w0"] / cps, "orbit": orb, "cycle": e["w0"], "cps": cps,
                        "delta": (e["w1"] - e["w0"]) / cps, "track": tid, "v": e["v"]})
    out.sort(key=lambda x: (x["t"], x["orbit"]))
    return out


_RESERVED = {"orbit", "cps", "cycle", "delta"}


def _clean(s):
    return re.sub(r"[\t\r\n;=]", "_", str(s))


def event_line(ev):
    """Una nota = una línea de texto separada por tabuladores (más fácil de leer en sclang que JSON):
    segundos, órbita, ciclo, cps, delta, y clave=tipo:valor para cada parámetro."""
    cols = [f"{ev['t']:.6f}", str(int(ev["orbit"])), f"{ev['cycle']:.6f}", f"{ev['cps']:.6f}", f"{ev['delta']:.6f}"]
    for k, (t, val) in sorted(ev["v"].items()):
        if k in _RESERVED:
            continue
        cols.append(f"{_clean(k)}={t}:{_clean(val) if t == 's' else repr(val)}")
    return "\t".join(cols)


def write_events(path, sched):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for ev in sched:
            f.write(event_line(ev) + "\n")
    return len(sched)


def tail_for(sched, cycles, cps):
    """Cola tras el último ciclo: 1.5 s; más si hay reverb/eco (room, delay…) y lo que haga falta para que las notas
    que empiezan al final suenen enteras. Máximo 8 s."""
    tail = TAIL_BASE
    song_end = cycles / cps
    for ev in sched:
        v = ev["v"]
        num = lambda k: v[k][1] if k in v and v[k][0] != "s" else 0.0  # noqa: E731
        if num("room") > 0:
            tail = max(tail, 4.0 if num("size") >= 0.8 or num("room") >= 0.8 else 3.0)
        if num("delay") > 0 or num("delayfeedback") > 0 and num("delaytime") > 0:
            tail = max(tail, 4.0 if num("delayfeedback") >= 0.5 or num("delaytime") >= 0.3 else 3.0)
        dur = max(ev["delta"], num("sustain"), ev["delta"] * num("legato"))
        tail = max(tail, ev["t"] + dur - song_end + 0.2)
    return round(min(tail, TAIL_MAX), 2)


# ---------------------------------------------------------------- periodo de cada pista (longitud de la canción)
def _vkey(v):
    return tuple(sorted((k, t, val if t == "s" else (val if t == "i" else round(val, 5))) for k, (t, val) in v.items()))


def find_period(events, window, cap):
    """Menor P (1..cap) tal que las notas de los ciclos [0, window) se repiten con periodo P. None si no hay."""
    evs = sorted(((round(e["w0"] * _Q), round(e["w1"] * _Q), _vkey(e["v"])) for e in onsets(events)), key=lambda x: x[0])
    if not evs:
        return 1
    starts = [e[0] for e in evs]
    keys = set(evs)
    for p in range(1, min(cap, window // 2) + 1):
        sh = p * _Q
        lim = bisect.bisect_left(starts, (window - p) * _Q)   # notas que empiezan antes de window - P
        first = bisect.bisect_left(starts, sh)                 # notas desde P
        if len(evs) - first != lim:
            continue
        if all((a + sh, b + sh, v) in keys for a, b, v in evs[:lim]):
            return p
    return None


def lcm_all(periods):
    n = 1
    for p in periods:
        n = n * p // math.gcd(n, p)
    return n


def classify(tid, code, events, window, cap):
    if RANDOM_RE.search(code or ""):
        return {"kind": "random"}
    p = find_period(events, window, cap)
    return {"kind": "period", "period": p} if p else {"kind": "exceeds"}


def song_length(infos, cap=PERIOD_CAP):
    """infos {id: {kind, period?}} → {cycles, over, exceeds}. cycles = mcm de los periodos; over = no cabe en una exportación."""
    ps = [i["period"] for i in infos.values() if i.get("kind") == "period"]
    n = lcm_all(ps) if ps else 1
    return {"cycles": n, "over": n > MAX_CYCLES,
            "exceeds": sorted(k for k, i in infos.items() if i.get("kind") == "exceeds"),
            "random": sorted(k for k, i in infos.items() if i.get("kind") == "random")}


# ---------------------------------------------------------------- consulta a Tidal
def query_tracks(tl, tracks, extra, cycles, chunk, lang, progress=None, cancel=None):
    """Pide a Tidal las notas de [0, cycles) de cada pista (en trozos). Devuelve (eventos, errores, avisos, fallo_general).
    Mantiene el cerrojo de la línea de tiempo todo el rato: nadie más usa ese GHCi mientras tanto."""
    events, errors, warns = {}, {}, []
    with tl.lock:
        if not tl._start():
            why = tl.reason or ""
            return {}, {}, [], tr(lang, "No puedo calcular las notas: GHCi con TidalCycles no está disponible" + (f" ({why})" if why else "") + ".",
                                  "I can't compute the notes: GHCi with TidalCycles isn't available" + (f" ({why})" if why else "") + ".")
        blocks, skipped = split_extra(extra)
        errs = tl.define(blocks) if blocks else []
        if errs:
            return {}, {}, [], tr(lang, "El código extra no compila en el render: " + " ".join(errs[:6])[:400],
                                  "The extra code doesn't compile in the render: " + " ".join(errs[:6])[:400])
        if skipped:
            warns.append(tr(lang, "El render no ejecuta estas líneas del código extra (son acciones en directo): " + "; ".join(skipped[:4]),
                            "The render doesn't run these extra-code lines (live actions): " + "; ".join(skipped[:4])))
        total = max(1, len(tracks) * math.ceil(cycles / chunk))
        done = 0
        for t in tracks:
            tid, code = t.get("id", "?"), (t.get("code") or "").strip()
            evs = []
            if code:
                a = 0
                while a < cycles:
                    if cancel and cancel.is_set():
                        return events, errors, warns, "cancel"
                    b = min(cycles, a + chunk)
                    r = tl._ask(code, a, b, timeout=90.0, typed=True)
                    if not r.get("ok"):
                        msg = r.get("error") or "error"
                        errors[tid] = msg
                        evs = None
                        break
                    evs += r["events"]
                    if len(evs) > MAX_EVENTS:
                        errors[tid] = tr(lang, "demasiadas notas", "too many notes")
                        evs = None
                        break
                    a = b
                    done += 1
                    if progress:
                        progress(done / total)
                if tl.proc is None:
                    return events, errors, warns, tr(lang, "El GHCi de la línea de tiempo se ha parado (¿patrón infinito?).",
                                                    "The timeline GHCi stopped (infinite pattern?).")
            if evs is None:
                done += math.ceil(cycles / chunk)
                continue
            events[tid] = evs
            if not code:
                done += math.ceil(cycles / chunk)
    return events, errors, warns, ""


def fmt_track_errors(errors, lang):
    parts = []
    for tid, msg in errors.items():
        first = " ".join(l.strip() for l in str(msg).split("\n") if l.strip())[:220]
        parts.append(f"{tid}: {first}")
    return tr(lang, "Tidal no pudo compilar: ", "Tidal couldn't compile: ") + " | ".join(parts)


# ---------------------------------------------------------------- WAV
def wav_info(path):
    with wave.open(path, "rb") as w:
        return {"frames": w.getnframes(), "rate": w.getframerate(), "channels": w.getnchannels(),
                "width": w.getsampwidth(), "seconds": w.getnframes() / float(w.getframerate() or 1)}


FADE_MIN, FADE_MAX, FADE_FRAC = 2.0, 8.0, 0.15   # fade-out automático: 15 % de la canción, entre 2 y 8 s, solo sobre la cola
FADE_USEFUL_TAIL = 0.25                          # cola mínima (s) para que el fade automático tenga sentido


def auto_fade(song_secs, tail_secs):
    """Fade-out automático: solo sobre la cola real del WAV (lo que hay después del último ciclo), nunca sobre la música.
    Longitud ideal = 15 % de la canción (2-8 s), recortada a la cola. Sin cola útil (< FADE_USEFUL_TAIL) → 0."""
    if tail_secs < FADE_USEFUL_TAIL:
        return 0.0
    return round(min(max(FADE_MIN, min(FADE_MAX, song_secs * FADE_FRAC)), tail_secs), 2)


def resolve_fade(spec, song_secs, total_secs):
    """spec: None/'auto' → automático (solo cola); 0/'off' → sin fade; número → segundos (puede entrar en la música; máx. la mitad del WAV).
    song_secs = ciclos / cps efectivo del render; la cola real = total_secs - song_secs."""
    if spec is None or str(spec).strip().lower() in ("", "auto"):
        return auto_fade(song_secs, total_secs - song_secs)
    if str(spec).strip().lower() in ("off", "none", "no"):
        return 0.0
    f = float(spec)
    if not math.isfinite(f) or f <= 0:
        return 0.0
    return round(min(f, FADE_MAX * 2, total_secs / 2.0), 2)


def wav_fade_out(path, seconds):
    """Baja el volumen del WAV a cero (curva suave) durante sus últimos «seconds» s. Devuelve los segundos aplicados."""
    if seconds <= 0:
        return 0.0
    with wave.open(path, "rb") as r:
        params = r.getparams()
        raw = r.readframes(r.getnframes())
    ch, width, rate, nfr = params.nchannels, params.sampwidth, params.framerate, params.nframes
    n = min(nfr, int(round(seconds * rate)))
    if n < 2 or width not in (1, 2, 3, 4):
        return 0.0
    fs = ch * width
    start = (nfr - n) * fs
    out = bytearray(raw[:start])
    for i in range(n):
        g = 0.5 * (1 + math.cos(math.pi * i / (n - 1)))   # 1 → 0, coseno
        for c in range(ch):
            o = start + i * fs + c * width
            b = raw[o:o + width]
            if width == 1:
                out.append(max(0, min(255, int(round((b[0] - 128) * g)) + 128)))
            else:
                v = int.from_bytes(b, "little", signed=True)
                out += int(round(v * g)).to_bytes(width, "little", signed=True)
    tmp = path + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setparams(params)
        w.writeframes(bytes(out))
    os.replace(tmp, path)
    return round(n / float(rate), 2)


def wav_trim_head(path, frames):
    """Quita los primeros «frames» muestras del WAV (si SuperCollider avisa de un adelanto en la grabación)."""
    if frames <= 0:
        return 0
    with wave.open(path, "rb") as r:
        params = r.getparams()
        r.readframes(frames)
        data = r.readframes(r.getnframes())
    tmp = path + ".tmp"
    with wave.open(tmp, "wb") as w:
        w.setparams(params)
        w.writeframes(data)
    os.replace(tmp, path)
    return frames


# ---------------------------------------------------------------- trabajos en segundo plano
class Jobs:
    """Un trabajo = una consulta de longitud o un render. Se lanza en un hilo y se pregunta por su estado."""

    def __init__(self):
        self.lock = threading.Lock()
        self.jobs = collections.OrderedDict()
        self.render_active = None

    def _new(self, kind):
        jid = uuid.uuid4().hex[:12]
        job = {"id": jid, "kind": kind, "state": "querying", "progress": 0.0, "error": "", "warnings": [],
               "started": time.time(), "cancel": threading.Event()}
        with self.lock:
            self.jobs[jid] = job
            while len(self.jobs) > 20:
                self.jobs.popitem(last=False)
        return job

    def status(self, jid):
        with self.lock:
            job = self.jobs.get(jid)
            if not job:
                return None
            return {k: v for k, v in job.items() if k not in ("cancel", "started", "thread")}

    def cancel(self, jid):
        with self.lock:
            job = self.jobs.get(jid)
        if job:
            job["cancel"].set()
        return bool(job)

    # ----- longitud de la canción
    def start_length(self, tl, tracks, extra, lang):
        job = self._new("length")
        th = threading.Thread(target=self._run_length, args=(job, tl, tracks, extra, lang), daemon=True)
        th.start()
        return job["id"]

    def _run_length(self, job, tl, tracks, extra, lang):
        try:
            evs, errs, warns, fail = query_tracks(tl, tracks, extra, PERIOD_WINDOW, LENGTH_CHUNK, lang,
                                                  progress=lambda f: job.update(progress=round(f, 3)), cancel=job["cancel"])
            job["warnings"] = warns
            if fail:
                job.update(state="error", error=fail)
                return
            infos = {}
            code_of = {t.get("id"): t.get("code") for t in tracks}
            for t in tracks:
                tid = t.get("id")
                if tid in errs:
                    infos[tid] = {"kind": "error", "error": " ".join(str(errs[tid]).split())[:200]}
                else:
                    infos[tid] = classify(tid, code_of.get(tid), evs.get(tid, []), PERIOD_WINDOW, PERIOD_CAP)
            res = song_length(infos)
            job.update(state="done", progress=1.0, tracks=infos, cap=PERIOD_CAP, max_cycles=MAX_CYCLES, **res)
        except Exception as e:  # noqa: BLE001
            job.update(state="error", error=f"{type(e).__name__}: {e}")

    # ----- render
    def start_render(self, tl, engine, rec_dir, tracks, extra, bpm, cycles, name, lang, base_orbit, n_orbits, fade=None):
        """Devuelve (id, None) o (None, error)."""
        with self.lock:
            act = self.render_active
            if act and self.jobs.get(act, {}).get("state") in ("querying", "rendering"):
                return None, tr(lang, "Ya hay una exportación en marcha.", "An export is already running.")
        job = self._new("render")
        with self.lock:
            self.render_active = job["id"]
        job.update(name="", seconds=0.0, cycles=cycles, fade=0.0)
        th = threading.Thread(target=self._run_render, args=(job, tl, engine, rec_dir, tracks, extra, bpm, cycles, name, lang, base_orbit, n_orbits, fade), daemon=True)
        th.start()
        return job["id"], None

    def _run_render(self, job, tl, engine, rec_dir, tracks, extra, bpm, cycles, name, lang, base_orbit, n_orbits, fade=None):
        events_path = ""
        try:
            cps, warns = tempo_warnings(tracks, extra, bpm, lang)
            job["warnings"] = warns
            evs, errs, w2, fail = query_tracks(tl, tracks, extra, cycles, CHUNK, lang,
                                               progress=lambda f: job.update(progress=round(f * 0.3, 3)), cancel=job["cancel"])
            job["warnings"] = warns + w2
            if fail:
                job.update(state="error", error="" if fail == "cancel" else fail)
                return
            if errs:
                job.update(state="error", error=fmt_track_errors(errs, lang))
                return
            sched = build_schedule(evs, cps, base_orbit, n_orbits, cycles, order=[t.get("id") for t in tracks])
            tail = tail_for(sched, cycles, cps)
            dur = cycles / cps + tail
            os.makedirs(rec_dir, exist_ok=True)
            wav = os.path.join(rec_dir, name)
            events_path = os.path.join(rec_dir, name[:-4] + ".events.tsv")
            write_events(events_path, sched)
            job.update(state="rendering", progress=0.3, seconds=round(dur, 2), tail=tail, notes=len(sched))
            ok = engine.export_render(events_path.replace("\\", "/"), wav.replace("\\", "/"), dur)
            if not ok:
                job.update(state="error", error=tr(lang, "No pude hablar con SuperCollider (¿se ha parado el motor?).",
                                                    "Couldn't talk to SuperCollider (did the engine stop?)."))
                return
            t0 = time.time()
            while True:
                res = engine.export_wait(0.5)
                if res is not None:
                    break
                el = time.time() - t0
                job["progress"] = round(0.3 + 0.7 * min(1.0, el / (dur + 3.0)), 3)
                if el > dur + 90 or job["cancel"].is_set():
                    job.update(state="error", error=tr(lang, "SuperCollider no ha terminado la grabación a tiempo.", "SuperCollider didn't finish the recording in time."))
                    return
            if not res.get("ok"):
                job.update(state="error", error=tr(lang, "SuperCollider falló al renderizar: ", "SuperCollider failed to render: ") + str(res.get("error", ""))[:300])
                return
            try:
                info = wav_info(wav)
            except (OSError, wave.Error, EOFError) as e:
                job.update(state="error", error=tr(lang, f"El WAV no se pudo leer: {e}", f"The WAV couldn't be read: {e}"))
                return
            if info["seconds"] < dur - 0.25:
                job.update(state="error", error=tr(lang, f"El WAV es más corto de lo esperado ({info['seconds']:.1f} s de {dur:.1f} s).",
                                                    f"The WAV is shorter than expected ({info['seconds']:.1f} s of {dur:.1f} s)."))
                return
            fade_s = 0.0
            try:
                fade_s = wav_fade_out(wav, resolve_fade(fade, cycles / cps, info["seconds"]))
            except (OSError, wave.Error, EOFError, ValueError) as e:
                job["warnings"] = job["warnings"] + [tr(lang, f"No pude aplicar el fade-out: {e}", f"Couldn't apply the fade-out: {e}")]
            job["fade"] = fade_s
            late = int(res.get("late", 0))
            if late:
                job["warnings"] = job["warnings"] + [tr(lang, f"{late} notas llegaron tarde a SuperCollider (CPU ocupada): el audio puede tener pequeños desajustes.",
                                                        f"{late} notes reached SuperCollider late (busy CPU): the audio may have small timing slips.")]
            job.update(state="done", progress=1.0, name=name, seconds=round(info["seconds"], 2))
        except Exception as e:  # noqa: BLE001
            job.update(state="error", error=f"{type(e).__name__}: {e}")
        finally:
            if events_path:
                try:
                    os.remove(events_path)
                except OSError:
                    pass


JOBS = Jobs()


# ---------------------------------------------------------------- API (app.py solo reenvía)
def clean_request(data, lang):
    """Valida pistas [{id, code}] y código extra. Devuelve (tracks, extra, error)."""
    import guard
    tracks = []
    for t in (data.get("tracks") or [])[:64]:
        if not isinstance(t, dict):
            continue
        tid = str(t.get("id") or "")[:20]
        code = str(t.get("code") or "")[:6000]
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", tid):
            continue
        tracks.append({"id": tid, "code": code})
    extra = str(data.get("extra") or "")[:20000]
    for src in [extra] + [t["code"] for t in tracks]:
        if src.strip():
            ok, why = guard.vet_code(src, "export")
            if not ok:
                return [], "", tr(lang, "Código bloqueado por seguridad: ", "Code blocked for safety: ") + str(why[0] if why else "")
    return tracks, extra, ""


def api_length(data, tl, jobs=None):
    jobs = jobs or JOBS
    lang = data.get("lang")
    tracks, extra, err = clean_request(data, lang)
    if err:
        return {"error": err}, 400
    return {"id": jobs.start_length(tl, tracks, extra, lang)}, 200


def api_start(data, tl, engine, rec_dir, slug, jobs=None):
    """POST /api/export/start {tracks:[{id,code}], extra, bpm, cycles, name, lang}"""
    jobs = jobs or JOBS
    lang = data.get("lang")
    if not engine.export_ready():
        return {"error": tr(lang, "Para exportar hace falta el motor de sonido (SuperCollider con SuperDirt) en marcha; en modo simulación no se puede crear un WAV.",
                            "Exporting needs the sound engine (SuperCollider with SuperDirt) running; simulation mode can't create a WAV.")}, 400
    tracks, extra, err = clean_request(data, lang)
    if err:
        return {"error": err}, 400
    tracks = [t for t in tracks if t["code"].strip()]
    if not tracks:
        return {"error": tr(lang, "No hay ninguna pista que suene (¿todas en silencio?).", "There is no audible track (all muted?).")}, 400
    try:
        cycles = int(float(data.get("cycles") or 0))
        bpm = float(data.get("bpm") or 120)
    except (TypeError, ValueError):
        return {"error": tr(lang, "Ciclos o BPM no válidos.", "Invalid cycles or BPM.")}, 400
    if cycles < 1 or cycles > MAX_CYCLES:
        return {"error": tr(lang, f"Los ciclos deben estar entre 1 y {MAX_CYCLES}.", f"Cycles must be between 1 and {MAX_CYCLES}.")}, 400
    fade = data.get("fade")
    try:
        resolve_fade(fade, 1.0, 100.0)
    except (TypeError, ValueError):
        return {"error": tr(lang, "Fade-out no válido.", "Invalid fade-out.")}, 400
    name = slug(data.get("name") or "cancion") + time.strftime("-%Y%m%d-%H%M%S") + ".wav"
    n_orb = int(getattr(engine, "tracks", 12))
    jid, err = jobs.start_render(tl, engine, rec_dir, tracks, extra, bpm, cycles, name, lang, n_orb + 1, n_orb, fade)
    if err:
        return {"error": err}, 409
    return {"id": jid, "name": name}, 200


def api_status(jid, jobs=None):
    st = (jobs or JOBS).status(jid or "")
    if not st:
        return {"error": "not found"}, 404
    return st, 200
