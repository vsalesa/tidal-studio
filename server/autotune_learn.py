"""Aprender del uso (Autotune, etapa B): recetas, ejemplos para el modelo local y caché de respuestas de enseñanza.

Todo sale de las respuestas REMOTAS aceptadas y se calcula fuera de las peticiones (la pasada de Autotune); lo único que ocurre al
responder es una fila pequeña en `observations` y, al servir, una búsqueda en un diccionario.

- Receta: {plantilla, acción, validador}. Dato, no código. Plantilla = el mensaje normalizado con la pista como {track} y los números como {num}.
  Acciones ejecutables con validador y rango: set_param (un parámetro numérico de una pista) y set_tempo. Lección 0.36.1: el valor sale
  LITERALMENTE del mensaje (o es una constante validada de la receta) y la pista se encuentra por el nombre del mensaje; si algo no cuadra, se declina.
- Se propone con >= K respuestas aceptadas y consistentes y una prueba retrospectiva (>= 90 % y ninguna coincidencia con deshacer/queja).
- Ejemplos: respuestas aceptadas por rol (limpias, acotadas, recientes primero). Caché: pregunta de enseñanza idéntica ya contestada y aceptada.
"""
import hashlib
import json
import re
import threading
import time

import aiexport
import volume

PARAMS = {"gain": (0.1, 2.0), "pan": (0.0, 1.0), "lpf": (20.0, 20000.0), "hpf": (20.0, 20000.0), "room": (0.0, 1.0), "size": (0.0, 1.0), "delay": (0.0, 1.0),
          "delayfeedback": (0.0, 0.95), "shape": (0.0, 1.0), "crush": (1.0, 16.0), "coarse": (1.0, 32.0), "speed": (0.25, 4.0), "legato": (0.0, 4.0)}
PARAM_ROLE = {"gain": "eq_volumen_reverb", "pan": "eq_volumen_reverb", "lpf": "eq_volumen_reverb", "hpf": "eq_volumen_reverb", "room": "eq_volumen_reverb",
              "size": "eq_volumen_reverb", "delay": "eq_volumen_reverb", "delayfeedback": "eq_volumen_reverb", "shape": "sintesis_samples", "crush": "sintesis_samples",
              "coarse": "sintesis_samples", "speed": "sintesis_samples", "legato": "sintesis_samples"}
TEMPO = (40, 220)
NUM = r"-?\d+(?:\.\d+)?"
_NUM_RX = re.compile(r"\d+(?:[.,]\d+)?")
_PARAM_RX = re.compile(rf"#\s*([a-zA-Z]+)\s+({NUM})(?![\w(.])")
_QUESTION = re.compile(r"^(?:que|qué|como|cómo|cual|cuál|por que|por qué|para que|para qué|cuando|cuándo|what|how|why|which|when|explain|explica|explicame|define|diferencia|difference)\b", re.I)
_CTX = re.compile(r"\b(?:mi|mis|esta|este|my|this|the song|la cancion|la canción|pista|track|d\d+)\b", re.I)
MAX_WORDS = 14
OBS_KEEP_DAYS = 120
IMPLICIT_ACCEPT_MIN = 30      # minutos sin deshacer ni queja = aceptada
SCHEMA = """
CREATE TABLE IF NOT EXISTS observations(
  request_id TEXT PRIMARY KEY, ts REAL NOT NULL, role TEXT, lang TEXT, text TEXT, template TEXT, nums TEXT, track TEXT, action_json TEXT,
  tracks_json TEXT, remote INTEGER DEFAULT 1, engine TEXT, answer_json TEXT, app_version TEXT, feedback TEXT DEFAULT '[]', question INTEGER DEFAULT 0, has_changes INTEGER DEFAULT 0);
CREATE INDEX IF NOT EXISTS obs_tpl ON observations(template);
CREATE TABLE IF NOT EXISTS recipes(
  id TEXT PRIMARY KEY, ts REAL NOT NULL, template TEXT NOT NULL, spec_json TEXT NOT NULL, role TEXT, status TEXT DEFAULT 'proposed', backtest_json TEXT,
  hits INTEGER DEFAULT 0, change_id TEXT, demoted_ts REAL, approved_ts REAL);
CREATE TABLE IF NOT EXISTS fewshot(
  id TEXT PRIMARY KEY, role TEXT, ts REAL, user_text TEXT, answer TEXT, request_id TEXT, app_version TEXT);
CREATE TABLE IF NOT EXISTS answer_cache(
  qhash TEXT PRIMARY KEY, ts REAL, question TEXT, lang TEXT, answer_json TEXT, app_version TEXT, hits INTEGER DEFAULT 0, valid INTEGER DEFAULT 1, invalid_reason TEXT);
"""


