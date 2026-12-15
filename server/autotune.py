"""Maestro Autotune (etapa B): el motor que ajusta los parámetros de Maestro a partir de lo ya ocurrido. Fuera de la ruta de peticiones.

Piezas: autotune_metrics (métricas e impacto) · autotune_rules (R1-R8, escalera y puerta) · autotune_learn (recetas, ejemplos, caché)
· tunechanges (tabla tune_changes y estado). Aquí: política de avisos, revisor LLM opcional, planificador, aplicar/deshacer/observar,
tarjetas del chat y la lógica de la API (app.py solo enruta).

Principios: el determinista decide, el LLM solo aconseja y la puerta lo revisa todo (lección 0.36.1); en modo «approval» nada se
aplica sin pulsar Aprobar; las de riesgo alto necesitan siempre aprobación explícita; todo cambio es una versión de parámetros y se
puede deshacer. Una pasada nunca corre dentro de una petición: la lanza un hilo de fondo o el temporizador.
"""
import copy
import json
import re
import threading
import time
import unicodedata

import agents
import autotune_learn as learnmod
import autotune_metrics as M
import autotune_rules as R
import paramversions
import tunables
from tunechanges import LIVE, OPEN

DAY = 86400
RANK = {"low": 0, "medium": 1, "high": 2}
KEYS = [k for k in tunables.AUTOTUNE_DEFAULTS]
PRESETS = {   # lo que rellena cada preset (editar cualquiera lo pasa a «custom»)
    "silent": {"card_min_risk": "high", "max_cards_per_day": 0, "card_style": "digest", "quiet_moments_only": True, "notify_verdicts": "none",
               "run_every": "weekly", "min_hours_between_runs": 24, "proposal_every_days": 7},
    "balanced": {"card_min_risk": "medium", "max_cards_per_day": 1, "card_style": "digest", "quiet_moments_only": True, "notify_verdicts": "reverts_only",
                 "run_every": "requests", "run_every_n": 50, "min_hours_between_runs": 24, "proposal_every_days": 1},
    "detailed": {"card_min_risk": "low", "max_cards_per_day": 10, "card_style": "each", "quiet_moments_only": True, "notify_verdicts": "all",
                 "run_every": "requests", "run_every_n": 20, "min_hours_between_runs": 24, "proposal_every_days": 0},
}
PHRASES = {   # frases exactas (sin tildes, minúsculas, sin puntuación): nunca las interpreta un LLM
    "run": {"run autotune", "run auto tune", "ejecuta autotune", "ejecutar autotune", "lanza autotune", "lanzar autotune"},
    "undo": {"undo last tune", "undo last autotune", "deshaz el ultimo ajuste", "deshacer el ultimo ajuste", "deshaz el ultimo autotune", "deshacer ultimo ajuste"},
}


