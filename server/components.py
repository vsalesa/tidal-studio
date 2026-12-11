"""
REGISTRO DE COMPONENTES: una sola ficha por cada widget/control y tarjeta que Maestro puede poner en el chat.

De cada ficha salen, sin escribir nada más:
  1. el texto del prompt de Maestro para los controles (`controls_prompt()`, ya no se escribe a mano en assistant.py);
  2. la validación en el servidor (`validate_controls()`): un control inválido pide UNA corrección a la IA y, si sigue mal,
     se pinta su texto de reserva (`apply_fallbacks()`): nunca se descarta en silencio;
  3. la traducción a A2UI v0.9 (`to_a2ui()`): catálogo básico para lo genérico (deslizador, selector, BPM, opciones A/B)
     y catálogo propio `tidal-studio` para lo nuestro (secuenciador, euclídeo, tarjetas…), cada pieza con texto de reserva;
  4. la lista que enseña Ajustes › Agentes (GET /api/components).
Maestro sigue escribiendo SU JSON de siempre (`controles: [{"tipo": "deslizador", …}]`): el formato guardado en los chats
no cambia. A2UI se genera al pintar. Los valores no viajan en los componentes: se enlazan a rutas del estado de la canción
(/bpm, /pistas/d2/gain, /pistas/d2/code, /master…).

CÓMO AÑADIR UN COMPONENTE (un solo sitio): una llamada a `_component(...)` en la sección «fichas» de este fichero con
nombre (el "tipo" del JSON de Maestro), descripción, propiedades del esquema, `example` y `note` (salen en el prompt),
`line` (en qué línea del prompt), `fallback` (texto de reserva es/en), `renderer` (id del pintor en web/a2ui-adapter.js),
`actions` (nombres de tools.py) y `a2ui` (nombre del componente del catálogo; si es nuevo, una entrada en `_CUSTOM`).
Luego: el pintor en web/a2ui-adapter.js (`FROM_A2UI`) y, si aparece en el prompt, regenerar
tests/fixtures/controls_prompt.txt (python3 tests/test_components.py --update). El resto (prompt, validación,
catálogo, tests de esquema, estado en Ajustes) se deriva solo.
"""
import copy
import json
import re
import threading

import schemalite
import tools

# ------------------------------------------------------------------ parámetros conocidos (espejo de web/controls.js PARAMS; lo vigila un test)
PARAMS = {
    "gain": (0, 1.5, 0.05, 1), "lpf": (100, 12000, 1, 12000), "hpf": (0, 4000, 10, 0), "room": (0, 1, 0.01, 0),
    "size": (0, 1, 0.01, 0.5), "delay": (0, 1, 0.01, 0), "delaytime": (0.0625, 1, 0.0625, 0.25),
    "delayfeedback": (0, 0.95, 0.01, 0.4), "pan": (0, 1, 0.01, 0.5), "speed": (-2, 3, 0.05, 1), "crush": (1, 16, 0.5, 16),
    "shape": (0, 0.9, 0.01, 0), "legato": (0.1, 2, 0.05, 1), "resonance": (0, 0.6, 0.01, 0), "coarse": (1, 32, 1, 1),
}
SELECTOR_PARAMS = list(PARAMS) + ["vowel"]

HEADER = '''- "controles": opcional, 1 a 4 CONTROLES VISUALES que aparecen dentro de tu mensaje para que el alumno ajuste él mismo y vea qué parte del código cambia. Úsalos cuando quiera ajustar algo (volumen, brillo, espacio, eco, velocidad, ritmo, sonido) o cuando crees una pista nueva. Formatos:'''
TARJ_NOTE = ''': TARJETA CONFIGURADORA con TODOS los valores de una pista (patrón, transformaciones con sus números, cada # ajuste, volumen y ecualizador de la pista). "foco" opcional resalta un ajuste. {"tipo": "tarjeta", "pista": "cancion"} es la tarjeta de la canción (tempo, master con ecualizador y volumen de cada pista). Úsala cuando el alumno pida configurar, regular o "una tarjeta" de algo, o cuando quiera ver y tocar todos los valores a la vez.'''
MESA = '''- Mesa de mezcla: cada pista puede tener "mezcla_db" (vol, low, mid, high en dB) y la sesión un "master". Eso NO va en el código de la pista: la app añade # amp y # eqlow/eqmid/eqhigh al sonar. Para cambiar volúmenes o ecualización relativos entre pistas, ofrece la tarjeta de la canción o la de la pista en vez de tocar # gain.'''
PISTA = '''  "pista" debe existir o crearse en esta misma respuesta. En el mensaje, invita a moverlos y a fijarse en el código que cambia.'''

