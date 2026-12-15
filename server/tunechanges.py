"""Cambios de Autotune (etapa B): tabla `tune_changes` en autotune.db, que generaliza las propuestas de agentquality.

Un cambio es {clave, valor antes, valor después} con la regla que lo propuso, su evidencia numérica, su explicación,
su riesgo y su estado. Estados:
    proposed · rejected_by_gate · muted · queued_in_inbox · dismissed · approved · applied · observing · kept · reverted
También guarda lo que aprende de tu uso (recetas, ejemplos, caché de respuestas: tablas en autotune_learn), el estado del
planificador (kv) y el registro de pasadas (runs). Las propuestas antiguas (agents.db → proposals) se migran al cargar,
después de una copia de seguridad, y la tabla vieja se conserva para que /api/agents/proposal siga funcionando.
Solo biblioteca estándar.
"""
import json
import os
import sqlite3
import threading
import time
import uuid

STATES = ("proposed", "rejected_by_gate", "muted", "queued_in_inbox", "dismissed", "approved", "applied", "observing", "kept", "reverted")
OPEN = ("proposed", "queued_in_inbox", "approved", "applied", "observing")   # el cambio sigue vivo: nadie más toca esa clave
LIVE = ("applied", "observing")
JSON_COLS = {"old": "old_json", "new": "new_json", "evidence": "evidence_json", "baseline": "baseline_json", "result": "result_json",
             "observe": "observe_json", "history": "history_json"}
COLS = ("id,ts,kind,key,old_json,new_json,rule,source,evidence_json,explanation,expected,risk,status,baseline_json,result_json,resolved_ts,version,"
        "title_en,title_es,notified_ts,verdict_notified,observe_json,history_json,legacy_id,role,run_id,app_version,reason").split(",")
SCHEMA = """
CREATE TABLE IF NOT EXISTS tune_changes(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, kind TEXT DEFAULT 'change', key TEXT, old_json TEXT, new_json TEXT, rule TEXT, source TEXT DEFAULT 'rule',
  evidence_json TEXT, explanation TEXT, expected TEXT, risk TEXT DEFAULT 'low', status TEXT DEFAULT 'proposed', baseline_json TEXT, result_json TEXT,
  resolved_ts REAL, version INTEGER, title_en TEXT, title_es TEXT, notified_ts REAL, verdict_notified INTEGER DEFAULT 0, observe_json TEXT,
  history_json TEXT, legacy_id TEXT, role TEXT, run_id TEXT, app_version TEXT, reason TEXT);
CREATE INDEX IF NOT EXISTS tc_key ON tune_changes(key, ts);
CREATE INDEX IF NOT EXISTS tc_status ON tune_changes(status);
CREATE UNIQUE INDEX IF NOT EXISTS tc_legacy ON tune_changes(legacy_id) WHERE legacy_id IS NOT NULL;
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS runs(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, trigger TEXT, status TEXT, skipped TEXT, candidates INTEGER DEFAULT 0, proposed INTEGER DEFAULT 0,
  rejected INTEGER DEFAULT 0, tokens_in INTEGER DEFAULT 0, tokens_out INTEGER DEFAULT 0, reviewer TEXT, ms INTEGER, summary_json TEXT);
"""


def _dump(v):
    return json.dumps(v, ensure_ascii=False, sort_keys=True)


def _load(s):
    try:
        return json.loads(s) if s else None
    except ValueError:
        return None


