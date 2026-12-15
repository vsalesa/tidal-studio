"""Registro persistente de ejecuciones (0.26 «Medir»).

Cada petición al chat de Maestro deja una fila en <datos>/executions/executions.db al terminar: qué capa respondió,
cuánto tardó, cuántas llamadas a la IA hizo y los tokens reales (entrada, salida, caché). Sirve de línea base para
comparar cada versión con la anterior («tokens por respuesta», «% sin IA»). null = no medido, nunca 0 inventado.

Guarda solo el texto recortado de lo que pediste (160 caracteres, el mismo del monitor), no los prompts completos.
Se borra lo que pasa de LIMITS «ledger_days» días (ajustable en Ajustes → Límites).
"""
import json
import os
import sqlite3
import threading
import time

import paramversions

DAYS = 365
SLO_START_MS = 5000     # objetivo de inicio (TTFT), Ajustes → Límites; provisional hasta tener 2 semanas de datos
SLO_FINISH_MS = 30000   # objetivo de final (respuesta completa)
PROVISIONAL_DAYS = 14
SCHEMA = """
CREATE TABLE IF NOT EXISTS executions(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, version TEXT, text TEXT, answered_by TEXT, total_ms INTEGER,
  llm_calls INTEGER, tokens_in INTEGER, tokens_out INTEGER, tokens_cached INTEGER, provider TEXT, layers TEXT,
  steps TEXT, local_ms INTEGER);
CREATE INDEX IF NOT EXISTS ex_ts ON executions(ts);
CREATE INDEX IF NOT EXISTS ex_version ON executions(version);
"""


def _pct(sorted_vals, p):
    if not sorted_vals:
        return None
    return sorted_vals[min(len(sorted_vals) - 1, int(round(p * (len(sorted_vals) - 1))))]


