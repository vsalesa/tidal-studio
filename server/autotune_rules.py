"""Recetario de reglas R1-R8, escalera de des-andamiaje y puerta determinista de Autotune (etapa B). 0 tokens.

Cada regla devuelve candidatos {rule, key, old, new, step_from, evidence[{metric,value,n,window_days,role?}], expected, risk, title_en/es,
role?, n, min_n, allowed?}. Los umbrales salen del registro (autotune.rules.*, agents.learning.*). R1/R2 son la lógica de
agentquality.maybe_try_local / maybe_propose, sin efectos laterales. R8 (guarda de reversión) vive en autotune.observe().

La puerta (gate) es lo único que decide si un candidato pasa; también revisa lo que sugiera el revisor LLM. Lección 0.36.1: nada actúa sobre
un valor inventado; toda evidencia se recalcula aquí y debe coincidir con lo que dice el candidato.
"""
import time

import agents
import autotune_metrics as M
import tunables

DAY = 86400
RULES = ("R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8")


class Ctx:
    """Datos de una pasada: configuración, libro, agentes, almacén de cambios y ventanas de filas en caché."""

    def __init__(self, cfg, ledger, agents_store, store, app_version="", now=None, window_days=30, provider=None):
        self.cfg, self.ledger, self.agents, self.store = cfg, ledger, agents_store, store
        self.app_version, self.now, self.window_days = app_version, now or time.time(), window_days
        self.provider = provider or (cfg or {}).get("provider") or "?"
        self._rows = {}
        self._snaps = None

    def thr(self, name):
        return tunables.get(self.cfg, "autotune.rules." + name)

    @property
    def snaps(self):
        if self._snaps is None:
            self._snaps = M.version_snaps()
        return self._snaps

    def rows_for(self, days):
        d = int(days)
        if d not in self._rows:
            self._rows[d] = M.fetch(self.ledger, self.agents, self.now - d * DAY, None) if self.ledger else []
        return self._rows[d]

    def rows(self):
        return self.rows_for(self.window_days)

    def metrics(self):
        return M.compute(self.rows(), self.snaps)

    def cap_now(self):
        return tunables.get(self.cfg, "router.max_tokens") or M.AUTO_CAP

    def feedback(self, role, n):
        """Los últimos n tipos de señal del rol (más recientes primero), de agents.db."""
        if not self.agents:
            return []
        with self.agents.lock:
            return [r[0] for r in self.agents.db.execute("SELECT kind FROM feedback WHERE role=? ORDER BY ts DESC LIMIT ?", (role, int(n)))]

    def role_bad_json(self, role, last):
        if not self.agents:
            return 0
        with self.agents.lock:
            return int(self.agents.db.execute("SELECT COUNT(*) FROM (SELECT schema_ok FROM events WHERE role=? ORDER BY ts DESC LIMIT ?) WHERE schema_ok=0", (role, int(last))).fetchone()[0])


def _ev(metric, value, n=None, days=30, **kw):
    return {"metric": metric, "value": value, "n": n, "window_days": days, **kw}


def _cand(ctx, rule, key, old, new, evidence, expected, title_en, title_es, n, min_n, step_from=None, role=None, risk=None, allowed=None, explanation=""):
    e = tunables.entry(key)
    return {"rule": rule, "key": key, "old": old, "new": new, "step_from": old if step_from is None else step_from, "evidence": evidence, "expected": expected,
            "risk": risk or (e["risk"] if e else "high"), "title_en": title_en, "title_es": title_es, "role": role, "n": n, "min_n": min_n,
            "allowed": allowed, "explanation": explanation or expected, "source": "rule"}


def _num_allowed(key, base):
    """Intervalo permitido para un valor numérico dado el paso máximo (para el revisor LLM)."""
    e = tunables.entry(key)
    if not e or e["max_step"] is None or e["type"] not in ("int", "float"):
        return None
    d = abs(base) * e["max_step"] if e["step"] == "pct" else e["max_step"]
    lo, hi = base - d, base + d
    if e["min"] is not None:
        lo = max(lo, e["min"])
    if e["max"] is not None:
        hi = min(hi, e["max"])
    return [round(lo, 4), round(hi, 4)]


