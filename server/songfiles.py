"""Tus canciones también en archivo (0.25): <datos>/songs/<nombre>/ con el mismo formato que en GitHub
(song.tidal, song.json, song.musicxml, README.md).

El navegador sigue siendo donde editas. Cada vez que guardas, la copia de solo lectura que ya se mandaba al
servidor (índice de canciones) escribe además estos archivos. Si el navegador pierde «Mis proyectos» (otro puerto,
perfil nuevo, reinstalación), la app las recupera desde aquí.
"""
import json
import os
import re
import shutil
import unicodedata
import xml.etree.ElementTree as ET

import github
import pathsafe
import paths
import score as scoremod

MAX_SONGS = 2000
_root = None          # carpeta elegida por ti (0.34.7); None = <datos>/songs
FORBIDDEN = ("/", "/etc", "/usr", "/bin", "/sbin", "/var", "/System", "/Library", "/proc", "/sys", "/dev", "/boot")


def root():
    """Carpeta donde viven las canciones en archivo."""
    return _root or paths.SONGS


def configure(cfg):
    """Lee «songs.dir» de la configuración (vacío = la de siempre)."""
    global _root
    d = str(((cfg or {}).get("songs") or {}).get("dir") or "").strip()
    _root = os.path.abspath(os.path.expanduser(d)) if d else None


def check_dir(value):
    """Valida la carpeta que eliges: absoluta, no de sistema, y que se pueda escribir. Devuelve la ruta limpia."""
    d = os.path.abspath(os.path.expanduser(str(value or "").strip()))
    if not str(value or "").strip():
        return ""
    if "\0" in d or any(d == f or d.rstrip(os.sep) == f for f in FORBIDDEN):
        raise ValueError("Carpeta no permitida|Folder not allowed")
    if os.path.exists(d) and not os.path.isdir(d):
        raise ValueError("Esa ruta es un archivo, no una carpeta|That path is a file, not a folder")
    try:
        os.makedirs(d, exist_ok=True)
        probe = os.path.join(d, ".tidal-studio-write-test")
        with open(probe, "w") as f:
            f.write("ok")
        os.remove(probe)
    except OSError as e:
        raise ValueError(f"No puedo escribir en esa carpeta: {e.strerror or e}|Cannot write to that folder: {e.strerror or e}")
    return d


def status():
    r = root()
    n = 0
    try:
        n = sum(1 for d in os.listdir(r) if os.path.isfile(os.path.join(r, d, "song.json")))
    except OSError:
        pass
    writable = os.path.isdir(r) and os.access(r, os.W_OK)
    return {"dir": r, "custom": bool(_root), "default": paths.SONGS, "songs": n, "writable": writable or not os.path.exists(r)}


def relocate(new_dir, move=True):
    """Cambia la carpeta de canciones. Con move=True las canciones que ya hay pasan a la carpeta nueva
    (sin pisar nada: si una carpeta ya existe allí, se queda donde estaba y se avisa)."""
    global _root
    old = root()
    d = check_dir(new_dir) if new_dir else ""
    target = d or paths.SONGS
    moved, skipped = [], []
    if move and os.path.realpath(old) != os.path.realpath(target) and os.path.isdir(old):
        os.makedirs(target, exist_ok=True)
        for name in sorted(os.listdir(old)):
            src = os.path.join(old, name)
            if not os.path.isfile(os.path.join(src, "song.json")):
                continue
            dst = os.path.join(target, name)
            if os.path.exists(dst):
                skipped.append(name)
                continue
            shutil.move(src, dst)
            moved.append(name)
    _root = d or None
    return {**status(), "moved": moved, "skipped": skipped}


def slug(name):
    s = unicodedata.normalize("NFKD", str(name or "")).encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()[:60]
    return s or "cancion"