# ------------------------------------------------------------------ fichas
REGISTRY = {}   # nombre (tipo) -> ficha
_STR = {"type": "string"}
_NUM = {"type": "number"}
_TRACK = {"type": "string", "x-track": True}


def _component(name, kind, description, props=None, required=(), example=None, note="", line=None, fallback=("", ""),
               renderer="", actions=(), a2ui="", maestro=True, extra_check=None):
    """kind: control (dentro de "controles"), card (tarjeta) o reply (parte de la respuesta, fuera de "controles")."""
    REGISTRY[name] = {
        "name": name, "kind": kind, "description": description,
        "schema": {"type": "object", "properties": {"tipo": {"const": name}, **(props or {})}, "required": ["tipo", *required]},
        "example": example, "note": note, "line": line, "fallback": {"es": fallback[0], "en": fallback[1]},
        "renderer": renderer, "actions": list(actions), "a2ui": a2ui,
        "maestro": maestro,   # False = ficha reservada: aún no se acepta en "controles"
        "extra_check": extra_check,
    }


def _selector_check(c, path):
    if c.get("que") == "param" and c.get("param") not in SELECTOR_PARAMS:
        return [f'{path}.param = {json.dumps(c.get("param"), ensure_ascii=False)} no es válido con que="param". '
                f'Usa uno de: {", ".join(SELECTOR_PARAMS)}']
    return []


_ETQ = {"etiqueta": _STR, "explica": _STR}
_EXT_ACT = ("track.set_code",)

_component("deslizador", "control", "Barra para que el alumno ajuste un parámetro de una pista y vea cambiar el código.",
           {"pista": _TRACK, "param": {"enum": list(PARAMS)}, "min": _NUM, "max": _NUM, "valor": _NUM, "paso": _NUM, **_ETQ},
           ["pista", "param"],
           {"tipo": "deslizador", "pista": "d1", "param": "lpf", "min": 200, "max": 8000, "valor": 1200, "etiqueta": "Brillo", "explica": "una frase"},
           f'  (param: {", ".join(PARAMS)})', 0,
           ("{etiqueta}: # {param} de {pista} (de {min} a {max})", "{etiqueta}: # {param} on {pista} (from {min} to {max})"),
           "controls.js:controlsHTML", ("track.set_param",), "Slider")
_component("bpm", "control", "Barra del tempo de la canción.", {"min": _NUM, "max": _NUM, "etiqueta": _STR}, [],
           {"tipo": "bpm", "min": 70, "max": 160}, "", 1,
           ("Tempo: cambia el BPM (de {min} a {max})", "Tempo: change the BPM (from {min} to {max})"),
           "controls.js:controlsHTML", ("transport.set_bpm",), "Slider")
_component("selector", "control", "Botones para cambiar el sonido (o un ajuste de texto) de una pista sin tocar el ritmo.",
           {"pista": _TRACK, "que": {"enum": ["sonido", "param"]}, "param": _STR, "opciones": {"type": "array", "items": _STR, "minItems": 1}, **_ETQ},
           ["pista", "opciones"],
           {"tipo": "selector", "pista": "d1", "que": "sonido", "opciones": ["bd", "808bd", "clubkick"], "etiqueta": "Bombo"},
           "  (cambia el sonido sin tocar el ritmo)", 2,
           ("{etiqueta}: opciones {opciones} en {pista}", "{etiqueta}: options {opciones} on {pista}"),
           "controls.js:controlsHTML", ("track.set_code", "track.set_param"), "ChoicePicker", extra_check=_selector_check)
_component("pasos", "control", "Secuenciador por pasos (rejilla de casillas) para una pista con s \"…\" sencillo.",
           {"pista": _TRACK, "pasos": {"enum": [8, 16]}, "sonidos": {"type": "array", "items": _STR}, "explica": _STR}, ["pista"],
           {"tipo": "pasos", "pista": "d1", "pasos": 16, "sonidos": ["bd", "sn", "hh"]},
           '  (secuenciador por pasos; solo para pistas con s "…" sencillo, sin < > ? ( ) /)', 3,
           ("Secuenciador de {pista}: {pasos} pasos con {sonidos}", "Step sequencer for {pista}: {pasos} steps with {sonidos}"),
           "controls.js:controlsHTML", _EXT_ACT, "StepSequencer")
_component("cada", "control", "Cada cuántos compases cambia algo (every N (cambio) $).", {"pista": _TRACK, "explica": _STR}, ["pista"],
           {"tipo": "cada", "pista": "d1"}, " (every N (cambio) $)", 4,
           ("Cada cuántos compases cambia {pista} (every N)", "Every how many bars {pista} changes (every N)"),
           "controls.js:extHTML", _EXT_ACT, "EveryBars")
