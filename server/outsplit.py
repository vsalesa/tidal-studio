"""Cuántos tokens de la salida de Claude son código Tidal y cuántos texto (0.38.2).

Los tokens de salida son lo caro. Para decidir si un «planificador-ejecutor» (Claude da órdenes cortas y lo local escribe el
código) ahorraría de verdad, hace falta saber qué parte de cada respuesta es código. El proveedor solo da el total de tokens
de salida, así que se reparte en proporción a los caracteres: es una estimación, no una medida, y así se rotula.
"""
import json

# claves que escribe el modelo (el servidor añade luego controles, eventos, monitor…, que no cuentan)
MODEL_KEYS = ("mensaje", "explicacion", "reto", "opciones", "paso", "cambios", "sugerencias", "memoria", "estilo")
CODE_KEYS = ("codigo", "code")


def _code_chars(x):
    if isinstance(x, dict):
        return sum(len(v) if k in CODE_KEYS and isinstance(v, str) else _code_chars(v) for k, v in x.items())
    if isinstance(x, list):
        return sum(_code_chars(v) for v in x)
    return 0


def split(reply, tokens_out):
    """→ {"out_code_est": n, "out_text_est": m} (tokens, suman tokens_out) o None si no hay dato."""
    if not isinstance(reply, dict) or not tokens_out:
        return None
    body = {k: reply[k] for k in MODEL_KEYS if k in reply}
    if not body:
        return None
    total = len(json.dumps(body, ensure_ascii=False, separators=(",", ":")))
    if total <= 0:
        return None
    code = min(total, _code_chars(body))
    c = int(round(int(tokens_out) * code / total))
    return {"out_code_est": c, "out_text_est": int(tokens_out) - c}