def _read_json(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def _index():
    """{projectId: carpeta} de lo que hay en disco."""
    out = {}
    if os.path.isdir(root()):
        for d in os.listdir(root()):
            meta = _read_json(os.path.join(root(), d, "song.json"))
            if isinstance(meta, dict) and meta.get("projectId"):
                out[str(meta["projectId"])] = d
    return out


def _folder_for(pid, name):
    idx = _index()
    if pid in idx:
        return idx[pid]
    base = slug(name)
    d, n = base, 1
    while os.path.exists(os.path.join(root(), d)):
        n += 1
        d = f"{base}-{n}"
    return d


def write(song):
    """Escribe (o actualiza) los archivos de una canción a partir de lo que manda el navegador al guardar.
    Si cambia el nombre, la carpeta se renombra. Devuelve la carpeta."""
    pid = str(song.get("id") or song.get("projectId") or "").strip()[:80]
    if not pid or not (song.get("tracks") or []):
        return None
    project = {"name": song.get("name") or "", "bpm": song.get("bpm"), "style": song.get("style") or "",
               "tracks": song.get("tracks") or [], "projectId": pid, "extra": song.get("extra") or "",
               "score": song.get("score")}
    files = github.song_files(project)
    old = _index().get(pid)
    want = slug(project["name"] or "cancion")
    folder = old or _folder_for(pid, want)
    if old and not (old == want or old.startswith(want + "-")) and project["name"]:
        new = _folder_for("", want)
        try:
            os.rename(pathsafe.join(root(), old), pathsafe.join(root(), new))
            folder = new
        except OSError:
            pass
    d = pathsafe.join(root(), folder)
    os.makedirs(d, exist_ok=True)
    for fname, text in files.items():
        tmp = os.path.join(d, fname + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, os.path.join(d, fname))
    if "song.musicxml" not in files:
        try:
            os.remove(os.path.join(d, "song.musicxml"))
        except OSError:
            pass
    return folder


def forget(pid):
    """Borras un proyecto en «Mis proyectos»: se borran sus archivos (las copias de seguridad lo conservan)."""
    folder = _index().get(str(pid or ""))
    if folder:
        shutil.rmtree(pathsafe.join(root(), folder), ignore_errors=True)
    return folder


def list_local():
    out = []
    for pid, folder in list(_index().items())[:MAX_SONGS]:
        d = os.path.join(root(), folder)
        meta = _read_json(os.path.join(d, "song.json")) or {}
        try:
            mtime = os.path.getmtime(os.path.join(d, "song.json"))
        except OSError:
            mtime = 0
        out.append({"slug": folder, "projectId": pid, "name": meta.get("name") or folder, "bpm": meta.get("bpm"),
                    "tracks": len(meta.get("tracks") or []), "updated": int(mtime * 1000),
                    "score": os.path.isfile(os.path.join(d, "song.musicxml"))})
    out.sort(key=lambda x: -x["updated"])
    return out


def load(folder):
    """Lo mismo que devuelve github.load_song, pero desde tu disco."""
    if not re.match(r"^[a-z0-9][a-z0-9-]{0,70}$", str(folder or "")):
        raise ValueError("canción desconocida")
    d = pathsafe.join(root(), folder)
    data = _read_json(os.path.join(d, "song.json"))
    if not isinstance(data, dict):
        raise ValueError("canción desconocida")
    xp = os.path.join(d, "song.musicxml")
    if os.path.isfile(xp):
        try:
            with open(xp, encoding="utf-8", errors="replace") as f:
                data["score"] = scoremod.to_json(scoremod.from_musicxml(f.read()))
        except (ValueError, ET.ParseError):
            data["score_error"] = "song.musicxml"
    data["local"] = {"slug": folder}
    return data


def rename(pid, new_name):
    """0.34.7: cambia el nombre (y la carpeta) de una canción en disco aunque ya esté en GitHub. Devuelve la carpeta nueva.
    Nunca pisa otra canción: si la carpeta ya existe, añade -2, -3…"""
    old = _index().get(str(pid or ""))
    if not old:
        raise ValueError("canción desconocida|unknown song")
    want = slug(new_name)
    if old == want:
        return old
    new = _folder_for("", want)
    src, dst = pathsafe.join(root(), old), pathsafe.join(root(), new)
    os.rename(src, dst)
    meta = _read_json(os.path.join(dst, "song.json")) or {}
    meta["name"] = str(new_name)[:200]
    tmp = os.path.join(dst, "song.json.tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
    os.replace(tmp, os.path.join(dst, "song.json"))
    return new
