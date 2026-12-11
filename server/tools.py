"""
Registro de ACCIONES (herramientas) y modelo de EVENTOS (AG-UI nivel 1) de Tidal Studio.

1. ACCIONES. Cada cosa que el usuario hace en una tarjeta de Maestro (mover un parámetro, elegir una opción,
   silenciar…) es una acción con nombre, esquema JSON, `undoable` y `needs_confirm`. El navegador las ejecuta desde
   `web/actions.js` (un único registro con los manejadores); este módulo sirve los esquemas (GET /api/tools) para que
   los botones, el enrutador de reglas, Maestro y los tests usen exactamente las mismas. Los nombres siguen el
   catálogo de UI_TOOLS.md (`track.set_param`, `transport.set_bpm`, `variants.pick`…).
   Para añadir una acción: una llamada a `_action(...)` aquí y el manejador del mismo nombre en `web/actions.js`
   (el test `tests/test_tools.py` comprueba que los dos lados coinciden).

2. EVENTOS. Modelo interno con los nombres del protocolo AG-UI (RUN_STARTED/FINISHED/ERROR, TEXT_MESSAGE_*,
   TOOL_CALL_*, STATE_DELTA y CUSTOM para los widgets). Aún sin SSE: `reply_events()` convierte la respuesta ya
   validada de Maestro en esa lista y se manda dentro de la respuesta de /api/chat (campo `eventos`).
"""
import time
import uuid

import schemalite

# ------------------------------------------------------------------ acciones
PARAM_NAMES = ["gain", "lpf", "hpf", "room", "size", "delay", "delaytime", "delayfeedback", "pan", "speed",
               "crush", "shape", "legato", "resonance", "coarse"]
_ID = {"type": "string", "x-track": True, "description": "id de la pista (d1…d12)"}
_NUM = {"type": "number"}

ACTIONS = {}


def _action(name, description, props, required=(), kind="edit", undoable=True, needs_confirm=False):
    ACTIONS[name] = {
        "name": name, "description": description, "kind": kind,  # edit | view | system
        "undoable": undoable, "needs_confirm": needs_confirm,
        "schema": {"type": "object", "properties": props, "required": list(required)},
    }


_action("track.set_param", "Pone un ajuste «# param valor» de una pista (gain, lpf, room, speed…).",
        {"id": _ID, "param": {"enum": PARAM_NAMES + ["vowel"]}, "value": {"type": ["number", "string"]}}, ["id", "param", "value"])
_action("track.set_code", "Sustituye el código de una pista (editar un valor de la tarjeta, un paso del secuenciador, un sonido…).",
        {"id": _ID, "code": {"type": "string"}}, ["id", "code"])
_action("track.mute", "Silencia o activa una pista.", {"id": _ID, "on": {"type": "boolean"}}, ["id", "on"])
_action("track.solo", "Solo de una pista.", {"id": _ID, "on": {"type": "boolean"}}, ["id", "on"])
_action("track.open_card", "Abre la tarjeta configuradora de una pista.", {"id": _ID}, ["id"], kind="view", undoable=False)
_action("transport.set_bpm", "Cambia el tempo (40 a 220 BPM).", {"bpm": {"type": "number", "minimum": 40, "maximum": 220}}, ["bpm"])
_action("mix.set", "Fader y ecualizador de 3 bandas (dB) de una pista o del master.",
        {"id": {"type": "string", "x-track": True, "x-track-extra": ["master"]}, "vol": _NUM, "low": _NUM, "mid": _NUM, "high": _NUM}, ["id"])
_action("mix.reset", "Deja el volumen y el EQ en 0 dB (una pista, o todas si no hay id).",
        {"id": {"type": "string", "x-track": True, "x-track-extra": ["master"]}}, [], needs_confirm=False)
_action("variants.audition", "Escucha la opción k (A/B) sobre la canción sin aplicarla.",
        {"k": {"type": "integer", "minimum": 0, "maximum": 3}}, ["k"], kind="view", undoable=False)
_action("variants.pick", "Se queda con la opción k de las que ofreció Maestro.",
        {"k": {"type": "integer", "minimum": 0, "maximum": 3}}, ["k"])
