"""Repositorio privado de datos (0.31): memoria, aprendizaje, ejecuciones y prompts en TU repositorio privado de GitHub.

Para qué: recuperar todo en otro ordenador. Qué NO es: las canciones (esas ya van a su repositorio de canciones) ni los
ajustes (config.json lleva tokens y nunca se sube).

Reglas:
  - Comprobación de privacidad: antes de CADA subida se pregunta a GitHub si el repositorio es privado; si no lo es,
    no se sube nada.
  - Cada área se puede apagar. «Ejecuciones» (tus peticiones al chat) viene apagada: solo si la activas.
  - Carpeta por área: memory/ (memorias, casos, estilos), learning/ (pruebas de cada candidata), executions/, prompts/.
  - Restaurar (otro ordenador): primero una vista previa (qué se trae), luego se aplica sin pisar lo que ya tienes.
Reutiliza la API de github.py (commit_files / read_folder) con una configuración derivada.
"""
import hashlib
import json
import re
import time

import github

AREAS = ("memory", "learning", "executions", "prompts")
DEFAULTS = {"enabled": False, "repo": "", "token": "", "branch": "main", "memory": True, "learning": True, "executions": False, "prompts": True}
MAX_EXEC = 2000


def settings(cfg):
    d = {**DEFAULTS, **(cfg.get("data_repo") if isinstance(cfg.get("data_repo"), dict) else {})}
    d["repo"] = github.normalize_repo(d.get("repo"))
    d["branch"] = str(d.get("branch") or "main").strip() or "main"
    for a in AREAS:
        d[a] = bool(d.get(a))
    d["enabled"] = bool(d.get("enabled"))
    return d


def derived(cfg):
    """La configuración de GitHub de este repositorio de datos (el token propio o, si no hay, el de las canciones)."""
    s = settings(cfg)
    g = cfg.get("github") or {}
    return {"github": {"token": s.get("token") or g.get("token") or "", "repo": s["repo"], "branch": s["branch"], "folder": "data",
                       "api_url": g.get("api_url") or "https://api.github.com"}}


def ready(cfg):
    return github.configured(derived(cfg))


def check(cfg):
    """¿Existe, es privado y se puede escribir? Devuelve {ok, exists, private, can_push, login, reason}."""
    s = settings(cfg)
    out = {"ok": False, "repo": s["repo"], "exists": False, "private": None, "can_push": False, "login": None, "reason": ""}
    if not s["repo"]:
        out["reason"] = "Falta el repositorio de datos|The data repository is missing"
        return out
    if not ready(cfg):
        out["reason"] = "Falta el token de GitHub|The GitHub token is missing"
        return out
    try:
        t = github.test(derived(cfg))
    except github.GitHubError as e:
        out["reason"] = str(e)
        return out
    out.update(login=t.get("login"), exists=bool(t.get("repo_exists")), private=t.get("private"), can_push=bool(t.get("can_push")))
    if not out["exists"]:
        out["reason"] = "No encuentro ese repositorio: créalo en GitHub como privado|I can't find that repository: create it on GitHub as private"
    elif out["private"] is not True:
        out["reason"] = "El repositorio NO es privado: no subo nada hasta que lo sea|The repository is NOT private: nothing is uploaded until it is"
    elif not out["can_push"]:
        out["reason"] = "El token no puede escribir en ese repositorio|The token can't write to that repository"
    else:
        out["ok"] = True
    return out


# ------------------------------------------------------------------ qué se sube
def prompt_manifest():
    """Versión de los módulos de prompt de Maestro (nombre, hash y tamaño): para saber con qué prompts se aprendió."""
    import assistant
    mods = []
    for name in sorted(dir(assistant)):
        v = getattr(assistant, name)
        if name.isupper() and name.endswith(("_PROMPT", "_NOTE")) and isinstance(v, str):
            mods.append({"name": name, "sha256": hashlib.sha256(v.encode("utf-8")).hexdigest(), "chars": len(v)})
    return {"version": 1, "modules": mods}


def evidence_export(memory):
    """Las pruebas de cada candidata, atadas al uid de la memoria (el id cambia de un ordenador a otro)."""
    with memory.lock:
        rows = memory.db.execute("SELECT m.uid, e.ts, e.kind, e.excerpt, e.song_id FROM mevidence e JOIN memories m ON m.id = e.mid ORDER BY e.id").fetchall()
    return [{"uid": r[0], "ts": r[1], "kind": r[2], "excerpt": r[3], "song_id": r[4]} for r in rows]