# ---------------------------------------------------------------- motores por rol
def _chain(cfg, sid):
    return agents.role_engines(cfg, sid)


def promote_chain(chain, to):
    """Misma semántica que agentquality.apply_engine_change: `to` al frente y el resto detrás."""
    return [to] + [e for e in chain if e != to]


def r1_try_local(ctx):
    L = agents.settings(ctx.cfg)["learning"]
    out = []
    if L["mode"] == "log":
        return out
    N, amin = L["successes_to_try_local"], ctx.thr("accept_min")
    for sid in agents.SPECIALISTS:
        chain = _chain(ctx.cfg, sid)
        if "local" in chain:
            continue
        kinds = ctx.feedback(sid, N)
        if len(kinds) < N or any(k not in M.GOOD for k in kinds) or ctx.role_bad_json(sid, N):
            continue
        out.append(_cand(ctx, "R1", f"agents.roles.{sid}.engines", chain, promote_chain(chain, "local"),
                         [_ev("role_last_n_wins", N, N, 0, role=sid, n_window=N), _ev("role_bad_json", 0, N, 0, role=sid, n_window=N)],
                         "Free answers from the local model for this role; Maestro stays as fallback.",
                         f"Try the local model for {sid}", f"Probar el modelo local en {sid}", N, N, role=sid, risk="high",
                         explanation=f"{N} accepted answers in a row (accept >= {amin}), no JSON repairs."))
    return out


def r2_move_up(ctx):
    L = agents.settings(ctx.cfg)["learning"]
    out = []
    if L["mode"] == "log":
        return out
    for sid in agents.SPECIALISTS:
        chain = _chain(ctx.cfg, sid)
        if len(chain) < 2:
            continue
        kinds = ctx.feedback(sid, L["window"])
        fails = sum(k in M.BAD for k in kinds)
        wins = sum(k in M.GOOD for k in kinds)
        if fails < L["failures_to_propose"] or wins >= fails:
            continue
        out.append(_cand(ctx, "R2", f"agents.roles.{sid}.engines", chain, promote_chain(chain, chain[1]),
                         [_ev("role_last_n_fails", fails, len(kinds), 0, role=sid, n_window=L["window"])],
                         "Fewer undone or rejected answers for this role.", f"Move {sid} up to {chain[1]}", f"Subir {sid} a {chain[1]}", len(kinds), L["failures_to_propose"],
                         role=sid, risk="high", explanation=f"{fails} failures out of {len(kinds)} recent signals with {chain[0]}."))
    return out


# ---------------------------------------------------------------- parámetros
def r3_trim(ctx):
    m, cap = ctx.metrics(), ctx.cap_now()
    stored = tunables.get(ctx.cfg, "router.max_tokens")
    p95, n = m["gen_out_p95"], m["gen_out_n"]
    if n < ctx.thr("min_requests") or p95 is None or m["truncations"] or p95 >= ctx.thr("trim_ratio") * cap:
        return []
    new = max(300, int(round(p95 * ctx.thr("trim_headroom"))), int(round(cap * 0.75)))   # nunca más que un paso (−25 %)
    if new >= cap:
        return []
    return [_cand(ctx, "R3", "router.max_tokens", stored, new, [_ev("gen_out_p95", p95, n), _ev("cap_effective", cap, n), _ev("truncations", 0, n)],
                  "Fewer tokens reserved per answer; same answers.", f"Trim max tokens to {new}", f"Recortar el máximo de tokens a {new}", n, ctx.thr("min_requests"),
                  step_from=cap, allowed=_num_allowed("router.max_tokens", cap),
                  explanation=f"p95 of output is {p95} tokens, under {int(ctx.thr('trim_ratio') * 100)}% of the {cap} cap, with no truncations.")]