def _L(lang):
    return lambda a, b: a if not str(lang or "es").startswith("en") else b


def _num(s):
    return float(str(s).replace(",", "."))


def _fmtv(v):
    return f"{v:g}"


# ---------------------------------------------------------------- plantillas
def template_of(text, tracks):
    """(plantilla|None, {"track": id|None, "nums": [floats]}). None si el mensaje es largo, mezcla peticiones o no tiene huecos que aprender."""
    t = volume._norm(text).strip()
    if not t or len(t.split()) > MAX_WORDS or volume._MIXED.search(t):
        return None, {"track": None, "nums": []}
    t = re.sub(r"[.!¡¿?\"«»]", " ", t)
    tr = volume.find_track(t, [x for x in tracks or [] if isinstance(x, dict)])
    names = set()
    if tr:
        names = {volume._stem(w) for w in re.findall(r"[a-z0-9]+", volume._norm(tr.get("name")))} | {str(tr.get("id") or "").lower()}
    nums = [_num(m) for m in _NUM_RX.findall(t)]
    toks, last = [], None
    for w in re.findall(r"[a-z0-9]+|\d+(?:[.,]\d+)?", t):
        if _NUM_RX.fullmatch(w):
            tok = "{num}"
        elif tr and (w in names or volume._stem(w) in names):
            tok = "{track}"
        else:
            tok = w
        if tok == "{track}" and last == "{track}":
            continue
        toks.append(tok)
        last = tok
    return " ".join(toks), {"track": str(tr["id"]) if tr else None, "nums": nums}


# ---------------------------------------------------------------- acciones
def _params(code):
    return {m.group(1): float(m.group(2)) for m in _PARAM_RX.finditer(code or "")}


def _skeleton(code):
    return re.sub(r"\s+", " ", _PARAM_RX.sub("", code or "")).strip()


def derive_action(session, reply):
    """Qué hizo una respuesta, en un tipo ejecutable: set_tempo, set_param (una pista, un parámetro numérico) u other."""
    ch = (reply or {}).get("cambios") or {}
    if not isinstance(ch, dict):
        return {"type": "other"}
    pistas = [p for p in ch.get("pistas") or [] if isinstance(p, dict)]
    if ch.get("bpm") and not pistas and not ch.get("eliminar"):
        try:
            return {"type": "set_tempo", "bpm": float(ch["bpm"])}
        except (TypeError, ValueError):
            return {"type": "other"}
    if len(pistas) != 1 or ch.get("bpm") or ch.get("eliminar"):
        return {"type": "other"}
    p = pistas[0]
    old = next((x for x in (session or {}).get("tracks") or [] if isinstance(x, dict) and str(x.get("id")) == str(p.get("id"))), None)
    if not old or _skeleton(old.get("code")) != _skeleton(p.get("codigo")):
        return {"type": "other"}
    a, b = _params(old.get("code")), _params(p.get("codigo"))
    ch_ = {k: v for k, v in b.items() if a.get(k) != v}
    if len(ch_) != 1 or any(k not in b for k in a):
        return {"type": "other"}
    k, v = next(iter(ch_.items()))
    return {"type": "set_param", "track": str(p.get("id")), "param": k, "value": v} if k in PARAMS else {"type": "other"}