def candidates_export(memory):
    """Las candidatas del Learning Lab (pendientes): la sincronización de memoria nunca las sube, el repositorio de datos sí."""
    with memory.lock:
        rows = memory.db.execute("SELECT uid, scope, scope_key, text, text_en, subject, source, evidence, note, created, updated "
                                 "FROM memories WHERE status = 'pending' ORDER BY id").fetchall()
    cols = ("uid", "scope", "scope_key", "text", "text_en", "subject", "source", "evidence", "note", "created", "updated")
    return [dict(zip(cols, r)) for r in rows]


def executions_export(ledger):
    with ledger.lock:
        cur = ledger.db.execute("SELECT * FROM executions ORDER BY ts DESC LIMIT ?", (MAX_EXEC,))
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def snapshot(cfg, memory, ledger):
    """{ruta: texto} con las áreas activas, y cuántas cosas lleva cada una. Nunca incluye config.json ni tokens."""
    s = settings(cfg)
    files, counts = {}, {}
    if s["memory"] and memory:
        mf = memory.backup_files("memory")
        files.update(mf)
        counts["memory"] = len(mf)
    if s["learning"] and memory:
        ev = evidence_export(memory)
        cands = candidates_export(memory)
        files["learning/evidence.json"] = json.dumps({"version": 1, "evidence": ev}, ensure_ascii=False, indent=1)
        files["learning/candidates.json"] = json.dumps({"version": 1, "candidates": cands}, ensure_ascii=False, indent=1)
        counts["learning"] = len(ev) + len(cands)
    if s["executions"] and ledger:
        ex = executions_export(ledger)
        files["executions/executions.json"] = json.dumps({"version": 1, "executions": ex}, ensure_ascii=False)
        counts["executions"] = len(ex)
    if s["prompts"]:
        pm = prompt_manifest()
        files["prompts/manifest.json"] = json.dumps(pm, ensure_ascii=False, indent=1)
        counts["prompts"] = len(pm["modules"])
    return files, counts


def local_counts(cfg, memory, ledger):
    """Cuánto hay aquí en cada área (para el gráfico: aquí frente al repositorio)."""
    out = {"memory": 0, "learning": 0, "executions": 0, "prompts": len(prompt_manifest()["modules"])}
    if memory:
        out["memory"] = len(memory.backup_files("memory"))   # lo mismo que cuenta la subida
        out["learning"] = len(evidence_export(memory)) + len(candidates_export(memory))
    if ledger:
        with ledger.lock:
            out["executions"] = ledger.db.execute("SELECT COUNT(*) FROM executions").fetchone()[0]
        out["executions"] = min(out["executions"], MAX_EXEC)   # la subida lleva como mucho MAX_EXEC
    return out


def push(cfg, memory, ledger):
    """Comprueba que es privado y sube un commit con todas las áreas activas. Devuelve {ok, counts, commit_url} o {error}."""
    s = settings(cfg)
    if not s["enabled"]:
        return {"skipped": True}
    chk = check(cfg)
    if not chk["ok"]:
        return {"error": chk["reason"], "check": chk}
    files, counts = snapshot(cfg, memory, ledger)
    if not files:
        return {"skipped": True, "check": chk}
    r = github.commit_files(derived(cfg), files, message="Copia de datos de Tidal Studio (memoria, aprendizaje, ejecuciones, prompts)")
    return {"ok": True, "counts": counts, "check": chk, "unchanged": bool(r.get("unchanged")), "commit_url": r.get("commit_url") or "", "ts": time.time()}


# ------------------------------------------------------------------ restaurar
def _remote(cfg):
    d = derived(cfg)
    return {a: github.read_folder(d, a) for a in AREAS}


