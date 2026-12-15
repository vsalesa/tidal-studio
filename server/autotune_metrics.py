"""Métricas de Autotune (etapa B): todo sale del libro (executions.db) y de agents.db, 0 tokens y nada nuevo dentro de una petición.

- fetch(): filas de peticiones en una ventana, con motor (reglas · local · claude · receta · caché), señales de aceptación y rol.
- compute(): goodput, aceptación, tokens por respuesta aceptada, p50/p95, reparto local/remoto, schema_ok, cancelaciones.
- Intervalos: Wilson para tasas, bootstrap (semilla fija: reproducible) para medianas. Bajo la muestra mínima = «inconclusive».
- impact(): una versión de parámetros frente a su padre o a otra, con confusores (versión de la app, proveedor, mezcla de peticiones).
- health(): series para la vista Health (por día o por bloques de peticiones) con marcas de versión.
- recompute(): recalcula una métrica por nombre; es lo que la puerta usa para comprobar la evidencia (lección 0.36.1).
"""
import json
import math
import random
import time

import aiexport
import ledger as ledgermod

GOOD = ("accept", "praise", "rating4", "rating5")
BAD = ("undo", "complaint", "rating1", "rating2")
AUTO_CAP = 1800            # tope de salida «automático» del router
TRUNC_FRAC = 0.95          # una salida que llena el 95 % del tope se cuenta como cortada (proxy: el libro no guarda stop_reason)
MIN_REQUESTS, MIN_SIGNALS = 20, 5
DAY = 86400


# ---------------------------------------------------------------- estadística
def wilson(k, n, z=1.96):
    """Intervalo de Wilson (95 %) de una tasa k/n → (bajo, alto) en 0..1; (None, None) si n = 0."""
    if not n:
        return None, None
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(max(0.0, c - h), 4), round(min(1.0, c + h), 4)


def pct(vals, p):
    vals = sorted(vals)
    return vals[min(len(vals) - 1, int(round(p * (len(vals) - 1))))] if vals else None


def bootstrap_median(vals, reps=300, seed=7):
    """Intervalo bootstrap 95 % de la mediana (semilla fija); (None, None) con menos de 3 datos."""
    vals = list(vals)
    if len(vals) < 3:
        return None, None
    rnd = random.Random(seed)
    meds = sorted(pct([vals[rnd.randrange(len(vals))] for _ in vals], 0.5) for _ in range(reps))
    return meds[int(0.025 * reps)], meds[int(0.975 * reps) - 1]


def bootstrap_mean(vals, reps=300, seed=7):
    vals = list(vals)
    if len(vals) < 3:
        return None, None
    rnd = random.Random(seed)
    ms = sorted(sum(vals[rnd.randrange(len(vals))] for _ in vals) / len(vals) for _ in range(reps))
    return round(ms[int(0.025 * reps)], 1), round(ms[int(0.975 * reps) - 1], 1)


# ---------------------------------------------------------------- lectura
def _engine(lay, answered_by):
    rule = str((lay.get("rules") or {}).get("rule") or "")
    if rule.startswith("recipe:"):
        return "recipe"
    if rule == "answer-cache":
        return "cache"
    return aiexport.engine_of(lay, answered_by)


def fetch(ledger, agents, since, until=None, version=None, snaps=None):
    """Filas de peticiones del libro entre since y until (o con param_version = version), con señales y rol de agents.db."""
    q = ("SELECT id,ts,version,answered_by,total_ms,llm_calls,tokens_in,tokens_out,provider,layers,ttft_ms,gen_out,outcome,param_version FROM executions "
         "WHERE COALESCE(answered_by,'')!='autotune'")
    a = []
    if version is not None:
        q += " AND COALESCE(param_version,0)=?"
        a.append(int(version))
    if since is not None:
        q += " AND ts>=?"
        a.append(since)
    if until is not None:
        q += " AND ts<?"
        a.append(until)
    with ledger.lock:
        raw = ledger.db.execute(q + " ORDER BY ts", a).fetchall()
    fb, ev = {}, {}
    if agents is not None and raw:
        lo = min(r[1] for r in raw) - 5
        with agents.lock:
            for rid, role, ok, eid in agents.db.execute("SELECT request_id,role,schema_ok,id FROM events WHERE ts>=?", (lo,)):
                if rid:
                    ev[rid] = (role, ok, eid)
            by_eid = {}
            for eid, kind in agents.db.execute("SELECT event_id,kind FROM feedback WHERE ts>=?", (lo,)):
                by_eid.setdefault(eid, []).append(kind)
        fb = {rid: by_eid.get(e[2], []) for rid, e in ev.items()}
    out = []
    for rid, ts, app_v, ans, total, calls, tin, tout, prov, lay, ttft, gout, outc, pv in raw:
        try:
            lay = json.loads(lay or "{}")
        except ValueError:
            lay = {}
        role, ok, _eid = ev.get(rid, (None, 1, None))
        out.append({"id": rid, "ts": ts, "app": app_v or "?", "engine": _engine(lay, ans), "total_ms": total or 0, "calls": calls or 0, "tin": tin, "tout": tout,
                    "provider": prov or "?", "ttft": ttft, "gen_out": gout, "outcome": outc or "ok", "pv": pv or 0, "role": role, "schema_ok": bool(ok) if rid in ev else None,
                    "fb": fb.get(rid, []), "rule": (lay.get("rules") or {}).get("rule")})
    return out