def set_param_code(code, param, value):
    """Código con `# param valor` cambiado o añadido; None si el parámetro es un patrón/comentario/varios (decide Maestro)."""
    import quickcmd
    g = quickcmd._param_get(code or "", param)
    if g[0] == "hard":
        return None
    if g[0] == "num":
        return code[:g[2][0]] + f"# {param} {_fmtv(value)}" + code[g[2][1]:]
    return (code or "").rstrip() + f" # {param} {_fmtv(value)}"


def _locked(tr):
    return isinstance(tr.get("lock"), dict) and any(tr["lock"].values())


def valid_spec(spec):
    """Validador de una receta: tipo permitido, parámetro y rango conocidos. (True, "") o (False, motivo)."""
    if not isinstance(spec, dict) or not isinstance(spec.get("template"), str):
        return False, "bad spec"
    if spec.get("type") == "set_tempo":
        return (True, "") if spec.get("value_from") == "num" and "{num}" in spec["template"] else (False, "tempo must come from the message")
    if spec.get("type") != "set_param" or spec.get("param") not in PARAMS:
        return False, "action type not executable"
    if spec.get("value_from") == "const":
        lo, hi = PARAMS[spec["param"]]
        v = spec.get("const")
        if isinstance(v, bool) or not isinstance(v, (int, float)) or not lo <= v <= hi:
            return False, "constant out of range"
    elif spec.get("value_from") != "num":
        return False, "unknown value source"
    if "{track}" not in spec["template"]:
        return False, "template has no track slot"
    return True, ""


def resolve(spec, text, tracks):
    """Aplica una receta a un mensaje: devuelve la acción {type, track, param, value} o None (declina). Es la única vía para ejecutar una receta."""
    ok, _w = valid_spec(spec)
    if not ok:
        return None
    tpl, slots = template_of(text, tracks)
    if tpl != spec["template"]:
        return None
    if spec["type"] == "set_tempo":
        if len(slots["nums"]) != 1 or not TEMPO[0] <= slots["nums"][0] <= TEMPO[1]:
            return None
        return {"type": "set_tempo", "bpm": int(slots["nums"][0]) if slots["nums"][0] == int(slots["nums"][0]) else slots["nums"][0]}
    if not slots["track"]:
        return None
    if spec["value_from"] == "num":
        if len(slots["nums"]) != 1:
            return None
        v = slots["nums"][0]
    else:
        v = float(spec["const"])
    lo, hi = PARAMS[spec["param"]]
    if not lo <= v <= hi:
        return None   # fuera de rango: declina, no recorta
    return {"type": "set_param", "track": slots["track"], "param": spec["param"], "value": v}


def _same(a, b):
    if not a or not b or a.get("type") != b.get("type"):
        return False
    if a["type"] == "set_tempo":
        return abs(float(a["bpm"]) - float(b["bpm"])) < 1e-6
    return a["track"] == b["track"] and a["param"] == b["param"] and abs(float(a["value"]) - float(b["value"])) < 1e-6


