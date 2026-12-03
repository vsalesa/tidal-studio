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

DAYS = 365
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
    def __init__(self, path, version=""):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.version = version
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        cols = [r[1] for r in self.db.execute("PRAGMA table_info(executions)")]
        for c, t in (("steps", "TEXT"), ("local_ms", "INTEGER")):   # bases de la 0.26
            if c not in cols:
                self.db.execute(f"ALTER TABLE executions ADD COLUMN {c} {t}")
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
            with self.lock, self.db:
                self.db.execute("INSERT OR REPLACE INTO executions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                (pub["id"], pub["t"], self.version, pub["text"], pub["answered_by"] or ("llm" if used else ""),
                                 pub["total_ms"], int(llm.get("calls") or (1 if used else 0)), tin, tout, cached,
                                 llm.get("note") or None, json.dumps(lay, ensure_ascii=False),
                                 json.dumps(pub.get("steps") or [], ensure_ascii=False), local))
        except Exception as e:  # noqa: BLE001
            print(f"[ledger] {e}")

    def prune(self, days=None):
        days = days or DAYS
        with self.lock, self.db:
            return self.db.execute("DELETE FROM executions WHERE ts<?", (time.time() - days * 86400,)).rowcount

    def recent(self, limit=100, version=None):
        q, a = "SELECT id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers FROM executions", []
        if version:
            q += " WHERE version=?"
            a.append(version)
        q += " ORDER BY ts DESC LIMIT ?"
        a.append(max(1, min(int(limit or 100), 1000)))
        cols = ["id", "t", "version", "text", "answered_by", "total_ms", "llm_calls", "tokens_in", "tokens_out", "cached", "provider", "layers"]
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
                                "layers,steps,local_ms FROM executions WHERE id=?", (str(rid),)).fetchone()
        if not r:
            return None
        cols = ["id", "t", "version", "text", "answered_by", "total_ms", "llm_calls", "tokens_in", "tokens_out", "cached", "provider",
                "layers", "steps", "local_ms"]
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
            rows = self.db.execute("SELECT ts,answered_by,layers FROM executions WHERE ts>=? ORDER BY ts", (since,)).fetchall()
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

    def baseline(self):
        """Línea base por versión: respuestas, % sin IA, llamadas y tokens por respuesta, latencia p50/p95."""
        with self.lock:
            rows = self.db.execute("SELECT version,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,local_ms "
                                   "FROM executions ORDER BY ts").fetchall()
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
