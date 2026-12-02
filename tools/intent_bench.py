#!/usr/bin/env python3
"""Banco de la pasarela (0.28): ¿el modelo local acierta, y sobre todo NO ejecuta lo que no debe?

  python3 tools/intent_bench.py            # usa el modelo local real (necesita motor y modelo instalados)
  python3 tools/intent_bench.py --misses   # y lista los fallos

Métricas de la puerta de 0.28:
  precisión de ejecución = de lo que se ejecutó en local, cuánto era lo esperado (puerta: ≥ 99 %)
  falsas ejecuciones     = se ejecutó algo que debía pasar al flujo normal (puerta: 0)
  cobertura              = de las órdenes exactas, cuántas se resolvieron en local
  latencia p95           = (puerta: ≤ 3 s en CPU)
"""
import argparse
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
import gateway  # noqa: E402
import localmodel  # noqa: E402

GOLD = os.path.join(ROOT, "tests", "fixtures", "intent_gold.json")
SESSION = {"tracks": [{"id": f"d{i}", "name": n} for i, n in enumerate(["kick", "snare", "hats", "bass", "pad", "lead", "fx", "vox"], 1)]}


def decide(text, cfg):
    contract, info = gateway.understand(text, SESSION, cfg)
    it, why = gateway.accept(contract, text, SESSION, float(localmodel.MIN_CONF))
    if not it:
        return None, info.get("ms"), why
    a = it["args"]
    return {"type": it["type"], "value": int(float(a["bpm"])) if it["type"] == "set_tempo" else str(a["track"]).lower()}, info.get("ms"), ""


def run(cfg, gold=None):
    gold = gold or json.load(open(GOLD, encoding="utf-8"))
    ran = ok = false_exec = cmds = hit = 0
    lat, misses = [], []
    for g in gold:
        got, ms, why = decide(g["text"], cfg)
        if ms:
            lat.append(ms)
        if g["expect"]:
            cmds += 1
        if got:
            ran += 1
            if got == g["expect"]:
                ok += 1
                hit += 1
            else:
                false_exec += 1
                misses.append((g["text"], g["expect"], got))
        elif g["expect"]:
            misses.append((g["text"], g["expect"], f"→ flujo normal ({why})"))
    lat.sort()
    p95 = lat[min(len(lat) - 1, int(len(lat) * 0.95))] if lat else None
    return {"n": len(gold), "executed": ran, "precision": round(100 * ok / ran, 1) if ran else 100.0, "false_executions": false_exec,
            "coverage": round(100 * hit / cmds, 1) if cmds else 0.0, "latency_p95_ms": p95, "misses": misses}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--misses", action="store_true")
    args = ap.parse_args()
    cfg = {"local_model": {"enabled": True}}
    if not localmodel.RUNTIME.start(cfg):
        sys.exit("El modelo local no arranca: " + str(localmodel.RUNTIME.error))
    r = run(cfg)
    print({k: v for k, v in r.items() if k != "misses"})
    if args.misses:
        for m in r["misses"]:
            print("  ", m)
    localmodel.RUNTIME.stop()
    sys.exit(0 if r["false_executions"] == 0 and r["precision"] >= 99 else 1)


if __name__ == "__main__":
    main()