def r4_raise(ctx):
    m, cap = ctx.metrics(), ctx.cap_now()
    if m["truncations"] < ctx.thr("truncations_to_raise"):
        return []
    stored = tunables.get(ctx.cfg, "router.max_tokens")
    new = min(16000, int(round(cap * 1.25)))
    if new <= cap:
        return []
    return [_cand(ctx, "R4", "router.max_tokens", stored, new, [_ev("truncations", m["truncations"], m["remote_n"]), _ev("cap_effective", cap, m["remote_n"])],
                  "Fewer cut-off answers.", f"Raise max tokens to {new}", f"Subir el máximo de tokens a {new}", m["remote_n"], ctx.thr("truncations_to_raise"), step_from=cap,
                  allowed=_num_allowed("router.max_tokens", cap), explanation=f"{m['truncations']} answers filled at least 95% of the {cap} token cap.")]


def r5_diet(ctx):
    m = ctx.metrics()
    g, n = m["goodput"]["rate"], m["timed"]
    slo = M.ledgermod.SLO_START_MS
    if n < ctx.thr("min_requests") or g is None or g * 100 >= ctx.thr("goodput_min") or (m["ttft_p50"] or 0) <= slo or (m["tokens_in_p50"] or 0) < ctx.thr("ctx_tokens_in"):
        return []
    ev = [_ev("goodput_pct", round(100 * g, 1), n), _ev("ttft_p50", m["ttft_p50"], n), _ev("tokens_in_p50", m["tokens_in_p50"], m["remote_n"])]
    skills = tunables.get(ctx.cfg, "limits.skills_loaded")
    if skills > tunables.entry("limits.skills_loaded")["min"]:
        return [_cand(ctx, "R5", "limits.skills_loaded", skills, skills - 1, ev, "Smaller prompts, faster first token.", "Load one skill fewer",
                      "Cargar una skill menos", n, ctx.thr("min_requests"), allowed=_num_allowed("limits.skills_loaded", skills),
                      explanation=f"Goodput {round(100 * g, 1)}% is under {ctx.thr('goodput_min')}% and first token p50 {m['ttft_p50']} ms is over the {slo} ms goal with large prompts.")]
    rag = tunables.get(ctx.cfg, "limits.rag_simple")
    new = int(round(rag * 0.75))
    if new < tunables.entry("limits.rag_simple")["min"] or new >= rag:
        return []
    return [_cand(ctx, "R5", "limits.rag_simple", rag, new, ev, "Smaller prompts, faster first token.", "Lower the simple retrieval budget", "Bajar el presupuesto de búsqueda simple",
                  n, ctx.thr("min_requests"), allowed=_num_allowed("limits.rag_simple", rag))]


def r6_timeout(ctx):
    rows = [r for r in ctx.rows() if r["outcome"] == "cancelled" and (r["gen_out"] or 0) > 0]
    if len(rows) < ctx.thr("cancel_min"):
        return []
    cur = tunables.get(ctx.cfg, "ai_timeout")
    new = min(1800, int(round(cur * 1.25)))
    if new <= cur:
        return []
    return [_cand(ctx, "R6", "ai_timeout", cur, new, [_ev("cancelled_progressing", len(rows), len(ctx.rows()))], "Fewer answers cut off while still being written.",
                  f"Raise the AI timeout to {new} s", f"Subir el tiempo límite de la IA a {new} s", len(ctx.rows()), ctx.thr("cancel_min"), allowed=_num_allowed("ai_timeout", cur),
                  explanation=f"{len(rows)} requests were cancelled while text was still arriving.")]


