"""Exportar el uso de IA de Maestro (0.38.1): para analizar cuánto trabajo se puede pasar al modelo local.

Junta lo que ya se guarda (libro de ejecuciones/Monitor y calidad de la red de agentes) en unos pocos ficheros que se
pueden dar a Claude, por ejemplo a través del repositorio privado de datos (0.31):

  ai-usage/FORMAT.md         qué significa cada campo (versión del formato: 2)
  ai-usage/summary.json      cifras agregadas + «candidatos» a pasar al modelo local (máquina)
  ai-usage/SUMMARY.md        lo mismo para leer de un vistazo
  ai-usage/requests.jsonl    una línea por petición al chat: capas, motor (reglas / local / Claude), tokens, tiempos
  ai-usage/param-versions.jsonl  una línea por versión de parámetros (v2)
  ai-usage/tune-changes.jsonl    una línea por cambio de Autotune (v2)
  ai-usage/agent-events.jsonl  una línea por respuesta de la red de agentes, con las señales (aceptar, deshacer, queja)

Privacidad: se quitan claves, tokens, correos y rutas de usuario. El texto del alumno se puede omitir del todo
(``text="none"``): entonces solo quedan su longitud y una huella corta. Nunca se exporta config.json.
Solo lee: no cambia el libro ni la configuración.
"""
import hashlib
import json
import re
import time
from datetime import datetime, timezone

FORMAT_VERSION = 2   # 2 (Autotune): param-versions.jsonl, tune-changes.jsonl y `param_version` en peticiones y eventos; los lectores de v1 los ignoran
FOLDER = "ai-usage"
MAX_REQUESTS = 5000
SCALAR = (int, float, bool)
# campos de capa que importan para analizar el reparto (el resto de claves con estas palabras también entra)
LAYER_KEYS = ("status", "ms", "tokens_in", "tokens_out", "cached", "calls", "note", "model", "ttft_ms", "first_text_ms", "gen_ms", "gen_out",
              "chars", "whole_chars", "tokens_est", "rule", "conf", "cancelled", "out_code_est", "out_text_est")
LAYER_HINT = re.compile(r"valid|repair|fallback|retry|retries|error|reason|schema|accepted|escalat|resp_chars|prompt_chars", re.I)

_SECRETS = [re.compile(p, re.I) for p in (
    r"\bsk-[A-Za-z0-9_\-]{12,}", r"\bgh[pousr]_[A-Za-z0-9]{16,}", r"\bgithub_pat_[A-Za-z0-9_]{20,}", r"\bAIza[0-9A-Za-z_\-]{20,}",
    r"\bxox[abprs]-[A-Za-z0-9\-]{10,}", r"\bBearer\s+[A-Za-z0-9._\-]{16,}", r"\bAKIA[0-9A-Z]{16}\b")]
_ASSIGN = re.compile(r"((?:api[_ -]?key|token|secret|password|contraseña|clave)\s*[:=]\s*)\S+", re.I)
_EMAIL = re.compile(r"[\w.+\-]+@[\w\-]+\.[\w.\-]+")
_HOME = re.compile(r"(/Users/|/home/|C:\\Users\\)[^/\\\s]+", re.I)


def scrub(text):
    """Quita claves, tokens, correos y el nombre de usuario de las rutas. Devuelve texto seguro de compartir."""
    t = str(text or "")
    for r in _SECRETS:
        t = r.sub("[secreto]", t)
    t = _ASSIGN.sub(r"\1[secreto]", t)
    t = _EMAIL.sub("[correo]", t)
    return _HOME.sub(r"\1[usuario]", t)


def _txt(text, mode):
    """Campos de texto de un registro según el modo: «full» (limpio) u «none» (solo longitud y huella)."""
    t = str(text or "")
    out = {"text_chars": len(t)}
    if mode == "none":
        out["text_sha8"] = hashlib.sha256(t.encode("utf-8")).hexdigest()[:8] if t else ""
    else:
        out["text"] = scrub(t)
    return out


