"""Instalación y recomendación del modelo local (0.33): la propia app detecta el equipo, descarga el motor
(llama-server) y el modelo con SHA-256 comprobado y progreso, los instala en <datos>/models y los sirve.

  · el modelo tiene el hash FIJADO en packaging/common/localmodel.lock (si no coincide, se borra);
  · el motor sale de la release fijada de llama.cpp y se comprueba contra el `digest` sha256 que publica GitHub;
  · nada se instala sin que lo pidas (botón «Instalar»); se puede cancelar y se reanuda lo ya descargado;
  · la recomendación (activar o no) depende de la GPU y la memoria del equipo.
"""
import hashlib
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import threading
import urllib.request
import zipfile

import net
import paths

ENGINE_TAG = "b12949"                      # release de llama.cpp fijada (se sube a mano tras probarla)
ENGINE_API = "https://api.github.com/repos/ggml-org/llama.cpp/releases/"
LOCK = os.path.join(paths.ROOT, "packaging", "common", "localmodel.lock")
MODEL_FILE = "qwen2.5-1.5b-instruct-q4_k_m.gguf"
MODEL_URL = "https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/" + MODEL_FILE
MODEL_SHA = "6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e"
MODEL_SIZE = 1117320736
MIN_RAM_GB = 6
_EXE = "llama-server.exe" if sys.platform.startswith("win") else "llama-server"

_lock = threading.RLock()
_cancel = threading.Event()
STATE = {"phase": "idle", "part": "", "done": 0, "total": 0, "error": "", "log": []}


def engine_dir():
    return os.path.join(paths.MODELS, "engine")


# ------------------------------------------------------------------ hardware
def _ram_gb():
    try:
        if sys.platform == "darwin":
            return round(int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], timeout=5)) / 2**30, 1)
        if sys.platform.startswith("win"):
            import ctypes

            class MS(ctypes.Structure):
                _fields_ = [("l", ctypes.c_ulong), ("m", ctypes.c_ulong), ("total", ctypes.c_ulonglong)] + [(f"x{i}", ctypes.c_ulonglong) for i in range(5)]
            ms = MS()
            ms.l = ctypes.sizeof(MS)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
            return round(ms.total / 2**30, 1)
        return round(os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") / 2**30, 1)
    except Exception:  # noqa: BLE001
        return 0.0


def _nvidia():
    try:
        out = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], timeout=5,
                                      stderr=subprocess.DEVNULL).decode().strip().splitlines()
        if out:
            name, _, mem = out[0].partition(",")
            return name.strip(), int(re.sub(r"\D", "", mem) or 0)
    except Exception:  # noqa: BLE001
        pass
    return "", 0


def detect_hardware():
    """{os, arch, cpu_threads, ram_gb, gpu: metal|cuda|none, gpu_name, vram_mb}"""
    arch = platform.machine().lower()
    arch = {"amd64": "x86_64", "x64": "x86_64", "aarch64": "arm64"}.get(arch, arch)
    osn = "macos" if sys.platform == "darwin" else "windows" if sys.platform.startswith("win") else "linux"
    gpu, name, vram = "none", "", 0
    if osn == "macos" and arch == "arm64":
        gpu = "metal"
        name = (platform.processor() or "Apple Silicon")
        try:
            name = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], timeout=5).decode().strip() or name
        except Exception:  # noqa: BLE001
            pass
    else:
        name, vram = _nvidia()
        if name:
            gpu = "cuda"
    return {"os": osn, "arch": arch, "cpu_threads": os.cpu_count() or 1, "ram_gb": _ram_gb(), "gpu": gpu, "gpu_name": name, "vram_mb": vram}


def recommend(hw):
    """(verdict, reason_key): enable · optional · no. La interfaz traduce reason_key."""
    if hw["ram_gb"] and hw["ram_gb"] < MIN_RAM_GB:
        return "no", "low_ram"
    if hw["gpu"] == "metal":
        return "enable", "metal"
    if hw["gpu"] == "cuda" and (hw["vram_mb"] == 0 or hw["vram_mb"] >= 2000):
        return "enable", "cuda"
    if hw["cpu_threads"] >= 8 and (hw["ram_gb"] or 8) >= 12:
        return "optional", "fast_cpu"
    return "no", "no_gpu"


