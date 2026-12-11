"""
Validador mínimo de JSON Schema (solo la biblioteca estándar) para las especificaciones de widgets y las llamadas
a acciones (`components.py`, `tools.py`). Soporta lo que usamos: type, enum, const, required, properties, items,
minItems, maxItems, minimum, maximum, oneOf, anyOf. Palabras propias (empiezan por x-):
  x-track: true  -> la cadena debe ser el id de una pista existente (ctx["tracks"]); x-track-extra: ["cancion"] añade ids válidos.
Las propiedades que no están en "properties" se aceptan (la IA suele añadir campos extra y no merece un reintento).
`validate()` devuelve una lista de textos en español que se le pueden mandar tal cual a Maestro para que se corrija.
"""

_TYPES = {
    "string": lambda v: isinstance(v, str),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "boolean": lambda v: isinstance(v, bool),
    "array": lambda v: isinstance(v, list),
    "object": lambda v: isinstance(v, dict),
    "null": lambda v: v is None,
}
_NAMES = {"string": "texto", "number": "número", "integer": "número entero", "boolean": "verdadero/falso",
          "array": "lista", "object": "objeto", "null": "nulo"}


def _show(v):
    s = repr(v) if not isinstance(v, str) else f'"{v}"'
    return s if len(s) <= 40 else s[:37] + "..."


def validate(value, schema, ctx=None, path="$"):
    """Lista de errores (vacía = válido)."""
    ctx = ctx or {}
    errs = []
    if "oneOf" in schema or "anyOf" in schema:
        alts = schema.get("oneOf") or schema.get("anyOf")
        if not any(not validate(value, a, ctx, path) for a in alts):
            errs.append(f"{path} no encaja con ninguna de las formas permitidas")
        return errs
    t = schema.get("type")
    if t:
        ts = t if isinstance(t, list) else [t]
        if not any(_TYPES[x](value) for x in ts):
            errs.append(f"{path} debe ser {' o '.join(_NAMES[x] for x in ts)}")
            return errs
    if "const" in schema and value != schema["const"]:
        errs.append(f"{path} debe ser {_show(schema['const'])}")
    if "enum" in schema and value not in schema["enum"]:
        lst = ", ".join(str(x) for x in schema["enum"])
        errs.append(f"{path} = {_show(value)} no es válido. Usa uno de: {lst}")
        return errs
    if isinstance(value, str) and schema.get("x-track"):
        tracks = ctx.get("tracks")
        ok = set(tracks) | set(schema.get("x-track-extra") or []) if tracks is not None else None
        if ok is not None and value not in ok:
            errs.append(f"{path} = {_show(value)} no existe. Usa una pista de la sesión ({', '.join(sorted(tracks)) or 'ninguna'}) "
                        "o créala en esta misma respuesta")
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errs.append(f"{path} = {value} es menor que el mínimo {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errs.append(f"{path} = {value} es mayor que el máximo {schema['maximum']}")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errs.append(f"{path} necesita al menos {schema['minItems']} elemento(s)")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            errs.append(f"{path} admite como mucho {schema['maxItems']} elemento(s)")
        if "items" in schema:
            for i, x in enumerate(value):
                errs += validate(x, schema["items"], ctx, f"{path}[{i}]")
    if isinstance(value, dict):
        for k in schema.get("required") or []:
            if value.get(k) is None:
                errs.append(f'{path}.{k} es obligatorio')
        for k, sub in (schema.get("properties") or {}).items():
            if value.get(k) is not None:
                errs += validate(value[k], sub, ctx, f"{path}.{k}")
    return errs