def r7_strict(ctx):
    bad = [r for r in ctx.rows() if r["engine"] == "local" and any(k in M.BAD for k in r["fb"])]
    if len(bad) < ctx.thr("bad_to_strict"):
        return []
    cur = tunables.get(ctx.cfg, "limits.lm_conf")
    new = round(min(1.0, cur + 0.05), 2)
    if new <= cur:
        return []
    return [_cand(ctx, "R7", "limits.lm_conf", cur, new, [_ev("local_bad", len(bad), len([r for r in ctx.rows() if r["engine"] == "local"]))],
                  "Fewer wrong local answers.", f"Make the local gate stricter ({new})", f"Endurecer el filtro del modelo local ({new})", len(bad), ctx.thr("bad_to_strict"),
                  allowed=_num_allowed("limits.lm_conf", cur), explanation=f"{len(bad)} local answers were undone or complained about.")]


def candidates(ctx):
    out = []
    for fn in (r1_try_local, r_ladder_up, r2_move_up, r3_trim, r4_raise, r5_diet, r6_timeout, r7_strict):
        try:
            out += fn(ctx)
        except Exception as e:  # noqa: BLE001  una regla rota no tira las demás
            print(f"[autotune] {fn.__name__}: {e}")
    return out


# ---------------------------------------------------------------- escalera de des-andamiaje
def ladder(ctx, recipes=None):
    """Un paso 1-4 por rol: 1 solo remoto · 2 local primero con respaldo · 3 solo local · 4 receta/regla sin tokens."""
    out = []
    for sid in agents.SPECIALISTS:
        chain = _chain(ctx.cfg, sid)
        step = 1 if "local" not in chain else (3 if chain == ["local"] else 2)
        if recipes and any(r.get("role") == sid and r.get("status") == "active" for r in recipes):
            step = 4
        hist = [c for c in ctx.store.history_for_key(f"agents.roles.{sid}.engines", 20) if c["status"] in ("applied", "observing", "kept", "reverted")] if ctx.store else []
        last = hist[0] if hist else None
        kinds = ctx.feedback(sid, 50)
        sig = sum(k in M.GOOD or k in M.BAD for k in kinds)
        acc = round(sum(k in M.GOOD for k in kinds) / sig, 3) if sig else None
        promo = None
        if step == 2 and sig >= ctx.thr("min_signals") and (acc or 0) >= ctx.thr("accept_min") and not ctx.role_bad_json(sid, 50):
            promo = "R-local-only"
        out.append({"role": sid, "step": step, "chain": chain, "signals": sig, "accept": acc, "last_change_ts": (last["resolved_ts"] or last["ts"]) if last else None,
                    "last_change": last["status"] if last else None, "can_promote": promo is not None})
    return out


def r_ladder_up(ctx):
    """Paso 2 → 3: solo local, cuando el local ya acierta con la calidad exigida (alto riesgo, siempre con aprobación)."""
    out = []
    for row in ladder(ctx):
        sid = row["role"]
        if row["step"] != 2 or not row["can_promote"]:
            continue
        chain = row["chain"]
        out.append(_cand(ctx, "R1", f"agents.roles.{sid}.engines", chain, ["local"],
                         [_ev("role_accept", row["accept"], row["signals"], 0, role=sid, n_window=50), _ev("role_bad_json", 0, row["signals"], 0, role=sid, n_window=50)],
                         "No remote fallback for this role.", f"Local only for {sid}", f"Solo modelo local en {sid}", row["signals"], ctx.thr("min_signals"), role=sid, risk="high",
                         explanation=f"Local first has accepted {row['accept']} over {row['signals']} signals."))
    return out


# ---------------------------------------------------------------- memoria de «probado y falló»
def failed_before(ctx, key, new):
    """¿Se revirtió ya este mismo valor para esta clave en el mismo contexto (versión de la app y proveedor)?"""
    for c in ctx.store.history_for_key(key, 30) if ctx.store else []:
        if c["status"] == "reverted" and c["new"] == new and c["source"] != "migration":
            cx = (c.get("observe") or {}).get("ctx") or {}
            if not cx or (cx.get("app") == ctx.app_version and cx.get("provider") == ctx.provider):
                return c
    return None