def _iso(ts):
    return datetime.fromtimestamp(float(ts), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _layer(x):
    out = {}
    for k, v in (x or {}).items():
        if (k in LAYER_KEYS or LAYER_HINT.search(k)) and (isinstance(v, SCALAR) or isinstance(v, str)):
            out[k] = scrub(v)[:120] if isinstance(v, str) else v
    return out


def engine_of(layers, answered_by):
    """Quién hizo el trabajo: «rules» (sin IA), «local» (modelo local gratis), «claude» (IA de pago) o «none»."""
    llm, loc = layers.get("llm") or {}, layers.get("local_model") or {}
    if llm.get("status") in ("hit", "error") or llm.get("tokens_in") is not None:
        return "claude"
    if loc.get("status") in ("hit", "error") or loc.get("ttft_ms") is not None:
        return "local"
    return "rules" if answered_by else "none"


def request_rows(ledger, since, text="full", limit=MAX_REQUESTS):
    with ledger.lock:
        cur = ledger.db.execute("SELECT id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers,steps,"
                                "local_ms,ttft_ms,first_text_ms,gen_ms,gen_out,outcome,param_version FROM executions WHERE ts>=? ORDER BY ts DESC LIMIT ?", (since, int(limit)))
        cols = [c[0] for c in cur.description]
        rows = [dict(zip(cols, r)) for r in cur.fetchall()]
    out = []
    for r in rows:
        try:
            lay = json.loads(r["layers"] or "{}")
        except ValueError:
            lay = {}
        try:
            steps = len(json.loads(r["steps"] or "[]"))
        except ValueError:
            steps = 0
        eng = engine_of(lay, r["answered_by"])
        used = lay.get("llm") if eng == "claude" else lay.get("local_model") if eng == "local" else {}
        out.append({"id": r["id"], "ts": _iso(r["ts"]), "app_version": r["version"], **_txt(r["text"], text), "engine": eng,
                    "param_version": r["param_version"] or 0, "answered_by": r["answered_by"], "provider": r["provider"], "model": (used or {}).get("model"), "outcome": r["outcome"] or "ok",
                    "total_ms": r["total_ms"], "local_path_ms": r["local_ms"], "llm_calls": r["llm_calls"], "tokens_in": r["tokens_in"], "tokens_out": r["tokens_out"],
                    "tokens_cached": r["tokens_cached"], "ttft_ms": r["ttft_ms"], "first_text_ms": r["first_text_ms"], "gen_ms": r["gen_ms"], "gen_out": r["gen_out"],
                    "out_code_est": (lay.get("llm") or {}).get("out_code_est") if eng == "claude" else None,
                    "out_text_est": (lay.get("llm") or {}).get("out_text_est") if eng == "claude" else None,
                    "trace_steps": steps, "layers": {k: _layer(v) for k, v in lay.items() if (v or {}).get("status") not in (None, "idle")}})
    return out


def event_rows(agents, since, text="full", limit=MAX_REQUESTS):
    with agents.lock:
        cur = agents.db.execute("SELECT id,ts,request_id,role,dept,engine,who,reason,confidence,tracks,params,text,tokens_in,tokens_out,free_tokens,"
                                "escalated,schema_ok,ms,applied,net,param_version FROM events WHERE ts>=? ORDER BY ts DESC LIMIT ?", (since, int(limit)))
        cols = [c[0] for c in cur.description]
        evs = [dict(zip(cols, r)) for r in cur.fetchall()]
        fb = {}
        for eid, kind, ts, note in agents.db.execute("SELECT event_id,kind,ts,note FROM feedback WHERE ts>=?", (since,)).fetchall():
            fb.setdefault(eid, []).append({"kind": kind, "ts": _iso(ts), **({"note": scrub(note)} if text != "none" and note else {})})
    out = []
    for e in evs:
        def lst(v):
            try:
                return json.loads(v or "[]")
            except ValueError:
                return []
        out.append({"id": e["id"], "ts": _iso(e["ts"]), "request_id": e["request_id"], "param_version": e["param_version"] or 0, "role": e["role"], "dept": e["dept"], "engine": e["engine"], "who": e["who"],
                    "reason": scrub(e["reason"])[:120] if e["reason"] else None, "confidence": e["confidence"], "tracks": len(lst(e["tracks"])), "params": lst(e["params"]),
                    **_txt(e["text"], text), "tokens_in": e["tokens_in"], "tokens_out": e["tokens_out"], "free_tokens": e["free_tokens"],
                    "escalated": bool(e["escalated"]), "schema_ok": bool(e["schema_ok"]), "ms": e["ms"], "applied": bool(e["applied"]), "network": bool(e["net"]),
                    "feedback": fb.get(e["id"], [])})
    return out


def _pct(vals, p):
    vals = sorted(v for v in vals if v is not None)
    return vals[min(len(vals) - 1, int(round(p * (len(vals) - 1))))] if vals else None


THRESHOLDS = {"min_responses": 5, "min_signals": 3, "accept_min": 0.85, "max_bad_json": 0}   # de serie; en la app salen del registro (aiexport.*)


def thresholds(cfg):
    """Umbrales de los candidatos a modelo local, leídos del registro de ajustes (Autotune etapa B); de serie los de siempre."""
    try:
        import tunables
        return {k: tunables.get(cfg or {}, "aiexport." + k) for k in THRESHOLDS}
    except Exception:  # noqa: BLE001
        return dict(THRESHOLDS)


def summarize(reqs, events, quality=None, days=30, thr=None):
    """Cifras para decidir qué pasar al modelo local, y la lista de candidatos (reglas simples, sin IA)."""
    paths = {}
    for r in reqs:
        s = paths.setdefault(r["engine"], {"n": 0, "tokens_in": 0, "tokens_out": 0, "ttft": [], "total": [], "cancelled": 0, "errors": 0})
        s["n"] += 1
        s["tokens_in"] += r["tokens_in"] or 0
        s["tokens_out"] += r["tokens_out"] or 0
        s["total"].append(r["total_ms"])
        if r["ttft_ms"] is not None:
            s["ttft"].append(r["ttft_ms"])
        s["cancelled"] += r["outcome"] == "cancelled"
        s["errors"] += r["outcome"] == "error"
    by_path = {k: {"requests": v["n"], "share": round(v["n"] / len(reqs), 3) if reqs else 0, "tokens_in": v["tokens_in"], "tokens_out": v["tokens_out"],
                   "p50_total_ms": _pct(v["total"], .5), "p95_total_ms": _pct(v["total"], .95), "p50_ttft_ms": _pct(v["ttft"], .5), "cancelled": v["cancelled"],
                   "errors": v["errors"]} for k, v in sorted(paths.items())}
    roles = {}
    for e in events:
        s = roles.setdefault((e["role"], e["engine"] or "maestro"), {"n": 0, "accept": 0, "bad": 0, "bad_json": 0, "escalated": 0, "tokens_in": 0, "tokens_out": 0, "free": 0, "ms": []})
        s["n"] += 1
        s["bad_json"] += not e["schema_ok"]
        s["escalated"] += e["escalated"]
        s["tokens_in"] += e["tokens_in"] or 0
        s["tokens_out"] += e["tokens_out"] or 0
        s["free"] += e["free_tokens"] or 0
        if e["ms"]:
            s["ms"].append(e["ms"])
        for f in e["feedback"]:
            if f["kind"] in ("accept", "praise", "rating4", "rating5"):
                s["accept"] += 1
            elif f["kind"] in ("undo", "complaint", "rating1", "rating2"):
                s["bad"] += 1
    by_role = []
    for (role, eng), s in sorted(roles.items()):
        sig = s["accept"] + s["bad"]
        by_role.append({"role": role, "engine": eng, "responses": s["n"], "signals": sig, "accept_rate": round(s["accept"] / sig, 2) if sig else None,
                        "bad": s["bad"], "bad_json": s["bad_json"], "escalated": s["escalated"], "tokens_in": s["tokens_in"], "tokens_out": s["tokens_out"],
                        "free_tokens": s["free"], "p50_ms": _pct(s["ms"], .5)})
    cands = []
    T = {**THRESHOLDS, **(thr or {})}
    for x in by_role:
        if "local" in str(x["engine"]).lower() or x["responses"] < T["min_responses"]:
            continue
        ok = x["signals"] >= T["min_signals"] and (x["accept_rate"] or 0) >= T["accept_min"] and x["bad_json"] <= T["max_bad_json"]
        small = x["responses"] and (x["tokens_out"] / x["responses"]) < 300
        if ok or (small and x["signals"] < T["min_signals"]):
            cands.append({"role": x["role"], "engine_now": x["engine"], "responses": x["responses"], "accept_rate": x["accept_rate"], "avg_tokens_out": round(x["tokens_out"] / x["responses"]),
                          "why": "alta aceptación con pocos fallos|high acceptance with few failures" if ok else "respuestas cortas, pocas señales aún|short answers, few signals yet"})
    claude = by_path.get("claude", {})
    rule_hits = {}
    for r in reqs:
        ru = (r.get("layers") or {}).get("rules") or {}
        if ru.get("status") == "hit" and ru.get("rule"):
            rule_hits[ru["rule"]] = rule_hits.get(ru["rule"], 0) + 1
    sp = [r for r in reqs if r.get("out_code_est") is not None and r["engine"] == "claude"]
    code_t, text_t = sum(r["out_code_est"] for r in sp), sum(r["out_text_est"] or 0 for r in sp)
    out_split = {"requests": len(sp), "code_tokens_est": code_t, "text_tokens_est": text_t, "code_share": round(code_t / (code_t + text_t), 3) if code_t + text_t else None,
                 "note": "estimado: los tokens se reparten en proporción a los caracteres de código y de texto|estimated: tokens are split in proportion to code and text characters"}
    return {"format": FORMAT_VERSION, "days": days, "requests": len(reqs), "agent_events": len(events), "by_path": by_path, "by_role_engine": by_role,
            "local_candidates": cands, "claude_tokens": {"in": claude.get("tokens_in", 0), "out": claude.get("tokens_out", 0)}, "claude_out_split": out_split, "rule_hits": dict(sorted(rule_hits.items(), key=lambda kv: -kv[1])),
            "quality": quality or {}}


def summary_md(s, meta):
    L = [f"# Uso de IA de Maestro — {meta['generated']}", "",
         f"Últimos {s['days']} días · versión {meta['app_version']} · {s['requests']} peticiones · {s['agent_events']} respuestas de agentes.", "",
         "## Reparto por vía", "", "| Vía | Peticiones | % | Tokens ent. | Tokens sal. | p50 total ms | p50 TTFT ms | Errores |", "|---|---|---|---|---|---|---|---|"]
    for k, v in s["by_path"].items():
        L.append(f"| {k} | {v['requests']} | {round(v['share'] * 100)}% | {v['tokens_in']} | {v['tokens_out']} | {v['p50_total_ms']} | {v['p50_ttft_ms']} | {v['errors']} |")
    if s.get("rule_hits"):
        L += ["", "## Órdenes resueltas sin IA, por regla", ""] + [f"- {k}: {v}" for k, v in s["rule_hits"].items()]
    o = s.get("claude_out_split") or {}
    if o.get("requests"):
        L += ["", "## Salida de Claude: código y texto (estimado)", "",
              f"{o['requests']} respuestas: {o['code_tokens_est']} tokens de código ({round((o['code_share'] or 0) * 100)} %) y {o['text_tokens_est']} de texto. Reparto proporcional a los caracteres."]
    L += ["", "## Por rol y motor (red de agentes)", "", "| Rol | Motor | Respuestas | Aceptación | Fallos | JSON malo | Escaladas | Tokens sal. | p50 ms |", "|---|---|---|---|---|---|---|---|---|"]
    for x in s["by_role_engine"]:
        L.append(f"| {x['role']} | {x['engine']} | {x['responses']} | {x['accept_rate']} | {x['bad']} | {x['bad_json']} | {x['escalated']} | {x['tokens_out']} | {x['p50_ms']} |")
    L += ["", "## Candidatos a pasar al modelo local", ""]
    L += [f"- **{c['role']}** (ahora {c['engine_now']}): {c['responses']} respuestas, aceptación {c['accept_rate']}, {c['avg_tokens_out']} tokens de salida de media — {c['why'].split('|')[0]}" for c in s["local_candidates"]] or ["- Aún no hay datos suficientes."]
    return "\n".join(L) + "\n"


FORMAT_MD = """# ai-usage · formato 2

Exportado por Tidal Studio (Ajustes → Repositorio privado de datos → Uso de IA de Maestro). Todo en UTC.

- `requests.jsonl`: una petición del chat por línea. `engine` = `rules` (sin IA) · `local` (modelo local, gratis) · `claude` (IA de pago) · `none`.
  `layers` trae, por capa (rules, index, library, skills, local_model, llm), su estado, ms, tokens, TTFT, y cualquier campo de
  validación, reparación, reintento o respaldo (`*valid*`, `*repair*`, `*fallback*`, `*retry*`, `*error*`).
  `text` (si se incluyó) es el mensaje del alumno ya limpio de claves y correos; con «sin texto» solo `text_chars` y `text_sha8`.
- `agent-events.jsonl`: una respuesta de la red de agentes por línea: `role`, `engine`, `who` (specialist/maestro), `confidence`, `escalated`,
  `schema_ok` (false = JSON inválido), `tokens_*`, `free_tokens` (modelo local), `feedback` (accept/undo/complaint/praise/ratingN).
- `summary.json` / `SUMMARY.md`: agregados y `local_candidates` (roles que ya aceptan bien y podrían ir al modelo local).
- `out_code_est` / `out_text_est` (0.38.2): tokens de salida de Claude que son código Tidal y texto, estimados en proporción a los caracteres (suman `tokens_out`).
- Formato 2 (Autotune; los lectores del formato 1 ignoran lo nuevo):
  `param_version` en `requests.jsonl` y `agent-events.jsonl` = número de la versión de parámetros en vigor al responder (0 = antes de las versiones).
  `param-versions.jsonl`: `n`, `hash`, `parent`, `ts`, `author` (user · id de regla · undo · reset · migration), `message`, `app_version`,
  `diff` (clave → [antes, después]), `snapshot` (solo los ajustes de la tabla, nunca claves ni tokens) y `label`.
  `tune-changes.jsonl`: un cambio propuesto por Autotune por línea (`id`, `ts`, `key`, `old`, `new`, `rule`, `source`, `risk`, `status`, `param_version`…); vacío hasta que Autotune se use.
- Los tokens vacíos (null) significan «sin dato», nunca cero.
"""


def version_rows(versions):
    """Versiones de parámetros -> filas del export (ts en ISO)."""
    return [{"n": v["n"], "hash": v["hash"], "parent": v["parent"], "ts": _iso(v["ts"]), "author": v["author"], "message": v["message"],
             "app_version": v["app_version"], "diff": v["diff"], "snapshot": v["snapshot"], "label": v["label"]} for v in versions or []]


def build(ledger, agents=None, cfg=None, days=30, text="full", version="", versions=None, tune_changes=None):
    """Devuelve ({ruta: texto}, resumen) con todos los ficheros de la exportación. Solo lee."""
    days = max(1, min(int(days or 30), 365))
    text = "none" if text == "none" else "full"
    since = time.time() - days * 86400
    reqs = request_rows(ledger, since, text) if ledger else []
    evs = event_rows(agents, since, text) if agents else []
    quality = {}
    if agents and cfg is not None:
        try:
            quality = agents.quality(cfg, days)
        except Exception:  # noqa: BLE001
            quality = {}
    s = summarize(reqs, evs, quality, days, thresholds(cfg))
    meta = {"generated": time.strftime("%Y-%m-%d %H:%M", time.gmtime()) + " UTC", "app_version": version}
    s["generated"], s["app_version"], s["text_mode"] = meta["generated"], meta["app_version"], text
    if versions is None:
        import paramversions
        versions = paramversions.all_versions()
    pv = version_rows(versions)
    tc = [{**t, "ts": _iso(t["ts"]) if isinstance(t.get("ts"), (int, float)) else t.get("ts")} for t in (tune_changes or [])]
    s["param_versions"], s["tune_changes"] = len(pv), len(tc)
    files = {f"{FOLDER}/FORMAT.md": FORMAT_MD, f"{FOLDER}/summary.json": json.dumps(s, ensure_ascii=False, indent=1), f"{FOLDER}/SUMMARY.md": summary_md(s, meta),
             f"{FOLDER}/requests.jsonl": "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in reqs),
             f"{FOLDER}/agent-events.jsonl": "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in evs),
             f"{FOLDER}/param-versions.jsonl": "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in pv),
             f"{FOLDER}/tune-changes.jsonl": "".join(json.dumps(t, ensure_ascii=False) + "\n" for t in tc)}
    return files, s


def save_local(files, base_dir):
    """Escribe los ficheros en una carpeta nueva con fecha dentro de base_dir y devuelve su ruta."""
    import os
    d = os.path.join(base_dir, "ai-usage-" + time.strftime("%Y%m%d-%H%M%S"))
    for p, t in files.items():
        dest = os.path.join(d, os.path.basename(p))
        os.makedirs(d, exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(t)
    return d


def push(cfg, files, summary):
    """Sube los ficheros al repositorio privado de datos (con la comprobación de privacidad de siempre)."""
    import datarepo
    import github
    if not datarepo.settings(cfg)["enabled"]:
        return {"error": "Activa el repositorio privado de datos primero|Turn on the private data repository first"}
    chk = datarepo.check(cfg)
    if not chk["ok"]:
        return {"error": chk["reason"], "check": chk}
    r = github.commit_files(datarepo.derived(cfg), files, message=f"Uso de IA de Maestro ({summary['requests']} peticiones, {summary['days']} días)")
    return {"ok": True, "unchanged": bool(r.get("unchanged")), "commit_url": r.get("commit_url") or "", "folder": FOLDER, "check": chk, "ts": time.time()}