_component("azar", "control", "Quita golpes al azar (degradeBy) o aplica un cambio a veces (sometimesBy).",
           {"pista": _TRACK, "funcion": {"enum": ["degradeBy", "sometimesBy"]}, "explica": _STR}, ["pista"],
           {"tipo": "azar", "pista": "d1", "funcion": "degradeBy"}, "", 4,
           ("Azar en {pista}: {funcion}", "Randomness on {pista}: {funcion}"), "controls.js:extHTML", _EXT_ACT, "RandomDrop")
_component("swing", "control", "Swing: retrasa las notas a contratiempo (swingBy).", {"pista": _TRACK, "explica": _STR}, ["pista"],
           {"tipo": "swing", "pista": "d2"}, "", 4, ("Swing de {pista}", "Swing on {pista}"), "controls.js:extHTML", _EXT_ACT, "Swing")
_component("euclides", "control", "Ritmo euclídeo: reparte N golpes en M pasos.", {"pista": _TRACK, "explica": _STR}, ["pista"],
           {"tipo": "euclides", "pista": "d3"}, " (bd(3,8))", 4, ("Ritmo euclídeo de {pista}: golpes y pasos", "Euclidean rhythm on {pista}: hits and steps"),
           "controls.js:extHTML", _EXT_ACT, "Euclid")
_component("filtro_mov", "control", "Filtro que sube y baja solo (range … $ slow N sine).",
           {"pista": _TRACK, "param": {"enum": ["lpf", "hpf"]}, "explica": _STR}, ["pista"],
           {"tipo": "filtro_mov", "pista": "d4"}, " (# lpf (range … $ slow 4 sine))", 4,
           ("Filtro que se mueve en {pista}", "Moving filter on {pista}"), "controls.js:extHTML", _EXT_ACT, "MovingFilter")
_component("notas", "control", "Escala y octava de las notas de una pista.", {"pista": _TRACK, "explica": _STR}, ["pista"],
           {"tipo": "notas", "pista": "d5"}, " (escala y octava)", 4, ("Escala y octava de {pista}", "Scale and octave of {pista}"),
           "controls.js:extHTML", _EXT_ACT, "ScaleOctave")
_component("acordes", "control", "Tipo de acorde de una pista.", {"pista": _TRACK, "explica": _STR}, ["pista"],
           {"tipo": "acordes", "pista": "d6"}, " (tipo de acorde)", 4, ("Tipo de acorde de {pista}", "Chord type of {pista}"),
           "controls.js:extHTML", _EXT_ACT, "ChordType")
_component("mezcla", "control", "Volumen y silencio de todas las pistas.", {"etiqueta": _STR}, [],
           {"tipo": "mezcla"}, " (volumen de todas las pistas)", 4, ("Mezcla: volumen de cada pista", "Mix: volume of each track"),
           "controls.js:extHTML", ("track.set_param", "track.mute"), "MixStrips")
_component("tarjeta", "card", "Tarjeta configuradora con todos los valores de una pista, o de la canción (pista: \"cancion\").",
           {"pista": {"type": "string", "x-track": True, "x-track-extra": ["cancion", "song"]}, "foco": _STR}, [],
           {"tipo": "tarjeta", "pista": "d2", "foco": "lpf"}, TARJ_NOTE, 5,
           ("Tarjeta de {pista}: todos sus valores", "Card for {pista}: all its values"),
           "card.js:cardHTML", ("track.set_code", "mix.set", "transport.set_bpm", "track.open_card"), "TrackCard")
MIX_NOTE = ': TARJETA DE MEZCLA enfocada en UNA pista (o en el master con "pista": "master"): fader de volumen con medidor, ecualizador de 3 bandas con su curva, espectro estimado, corte de graves, Solo, A/B contra el antes, Mantener y Deshacer; todo suena en vivo y cambia los mismos valores de la Mezcla. Úsala cuando el alumno hable del NIVEL o del TONO de una pista («el bajo suena fuerte y embarrado», «no se oyen los hats», «está muy apagado», «demasiado brillante»). Si ya sabes cuánto bajar o subir, aplícalo en "mezcla_db" de esa pista y pon la tarjeta para que lo afine él.'
_component("tarjeta_mezcla", "card", "Tarjeta de mezcla dinámica de una pista o del master: volumen con medidor, EQ de 3 bandas con curva, espectro estimado, corte de graves, Solo, A/B, Mantener y Deshacer.",
           {"pista": {"type": "string", "x-track": True, "x-track-extra": ["master", "cancion", "song"]}, "foco": {"enum": ["vol", "eq", "corte"]}}, ["pista"],
           {"tipo": "tarjeta_mezcla", "pista": "d4"}, MIX_NOTE, 6,
           ("Mezcla de {pista}: volumen, ecualizador y corte de graves en la pestaña Mezcla", "Mix of {pista}: volume, EQ and low cut in the Mix tab"),
           "mixcard.js:mixCardHTML", ("mix.set", "track.solo", "track.set_param", "chat.restore_card"), "MixCard")