def engine_pattern(hw):
    gpu_build = hw["gpu"] == "cuda"
    if hw["os"] == "macos":
        return r"-bin-macos-arm64\.(zip|tar\.gz)$" if hw["arch"] == "arm64" else r"-bin-macos-x64\.(zip|tar\.gz)$"
    if hw["os"] == "windows" and hw["arch"] == "x86_64":
        return r"-bin-win-vulkan-x64\.zip$" if gpu_build else r"-bin-win-cpu-x64\.zip$"
    if hw["os"] == "linux" and hw["arch"] == "x86_64":
        return r"-bin-ubuntu-vulkan-x64\.(zip|tar\.gz)$" if gpu_build else r"-bin-ubuntu-x64\.(zip|tar\.gz)$"
    return ""


# ------------------------------------------------------------------ estado
def installed():
    import localmodel
    return {"engine": bool(localmodel.find_binary()), "model": bool(localmodel.find_model(localmodel.DEFAULT_MODEL))}


def public():
    hw = detect_hardware()
    verdict, why = recommend(hw)
    with _lock:
        s = {k: (list(v) if isinstance(v, list) else v) for k, v in STATE.items()}
    s.update({"hardware": hw, "verdict": verdict, "why": why, "installed": installed(), "supported": bool(engine_pattern(hw)),
              "engine_tag": ENGINE_TAG, "engine_bundled": os.path.isfile(os.path.join(paths.ROOT, "bin", _EXE)), "model_mb": MODEL_SIZE // (1024 * 1024)})
    return s


def _set(**kw):
    with _lock:
        STATE.update(kw)


def _log(msg):
    with _lock:
        STATE["log"] = (STATE["log"] + [msg])[-6:]


# ------------------------------------------------------------------ descarga
def _download(url, dest, sha, total_hint, headers=None):
    """Descarga a dest+'.part' (reanuda si ya había parte), comprueba sha256 y renombra. Lanza RuntimeError."""
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.isfile(part) else 0
    hdr = {"User-Agent": "tidal-studio-localmodel", **(headers or {})}
    if have:
        hdr["Range"] = f"bytes={have}-"
    h = hashlib.sha256()
    if have:
        with open(part, "rb") as f:
            for c in iter(lambda: f.read(1 << 20), b""):
                h.update(c)
    try:
        r = net.urlopen(urllib.request.Request(url, headers=hdr), timeout=60)
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"no puedo descargar: {str(e)[:120]}")
    with r:
        if have and getattr(r, "status", 200) != 206:   # el servidor ignoró Range: empezar de cero
            have, h = 0, hashlib.sha256()
        total = have + int(r.headers.get("Content-Length") or 0) or total_hint
        _set(done=have, total=total)
        with open(part, "ab" if have else "wb") as out:
            while True:
                if _cancel.is_set():
                    raise RuntimeError("cancelado")
                c = r.read(1 << 20)
                if not c:
                    break
                out.write(c)
                h.update(c)
                have += len(c)
                _set(done=have)
    _set(part="verify")
    if sha and h.hexdigest().lower() != sha.lower():
        os.remove(part)
        raise RuntimeError("el hash SHA-256 no coincide: descarga descartada")
    os.replace(part, dest)


def _extract(archive, dest):
    os.makedirs(dest, exist_ok=True)
    if archive.endswith(".zip"):
        with zipfile.ZipFile(archive) as z:
            for m in z.infolist():
                n = os.path.basename(m.filename)
                if m.is_dir() or not n:
                    continue
                with z.open(m) as src, open(os.path.join(dest, n), "wb") as out:
                    shutil.copyfileobj(src, out)
    else:
        with tarfile.open(archive) as t:
            for m in t.getmembers():
                n = os.path.basename(m.name)
                if not n or m.isdir():
                    continue
                target = os.path.join(dest, n)
                if m.issym():
                    if os.path.lexists(target):
                        os.remove(target)
                    os.symlink(os.path.basename(m.linkname), target)
                elif m.isfile():
                    with t.extractfile(m) as src, open(target, "wb") as out:
                        shutil.copyfileobj(src, out)
    exe = os.path.join(dest, _EXE)
    if os.path.isfile(exe):
        os.chmod(exe, 0o700)
    else:
        raise RuntimeError("el paquete del motor no trae llama-server")


def _engine_asset(hw):
    pat = engine_pattern(hw)
    if not pat:
        raise RuntimeError("este equipo no tiene motor local disponible")
    import json
    pat_re = re.compile(pat)
    errs, seen, nrel = [], [], 0
    # releases a probar: la fijada y las más recientes (la última puede no tener aún todos los archivos subidos)
    for url in (ENGINE_API + "tags/" + ENGINE_TAG, ENGINE_API.rstrip("/") + "?per_page=15"):
        try:
            hdr = {"User-Agent": "tidal-studio-localmodel", "Accept": "application/vnd.github+json"}
            tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
            if tok and os.environ.get("CI"):  # solo en CI (evita el límite sin autenticar al empaquetar)
                hdr["Authorization"] = "Bearer " + tok
            with net.urlopen(urllib.request.Request(url, headers=hdr), timeout=30) as r:
                data = json.loads(r.read().decode())
        except Exception as e:  # noqa: BLE001
            errs.append(f"{url.split('/releases/')[-1][:20]}: {getattr(e, 'code', '') or ''} {str(e)[:60]}".strip())
            continue
        for rel in (data if isinstance(data, list) else [data]):
            nrel += 1
            if rel.get("draft"):
                continue
            for a in rel.get("assets", []):
                seen.append(a.get("name", ""))
                if pat_re.search(a.get("name", "")):
                    dig = a.get("digest") or ""
                    if not dig.startswith("sha256:"):
                        continue  # sin hash publicado no se instala: probamos otra release
                    _log(f"motor: release {rel.get('tag_name', '?')}")
                    return a["browser_download_url"], dig.split(":", 1)[1], a.get("size") or 0, a["name"]
    if not seen:
        raise RuntimeError("no puedo leer la release del motor (%d releases sin archivos; %s)" % (nrel, "; ".join(errs)))
    raise RuntimeError("no hay motor verificable para este equipo (patrón %s; vistos: %s)" % (pat, ", ".join(seen[:6])))


def _run(want_engine, want_model):
    hw = detect_hardware()
    try:
        os.makedirs(paths.MODELS, exist_ok=True)
        if want_engine:
            _set(phase="engine", part="engine", done=0, total=0)
            url, sha, size, name = _engine_asset(hw)
            arc = os.path.join(paths.MODELS, name)
            _download(url, arc, sha, size)
            _set(part="install")
            _extract(arc, engine_dir())
            os.remove(arc)
            _log("motor instalado")
        if want_model:
            _set(phase="model", part="model", done=0, total=MODEL_SIZE)
            _download(MODEL_URL, os.path.join(paths.MODELS, MODEL_FILE), MODEL_SHA, MODEL_SIZE)
            _log("modelo instalado")
        _set(phase="done", part="", error="")
    except Exception as e:  # noqa: BLE001
        _set(phase="error", error=str(e)[:200])


def start_install():
    """Lanza la instalación en un hilo (solo lo que falte). Devuelve el estado público."""
    with _lock:
        if STATE["phase"] in ("engine", "model"):
            return public()
        inst = installed()
        if inst["engine"] and inst["model"]:
            STATE.update(phase="done", error="")
            return public()
        _cancel.clear()
        STATE.update(phase="engine" if not inst["engine"] else "model", error="", done=0, total=0, log=[])
    threading.Thread(target=_run, args=(not inst["engine"], not inst["model"]), daemon=True).start()
    return public()


def cancel():
    _cancel.set()
    return public()