def restore(cfg, memory, ledger, apply=False):
    """Vista previa (apply=False) o aplicación (apply=True) de traer todo del repositorio a este ordenador.
    Nunca pisa lo que ya hay: las memorias usan la misma lógica de sincronización de siempre; pruebas y ejecuciones solo
    añaden lo que falta."""
    chk = check(cfg)
    if not chk["ok"]:
        return {"error": chk["reason"], "check": chk}
    rem = _remote(cfg)
    out = {"check": chk, "applied": bool(apply), "areas": {}}
    # memoria
    mem_files = rem.get("memory") or {}
    remote, bad = memory.parse_remote(mem_files, "memory") if memory else ({}, [])
    plan = memory.sync_plan(remote) if memory else []
    counts = {}
    for p in plan:
        counts[p["action"]] = counts.get(p["action"], 0) + 1
    out["areas"]["memory"] = {"files": len(mem_files), "plan": counts, "bad": len(bad)}
    # aprendizaje
    ev_new = 0
    ev_txt = (rem.get("learning") or {}).get("learning/evidence.json")
    ev_rows = []
    if ev_txt:
        try:
            ev_rows = json.loads(ev_txt).get("evidence") or []
        except ValueError:
            ev_rows = []
    cand_txt = (rem.get("learning") or {}).get("learning/candidates.json")
    cand_rows = []
    if cand_txt:
        try:
            cand_rows = json.loads(cand_txt).get("candidates") or []
        except ValueError:
            cand_rows = []
    out["areas"]["learning"] = {"files": (1 if ev_txt else 0) + (1 if cand_txt else 0), "rows": len(ev_rows) + len(cand_rows)}
    # ejecuciones
    ex_txt = (rem.get("executions") or {}).get("executions/executions.json")
    ex_rows = []
    if ex_txt:
        try:
            ex_rows = json.loads(ex_txt).get("executions") or []
        except ValueError:
            ex_rows = []
    out["areas"]["executions"] = {"files": 1 if ex_txt else 0, "rows": len(ex_rows)}
    # prompts (solo se compara)
    pm_txt = (rem.get("prompts") or {}).get("prompts/manifest.json")
    same = None
    if pm_txt:
        try:
            theirs = {m["name"]: m["sha256"] for m in json.loads(pm_txt).get("modules") or []}
            mine = {m["name"]: m["sha256"] for m in prompt_manifest()["modules"]}
            same = {"same": sum(1 for k, v in theirs.items() if mine.get(k) == v), "different": sum(1 for k, v in theirs.items() if mine.get(k) != v)}
        except ValueError:
            same = None
    out["areas"]["prompts"] = {"files": 1 if pm_txt else 0, **(same or {})}
    if not apply:
        return out
    if memory and plan:   # solo lo que falta aquí: nada se borra ni se pisa al restaurar
        out["areas"]["memory"]["pulled"] = memory.apply_pull([p for p in plan if p["action"] == "pull"], remote)
    if memory and (ev_rows or cand_rows):
        cand_new = 0
        with memory.lock, memory.db:
            have_uid = {r[0] for r in memory.db.execute("SELECT uid FROM memories").fetchall()}
            for c in cand_rows:
                if not isinstance(c, dict) or not c.get("uid") or c["uid"] in have_uid or not c.get("text"):
                    continue
                memory.db.execute("INSERT INTO memories (uid, scope, scope_key, text, text_en, subject, source, evidence, status, auto, note, created, updated) "
                                  "VALUES (?,?,?,?,?,?,?,?,'pending',0,?,?,?)",
                                  (c["uid"], c.get("scope") or "global", c.get("scope_key") or "", c["text"], c.get("text_en") or "", c.get("subject") or "",
                                   c.get("source") or "restore", int(c.get("evidence") or 1), c.get("note") or "", c.get("created") or time.time(), c.get("updated") or time.time()))
                cand_new += 1
            by_uid = {r[0]: r[1] for r in memory.db.execute("SELECT uid, id FROM memories").fetchall()}
            have = {(r[0], r[1], r[2]) for r in memory.db.execute("SELECT mid, ts, excerpt FROM mevidence").fetchall()}
            for e in ev_rows:
                mid = by_uid.get(e.get("uid"))
                if mid is None or (mid, e.get("ts"), e.get("excerpt")) in have:
                    continue
                memory._evidence(mid, e.get("kind") or "", e.get("excerpt") or "", e.get("song_id") or "")
                memory.db.execute("UPDATE mevidence SET ts = ? WHERE id = (SELECT MAX(id) FROM mevidence)", (e.get("ts") or time.time(),))
                ev_new += 1
        out["areas"]["learning"]["added"] = ev_new + cand_new
    if ledger and ex_rows:
        added = 0
        with ledger.lock, ledger.db:
            cols = [r[1] for r in ledger.db.execute("PRAGMA table_info(executions)")]
            for r in ex_rows:
                if not isinstance(r, dict) or not r.get("id"):
                    continue
                use = [c for c in cols if c in r]
                cur = ledger.db.execute(f"INSERT OR IGNORE INTO executions ({', '.join(use)}) VALUES ({', '.join('?' * len(use))})", [r[c] for c in use])
                added += cur.rowcount
        out["areas"]["executions"]["added"] = added
    return out