# Partes de la respuesta que NO van en "controles" (su prompt está en VARIANTS_PROMPT, PLAN_PROMPT…; aquí solo se registran).
_component("opciones", "reply", "Respuestas rápidas (chips).", {"opciones": {"type": "array", "items": _STR}}, [], None, "", None,
           ("Opciones: {opciones}", "Options: {opciones}"), "app.js:renderChat", (), "", maestro=False)
_component("explicacion", "reply", "Desglose del código nuevo trozo a trozo.", {"explicacion": {"type": "array"}}, [], None, "", None,
           ("{explicacion}", "{explicacion}"), "app.js:renderChat", (), "", maestro=False)
_component("variantes", "reply", "Opciones A/B para escuchar sobre la canción y elegir.", {"variantes": {"type": "array", "minItems": 1}}, [],
           None, "", None, ("Opciones: {titulos}", "Options: {titulos}"), "a2ui-adapter.js:renderVariants", ("variants.audition", "variants.pick"), "Card", maestro=False)
_component("sugerencias", "reply", "Ideas de Maestro que se prueban con un clic.", {"sugerencias": {"type": "array"}}, [], None, "", None,
           ("Ideas: {titulos}", "Ideas: {titulos}"), "a2ui-adapter.js:renderIdeas", ("ideas.try", "ideas.keep", "ideas.undo"), "Card", maestro=False)
_component("plan", "reply", "Plan por pasos que el alumno aprueba.", {"plan": {"type": "object"}}, [], None, "", None,
           ("Plan: {titulos}", "Plan: {titulos}"), "plan.js:planHTML", (), "", maestro=False)
_component("descargar", "reply", "Samples que Maestro propone descargar.", {"descargar": {"type": "array"}}, [], None, "", None,
           ("Samples: {titulos}", "Samples: {titulos}"), "fetchcard.js:fetchHTML", (), "", maestro=False)

CONTROL_TYPES = [n for n, c in REGISTRY.items() if c["kind"] in ("control", "card") and c["maestro"]]


# ------------------------------------------------------------------ 1. el prompt de Maestro, generado
def _example_json(c):
    return json.dumps(c["example"], ensure_ascii=False)


def controls_prompt():
    """El bloque «controles» de SYSTEM_PROMPT, generado desde las fichas (misma redacción que el antiguo texto a mano)."""
    lines = [HEADER]
    done = set()
    for c in REGISTRY.values():
        if c["line"] is None or not c["maestro"] or c["line"] in done:
            continue
        done.add(c["line"])
        group = [x for x in REGISTRY.values() if x["line"] == c["line"] and x["maestro"]]
        if len(group) == 1:
            lines.append("  " + _example_json(c) + c["note"])
        else:
            lines.append("  " + ", ".join(_example_json(x) + x["note"] for x in group) + ".")
    lines += [MESA, PISTA]
    return "\n".join(lines)


# ------------------------------------------------------------------ 2. validación en el servidor
_stats_lock = threading.Lock()
STATS = {"repairs": 0, "repairs_ok": 0, "fallbacks": 0, "by_type": {}}


def _bump(key, tipo=None, n=1):
    with _stats_lock:
        STATS[key] += n
        if tipo is not None and key in ("fallbacks", "repairs"):
            t = STATS["by_type"].setdefault(str(tipo)[:30], {"repairs": 0, "fallbacks": 0})
            t[key] += n


def stats():
    with _stats_lock:
        return json.loads(json.dumps(STATS))


def reset_stats():
    with _stats_lock:
        STATS.update(repairs=0, repairs_ok=0, fallbacks=0, by_type={})


def validate_control(c, tracks=None, path="controles[0]"):
    """Errores (en español) de UN control; [] si es válido. tracks=None no comprueba que la pista exista."""
    if not isinstance(c, dict):
        return [f"{path} debe ser un objeto"]
    tipo = c.get("tipo")
    ent = REGISTRY.get(tipo) if isinstance(tipo, str) else None
    if not ent or ent["kind"] == "reply" or not ent["maestro"]:
        return [f'{path}.tipo = {json.dumps(tipo, ensure_ascii=False)} no es válido. Usa uno de: {", ".join(CONTROL_TYPES)}']
    errs = schemalite.validate(c, ent["schema"], {"tracks": tracks}, path)
    if not errs and ent["extra_check"]:
        errs = ent["extra_check"](c, path)
    return errs


