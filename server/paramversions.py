"""Versiones de parámetros (Autotune, etapa A): cada cambio de un ajuste de la tabla `tunables` es una versión numerada.

Base propia `<datos>/autotune/autotune.db`, tabla `param_versions`: n (v1, v2…), hash corto del JSON canónico, padre, ts,
autor (user · id de regla · undo · reset · migration), mensaje, versión de la app, diff (antes → después por clave),
instantánea del subconjunto ajustable (nunca claves ni tokens) y etiqueta. Solo se añade, como `git revert`:
restaurar vN crea una versión nueva con la instantánea de vN; nada se reescribe.

Cada petición del registro (executions.db) y cada evento de agents.db se sella con `current_n()` (0 = «antes de las versiones»).

API: init, current_n, current, record_cfg, ensure_baseline, restore, get, list_versions, diff, label.
Todo falla en silencio hacia «sin versiones» (current_n() = 0) para no romper el chat ni el guardado de ajustes.
"""
import hashlib
import json
import os
import sqlite3
import threading
import time

import tunables

AUTHORS = ("user", "undo", "reset", "migration")   # además de cualquier id de regla (R1…R8)
SCHEMA = """
CREATE TABLE IF NOT EXISTS param_versions(
  n INTEGER PRIMARY KEY AUTOINCREMENT, hash TEXT NOT NULL, parent INTEGER, ts REAL NOT NULL, author TEXT, message TEXT,
  app_version TEXT, diff_json TEXT, snapshot_json TEXT NOT NULL, label TEXT);
CREATE INDEX IF NOT EXISTS pv_ts ON param_versions(ts);
"""
COLS = "n,hash,parent,ts,author,message,app_version,diff_json,snapshot_json,label"


def snap_hash(snap):
    return hashlib.sha256(json.dumps(snap, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")).hexdigest()[:12]


def _row(r, full=True):
    d = dict(zip(COLS.split(","), r))
    d["diff"] = json.loads(d.pop("diff_json") or "{}")
    snap = json.loads(d.pop("snapshot_json") or "{}")
    if full:
        d["snapshot"] = snap
    return d


class Store:
    def __init__(self, path, app_version=""):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.app_version = app_version
        self.lock = threading.RLock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        self.db.commit()
        self.n = self._latest()

    def _latest(self):
        r = self.db.execute("SELECT MAX(n) FROM param_versions").fetchone()
        return int(r[0] or 0)

    def current_n(self):
        return self.n

    def get(self, n):
        with self.lock:
            r = self.db.execute(f"SELECT {COLS} FROM param_versions WHERE n=?", (int(n),)).fetchone()
        return _row(r) if r else None

    def current(self):
        return self.get(self.n) if self.n else None

    def create(self, snap, author="user", message="", force=False):
        """Nueva versión con esta instantánea; None si no cambia nada respecto a la vigente (salvo force)."""
        h = snap_hash(snap)
        with self.lock:
            cur = self.current()
            if cur and cur["hash"] == h and not force:
                return None
            d = tunables.diff(cur["snapshot"] if cur else {}, snap) if cur else {}
            c = self.db.execute("INSERT INTO param_versions(hash,parent,ts,author,message,app_version,diff_json,snapshot_json) VALUES(?,?,?,?,?,?,?,?)",
                                (h, cur["n"] if cur else None, time.time(), str(author or "user")[:40], str(message or "")[:200], self.app_version,
                                 json.dumps(d, ensure_ascii=False), json.dumps(snap, ensure_ascii=False, sort_keys=True)))
            self.db.commit()
            self.n = c.lastrowid
            return self.get(self.n)

    def record_cfg(self, cfg, author="user", message=""):
        return self.create(tunables.snapshot(cfg), author, message)

    def restore(self, n, cfg, author="undo", message=""):
        """Aplica la instantánea de vN a cfg (en memoria) y crea la versión nueva. None si no existe o ya era igual."""
        v = self.get(n)
        if not v:
            return None
        tunables.apply_snapshot(cfg, v["snapshot"])
        return self.create(tunables.snapshot(cfg), author, message or f"restore v{int(n)}")

    def list_versions(self, page=1, per=20):
        per = max(1, min(int(per or 20), 100))
        page = max(1, int(page or 1))
        with self.lock:
            total = int(self.db.execute("SELECT COUNT(*) FROM param_versions").fetchone()[0])
            rows = self.db.execute(f"SELECT {COLS} FROM param_versions ORDER BY n DESC LIMIT ? OFFSET ?", (per, (page - 1) * per)).fetchall()
        return {"page": page, "per": per, "total": total, "current": self.n, "versions": [_row(r, full=False) for r in rows]}

    def diff(self, a, b):
        """{clave: [en a, en b]} entre dos versiones; None si alguna no existe."""
        va, vb = self.get(a), self.get(b)
        if not va or not vb:
            return None
        return tunables.diff(va["snapshot"], vb["snapshot"])

    def all_versions(self, limit=5000):
        """Todas las versiones (con instantánea), de la más antigua a la más nueva; para exportar."""
        with self.lock:
            rows = self.db.execute(f"SELECT {COLS} FROM param_versions ORDER BY n ASC LIMIT ?", (int(limit),)).fetchall()
        return [_row(r) for r in rows]

    def label(self, n, text):
        with self.lock:
            c = self.db.execute("UPDATE param_versions SET label=? WHERE n=?", (str(text or "")[:80] or None, int(n)))
            self.db.commit()
            return c.rowcount > 0


STORE = None


def init(path, app_version=""):
    global STORE
    STORE = Store(path, app_version)
    return STORE


def _s():
    return STORE


def current_n():
    """Número de la versión vigente para sellar peticiones (0 si no hay versiones o la base no abre)."""
    return STORE.current_n() if STORE else 0


def current():
    return STORE.current() if STORE else None


def ensure_baseline(cfg, app_version=None):
    """Primera versión (autor migration) con los ajustes de ahora, si aún no hay ninguna. Llamar al arrancar."""
    if STORE and not STORE.n:
        if app_version is not None:
            STORE.app_version = app_version
        return STORE.record_cfg(cfg, "migration", "baseline")
    return None


def record_cfg(cfg, author="user", message=""):
    """Gancho de save_config: crea versión si cambió el subconjunto ajustable. Nunca lanza."""
    try:
        if STORE is None:
            return None
        if not STORE.n:
            ensure_baseline(cfg)
            return None
        return STORE.record_cfg(cfg, author, message)
    except Exception as e:  # noqa: BLE001
        print(f"[paramversions] {e}")
        return None


def restore(n, cfg, author="undo", message=""):
    return STORE.restore(n, cfg, author, message) if STORE else None


def get(n):
    return STORE.get(n) if STORE else None


def list_versions(page=1, per=20):
    return STORE.list_versions(page, per) if STORE else {"page": 1, "per": per, "total": 0, "current": 0, "versions": []}


def diff(a, b):
    return STORE.diff(a, b) if STORE else None


def all_versions(limit=5000):
    return STORE.all_versions(limit) if STORE else []


def label(n, text):
    return STORE.label(n, text) if STORE else False