# ---------------------------------------------------------------- puerta determinista
def recompute_evidence(ctx, ev):
    """Valor actual de una pieza de evidencia (o None si no se puede recalcular)."""
    name, role = ev.get("metric"), ev.get("role")
    days = int(ev.get("window_days") or ctx.window_days)
    nwin = int(ev.get("n_window") or 0)
    if name == "role_last_n_wins" and role:
        return sum(k in M.GOOD for k in ctx.feedback(role, nwin)) if nwin else None
    if name == "role_last_n_fails" and role:
        return sum(k in M.BAD for k in ctx.feedback(role, nwin)) if nwin else None
    if name == "role_bad_json" and role and nwin:
        return ctx.role_bad_json(role, nwin)
    if name == "role_accept" and role and nwin:
        kinds = ctx.feedback(role, nwin)
        s = sum(k in M.GOOD or k in M.BAD for k in kinds)
        return round(sum(k in M.GOOD for k in kinds) / s, 3) if s else None
    if name == "cap_effective":
        return ctx.cap_now()
    if name == "cancelled_progressing":
        return len([r for r in ctx.rows_for(days) if r["outcome"] == "cancelled" and (r["gen_out"] or 0) > 0])
    if name == "local_bad":
        return len([r for r in ctx.rows_for(days) if r["engine"] == "local" and any(k in M.BAD for k in r["fb"])])
    return M.recompute(name, {"role": role, "snaps": ctx.snaps}, ctx.rows_for(days))


def _close(a, b):
    try:
        return abs(float(a) - float(b)) <= max(0.01, 0.005 * abs(float(b)))
    except (TypeError, ValueError):
        return False


def gate(ctx, cand, state):
    """(True, "") o (False, motivo). state = {"accepted": n de esta pasada, "traced": [candidatos de las reglas]}."""
    key, new = cand.get("key"), cand.get("new")
    e = tunables.entry(key) if isinstance(key, str) else None
    if not e:
        return False, "key not in registry"
    if e["frozen"] or e["const"] or e["section"].startswith("autotune"):
        return False, "key is frozen"
    ok, why = tunables.validate(key, new)
    if not ok:
        return False, f"value rejected: {why}"
    if not tunables.check_step(key, cand.get("step_from", cand.get("old")), new):
        return False, "step larger than allowed"
    tr = [t for t in state.get("traced", []) if t["rule"] == cand.get("rule") and t["key"] == key]
    if cand.get("rule") not in RULES or not tr:
        return False, "does not trace to a rule candidate"
    al = tr[0].get("allowed")
    if cand.get("source") == "llm" and al is not None and not (al[0] - 1e-9 <= float(new) <= al[1] + 1e-9):
        return False, "value outside the range the rule allows"
    if cand.get("source") == "llm" and al is None and new != tr[0]["new"]:
        return False, "value differs from the rule candidate"
    evs = cand.get("evidence") or []
    if not evs:
        return False, "no evidence"
    for ev in evs:
        cur = recompute_evidence(ctx, ev)
        if cur is None or not _close(cur, ev.get("value")):
            return False, f"evidence does not match: {ev.get('metric')} says {ev.get('value')}, recomputed {cur}"
    if (cand.get("n") or 0) < (cand.get("min_n") or 0):
        return False, "sample too small"
    cd = tunables.get(ctx.cfg, "autotune.cooldown_days")
    for c in ctx.store.history_for_key(key, 10) if ctx.store else []:
        if c["status"] in ("applied", "observing", "kept", "reverted") and ctx.now - (c["resolved_ts"] or c["ts"]) < cd * DAY:
            return False, f"cooldown ({cd} days) not over"
    if state.get("accepted", 0) >= tunables.get(ctx.cfg, "autotune.max_changes_per_run"):
        return False, "run cap reached"
    if ctx.store and ctx.store.open_for_key(key, ("approved", "applied", "observing")):
        return False, "another change of this key is observing"
    if ctx.store and failed_before(ctx, key, new):
        return False, "tried and failed before in the same context"
    return True, ""