def validate_controls(controles, tracks=None):
    """[{index, tipo, errors}] de los controles inválidos (lista vacía = todo bien)."""
    out = []
    for i, c in enumerate(controles or []):
        errs = validate_control(c, tracks, f"controles[{i}]")
        if errs:
            out.append({"index": i, "tipo": c.get("tipo") if isinstance(c, dict) else None, "errors": errs})
    return out


def track_ids(session, reply=None):
    """Pistas válidas para un control: las de la sesión y las que crea esta misma respuesta."""
    ids = {str(t.get("id")) for t in (session or {}).get("tracks") or [] if isinstance(t, dict)}
    for t in ((reply or {}).get("cambios") or {}).get("pistas") or []:
        ids.add(str(t.get("id")))
    return ids


def repair_prompt(bad):
    errs = [e for b in bad for e in b["errors"]]
    return ("Tu respuesta anterior tiene controles inválidos: " + "; ".join(errs[:6]) + ". "
            'Responde de nuevo con UN SOLO objeto JSON válido, igual que antes pero con esos "controles" corregidos '
            "(mismo formato, sin texto fuera del JSON, sin bloques ```).")


def _fmt(tpl, spec):
    class D(dict):
        def __missing__(self, k):
            return ""
    vals = D({k: (", ".join(map(str, v)) if isinstance(v, list) else v) for k, v in spec.items() if v is not None})
    return re.sub(r"\s+", " ", tpl.format_map(vals)).strip(" :")


def fallback_text(spec, lang="es"):
    """Texto de reserva de un control (válido o no): lo que ve el alumno si no se puede pintar el widget."""
    ent = REGISTRY.get(spec.get("tipo")) if isinstance(spec, dict) else None
    lg = "en" if lang == "en" else "es"
    if not ent:
        t = spec.get("etiqueta") if isinstance(spec, dict) else None
        return str(t) if t else ("Control not available" if lg == "en" else "Control no disponible")
    return _fmt(ent["fallback"][lg], spec)


def apply_fallbacks(reply, tracks, lang="es"):
    """Tras el reintento: los controles que siguen inválidos se quitan de reply["controles"] y su texto de reserva se
    añade al mensaje (y a reply["controles_texto"]). Devuelve el informe [{index, tipo, errors, text}]."""
    ctrls = reply.get("controles") or []
    bad = validate_controls(ctrls, tracks)
    if not bad:
        return []
    idx = {b["index"] for b in bad}
    report = [{**b, "text": fallback_text(ctrls[b["index"]], lang)} for b in bad]
    reply["controles"] = [c for i, c in enumerate(ctrls) if i not in idx]
    reply["controles_texto"] = [r["text"] for r in report]
    reply["mensaje"] = (reply.get("mensaje") or "").rstrip() + "\n\n" + "\n".join("· " + r["text"] for r in report)
    for r in report:
        _bump("fallbacks", r["tipo"])
    return report


def note_repair(bad, ok):
    _bump("repairs", (bad[0]["tipo"] if bad else None))
    if ok:
        _bump("repairs_ok")


# ------------------------------------------------------------------ 3. A2UI v0.9
A2UI_VERSION = "v0.9"
CATALOG_ID = "tidal-studio:catalog/1"
_CT = "https://a2ui.org/specification/v0_9/common_types.json"
BASIC_ID = "https://a2ui.org/specification/v0_9/catalogs/basic/catalog.json"
BASIC_COMPONENTS = ["Text", "Image", "Icon", "Video", "AudioPlayer", "Row", "Column", "List", "Card", "Tabs", "Modal",
                    "Divider", "Button", "TextField", "CheckBox", "ChoicePicker", "Slider", "DateTimeInput"]
_DYN_STR = {"$ref": f"{_CT}#/$defs/DynamicString"}
_BIND = {"$ref": f"{_CT}#/$defs/DataBinding"}