class Store:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.db.commit()

    # ---------------------------------------------------------------- filas
    @staticmethod
    def _row(r):
        d = dict(zip(COLS, r))
        for k, c in JSON_COLS.items():
            d[k] = _load(d.pop(c))
        d["history"] = d["history"] or []
        d["evidence"] = d["evidence"] or []
        return d

    def add(self, key, old, new, rule, evidence=None, explanation="", expected="", risk="low", status="proposed", kind="change", source="rule",
            title_en="", title_es="", role=None, run_id=None, app_version="", baseline=None, legacy_id=None, ts=None, reason=None, observe=None):
        cid = uuid.uuid4().hex[:12]
        ts = ts or time.time()
        with self.lock, self.db:
            self.db.execute(f"INSERT INTO tune_changes({','.join(COLS)}) VALUES({','.join('?' * len(COLS))})",
                            (cid, ts, kind, key, _dump(old), _dump(new), rule, source, _dump(evidence or []), str(explanation or "")[:600], str(expected or "")[:300],
                             risk, status, _dump(baseline) if baseline is not None else None, None, None, None, title_en, title_es, None, 0,
                             _dump(observe) if observe is not None else None, _dump([[ts, status, str(reason or "")[:120]]]), legacy_id, role, run_id, app_version, reason))
        return cid

    def get(self, cid):
        with self.lock:
            r = self.db.execute(f"SELECT {','.join(COLS)} FROM tune_changes WHERE id=?", (str(cid),)).fetchone()
        return self._row(r) if r else None

    def update(self, cid, **kw):
        sets, args = [], []
        for k, v in kw.items():
            col = JSON_COLS.get(k, k)
            if col not in COLS:
                raise KeyError(k)
            sets.append(f"{col}=?")
            args.append(_dump(v) if k in JSON_COLS else v)
        if sets:
            with self.lock, self.db:
                self.db.execute(f"UPDATE tune_changes SET {','.join(sets)} WHERE id=?", (*args, str(cid)))

    def set_status(self, cid, status, note="", **extra):
        """Cambia el estado y lo apunta en el historial del cambio. resolved_ts se pone en los estados finales."""
        if status not in STATES:
            raise ValueError(status)
        with self.lock:
            ch = self.get(cid)
            if not ch:
                return None
            hist = ch["history"] + [[time.time(), status, str(note or "")[:120]]]
            kw = {"status": status, "history": hist, **extra}
            if status in ("dismissed", "kept", "reverted", "rejected_by_gate", "muted"):
                kw["resolved_ts"] = time.time()
            self.update(cid, **kw)
            return self.get(cid)

    def list(self, status=None, kind=None, key=None, page=1, per=20, order="DESC"):
        q, a = "FROM tune_changes WHERE 1=1", []
        if status:
            sts = [status] if isinstance(status, str) else list(status)
            q += f" AND status IN ({','.join('?' * len(sts))})"
            a += sts
        if kind:
            q += " AND kind=?"
            a.append(kind)
        if key:
            q += " AND key=?"
            a.append(key)
        per = max(1, min(int(per or 20), 200))
        page = max(1, int(page or 1))
        with self.lock:
            total = self.db.execute("SELECT COUNT(*) " + q, a).fetchone()[0]
            rows = self.db.execute(f"SELECT {','.join(COLS)} " + q + f" ORDER BY ts {'ASC' if order == 'ASC' else 'DESC'} LIMIT ? OFFSET ?", (*a, per, (page - 1) * per)).fetchall()
        return {"page": page, "per": per, "total": int(total), "changes": [self._row(r) for r in rows]}

    def all(self, limit=5000):
        """Todos los cambios, del más antiguo al más nuevo (para exportar)."""
        out, page = [], 1
        while len(out) < limit:
            r = self.list(page=page, per=200, order="ASC")["changes"]
            if not r:
                break
            out += r
            page += 1
        return out[:limit]

    def open_for_key(self, key, states=OPEN):
        with self.lock:
            r = self.db.execute(f"SELECT {','.join(COLS)} FROM tune_changes WHERE key=? AND status IN ({','.join('?' * len(states))}) ORDER BY ts DESC LIMIT 1",
                                (key, *states)).fetchone()
        return self._row(r) if r else None

    def history_for_key(self, key, limit=50):
        with self.lock:
            rows = self.db.execute(f"SELECT {','.join(COLS)} FROM tune_changes WHERE key=? ORDER BY ts DESC LIMIT ?", (key, int(limit))).fetchall()
        return [self._row(r) for r in rows]

    def count(self, status):
        sts = [status] if isinstance(status, str) else list(status)
        with self.lock:
            return int(self.db.execute(f"SELECT COUNT(*) FROM tune_changes WHERE status IN ({','.join('?' * len(sts))})", sts).fetchone()[0])

    # ---------------------------------------------------------------- estado del planificador
    def kv_get(self, k, default=None):
        with self.lock:
            r = self.db.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return _load(r[0]) if r else default

    def kv_set(self, k, v):
        with self.lock, self.db:
            self.db.execute("INSERT INTO kv(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, json.dumps(v, ensure_ascii=False)))

    # ---------------------------------------------------------------- pasadas
    def add_run(self, trigger, status, skipped="", candidates=0, proposed=0, rejected=0, tokens_in=0, tokens_out=0, reviewer=None, ms=0, summary=None):
        rid = uuid.uuid4().hex[:10]
        with self.lock, self.db:
            self.db.execute("INSERT INTO runs VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)", (rid, time.time(), trigger, status, skipped, candidates, proposed, rejected, tokens_in,
                                                                                    tokens_out, reviewer, int(ms), _dump(summary or {})))
        return rid

    def runs(self, limit=20):
        with self.lock:
            rows = self.db.execute("SELECT id,ts,trigger,status,skipped,candidates,proposed,rejected,tokens_in,tokens_out,reviewer,ms,summary_json FROM runs "
                                   "ORDER BY ts DESC LIMIT ?", (int(limit),)).fetchall()
        keys = "id ts trigger status skipped candidates proposed rejected tokens_in tokens_out reviewer ms summary".split()
        out = []
        for r in rows:
            d = dict(zip(keys, r))
            d["summary"] = _load(d["summary"]) or {}
            out.append(d)
        return out

    # ---------------------------------------------------------------- migración de propuestas antiguas
    def migrate_proposals(self, agents_store, backup=None, app_version=""):
        """Copia las propuestas de agents.db (proposals) que aún no están aquí. Copia de seguridad antes si hay algo que migrar.
        Devuelve cuántas migró. La tabla vieja se queda intacta: /api/agents/proposal sigue funcionando sobre ella."""
        if not agents_store:
            return 0
        with agents_store.lock:
            rows = agents_store.db.execute("SELECT id,ts,role,from_engine,to_engine,reason,kind,status,resolved_ts FROM proposals ORDER BY ts").fetchall()
        with self.lock:
            have = {r[0] for r in self.db.execute("SELECT legacy_id FROM tune_changes WHERE legacy_id IS NOT NULL")}
        todo = [r for r in rows if r[0] not in have]
        if not todo:
            return 0
        if backup:
            try:
                backup()
            except Exception as e:  # noqa: BLE001  sin copia no se toca nada
                print(f"[autotune] backup: {e}")
                return 0
        n = 0
        for pid, ts, role, frm, to, reason, kind, status, rts in todo:
            st = {"pending": "proposed", "approved": "applied", "dismissed": "dismissed", "reverted": "reverted"}.get(status, "dismissed")
            rule = "R1" if kind == "try_local" else "R2"
            cid = self.add(f"agents.roles.{role}.engines", [frm], [to], rule, evidence=[{"metric": "legacy_proposal", "value": str(reason or "")}], explanation=reason or "",
                           expected="", risk="high", status=st, source="migration", role=role, legacy_id=pid, ts=ts, app_version=app_version,
                           title_en=f"{role}: {frm} -> {to}", title_es=f"{role}: {frm} -> {to}", reason="migrated from agents.db")
            if rts:
                self.update(cid, resolved_ts=rts)
            n += 1
        return n
