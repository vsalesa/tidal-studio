"""Ayudas para las pruebas de Autotune: entorno temporal con libro, agentes, versiones y motor, y filas sintéticas."""
import copy
import json
import os
import sys
import tempfile
import time
import uuid

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "server"))
import agentquality  # noqa: E402
import autotune  # noqa: E402
import autotune_learn  # noqa: E402
import ledger  # noqa: E402
import paramversions  # noqa: E402
import tunechanges  # noqa: E402

NOW = 1_800_000_000.0   # reloj fijo de las pruebas
DAY = 86400


class Env:
    def __init__(self, cfg=None, app_version="0.38.4"):
        self.d = tempfile.mkdtemp()
        self.cfg = cfg if cfg is not None else {}
        self.clock = [NOW]
        self.pv = paramversions.init(os.path.join(self.d, "autotune", "autotune.db"), app_version)
        self.pv.record_cfg(self.cfg, "migration", "baseline")
        self.ledger = ledger.Ledger(os.path.join(self.d, "ex", "executions.db"), app_version)
        self.agents = agentquality.Store(os.path.join(self.d, "agents", "agents.db"))
        self.store = tunechanges.Store(os.path.join(self.d, "autotune", "autotune.db"))
        self.learn = autotune_learn.Learn(self.store, app_version)
        self.learn.now = lambda: self.clock[0]
        self.saved = []
        self.llm_replies = []
        self.llm_calls = []
        self.engine = autotune.Engine(self.store, self.learn, self.ledger, self.agents, self.load, self.save, app_version, backup=lambda: self.saved.append("backup"),
                                      llm_call=self._llm, now=lambda: self.clock[0])

    def load(self):
        return copy.deepcopy(self.cfg)

    def save(self, cfg, author="user", message=""):
        new = copy.deepcopy(cfg)
        self.cfg.clear()
        self.cfg.update(new)
        self.saved.append((author, message))
        paramversions.record_cfg(self.cfg, author, message)

    def _llm(self, kind, system, user, cfg):
        self.llm_calls.append((kind, user))
        r = self.llm_replies.pop(0) if self.llm_replies else None
        if isinstance(r, Exception) or r is None:
            raise r or RuntimeError("no model")
        return (r if isinstance(r, str) else json.dumps(r)), 1500, 200

    def set_autotune(self, **kw):
        self.cfg.setdefault("autotune", {}).update(kw)

    # ---- filas sintéticas
    def req(self, ts=None, engine="claude", total=2000, ttft=800, tin=3000, tout=400, gen_out=None, outcome="ok", pv=None, app="0.38.4", provider="claudecode", rule=None, text="hola"):
        rid = uuid.uuid4().hex[:12]
        lay = {"claude": {"llm": {"status": "hit", "calls": 1, "tokens_in": tin, "tokens_out": tout}}, "local": {"local_model": {"status": "hit", "ttft_ms": 90}},
               "rules": {"rules": {"status": "hit", "rule": rule or "set-tempo"}}, "recipe": {"rules": {"status": "hit", "rule": rule or "recipe:x"}}}[engine]
        calls = 1 if engine == "claude" else 0
        with self.ledger.lock, self.ledger.db:
            self.ledger.db.execute("INSERT INTO executions(id,ts,version,text,answered_by,total_ms,llm_calls,tokens_in,tokens_out,tokens_cached,provider,layers,steps,local_ms,ttft_ms,"
                                   "gen_out,outcome,param_version) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                                   (rid, ts or self.clock[0] - 3600, app, text, "rules" if engine in ("rules", "recipe") else "llm", total, calls, tin if engine == "claude" else None,
                                    tout if engine == "claude" else None, 0, provider if engine == "claude" else ("local" if engine == "local" else None),
                                    json.dumps(lay), "[]", 0, ttft if engine != "rules" else None, gen_out, outcome, pv if pv is not None else self.pv.current_n()))
        return rid

    def event(self, rid, role="bombo_caja", engine="haiku", schema_ok=True, fb=(), ts=None):
        eid = uuid.uuid4().hex[:12]
        with self.agents.lock, self.agents.db:
            self.agents.db.execute("INSERT INTO events(id,ts,request_id,role,dept,engine,who,schema_ok,applied) VALUES(?,?,?,?,?,?,?,?,1)",
                                   (eid, ts or self.clock[0] - 3600, rid, role, "ritmo", engine, "specialist", 1 if schema_ok else 0))
            for k in fb:
                self.agents.db.execute("INSERT INTO feedback VALUES(?,?,?,?,?,?,?)", (uuid.uuid4().hex[:12], ts or self.clock[0] - 3000, eid, role, engine, k, ""))
        return eid

    def fill(self, n, ts=None, **kw):
        base = ts if ts is not None else self.clock[0] - 86400 * 2
        return [self.req(ts=base + i * 60, **kw) for i in range(n)]