# Componentes propios: nombre -> (descripción, propiedades). Todos llevan `fallback` (texto de reserva) obligatorio.
_CUSTOM = {
    "StepSequencer": ("Secuenciador por pasos de una pista (rejilla de casillas).",
                      {"track": {"type": "string"}, "steps": {"type": "integer"}, "sounds": {"type": "array", "items": {"type": "string"}}, "code": _BIND, "explica": _DYN_STR}),
    "EveryBars": ("Cada cuántos compases cambia algo (every N).", {"track": {"type": "string"}, "code": _BIND, "explica": _DYN_STR}),
    "RandomDrop": ("Azar: degradeBy / sometimesBy.", {"track": {"type": "string"}, "function": {"enum": ["degradeBy", "sometimesBy"]}, "code": _BIND, "explica": _DYN_STR}),
    "Swing": ("Swing (swingBy).", {"track": {"type": "string"}, "code": _BIND, "explica": _DYN_STR}),
    "Euclid": ("Ritmo euclídeo (golpes, pasos).", {"track": {"type": "string"}, "code": _BIND, "explica": _DYN_STR}),
    "MovingFilter": ("Filtro que se mueve solo.", {"track": {"type": "string"}, "param": {"enum": ["lpf", "hpf"]}, "code": _BIND, "explica": _DYN_STR}),
    "ScaleOctave": ("Escala y octava.", {"track": {"type": "string"}, "code": _BIND, "explica": _DYN_STR}),
    "ChordType": ("Tipo de acorde.", {"track": {"type": "string"}, "code": _BIND, "explica": _DYN_STR}),
    "MixStrips": ("Tiras de volumen y silencio de todas las pistas.", {"explica": _DYN_STR}),
    "TrackCard": ("Tarjeta configuradora de UNA pista (una sola pieza; la pinta card.js).", {"track": {"type": "string"}, "focus": {"type": "string"}, "code": _BIND}),
    "SongCard": ("Tarjeta de la canción: tempo, master y volumen de cada pista.", {"bpm": _BIND, "focus": {"type": "string"}}),
    "MixCard": ("Tarjeta de mezcla dinámica de una pista o del master (volumen, EQ de 3 bandas, corte de graves, Solo, A/B).",
                {"track": {"type": "string"}, "focus": {"enum": ["vol", "eq", "corte"]}, "mix": _BIND, "code": _BIND}),
}


def a2ui_catalog():
    """Catálogo `tidal-studio` como JSON Schema (la misma forma que el catálogo básico de A2UI). Sus anyComponent
    aceptan los componentes básicos (referencia al catálogo vendido) y los propios."""
    comps = {}
    for name, (desc, props) in _CUSTOM.items():
        comps[name] = {
            "type": "object", "description": desc,
            "allOf": [{"$ref": f"{_CT}#/$defs/ComponentCommon"}, {"$ref": "#/$defs/CatalogComponentCommon"},
                      {"type": "object", "properties": {"component": {"const": name}, "fallback": {**_DYN_STR, "description": "Texto de reserva para pintores que no conocen este catálogo."}, **props},
                       "required": ["component", "fallback"]}],
            "unevaluatedProperties": False,
        }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "$id": "https://a2ui.org/specification/v0_9/catalogs/tidal-studio/catalog.json",
        "title": "Tidal Studio A2UI catalog", "description": "Basic catalog components + Tidal Studio components, each with a text fallback.",
        "catalogId": CATALOG_ID,
        "components": comps,
        "$defs": {
            "CatalogComponentCommon": {"type": "object", "properties": {"weight": {"type": "number"}}},
            "theme": {"type": "object", "additionalProperties": True},
            "anyComponent": {"oneOf": [{"$ref": f"#/components/{n}"} for n in comps] + [{"$ref": f"{BASIC_ID}#/components/{n}"} for n in BASIC_COMPONENTS]},
        },
    }


def _num(v, d):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else d


def _code_param(code, p):
    """Valor de «# p valor» en el código (el último de nivel superior, aproximado) o None."""
    ms = re.findall(rf"#\s*{re.escape(p)}\s+(-?\d+(?:\.\d+)?|\(\s*-\d+(?:\.\d+)?\s*\)|\"[^\"]*\")(?![\w(])", code or "")
    if not ms:
        return None
    v = ms[-1]
    return v[1:-1] if v.startswith('"') else float(re.sub(r"[()\s]", "", v))


def _first_sound(code):
    m = re.search(r'\b(?:s|sound)\s+"([^"]*)"', code or "")
    if not m:
        return ""
    tok = re.split(r"\s+", m.group(1).strip())[0] if m.group(1).strip() else ""
    return re.sub(r"[*:\[\]<>].*$", "", tok.lstrip("["))


def _set(model, path, value):
    cur = model
    parts = [p for p in path.split("/") if p]
    for p in parts[:-1]:
        cur = cur.setdefault(p, {})
    cur[parts[-1]] = value


def song_model(song):
    """Modelo de datos inicial (estado de la canción) para updateDataModel: /bpm, /pistas/<id>/code, /master…"""
    song = song if isinstance(song, dict) else {}
    model = {"bpm": _num(song.get("bpm"), 120), "pistas": {}, "master": song.get("master") or {}}
    for t in song.get("tracks") or []:
        if isinstance(t, dict) and t.get("id"):
            model["pistas"][str(t["id"])] = {"code": str(t.get("code") or ""), "mix": t.get("mix") or {}, "muted": bool(t.get("muted"))}
    return model


def _text(cid, text, variant="body"):
    return {"id": cid, "component": "Text", "text": text, "variant": variant}


