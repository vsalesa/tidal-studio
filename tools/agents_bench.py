#!/usr/bin/env python3
"""Banco de la red de agentes (0.35): ¿el router elige bien, la atribución de quejas acierta y cuánto prompt se ahorra?

  python3 tools/agents_bench.py            # router, atribución y tamaño de prompt (sin IA, determinista)
  python3 tools/agents_bench.py --misses   # y lista los fallos

Puertas del lanzamiento:
  router        ≥ 95 % de aciertos y 0 casos «grandes/enseñanza» mandados a un especialista
  atribución    0 equivocaciones callando y ≥ 75 % resueltas sin preguntar (el chip de una pulsación cubre el resto)
Tamaño de prompt = caracteres del prompt de sistema + sesión que recibe la IA con el Maestro de siempre frente al especialista
(NO son tokens medidos por el proveedor; ÷3,6 es una estimación). Los tokens reales se ven en el Monitor.
"""
import argparse
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "server"))
import agentquality  # noqa: E402
import agents  # noqa: E402
import assistant  # noqa: E402

FIX = os.path.join(ROOT, "tests", "fixtures")
SESSION = {"bpm": 100, "tracks": [{"id": "d1", "name": "Kick", "kind": "percusion", "code": 's "bd*4" # gain 1'},
                                  {"id": "d2", "name": "Bass", "kind": "bajo", "code": 'n "0 ~ 3 5" # s "bass3" # lpf 800'},
                                  {"id": "d3", "name": "Chords", "kind": "armonia", "code": 'n "c\'maj e\'min7" # s "superpiano" # room 0.3'},
                                  {"id": "d4", "name": "Hats", "kind": "percusion", "code": 's "hh*8" # gain 0.8'}]}
CFG = {"agents": {"enabled": True}}


def router_bench(show):
    gold = json.load(open(os.path.join(FIX, "agents_gold.json"), encoding="utf-8"))
    ok = bad_spec = 0
    misses = []
    for g in gold:
        d = agents.route(g["text"], SESSION, CFG)
        got = d.get("specialist") if d["who"] == "specialist" else "maestro"
        if got == g["expect"]:
            ok += 1
        else:
            if g["expect"] == "maestro" and got != "maestro":
                bad_spec += 1
            misses.append((g["text"], g["expect"], got, d.get("reason")))
    n = len(gold)
    print(f"router        {ok}/{n} = {100 * ok / n:.1f} %   (grandes/enseñanza mandados a un especialista: {bad_spec})")
    if show:
        for m in misses:
            print("   ✗", m)
    return 100 * ok / n >= 95 and bad_spec == 0


def attribution_bench(show):
    """Cada caso acepta una lista de resultados válidos («ask» = chip de una pulsación). Métricas:
    sin preguntar y bien · preguntó (válido) · MAL (puerta: 0 equivocaciones callando)."""
    gold = json.load(open(os.path.join(FIX, "agents_attribution_gold.json"), encoding="utf-8"))
    silent = asked = wrong = 0
    misses = []
    for g in gold:
        exp = g["expect"] if isinstance(g["expect"], list) else [g["expect"]]
        with tempfile.TemporaryDirectory() as tmp:
            q = agentquality.Store(os.path.join(tmp, "a.db"))
            for role, tracks, params in g["events"]:
                caller = type("C", (), {"state": {"used": ["haiku"], "escalated": False}})()
                prov = [{"track": t, "params": params, "role": role, "dept": "x", "engine": "haiku"} for t in tracks]
                q.record("r", {"who": "specialist", "specialist": role, "dept": agents.SPECIALISTS[role]["dept"], "confidence": 1, "reason": "rules"}, caller, prov)
            a = q.attribute(g["text"], SESSION, CFG)
            q.db.close()
        got = None if not a["complaint"] else "ask" if a["ask"] else (a["best"] or {}).get("role")
        if got == "ask":
            asked += 1           # preguntar nunca es un error: es el chip de una pulsación
        elif got in exp:
            silent += 1
        else:
            wrong += 1
            misses.append((g["text"], exp, got))
    n = len(gold)
    print(f"atribución    {silent}/{n} sin preguntar y bien ({100 * silent / n:.0f} %) · {asked} con chip · {wrong} mal   (puerta: 0 mal y ≥ 75 % sin preguntar)")
    if show:
        for m in misses:
            print("   ✗", m)
    return wrong == 0 and 100 * silent / n >= 75


def prompt_bench():
    gold = [g for g in json.load(open(os.path.join(FIX, "agents_gold.json"), encoding="utf-8")) if g["expect"] != "maestro"]
    big = spec = n = 0
    for g in gold:
        d = agents.route(g["text"], SESSION, CFG)
        if d["who"] != "specialist":
            continue
        hist = [{"role": "user", "content": g["text"]}]
        system, msgs = assistant.build_messages(hist, SESSION)
        big += len(system) + sum(len(m["content"]) for m in msgs)
        s2, m2 = assistant.build_messages(hist, agents.role_session(SESSION, d))
        spec += len(agents.role_system(d)) + sum(len(m["content"]) for m in m2)
        n += 1
    if n:
        print(f"prompt        Maestro {big // n} car. → especialista {spec // n} car. por petición ({100 - round(100 * spec / big)} % menos; ≈ {round(big / n / 3.6)} → {round(spec / n / 3.6)} tokens de entrada, sin contar skills)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--misses", action="store_true")
    a = ap.parse_args()
    good = router_bench(a.misses) & attribution_bench(a.misses)
    prompt_bench()
    print("PUERTA:", "OK" if good else "NO SUPERADA")
    sys.exit(0 if good else 1)


if __name__ == "__main__":
    main()
