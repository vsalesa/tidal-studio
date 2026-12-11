"""
0.38 [A0] Prompt que cabe en la ventana de contexto del modelo.

Un modelo local con 4-8K de contexto recorta en silencio el principio del prompt (justo las instrucciones). Aquí se
mide cada bloque y, si el total no cabe, se recorta POR ESTE ORDEN:
  1. skills cargadas (system[1:])           -> se acortan por secciones y, si hace falta, se quitan
  2. inventario / estado de la sesión       -> se acorta (las pistas más recientes se quedan; BPM y candados, siempre)
  3. historial de la conversación           -> se quitan los mensajes más antiguos
NUNCA se tocan las instrucciones de Maestro (system[0]) ni el último mensaje del alumno.
Estimación de tokens sin librerías: ~3,2 caracteres por token (español + código).
"""
import providers

CHARS_PER_TOKEN = 3.2
STATE_MARK = "\n\n---\nESTADO DE LA SESIÓN:\n"     # lo pone assistant.build_messages
CUT_SKILLS = "\n[…skills recortadas: no caben en la ventana de contexto de este modelo…]"
CUT_STATE = "\n[…estado de la sesión recortado por la ventana de contexto…]"


def tokens(text):
    return int(len(text or "") / CHARS_PER_TOKEN) + 1 if text else 0


def _cut_skills(text, keep_chars):
    """Se queda con el principio de las skills hasta keep_chars, cortando en un límite de sección o de línea."""
    if keep_chars <= 0:
        return ""
    if len(text) <= keep_chars:
        return text
    head = text[:keep_chars]
    for sep in ("\n## ", "\n# ", "\n\n", "\n"):
        i = head.rfind(sep)
        if i > keep_chars * 0.3:
            head = head[:i]
            break
    return head.rstrip() + CUT_SKILLS


def _cut_state(text, keep_chars):
    """Recorta el estado de la sesión por líneas: las que no empiezan por «- » (BPM, candados, opciones) se quedan,
    de las pistas («- d1 · …») se quedan las últimas que quepan y el código largo de cada una se acorta."""
    if len(text) <= keep_chars:
        return text
    lines = text.split("\n")
    fixed = [l for l in lines if not l.startswith("- ")]
    tracks = [l for l in lines if l.startswith("- ")]
    room = keep_chars - sum(len(l) + 1 for l in fixed) - len(CUT_STATE)
    kept = []
    for l in reversed(tracks):
        l = l if len(l) <= 240 else l[:240] + "…"
        if room - len(l) - 1 < 0:
            break
        room -= len(l) + 1
        kept.append(l)
    kept.reverse()
    out = fixed[:1] + kept + fixed[1:]
    return "\n".join(out) + CUT_STATE


def fit(cfg, system, messages, max_tokens, provider=None, window=None):
    """(system, messages, informe). `system` es un texto o la lista [instrucciones, skills]. No modifica lo recibido."""
    window = window or providers.context_window(cfg, provider)
    parts = [x for x in (system if isinstance(system, (list, tuple)) else [system]) if x]
    core = parts[0] if parts else ""
    skills = "".join(parts[1:])
    msgs = [dict(m) for m in messages]
    state = ""
    user_text = ""
    if msgs and msgs[-1].get("role") == "user" and isinstance(msgs[-1].get("content"), str):
        user_text, sep, state = msgs[-1]["content"].partition(STATE_MARK)
        if not sep:
            state = ""
    last = msgs[-1] if msgs else {"content": ""}
    hist = msgs[:-1]
    avail = window - int(max_tokens) - max(200, window // 33)

    def sizes():
        return {"core": tokens(core), "skills": tokens(skills), "state": tokens(state),
                "history": sum(tokens(str(m.get("content", ""))) for m in hist), "user": tokens(user_text if state else str(last.get("content", "")))}

    before = sizes()
    rep = {"window": window, "available": max(avail, 0), "before": before, "trimmed": False, "dropped_messages": 0, "over": False}
    over = sum(before.values()) - avail
    if over > 0:
        rep["trimmed"] = True
        if skills:                                             # 1. skills
            keep = max(0, int((before["skills"] - over) * CHARS_PER_TOKEN))
            skills = _cut_skills(skills, keep)
            over = sum(sizes().values()) - avail
        if over > 0 and state:                                 # 2. inventario / estado
            keep = max(300, int((tokens(state) - over) * CHARS_PER_TOKEN))
            state = _cut_state(state, keep)
            over = sum(sizes().values()) - avail
        while over > 0 and hist:                               # 3. historial: lo más antiguo primero
            hist.pop(0)
            rep["dropped_messages"] += 1
            over = sum(sizes().values()) - avail
        while hist and hist[0].get("role") != "user":
            hist.pop(0)
            rep["dropped_messages"] += 1
        rep["over"] = over > 0                                 # instrucciones + mensaje solos ya no caben: se envía igual
    if not rep["trimmed"]:
        rep["after"] = before
        return system, messages, rep
    rep["after"] = sizes()
    new_last = dict(last, content=(user_text + STATE_MARK + state) if state else last.get("content", ""))
    new_system = [core, skills] if isinstance(system, (list, tuple)) else core
    return new_system, hist + [new_last] if msgs else hist, rep
