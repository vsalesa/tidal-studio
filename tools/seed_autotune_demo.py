#!/usr/bin/env python3
"""Seed a demo data set for the Autotune screens (screenshots and manual tests).

Usage: tools/seed_autotune_demo.py <data-dir>     then start the studio with TIDAL_STUDIO_USERDATA=TIDAL_STUDIO_DATA=<data-dir>.
It writes, with the real server modules and relative to "now": 33 days of requests in the ledger (the remote AI is needed less and less,
tokens drop after v14), agent feedback, parameter versions v1..v14 (autotune / you / undo authors), tune changes in every state
(proposed, observing, kept with sparkline, reverted, rejected by the gate, muted) and a few runs. Deterministic (fixed seed).
"""
import json
import os
import random
import sys
import time
import uuid

data = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "autotune-demo-data")
os.makedirs(data, exist_ok=True)
os.environ["TIDAL_STUDIO_USERDATA"] = os.environ["TIDAL_STUDIO_DATA"] = data
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import agentquality  # noqa: E402
import ledger  # noqa: E402
import paramversions  # noqa: E402
import paths  # noqa: E402
import tunables  # noqa: E402
import tunechanges  # noqa: E402

DAY = 86400
NOW = time.time()
rnd = random.Random(38)
APP = "0.38.4"
cfg = {"provider": "anthropic", "anthropic": {"api_key": "sk-ant-demo"}, "autotune": {"mode": "approval", "llm": "haiku", "notify": "balanced", "muted": ["R5", f"limits.lm_timeout|{int(NOW + 20 * DAY)}"]}}

# ---- parameter versions (backdated): (days ago, author, message, key, value)
pv = paramversions.init(paths.AUTOTUNE_DB, APP)
tunables.set(cfg, "limits.skills_loaded", 3)
steps = [(33, "migration", "baseline", None, None), (26, "R5", "skills loaded", "limits.skills_loaded", 2), (22, "user", "", "limits.lm_conf", 0.75),
         (19, "undo", "undo R5", "limits.skills_loaded", 3), (14, "R3", "max tokens", "router.max_tokens", 1800), (10, "user", "", "limits.lm_conf", 0.7),
         (6, "R3", "max tokens", "router.max_tokens", 540), (3, "user", "back to automatic", "router.max_tokens", 0)]
LIVE_V = {}
for ago, author, msg, key, val in steps:
    if key and val is not None:
        tunables.set(cfg, key, val)
    v = pv.record_cfg(cfg, author, msg) or pv.current()
    pv.db.execute("UPDATE param_versions SET ts=? WHERE n=?", (NOW - ago * DAY, v["n"]))
    pv.db.commit()
    LIVE_V[ago] = v["n"]
pv.label(pv.current_n(), "good for latin")
vers = [(NOW - a * DAY, n) for a, n in sorted(LIVE_V.items(), reverse=True)]

def version_at(ts):
    cur = 0
    for t, n in vers:
        if ts >= t:
            cur = n
    return cur

# ---- ledger + agent events
led = ledger.Ledger(paths.EXECUTIONS_DB, APP)
ag = agentquality.Store(paths.AGENTS_DB)
ROLES = ["bombo_caja", "bajo", "acordes", "melodia", "efectos", "volumen"]
n_req = 0
with led.lock, led.db, ag.lock, ag.db:
    for d in range(33, -1, -1):
        for _ in range(rnd.randint(36, 60)):
            ts = NOW - d * DAY - rnd.uniform(0, DAY * 0.9)
            if ts > NOW - 60:
                continue
            prog = (33 - d) / 33.0
            r = rnd.random()
            remote_p = 0.80 - 0.14 * prog
            engine = "claude" if r < remote_p else ("local" if r < remote_p + 0.15 + 0.1 * prog else "rules")
            v = version_at(ts)
            after14 = d <= 14
            tout = int((900 if not after14 else 330) * rnd.uniform(0.7, 1.25))
            tin = int((3000 if not after14 else 2300) * rnd.uniform(0.8, 1.2))
            slow = rnd.random() < (0.26 if not after14 else 0.08)
            total = int(rnd.uniform(28000, 46000) if slow and engine == "claude" else rnd.uniform(1500, 12000))
            rid = uuid.uuid4().hex[:12]
            lay = {"claude": {"llm": {"status": "hit", "calls": 1, "tokens_in": tin, "tokens_out": tout}}, "local": {"local_model": {"status": "hit", "ttft_ms": 90}},
                   "rules": {"rules": {"status": "hit", "rule": "set-tempo"}}}[engine]
            led.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers,steps,local_ms,ttft_ms,gen_out,outcome,param_version) "
                           "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                           (rid, ts, APP if d < 8 else "0.38.1", "demo", "rules" if engine == "rules" else "llm", total, 1 if engine == "claude" else 0,
                            tin if engine == "claude" else None, tout if engine == "claude" else None, 0, "claudecode" if engine == "claude" else ("local" if engine == "local" else None),
                            json.dumps(lay), "[]", 0, rnd.randint(400, 1400) if engine != "rules" else None, tout if engine == "claude" else None, "ok", v))
            n_req += 1
            if engine != "rules":
                eid = uuid.uuid4().hex[:12]
                ag.db.execute("INSERT INTO events(id,ts,request_id,role,dept,engine,who,schema_ok,applied) VALUES(?,?,?,?,?,?,?,?,1)",
                              (eid, ts, rid, rnd.choice(ROLES), "ritmo", "haiku" if engine == "claude" else "local", "specialist", 1))
                kind = "accept" if rnd.random() < 0.9 else "undo"
                ag.db.execute("INSERT INTO feedback VALUES(?,?,?,?,?,?,?)", (uuid.uuid4().hex[:12], ts + 5, eid, "bombo_caja", "haiku", kind, ""))

