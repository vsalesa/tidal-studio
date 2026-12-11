"""Capa de compatibilidad (0.38): versión de formato, migraciones al abrir y guardia «el sonido no cambia».

Cada canción y cada mensaje del chat llevan `v` (formato). Sin `v` = formato 0.37 (v0). CURRENT es el formato que
escribe esta versión. Las migraciones son funciones puras, una por versión de formato, encadenadas v0 -> v1 -> …:
    SONG_STEPS[n](song)  -> song nueva (formato n+1)
    MSG_STEPS[n](msg)    -> mensaje nuevo (formato n+1)
Para añadir un formato (0.39: masks -> arreglo) basta subir CURRENT, escribir los dos pasos y su fixture.

Reglas (docs del plan 6b): se migra AL ABRIR, con copia antes (<canción>.v0.37.bak.json); si algo falla la canción se
abre sin tocar y con aviso; si el sonido cambiaría, esa pista conserva su código viejo; una canción de una versión
más nueva se abre ignorando (y conservando) lo que no conoce, con aviso.
El chat guardado sigue siendo el JSON de Maestro (controles, tarjeta, variantes…): nunca A2UI ni HTML.
"""
import copy
import json
import os
import re

import pathsafe

CURRENT = 1
CURRENT_NAME = "0.38"
LEGACY_NAME = "0.37"
BACKUP_SUFFIX = ".v0.37.bak.json"


# ---------------------------------------------------------------- pasos (puros)
def _song_0_to_1(song):
    """0.37 -> 0.38: solo sella la versión. Nada que cambie el sonido."""
    out = dict(song)
    out["v"] = 1
    return out


def _msg_0_to_1(msg):
    out = dict(msg)
    out["v"] = 1
    return out


SONG_STEPS = {0: _song_0_to_1}
MSG_STEPS = {0: _msg_0_to_1}


def version_of(obj):
    """Formato de una canción o mensaje; sin `v` (o ilegible) = 0."""
    v = obj.get("v") if isinstance(obj, dict) else None
    return v if isinstance(v, int) and not isinstance(v, bool) and v >= 0 else 0


def _chain(obj, steps):
    """Aplica los pasos que faltan. Devuelve (nuevo, pasos_aplicados). Lanza si falta un paso."""
    n = 0
    while version_of(obj) < CURRENT:
        step = steps.get(version_of(obj))
        if not step:
            raise ValueError(f"sin migración desde v{version_of(obj)}")
        nxt = step(obj)
        if version_of(nxt) <= version_of(obj):
            raise ValueError("la migración no sube la versión")
        obj, n = nxt, n + 1
    return obj, n


def migrate_song(song):
    """Canción (sin chat) -> (nueva, pasos). No modifica la de entrada."""
    return _chain(copy.deepcopy(song), SONG_STEPS)


def migrate_message(msg):
    return _chain(copy.deepcopy(msg), MSG_STEPS)


# ---------------------------------------------------------------- «el sonido no cambia»
def same_sound(old_code, new_code, query_arc=None):
    """(ok, motivo). Código idéntico pasa. Si difiere, compara los eventos con query_arc(code) -> lista;
    sin query_arc (o si falla) no se acepta el cambio."""
    if (old_code or "") == (new_code or ""):
        return True, "identical"
    if query_arc is None:
        return False, "no-queryarc"
    try:
        a, b = query_arc(old_code or ""), query_arc(new_code or "")
    except Exception:  # noqa: BLE001 — sin motor o código roto: no se acepta
        return False, "queryarc-failed"
    if a is None or b is None:
        return False, "no-queryarc"
    return (list(a) == list(b), "events" if list(a) == list(b) else "events-differ")


def guard_tracks(old_tracks, new_tracks, query_arc=None):
    """Pista a pista: si el código nuevo no suena igual, vuelve el viejo. Devuelve (pistas, rechazadas, cambiadas)."""
    old = {t.get("id"): t for t in old_tracks if isinstance(t, dict)}
    out, rejected, changed = [], [], []
    for t in new_tracks:
        o = old.get(t.get("id")) if isinstance(t, dict) else None
        if o is not None and (o.get("code") or "") != (t.get("code") or ""):
            ok, _ = same_sound(o.get("code"), t.get("code"), query_arc)
            if ok:
                changed.append(t.get("id"))
            else:
                t = {**t, "code": o.get("code")}
                rejected.append(t.get("id"))
        out.append(t)
    return out, rejected, changed


def query_arc_from(timeline, cycles=8):
    """Adapta server/timeline.TimelineQuery a query_arc(code) -> eventos, o None si no hay Tidal."""
    def q(code):
        r = timeline.query([{"id": "m", "code": code}], 0, cycles)
        if not r.get("available"):
            return None
        t = (r.get("tracks") or {}).get("m") or {}
        return json.dumps(t.get("events"), sort_keys=True) if t.get("ok") else None
    return q


# ---------------------------------------------------------------- proyecto entero (canción + chat)
def _report(frm):
    return {"from": frm, "to": CURRENT, "toName": CURRENT_NAME, "migrated": False, "newer": False, "failed": False,
            "tracks": 0, "messages": 0, "rejected": [], "warnings": [], "backup": None}


