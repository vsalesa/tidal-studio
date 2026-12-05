"""Pasarela semántica (0.28): UN contrato de intención y el orden en que se entiende lo que pides.

Orden, siempre de lo más barato a lo más caro (decisión 3 del plan Maestro v2):
  1. analizador de órdenes exactas (router.exact_command): 0 coste, sin modelo;
  2. modelo local, si está encendido: devuelve el contrato de abajo; solo se actúa sin Claude si es una orden exacta,
     la confianza llega al mínimo y su evidencia está de verdad en tu mensaje;
  3. si nada lo resuelve, sigue el camino de siempre (skills y Claude). Haiku solo sería respaldo, nunca el primer paso.

Contrato (el mismo para el modelo local y para cualquier respaldo):
  {"speech_act": "command|question|creative|chat|memory|other",
   "intents": [{"type": "set_tempo|remove_track|creative|question|other", "args": {...}, "evidence": "texto literal", "confidence": 0-1}],
   "abstain": bool}
"""
import json
import re

import localmodel
import router

SPEECH_ACTS = ("command", "question", "creative", "chat", "memory", "other")
INTENT_TYPES = ("set_tempo", "remove_track", "creative", "question", "other")
EXECUTABLE = ("set_tempo", "remove_track")

SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["speech_act", "intents", "abstain"],
    "properties": {
        "speech_act": {"type": "string", "enum": list(SPEECH_ACTS)},
        "abstain": {"type": "boolean"},
        "intents": {"type": "array", "maxItems": 3, "items": {
            "type": "object", "additionalProperties": False, "required": ["type", "args", "evidence", "confidence"],
            "properties": {"type": {"type": "string", "enum": list(INTENT_TYPES)},
                           "args": {"type": "object", "additionalProperties": False, "properties": {
                               "bpm": {"type": "number"}, "track": {"type": "string"}}},
                           "evidence": {"type": "string"}, "confidence": {"type": "number"}}}}}}

SYSTEM = (
    "You classify one message sent to a music-making assistant. Reply ONLY with JSON for this contract. "
    "speech_act: command = an exact order with no creative choice; creative = asks for music to be made or changed in a way that needs taste; "
    "question = asks how something works; memory = asks to remember a preference; chat = greetings, thanks; other = anything else. "
    "Intent types you may execute: set_tempo (args.bpm = number) and remove_track (args.track = track id such as d3). "
    "Use creative/question/other for everything else, and set abstain=true when unsure or when the message mixes an order with creative work. "
    "evidence must be copied literally from the message. confidence is 0 to 1.\n"
    "Tracks in the song: {tracks}\n"
    'Example: "ponlo a 90 de tempo" -> {"speech_act":"command","abstain":false,"intents":[{"type":"set_tempo","args":{"bpm":90},"evidence":"a 90 de tempo","confidence":0.95}]}\n'
    'Example: "hazme un bajo más funky" -> {"speech_act":"creative","abstain":true,"intents":[{"type":"creative","args":{},"evidence":"un bajo más funky","confidence":0.9}]}')


def validate(raw):
    """El texto del modelo → contrato limpio, o None si no cumple (nunca se confía en él sin comprobarlo)."""
    try:
        d = json.loads(raw) if isinstance(raw, str) else raw
    except ValueError:
        return None
    if not isinstance(d, dict) or d.get("speech_act") not in SPEECH_ACTS or not isinstance(d.get("intents"), list):
        return None
    out = []
    for it in d["intents"][:3]:
        if not isinstance(it, dict) or it.get("type") not in INTENT_TYPES:
            return None
        try:
            conf = max(0.0, min(1.0, float(it.get("confidence", 0))))
        except (TypeError, ValueError):
            return None
        out.append({"type": it["type"], "args": it.get("args") if isinstance(it.get("args"), dict) else {},
                    "evidence": str(it.get("evidence") or "")[:160], "confidence": conf})
    return {"speech_act": d["speech_act"], "intents": out, "abstain": bool(d.get("abstain"))}


_TEMPO_WORD = re.compile(r"\b(?:tempo|bpm|velocidad|speed|pulso)\b", re.I)
_REMOVE_WORD = re.compile(r"\b(?:qu[ií]t\w*|elimin\w*|borr\w*|saca\w*|remove|delete|drop)\b", re.I)