def cap_for(row, snaps):
    """Tope de salida vigente para esa fila (instantánea de su versión de parámetros; automático = 1800)."""
    s = (snaps or {}).get(row["pv"]) or {}
    v = s.get("router.max_tokens") or 0
    return v or AUTO_CAP


def version_snaps():
    import paramversions
    out = {}
    try:
        for v in paramversions.all_versions():
            out[v["n"]] = v["snapshot"]
    except Exception:  # noqa: BLE001
        pass
    return out


# ---------------------------------------------------------------- métricas
def _rate(k, n):
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "lo": lo, "hi": hi}


def compute(rows, snaps=None, slo=None):
    """Métricas de un conjunto de filas. null = no medido (nunca un 0 inventado)."""
    a, b = (slo or (ledgermod.SLO_START_MS, ledgermod.SLO_FINISH_MS))
    n = len(rows)
    timed = [r for r in rows if r["calls"] > 0 or r["provider"] == "local"]
    on_time = sum(1 for r in timed if r["outcome"] == "ok" and r["total_ms"] <= b and (r["ttft"] is None or r["ttft"] <= a))
    good = sum(1 for r in rows for k in r["fb"] if k in GOOD)
    bad = sum(1 for r in rows for k in r["fb"] if k in BAD)
    remote = [r for r in rows if r["engine"] == "claude"]
    rtok = [(r["tin"] or 0) + (r["tout"] or 0) for r in remote if r["tin"] is not None]
    ttft = [r["ttft"] for r in timed if r["ttft"] is not None]
    tot = [r["total_ms"] for r in timed]
    sch = [r for r in rows if r["schema_ok"] is not None]
    shares = {e: sum(1 for r in rows if r["engine"] == e) for e in ("claude", "local", "rules", "recipe", "cache", "none")}
    gens = [r["gen_out"] for r in rows if r["gen_out"]]
    trunc = sum(1 for r in rows if r["gen_out"] and r["engine"] == "claude" and r["gen_out"] >= TRUNC_FRAC * cap_for(r, snaps))
    lo_t, hi_t = bootstrap_mean(rtok)
    return {"n": n, "timed": len(timed), "goodput": _rate(on_time, len(timed)), "acceptance": {**_rate(good, good + bad), "accept": good, "bad": bad, "signals": good + bad},
            "tokens_total": sum(rtok), "remote_n": len(remote), "tokens_per_request": round(sum(rtok) / len(rtok)) if rtok else None, "tokens_per_request_ci": [lo_t, hi_t],
            "tokens_per_accepted": round(sum(rtok) / good, 1) if good and rtok else None,
            "ttft_p50": pct(ttft, 0.5), "ttft_p95": pct(ttft, 0.95), "ttft_p50_ci": list(bootstrap_median(ttft)), "total_p50": pct(tot, 0.5), "total_p95": pct(tot, 0.95),
            "total_p50_ci": list(bootstrap_median(tot)), "gen_out_p95": pct(gens, 0.95), "gen_out_n": len(gens), "truncations": trunc,
            "tokens_in_p50": pct([r["tin"] for r in remote if r["tin"]], 0.5),
            "share": {k: round(v / n, 4) if n else None for k, v in shares.items()}, "counts": shares,
            "remote_share": round(shares["claude"] / n, 4) if n else None,
            "local_share": round((n - shares["claude"] - shares["none"]) / n, 4) if n else None,
            "schema_ok": _rate(sum(1 for r in sch if r["schema_ok"]), len(sch)), "cancelled": sum(1 for r in rows if r["outcome"] == "cancelled"),
            "errors": sum(1 for r in rows if r["outcome"] == "error")}