class Ledger:
    def __init__(self, path, version="", on_migrate=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.version = version
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        cols = [r[1] for r in self.db.execute("PRAGMA table_info(executions)")]
        for c, t in (("steps", "TEXT"), ("local_ms", "INTEGER"), ("ttft_ms", "INTEGER"), ("first_text_ms", "INTEGER"),
                     ("gen_ms", "INTEGER"), ("gen_out", "INTEGER"), ("outcome", "TEXT")):   # bases de la 0.26
            if c not in cols:
                self.db.execute(f"ALTER TABLE executions ADD COLUMN {c} {t}")
        if "param_version" not in cols:   # Autotune: versión de parámetros en vigor (NULL = v0, antes de las versiones)
            if on_migrate and self.db.execute("SELECT 1 FROM executions LIMIT 1").fetchone():
                try:
                    on_migrate()   # compat: copia de seguridad antes de tocar una base con datos
                except Exception as e:  # noqa: BLE001
                    print(f"[ledger] backup: {e}")
            self.db.execute("ALTER TABLE executions ADD COLUMN param_version INTEGER")
        self.db.commit()

    def record(self, req):
        """Guarda una petición terminada (router.Request). Nunca rompe el chat."""
        try:
            pub = req.public()
            lay = pub["layers"]
            llm = lay.get("llm") or {}
            used = llm.get("status") in ("hit", "error") or llm.get("tokens_in") is not None
            paid = [v for k, v in lay.items() if k != "local_model"]   # el modelo local es gratis: no cuenta como gasto de IA
            tin = sum(x.get("tokens_in") or 0 for x in paid) if used else None
            tout = sum(x.get("tokens_out") or 0 for x in paid) if used else None
            cached = sum(x.get("cached") or 0 for x in paid) if used else None
            # camino local = todo menos la IA (analizador, reglas, índices y búsqueda FTS5): objetivo p95 < 50 ms
            local = sum(int(v.get("ms") or 0) for k, v in lay.items() if k not in ("llm", "local_model"))
            tm = llm if llm.get("ttft_ms") is not None else (lay.get("local_model") or {})   # None = sin dato (no streaming)
            outcome = "cancelled" if llm.get("cancelled") else "error" if llm.get("status") == "error" else "ok"
            prov = llm.get("note") or ("local" if tm is not llm and tm.get("ttft_ms") is not None else None)
            with self.lock, self.db:
                self.db.execute("INSERT OR REPLACE INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,"
                                "tokens_cached,provider,layers,steps,local_ms,ttft_ms,first_text_ms,gen_ms,gen_out,outcome,param_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (pub["id"], pub["t"], self.version, pub["text"], pub["answered_by"] or ("llm" if used else ""),
                                 pub["total_ms"], int(llm.get("calls") or (1 if used else 0)), tin, tout, cached,
                                 prov, json.dumps(lay, ensure_ascii=False),
                                 json.dumps(pub.get("steps") or [], ensure_ascii=False), local,
                                 tm.get("ttft_ms"), tm.get("first_text_ms"), tm.get("gen_ms") or None, tm.get("gen_out") or None, outcome, paramversions.current_n()))
        except Exception as e:  # noqa: BLE001
            print(f"[ledger] {e}")

    def record_autotune(self, text, tokens_in, tokens_out, provider, total_ms, ok=True, rid=None):
        """Coste del propio Autotune (revisor LLM): answered_by='autotune'. No cuenta en goodput, latencia ni línea base de usuario."""
        try:
            import uuid
            with self.lock, self.db:
                self.db.execute("INSERT OR REPLACE INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers,"
                                "steps,local_ms,outcome,param_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (rid or "at-" + uuid.uuid4().hex[:10], time.time(), self.version, str(text or "")[:160], "autotune", int(total_ms or 0), 1,
                                 tokens_in, tokens_out, 0, provider, json.dumps({"llm": {"status": "hit" if ok else "error", "calls": 1, "tokens_in": tokens_in,
                                                                                         "tokens_out": tokens_out, "note": provider}}), "[]", 0,
                                 "ok" if ok else "error", paramversions.current_n()))
        except Exception as e:  # noqa: BLE001
            print(f"[ledger] {e}")

    def prune(self, days=None):
        days = days or DAYS
        with self.lock, self.db:
            return self.db.execute("DELETE FROM executions WHERE ts<?", (time.time() - days * 86400,)).rowcount

    def recent(self, limit=100, version=None):
        q, a = "SELECT id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers,ttft_ms,first_text_ms,gen_ms,gen_out FROM executions", []
        if version:
            q += " WHERE version=?"
            a.append(version)
        q += " ORDER BY ts DESC LIMIT ?"
        a.append(max(1, min(int(limit or 100), 1000)))
        cols = ["id", "t", "version", "text", "answered_by", "total_ms", "llm_calls", "tokens_in", "tokens_out", "cached", "provider", "layers", "ttft_ms", "first_text_ms", "gen_ms", "gen_out"]
        with self.lock:
            rows = [dict(zip(cols, r)) for r in self.db.execute(q, a).fetchall()]
        import router
        for r in rows:
            try:
                r["layers"] = json.loads(r["layers"] or "{}")
            except ValueError:
                r["layers"] = {}
        avg = router.savings([(r["layers"], r["answered_by"]) for r in rows])["avg_llm_tokens"]
        for r in rows:
            r["by_layer"] = router.layer_tokens(r.pop("layers"), r["answered_by"], avg)
        return rows

    def get(self, rid):
        """Una petición completa (capas y rastro de recuperación) para el detalle del histórico."""
        with self.lock:
            r = self.db.execute("SELECT id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,"
                                "layers,steps,local_ms,ttft_ms,first_text_ms,gen_ms,gen_out FROM executions WHERE id=?", (str(rid),)).fetchone()
        if not r:
            return None
        cols = ["id", "t", "version", "text", "answered_by", "total_ms", "llm_calls", "tokens_in", "tokens_out", "cached", "provider",
                "layers", "steps", "local_ms", "ttft_ms", "first_text_ms", "gen_ms", "gen_out"]
        out = dict(zip(cols, r))
        for k in ("layers", "steps"):
            try:
                out[k] = json.loads(out[k]) if out[k] else ({} if k == "layers" else [])
            except ValueError:
                out[k] = {} if k == "layers" else []
        return out

    def savings_daily(self, days=30):
        """Ahorro de tokens por día (0.32), con la misma cuenta que el Monitor (router.savings)."""
        import router
        since = time.time() - max(1, int(days)) * 86400
        with self.lock:
            rows = self.db.execute("SELECT ts,answered_by,layers FROM executions WHERE ts>=? AND COALESCE(answered_by,'')!='autotune' ORDER BY ts", (since,)).fetchall()
        by = {}
        for ts, ans, lay in rows:
            try:
                lay = json.loads(lay or "{}")
            except ValueError:
                lay = {}
            by.setdefault(time.strftime("%Y-%m-%d", time.localtime(ts)), []).append((lay, ans))
        out, cs, ca = [], 0, 0
        for d in sorted(by):
            sv = router.savings(by[d])
            cs, ca = cs + sv["sent"], ca + sv["avoided"]
            out.append({"day": d, "requests": len(by[d]), "sent": sv["sent"], "avoided": sv["avoided"],
                        "cum_sent": cs, "cum_avoided": ca})
        return {"days": out, "total": router.savings([x for v in by.values() for x in v])}

    def latency(self, days=90):
        """Latencia por proveedor y versión (0.35): p50/p95 de TTFT (primera señal de vida), primer texto, tok/s y tiempo total.
        Solo cuentan peticiones con dato; las que no tienen (sin streaming) se cuentan aparte en `no_data`, nunca como 0."""
        since = time.time() - days * 86400
        with self.lock:
            rows = self.db.execute("SELECT provider,version,total_ms,ttft_ms,first_text_ms,gen_ms,gen_out FROM executions "
                                   "WHERE COALESCE(answered_by,'')!='autotune' AND (ts>=? AND llm_calls>0 OR (ts>=? AND provider='local'))", (since, since)).fetchall()
        by = {}
        for prov, ver, total, ttft, ftext, gms, gout in rows:
            by.setdefault((prov or "?", ver or "?"), []).append((total, ttft, ftext, gms, gout))
        out = []
        for (prov, ver), rs in sorted(by.items()):
            tt = sorted(r[1] for r in rs if r[1] is not None)
            ft = sorted(r[2] for r in rs if r[2] is not None)
            ts = sorted(round(1000 * r[4] / r[3], 1) for r in rs if r[3] and r[4])
            tot = sorted(r[0] or 0 for r in rs)
            out.append({"provider": prov, "version": ver, "requests": len(rs), "no_data": len(rs) - len(tt),
                        "ttft_p50": _pct(tt, 0.5), "ttft_p95": _pct(tt, 0.95), "first_text_p50": _pct(ft, 0.5), "first_text_p95": _pct(ft, 0.95),
                        "tok_s_p50": _pct(ts, 0.5), "tok_s_p5": _pct(ts, 0.05), "total_p50": _pct(tot, 0.5), "total_p95": _pct(tot, 0.95)})
        return out

    def goodput(self, days=30):
        """Goodput (0.35.1): % de peticiones con IA que llegaron A TIEMPO = con la primera señal de vida dentro del objetivo de inicio
        Y la respuesta completa dentro del objetivo de final. Cancelada, con error o sin respuesta = no a tiempo. Si una llamada no
        tuvo streaming (sin TTFT) solo se le exige el objetivo de final y se cuenta aparte (`no_ttft`). Por proveedor y por día."""
        since = time.time() - days * 86400
        with self.lock:
            rows = self.db.execute("SELECT ts,provider,total_ms,ttft_ms,outcome FROM executions WHERE ts>=? AND COALESCE(answered_by,'')!='autotune' AND (llm_calls>0 OR provider='local') ORDER BY ts",
                                   (since,)).fetchall()
            first = self.db.execute("SELECT MIN(ts) FROM executions WHERE COALESCE(answered_by,'')!='autotune' AND (llm_calls>0 OR provider='local')").fetchone()[0]
        a, b = SLO_START_MS, SLO_FINISH_MS

        def ok(total, ttft, outc):
            return (outc or "ok") == "ok" and (total or 0) <= b and (ttft is None or ttft <= a)
        prov, day = {}, {}
        for ts, pv, total, ttft, outc in rows:
            g = ok(total, ttft, outc)
            for d, k in ((prov, pv or "?"), (day, time.strftime("%Y-%m-%d", time.localtime(ts)))):
                c = d.setdefault(k, {"n": 0, "on_time": 0, "cancelled": 0, "no_ttft": 0})
                c["n"] += 1
                c["on_time"] += 1 if g else 0
                c["cancelled"] += 1 if outc == "cancelled" else 0
                c["no_ttft"] += 1 if ttft is None else 0
        pct = lambda c: round(100 * c["on_time"] / c["n"], 1) if c["n"] else None   # noqa: E731
        n = len(rows)
        have = max(0, int((time.time() - first) / 86400)) if first else 0
        return {"slo_start_ms": a, "slo_finish_ms": b, "requests": n, "on_time": sum(c["on_time"] for c in prov.values()),
                "pct": round(100 * sum(c["on_time"] for c in prov.values()) / n, 1) if n else None,
                "days_of_data": have, "provisional": have < PROVISIONAL_DAYS, "provisional_days": PROVISIONAL_DAYS,
                "providers": [{"provider": k, **c, "pct": pct(c)} for k, c in sorted(prov.items())],
                "daily": [{"day": k, **c, "pct": pct(c)} for k, c in sorted(day.items())]}

    def baseline(self):
        """Línea base por versión: respuestas, % sin IA, llamadas y tokens por respuesta, latencia p50/p95."""
        with self.lock:
            rows = self.db.execute("SELECT version,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,local_ms "
                                   "FROM executions WHERE COALESCE(answered_by,'')!='autotune' ORDER BY ts").fetchall()
        by, loc = {}, {}
        for v, ans, ms, calls, tin, tout, cached, lms in rows:
            by.setdefault(v or "?", []).append((ans, ms or 0, calls or 0, tin, tout, cached))
            if lms is not None:
                loc.setdefault(v or "?", []).append(lms)
        out = []
        for v, rs in by.items():
            n = len(rs)
            no_llm = sum(1 for r in rs if r[2] == 0)
            with_llm = [r for r in rs if r[2] > 0]
            toks = [(r[3] or 0) + (r[4] or 0) for r in with_llm if r[3] is not None]   # no medido ≠ 0
            ms = sorted(r[1] for r in rs)
            out.append({"version": v, "requests": n, "without_llm": no_llm, "share_without_llm": round(no_llm / n, 3),
                        "llm_calls": sum(r[2] for r in rs), "calls_per_request": round(sum(r[2] for r in rs) / n, 3),
                        "tokens_total": sum(toks), "tokens_per_llm_request": round(sum(toks) / len(toks)) if toks else None,
                        "tokens_cached": sum(r[5] or 0 for r in with_llm),
                        "ms_p50": _pct(ms, 0.5), "ms_p95": _pct(ms, 0.95),
                        "local_ms_p95": _pct(sorted(loc.get(v, [])), 0.95)})
        return out