def _norm(t):
    t = unicodedata.normalize("NFKD", str(t or "").lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", t).split())


def _L(lang):
    return lambda es, en: en if str(lang or "es").startswith("en") else es


class _Invalid(Exception):
    """Aborta una actualización de configuración sin guardar."""


class _Stop(Exception):
    def __init__(self, result):
        super().__init__("stop")
        self.result = result


class Engine:
    def __init__(self, store, learn, ledger, agents_store, load_config, save_config, app_version="", backup=None, llm_call=None, now=time.time, update_config=None):
        self.store, self.learn, self.ledger, self.agents = store, learn, ledger, agents_store
        self.load_config, self.save_config, self.app_version, self.backup = load_config, save_config, app_version, backup
        self.llm_call = llm_call or self._default_llm
        self._cfg_lock = threading.RLock()
        self.update_config = update_config or self._update_config
        self.now = now
        self.lock = threading.RLock()
        self.running = False
        self._tick_ts = 0.0
        if store and agents_store:
            n = store.migrate_proposals(agents_store, backup, app_version)
            if n:
                print(f"[autotune] {n} propuestas migradas a tune_changes")

    # ---------------------------------------------------------------- ajustes
    def cfg(self):
        return self.load_config()

    def _update_config(self, fn, author="user", message=""):
        """Lectura-modificación-escritura de la configuración entera bajo un solo cerrojo (si la app no aporta el suyo)."""
        with self._cfg_lock:
            cfg = self.load_config()
            r = fn(cfg)
            self.save_config(cfg, author, message)
            return r

    def settings(self, cfg=None):
        cfg = cfg or self.cfg()
        return {k: tunables.get(cfg, "autotune." + k) for k in KEYS}

    def set_config(self, patch):
        """Valida y guarda ajustes de Autotune. Un preset rellena los valores finos; editar uno fino pasa el preset a «custom»."""
        errs, patch = {}, dict(patch or {})
        patch.pop("lang", None)   # la interfaz añade «lang» a todo POST; no es un ajuste
        if "notify" in patch and patch["notify"] in PRESETS:
            patch = {**PRESETS[patch["notify"]], **{k: v for k, v in patch.items() if k != "notify"}, "notify": patch["notify"]}
        elif any(k in patch for k in PRESETS["balanced"]) and "notify" not in patch:
            patch["notify"] = "custom"

        def mod(cfg):
            for k, v in patch.items():
                if k not in KEYS:
                    errs[k] = "unknown key"
                    continue
                try:
                    tunables.set(cfg, "autotune." + k, v)
                except ValueError as e:
                    errs[k] = str(e)
            if errs:
                raise _Invalid()

        try:
            self.update_config(mod, "user", "autotune settings")
        except _Invalid:
            return {"error": "invalid", "fields": errs}, 400
        return {"ok": True, "settings": self.settings(self.cfg())}, 200

    # ---------------------------------------------------------------- silenciar
    def _mutes(self, cfg=None):
        out, now = [], self.now()
        for s in (cfg or self.cfg()).get("autotune", {}).get("muted") or []:
            t, _, until = str(s).partition("|")
            if until and float(until or 0) < now:
                continue
            out.append({"target": t, "until": float(until) if until else None})
        return out

    def is_muted(self, rule, key):
        return any(m["target"] in (rule, key) for m in self._mutes())

    def mute(self, target, days=0):
        def mod(cfg):
            cur = [m for m in self._mutes(cfg) if m["target"] != target]
            cur.append({"target": target, "until": self.now() + days * DAY if days else None})
            cfg.setdefault("autotune", {})["muted"] = [m["target"] + (f"|{int(m['until'])}" if m["until"] else "") for m in cur]
        self.update_config(mod, "user", f"mute {target}")

    def unmute(self, target):
        def mod(cfg):
            cfg.setdefault("autotune", {})["muted"] = [m["target"] + (f"|{int(m['until'])}" if m["until"] else "") for m in self._mutes(cfg) if m["target"] != target]
        self.update_config(mod, "user", f"unmute {target}")

    # ---------------------------------------------------------------- política de avisos
    def plan(self, cand, cfg=None):
        """Qué hacer con un candidato que pasó la puerta. → {"action": apply|propose|inbox, "surface": card|digest|inbox|log, "badge": bool}.
        Suelo de seguridad: el riesgo alto SIEMPRE pide aprobación; en «approval» nada se aplica solo; el modo «automatic» aplica solo el riesgo bajo."""
        S = self.settings(cfg)
        risk, rank = cand["risk"], RANK[cand["risk"]]
        min_rank = RANK[S["card_min_risk"]]
        chat_ok = rank >= min_rank and S["max_cards_per_day"] > 0 and S["notify"] != "silent"
        surface = ("digest" if S["card_style"] == "digest" else "card") if chat_ok else "inbox"
        if S["mode"] == "automatic" and risk == "low" and cand.get("kind", "change") == "change":
            return {"action": "apply", "surface": surface if chat_ok else "log", "badge": not chat_ok}
        return {"action": "propose" if chat_ok else "inbox", "surface": surface, "badge": True}

    # ---------------------------------------------------------------- tarjetas
    def card(self, c):
        """Forma pública de un cambio para el chat y el panel (contrato con la UI)."""
        ob = c.get("observe") or {}
        res = c.get("result") or {}
        kind = "recipe" if c["kind"] == "recipe" else "change"
        return {"id": c["id"], "kind": kind, "title_en": c["title_en"], "title_es": c["title_es"], "key": c["key"], "from": c["old"], "to": c["new"],
                "evidence": c["evidence"], "expected": c["expected"], "risk": c["risk"], "state": c["status"], "rule": c["rule"], "source": c["source"],
                "explanation": c["explanation"], "ts": c["ts"], "version": c["version"], "reason": c.get("reason"), "role": c.get("role"),
                "observe": {"done": ob.get("done", 0), "total": ob.get("total", 0)} if ob and c["status"] in LIVE else None,
                "verdict": res.get("verdict"), "sparkline": res.get("sparkline") or [], "result": res or None}

    def verdict_card(self, c):
        res = c["result"] or {}
        return {**self.card(c), "kind": "verdict", "title_en": res.get("title_en") or c["title_en"], "title_es": res.get("title_es") or c["title_es"]}

    def _day(self):
        return time.strftime("%Y-%m-%d", time.localtime(self.now()))

    def cards(self, quiet=False, deliver=False):
        """Tarjetas que tocan ahora en el chat según la política. Solo en momentos tranquilos (si está activado); `deliver` las marca como mostradas."""
        S, now = self.settings(), self.now()
        if S["mode"] == "off":
            return {"cards": [], "reason": "off"}
        if S["quiet_moments_only"] and not quiet:
            return {"cards": [], "reason": "not_quiet"}
        day = self.store.kv_get("cards_day") or {}
        used = day.get("n", 0) if day.get("day") == self._day() else 0
        room = S["max_cards_per_day"] - used
        min_rank = RANK[S["card_min_risk"]]
        pend = [c for c in self.store.list(("proposed", "queued_in_inbox"), per=200, order="ASC")["changes"]
                if not c["notified_ts"] and RANK[c["risk"]] >= min_rank and not self.is_muted(c["rule"], c["key"])]
        applied = [c for c in self.store.list(("applied", "observing"), per=200, order="ASC")["changes"] if not c["notified_ts"] and c["source"] != "migration"
                   and RANK[c["risk"]] >= min_rank]
        vmode = S["notify_verdicts"]
        verd = [c for c in self.store.list(("kept", "reverted"), per=200, order="ASC")["changes"] if not c["verdict_notified"] and c["result"] and c["source"] != "migration"
                and (vmode == "all" or (vmode == "reverts_only" and c["status"] == "reverted"))]
        last_batch = self.store.kv_get("last_batch_ts") or 0
        gap_ok = now - last_batch >= S["proposal_every_days"] * DAY
        if not gap_ok:
            pend = []
        # un revert automático de R8 o una verificación mala no esperan al reparto de propuestas, pero sí respetan el tope diario (el distintivo no se silencia)
        items = [("change", c) for c in pend + applied] + [("verdict", c) for c in verd]
        if not items or room <= 0:
            return {"cards": [], "reason": "cap" if items else "none", "waiting": len(items)}
        out = []
        if S["card_style"] == "digest":
            cards = [self.card(c) if k == "change" else self.verdict_card(c) for k, c in items]
            out = [{"id": f"digest-{int(now)}", "kind": "digest", "title_en": f"Autotune: {len(cards)} item(s)", "title_es": f"Autotune: {len(cards)} elemento(s)", "key": None,
                    "from": None, "to": None, "evidence": [], "expected": "", "risk": max((x["risk"] for x in cards), key=lambda r: RANK[r]), "state": "proposed",
                    "observe": None, "verdict": None, "sparkline": [], "items": cards, "ts": now}]
            chosen = items
        else:
            chosen = items[:room]
            out = [self.card(c) if k == "change" else self.verdict_card(c) for k, c in chosen]
        if deliver and out:
            for k, c in chosen:
                if k == "verdict":
                    self.store.update(c["id"], verdict_notified=1)
                else:
                    self.store.update(c["id"], notified_ts=now)
                    if c["status"] == "queued_in_inbox":   # esperaba el reparto de propuestas: ahora sale en el chat (sigue aprobable)
                        self.store.set_status(c["id"], "proposed", "delivered")
            self.store.kv_set("cards_day", {"day": self._day(), "n": used + len(out)})
            if any(k == "change" and c["status"] in ("proposed", "queued_in_inbox") for k, c in chosen):
                self.store.kv_set("last_batch_ts", now)
        return {"cards": out, "reason": "ok"}

    def inbox(self):
        ch = self.store.list(("proposed", "queued_in_inbox"), per=200)["changes"]
        return [self.card(c) for c in ch if not self.is_muted(c["rule"], c["key"])]

    def badge(self):
        seen = self.store.kv_get("badge_seen_ts") or 0
        unseen = [c for c in self.store.list(("applied", "observing", "kept", "reverted"), per=100)["changes"] if (c["resolved_ts"] or c["ts"]) > seen and c["source"] != "migration"]
        return len(self.inbox()) + len(unseen)

    # ---------------------------------------------------------------- estado
    def status(self):
        S = self.settings()
        last = self.store.runs(1)
        runs = self.store.runs(200)
        nxt = self.next_run(S)
        return {"settings": S, "presets": PRESETS, "mode": S["mode"], "last_run": last[0] if last else None, "next_run": nxt, "running": self.running,
                "badge": self.badge(), "inbox": self.inbox(), "observing": [self.card(c) for c in self.store.list(("applied", "observing"), per=50)["changes"]],
                "pending_cards": self.cards(quiet=True, deliver=False)["cards"], "muted": self._mutes(), "phase_target": self.phase_target(S),
                "tokens_spent": {"in": sum(r["tokens_in"] for r in runs), "out": sum(r["tokens_out"] for r in runs), "runs": len(runs)},
                "param_version": paramversions.current_n(), "llm_available": self.llm_available(S)}

    def phase_target(self, S=None):
        S = S or self.settings()
        return S["phase_targets"][max(0, min(len(S["phase_targets"]) - 1, S["phase"] - 1))]

    def new_data(self):
        """Peticiones y señales nuevas desde la última pasada (0 → se salta la pasada sin gastar nada)."""
        last = self.store.kv_get("last_run_ts") or 0
        with self.ledger.lock:
            n = self.ledger.db.execute("SELECT COUNT(*) FROM executions WHERE ts>? AND COALESCE(answered_by,'')!='autotune'", (last,)).fetchone()[0]
        f = 0
        if self.agents:
            with self.agents.lock:
                f = self.agents.db.execute("SELECT COUNT(*) FROM feedback WHERE ts>?", (last,)).fetchone()[0]
        return int(n), int(f)

    def next_run(self, S=None):
        S = S or self.settings()
        last = self.store.kv_get("last_run_ts") or 0
        if S["mode"] == "off" or S["run_every"] == "manual":
            return {"kind": S["run_every"], "ts": None}
        gap = last + S["min_hours_between_runs"] * 3600
        if S["run_every"] == "requests":
            n, _f = self.new_data()
            return {"kind": "requests", "ts": None, "after_new_requests": max(0, S["run_every_n"] - n), "not_before": gap}
        lt = time.localtime(self.now())
        t = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, S["run_at_hour"], 0, 0, 0, 0, -1))
        while t <= self.now() or t <= last or (S["run_every"] == "weekly" and time.localtime(t).tm_wday != S["run_weekday"]):
            t += DAY
        return {"kind": S["run_every"], "ts": max(t, gap), "not_before": gap}

    def due(self, S=None):
        S = S or self.settings()
        now, last = self.now(), self.store.kv_get("last_run_ts") or 0
        if S["mode"] == "off" or S["run_every"] == "manual" or now - last < S["min_hours_between_runs"] * 3600:
            return False
        if S["run_every"] == "requests":
            return self.new_data()[0] >= S["run_every_n"]
        lt = time.localtime(now)
        slot = time.mktime((lt.tm_year, lt.tm_mon, lt.tm_mday, S["run_at_hour"], 0, 0, 0, 0, -1))
        if S["run_every"] == "weekly" and lt.tm_wday != S["run_weekday"]:
            return False
        return now >= slot and last < slot

    # ---------------------------------------------------------------- revisor LLM
    def llm_available(self, S=None):
        S = S or self.settings()
        if S["llm"] == "off":
            return False
        try:
            import localmodel
            if localmodel.RUNTIME.status(self.cfg())["state"] in ("ready", "running"):
                return True
        except Exception:  # noqa: BLE001
            pass
        return S["llm"] == "haiku"

    REVIEW_SYSTEM = ("You review parameter-tuning candidates for a music assistant. Reply ONLY with JSON: "
                     '{"items":[{"idx":int,"rank":int,"explanation":"<=200 chars plain language","value":number or null,"confidence":0..1,'
                     '"evidence":[{"metric":str,"value":number}]}]}. "value" must stay inside the candidate allowed range. Use only metric names and numbers present '
                     "in the input. Do not invent candidates.")

    def _default_llm(self, kind, system, user, cfg):
        """(texto, tokens_in, tokens_out) o lanza. kind = local | haiku. Local primero; Haiku con esfuerzo bajo."""
        t0 = time.time()
        if kind == "local":
            import localmodel
            raw, _ms = localmodel.RUNTIME.chat(cfg, [{"role": "system", "content": system}, {"role": "user", "content": user}], schema=None, max_tokens=400, json_mode=True)
            tin, tout = localmodel.RUNTIME.last_usage
            return raw, tin or 0, tout or 0
        import llm as llmmod
        c = agents.engine_cfg(cfg, "haiku")
        for sec in ("claudecode", "anthropic"):
            if isinstance(c.get(sec), dict):
                c[sec]["effort"] = "low"
        llmmod.take_usage()
        raw = llmmod.chat_completion(c, system, [{"role": "user", "content": user}], max_tokens=400)
        u = llmmod.take_usage()
        return raw, u.get("in", 0), u.get("out", 0)

    def review(self, ctx, cands, S):
        """Pide al revisor que ordene y explique los candidatos. → (candidatos reordenados/ajustados, uso). Cualquier fallo = sin cambios."""
        if S["llm"] == "off" or not cands:
            return cands, {"reviewer": None, "tokens_in": 0, "tokens_out": 0}
        m = ctx.metrics()
        agg = {"requests": m["n"], "goodput": m["goodput"]["rate"], "acceptance": m["acceptance"]["rate"], "tokens_per_accepted": m["tokens_per_accepted"],
               "remote_share": m["remote_share"], "local_share": m["local_share"]}
        user = json.dumps({"aggregate": agg, "candidates": [{"idx": i, "rule": c["rule"], "key": c["key"], "from": c["old"], "to": c["new"], "allowed": c.get("allowed"),
                                                             "risk": c["risk"], "evidence": c["evidence"]} for i, c in enumerate(cands)][:8]}, ensure_ascii=False)[:7000]
        kinds = ["local"] + (["haiku"] if S["llm"] == "haiku" else [])
        cfg = ctx.cfg
        for kind in kinds:
            t0 = time.time()
            try:
                raw, tin, tout = self.llm_call(kind, self.REVIEW_SYSTEM, user, cfg)
            except Exception as e:  # noqa: BLE001
                print(f"[autotune] review {kind}: {e}")
                continue
            if self.ledger:
                self.ledger.record_autotune("autotune review", tin, tout, kind, (time.time() - t0) * 1000)
            out = self.parse_review(raw, cands)
            if out is not None:
                return out, {"reviewer": kind, "tokens_in": tin or 0, "tokens_out": tout or 0}
        return cands, {"reviewer": None, "tokens_in": 0, "tokens_out": 0}

    @staticmethod
    def parse_review(raw, cands):
        """JSON estricto → candidatos reordenados. El valor y la evidencia del LLM entran tal cual: la puerta los recalcula y rechaza lo inventado."""
        try:
            data = json.loads(raw)
            items = data["items"]
            assert isinstance(items, list)
        except (ValueError, KeyError, TypeError, AssertionError):
            return None
        picked, seen = [], set()
        for it in sorted([i for i in items if isinstance(i, dict) and isinstance(i.get("idx"), int) and 0 <= i["idx"] < len(cands)], key=lambda i: i.get("rank") if isinstance(i.get("rank"), int) else 99):
            if it["idx"] in seen:
                continue
            seen.add(it["idx"])
            c = copy.deepcopy(cands[it["idx"]])
            if isinstance(it.get("explanation"), str) and it["explanation"].strip():
                c["explanation"] = it["explanation"].strip()[:300]
            v = it.get("value")
            if isinstance(v, (int, float)) and not isinstance(v, bool) and v != c["new"]:
                c["new"], c["source"] = v, "llm"
            ev = it.get("evidence")
            if isinstance(ev, list) and ev:
                base = {e["metric"]: e for e in c["evidence"]}
                c["evidence"] = [{**{k: x for k, x in base.get(e.get("metric"), {}).items() if k != "value"}, "metric": e.get("metric"), "value": e.get("value")}
                                 for e in ev if isinstance(e, dict)]
                c["source"] = "llm"
            picked.append(c)
        return picked + [c for i, c in enumerate(cands) if i not in seen]

    # ---------------------------------------------------------------- pasada
    def run(self, trigger="auto", force=False, claimed=False):
        """Una pasada de Autotune: observar, rulebook, aprendizaje, revisor, puerta y política. Nunca dentro de una petición.
        `claimed`: quien la lanza ya marcó `running` (así «Ejecutar ahora» se ve en curso antes de que arranque el hilo)."""
        with self.lock:
            if self.running and not claimed:
                return {"status": "busy"}
            self.running = True
        t0 = time.time()
        try:
            S = self.settings()
            if S["mode"] == "off":
                return self._skip(trigger, "off")
            n, f = self.new_data()
            if not force and n + f == 0:
                return self._skip(trigger, "no_new_data")
            cfg = self.cfg()
            ctx = R.Ctx(cfg, self.ledger, self.agents, self.store, self.app_version, self.now(), provider=cfg.get("provider"))
            obs = self.observe(ctx)
            self.learn.refresh_fewshot(self.agents, S_rule(cfg, "fewshot_cap"))
            self.learn.refresh_cache(self.agents, S_rule(cfg, "cache_max"))
            self.learn.prune()
            cands = R.candidates(ctx)
            traced = copy.deepcopy(cands)
            recipes = self.recipe_candidates(ctx)
            use_llm = S["llm"] != "off" and (cands or recipes)
            cands, usage = self.review(ctx, cands, S) if use_llm else (cands, {"reviewer": None, "tokens_in": 0, "tokens_out": 0})
            state = {"accepted": 0, "traced": traced}
            proposed = rejected = 0
            rid = None
            for c in cands + recipes:
                if not c["key"].startswith("recipe:") and self._same_open(c):
                    continue
                if self.is_muted(c["rule"], c["key"]):
                    self._record(c, "muted", "muted by user", rid)
                    continue
                ok, why = (R.gate(ctx, c, state) if not c["key"].startswith("recipe:") else self.gate_recipe(ctx, c, state))
                if not ok:
                    if self._record(c, "rejected_by_gate", why, rid):
                        rejected += 1
                    continue
                state["accepted"] += 1
                pl = self.plan(c, cfg)
                cid = self._record(c, "proposed" if pl["action"] == "propose" else "queued_in_inbox", "", rid, plan=pl)
                if cid:
                    proposed += 1
                    if c.get("recipe_id"):
                        self.learn.link_change(c["recipe_id"], cid)
                    if pl["action"] == "apply":
                        self._apply(cid, author=c["rule"])
            rid = self.store.add_run(trigger, "ok", candidates=len(cands) + len(recipes), proposed=proposed, rejected=rejected, tokens_in=usage["tokens_in"],
                                     tokens_out=usage["tokens_out"], reviewer=usage["reviewer"], ms=(time.time() - t0) * 1000,
                                     summary={"observed": obs, "new_requests": n, "new_signals": f})
            self.store.kv_set("last_run_ts", self.now())
            return {"status": "ok", "run": rid, "candidates": len(cands) + len(recipes), "proposed": proposed, "rejected": rejected, "observed": obs, **usage}
        finally:
            self.running = False

    def _skip(self, trigger, why):
        if trigger == "manual":
            self.store.add_run(trigger, "skipped", skipped=why)
        return {"status": "skipped", "reason": why}

    def _same_open(self, c):
        o = self.store.open_for_key(c["key"], OPEN)
        return bool(o and o["new"] == c["new"] and o["status"] in ("proposed", "queued_in_inbox"))

    def _record(self, c, status, why, run_id, plan=None):
        """Apunta un candidato como fila de tune_changes (una sola vez por clave/valor/motivo y día en rechazos)."""
        if status in ("rejected_by_gate", "muted"):
            for h in self.store.history_for_key(c["key"], 10):
                if h["status"] == status and h["new"] == c["new"] and (h["reason"] or "") == why and self.now() - h["ts"] < DAY:
                    return None
        return self.store.add(c["key"], c["old"], c["new"], c["rule"], c["evidence"], c.get("explanation", ""), c.get("expected", ""), c["risk"], status,
                              kind=c.get("kind", "change"), source=c.get("source", "rule"), title_en=c.get("title_en", ""), title_es=c.get("title_es", ""),
                              role=c.get("role"), run_id=run_id, app_version=self.app_version, reason=why, ts=self.now(),
                              observe={"ctx": {"app": self.app_version, "provider": self.cfg().get("provider")}, **({"recipe": c["recipe_id"]} if c.get("recipe_id") else {})})

    # ---------------------------------------------------------------- recetas
    def recipe_candidates(self, ctx):
        out = []
        k = int(ctx.thr("recipe_min_accepted"))
        for m in self.learn.mine_recipes(self.agents, k, ctx.thr("recipe_backtest_min")):
            spec, bt = m["spec"], m["backtest"]
            rid = self.learn.add_recipe(spec, bt, m["role"])
            name = spec["template"]
            ex_en = f"Learned recipe: '{name}', accepted {m['count']} times from the remote AI, backtest {bt['ok']}/{bt['accepted']}, would answer locally in about 0.1 s."
            out.append({"rule": "recipe", "key": f"recipe:{rid}", "old": None, "new": spec, "step_from": None, "kind": "recipe", "recipe_id": rid, "risk": "medium",
                        "evidence": [{"metric": "recipe_accepted", "value": bt["accepted"], "n": bt["accepted"], "window_days": 0, "recipe": rid},
                                     {"metric": "recipe_backtest_ok", "value": bt["ok"], "n": bt["accepted"], "window_days": 0, "recipe": rid},
                                     {"metric": "recipe_bad_matches", "value": bt["bad_matches"], "n": bt["matched"], "window_days": 0, "recipe": rid}],
                        "expected": ex_en, "explanation": ex_en, "title_en": f"Learned recipe: {name}", "title_es": f"Receta aprendida: {name}", "role": m["role"],
                        "n": bt["accepted"], "min_n": k, "source": "rule"})
        return out

    def gate_recipe(self, ctx, c, state):
        """Puerta de recetas: validador, rango, literales y prueba retrospectiva RECALCULADA (no se fía de la evidencia que trae)."""
        spec = c["new"]
        ok, why = learnmod.valid_spec(spec)
        if not ok:
            return False, why
        bt = self.learn.backtest(spec, self.agents)
        for ev in c["evidence"]:
            cur = {"recipe_accepted": bt["accepted"], "recipe_backtest_ok": bt["ok"], "recipe_bad_matches": bt["bad_matches"]}.get(ev["metric"])
            if cur is None or cur != ev["value"]:
                return False, f"evidence does not match: {ev['metric']}"
        if bt["accepted"] < ctx.thr("recipe_min_accepted") or bt["rate"] < ctx.thr("recipe_backtest_min") or bt["bad_matches"]:
            return False, "backtest failed"
        if state.get("accepted", 0) >= tunables.get(ctx.cfg, "autotune.max_changes_per_run"):
            return False, "run cap reached"
        return True, ""

    # ---------------------------------------------------------------- aplicar y deshacer
    def _set_value(self, cfg, c, value):
        key = c["key"]
        if key.endswith(".engines") and key.startswith("agents.roles."):
            sid = key.split(".")[2]
            if sid not in agents.SPECIALISTS:
                raise ValueError("unknown role")
            import agentquality
            if c.get("legacy_id") and c["source"] == "migration" and value and len(value) == 1:   # propuesta antigua: misma semántica que /api/agents/proposal
                new = agentquality.apply_engine_change(cfg, sid, value[0])
                cfg.clear()
                cfg.update(new)
                return
            ok, v = tunables.validate(key, value)
            if not ok:
                raise ValueError(v)
            a = dict(cfg.get("agents") or {})
            roles = dict(a.get("roles") or {})
            cur = dict(roles.get(sid) or {})
            cur["engines"] = v
            roles[sid] = cur
            a["roles"], a["profile"] = roles, "custom"
            cfg["agents"] = a
            return
        tunables.set(cfg, key, value)

    def _apply(self, cid, author=None):
        """Aplica un cambio (re-comprueba rango, congelado y que el valor siga como cuando se propuso). → (ok, mensaje)."""
        c = self.store.get(cid)
        if not c:
            return False, "not found"
        if c["kind"] == "recipe":
            ok, why = learnmod.valid_spec(c["new"])
            if not ok:
                return False, why
            self.learn.set_recipe_status((c["observe"] or {}).get("recipe"), "active")
            self.store.set_status(cid, "approved", "recipe approved")
            self.store.set_status(cid, "observing", "serving recipe", baseline=None, observe=self._observe_info(c))
            return True, "ok"
        e = tunables.entry(c["key"])
        if not e or e["frozen"] or e["const"] or e["section"].startswith("autotune"):
            return False, "key not tunable"
        base = M.compute(self._recent_rows(self._need(c)), M.version_snaps())

        def mod(cfg):
            cur = tunables.get(cfg, c["key"])
            if c["source"] != "migration" and cur != c["old"]:
                raise _Stop((False, "stale: the value changed since the proposal"))
            try:
                self._set_value(cfg, c, c["new"])
            except ValueError as ex:
                raise _Stop((False, str(ex)))
        try:
            self.update_config(mod, author or c["rule"], c["title_en"] or c["key"])
        except _Stop as st:
            return st.result
        self.store.set_status(cid, "approved", "approved")
        self.store.set_status(cid, "observing", "applied", version=paramversions.current_n(), baseline=self._base_brief(base), observe=self._observe_info(c))
        self._sync_legacy(c, "approved")
        return True, "ok"

    def _need(self, c):
        S = self.settings()
        return S["observe_requests"], S["observe_days"]

    def _observe_info(self, c):
        nreq, ndays = self._need(c)
        return {"start_ts": self.now(), "total": nreq, "days": ndays, "done": 0, "extended": False, "ctx": {"app": self.app_version, "provider": self.cfg().get("provider")},
                **({"recipe": (c.get("observe") or {}).get("recipe")} if c["kind"] == "recipe" else {})}

    @staticmethod
    def _base_brief(m):
        return {"n": m["n"], "goodput": m["goodput"]["rate"], "acceptance": m["acceptance"]["rate"], "signals": m["acceptance"]["signals"], "timed": m["timed"],
                "tokens_per_request": m["tokens_per_request"], "tokens_per_accepted": m["tokens_per_accepted"], "local_share": m["local_share"]}

    def _recent_rows(self, need, until=None):
        rows = M.fetch(self.ledger, self.agents, self.now() - 60 * DAY, until)
        return rows[-max(need[0] if isinstance(need, tuple) else need, 1):]

    def _revert(self, c, author="undo", note="undone"):
        if c["kind"] == "recipe":
            self.learn.demote_recipe((c["observe"] or {}).get("recipe"), note)
            self.store.set_status(c["id"], "reverted", note)
            return True, "ok"
        old = c["old"]

        def mod(cfg):
            try:
                self._set_value(cfg, {**c, "source": "x"}, old)
            except ValueError as ex:
                raise _Stop((False, str(ex)))
        try:
            self.update_config(mod, author, f"undo {c['key']}")
        except _Stop as st:
            return st.result
        self.store.set_status(c["id"], "reverted", note)
        self._sync_legacy(c, "reverted")
        return True, "ok"

    def _sync_legacy(self, c, status):
        """Mantiene la tabla antigua `proposals` (agents.db) al día para que /api/agents/proposal siga viendo lo mismo."""
        if c.get("legacy_id") and self.agents:
            try:
                import agentquality  # noqa: F401
                self.agents.resolve(c["legacy_id"], status)
            except Exception as e:  # noqa: BLE001
                print(f"[autotune] legacy sync: {e}")

    def sync_from_legacy(self, pid, status):
        """/api/agents/proposal acaba de resolver una propuesta antigua: se refleja aquí (sin volver a aplicar)."""
        with self.store.lock:
            r = self.store.db.execute("SELECT id FROM tune_changes WHERE legacy_id=?", (pid,)).fetchone()
        if not r:
            return None
        st = {"approved": "applied", "dismissed": "dismissed", "reverted": "reverted"}.get(status)
        return self.store.set_status(r[0], st, "via /api/agents/proposal") if st else None

    def mirror_proposal(self, prop):
        """Una propuesta creada en la petición por agentquality (R1/R2 de siempre) se refleja en tune_changes."""
        if not prop or not prop.get("id"):
            return None
        with self.store.lock:
            r = self.store.db.execute("SELECT id FROM tune_changes WHERE legacy_id=?", (prop["id"],)).fetchone()
        if r:
            return r[0]
        st = {"pending": "proposed", "approved": "applied"}.get(prop.get("status"), "proposed")
        return self.store.add(f"agents.roles.{prop['role']}.engines", [prop["from"]], [prop["to"]], "R1" if prop.get("kind") == "try_local" else "R2",
                              [{"metric": "legacy_proposal", "value": str(prop.get("reason") or "")}], prop.get("reason") or "", "", "high", st, source="migration",
                              title_en=f"{prop['role']}: {prop['from']} -> {prop['to']}", title_es=f"{prop['role']}: {prop['from']} -> {prop['to']}", role=prop["role"],
                              legacy_id=prop["id"], app_version=self.app_version)

    # ---------------------------------------------------------------- observación y veredictos (R8)
    def observe(self, ctx=None):
        """Avanza la observación de lo aplicado y emite veredictos. R8: si cae la calidad se revierte (automatic) o se propone revertir (approval)."""
        ctx = ctx or R.Ctx(self.cfg(), self.ledger, self.agents, self.store, self.app_version, self.now())
        out = {"kept": 0, "reverted": 0, "proposed_revert": 0, "inconclusive": 0}
        S = self.settings(ctx.cfg)
        drop = ctx.thr("revert_drop_points") / 100.0
        for c in self.store.list(LIVE, per=200)["changes"]:
            ob = c["observe"] or {}
            if not ob or c["source"] == "migration":
                continue
            rows = M.fetch(self.ledger, self.agents, ob["start_ts"], None)
            done = len(rows)
            total = int(ob.get("total") or S["observe_requests"])
            elapsed = ctx.now - ob["start_ts"]
            ob["done"] = min(done, total)
            self.store.update(c["id"], observe=ob)
            if c["kind"] == "recipe":
                continue   # una receta se baja con deshacer/queja (autotune_learn), no por métricas globales
            base_rows = M.fetch(self.ledger, self.agents, ob["start_ts"] - 60 * DAY, ob["start_ts"])[-max(total, ctx.thr("min_requests")):]
            cmp_ = M.compare(rows, base_rows, ctx.snaps, int(ctx.thr("min_requests")))
            ma, mb = cmp_["a"], cmp_["b"]
            worse = self._worse(ma, mb, drop, ctx)
            complete = done >= total or elapsed >= ob["days"] * DAY
            if worse and done >= ctx.thr("min_requests") // 2 + 1:
                out["reverted" if S["mode"] == "automatic" else "proposed_revert"] += 1
                self._r8(c, cmp_, worse, S, ctx)
                continue
            if not complete:
                continue
            m = cmp_["metrics"]
            conclusive = ma["n"] >= ctx.thr("min_requests") and mb["n"] >= ctx.thr("min_requests")
            if not conclusive and not ob.get("extended"):
                ob.update(extended=True, total=total * 2, days=ob["days"] * 2)
                self.store.update(c["id"], observe=ob)
                out["inconclusive"] += 1
                continue
            verdict = "kept" if conclusive else "inconclusive"
            if not conclusive and S["mode"] == "automatic":
                self._finish_revert(c, cmp_, "inconclusive after extension", "R8")
                out["reverted"] += 1
                continue
            res = self._result(c, cmp_, verdict, rows, base_rows)
            self.store.set_status(c["id"], "kept", verdict, result=res, observe={**ob, "done": ob["total"]})
            out["kept"] += 1
        return out

    @staticmethod
    def _worse(ma, mb, drop, ctx):
        """¿Cayó la aceptación o el goodput más de `drop` frente a la línea base, con muestra suficiente?"""
        a, b = ma["acceptance"], mb["acceptance"]
        if a["signals"] >= ctx.thr("min_signals") and b["signals"] >= ctx.thr("min_signals") and b["rate"] - a["rate"] > drop:
            return {"metric": "acceptance", "before": b["rate"], "after": a["rate"]}
        g, h = ma["goodput"], mb["goodput"]
        if g["n"] >= ctx.thr("min_requests") and h["n"] >= ctx.thr("min_requests") and h["rate"] - g["rate"] > drop:
            return {"metric": "goodput", "before": h["rate"], "after": g["rate"]}
        return None

    def _spark(self, rows, base_rows, n=12):
        allr = base_rows + rows
        if not allr:
            return []
        size = max(1, len(allr) // n)
        pts = []
        for i in range(0, len(allr), size):
            g = M.compute(allr[i:i + size])["goodput"]["rate"]
            if g is not None:
                pts.append(round(g, 3))
        return pts[-n:]

    def _result(self, c, cmp_, verdict, rows, base_rows, worse=None):
        ma, mb = cmp_["a"], cmp_["b"]
        tpr = None
        if ma["tokens_per_request"] and mb["tokens_per_request"]:
            tpr = round(100 * (mb["tokens_per_request"] - ma["tokens_per_request"]) / mb["tokens_per_request"])
        txt = {"kept": (f"Kept: {tpr}% fewer tokens, same acceptance" if tpr and tpr > 0 else "Kept: no quality drop", f"Mantenido: {tpr}% menos tokens, misma aceptación" if tpr and tpr > 0 else "Mantenido: sin caída de calidad"),
               "reverted": (f"Reverted: {worse['metric']} fell from {worse['before']} to {worse['after']}" if worse else "Reverted", f"Revertido: {worse['metric']} bajó de {worse['before']} a {worse['after']}" if worse else "Revertido"),
               "inconclusive": ("Kept, inconclusive: not enough data to tell", "Mantenido, no concluyente: faltan datos")}[verdict]
        return {"verdict": verdict, "title_en": txt[0], "title_es": txt[1], "metrics": {k: {x: v[x] for x in ("a", "b", "delta", "verdict", "n_a", "n_b")} for k, v in cmp_["metrics"].items()},
                "confounders": cmp_["confounders"], "sparkline": self._spark(rows, base_rows), "worse": worse}

    def _r8(self, c, cmp_, worse, S, ctx):
        if S["mode"] == "automatic":
            self._finish_revert(c, cmp_, f"R8: {worse['metric']} dropped", "R8", worse)
            return
        o = self.store.open_for_key(c["key"], ("proposed", "queued_in_inbox"))
        if o and o["rule"] == "R8":
            return
        self.store.add(c["key"], c["new"], c["old"], "R8", [{"metric": worse["metric"] + "_drop", "value": round(worse["before"] - worse["after"], 4), "n": cmp_["a"]["n"], "window_days": 0}],
                       f"{worse['metric']} fell from {worse['before']} to {worse['after']} after this change.", "Quality back to the previous level.", c["risk"], "proposed",
                       title_en=f"Revert: {c['title_en']}", title_es=f"Revertir: {c['title_es']}", role=c.get("role"), app_version=self.app_version, reason=f"reverts {c['id']}",
                       observe={"reverts": c["id"]})

    def _finish_revert(self, c, cmp_, note, author, worse=None):
        ok, _w = self._revert(c, author, note)
        if ok:
            rows = M.fetch(self.ledger, self.agents, (c["observe"] or {}).get("start_ts"), None)
            self.store.update(c["id"], result=self._result(c, cmp_, "reverted", rows, [], worse))

    # ---------------------------------------------------------------- acciones sobre un cambio
    def act(self, cid, action, days=0, target=None):
        """approve · dismiss · undo · mute (days 7/30/0=siempre) · unmute. → (json, http)."""
        if action == "unmute" and target:
            self.unmute(target)
            return {"ok": True, "muted": self._mutes()}, 200
        c = self.store.get(cid)
        if not c:
            return {"error": "change not found"}, 404
        st = c["status"]
        if action == "approve":
            if st not in ("proposed", "queued_in_inbox"):
                return {"error": f"cannot approve a change in state {st}"}, 409
            if c["rule"] == "R8" and (c["observe"] or {}).get("reverts"):
                orig = self.store.get(c["observe"]["reverts"])
                ok, why = self._revert(orig, "R8", "R8: approved revert") if orig else (False, "original not found")
                self.store.set_status(cid, "applied" if ok else st, "revert approved" if ok else why)
                return ({"ok": True, "change": self.card(self.store.get(cid))}, 200) if ok else ({"error": why}, 409)
            ok, why = self._apply(cid, c["rule"])
            if not ok:
                if why.startswith("stale"):
                    self.store.set_status(cid, "dismissed", why)
                return {"error": why}, 409
            return {"ok": True, "change": self.card(self.store.get(cid)), "param_version": paramversions.current_n()}, 200
        if action == "dismiss":
            if st not in ("proposed", "queued_in_inbox", "rejected_by_gate"):
                return {"error": f"cannot dismiss a change in state {st}"}, 409
            self._sync_legacy(c, "dismissed")
            return {"ok": True, "change": self.card(self.store.set_status(cid, "dismissed", "dismissed by user"))}, 200
        if action == "undo":
            if st not in ("applied", "observing", "kept"):
                return {"error": f"nothing to undo in state {st}"}, 409
            ok, why = self._revert(c, "undo", "undone by user")
            return ({"ok": True, "change": self.card(self.store.get(cid)), "param_version": paramversions.current_n()}, 200) if ok else ({"error": why}, 409)
        if action == "mute":
            tgt = target or c["key"]
            self.mute(tgt, int(days or 0))
            if st in ("proposed", "queued_in_inbox"):
                self.store.set_status(cid, "muted", f"muted {tgt}")
            return {"ok": True, "muted": self._mutes()}, 200
        return {"error": "unknown action"}, 400

    def undo_all(self):
        """Vuelve a la versión anterior al primer cambio aplicado por Autotune (una versión nueva, como un revert de git)."""
        vs = [v for v in paramversions.all_versions() if re.fullmatch(r"R\d", str(v["author"]))]
        if not vs:
            return {"error": "no autotune changes"}, 404
        def mod(cfg):
            v = paramversions.restore(vs[0]["parent"] or 0, cfg, "undo", "undo all autotune changes") if vs[0]["parent"] else None
            if v is None:
                raise _Stop(({"error": "nothing to restore"}, 409))
        try:
            self.update_config(mod, "undo", "undo all autotune changes")
        except _Stop as st:
            return st.result
        for c in self.store.list(LIVE + ("kept",), per=200)["changes"]:
            if c["kind"] != "recipe" and c["source"] != "migration":
                self.store.set_status(c["id"], "reverted", "undo all")
        return {"ok": True, "restored": vs[0]["parent"], "current": paramversions.current_n()}, 200

    def reset_to_recommended(self, key=None):
        keys = [key] if key else [e["key"] for e in tunables.list_entries() if e["versioned"] and not e["frozen"]]
        n = [0]

        def mod(cfg):
            for k in keys:
                try:
                    tunables.set(cfg, k, tunables.recommended(k))
                    n[0] += 1
                except (ValueError, KeyError):
                    pass
        self.update_config(mod, "reset", "reset to recommended")
        n = n[0]
        return {"ok": True, "reset": n, "current": paramversions.current_n()}, 200

    # ---------------------------------------------------------------- frases exactas del chat
    def chat_phrase(self, text, lang="es"):
        """«Run autotune» / «Undo last tune» (y su versión en español): exactas, deterministas, sin LLM. → (respuesta, accion) o None."""
        t = _norm(text)
        L = _L(lang)
        if t in PHRASES["run"]:
            return {"mensaje": L("Lanzo Autotune en segundo plano. Verás el resultado en la bandeja.", "Starting Autotune in the background. You will see the result in the inbox."),
                    "local": True, "autotune": {"kind": "run"}}, "run"
        if t in PHRASES["undo"]:
            live = self.store.list(("applied", "observing", "kept"), per=50)["changes"]
            live = [c for c in live if c["source"] != "migration"]
            if not live:
                return {"mensaje": L("No hay ningún ajuste de Autotune que deshacer.", "There is no Autotune change to undo."), "local": True}, "undo"
            res, code = self.act(live[0]["id"], "undo")
            msg = L(f"Deshecho: {live[0]['title_es'] or live[0]['key']}.", f"Undone: {live[0]['title_en'] or live[0]['key']}.") if code == 200 else L("No he podido deshacerlo.", "Could not undo it.")
            return {"mensaje": msg, "local": True, "autotune": {"kind": "undo", "id": live[0]["id"]}}, "undo"
        return None

    # ---------------------------------------------------------------- planificador
    def run_async(self, trigger="manual", force=False):
        with self.lock:
            if self.running:
                return None
            self.running = True
        t = threading.Thread(target=self._safe_run, args=(trigger, force, True), daemon=True)
        t.start()
        return t

    def _safe_run(self, trigger, force=False, claimed=False):
        try:
            return self.run(trigger, force, claimed)
        except Exception as e:  # noqa: BLE001
            print(f"[autotune] run: {e}")
            self.running = False

    def tick(self):
        """Lo llama el temporizador (y un hilo tras cada respuesta, a lo sumo cada 20 s): ¿toca una pasada? Sin datos nuevos no hace nada."""
        if self.now() - self._tick_ts < 20 and self._tick_ts:
            return None
        self._tick_ts = self.now()
        if self.running:
            return None
        if not self.due():
            if self.store.count(LIVE):   # sin pasada, pero las observaciones y los veredictos siguen avanzando (solo SQL)
                try:
                    self.observe()
                except Exception as e:  # noqa: BLE001
                    print(f"[autotune] observe: {e}")
            return None
        return self._safe_run("auto")

    def after_reply(self):
        """Gancho tras terminar una respuesta de Maestro: lanza `tick` en un hilo de fondo (la petición ya terminó)."""
        threading.Thread(target=self.tick, daemon=True).start()

    # ---------------------------------------------------------------- aprendizaje: ganchos de la petición
    def serve_learned(self, text, session, lang="es"):
        """router.exact_command (después de volumen y órdenes rápidas): receta activa, o caché de enseñanza. 0 tokens."""
        return self.learn.serve_recipe(text, session, lang) or self.learn.serve_cache(text, session, lang)

    def on_user_message(self, text):
        """Una queja justo después de una receta o respuesta de caché las demuele (lo único que se mira es la lista de palabras)."""
        try:
            import agentquality
            t = agents._norm(text)
            if any(w in t for w in agentquality.COMPLAINT_WORDS) and self.learn.last_served:
                return self.learn.on_complaint()
        except Exception as e:  # noqa: BLE001
            print(f"[autotune] complaint: {e}")
        return []

    def few_shot(self, role):
        try:
            b = self.learn.few_shot_block(role, 3)
            return ("\n\n" + b) if b else ""
        except Exception:  # noqa: BLE001
            return ""

    # ---------------------------------------------------------------- lecturas de la API
    def history(self, page=1, per=20):
        r = self.store.list(None, page=page, per=per)
        return {"page": r["page"], "per": r["per"], "total": r["total"], "changes": [self.card(c) for c in r["changes"]], "runs": self.store.runs(10)}

    def ladder(self):
        S = self.settings()
        ctx = R.Ctx(self.cfg(), self.ledger, self.agents, self.store, self.app_version, self.now())
        rows = R.ladder(ctx, self.learn.recipes())
        cur = M.compute(M.fetch(self.ledger, self.agents, self.now() - ctx.thr("phase_hold_days") * DAY), ctx.snaps)
        tgt = self.phase_target(S)
        first = self.ledger.db.execute("SELECT MIN(ts) FROM executions").fetchone()[0]
        held = bool(first and self.now() - first >= ctx.thr("phase_hold_days") * DAY and cur["local_share"] is not None and cur["local_share"] * 100 >= tgt
                    and (cur["acceptance"]["rate"] or 0) >= ctx.thr("accept_min") and cur["n"] >= ctx.thr("min_requests"))
        nxt = S["phase"] + 1 if S["phase"] < len(S["phase_targets"]) else None
        return {"roles": rows, "phase": S["phase"], "phase_targets": S["phase_targets"], "target": tgt, "local_share": cur["local_share"],
                "remote_share": cur["remote_share"], "acceptance": cur["acceptance"]["rate"], "hold_days": ctx.thr("phase_hold_days"),
                "next_phase": {"suggested": bool(held and nxt), "phase": nxt, "target": S["phase_targets"][nxt - 1] if nxt else None,
                               "note": "Accept it with POST /api/autotune/config {\"phase\": n}; Autotune never changes the phase itself."}}

    def recipes_view(self):
        rs = self.learn.recipes()
        return {"recipes": rs, "active": [r for r in rs if r["status"] == "active"], "proposed": [r for r in rs if r["status"] == "proposed"],
                "demoted": [r for r in rs if r["status"] == "demoted"], "code_rule_suggestions": self.learn.rule_suggestions(self.agents), "cache": self.learn.cache_stats(),
                "few_shot": {r: len(self.learn.examples(r, 50)) for r in agents.SPECIALISTS if self.learn.examples(r, 1)}}

    def export_rows(self):
        """Filas para tune-changes.jsonl de la exportación v2 (sin evidencia cruda larga ni texto del usuario)."""
        return [{"id": c["id"], "ts": c["ts"], "kind": c["kind"], "key": c["key"], "old": c["old"], "new": c["new"], "rule": c["rule"], "source": c["source"],
                 "evidence": c["evidence"], "explanation": c["explanation"], "risk": c["risk"], "status": c["status"], "baseline": c["baseline"], "result": c["result"],
                 "resolved_ts": c["resolved_ts"], "version": c["version"], "app_version": c["app_version"]} for c in self.store.all()]

    def run_request(self, force=False):
        """POST /api/autotune/run: comprueba lo barato (apagado, sin datos nuevos) y lanza la pasada en un hilo. Nunca dentro de la petición."""
        S = self.settings()
        if S["mode"] == "off":
            return {"started": False, "reason": "off"}
        if self.running:
            return {"started": False, "reason": "busy"}
        n, f = self.new_data()
        if not force and n + f == 0:
            self.store.add_run("manual", "skipped", skipped="no_new_data")
            return {"started": False, "reason": "no_new_data"}
        self.run_async("manual", force)
        return {"started": True, "reason": None}

    def served(self, request_id, rule, text, session, reply, lang="es"):
        """Una receta o la caché acaban de contestar: se recuerda (para demoler con una queja) y la receta se anota para su prueba retrospectiva."""
        if str(rule).startswith("recipe:"):
            self.learn.note_served("recipe", request_id, str(rule)[7:])
            self.learn.observe(request_id, text, session, reply, lang, remote=False, engine="recipe")
        elif rule == "answer-cache":
            self.learn.note_served("cache", request_id, (reply.get("autotune") or {}).get("id"))

    def feedback(self, request_id, signal):
        """La UI avisa de «deshacer» o queja sobre una respuesta (receta, caché o Maestro): demuele la receta o invalida la caché si la sirvió."""
        if signal not in ("accept", "undo", "complaint"):
            return {"error": "signal must be accept, undo or complaint"}, 400
        return ({"ok": True}, 200) if self.learn.signal(request_id, signal) else ({"error": "unknown request"}, 404)

    def set_label(self, n, label):
        return ({"ok": True}, 200) if paramversions.label(n, label) else ({"error": "unknown version"}, 404)

    def registry_set(self, key, value):
        e = tunables.entry(key)
        if not e:
            return {"error": "unknown key"}, 404
        if e["frozen"] or e["const"]:
            return {"error": f"{key} is frozen"}, 403
        out = {}

        def mod(cfg):
            try:
                out["v"] = tunables.set(cfg, key, value)
            except ValueError as ex:
                raise _Stop(({"error": str(ex)}, 400))
        try:
            self.update_config(mod, "user", f"set {key}")
        except _Stop as st:
            return st.result
        v = out["v"]
        return {"ok": True, "key": key, "value": v, "current": paramversions.current_n()}, 200

    def ack(self):
        self.store.kv_set("badge_seen_ts", self.now())
        return {"ok": True, "badge": self.badge()}, 200

    def registry(self):
        cfg = self.cfg()
        return {"entries": [{**{k: e[k] for k in ("key", "section", "type", "min", "max", "choices", "max_step", "step", "risk", "frozen", "metric", "versioned", "note")},
                             "value": tunables.get(cfg, e["key"]), "recommended": e["recommended"]} for e in tunables.list_entries()]}

    def health(self, days=30):
        S = self.settings()
        return {**M.health(self.ledger, self.agents, days, self.phase_target(S)), "ladder": self.ladder()["roles"]}


def S_rule(cfg, name):
    return tunables.get(cfg, "autotune.rules." + name)