def reply_for(recipe_id, action, session, lang="es"):
    """Respuesta sin IA con los mismos «cambios» que daría Maestro. None si hay candado o el código no se puede tocar."""
    L = _L(lang)
    tag = {"autotune": {"kind": "recipe", "id": recipe_id, "label_en": "learned recipe", "label_es": "receta aprendida"}}
    if action["type"] == "set_tempo":
        if (session or {}).get("bpm_lock"):
            return None
        bpm = action["bpm"]
        return ({"mensaje": L(f"Tempo a {_fmtv(bpm)} BPM.", f"Tempo set to {_fmtv(bpm)} BPM."), "cambios": {"bpm": bpm, "pistas": [], "eliminar": []}, **tag}, 1.0, 1, f"recipe:{recipe_id}")
    tr = next((x for x in (session or {}).get("tracks") or [] if isinstance(x, dict) and str(x.get("id")) == action["track"]), None)
    if not tr or _locked(tr) or not str(tr.get("code") or "").strip():
        return None
    code = set_param_code(str(tr["code"]), action["param"], action["value"])
    if code is None or code == tr["code"]:
        return None
    name = str(tr.get("name") or tr["id"])
    return ({"mensaje": L(f"Pongo {action['param']} de «{name}» a {_fmtv(action['value'])}. Puedes deshacerlo.", f"Setting {action['param']} of “{name}” to {_fmtv(action['value'])}. You can undo it."),
             "cambios": {"pistas": [{"id": str(tr["id"]), "nombre": name, "tipo": str(tr.get("kind") or ""), "codigo": code}], "eliminar": []}, **tag}, 1.0, 1, f"recipe:{recipe_id}")