def _norm(s):
    return re.sub(r"\s+", " ", str(s or "").lower()).strip()


def accept(contract, text, session, min_conf):
    """¿Se puede actuar solo con esto? Devuelve (intención, motivo). Una sola orden, confianza suficiente, evidencia
    literal en el mensaje y argumentos válidos en ESTA canción; si no, motivo de rechazo y sigue el camino de siempre."""
    if not contract:
        return None, "contrato no válido"
    if contract["abstain"]:
        return None, "el modelo se abstiene"
    its = contract["intents"]
    if len(its) != 1 or contract["speech_act"] != "command":
        return None, "no es una única orden exacta"
    it = its[0]
    if it["type"] not in EXECUTABLE:
        return None, f"intención «{it['type']}» no ejecutable en local"
    if it["confidence"] < min_conf:
        return None, f"confianza {it['confidence']:.2f} < {min_conf}"
    if not it["evidence"] or _norm(it["evidence"]) not in _norm(text):
        return None, "la evidencia no está en el mensaje"
    a = it["args"]
    if it["type"] == "set_tempo":
        try:
            bpm = float(a.get("bpm"))
        except (TypeError, ValueError):
            return None, "falta el tempo"
        if not 40 <= bpm <= 220:
            return None, "tempo fuera de rango"
        # 0.36.1: un modelo pequeño con esquema JSON estricto rellena bpm (casi siempre 120) aunque no lo pidas. Solo se
        # actúa si el número está escrito en tu mensaje y el mensaje habla de tempo; si no, decide Maestro.
        if not re.search(rf"(?<!\d){int(round(bpm))}(?!\d)", text):
            return None, "el tempo no está escrito en el mensaje"
        if not _TEMPO_WORD.search(text):
            return None, "el mensaje no habla de tempo"
    else:
        tid = str(a.get("track") or "").lower()
        if not re.match(r"^[a-z]\d{1,2}$", tid):
            return None, "pista no válida"
        num = tid[1:]
        if not (re.search(rf"\b{tid}\b", text, re.I) or re.search(rf"\b(?:pista|track)\s{{0,3}}{num}\b", text, re.I)):
            return None, "la pista no está en el mensaje"
        if not _REMOVE_WORD.search(text):
            return None, "el mensaje no pide quitar nada"
    return it, ""


def understand(text, session, cfg):
    """Pregunta al modelo local. Devuelve (contrato|None, info) con ms y motivo; nunca lanza."""
    tracks = ", ".join(f"{t.get('id')}={str(t.get('name') or '')[:24]}" for t in (session or {}).get("tracks") or [] if isinstance(t, dict)) or "none"
    msgs = [{"role": "system", "content": SYSTEM.replace("{tracks}", tracks)}, {"role": "user", "content": str(text)[:400]}]
    try:
        raw, ms = localmodel.RUNTIME.chat(cfg, msgs, schema=SCHEMA)
    except RuntimeError as e:
        return None, {"error": str(e)}
    tin, tout = localmodel.RUNTIME.last_usage
    return validate(raw), {"ms": ms, "model": localmodel.RUNTIME.model_id, "tokens_in": tin, "tokens_out": tout}


def resolve(text, session, cfg, lang="es"):
    """Pasarela completa para un mensaje. Devuelve (respuesta, confianza, aciertos, regla, fuente, traza) o (None, trace)."""
    ex = router.exact_command(text, session, lang)
    if ex:
        return (*ex, "command", {"stage": "parser"})
    if not localmodel.settings(cfg)["enabled"]:
        return None
    contract, info = understand(text, session, cfg)
    trace = {"stage": "local-model", "contract": contract, **info}
    it, why = accept(contract, text, session, float(localmodel.MIN_CONF))
    if not it:
        trace["accepted"], trace["reason"] = False, why
        return {"trace": trace}
    a = it["args"]
    if it["type"] == "set_tempo":
        r = router.cmd_set_tempo(int(float(a["bpm"])), session, lang)
    else:
        r = router.cmd_remove_track(str(a["track"]).lower(), session, lang)
    trace["accepted"] = True
    return (*r, "local-model", trace)