# ---------------------------------------------------------------- impacto por versión
METRICS = [  # nombre, ruta, mejor=alto/bajo, tipo
    ("goodput", ("goodput",), "high", "rate"), ("acceptance", ("acceptance",), "high", "rate"), ("schema_ok", ("schema_ok",), "high", "rate"),
    ("tokens_per_request", ("tokens_per_request",), "low", "mean"), ("ttft_p50", ("ttft_p50",), "low", "median"), ("total_p50", ("total_p50",), "low", "median"),
    ("local_share", ("local_share",), "high", "plain"), ("remote_share", ("remote_share",), "low", "plain")]


def _verdict(kind, better, ma, mb, ia, ib, na, nb, min_n):
    """better = «alto»/«bajo»; ma = valor de A (la versión), mb = valor de B (la referencia). Devuelve better|worse|flat|inconclusive."""
    if ma is None or mb is None or na < min_n or nb < min_n:
        return "inconclusive"
    if kind == "plain":
        return "flat" if abs(ma - mb) < 0.05 else ("better" if (ma > mb) == (better == "high") else "worse")
    la, ha = ia
    lb, hb = ib
    if None in (la, ha, lb, hb):
        return "inconclusive"
    if ha < lb or la > hb:      # intervalos que no se solapan
        return "better" if (ma > mb) == (better == "high") else "worse"
    return "flat"


def compare(rows_a, rows_b, snaps=None, min_n=MIN_REQUESTS):
    """Métricas de A (la versión) frente a B (la referencia) con banda de incertidumbre, muestra y veredicto por métrica."""
    ma, mb = compute(rows_a, snaps), compute(rows_b, snaps)
    out = {}
    for name, path, better, kind in METRICS:
        va, vb = ma[path[0]], mb[path[0]]
        if kind == "rate":
            ia, ib, xa, xb, na, nb = (va["lo"], va["hi"]), (vb["lo"], vb["hi"]), va["rate"], vb["rate"], va["n"], vb["n"]
            need = MIN_SIGNALS if name == "acceptance" else min_n
        else:
            ia = tuple(ma.get(name + "_ci") or (None, None))
            ib = tuple(mb.get(name + "_ci") or (None, None))
            xa, xb, na, nb, need = va, vb, ma["n"], mb["n"], min_n
        out[name] = {"a": xa, "b": xb, "delta": round(xa - xb, 4) if xa is not None and xb is not None else None, "band_a": list(ia), "band_b": list(ib),
                     "n_a": na, "n_b": nb, "verdict": _verdict(kind, better, xa, xb, ia, ib, na, nb, need)}
    return {"a": ma, "b": mb, "metrics": out, "confounders": confounders(rows_a, rows_b)}


def confounders(rows_a, rows_b):
    """Qué más cambió entre las dos ventanas: versión de la app, proveedor, mezcla de peticiones (distancia total > 0,25)."""
    out = []
    va, vb = {r["app"] for r in rows_a}, {r["app"] for r in rows_b}
    if va and vb and va != vb:
        out.append({"kind": "app_version", "a": sorted(va), "b": sorted(vb)})
    pa, pb = {r["provider"] for r in rows_a if r["engine"] == "claude"}, {r["provider"] for r in rows_b if r["engine"] == "claude"}
    if pa and pb and pa != pb:
        out.append({"kind": "provider", "a": sorted(pa), "b": sorted(pb)})
    if rows_a and rows_b:
        keys = {r["engine"] for r in rows_a} | {r["engine"] for r in rows_b}
        tv = 0.5 * sum(abs(sum(1 for r in rows_a if r["engine"] == k) / len(rows_a) - sum(1 for r in rows_b if r["engine"] == k) / len(rows_b)) for k in keys)
        if tv > 0.25:
            out.append({"kind": "request_mix", "distance": round(tv, 3)})
    return out


def impact(ledger, agents, n, vs=None, cfg=None):
    """Impacto de la versión n frente a su padre (o a `vs`). None si la versión no existe."""
    import paramversions
    v = paramversions.get(n)
    if not v:
        return None
    ref = int(vs) if vs not in (None, "") else (v["parent"] if v["parent"] is not None else 0)
    snaps = version_snaps()
    ra, rb = fetch(ledger, agents, None, version=n), fetch(ledger, agents, None, version=ref)
    mn = int(((cfg or {}).get("autotune") or {}).get("rules", {}).get("min_requests", MIN_REQUESTS)) if cfg else MIN_REQUESTS
    return {"version": n, "vs": ref, "author": v["author"], "diff": v["diff"], "min_requests": mn, **compare(ra, rb, snaps, mn)}