# ---------------------------------------------------------------- almacén
class Learn:
    def __init__(self, store, app_version=""):
        self.store, self.app_version = store, app_version
        self.now = time.time   # reloj inyectable (pruebas)
        self.lock = store.lock
        self.db = store.db
        self.db.executescript(SCHEMA)
        self.db.commit()
        self._active = None   # caché {plantilla: [(id, spec)]} de las recetas activas
        self.last_served = {}   # {"recipe": (request_id, recipe_id, ts), "cache": (...)} para demoler con una queja
        self.enabled_recipes, self.enabled_cache = True, True

    # ----- captura (al terminar una respuesta; barata)
    def observe(self, request_id, text, session, reply, lang="es", role=None, remote=True, engine="claude", ts=None):
        try:
            tracks = [{"id": x.get("id"), "name": x.get("name"), "kind": x.get("kind")} for x in (session or {}).get("tracks") or [] if isinstance(x, dict)][:24]
            tpl, slots = template_of(text, tracks)
            ch = (reply or {}).get("cambios") or {}
            has = bool(isinstance(ch, dict) and (ch.get("pistas") or ch.get("eliminar") or ch.get("bpm")))
            ans = {"mensaje": aiexport.scrub(str((reply or {}).get("mensaje") or ""))[:600], "cambios": [{"id": p.get("id"), "codigo": aiexport.scrub(str(p.get("codigo") or ""))[:600]}
                                                                                                         for p in (ch.get("pistas") if isinstance(ch, dict) else None) or [] if isinstance(p, dict)][:3]}
            q = bool(_QUESTION.match(volume._norm(text).strip()) or str(text).strip().endswith("?"))
            with self.lock, self.db:
                self.db.execute("INSERT OR REPLACE INTO observations(request_id,ts,role,lang,text,template,nums,track,action_json,tracks_json,remote,engine,answer_json,app_version,feedback,question,has_changes) "
                                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,'[]',?,?)",
                                (str(request_id), ts or self.now(), role, str(lang or "es")[:2], str(text)[:300], tpl, json.dumps(slots["nums"]),
                                 slots["track"], json.dumps(derive_action(session, reply)), json.dumps(tracks), 1 if remote else 0, engine,
                                 json.dumps({**ans, "full": json.dumps(reply, ensure_ascii=False)[:6000]} if q and not has else ans, ensure_ascii=False), self.app_version, 1 if q else 0, 1 if has else 0))
            return True
        except Exception as e:  # noqa: BLE001  nunca rompe el chat
            print(f"[autotune] observe: {e}")
            return False

    def signal(self, request_id, kind):
        """Señal explícita sobre una respuesta (accept · undo · complaint). Demuele la receta o invalida la caché que la sirvió si es mala."""
        known = False
        with self.lock:
            r = self.db.execute("SELECT feedback FROM observations WHERE request_id=?", (str(request_id),)).fetchone()
            if r:
                known = True
                with self.db:
                    self.db.execute("UPDATE observations SET feedback=? WHERE request_id=?", (json.dumps(json.loads(r[0] or "[]") + [kind]), str(request_id)))
        if kind in ("undo", "complaint"):
            for k, (rid, ident, _ts) in list(self.last_served.items()):
                if rid == str(request_id):
                    (self.demote_recipe if k == "recipe" else self.invalidate_cache)(ident, kind)
                    known = True
        return known

    def on_complaint(self, minutes=30):
        """Una queja en el chat: cuenta contra lo último que sirvió una receta o la caché (y contra la última observación)."""
        now, hit = self.now(), []
        for k, (rid, ident, ts) in list(self.last_served.items()):
            if now - ts <= minutes * 60:
                self.signal(rid, "complaint")
                hit.append(k)
        with self.lock:
            r = self.db.execute("SELECT request_id FROM observations WHERE ts>? AND engine='claude' ORDER BY ts DESC LIMIT 1", (now - minutes * 60,)).fetchone()
        if r:
            self.signal(r[0], "complaint")
        return hit

    def feedback_of(self, request_id, agents=None):
        with self.lock:
            r = self.db.execute("SELECT feedback FROM observations WHERE request_id=?", (str(request_id),)).fetchone()
        fb = json.loads(r[0] or "[]") if r else []
        if agents is not None:
            with agents.lock:
                fb += [x[0] for x in agents.db.execute("SELECT f.kind FROM feedback f JOIN events e ON e.id=f.event_id WHERE e.request_id=?", (str(request_id),))]
        return fb

    # ----- lectura de observaciones
    def _obs(self, where="", args=(), agents=None):
        with self.lock:
            rows = self.db.execute("SELECT request_id,ts,role,lang,text,template,nums,track,action_json,tracks_json,remote,engine,answer_json,app_version,feedback,question,has_changes "
                                   "FROM observations " + where, args).fetchall()
        fb_agents = {}
        if agents is not None and rows:
            with agents.lock:
                for rid, k in agents.db.execute("SELECT e.request_id,f.kind FROM feedback f JOIN events e ON e.id=f.event_id WHERE e.ts>=?", (min(r[1] for r in rows) - 5,)):
                    fb_agents.setdefault(rid, []).append(k)
        keys = "request_id ts role lang text template nums track action tracks remote engine answer app feedback question has_changes".split()
        out = []
        for r in rows:
            d = dict(zip(keys, r))
            for k in ("nums", "action", "tracks", "answer", "feedback"):
                try:
                    d[k] = json.loads(d[k] or "null")
                except ValueError:
                    d[k] = None
            d["feedback"] = (d["feedback"] or []) + fb_agents.get(d["request_id"], [])
            out.append(d)
        return out

    @staticmethod
    def is_bad(o):
        return any(k in ("undo", "complaint", "rating1", "rating2") for k in o["feedback"])

    def is_accepted(self, o, now=None):
        if self.is_bad(o):
            return False
        if any(k in ("accept", "praise", "rating4", "rating5") for k in o["feedback"]):
            return True
        return (now or self.now()) - o["ts"] >= IMPLICIT_ACCEPT_MIN * 60 and bool(o["has_changes"] or o["question"])

    # ----- recetas
    def active_recipes(self):
        if self._active is None:
            with self.lock:
                rows = self.db.execute("SELECT id,template,spec_json,role,status,hits FROM recipes WHERE status='active'").fetchall()
            act = {}
            for rid, tpl, sj, role, st, _h in rows:
                act.setdefault(tpl, []).append((rid, json.loads(sj)))
            self._active = act
        return self._active

    def recipes(self, status=None):
        q, a = "SELECT id,ts,template,spec_json,role,status,backtest_json,hits,change_id,demoted_ts,approved_ts FROM recipes", []
        if status:
            q += " WHERE status=?"
            a.append(status)
        with self.lock:
            rows = self.db.execute(q + " ORDER BY ts DESC", a).fetchall()
        keys = "id ts template spec role status backtest hits change_id demoted_ts approved_ts".split()
        out = []
        for r in rows:
            d = dict(zip(keys, r))
            d["spec"], d["backtest"] = json.loads(d["spec"]), json.loads(d["backtest"] or "null")
            out.append(d)
        return out

    def set_recipe_status(self, rid, status):
        with self.lock, self.db:
            self.db.execute("UPDATE recipes SET status=?, approved_ts=CASE WHEN ?='active' THEN ? ELSE approved_ts END, demoted_ts=CASE WHEN ?='demoted' THEN ? ELSE demoted_ts END WHERE id=?",
                            (status, status, self.now(), status, self.now(), rid))
        self._active = None

    def demote_recipe(self, rid, reason="complaint"):
        self.set_recipe_status(rid, "demoted")
        with self.lock:
            r = self.db.execute("SELECT change_id FROM recipes WHERE id=?", (rid,)).fetchone()
        if r and r[0]:
            ch = self.store.get(r[0])
            if ch and ch["status"] in ("applied", "observing", "kept"):
                self.store.set_status(r[0], "proposed", f"demoted: {reason}", notified_ts=None, verdict_notified=0)
        return True

    def serve_recipe(self, text, session, lang="es"):
        """Gancho de router.exact_command: la respuesta de una receta activa o None. Nada de IA, nada de E/S salvo el contador."""
        if not self.enabled_recipes:
            return None
        act = self.active_recipes()
        if not act:
            return None
        tracks = [x for x in (session or {}).get("tracks") or [] if isinstance(x, dict)]
        tpl, _s = template_of(text, tracks)
        for rid, spec in act.get(tpl or "", []):
            action = resolve(spec, text, tracks)
            r = reply_for(rid, action, session, lang) if action else None
            if r:
                with self.lock, self.db:
                    self.db.execute("UPDATE recipes SET hits=hits+1 WHERE id=?", (rid,))
                return r
        return None

    def backtest(self, spec, agents=None, since_ts=0):
        """Repite todas las observaciones con esa plantilla: aciertos sobre las aceptadas y coincidencias con deshacer/queja."""
        obs = [o for o in self._obs("WHERE template=? AND ts>?", (spec["template"], since_ts), agents)]
        acc = [o for o in obs if o["remote"] and self.is_accepted(o)]
        ok = 0
        for o in acc:
            if _same(resolve(spec, o["text"], o["tracks"] or []), o["action"]):
                ok += 1
        bad_matches = [o["request_id"] for o in obs if self.is_bad(o) and resolve(spec, o["text"], o["tracks"] or [])]
        return {"matched": len(obs), "accepted": len(acc), "ok": ok, "rate": round(ok / len(acc), 3) if acc else 0.0, "bad_matches": len(bad_matches)}

    def mine_recipes(self, agents=None, k=5, min_rate=0.9):
        """Candidatos a receta (sin guardar): plantilla + acción consistente en >= k respuestas remotas aceptadas, con prueba retrospectiva."""
        with self.lock:
            skip = {r[0]: r[1] for r in self.db.execute("SELECT template, COALESCE(demoted_ts,0) FROM recipes WHERE status IN ('active','proposed','demoted')")}
        obs = [o for o in self._obs("WHERE remote=1 AND template IS NOT NULL", (), agents) if self.is_accepted(o) and o["action"]["type"] in ("set_param", "set_tempo")]
        groups = {}
        for o in obs:
            a = o["action"]
            nums = o["nums"] or []
            if a["type"] == "set_tempo":
                if len(nums) != 1 or abs(nums[0] - a["bpm"]) > 1e-6:
                    continue
                sig = ("set_tempo", None, "num", None)
            else:
                if "{track}" not in o["template"] or o["track"] != a["track"]:
                    continue
                num = len(nums) == 1 and abs(nums[0] - a["value"]) < 1e-6
                sig = ("set_param", a["param"], "num", None) if num else ("set_param", a["param"], "const", a["value"])
            groups.setdefault((o["template"], sig), []).append(o)
        out = []
        for (tpl, sig), os_ in sorted(groups.items(), key=lambda kv: -len(kv[1])):
            if tpl in skip and all(o["ts"] <= skip[tpl] for o in os_):
                continue
            if tpl in skip and skip[tpl] == 0:
                continue
            if len([o for o in os_ if o["ts"] > skip.get(tpl, 0)]) < k:
                continue
            spec = {"template": tpl, "type": sig[0], "value_from": sig[2], **({"param": sig[1]} if sig[1] else {}), **({"const": sig[3]} if sig[3] is not None else {})}
            ok, _w = valid_spec(spec)
            if not ok:
                continue
            bt = self.backtest(spec, agents, skip.get(tpl, 0))
            if bt["accepted"] < k or bt["rate"] < min_rate or bt["bad_matches"]:
                continue
            out.append({"spec": spec, "backtest": bt, "role": PARAM_ROLE.get(sig[1]), "example": os_[-1]["text"], "count": len(os_)})
        return out

    def add_recipe(self, spec, backtest, role=None, change_id=None):
        import uuid
        rid = uuid.uuid4().hex[:8]
        with self.lock, self.db:
            self.db.execute("INSERT INTO recipes(id,ts,template,spec_json,role,status,backtest_json,change_id) VALUES(?,?,?,?,?,?,?,?)",
                            (rid, self.now(), spec["template"], json.dumps(spec, sort_keys=True), role, "proposed", json.dumps(backtest), change_id))
        return rid

    def link_change(self, rid, cid):
        with self.lock, self.db:
            self.db.execute("UPDATE recipes SET change_id=? WHERE id=?", (cid, rid))

    def rule_suggestions(self, agents=None, k=5, limit=10):
        """Órdenes exactas frecuentes que aún contesta la IA y no son receta: sugerencias para quien programa (nunca se construyen solas)."""
        cnt = {}
        for o in self._obs("WHERE remote=1 AND template IS NOT NULL AND has_changes=1", (), agents):
            if self.is_accepted(o):
                c = cnt.setdefault(o["template"], {"template": o["template"], "count": 0, "example": o["text"]})
                c["count"] += 1
        have = set(self.active_recipes()) | {r["template"] for r in self.recipes()}
        return sorted([c for c in cnt.values() if c["count"] >= k and c["template"] not in have], key=lambda c: -c["count"])[:limit]

    # ----- ejemplos para el modelo local
    def refresh_fewshot(self, agents=None, cap=6, keep=20):
        n = 0
        for o in self._obs("WHERE remote=1 AND role IS NOT NULL AND has_changes=1 ORDER BY ts DESC LIMIT 400", (), agents):
            if not self.is_accepted(o):
                continue
            fid = hashlib.sha1(f"{o['role']}|{o['request_id']}".encode(), usedforsecurity=False).hexdigest()[:10]
            with self.lock, self.db:
                c = self.db.execute("INSERT OR IGNORE INTO fewshot VALUES(?,?,?,?,?,?,?)", (fid, o["role"], o["ts"], aiexport.scrub(o["text"])[:160],
                                                                                          json.dumps(o["answer"], ensure_ascii=False)[:900], o["request_id"], o["app"]))
                n += c.rowcount
        with self.lock, self.db:
            for (role,) in self.db.execute("SELECT DISTINCT role FROM fewshot").fetchall():
                self.db.execute("DELETE FROM fewshot WHERE role=? AND id NOT IN (SELECT id FROM fewshot WHERE role=? ORDER BY ts DESC LIMIT ?)", (role, role, keep))
        return n

    def examples(self, role, k=3):
        with self.lock:
            rows = self.db.execute("SELECT user_text,answer FROM fewshot WHERE role=? ORDER BY ts DESC LIMIT ?", (role, int(k))).fetchall()
        return [{"user": r[0], "answer": r[1]} for r in rows]

    def few_shot_block(self, role, k=3):
        ex = self.examples(role, k)
        return "" if not ex else "Ejemplos aceptados / Accepted examples:\n" + "\n".join(f"- {e['user']} => {e['answer'][:300]}" for e in ex)

    # ----- caché de respuestas de enseñanza
    @staticmethod
    def qkey(text, lang):
        q = " ".join(re.findall(r"[a-z0-9]+", volume._norm(text)))
        return hashlib.sha1(f"{str(lang or 'es')[:2]}|{q}".encode(), usedforsecurity=False).hexdigest()[:16], q

    def refresh_cache(self, agents=None, limit=200):
        n = 0
        for o in self._obs("WHERE remote=1 AND question=1 AND has_changes=0 ORDER BY ts DESC LIMIT 400", (), agents):
            if not self.is_accepted(o) or _CTX.search(o["text"]) or o["track"] or not (o["answer"] or {}).get("full"):
                continue
            h, q = self.qkey(o["text"], o["lang"])
            if len(q.split()) < 2:
                continue
            with self.lock, self.db:
                c = self.db.execute("INSERT OR IGNORE INTO answer_cache(qhash,ts,question,lang,answer_json,app_version) VALUES(?,?,?,?,?,?)",
                                    (h, o["ts"], q, o["lang"], o["answer"]["full"], o["app"]))
                n += c.rowcount
        with self.lock, self.db:
            self.db.execute("DELETE FROM answer_cache WHERE qhash NOT IN (SELECT qhash FROM answer_cache ORDER BY ts DESC LIMIT ?)", (int(limit),))
        return n

    def serve_cache(self, text, session, lang="es"):
        if not self.enabled_cache or not _QUESTION.match(volume._norm(text).strip()) and not str(text).strip().endswith("?"):
            return None
        h, _q = self.qkey(text, lang)
        with self.lock:
            r = self.db.execute("SELECT answer_json,app_version,valid FROM answer_cache WHERE qhash=?", (h,)).fetchone()
        if not r or not r[2]:
            return None
        if r[1] != self.app_version:
            self.invalidate_cache(h, "app version changed")
            return None
        try:
            reply = json.loads(r[0])
        except ValueError:
            return None
        if not isinstance(reply, dict) or not reply.get("mensaje"):
            return None
        reply = {k: v for k, v in reply.items() if k not in ("trace", "monitor", "skills", "agente", "eventos", "memoria_nueva", "cambios")}
        reply["autotune"] = {"kind": "cache", "id": h, "label_en": "from cache", "label_es": "desde la caché"}
        with self.lock, self.db:
            self.db.execute("UPDATE answer_cache SET hits=hits+1 WHERE qhash=?", (h,))
        return (reply, 1.0, 1, "answer-cache")

    def invalidate_cache(self, qhash=None, reason="complaint"):
        with self.lock, self.db:
            if qhash:
                self.db.execute("UPDATE answer_cache SET valid=0, invalid_reason=? WHERE qhash=?", (reason, qhash))
            else:
                self.db.execute("UPDATE answer_cache SET valid=0, invalid_reason=? WHERE valid=1", (reason,))

    def cache_stats(self):
        with self.lock:
            r = self.db.execute("SELECT COUNT(*), SUM(valid), SUM(hits) FROM answer_cache").fetchone()
        return {"entries": r[0] or 0, "valid": int(r[1] or 0), "hits": int(r[2] or 0)}

    def prune(self, days=OBS_KEEP_DAYS):
        with self.lock, self.db:
            return self.db.execute("DELETE FROM observations WHERE ts<?", (self.now() - days * 86400,)).rowcount

    def note_served(self, kind, request_id, ident):
        self.last_served[kind] = (str(request_id), ident, self.now())