def migrate_project(project, query_arc=None):
    """{canción + «chat»} -> (proyecto nuevo, informe). Nunca lanza: si algo falla, devuelve el original y failed=True.
    Una canción más nueva se devuelve tal cual (campos desconocidos incluidos) con newer=True."""
    frm = version_of(project)
    rep = _report(frm)
    if not isinstance(project, dict):
        rep["failed"] = True
        return project, rep
    if frm > CURRENT:
        rep["newer"] = True
        rep["warnings"].append("newer-version")
        return project, rep
    try:
        chat = project.get("chat")
        body = {k: v for k, v in project.items() if k != "chat"}
        song, n = migrate_song(body)
        msgs, mn = None, 0
        if isinstance(chat, list):
            msgs = []
            for m in chat:
                if isinstance(m, dict) and version_of(m) < CURRENT:
                    m2, k = migrate_message(m)
                    mn += 1 if k else 0
                    msgs.append(m2)
                else:
                    msgs.append(m)  # ya en formato actual, o más nuevo: intacto
        if isinstance(song.get("tracks"), list):
            tracks, rej, _ = guard_tracks(body.get("tracks") or [], song["tracks"], query_arc)
            song["tracks"] = tracks
            rep["rejected"] = rej
            rep["tracks"] = len(tracks)
        if msgs is not None:
            song["chat"] = msgs
        rep["messages"] = mn
        rep["migrated"] = bool(n or mn)
        return song, rep
    except Exception as e:  # noqa: BLE001 — la canción se abre sin tocar
        rep["failed"] = True
        rep["warnings"].append("failed: " + str(e)[:120])
        return project, rep


# ---------------------------------------------------------------- copia + escritura
def backup_path(path):
    """song.json -> song.v0.37.bak.json (junto a él)."""
    base = re.sub(r"\.json$", "", path)
    return base + BACKUP_SUFFIX


def _checked(path):
    """Ruta de un song.json (o su copia) resuelta y comprobada: el nombre es solo un archivo dentro de su carpeta."""
    real = os.path.realpath(str(path))
    name = os.path.basename(real)
    if "\0" in str(path) or not re.match(r"^[A-Za-z0-9_.-]+\.json$", name):
        raise ValueError("Ruta no permitida|Path not allowed")
    return pathsafe.join(os.path.dirname(real), name)


def _atomic_write(path, data):
    path = _checked(path)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def migrate_file(path, query_arc=None):
    """Abre una canción en disco (song.json): si es del formato viejo, copia primero y la reescribe migrada.
    Devuelve (datos, informe). Si algo falla (copia incluida) no escribe nada y devuelve los datos tal cual."""
    try:
        path = _checked(path)
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        rep = _report(0)
        rep["failed"] = True
        rep["warnings"].append("unreadable: " + str(e)[:80])
        return None, rep
    new, rep = migrate_project(data, query_arc)
    if rep["failed"] or rep["newer"] or not rep["migrated"]:
        return data, rep
    bak = backup_path(path)
    try:
        bak = _checked(bak)
        if not os.path.exists(bak):  # la copia original nunca se pisa
            import shutil
            shutil.copy2(_checked(path), bak)
        _atomic_write(path, new)
    except (OSError, ValueError) as e:
        rep["failed"], rep["migrated"] = True, False
        rep["warnings"].append("write: " + str(e)[:80])
        return data, rep
    rep["backup"] = bak
    return new, rep


def undo_file(path):
    """Devuelve la canción a la copia v0.37 (la copia se conserva). Devuelve los datos restaurados o None."""
    bak = backup_path(path)
    try:
        with open(_checked(bak), encoding="utf-8") as f:
            data = json.load(f)
        _atomic_write(path, data)
        return data
    except (OSError, ValueError):
        return None


# Proyectos del navegador (con chat): la copia va a una carpeta aparte y se pide/deshace por id.
def _safe_id(pid):
    s = re.sub(r"[^A-Za-z0-9_-]+", "", str(pid or ""))[:80]
    return s or None


def migrate_browser_project(project, folder, query_arc=None):
    """Como migrate_file, pero para el proyecto que manda el navegador. La copia (con chat) queda en
    <folder>/<id>.v0.37.bak.json. Devuelve (proyecto, informe)."""
    new, rep = migrate_project(project, query_arc)
    if rep["failed"] or rep["newer"] or not rep["migrated"]:
        return project, rep
    pid = _safe_id(project.get("projectId") or project.get("id"))
    if not pid:
        rep["warnings"].append("no-id")
        return project, rep
    try:
        os.makedirs(folder, exist_ok=True)
        bak = pathsafe.join(folder, pid + BACKUP_SUFFIX)
        if not os.path.exists(bak):
            _atomic_write(bak, project)
    except (OSError, ValueError) as e:
        rep["failed"], rep["migrated"] = True, False
        rep["warnings"].append("backup: " + str(e)[:80])
        return project, rep
    rep["backup"] = bak
    return new, rep


def browser_backup(pid, folder):
    p = _safe_id(pid)
    if not p:
        return None
    try:
        with open(pathsafe.join(folder, p + BACKUP_SUFFIX), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def migrate_remote(data, slug, folder, query_arc=None):
    """Canción bajada de GitHub (o del repositorio privado de datos): se migra en memoria y la copia queda en
    <folder>/<id>.v0.37.bak.json. El remoto no se toca (la próxima vez que guardes ya va en el formato nuevo).
    Devuelve (datos, informe); el informe lleva «backupId» para el Deshacer."""
    if not isinstance(data, dict):
        return data, _report(0)
    pid = data.get("projectId") or data.get("id")
    probe = data if pid else {**data, "projectId": "gh-" + str(slug)}
    new, rep = migrate_browser_project(probe, folder, query_arc)
    if rep.get("backup"):
        rep["backupId"] = _safe_id(probe.get("projectId") or probe.get("id"))
    if new is probe and probe is not data:
        new = data
    elif probe is not data and isinstance(new, dict):
        new = {k: v for k, v in new.items() if k != "projectId" or pid}
    return new, rep