def _column(cid, children):
    return {"id": cid, "component": "Column", "children": children}


def _track_path(c, leaf):
    return f"/pistas/{c['pista']}/{leaf}"


def _tr_basic(i, c, model, lang):
    t = c["tipo"]
    wid = f"w{i}"
    comps, kids = [], []
    if t == "deslizador":
        lo, hi, _, d = PARAMS[c["param"]]
        path = _track_path(c, c["param"])
        cur = _code_param((model["pistas"].get(c["pista"]) or {}).get("code"), c["param"])
        _set(model, path, cur if isinstance(cur, float) else _num(c.get("valor"), d))
        sl = {"id": f"{wid}c", "component": "Slider", "min": _num(c.get("min"), lo), "max": _num(c.get("max"), hi), "value": {"path": path}}
    elif t == "bpm":
        sl = {"id": f"{wid}c", "component": "Slider", "min": _num(c.get("min"), 60), "max": _num(c.get("max"), 180), "value": {"path": "/bpm"}}
    else:  # selector
        code = (model["pistas"].get(c["pista"]) or {}).get("code")
        leaf = "sonido" if c.get("que") != "param" else c.get("param")
        cur = _first_sound(code) if leaf == "sonido" else _code_param(code, leaf)
        path = _track_path(c, leaf)
        _set(model, path, [str(cur)] if cur not in (None, "") else [])
        sl = {"id": f"{wid}c", "component": "ChoicePicker", "variant": "mutuallyExclusive", "displayStyle": "chips",
              "options": [{"label": str(o), "value": str(o)} for o in c.get("opciones") or []], "value": {"path": path}}
    if c.get("etiqueta"):
        sl["label"] = str(c["etiqueta"])
    kids.append(sl["id"])
    comps.append(sl)
    if c.get("explica"):
        comps.append(_text(f"{wid}e", str(c["explica"]), "caption"))
        kids.append(f"{wid}e")
    return [_column(wid, kids)] + comps


_CUSTOM_OF = {"pasos": "StepSequencer", "cada": "EveryBars", "azar": "RandomDrop", "swing": "Swing", "euclides": "Euclid",
              "filtro_mov": "MovingFilter", "notas": "ScaleOctave", "acordes": "ChordType", "mezcla": "MixStrips"}


def _tr_custom(i, c, model, lang):
    t = c["tipo"]
    out = {"id": f"w{i}", "fallback": fallback_text(c, lang)}
    if t == "tarjeta":
        song_card = not c.get("pista") or c.get("pista") in ("cancion", "song")
        out["component"] = "SongCard" if song_card else "TrackCard"
        if song_card:
            out["bpm"] = {"path": "/bpm"}
        else:
            out["track"] = c["pista"]
            out["code"] = {"path": _track_path(c, "code")}
        if c.get("foco"):
            out["focus"] = str(c["foco"])[:30]
        return [out]
    if t == "tarjeta_mezcla":
        master = c.get("pista") in ("master", "cancion", "song")
        out.update(component="MixCard", track="master" if master else c["pista"],
                   mix={"path": "/master" if master else _track_path(c, "mix")})
        if not master:
            out["code"] = {"path": _track_path(c, "code")}
        if c.get("foco"):
            out["focus"] = c["foco"]
        return [out]
    out["component"] = _CUSTOM_OF[t]
    ok = _CUSTOM[out["component"]][1]   # solo propiedades que el catálogo declara para ese componente
    if c.get("pista") and "track" in ok:
        out["track"] = c["pista"]
        out["code"] = {"path": _track_path(c, "code")}
    if t == "pasos":
        out["steps"] = int(c.get("pasos") or 16)
        out["sounds"] = [str(s) for s in c.get("sonidos") or []]
    if t == "azar" and c.get("funcion"):
        out["function"] = c["funcion"]
    if t == "filtro_mov" and c.get("param"):
        out["param"] = c["param"]
    if c.get("explica") and "explica" in ok:
        out["explica"] = str(c["explica"])
    return [out]


def to_a2ui(controles, song=None, lang="es", surface_id="maestro-controls"):
    """Controles de Maestro (JSON de siempre) -> lista de mensajes A2UI v0.9: createSurface, updateComponents, updateDataModel.
    Un widget por control, en el mismo orden (el índice i es el w{i}); si un control no es válido se emite su texto de reserva
    (un componente Text), nunca se salta. Los valores van al modelo de datos, no a los componentes."""
    controles = [c for c in (controles or [])]
    if not controles:
        return []
    model = song_model(song)
    comps = []
    for i, c in enumerate(controles):
        if validate_control(c, None, f"controles[{i}]"):
            comps.append(_text(f"w{i}", fallback_text(c, lang)))
            continue
        ent = REGISTRY[c["tipo"]]
        comps += (_tr_basic if ent["a2ui"] in ("Slider", "ChoicePicker") else _tr_custom)(i, c, model, lang)
    root = _column("root", [f"w{i}" for i in range(len(controles))])
    v = A2UI_VERSION
    return [{"version": v, "createSurface": {"surfaceId": surface_id, "catalogId": CATALOG_ID}},
            {"version": v, "updateComponents": {"surfaceId": surface_id, "components": [root] + comps}},
            {"version": v, "updateDataModel": {"surfaceId": surface_id, "path": "/", "value": model}}]