# ---------------------------------------------------------------- health
def health(ledger, agents, days=30, phase_target=None, per_bucket=20):
    """Series para la vista Health: por día (o por bloques de peticiones si hay pocos días), marcas de versión y de app."""
    days = max(1, min(int(days or 30), 365))
    now = time.time()
    rows = fetch(ledger, agents, now - days * DAY)
    snaps = version_snaps()
    buckets = {}
    by_day = len({time.strftime("%Y-%m-%d", time.localtime(r["ts"])) for r in rows}) >= 5
    for i, r in enumerate(rows):
        buckets.setdefault(time.strftime("%Y-%m-%d", time.localtime(r["ts"])) if by_day else f"b{i // per_bucket:04d}", []).append(r)
    series = []
    for k in sorted(buckets):
        m = compute(buckets[k], snaps)
        series.append({"bucket": k, "ts": buckets[k][0]["ts"], "n": m["n"], "goodput": m["goodput"]["rate"], "acceptance": m["acceptance"]["rate"],
                       "acceptance_lo": m["acceptance"]["lo"], "acceptance_hi": m["acceptance"]["hi"], "tokens_per_accepted": m["tokens_per_accepted"],
                       "total_p95": m["total_p95"], "remote_share": m["remote_share"], "local_share": m["local_share"]})
    cur = compute(rows, snaps)
    prev = compute(fetch(ledger, agents, now - 2 * days * DAY, now - days * DAY), snaps)
    marks, last, prev_app = [], None, None
    for r in rows:
        if last is not None and r["pv"] != last:
            marks.append({"kind": "param_version", "ts": r["ts"], "n": r["pv"]})
        if last is not None and r["app"] != prev_app:
            marks.append({"kind": "app_version", "ts": r["ts"], "version": r["app"]})
        last, prev_app = r["pv"], r["app"]
    try:
        import paramversions
        info = {v["n"]: v for v in paramversions.all_versions()}
        for m in marks:
            if m["kind"] == "param_version" and m["n"] in info:
                m.update(author=info[m["n"]]["author"], diff=info[m["n"]]["diff"], label=info[m["n"]]["label"])
    except Exception:  # noqa: BLE001
        pass
    first = ledger.db.execute("SELECT MIN(ts) FROM executions").fetchone()[0]
    have = int((now - first) / DAY) if first else 0
    return {"days": days, "provisional": have < ledgermod.PROVISIONAL_DAYS, "days_of_data": have, "slo": {"start_ms": ledgermod.SLO_START_MS, "finish_ms": ledgermod.SLO_FINISH_MS},
            "tiles": {"goodput": {"value": cur["goodput"]["rate"], "prev": prev["goodput"]["rate"]}, "acceptance": {"value": cur["acceptance"]["rate"], "prev": prev["acceptance"]["rate"]},
                      "tokens_per_accepted": {"value": cur["tokens_per_accepted"], "prev": prev["tokens_per_accepted"]},
                      "local_share": {"value": cur["local_share"], "prev": prev["local_share"], "target": phase_target}},
            "series": series, "markers": marks, "requests": cur["n"], "phase_target": phase_target}


# ---------------------------------------------------------------- evidencia recalculable
def recompute(name, scope, rows, events=None):
    """Valor actual de una métrica con nombre, para que la puerta lo compare con la evidencia que trae un candidato.
    rows = filas de fetch() de la ventana. Devuelve el número (o None si no se sabe calcular: la puerta lo rechaza)."""
    m = compute(rows, scope.get("snaps"))
    simple = {"requests": m["n"], "goodput_pct": round(100 * m["goodput"]["rate"], 1) if m["goodput"]["rate"] is not None else None,
              "acceptance": m["acceptance"]["rate"], "signals": m["acceptance"]["signals"], "ttft_p50": m["ttft_p50"], "gen_out_p95": m["gen_out_p95"],
              "gen_out_n": m["gen_out_n"], "truncations": m["truncations"], "tokens_in_p50": m["tokens_in_p50"], "cancelled": m["cancelled"],
              "local_share": m["local_share"], "remote_share": m["remote_share"]}
    if name in simple:
        return simple[name]
    role = scope.get("role")
    if role and name.startswith("role_"):
        rr = [r for r in rows if r["role"] == role]
        k = sum(x in GOOD for r in rr for x in r["fb"])
        b = sum(x in BAD for r in rr for x in r["fb"])
        return {"role_responses": len(rr), "role_signals": k + b, "role_accept": round(k / (k + b), 4) if k + b else None,
                "role_bad": b, "role_bad_json": sum(1 for r in rr if r["schema_ok"] is False)}.get(name)
    return None
