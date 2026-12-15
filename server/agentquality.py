"""Calidad de la red de agentes (0.35): registro por respuesta, atribución de quejas y reajuste propuesto.

Todo local (SQLite en <datos>/agents/agents.db), nunca dentro de la canción. Sirve para tres cosas:
  1. Monitor de calidad: aceptación, quejas, «Deshacer», escaladas y tokens por rol y por motor.
  2. Atribución: tú dices lo que falla («el bajo suena sucio») y se averigua QUIÉN lo hizo, con reglas (0 tokens):
     cruza lo que dices con las pistas, los parámetros y las palabras de los últimos cambios aplicados.
  3. Reajuste: con N fallos consistentes de un rol con un motor (configurable) se PROPONE pasarlo al siguiente motor.
     Nunca cambia solo salvo que tú elijas el modo «auto»; todo queda en un historial reversible.
"""
import json
import os
import sqlite3
import threading
import time
import uuid

import agents
import paramversions

SCHEMA = """
CREATE TABLE IF NOT EXISTS events(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, request_id TEXT, role TEXT, dept TEXT, engine TEXT, who TEXT, reason TEXT,
  confidence REAL, tracks TEXT, params TEXT, text TEXT, tokens_in INTEGER, tokens_out INTEGER, free_tokens INTEGER,
  escalated INTEGER DEFAULT 0, schema_ok INTEGER DEFAULT 1, ms INTEGER, applied INTEGER DEFAULT 0, net INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS feedback(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, event_id TEXT, role TEXT, engine TEXT, kind TEXT, note TEXT);
CREATE TABLE IF NOT EXISTS proposals(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, role TEXT, from_engine TEXT, to_engine TEXT, reason TEXT, kind TEXT,
  status TEXT DEFAULT 'pending', resolved_ts REAL);
CREATE TABLE IF NOT EXISTS vocab(word TEXT, role TEXT, n INTEGER, PRIMARY KEY(word, role));
CREATE INDEX IF NOT EXISTS events_ts ON events(ts);
CREATE INDEX IF NOT EXISTS feedback_role ON feedback(role, engine, ts);
"""

COMPLAINT_WORDS = ["no me gusta", "suena mal", "esta mal", "mal ", "no suena", "no encaja", "muy fuerte", "muy flojo", "demasiado", "sucio", "feo",
                   "horrible", "apagado", "falta ", "too much", "too many", "no es lo que", "no queria", "deshaz", "error", "roto", "no funciona", "confuso", "sobra", "no pega", "fatal",
                   "too loud", "too quiet", "sounds bad", "i don't like", "wrong", "muddy", "broken"]
PRAISE_WORDS = ["me gusta", "perfecto", "genial", "queda bien", "suena bien", "me encanta", "bien asi", "great", "nice", "perfect", "love it"]

# palabras de queja → parámetros de Tidal que las provocan (para ver quién tocó eso)
PARAM_WORDS = {"eco": {"room", "delay", "delaytime", "delayfeedback", "size", "sz"}, "reverb": {"room", "size", "sz"}, "fuerte": {"gain", "shape"}, "flojo": {"gain"},
               "volumen": {"gain"}, "brillo": {"lpf", "hpf", "cutoff"}, "sucio": {"room", "crush", "coarse", "shape", "lpf"}, "turbio": {"room", "lpf", "crush"},
               "distors": {"shape", "crush", "coarse"}, "loud": {"gain"}, "muddy": {"room", "lpf", "lpf"}, "echo": {"room", "delay"}}

WEEK = 7 * 86400