def variants_to_a2ui(variantes, lang="es", surface_id="maestro-variants"):
    """Opciones A/B (catálogo básico): una Card por opción con título, descripción y botones Escuchar/Elegir.
    Los botones disparan los eventos variants.audition / variants.pick (acciones de tools.py)."""
    if not variantes:
        return []
    comps, kids = [], []
    for k, v in enumerate(variantes):
        base = f"o{k}"
        lab = {"audition": "Escuchar" if lang != "en" else "Listen", "pick": "Elegir" if lang != "en" else "Keep"}
        comps += [
            {"id": base, "component": "Card", "child": f"{base}c"},
            _column(f"{base}c", [f"{base}t", f"{base}d", f"{base}b"]),
            _text(f"{base}t", str(v.get("titulo") if v.get("titulo") is not None else "Opción"), "h4"),
            _text(f"{base}d", str(v.get("descripcion") or ""), "caption"),
            {"id": f"{base}b", "component": "Row", "children": [f"{base}ba", f"{base}bp"]},
            {"id": f"{base}ba", "component": "Button", "child": f"{base}ta", "action": {"event": {"name": "variants.audition", "context": {"k": k}}}},
            _text(f"{base}ta", lab["audition"]),
            {"id": f"{base}bp", "component": "Button", "variant": "primary", "child": f"{base}tp", "action": {"event": {"name": "variants.pick", "context": {"k": k}}}},
            _text(f"{base}tp", lab["pick"]),
        ]
        kids.append(base)
    v = A2UI_VERSION
    return [{"version": v, "createSurface": {"surfaceId": surface_id, "catalogId": CATALOG_ID}},
            {"version": v, "updateComponents": {"surfaceId": surface_id, "components": [_column("root", kids)] + comps}}]


def ideas_to_a2ui(ideas, lang="es", surface_id="maestro-ideas"):
    """Ideas de Maestro («sugerencias», catálogo básico): una Card por idea con título, motivo, concepto y botón Probar
    (evento ideas.try). web/a2ui-adapter.js lee de aquí los textos con los que pinta la lista de ideas."""
    if not ideas:
        return []
    comps, kids = [], []
    for k, idea in enumerate(ideas):
        base = f"i{k}"
        comps += [
            {"id": base, "component": "Card", "child": f"{base}c"},
            _column(f"{base}c", [f"{base}t", f"{base}d", f"{base}g", f"{base}b"]),
            _text(f"{base}t", str(idea.get("titulo") or ""), "h4"),
            _text(f"{base}d", str(idea.get("porque") or ""), "caption"),
            _text(f"{base}g", str(idea.get("concepto") or ""), "caption"),
            {"id": f"{base}b", "component": "Button", "child": f"{base}tb", "action": {"event": {"name": "ideas.try", "context": {"k": k}}}},
            _text(f"{base}tb", "Probar" if lang != "en" else "Try"),
        ]
        kids.append(base)
    v = A2UI_VERSION
    return [{"version": v, "createSurface": {"surfaceId": surface_id, "catalogId": CATALOG_ID}},
            {"version": v, "updateComponents": {"surfaceId": surface_id, "components": [_column("root", kids)] + comps}}]


# ------------------------------------------------------------------ 4. lista para Ajustes › Agentes y GET /api/components
def catalog(lang="es"):
    out = []
    for c in REGISTRY.values():
        out.append({"name": c["name"], "kind": c["kind"], "description": c["description"], "schema": c["schema"],
                    "fallback": c["fallback"]["en" if lang == "en" else "es"], "renderer": c["renderer"], "actions": c["actions"],
                    "a2ui": c["a2ui"], "in_prompt": bool(c["maestro"] and c["line"] is not None), "available": c["maestro"]})
    return out


def overview():
    acts = tools.action_catalog()
    return {"components": catalog(), "actions": [{k: a[k] for k in ("name", "description", "kind", "undoable", "needs_confirm")} for a in acts],
            "stats": stats(), "a2ui": {"version": A2UI_VERSION, "catalog": CATALOG_ID, "custom": sorted(_CUSTOM)}}
