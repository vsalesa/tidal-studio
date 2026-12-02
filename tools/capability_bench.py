#!/usr/bin/env python3
"""Banco de las capacidades híbridas (0.29): ¿cuántas peticiones simples se resuelven en local y cuántos tokens se evitan?

  python3 tools/capability_bench.py

Para cada combinación capacidad × género se construye el borrador y se compara con lo MÍNIMO que costaría pedírselo a
Maestro (solo el prompt de sistema, sin skills ni historial: ~4 caracteres por token). Es una cota inferior del ahorro.
Esta máquina NO mide la calidad musical: la puerta «A/B a ciegas» la decide Victor escuchando (ver docs/maestro-v2).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
import assistant  # noqa: E402
import capabilities as C  # noqa: E402

NOUN = {"bass": "bajo", "rhythm": "ritmo", "harmony": "acordes"}


def run():
    base = len(assistant.SYSTEM_PROMPT) // 4
    rows = []
    for g in C.genres():
        for cap, noun in NOUN.items():
            text = f"hazme un {noun} de {g}"
            req = C.detect(text)
            r = C.build(req, {"tracks": []}, "es") if req else None
            rows.append((text, bool(r) and r[4]["status"] == "complete", 0 if r else base))
    ok = sum(1 for _, k, _ in rows if k)
    return {"requests": len(rows), "local_complete": ok, "llm_tokens_per_request_baseline": base,
            "tokens_avoided_min": base * ok, "tokens_used_hybrid": 0}


if __name__ == "__main__":
    r = run()
    print(r)
    sys.exit(0 if r["local_complete"] == r["requests"] else 1)