class Store:
    def __init__(self, path, on_migrate=None):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.executescript(SCHEMA)
        if "param_version" not in [r[1] for r in self.db.execute("PRAGMA table_info(events)")]:   # Autotune: NULL = v0
            if on_migrate and self.db.execute("SELECT 1 FROM events LIMIT 1").fetchone():
                try:
                    on_migrate()   # compat: copia de seguridad antes de tocar una base con datos
                except Exception as e:  # noqa: BLE001
                    print(f"[agentquality] backup: {e}")
            self.db.execute("ALTER TABLE events ADD COLUMN param_version INTEGER")
        self.db.commit()

    # ---------------------------------------------------------------- registro
    def record(self, req_id, decision, caller, prov, text="", tokens=None, schema_ok=True, ms=None, free_tokens=0, net=False):
        """Una fila por respuesta atendida: quién (rol y motor), con qué confianza y sobre qué pistas/parámetros."""
        try:
            state = getattr(caller, "state", {}) if caller else {}
            used = (state.get("used") or [None])[-1]
            eid = uuid.uuid4().hex[:12]
            tin, tout = (tokens or (None, None))[:2]
            with self.lock, self.db:
                self.db.execute("INSERT INTO events(id,ts,request_id,role,dept,engine,who,reason,confidence,tracks,params,text,tokens_in,tokens_out,"
                                "free_tokens,escalated,schema_ok,ms,applied,net,param_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,0,?,?)",
                                (eid, time.time(), req_id, decision.get("specialist") or "maestro", decision.get("dept") or "maestro",
                                 used or ("maestro" if decision.get("who") != "specialist" else None), decision.get("who"), decision.get("reason"),
                                 decision.get("confidence"), json.dumps([r["track"] for r in prov]), json.dumps(sorted({p for r in prov for p in r["params"]})),
                                 str(text or "")[:160], tin, tout, int(free_tokens or 0), 1 if state.get("escalated") else 0, 1 if schema_ok else 0, ms, 1 if net else 0, paramversions.current_n()))
            return eid
        except Exception as e:  # noqa: BLE001
            print(f"[agentquality] {e}")
            return None

    def mark_applied(self, eid):
        with self.lock, self.db:
            self.db.execute("UPDATE events SET applied=1 WHERE id=?", (eid,))

    # ---------------------------------------------------------------- señales
    def feedback(self, event_id, kind, note="", cfg=None):
        """kind: accept · undo · complaint · praise · rating1..rating5. Devuelve la propuesta nueva, si la hay."""
        with self.lock:
            row = self.db.execute("SELECT role, engine FROM events WHERE id=?", (event_id,)).fetchone()
        if not row or kind not in ("accept", "undo", "complaint", "praise") and not str(kind).startswith("rating"):
            return None
        with self.lock, self.db:
            self.db.execute("INSERT INTO feedback VALUES(?,?,?,?,?,?,?)", (uuid.uuid4().hex[:12], time.time(), event_id, row[0], row[1], kind, str(note)[:160]))
        if kind in ("undo", "complaint") or kind in ("rating1", "rating2"):
            return self.maybe_propose(cfg or {}, row[0], row[1])
        return None

    def accept_previous(self, cfg=None, minutes=30):
        """Seguir adelante sin quejarte cuenta como aceptar la última respuesta de un especialista (si no tiene ya señal)."""
        with self.lock:
            row = self.db.execute("SELECT e.id FROM events e WHERE e.who='specialist' AND e.applied=0 AND e.ts>? AND "
                                  "NOT EXISTS(SELECT 1 FROM feedback f WHERE f.event_id=e.id) ORDER BY e.ts DESC LIMIT 1", (time.time() - minutes * 60,)).fetchone()
        if not row:
            return None
        with self.lock, self.db:
            self.db.execute("UPDATE events SET applied=1 WHERE id=?", (row[0],))
        return self.feedback(row[0], "accept", "", cfg)

    def recent_events(self, limit=5, since=None):
        q, a = "SELECT id,ts,role,dept,engine,tracks,params,text FROM events WHERE who='specialist' ", []
        if since:
            q += "AND ts>=? "
            a.append(since)
        q += "ORDER BY ts DESC LIMIT ?"
        a.append(int(limit))
        with self.lock:
            rows = self.db.execute(q, a).fetchall()
        return [{"id": r[0], "ts": r[1], "role": r[2], "dept": r[3], "engine": r[4], "tracks": json.loads(r[5] or "[]"), "params": json.loads(r[6] or "[]"), "text": r[7]}
                for r in rows]

    # ---------------------------------------------------------------- atribución (reglas, 0 tokens)
    def attribute(self, text, session, cfg, window=5):
        """¿A quién se refiere una queja? Puntúa los últimos cambios aplicados. Devuelve
        {"complaint": bool, "best": evento|None, "confidence": 0..1, "candidates": [...], "ask": bool}."""
        t = agents._norm(text)
        complaint = any(w in t for w in COMPLAINT_WORDS)
        out = {"complaint": complaint, "best": None, "confidence": 0.0, "candidates": [], "ask": False}
        if not complaint:
            out["praise"] = any(w in t for w in PRAISE_WORDS)
            return out
        names = {x.get("id"): [n for n in (agents._norm(x.get("name")), agents._norm(x.get("kind"))) if n] for x in ((session or {}).get("tracks") or []) if isinstance(x, dict)}
        vocab = self._vocab()
        scored = []
        for i, ev in enumerate(self.recent_events(window)):
            sc = 0.0
            for tid in ev["tracks"]:
                if any(nm in t for nm in names.get(tid) or []) or (tid and tid in t.split()):
                    sc += 2.0
            sp = agents.SPECIALISTS.get(ev["role"])
            if sp:
                sc += 1.5 * agents._hits(t, sp["words"])
            sc += sum(1 for p in ev["params"] if p.lower() in t or any(w in t for w, ps in PARAM_WORDS.items() if p.lower() in ps))
            sc += 0.8 * sum(1 for w in t.split() if (w, ev["role"]) in vocab)
            sc += max(0.0, 0.6 - 0.1 * i)     # lo más reciente pesa un poco más
            scored.append((sc, ev))
        scored.sort(key=lambda x: -x[0])
        if not scored:
            return out
        if scored[0][0] <= 1.2:    # no dice sobre qué es: la última respuesta (si solo hay una) o un chip entre las últimas
            last = [e for _s, e in sorted(scored, key=lambda x: -x[1]["ts"])][:3]
            roles = {e["role"] for e in last}
            out.update(best=last[0], confidence=0.6, candidates=last, ask=len(roles) > 1)
            return out
        # lo que importa es QUÉ ROL fue: varios cambios del mismo rol no son una duda
        by_role = {}
        for sc, ev in scored:
            if ev["role"] not in by_role:
                by_role[ev["role"]] = (sc, ev)
        ranked = sorted(by_role.values(), key=lambda x: -x[0])
        best, second = ranked[0][0], (ranked[1][0] if len(ranked) > 1 else 0.0)
        conf = round(best / (best + second + 0.25), 2)
        out.update(best=ranked[0][1], confidence=conf, candidates=[e for _s, e in ranked[:3]])
        thr = agents.settings(cfg)["learning"]["attribution_confidence"]
        out["ask"] = conf < thr and len(ranked) > 1
        return out

    def confirm_attribution(self, text, event_id):
        """El alumno pulsó el chip: refuerza el vocabulario palabra → rol (memoria local)."""
        with self.lock:
            row = self.db.execute("SELECT role FROM events WHERE id=?", (event_id,)).fetchone()
        if not row:
            return
        with self.lock, self.db:
            for w in set(agents._norm(text).split()):
                if len(w) >= 4:
                    self.db.execute("INSERT INTO vocab VALUES(?,?,1) ON CONFLICT(word,role) DO UPDATE SET n=n+1", (w, row[0]))

    def _vocab(self):
        with self.lock:
            return {(w, r) for w, r, n in self.db.execute("SELECT word, role, n FROM vocab WHERE n>=2")}

    # ---------------------------------------------------------------- calidad
    def quality(self, cfg, days=30):
        """Métricas por rol y por motor para el monitor: aceptación, quejas, deshacer, escaladas y tokens."""
        since = time.time() - days * 86400
        win = agents.settings(cfg)["learning"]["window"]
        with self.lock:
            ev = self.db.execute("SELECT id,ts,role,engine,who,escalated,schema_ok,tokens_in,tokens_out,free_tokens,ms,reason FROM events WHERE ts>=?", (since,)).fetchall()
            fb = self.db.execute("SELECT role,engine,kind,ts FROM feedback WHERE ts>=?", (since,)).fetchall()
        roles = {}
        def slot(role, eng):
            return roles.setdefault(role, {}).setdefault(eng or "maestro", {"n": 0, "accept": 0, "undo": 0, "complaint": 0, "escalated": 0, "bad_json": 0,
                                                                         "tokens_in": 0, "tokens_out": 0, "free_tokens": 0, "ms": []})
        for _id, _ts, role, eng, who, esc, ok, tin, tout, free, ms, _r in ev:
            s = slot(role, eng)
            s["n"] += 1
            s["escalated"] += int(esc or 0)
            s["bad_json"] += 0 if ok else 1
            s["tokens_in"] += int(tin or 0)
            s["tokens_out"] += int(tout or 0)
            s["free_tokens"] += int(free or 0)
            if ms:
                s["ms"].append(ms)
        for role, eng, kind, _ts in fb:
            s = slot(role, eng)
            if kind in ("accept", "praise") or kind in ("rating4", "rating5"):
                s["accept"] += 1
            elif kind == "undo":
                s["undo"] += 1
            elif kind in ("complaint", "rating1", "rating2"):
                s["complaint"] += 1
        cmp_ = {}
        with self.lock:
            rows = self.db.execute("SELECT e.net, COUNT(DISTINCT e.id), SUM(COALESCE(e.tokens_in,0)), SUM(COALESCE(e.tokens_out,0)), SUM(COALESCE(e.free_tokens,0)), "
                                   "SUM(e.escalated) FROM events e WHERE e.ts>=? GROUP BY e.net", (since,)).fetchall()
            fbs = self.db.execute("SELECT e.net, f.kind, COUNT(*) FROM feedback f JOIN events e ON e.id=f.event_id WHERE f.ts>=? GROUP BY e.net, f.kind", (since,)).fetchall()
        for net, n, tin, tout, free, esc in rows:
            cmp_["on" if net else "off"] = {"n": n, "tokens_in": tin or 0, "tokens_out": tout or 0, "free_tokens": free or 0, "escalated": esc or 0,
                                            "tokens_per_answer": round(((tin or 0) + (tout or 0)) / n) if n else None, "accept": 0, "undo": 0, "complaint": 0}
        for net, kind, c in fbs:
            slotc = cmp_.get("on" if net else "off")
            if slotc is not None:
                k = "accept" if kind in ("accept", "praise", "rating4", "rating5") else "undo" if kind == "undo" else "complaint" if kind in ("complaint", "rating1", "rating2") else None
                if k:
                    slotc[k] += c
        router_stats = {"specialist": sum(1 for e in ev if e[4] == "specialist"), "maestro": sum(1 for e in ev if e[4] != "specialist"),
                        "escalated": sum(int(e[5] or 0) for e in ev)}
        out = []
        for role, engs in roles.items():
            for eng, s in engs.items():
                signals = s["accept"] + s["undo"] + s["complaint"]
                ms = sorted(s.pop("ms"))
                s.update(role=role, engine=eng, signals=signals,
                         accept_rate=round(s["accept"] / signals, 2) if signals else None,
                         bad_per_100=round(100 * (s["undo"] + s["complaint"]) / s["n"], 1) if s["n"] else None,
                         p50_ms=ms[len(ms) // 2] if ms else None)
                s["status"] = self._light(s, cfg)
                out.append(s)
        out.sort(key=lambda x: (x["role"], x["engine"]))
        return {"days": days, "window": win, "router": router_stats, "compare": cmp_, "roles": out}

    @staticmethod
    def _light(s, cfg):
        """Semáforo: verde / ámbar / rojo (None si aún no hay señales)."""
        if s["signals"] < 3:
            return "none"
        bad = (s["undo"] + s["complaint"]) / max(1, s["signals"])
        return "red" if bad >= 0.5 else "amber" if bad >= 0.25 else "green"

    # ---------------------------------------------------------------- reajuste
    def maybe_propose(self, cfg, role, engine):
        """¿Debe proponerse cambiar el motor de este rol? Con N fallos en la ventana y sin éxitos que lo contradigan."""
        L = agents.settings(cfg)["learning"]
        if role not in agents.SPECIALISTS or L["mode"] == "log" or not engine:
            return None
        with self.lock:
            rows = self.db.execute("SELECT kind FROM feedback WHERE role=? AND engine=? ORDER BY ts DESC LIMIT ?", (role, engine, L["window"])).fetchall()
            recent = self.db.execute("SELECT COUNT(*) FROM proposals WHERE role=? AND ts>? ", (role, time.time() - WEEK)).fetchone()[0]
            pending = self.db.execute("SELECT COUNT(*) FROM proposals WHERE role=? AND status='pending'", (role,)).fetchone()[0]
        kinds = [r[0] for r in rows]
        fails = sum(1 for k in kinds if k in ("undo", "complaint", "rating1", "rating2"))
        wins = sum(1 for k in kinds if k in ("accept", "praise", "rating4", "rating5"))
        if fails < L["failures_to_propose"] or wins >= fails or pending or recent >= L["max_proposals_per_role_week"]:
            return None
        chain = agents.role_engines(cfg, role)
        nxt = next((e for e in chain[chain.index(engine) + 1:] if e != engine), None) if engine in chain else None
        if not nxt:
            return None
        return self._add_proposal(cfg, role, engine, nxt, f"{fails} fallos de {len(kinds)} señales con «{engine}»", "downgrade")

    def maybe_try_local(self, cfg, role):
        """Al revés: si Claude acierta siempre en un rol, se propone probar el local (solo si el rol lo permite)."""
        L = agents.settings(cfg)["learning"]
        if role not in agents.SPECIALISTS or L["mode"] == "log":
            return None
        chain = agents.role_engines(cfg, role)
        if "local" in chain or "local" not in agents.SPECIALISTS[role]["engines"] + ["local"]:
            return None
        with self.lock:
            rows = self.db.execute("SELECT kind FROM feedback WHERE role=? ORDER BY ts DESC LIMIT ?", (role, L["successes_to_try_local"])).fetchall()
            pend = self.db.execute("SELECT COUNT(*) FROM proposals WHERE role=? AND ts>?", (role, time.time() - WEEK)).fetchone()[0]
        if len(rows) < L["successes_to_try_local"] or pend or any(r[0] not in ("accept", "praise", "rating4", "rating5") for r in rows):
            return None
        return self._add_proposal(cfg, role, chain[0], "local", f"{len(rows)} aciertos seguidos: probar el modelo local (gratis)", "try_local")

    def _add_proposal(self, cfg, role, frm, to, reason, kind):
        pid = uuid.uuid4().hex[:12]
        with self.lock, self.db:
            self.db.execute("INSERT INTO proposals(id,ts,role,from_engine,to_engine,reason,kind) VALUES(?,?,?,?,?,?,?)", (pid, time.time(), role, frm, to, reason, kind))
        return {"id": pid, "role": role, "from": frm, "to": to, "reason": reason, "kind": kind, "auto": agents.settings(cfg)["learning"]["mode"] == "auto"}

    def proposals(self, status=None, limit=50):
        q, a = "SELECT id,ts,role,from_engine,to_engine,reason,kind,status,resolved_ts FROM proposals ", []
        if status:
            q += "WHERE status=? "
            a.append(status)
        q += "ORDER BY ts DESC LIMIT ?"
        a.append(limit)
        with self.lock:
            rows = self.db.execute(q, a).fetchall()
        return [{"id": r[0], "ts": r[1], "role": r[2], "from": r[3], "to": r[4], "reason": r[5], "kind": r[6], "status": r[7], "resolved_ts": r[8]} for r in rows]

    def resolve(self, pid, status):
        """approved · dismissed · reverted. Devuelve la propuesta (el llamador aplica o deshace en la configuración)."""
        if status not in ("approved", "dismissed", "reverted"):
            return None
        with self.lock:
            row = self.db.execute("SELECT id,role,from_engine,to_engine,status,kind FROM proposals WHERE id=?", (pid,)).fetchone()
        if not row:
            return None
        with self.lock, self.db:
            self.db.execute("UPDATE proposals SET status=?, resolved_ts=? WHERE id=?", (status, time.time(), pid))
        return {"id": row[0], "role": row[1], "from": row[2], "to": row[3], "status": status, "kind": row[5]}


def apply_engine_change(cfg, role, to_engine, revert_to=None):
    """Devuelve la configuración con el motor `to_engine` al frente de la lista del rol (o la lista que había)."""
    cfg = dict(cfg or {})
    a = dict(cfg.get("agents") or {})
    roles = dict(a.get("roles") or {})
    cur = dict(roles.get(role) or {})
    chain = agents.role_engines(cfg, role)
    if revert_to is not None:
        cur["engines"] = revert_to
    else:
        cur["engines"] = [to_engine] + [e for e in chain if e != to_engine]
    roles[role] = cur
    a["roles"], a["profile"] = roles, "custom"
    cfg["agents"] = a
    return cfg