# ---- tune changes
tc = tunechanges.Store(paths.AUTOTUNE_DB)
def add(title_en, title_es, key, old, new, rule, status, risk, ago, ev=None, expl="", exp="", reason=None, observe=None, version=None, result=None, kind="change"):
    cid = tc.add(key, old, new, rule, evidence=ev or [], explanation=expl, expected=exp, risk=risk, status=status, kind=kind, title_en=title_en, title_es=title_es,
                 ts=NOW - ago * DAY, reason=reason, observe=observe, app_version=APP)
    kw = {}
    if version:
        kw["version"] = version
    if result:
        kw["result"] = result
    if status in ("kept", "reverted"):
        kw["resolved_ts"] = NOW - (ago - 1) * DAY
    if kw:
        tc.update(cid, **kw)
    return cid
sp = [0.78, 0.79, 0.78, 0.8, 0.79, 0.84, 0.88, 0.89, 0.88, 0.9, 0.89, 0.91]
add("Trim max tokens to 540", "Recortar el máximo de tokens a 540", "router.max_tokens", 1800, 540, "R3", "kept", "low", 6,
    ev=[{"metric": "gen_out_p95", "value": 410, "n": 40, "window_days": 30}], expl="p95 of output is 410 tokens, under 25% of the cap, with no truncations.",
    exp="Fewer tokens reserved per answer; same answers.", version=pv.current_n(),
    result={"verdict": "kept", "title_en": "Kept: 31% fewer tokens, same acceptance", "title_es": "Mantenido: 31% menos tokens, misma aceptación", "sparkline": sp, "metrics": {}, "confounders": []})
add("Skills loaded 3 to 2", "Skills cargadas de 3 a 2", "limits.skills_loaded", 3, 2, "R5", "reverted", "low", 26, ev=[{"metric": "tokens_in_p50", "value": 4100, "n": 31, "window_days": 30}],
    result={"verdict": "reverted", "title_en": "Reverted: acceptance fell from 0.91 to 0.82", "title_es": "Revertido: la aceptación bajó de 0.91 a 0.82", "sparkline": [0.9, 0.9, 0.89, 0.85, 0.82, 0.82], "metrics": {}, "confounders": []})
add("Local first for volume", "Local primero para el volumen", "agents.roles.eq_volumen_reverb.engines", ["haiku", "maestro"], ["local", "haiku", "maestro"], "R2", "observing", "high", 1,
    ev=[{"metric": "role_accept", "value": 0.96, "n": 48, "window_days": 30}], expl="The volume role was accepted 46 of 48 times with Haiku; the local model can try it first.",
    exp="Fewer remote calls for volume requests.", observe={"start_ts": NOW - DAY, "total": 30, "done": 18, "days": 7, "extended": False, "ctx": {"app": APP, "provider": "claudecode"}}, version=pv.current_n())
add("Maestro can reply faster: trim max tokens to 1350", "Maestro puede responder más rápido: recortar el máximo de tokens a 1350", "router.max_tokens", 0, 1350, "R3", "proposed", "low", 0,
    ev=[{"metric": "gen_out_p95", "value": 410, "n": 40, "window_days": 30}, {"metric": "cap_effective", "value": 1800, "n": 40, "window_days": 30}, {"metric": "truncations", "value": 0, "n": 40, "window_days": 30}], expl="p95 of output is 410 tokens, far under the automatic 1800 cap, with 0 truncations in the last 40 replies.",
    exp="About 25% fewer tokens reserved per answer (one step), same quality.")
add("Lower the local confidence bar", "Bajar la confianza mínima local", "limits.lm_conf", 0.7, 0.65, "R6", "queued_in_inbox", "medium", 0, ev=[{"metric": "local_declines", "value": 14, "n": 60, "window_days": 30}],
    expl="14 of 60 local answers were declined for low confidence while 93% of accepted ones were above 0.66.", exp="More answers stay local.")
add("Skills loaded 2 to 1", "Skills cargadas de 2 a 1", "limits.skills_loaded", 2, 1, "R5", "rejected_by_gate", "low", 3, reason="Tried and failed 19 days ago (acceptance fell); cooling down.")
add("Learned recipe: set volume of X", "Receta aprendida: volumen de X", "recipe:r1", None, {"template": "sube/baja el volumen de {x}", "type": "volume"}, "RC", "queued_in_inbox", "medium", 0, kind="recipe",
    ev=[{"metric": "recipe_accepted", "value": 7, "n": 7, "window_days": 30}, {"metric": "recipe_backtest_ok", "value": 12, "n": 12, "window_days": 30}],
    exp="Learned recipe: 'sube/baja el volumen de X', accepted 7 times from the remote AI, backtest 12/12, would answer locally in about 0.1 s.", expl="Seven accepted remote answers had the same shape.")
tc.add_run("auto", "ok", candidates=2, proposed=2, rejected=1, tokens_in=1920, tokens_out=312, reviewer="local", ms=2400)
tc.add_run("auto", "skipped", skipped="no new data")
tc.add_run("manual", "ok", candidates=1, proposed=1, rejected=0, tokens_in=2010, tokens_out=388, reviewer="haiku", ms=3900)
tc.kv_set("last_run_ts", NOW - 3 * 3600)
cfgp = os.path.join(data, "config.json")
base = {}
if os.path.exists(cfgp):
    base = json.load(open(cfgp))
base.update(cfg)
json.dump(base, open(cfgp, "w"), indent=1)
print(f"seeded {data}: {n_req} requests, {pv.current_n()} versions")