_action("ideas.try", "Prueba una idea de Maestro (se puede conservar o deshacer).", {"id": {"type": "string"}}, ["id"])
_action("ideas.keep", "Conserva la idea que se está probando.", {"id": {"type": "string"}}, ["id"])
_action("ideas.undo", "Deshace la idea que se está probando.", {"id": {"type": "string"}}, ["id"])
_action("chat.restore_card", "«Restaurar»: deja la canción como estaba antes de tocar los controles de ese mensaje.",
        {"message": {"type": "integer", "minimum": 0}}, ["message"])


def action_catalog():
    """Lista serializable para GET /api/tools."""
    return [dict(a) for a in ACTIONS.values()]


def validate_call(name, args, track_ids=None):
    """Valida {tool, args} contra el esquema de la acción. Devuelve la lista de errores."""
    a = ACTIONS.get(name)
    if not a:
        return [f'la acción "{name}" no existe. Acciones: {", ".join(sorted(ACTIONS))}']
    return schemalite.validate(args if isinstance(args, dict) else {}, a["schema"], {"tracks": track_ids}, "args")


# ------------------------------------------------------------------ eventos (nombres de AG-UI)
EVENT_TYPES = ("RUN_STARTED", "RUN_FINISHED", "RUN_ERROR", "TEXT_MESSAGE_START", "TEXT_MESSAGE_CONTENT",
               "TEXT_MESSAGE_END", "TOOL_CALL_START", "TOOL_CALL_ARGS", "TOOL_CALL_END", "TOOL_CALL_RESULT",
               "STATE_DELTA", "CUSTOM")


def event(type_, **fields):
    if type_ not in EVENT_TYPES:
        raise ValueError(f"evento desconocido: {type_}")
    return {"type": type_, "timestamp": int(time.time() * 1000), **fields}


def run_started(thread_id, run_id): return event("RUN_STARTED", threadId=thread_id, runId=run_id)
def run_finished(thread_id, run_id, result=None): return event("RUN_FINISHED", threadId=thread_id, runId=run_id, **({"result": result} if result is not None else {}))
def run_error(message, code=None): return event("RUN_ERROR", message=str(message), **({"code": code} if code else {}))
def custom(name, value): return event("CUSTOM", name=name, value=value)


def text_message(message_id, text, role="assistant"):
    return [event("TEXT_MESSAGE_START", messageId=message_id, role=role),
            event("TEXT_MESSAGE_CONTENT", messageId=message_id, delta=text),
            event("TEXT_MESSAGE_END", messageId=message_id)]


def tool_call(call_id, name, args, result=None, parent=None):
    import json
    ev = [event("TOOL_CALL_START", toolCallId=call_id, toolCallName=name, **({"parentMessageId": parent} if parent else {})),
          event("TOOL_CALL_ARGS", toolCallId=call_id, delta=json.dumps(args, ensure_ascii=False)),
          event("TOOL_CALL_END", toolCallId=call_id)]
    if result is not None:
        ev.append(event("TOOL_CALL_RESULT", messageId=f"{call_id}-result", toolCallId=call_id, role="tool",
                        content=json.dumps(result, ensure_ascii=False)))
    return ev


def state_delta(cambios):
    """JSON Patch (RFC 6902) de lo que propone `cambios` sobre el estado de la canción (/bpm, /pistas/<id>/code)."""
    ops = []
    c = cambios or {}
    if c.get("bpm"):
        ops.append({"op": "replace", "path": "/bpm", "value": c["bpm"]})
    for t in c.get("pistas") or []:
        ops.append({"op": "add", "path": f"/pistas/{t['id']}/code", "value": t.get("codigo", "")})
    for i in c.get("eliminar") or []:
        ops.append({"op": "remove", "path": f"/pistas/{i}"})
    return ops


def reply_events(reply, thread_id="", run_id=None, widgets=None):
    """Respuesta de Maestro (ya validada) -> lista de eventos AG-UI.
    `widgets` = [{"component": tipo, "a2ui": [...mensajes...]}] y los avisos de reparación/texto de reserva."""
    run_id = run_id or uuid.uuid4().hex[:12]
    thread_id = thread_id or "chat"
    evs = [run_started(thread_id, run_id)]
    if reply.get("mensaje"):
        evs += text_message(f"{run_id}-m", reply["mensaje"])
    for w in widgets or []:
        evs.append(custom(w.get("event", "widget"), {k: v for k, v in w.items() if k != "event"}))
    delta = state_delta(reply.get("cambios"))
    if delta:
        evs.append(event("STATE_DELTA", delta=delta))
    evs.append(run_finished(thread_id, run_id))
    return evs
