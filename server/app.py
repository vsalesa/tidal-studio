#!/usr/bin/env python3
"""
Tidal Studio: servidor local.

- Sirve la interfaz web (carpeta ../web)
- Arranca y controla SuperCollider (SuperDirt) y GHCi con TidalCycles
- Habla con la IA (cualquier endpoint compatible con OpenAI, o Claude de Anthropic)

Solo usa la biblioteca estándar de Python (3.8+), así que no hace falta "pip install".
"""
import argparse
import json
import os

import pathsafe
import platform
import re
import sys
import threading
import time
from xml.etree.ElementTree import ParseError as ET_ParseError
import webbrowser
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from engine import Engine, find_ghci, find_sclang  # noqa: E402
import migrate  # noqa: E402
from timeline import TimelineQuery  # noqa: E402
from llm import chat_completion, LLMError, LLMTimeout, LLMCancelled, claude_cli  # noqa: E402
from assistant import (build_messages, DETAIL_LEVELS, parse_reply, build_explain, parse_explain,
                       build_brainstorm, parse_brainstorm, with_lang, build_fix, parse_fix,
                       variants_on, fetch_on, plan_on, plan_step)  # noqa: E402
import fetcher  # noqa: E402
import mcache  # noqa: E402
import github  # noqa: E402
import skills as skillset  # noqa: E402
import knowledge_store as kstore  # noqa: E402
import plugins as pluginset  # noqa: E402
from assistant import _extract_json, check_reply, repair_prompt  # noqa: E402
import components  # noqa: E402
import tools as toolset  # noqa: E402
import reality  # noqa: E402
import net  # noqa: E402
import llm as llmmod  # noqa: E402
import llmdiag  # noqa: E402
import shellenv  # noqa: E402
import files as tfiles  # noqa: E402
import ccdetect  # noqa: E402
import songimport  # noqa: E402
import tracklimit  # noqa: E402
import exportrender  # noqa: E402
import limits  # noqa: E402
import midigen  # noqa: E402
import midilive  # noqa: E402
import library as soundlib  # noqa: E402
import instcatalog  # noqa: E402
import audioimport  # noqa: E402
import loops  # noqa: E402
import appupdate  # noqa: E402
import paths  # noqa: E402
import backup  # noqa: E402
import paramversions  # noqa: E402
import tunables  # noqa: E402
import songfiles  # noqa: E402
import instlib  # noqa: E402
import references  # noqa: E402
import inventory  # noqa: E402
import ledger  # noqa: E402
import router  # noqa: E402
import gateway  # noqa: E402
import outsplit  # noqa: E402
import guard  # noqa: E402
import agents  # noqa: E402
import providers  # noqa: E402
import agentquality  # noqa: E402
import localmodel  # noqa: E402
import localsetup  # noqa: E402
import capabilities  # noqa: E402
import aiexport  # noqa: E402
import autotune  # noqa: E402
import autotune_learn  # noqa: E402
import tunechanges  # noqa: E402
import datarepo  # noqa: E402
import songindex  # noqa: E402
import score as scoremod  # noqa: E402
import soundlab  # noqa: E402
import recipes as recipemod  # noqa: E402
import critic  # noqa: E402
import clamp  # noqa: E402
import memory as memorymod  # noqa: E402
import stylesave  # noqa: E402
import storage  # noqa: E402
import engines as synthengines  # noqa: E402
import photos as instphotos  # noqa: E402
from samples import Library, SampleError, safe_name, pack_index, check_remote, TYPES as SAMPLE_TYPES  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB_DIR = os.path.join(ROOT, "web")
# 0.25: tus datos viven aparte del programa (paths.py). La primera vez se mueven desde dentro de la copia del
# programa, y si la versión cambió se hace una copia de seguridad ANTES de abrir ninguna base de datos.
CONFIG_PATH = paths.CONFIG
APP_VERSION = appupdate.current_version()
STARTUP_DATA = {"moved": [], "backup": None, "restored": None, "error": ""}
if "--check" not in sys.argv:
    try:
        STARTUP_DATA["moved"] = paths.migrate()
        if STARTUP_DATA["moved"]:
            print(f"[datos] {len(STARTUP_DATA['moved'])} elemento(s) movidos a {paths.USER}")
        STARTUP_DATA["backup"] = backup.on_start(APP_VERSION)
        STARTUP_DATA["restored"] = backup.apply_pending(APP_VERSION)
    except Exception as _e:  # noqa: BLE001  nunca impedir que el estudio arranque
        STARTUP_DATA["error"] = str(_e)
        print(f"[datos] {_e}")
appupdate.BEFORE_INSTALL = lambda: backup.create(f"update-from-{APP_VERSION}", APP_VERSION)

DEFAULT_CONFIG = {
    "provider": "openai",          # "openai" (cualquier API compatible) o "anthropic" (Claude)
    "openai": {
        "base_url": "https://api.openai.com/v1",
        "api_key": "",
        "model": "gpt-4o-mini",
    },
    "anthropic": {
        "api_key": "",
        "model": "claude-opus-5-5",
        "effort": "low",
    },
    # Claude Code (comando «claude») con la suscripción Pro/Max: sin clave de API
    "claudecode": {
        "path": "",                # vacío = buscar «claude» en el PATH
        "model": "",               # vacío = el modelo por defecto de tu plan (alias: opus, sonnet, haiku, fable)
        # auto = lo detectado en tu terminal · subscription = tu plan (como Claude Desktop, sin claves)
        # api = clave/endpoint propio (abajo, o los de tu terminal) · terminal = exactamente como en tu terminal
        "auth_mode": "auto",
        "base_url": "",            # solo modo api: ANTHROPIC_BASE_URL (vacío = el de tu terminal)
        "api_key": "",             # solo modo api: ANTHROPIC_API_KEY (vacío = la de tu terminal)
        # 0.21: que el Maestro no cargue TUS skills, plugins, hooks ni CLAUDE.md globales de Claude Code
        # auto = --safe-mode y --disable-slash-commands si tu versión de claude los tiene · safe_mode · disable_cli_skills · off
        "skill_isolation": "auto",
        # Esfuerzo de razonamiento de `claude -p` (--effort): low = piensa menos y contesta antes y más corto.
        # "" = el de tu Claude Code. Si tu versión de claude no tiene --effort, se ignora.
        "effort": "low",
    },
    # 0.35: red de agentes (apagada por defecto; lo recomendado vive en agents.py y aquí solo se guarda lo que cambias)
    "agents": {"enabled": False, "profile": "balanced"},
    "github": {
        "token": "",
        "repo": "",                # "usuario/repositorio"
        "branch": "main",
        "folder": "songs",
        "api_url": "https://api.github.com",
        "create_new": False,       # las canciones nuevas se crean directamente en GitHub
    },
    "samples": {
        "freesound_key": "",       # clave API gratuita de freesound.org/apiv2/apply
        "freesound_api": "https://freesound.org/apiv2",
    },
    # Skills de Maestro (carpetas con SKILL.md en skills/ y my-skills/)
    "skills": {
        "disabled": [],
        "pinned": [],
    },
    # Plugins de Claude Code instalados en my-plugins/ (sus skills y comandos los usa Maestro)
    "plugins": {
        "disabled": [],
        # «Usar siempre»: Maestro carga su skill principal en cada mensaje y prefiere sus skills
        "preferred": ["music-composition"],
        # Se descargan la primera vez que arranca (no van en el instalador: ver plugins.ensure_defaults)
        "defaults": ["https://github.com/vsalesa/music-composition-skills"],
        "defaults_done": [],
        # Al arrancar, buscar versiones nuevas de los plugins en GitHub e instalarlas solas
        "auto_update": True,
    },
    # Versiones nuevas de la propia app (GitHub Releases): avisar al arrancar y cada 12 h
    "updates": {
        "auto_check": True,
        "skipped": "",             # versión que elegiste saltarte
    },
    # Salida de audio de SuperCollider ("" = la del sistema). Se elige en el aviso de audio de la web.
    "audio": {
        "out": "",
    },
    # 0.25.1: cuántas pistas (d1..dN) tiene el estudio. Cada una es una orbit de SuperDirt con sus efectos
    # encendidos: más pistas = más CPU. Ver server/tracklimit.py
    "tracks": {"count": tracklimit.DEFAULT},
    # 0.25.1: los demás topes (Ajustes → Límites). Solo se guardan los que cambias; ver server/limits.py
    "limits": {},
    "temperature": 0.7,
    # Segundos que la IA puede pasar SIN mandar nada antes de darla por perdida (si va respondiendo, no se corta)
    "ai_timeout": 300,
    "language": "es",
    # Maestro v2: enrutador por capas (ver server/router.py y la ventana Monitor RAG)
    "router": json.loads(json.dumps(router.DEFAULT)),
    # Maestro v2, 0.16: sonidos que aprenden (crítico opcional, frecuencia de preguntas, CLaMP 3, packs comprados)
    "soundlab": {"critic": False, "questions": "sometimes", "detail": "short", "clamp_auto": True, "clamp_min": 10, "packs": []},
    # Maestro v2, 0.18: memoria (aprobar sola lo muy claro, apuntar lo que dices en el chat, aprender de tus
    # elecciones de oído) y copia automática en GitHub de lo aprobado (memorias, estilos y casos)
    "songs": {"dir": ""},          # 0.34.7: carpeta de canciones en archivo (vacío = <datos>/songs)
    "data_repo": {"enabled": False, "repo": "", "token": "", "branch": "main", "memory": True, "learning": True, "executions": False, "prompts": True},
    "memory": {"auto_approve": False, "observe_chat": True, "learn_picks": True, "backup": True, "backup_folder": "tidal-studio"},
}

_config_lock = threading.RLock()   # re-entrante: update_config guarda con save_config bajo el mismo cerrojo


def load_config():
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                saved = json.load(f)
            for k, v in saved.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as e:  # config corrupta: seguimos con la de por defecto
            print(f"[config] No se pudo leer config.json: {e}")
    providers.upgrade_config(cfg)   # 0.38: mapa rol -> modelo; las claves antiguas siguen valiendo y las desconocidas se conservan
    # Variables de entorno opcionales
    if os.environ.get("OPENAI_API_KEY") and not cfg["openai"]["api_key"]:
        cfg["openai"]["api_key"] = os.environ["OPENAI_API_KEY"]
    if os.environ.get("ANTHROPIC_API_KEY") and not cfg["anthropic"]["api_key"]:
        cfg["anthropic"]["api_key"] = os.environ["ANTHROPIC_API_KEY"]
    return cfg


def save_config(cfg, author="user", message=""):
    """Guarda config.json de forma atómica (temporal + os.replace: un corte no deja medio archivo) y, si cambió algún
    ajuste de la tabla `tunables`, apunta una versión de parámetros (autor: user · regla · undo · reset · migration)."""
    with _config_lock:
        tmp = f"{CONFIG_PATH}.{os.getpid()}.{threading.get_ident()}.tmp"
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(cfg, f, indent=2, ensure_ascii=False)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.chmod(tmp, 0o600)  # guarda claves y tokens: solo tu usuario puede leerlo
            except OSError:
                pass
            os.replace(tmp, CONFIG_PATH)
        finally:
            if os.path.exists(tmp):
                try:
                    os.remove(tmp)
                except OSError:
                    pass
        paramversions.record_cfg(cfg, author, message)
    try:
        apply_live(cfg)
    except Exception as e:  # noqa: BLE001  aplicar no debe impedir guardar
        print(f"[config] {e}")



class ConfigAbort(Exception):
    """Lanzada dentro de update_config para no guardar nada; `result` es lo que devuelve update_config."""
    def __init__(self, result=None):
        super().__init__("abort")
        self.result = result


def update_config(fn, author="user", message=""):
    """Lectura-modificación-escritura atómica de config.json: carga, aplica `fn(cfg)` y guarda, todo bajo `_config_lock`,
    así dos peticiones a la vez (ajustes del usuario y Autotune) no se pisan. Devuelve lo que devuelva `fn`;
    si `fn` lanza ConfigAbort no se guarda y se devuelve `.result`."""
    with _config_lock:
        cfg = load_config()
        try:
            r = fn(cfg)
        except ConfigAbort as a:
            return a.result
        save_config(cfg, author, message)
        return r

def save_keys(cfg, keys, author="user", message=""):
    """Guarda solo las secciones `keys` de `cfg` sobre la config más reciente (cargada bajo el cerrojo): no pisa lo que otra
    petición cambió mientras tanto en otras secciones. Devuelve la config guardada."""
    def mod(c):
        for k in keys:
            if k in cfg:
                c[k] = cfg[k]
        return c
    return update_config(mod, author, message)


_live = {"backup": None}


def apply_live(cfg):
    """0.25.2: cada ajuste guardado se aplica al momento, sin reiniciar la app.
    Lo que se lee en cada petición (IA, GitHub, memoria, Sound Lab…) ya va solo; aquí va lo que se guardaba
    en memoria al arrancar: límites, número de pistas, token de GitHub para actualizaciones y plugins, y la
    copia de la memoria en GitHub cuando la activas."""
    limits.apply(cfg)
    eng = globals().get("ENGINE")
    if eng is not None:
        eng.set_tracks(tracklimit.count(cfg))   # no hace nada si no cambia; si cambia, reinicia el sonido
    tok = ((cfg.get("github") or {}).get("token") or "").strip()
    appupdate.GITHUB_TOKEN = tok
    pluginset.GITHUB_TOKEN = tok
    mem = globals().get("MEMORY")
    on = bool(mem and memory_cfg(cfg).get("backup") and github.configured(cfg))
    if on and _live["backup"] is False:
        schedule_backup(8)   # acabas de activar la copia (o de configurar GitHub): primera sincronización ya
    _live["backup"] = on


def mask(key):
    if not key:
        return ""
    return key[:4] + "…" + key[-4:] if len(key) > 10 else "••••"


def public_config(cfg):
    out = json.loads(json.dumps(cfg))
    for p in ("openai", "anthropic", "claudecode"):
        out[p]["api_key_set"] = bool(cfg[p]["api_key"])
        out[p]["api_key"] = mask(cfg[p]["api_key"])
    out["github"]["token_set"] = bool(cfg["github"]["token"])
    out["github"]["token"] = mask(cfg["github"]["token"])
    if isinstance(out.get("data_repo"), dict):
        out["data_repo"]["token_set"] = bool(cfg["data_repo"].get("token"))
        out["data_repo"]["token"] = mask(cfg["data_repo"].get("token") or "")
    out["samples"]["freesound_key_set"] = bool(cfg["samples"]["freesound_key"])
    out["samples"]["freesound_key"] = mask(cfg["samples"]["freesound_key"])
    return out


def llm_configured(cfg):
    if cfg["provider"] == "claudecode":
        return bool(claude_cli(cfg))
    if cfg["provider"] == "anthropic":
        return bool(cfg["anthropic"]["api_key"])
    # Un endpoint local (Ollama, LM Studio…) no necesita clave
    base = cfg["openai"]["base_url"]
    return bool(cfg["openai"]["api_key"]) or "localhost" in base or "127.0.0.1" in base


def with_skills(cfg, system, query, session):
    """Añade al prompt la lista de skills y el contenido de las que encajan con el mensaje."""
    text, sk = skills_text(cfg, query, session)
    return system + text, sk


def skills_text(cfg, query, session):
    """(texto de skills para el prompt, (activas, cargadas)) o ("", None). Va aparte del prompt fijo de Maestro
    para que la caché de prompts del proveedor reutilice la parte fija aunque cambien las skills."""
    extra = " ".join(str(x) for x in (session.get("step"), session.get("style")) if x)
    curso = session.get("curso") if isinstance(session.get("curso"), dict) else {}
    force = (str(curso["skill"]),) if curso.get("skill") else ()   # los cursos latinos se basan en una skill del plugin
    extra += " " + " ".join(f"{t.get('kind', '')} {t.get('name', '')}" for t in session.get("tracks") or [] if isinstance(t, dict))
    try:
        active, loaded, text = skillset.select(cfg, query or "", extra, force, genre=str(session.get("style") or ""))
        meta = dict(skillset.last_meta())
        # Para el monitor: cuánto habría ocupado cargarlas enteras (como hasta la 0.19)
        whole = len(skillset.select(cfg, query or "", extra, force, mode="whole")[2]) if active and skill_mode(cfg) != "whole" else len(text)
    except Exception as e:  # una skill rota no debe romper el chat
        print(f"[skills] {e}")
        return "", None
    if not active:
        return "", None
    return text, (active, loaded, whole, meta)


def skill_mode(cfg):
    return skillset.mode_of(cfg)


def skills_report(sk, raw):
    if not sk:
        return {"loaded": [], "used": [], "active": 0}
    active, loaded = sk[0], sk[1]
    data = _extract_json(raw) or {}
    # Solo cuentan las decisiones con skills cuyo contenido se cargó en este mensaje: si no, la regla sería inventada
    loaded_names = {x["name"] for x in loaded}
    decisions = skillset.decisions_from(data.get("decisiones") or data.get("decisions"),
                                        [s for s in active if s["name"] in loaded_names])
    used = skillset.used_from(data.get("skills"), active)
    for d in decisions:  # si decidió algo con una skill, la ha usado
        if d["skill"] not in used:
            used.append(d["skill"])
    return {"loaded": loaded, "used": used, "active": len(active), "decisions": decisions}


def install_any(cfg, url, names=None):
    """Un solo cuadro para instalar: enlace a una skill (carpeta con SKILL.md) o a un plugin / marketplace."""
    url = (url or "").strip()
    is_skill_link = bool(skillset.GH_RE.match(url) or skillset.RAW_RE.match(url))
    if url.rstrip("/").endswith("SKILL.md") or skillset.RAW_RE.match(url):
        return {"kind": "skill", **skillset.install(url, cfg["github"].get("token", ""))}
    try:
        return {"kind": "plugin", **pluginset.install(url, names)}
    except pluginset.PluginError as e:
        if is_skill_link and "no parece un plugin" in str(e):
            return {"kind": "skill", **skillset.install(url, cfg["github"].get("token", ""))}
        raise


DEFAULT_PLUGINS = {"state": "idle", "installed": []}


# ------------------------------------------------------------------ razonamiento en directo
# Mientras Maestro piensa, el navegador pregunta cada medio segundo por /api/trace?id=… y enseña los
# pasos (skills cargadas, a quién pregunta…) y el razonamiento de la IA, si el proveedor lo da.
TRACES = {}
_traces_lock = threading.Lock()


def _score_reply(reply, sess):
    """La «partitura» que escribe Maestro se convierte en pistas de Tidal, y cada pista de melodía, acordes o bajo
    que sea una partitura lleva su parte para el cuaderno. Igual en las opciones y en los pasos de un plan."""
    tracks = [t for t in sess.get("tracks") or [] if isinstance(t, dict)]
    sc = sess.get("score") if isinstance(sess.get("score"), dict) else None

    def one(c):
        if not isinstance(c, dict):
            return
        if isinstance(c.get("partitura"), dict):
            try:
                new, pistas = scoremod.apply_partitura(sc, c["partitura"], tracks)
            except ValueError as e:
                c.setdefault("avisos", []).append(f"partitura: {e}")
                new, pistas = None, []
            if new:
                ids = {p["id"] for p in pistas}
                c["pistas"] = [p for p in (c.get("pistas") or []) if p.get("id") not in ids] + pistas
                c["score_meta"] = {"key": new["key"], "meter": new["meter"]}
            c.pop("partitura", None)
        scoremod.attach_parts(c.get("pistas"), (sc or {}).get("meter") or "4/4", sc)

    one(reply.get("cambios"))
    for v in reply.get("variantes") or []:
        one(v.get("cambios") if isinstance(v, dict) else None)


def fetch_samples(cfg, reply, sess, tr):
    """Maestro ha pedido sonidos de internet: se buscan y, si son pequeños, se descargan ya."""
    def log(name, q):
        tr.add("step", tr.L(f"Busco en internet un sonido para «{name}»: {q}", f"Searching the internet for a «{name}» sound: {q}"))
    auto = sess.get("descargas", True) != "preguntar"
    items = fetcher.resolve(LIBRARY, ENGINE, cfg, reply["descargar"], auto=auto, log=log)
    for it in items:
        c = (it.get("candidatos") or [{}])[0]
        msg = {"descargado": tr.L(f"Descargado «{it['nombre']}» de {c.get('pack_name') or 'Freesound'} ({c.get('license_name')}) y cargado en SuperDirt",
                                  f"Downloaded «{it['nombre']}» from {c.get('pack_name') or 'Freesound'} ({c.get('license_name')}) and loaded it into SuperDirt"),
               "permiso": tr.L(f"«{it['nombre']}» es grande ({c.get('files')} archivos): te pido permiso antes de descargarlo",
                               f"«{it['nombre']}» is big ({c.get('files')} files): asking you before downloading it"),
               "nada": tr.L(f"No encuentro «{it['busqueda']}» con licencia libre", f"Couldn't find «{it['busqueda']}» with a free license"),
               "ya": tr.L(f"«{it['nombre']}» ya está en tu biblioteca", f"«{it['nombre']}» is already in your library"),
               "error": tr.L(f"No he podido descargar «{it['nombre']}»: {it.get('error')}", f"Couldn't download «{it['nombre']}»: {it.get('error')}")}
        tr.add("step", msg.get(it.get("estado"), ""))
    fetcher.apply_fallbacks(reply, items)
    return items


_REC_TIMER = None


def agents_public(cfg):
    """Estado de la red de agentes para Ajustes → Agentes y el Monitor: configuración, catálogo, calidad y propuestas."""
    st = agents.settings(cfg)
    lm = localmodel.RUNTIME.status(cfg)
    roles = []
    for sid, sp in agents.SPECIALISTS.items():
        roles.append({"id": sid, "dept": sp["dept"], "es": sp["es"], "en": sp["en"], "enabled": st["roles"][sid]["enabled"],
                      "engines": agents.role_engines(cfg, sid), "recommended": sp["engines"], "max_tokens": st["roles"][sid]["max_tokens"]})
    return {"settings": st, "roles": roles, "engine_ids": list(agents.ENGINE_IDS),
            "departments": {k: {"es": v["es"], "en": v["en"], "specialists": v["specialists"]} for k, v in agents.DEPARTMENTS.items()},
            "profiles": {k: {"es": v["es"], "en": v["en"]} for k, v in agents.PROFILES.items()},
            "local_model": {"enabled": lm["enabled"], "state": lm["state"], "model_id": lm["model_id"]},
            "quality": AGENTS.quality(cfg) if AGENTS else None, "proposals": AGENTS.proposals(limit=30) if AGENTS else []}


def M_impact(n, vs):
    import autotune_metrics
    return autotune_metrics.impact(LEDGER, AGENTS, n, vs or None, load_config())


class AgentFallback(Exception):
    """El especialista no pudo atender la petición: la atiende el Maestro (director general)."""


class Trace:
    def __init__(self, tid, lang):
        import time as _t
        self.id, self.es = tid, not str(lang or "es").startswith("en")
        self.t0 = _t.time()
        self.events = []  # [{"kind": "step"|"thinking", "text": …, "t": segundos}]
        self.done = False
        self.cancel = threading.Event()  # el alumno pulsó Cancelar
        if tid:
            with _traces_lock:
                for k in [k for k, v in TRACES.items() if self.t0 - v.t0 > 900]:
                    TRACES.pop(k, None)
                TRACES[tid] = self

    def L(self, es, en):
        return es if self.es else en

    def add(self, kind, text):
        import time as _t
        if not self.id or not text:
            return
        with _traces_lock:
            if kind == "thinking" and self.events and self.events[-1]["kind"] == "thinking":
                self.events[-1]["text"] = (self.events[-1]["text"] + text)[-20000:]
            else:
                self.events.append({"kind": kind, "text": str(text)[:20000], "t": round(_t.time() - self.t0, 1)})

    def finish(self):
        self.done = True

    def public(self):
        import time as _t
        with _traces_lock:
            return {"events": [dict(e) for e in self.events], "done": self.done, "seconds": round(_t.time() - self.t0, 1)}


def provider_label(cfg):
    p = cfg.get("provider")
    if p == "claudecode":
        return "Claude Code" + (f" ({(cfg.get('claudecode') or {}).get('model')})" if (cfg.get("claudecode") or {}).get("model") else "")
    if p == "anthropic":
        return f"Claude ({cfg['anthropic'].get('model', '')})"
    return f"{cfg['openai'].get('model', '')} ({cfg['openai'].get('base_url', '')})"


def install_default_plugins():
    """Primer arranque: descarga los plugins por defecto (el de composición musical) en my-plugins/."""
    cfg = load_config()
    pending = [u for u in cfg["plugins"].get("defaults") or [] if u not in (cfg["plugins"].get("defaults_done") or [])]
    if not pending:
        return
    DEFAULT_PLUGINS["state"] = "installing"
    print("[plugins] Descargando los plugins por defecto / downloading default plugins…")
    try:
        got = pluginset.ensure_defaults(cfg)
        update_config(lambda fresh: fresh["plugins"].__setitem__("defaults_done", cfg["plugins"]["defaults_done"]), "user", "default plugins")
        DEFAULT_PLUGINS.update(state="done", installed=got)
        if got:
            print(f"[plugins] Instalado / installed: {', '.join(got)}")
    except Exception as e:  # sin red, sin git…: se reintenta en el próximo arranque
        DEFAULT_PLUGINS["state"] = "error"
        print(f"[plugins] {e}")


PLUGIN_UPDATES = {"state": "idle", "updated": [], "checked_at": 0}


def update_plugins_on_start():
    """Al arrancar: primero los plugins por defecto (si faltan) y luego, buscar versiones nuevas."""
    install_default_plugins()
    cfg = load_config()
    pluginset.GITHUB_TOKEN = ((cfg.get("github") or {}).get("token") or "").strip()
    if not os.path.isdir(pluginset.PLUGIN_DIR):
        return
    PLUGIN_UPDATES["state"] = "checking"
    try:
        got = pluginset.auto_update(cfg)
        PLUGIN_UPDATES.update(state="done", updated=got, checked_at=int(time.time()))
        if got:
            print(f"[plugins] Actualizado / updated: {', '.join(got)}")
    except Exception as e:  # sin red: lo intentará en el próximo arranque
        PLUGIN_UPDATES["state"] = "error"
        print(f"[plugins] {e}")


def autotune_loop():
    """Temporizador de Autotune: cada 10 minutos mira si toca una pasada (diaria/semanal) y avanza las observaciones. Sin datos nuevos no gasta nada."""
    time.sleep(60)
    while True:
        try:
            AT.tick()
        except Exception as e:  # noqa: BLE001
            print(f"[autotune] {e}")
        time.sleep(600)


def app_update_loop():
    """Busca versiones nuevas de Tidal Studio al arrancar (tras 20 s) y luego cada 12 horas."""
    time.sleep(20)
    while True:
        try:
            cfg = load_config()
            appupdate.GITHUB_TOKEN = ((cfg.get("github") or {}).get("token") or "").strip()
            r = appupdate.maybe_check(cfg, cfg.get("language") or "es")
            if r and r.get("state") in ("available", "ready"):
                print(f"[update] Tidal Studio {r.get('latest')} disponible / available")
        except Exception as e:  # noqa: BLE001
            print(f"[update] {e}")
        time.sleep(1800)


ENGINE = Engine(ROOT)
# Teclado MIDI (piano USB): las notas llegan de SuperCollider por OSC o de la web. Ver midilive.py
MIDI = midilive.MidiHub(ENGINE)
ENGINE.midi_handler = MIDI.on_osc
ENGINE.on_ready.append(MIDI.on_engine_ready)
TIMELINE = TimelineQuery(ROOT)
llmmod.LOGGER = lambda line: ENGINE._add("ia", line)
LIBRARY = Library(paths.USER)
LIBRARY.on_add = lambda name, fname, info: loops.maybe_analyse(LIBRARY, name, fname, info)
INSTLIB = instlib.InstLib(LIBRARY, ENGINE)
# Maestro v2: índice de canciones (copia de solo lectura), votos y monitor de capas. Se puede borrar: se rehace solo.
DATA_DIR = paths.DB_ROOT
try:
    SONGS = songindex.SongIndex(paths.SONGS_DB)
except Exception as _e:  # noqa: BLE001  sin disco escribible el estudio sigue funcionando
    print(f"[maestro-data] {_e}")
    SONGS = None
_pv_backed = []


def _backup_before_stamp():
    """Compat: la columna param_version se añade a bases con datos solo después de una copia (una vez por arranque)."""
    if not _pv_backed:
        _pv_backed.append(backup.create("before-param-version", APP_VERSION))


try:
    paramversions.init(paths.AUTOTUNE_DB, APP_VERSION)
    paramversions.ensure_baseline(load_config())
except Exception as _e:  # noqa: BLE001  sin versiones de parámetros el estudio sigue (todo se sella con v0)
    print(f"[autotune] {_e}")
try:
    LEDGER = ledger.Ledger(paths.EXECUTIONS_DB, APP_VERSION, on_migrate=_backup_before_stamp)
    LEDGER.prune(limits.values(load_config()).get("ledger_days"))
except Exception as _e:  # noqa: BLE001
    print(f"[ledger] {_e}")
    LEDGER = None
try:
    AGENTS = agentquality.Store(paths.AGENTS_DB, on_migrate=_backup_before_stamp)
except Exception as _e:  # noqa: BLE001
    print(f"[agents] {_e}")
    AGENTS = None
MONITOR = router.Monitor(on_done=LEDGER.record if LEDGER else None)
# Autotune (etapa B): cambios, aprendizaje del uso y motor. Fuera de la ruta de peticiones; sin disco o sin libro queda apagado (AT = None).
AT = None
try:
    if LEDGER and AGENTS:
        _tunes = tunechanges.Store(paths.AUTOTUNE_DB)
        AT = autotune.Engine(_tunes, autotune_learn.Learn(_tunes, APP_VERSION), LEDGER, AGENTS, load_config, save_config, APP_VERSION,
                             update_config=update_config, backup=lambda: backup.create("before-tune-changes", APP_VERSION))
        router.LEARNED_HOOK = AT.serve_learned
except Exception as _e:  # noqa: BLE001
    print(f"[autotune] {_e}")
    AT = None
# 0.16: medidas de sonido, elecciones y recetas (maestro-data/sounds.db). Los packs comprados se marcan «solo local».
try:
    SOUNDS = soundlab.Store(paths.SOUNDS_DB)
except Exception as _e:  # noqa: BLE001
    print(f"[maestro-data] {_e}")
    SOUNDS = None
ANALYZER = soundlab.Analyzer(SOUNDS, audioimport.tools_python) if SOUNDS else None
STEMS_DIR = os.path.join(os.path.dirname(audioimport.TOOLS), "stems")
# 0.21: índice de las skills (SQLite FTS5, se rehace solo desde los Markdown) y limpieza de skills incluidas que
# una versión nueva ya no trae (solo archivos de la app que no hayas tocado)
kstore.configure(paths.KNOWLEDGE_DB)
try:
    _gone = skillset.cleanup_managed(paths.MANAGED_SKILLS)
    if _gone:
        print(f"[skills] archivos de skills que ya no vienen con la app, borrados: {', '.join(_gone)}")
except Exception as _e:  # noqa: BLE001
    print(f"[skills] {_e}")


def knowledge_status():
    """Estado del índice de skills para el panel y el monitor (sin rutas de tu disco más allá de la carpeta de datos)."""
    try:
        st = kstore.status()
    except Exception as e:  # noqa: BLE001
        return {"available": False, "error": str(e)}
    st.pop("path", None)
    st["mode"] = skill_mode(load_config())
    return st


def index_skills_on_start():
    """Indexa las skills en segundo plano al arrancar (sin red; si no hay FTS5, Maestro usa la búsqueda de la 0.20)."""
    try:
        r = skillset.ensure_index(load_config())
        if r and r.get("changed"):
            print(f"[skills] índice: {r['changed']} archivo(s), {r['sections']} secciones en {r['seconds']} s")
    except Exception as e:  # noqa: BLE001
        print(f"[skills] índice: {e}")


# 0.18: memoria con ámbitos, registro que se deshace, «Mis estilos» y casos musicales (maestro-data/memory.db)
try:
    MEMORY = memorymod.Store(paths.MEMORY_DB)
except Exception as _e:  # noqa: BLE001
    print(f"[maestro-data] {_e}")
    MEMORY = None
PHOTOS = instphotos.Photos(LIBRARY.dir)


def memory_cfg(cfg=None):
    m = dict(DEFAULT_CONFIG["memory"])
    m.update((cfg or load_config()).get("memory") or {})
    return m


_backup = {"timer": None, "state": "idle", "last": None, "error": "", "commit_url": "", "retries": 0, "next_retry": None,
           "pulled": 0, "pushed": 0, "deleted": 0, "remote_bad": []}
_backup_lock = threading.Lock()
_sync_lock = threading.Lock()
RETRY_DELAYS = (60, 300, 900, 1800)   # si falla la sincronización: 1 min, 5 min, 15 min y 30 min


def _sync_folder(mc):
    return re.sub(r"[^\w./-]", "", str(mc.get("backup_folder") or "tidal-studio")).strip("/") or "tidal-studio"


def sync_compare():
    """Sin cambiar nada: qué hay en GitHub, qué hay aquí y qué haría la sincronización con cada cosa."""
    cfg = load_config()
    mc = memory_cfg(cfg)
    if not (MEMORY and github.configured(cfg)):
        return {"skipped": True}
    folder = _sync_folder(mc)
    remote, bad = MEMORY.parse_remote(github.read_folder(cfg, folder), folder)
    plan = MEMORY.sync_plan(remote)
    counts = {}
    for p_ in plan:
        counts[p_["action"]] = counts.get(p_["action"], 0) + 1
    return {"plan": [{k: v for k, v in p_.items() if k != "path"} for p_ in plan], "counts": counts, "remote_bad": bad,
            "folder": folder, "repo": github.where(cfg).get("repo")}


_aiexport = {"last_push": None, "last_save": None}


def aiexport_run(days, text):
    return aiexport.build(LEDGER, AGENTS, load_config(), days, text, APP_VERSION, tune_changes=AT.export_rows() if AT else None)


_datarepo = {"last_push": None, "last_restore": None, "check": None, "error": ""}


def datarepo_status(cfg=None):
    cfg = cfg or load_config()
    s = datarepo.settings(cfg)
    pub = {k: v for k, v in s.items() if k != "token"}
    pub["has_token"] = bool(s.get("token") or (cfg.get("github") or {}).get("token"))
    return {"settings": pub, "local": datarepo.local_counts(cfg, MEMORY, LEDGER), **{k: v for k, v in _datarepo.items()}}


def datarepo_push():
    cfg = load_config()
    if not datarepo.settings(cfg)["enabled"]:
        return {"skipped": True}
    try:
        r = datarepo.push(cfg, MEMORY, LEDGER)
    except Exception as e:  # noqa: BLE001  la copia de datos nunca rompe nada
        r = {"error": str(e)}
    with _backup_lock:
        _datarepo["check"] = r.get("check") or _datarepo["check"]
        _datarepo["error"] = r.get("error") or ""
        if r.get("ok"):
            _datarepo["last_push"] = {"ts": r.get("ts"), "counts": r.get("counts"), "unchanged": r.get("unchanged"), "commit_url": r.get("commit_url")}
    return r


def backup_now():
    """Sincroniza con GitHub en los dos sentidos: trae lo nuevo de allí (otro ordenador, una instalación nueva), sube lo
    aprobado de aquí y borra allí lo que borraste aquí. Nunca la bandeja, ni votos ni audiciones. Si falla, lo reintenta."""
    cfg = load_config()
    mc = memory_cfg(cfg)
    if MEMORY and datarepo.settings(cfg)["enabled"]:
        datarepo_push()   # 0.31: repositorio privado de datos (con su comprobación de privacidad)
    if not (MEMORY and mc.get("backup") and github.configured(cfg)):
        return {"skipped": True}
    with _backup_lock:
        _backup["state"] = "running"
    try:
        with _sync_lock:
            folder = _sync_folder(mc)
            remote, bad = MEMORY.parse_remote(github.read_folder(cfg, folder), folder)
            plan = MEMORY.sync_plan(remote)
            pulled = MEMORY.apply_pull(plan, remote)
            files, delete, hashes = MEMORY.sync_files(folder, remote)
            r = github.commit_files(cfg, files, delete=delete,
                                    message="Sincronizo la memoria y los estilos de Maestro (Tidal Studio)")
            MEMORY.mark_synced(hashes)
        pushed = sum(1 for p_ in plan if p_["action"] in ("push", "both"))
        with _backup_lock:
            _backup.update(state="done", last=time.time(), error="", retries=0, next_retry=None, pulled=pulled, pushed=pushed,
                           deleted=len([p_ for p_ in plan if p_["action"] == "delete_remote"]), remote_bad=bad,
                           commit_url=r.get("commit_url") or _backup["commit_url"])
        return {**r, "pulled": pulled, "pushed": pushed}
    except Exception as e:  # noqa: BLE001
        with _backup_lock:
            n = _backup["retries"]
            _backup.update(state="error", error=str(e), retries=n + 1)
            if n < len(RETRY_DELAYS):
                _backup["next_retry"] = time.time() + RETRY_DELAYS[n]
            else:
                _backup["next_retry"] = None
        if n < len(RETRY_DELAYS):
            schedule_backup(RETRY_DELAYS[n], retry=True)
        return {"error": str(e)}


def schedule_backup(delay=20, retry=False):
    """Tras un cambio aprobado, espera un poco (por si hay más) y hace UNA sincronización."""
    with _backup_lock:
        if not retry:
            _backup["retries"] = 0
            _backup["next_retry"] = None
        if _backup["timer"]:
            _backup["timer"].cancel()
        t = threading.Timer(delay, backup_now)
        t.daemon = True
        _backup["timer"] = t
        t.start()


if MEMORY:
    MEMORY.on_change = schedule_backup


def learn_picks(cfg=None):
    mc = memory_cfg(cfg)
    if not (MEMORY and SOUNDS and mc.get("learn_picks")):
        return []
    return MEMORY.learn_from_choices(SOUNDS.choice_rows(), auto_approve=bool(mc.get("auto_approve")))


def memory_ctx(sess):
    curso = sess.get("curso") if isinstance(sess.get("curso"), dict) else {}
    cid = str(curso.get("id") or "")
    return {"song_id": str(sess.get("song_id") or ""), "course": cid,
            "genre": memorymod.genre_of(cid, sess.get("style"), [curso.get("nombre")])}


def storage_paths():
    return {"root": paths.USER, "lib_dir": LIBRARY.dir, "data_dir": DATA_DIR, "tools": audioimport.TOOLS, "stems": STEMS_DIR}


def backups_status():
    """Ajustes → Almacenamiento → Copias (0.25)."""
    return {"backups": backup.list_all(), "pending": backup.read_pending(), "keep": backup.KEEP,
            "folder": paths.BACKUPS, "data_folder": paths.USER, "version": APP_VERSION, "startup": startup_notice()}


def startup_notice():
    """Lo que pasó con tus datos al arrancar, para avisarte una vez en la pantalla."""
    r = STARTUP_DATA.get("restored") or {}
    b = STARTUP_DATA.get("backup") or {}
    return {"moved": len(STARTUP_DATA.get("moved") or []), "backup": b.get("id") or "",
            "restored": {"id": r.get("id"), "ok": r.get("ok"), "error": r.get("error", "")} if r else None,
            "error": STARTUP_DATA.get("error") or "", "folder": paths.USER}


def storage_counts():
    out = {}
    try:
        st = SONGS.stats() if SONGS else {}
        out["songs"] = st.get("songs", 0)
        out["index_bytes"] = SONGS.index_bytes() if SONGS else 0
    except Exception:  # noqa: BLE001
        pass
    try:
        out["features"] = sum((SOUNDS.stats().get("features") or {}).values()) if SOUNDS else 0
        out["features_bytes"] = SOUNDS.features_bytes() if SOUNDS else 0
    except Exception:  # noqa: BLE001
        pass
    return out


def library_items():
    """La librería única (server/library.py): incluidos, biblioteca de instrumentos, tuyos, loops y tu teclado."""
    try:
        loaded = set((ENGINE.sound_list() or {}).get("sounds") or [])
    except Exception:  # noqa: BLE001
        loaded = set()
    try:
        lps = loops.listing(LIBRARY)["loops"]
    except Exception:  # noqa: BLE001
        lps = []
    items = soundlib.build(LIBRARY, INSTLIB, lps, loaded)
    # 0.16: cuatro estados por sonido (catálogo → descargado → cargado → suena)
    _, missing, ok = sound_states()
    for e in items:
        e["state"] = soundlab.state_of(e, loaded, missing, ok)
    return items


def sound_states():
    """(cargados en SuperDirt, los que dijo que no encuentra, si el motor suena) para los 4 estados."""
    try:
        sl = ENGINE.sound_list() or {}
        st = ENGINE.status()
    except Exception:  # noqa: BLE001
        return set(), set(), False
    ok = bool(st.get("superdirt_ready") and st.get("tidal_running")) or bool(st.get("simulation"))
    return set(sl.get("sounds") or []), set(sl.get("missing") or []), ok


def soundlab_cfg(cfg=None):
    sc = dict(DEFAULT_CONFIG["soundlab"])
    sc.update((cfg or load_config()).get("soundlab") or {})
    return sc


def song_counts():
    """Canciones por género en el índice (para activar CLaMP 3 por género)."""
    if not SONGS:
        return {}
    with SONGS.lock:
        rows = SONGS.db.execute("SELECT style, COUNT(*) n FROM songs GROUP BY style").fetchall()
    return {r["style"]: r["n"] for r in rows if r["style"]}


def not_playable(tracks):
    """Sonidos que usa la canción y que ahora no suenan (en el catálogo o descargados, sin cargar)."""
    loaded, missing, ok = sound_states()
    if not loaded:
        return []
    items = library_items()
    out = []
    for snd in sorted({w for t in tracks for w in songindex.sounds_of(t.get("code") or "")}):
        e = soundlib.find(items, snd)
        if e and soundlab.state_of(e, loaded, missing, ok) in ("catalog", "downloaded"):
            out.append(snd)
    return out


def critic_on(reply, sess, lang):
    """Si el crítico está encendido, cada opción lleva su nota (groove, armonía, forma) como pista."""
    tracks = [{"id": t.get("id"), "code": t.get("code"), "kind": t.get("kind"), "muted": t.get("muted")}
              for t in sess.get("tracks") or [] if isinstance(t, dict)]
    sc = sess.get("score") if isinstance(sess.get("score"), dict) else None
    for v in reply.get("variantes") or []:
        if isinstance(v, dict) and isinstance(v.get("cambios"), dict):
            v["critica"] = critic.judge(v["cambios"], tracks, sc, lang)


def apply_style_saves(reply, sess, en=False):
    """Lo que Maestro pide guardar en «Mis estilos» se guarda de verdad, y la confirmación la escribe la app.
    Si Maestro dice que ha guardado estilos sin pedirlo, se avisa de que no se ha guardado nada."""
    items = stylesave.parse_items(reply.pop("guardar_estilos", None))
    if items and MEMORY:
        opts = stylesave.recent_options(sess)
        genre = (sess.get("_memory_ctx") or memory_ctx(sess))["genre"]
        try:
            saved, errs = stylesave.save(MEMORY, sess, items, opts, genre)
        except Exception as e:  # noqa: BLE001
            saved, errs = [], [str(e)]
        reply["estilos_guardados"] = saved
        reply["mensaje"] = (str(reply.get("mensaje") or "").rstrip() + "\n\n" + stylesave.result_text(saved, errs, en)).strip()
    elif items or stylesave.claims_saved(reply.get("mensaje")):
        reply["mensaje"] = (str(reply.get("mensaje") or "").rstrip() + "\n\n" + stylesave.not_saved_text(en)).strip()
    return reply


def save_recipes(reply, lang):
    """Las recetas que combina Maestro van al recetario del alumno."""
    if not SOUNDS:
        return []
    mine = {r["id"]: r for r in SOUNDS.recipes()}
    saved = []
    for c in [reply.get("cambios")] + [v.get("cambios") for v in reply.get("variantes") or [] if isinstance(v, dict)]:
        for r in (c or {}).pop("recetas", None) or []:
            ids = [str(x) for x in r.get("de") or []][:2]
            src = [recipemod.BY_ID.get(i) or mine.get(i) for i in ids]
            if len(src) != 2 or not all(src):
                continue
            mode = {"capa": "layer", "mezcla": "blend", "intermedia": "morph"}.get(str(r.get("modo") or ""), str(r.get("modo") or "layer"))
            rec = recipemod.combine(src[0], src[1], mode)
            if r.get("nombre"):
                rec["name_es"] = rec["name_en"] = str(r["nombre"])[:60]
            rec["by"] = "maestro"
            saved.append(SOUNDS.save_recipe(rec))
    return saved


def instrument_listing():
    """La biblioteca de instrumentos tal y como la ve la interfaz (con los motores y Surge XT si están)."""
    try:
        sounds = (ENGINE.sound_list() or {}).get("sounds") or []
    except Exception:  # noqa: BLE001
        sounds = []
    st = synthengines.status(sounds)
    out = INSTLIB.listing({"mi": {"ready": st["mi"]["installed"]}, "surge": {"ready": st["surge"]["ready"]},
                           "vital": {"ready": st["vital"]["ready"]}})
    active = {v.get("name") for v in synthengines.vst_list(LIBRARY.dir)}
    extra = synthengines.surge_items() if st["surge"]["installed"] else []
    for it in extra:
        out["items"].append({**{k: it.get(k) for k in ("id", "cat", "es", "en", "src", "photo", "group", "tags", "voice", "sound", "extra")},
                             "kind": "engine", "engine": "surge", "installed": it["id"] in active, "program": True})
    for it in out["items"]:
        if it["kind"] == "engine" and it["id"] in ("surge", "vital"):
            it["installed"] = it["id"] in active
    for c in out["categories"]:
        c["n"] = sum(1 for i in out["items"] if i["cat"] == c["id"])
    out["engines"] = st
    out["photos"] = PHOTOS.meta()   # fotos de Wikimedia que has elegido tú (sustituyen a la de la categoría)
    return out


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=WEB_DIR, **kwargs)

    def end_headers(self):
        # La web (html, js, css) no se guarda en la caché del navegador: tras actualizar Tidal Studio
        # basta con recargar la página para ver lo nuevo (Safari guardaba los módulos .js viejos).
        if not self.path.startswith("/api/") and not self.path.startswith("/img/"):
            self.send_header("Cache-Control", "no-cache, must-revalidate")
        super().end_headers()

    def log_message(self, fmt, *args):  # menos ruido en la consola
        if "/api/status" not in (args[0] if args else ""):
            sys.stderr.write("[web] " + (fmt % args) + "\n")

    # ---------- utilidades ----------
    def _json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length).decode("utf-8"))
        except Exception:
            return {}

    def _local_only(self):
        # El estudio solo debe controlarse desde este ordenador
        host = self.client_address[0]
        if host not in ("127.0.0.1", "::1", "localhost") and not ARGS.allow_remote:
            self._json({"error": "Solo se permite acceso local"}, 403)
            return False
        if not ARGS.allow_remote:
            # anti DNS-rebinding: una web ajena puede resolver su dominio a 127.0.0.1 y leer la API como «mismo origen»;
            # su cabecera Host seguiría siendo la suya, así que solo se aceptan los nombres locales
            hh = (self.headers.get("Host") or "").strip().lower()
            hn = hh[1:hh.index("]")] if hh.startswith("[") and "]" in hh else hh.rsplit(":", 1)[0] if ":" in hh else hh
            if hn not in ("127.0.0.1", "localhost", "::1", ""):
                guard.STATS.event("blocked_host", hh)
                self._json({"error": "Host no permitido"}, 403)
                return False
        return True

    def _same_origin(self):
        # Leer y escribir archivos del ordenador: solo desde la propia web del estudio (ninguna otra
        # página abierta en el navegador puede pedirlo) y con JSON (que obliga al navegador a preguntar antes)
        origin = self.headers.get("Origin")
        if origin and urlparse(origin).hostname not in ("127.0.0.1", "localhost", "::1"):
            return False
        if origin and urlparse(origin).port != self.server.server_address[1]:
            return False
        return "application/json" in (self.headers.get("Content-Type") or "")

    def _origin_ok(self):
        origin = self.headers.get("Origin")
        if not origin:
            return True
        u = urlparse(origin)
        return u.hostname in ("127.0.0.1", "localhost", "::1") and u.port == self.server.server_address[1]

    def _err(self, msg, lang, status=400):
        es, _, en = str(msg).partition("|")
        return self._json({"error": en if lang == "en" and en else es}, status)

    def _chat(self, cfg, rcfg, req, data, msgs, sess):
        """Maestro con IA. Con la red de agentes encendida el router decide quién atiende: un especialista (prompt corto, su motor)
        o el Maestro de siempre (director general y reserva). Un solo camino por petición, nunca los dos a la vez."""
        last = next((str(m.get("content", "")) for m in reversed(msgs) if isinstance(m, dict) and m.get("role") == "user"), "")
        decision, extras = self._agent_route(cfg, sess, last)
        try:
            return self._chat_run(cfg, rcfg, req, data, msgs, sess, decision, extras, None)
        except AgentFallback as e:   # el especialista no pudo (motor, JSON, contexto): lo atiende Maestro, una sola vez
            return self._chat_run(cfg, rcfg, req, data, msgs, sess, {"who": "maestro", "reason": "fallback", "confidence": 0.0, "scores": {}},
                                  extras, (decision.get("specialist"), str(e)))

    def _agent_route(self, cfg, sess, last):
        """Router sin IA + atribución de quejas. Devuelve (decisión, extras para la respuesta)."""
        extras = {}
        decision = agents.route(last, sess, cfg)
        if not AGENTS or not agents.enabled(cfg) or sess.get("plan_paso"):
            return decision, extras
        try:
            att = AGENTS.attribute(last, sess, cfg)
            if att["complaint"] and att["best"]:
                if att["ask"]:   # no está claro quién fue: un chip de una pulsación
                    extras["agentes_pregunta"] = [{"id": c["id"], "role": c["role"], "text": c["text"], "tracks": c["tracks"]} for c in att["candidates"]]
                else:
                    prop = AGENTS.feedback(att["best"]["id"], "complaint", last, cfg)
                    extras["agentes_atribuido"] = {"id": att["best"]["id"], "role": att["best"]["role"], "engine": att["best"]["engine"], "confidence": att["confidence"]}
                    if att["best"]["role"] in agents.SPECIALISTS and decision["who"] != "specialist" and agents.settings(cfg)["roles"][att["best"]["role"]]["enabled"]:
                        sid = att["best"]["role"]   # lo arregla quien lo hizo
                        decision = {"who": "specialist", "reason": "attributed", "confidence": att["confidence"], "dept": agents.SPECIALISTS[sid]["dept"],
                                    "specialist": sid, "scores": {}, "engines": agents.role_engines(cfg, sid), "tracks": agents.director_tracks(sid, last, sess)}
                    if prop:
                        extras["agentes_propuesta"] = self._agent_handle_proposal(cfg, prop)
            else:
                AGENTS.accept_previous(cfg)
        except Exception as e:  # noqa: BLE001  la red nunca rompe el chat
            print(f"[agents] {e}")
        return decision, extras

    def _agent_handle_proposal(self, cfg, prop):
        """En modo «auto» se aplica y se avisa; en «propose» queda en la bandeja de Agentes."""
        if prop.get("auto") and AGENTS:
            AGENTS.resolve(prop["id"], "approved")
            update_config(lambda c: c.update(agentquality.apply_engine_change(c, prop["role"], prop["to"])), "R1" if prop.get("kind") == "try_local" else "R2", f"{prop['role']}: {prop['from']} -> {prop['to']}")
            out = {**prop, "status": "approved"}
        else:
            out = {**prop, "status": "pending"}
        if AT:
            AT.mirror_proposal(out)
        return out

    def _chat_run(self, cfg, rcfg, req, data, msgs, sess, decision, extras, fallback):
        """Maestro con IA: capas 2-6 del enrutador (índice, biblioteca, skills, LLM, validación)."""
        spec = decision.get("who") == "specialist"
        call = chat_completion
        schema_ok = True
        command = None
        last_user = next((m for m in reversed(msgs) if isinstance(m, dict) and m.get("role") == "user"), None)
        if last_user and str(last_user.get("content", "")).lstrip().startswith("/"):
            # /comando de un plugin: se cambia por su texto antes de enviarlo a la IA
            expanded, command = pluginset.expand_command(cfg, str(last_user.get("content", "")))
            if command:
                msgs = [dict(m, content=expanded) if m is last_user else m for m in msgs]
        tr = Trace(str(data.get("trace") or "")[:64], data.get("lang"))
        if fallback:
            tr.add("step", tr.L(f"El especialista «{fallback[0]}» no pudo ({fallback[1]}): lo atiende Maestro", f"Specialist «{fallback[0]}» couldn't ({fallback[1]}): Maestro takes over"))
        mc0 = dict(mcache.STATS)   # 0.27: aciertos de la caché de búsquedas web durante esta petición
        tracks = [t for t in sess.get("tracks") or [] if isinstance(t, dict)]
        sess["max_opciones"] = rcfg["max_candidates"]
        last = next((m.get("content", "") for m in reversed(msgs) if m.get("role") == "user"), "")
        # Capa 2: pistas de OTRAS canciones tuyas relacionadas (índice SQLite, sin LLM)
        if rcfg["layers"]["index"] and rcfg["index_hits"]:
            req.begin("index")
            try:
                rel, n = router.index_context(SONGS, last, str(sess.get("song_id") or ""), rcfg["index_hits"])
            except Exception:  # noqa: BLE001
                rel, n = [], 0
            sess["canciones_relacionadas"] = rel
            req.end("index", "pass" if n else "skip", hits=n, found=[router.preview(x, 160) for x in rel[:5]] or None)
            if n:
                tr.add("step", tr.L(f"Busco en tus canciones: {n} pistas relacionadas", f"Searching your songs: {n} related tracks"))
        else:
            req.end("index", "off")
        req.note("context", tracks=len(tracks), bpm=sess.get("bpm"), style=str(sess.get("style") or "") or None,
                 step=str(sess.get("step") or "") or None, song=router.preview(sess.get("name") or "", 40) or None)
        req.begin("library")
        tr.add("step", tr.L(f"Leo tu mensaje y tu canción: {len(tracks)} pistas, {sess.get('bpm') or '?'} bpm",
                            f"Reading your message and your song: {len(tracks)} tracks, {sess.get('bpm') or '?'} bpm"))
        if command:
            tr.add("step", tr.L(f"Comando /{command['plugin']}:{command['command']} → uso su texto como petición",
                                f"Command /{command['plugin']}:{command['command']} → using its text as the request"))
        try:
            if not rcfg["layers"]["loops"]:
                raise RuntimeError("off")
            sess["loops_lines"] = loops.for_maestro(LIBRARY, float(sess.get("bpm") or 120))
            if sess["loops_lines"]:
                tr.add("step", tr.L(f"Tienes {len(sess['loops_lines'])} loops largos analizados: se los paso con su tempo y su código",
                                    f"You have {len(sess['loops_lines'])} analysed long loops: passing them on with their tempo and code"))
        except Exception:  # noqa: BLE001
            sess["loops_lines"] = []
        # Lo que hay de verdad en el ordenador, leído ahora (no la lista que la web guardó hace rato)
        inv = None
        try:
            if not rcfg["layers"]["library"]:
                raise RuntimeError("off")
            inv = inventory.summary(LIBRARY, INSTLIB, ENGINE, synthengines.status, synthengines.vst_list)
            sess["inventario"] = inventory.maestro_text(inv)
            sess["samples"] = [{"name": x["name"], "type": x["type"], "n": x["n"]} for x in inv["samples"]]
            nuevos = [x["name"] for x in inv["samples"] if x["nuevo"]] + [x["id"] for x in inv["instrumentos"] if x["nuevo"]]
            tr.add("step", tr.L(f"Miro tu biblioteca: {len(inv['samples'])} samples y {len(inv['instrumentos'])} instrumentos"
                                + (f" (nuevos: {', '.join(nuevos[:6])})" if nuevos else ""),
                                f"Checking your library: {len(inv['samples'])} samples and {len(inv['instrumentos'])} instruments"
                                + (f" (new: {', '.join(nuevos[:6])})" if nuevos else "")))
        except Exception:  # noqa: BLE001
            inv = None
        try:
            if not rcfg["layers"]["library"]:
                raise RuntimeError("off")
            sess["instrument_lines"] = instlib.maestro_lines(INSTLIB, last, with_mine=inv is None)
        except Exception:  # noqa: BLE001
            sess["instrument_lines"] = []
        if rcfg["layers"]["library"]:
            req.end("library", "pass", hits=(len(inv["samples"]) + len(inv["instrumentos"])) if inv else 0)
        else:
            req.end("library", "off")
        slc = soundlab_cfg(cfg)
        sess["preguntas"] = slc.get("questions") or "sometimes"
        sess["detalle"] = slc.get("detail") or "short"   # respuestas cortas (por defecto) o detalladas
        try:
            sess["recetas"] = recipemod.maestro_text(SOUNDS.recipes() if SOUNDS else [], data.get("lang") == "en")
            sess["no_suenan"] = not_playable(tracks)
        except Exception:  # noqa: BLE001
            sess["no_suenan"] = []
        if MEMORY:
            try:
                mctx = sess.get("_memory_ctx") or memory_ctx(sess)
                mems = MEMORY.relevant(mctx["song_id"], mctx["course"], mctx["genre"], text=last)
                n_mem = MEMORY.stats().get("approved")
                cases = MEMORY.cases_for(last, mctx["genre"])
                req.note("memories", sent=[{"id": m["id"], "scope": m["scope"], "why": m.get("_why"), "score": m.get("_score"),
                                            "text": router.preview(m["text"], 70)} for m in mems],
                         budget_tokens=memorymod.BUDGET_TOKENS, candidates=n_mem)
                req.note("cases", sent=[{"id": c["id"], "title": router.preview(c.get("title") or c["problem"], 70), "score": c.get("_score")}
                                        for c in cases])
                est = sess.get("estilo") if isinstance(sess.get("estilo"), dict) else {}
                style = MEMORY.style(str(est.get("id") or "")) if est.get("id") else None
                sess["memoria"] = memorymod.maestro_text(mems, cases, style, str(est.get("modo") or ""))
                if mems or cases or style:
                    tr.add("step", tr.L(f"Recuerdo {len(mems)} cosa(s) tuya(s)" + (f" y {len(cases)} caso(s) parecido(s)" if cases else "")
                                        + (f"; estilo «{style['name']}»" if style else ""),
                                        f"Remembering {len(mems)} thing(s) about you" + (f" and {len(cases)} similar case(s)" if cases else "")
                                        + (f"; style «{style['name']}»" if style else "")))
                if sess.get("_noted"):
                    tr.add("step", tr.L(f"Apunto en tu memoria: «{sess['_noted'][0]['text'][:60]}»", f"Noting in your memory: «{sess['_noted'][0]['text'][:60]}»"))
            except Exception:  # noqa: BLE001
                sess["memoria"] = ""
        ps = plan_step(sess)
        if ps:
            tr.add("step", tr.L(f"Plan «{ps.get('titulo', '')}» · paso {int(ps.get('i') or 0) + 1} de {len(ps['pasos'])}",
                                f"Plan «{ps.get('titulo', '')}» · step {int(ps.get('i') or 0) + 1} of {len(ps['pasos'])}"))
        system, messages = build_messages(msgs, sess)
        if spec:   # red de agentes: prompt corto, solo las pistas de su director y el motor (o motores) del especialista
            sp = agents.SPECIALISTS[decision["specialist"]]
            _s, messages = build_messages(msgs[-4:], agents.role_session(sess, decision))
            system = agents.role_system(decision)
            call = agents.make_caller(cfg, decision, chat_completion,
                                      lambda c_, sy_, m_, mt_: agents.local_chat(c_, (sy_ + AT.few_shot(decision["specialist"])) if AT and isinstance(sy_, str) else sy_, m_, mt_, localmodel.RUNTIME),
                                      on_switch=lambda a_, b_, r_: tr.add("step", tr.L(f"Motor «{a_}» falló ({r_}): pruebo «{b_}»", f"Engine «{a_}» failed ({r_}): trying «{b_}»")))
            tr.add("step", tr.L(f"Lo atiende {sp['es']} ({agents.DEPARTMENTS[sp['dept']]['es']}) con «{decision['engines'][0]}»",
                                f"{sp['en']} ({agents.DEPARTMENTS[sp['dept']]['en']}) handles it with «{decision['engines'][0]}»"))
        elif agents.enabled(cfg):
            tr.add("step", tr.L(f"Lo atiende Maestro ({decision.get('reason')})", f"Maestro handles it ({decision.get('reason')})"))

        def _call(cfg_, system_, messages_, max_tokens=1500, on_event=None):
            """chat_completion, o el motor del especialista. Un fallo del especialista pasa el turno a Maestro (salvo cancelar)."""
            if not spec:
                return chat_completion(cfg_, system_, messages_, max_tokens=max_tokens, on_event=on_event)
            try:
                out = call(cfg_, system_, messages_, max_tokens=max_tokens, on_event=on_event)
            except LLMCancelled:
                raise
            except (LLMError, RuntimeError, OSError) as e_:
                raise AgentFallback(str(e_)[:80])
            if call.state["used"] and call.state["used"][-1] == "local":   # gratis: va a su capa, no al gasto de IA
                req.add_tokens("local_model", *localmodel.RUNTIME.last_usage)
            return out
        # En los pasos de un plan, las skills se eligen con la petición original: son las mismas en cada paso,
        # así el prompt no cambia y el proveedor lo reutiliza de su caché (más rápido y sin repetir trabajo)
        skill_query = str(ps.get("peticion") or last) if ps else last
        req.begin("skills")
        if rcfg["layers"]["skills"] and not spec:   # el especialista ya lleva su vocabulario en el prompt: sin skills
            stext, sk = skills_text(cfg, skill_query, sess)
            whole = sk[2] if sk else 0
            km = sk[3] if sk else {}
            req.end("skills", "pass" if sk and sk[1] else "skip", hits=len(sk[1]) if sk else 0,
                    chars=len(stext), whole_chars=whole if skill_mode(cfg) != "whole" else None,
                    sections=sum(x.get("sections") or 0 for x in sk[1]) if sk else 0,
                    parents=sum(x.get("parents") or 0 for x in sk[1]) if sk else 0,
                    tokens_est=km.get("tokens_est"), engine=km.get("engine"), fallback=km.get("fallback"),
                    generation=km.get("generation"),
                    trace=[{"skill": x["name"], **t} for x in sk[1] for t in x.get("trace") or []][:24] if sk else [],
                    note=skill_mode(cfg) + (" · " + str(km["fallback"])[:80] if km.get("fallback") else ""))
        else:
            stext, sk = "", None
            req.end("skills", "off")
        if sk:   # lo que se envió (con su puntuación) y por qué no se envió nada
            km = sk[3] or {}
            req.note("skills", sent=[{"id": t["id"], "skill": x["name"], "file": t["file"], "heading": t["heading"],
                                      "lines": t["lines"], "score": t["score"], "tokens": t.get("tokens"), "reason": t.get("reason"),
                                      "parents": t.get("parents"), "explain": t.get("explain"), "snippet": t.get("snippet")}
                                     for x in sk[1] for t in x.get("trace") or []],
                     top_score=km.get("top_score"), floor=km.get("abs_floor"), below_floor=km.get("below_floor"), floor_bypassed=km.get("floor_bypassed"),
                     tokens_est=km.get("tokens_est"), dropped=km.get("dropped"), candidates=km.get("candidates"),
                     terms=km.get("terms"), groups=km.get("groups"), domain=km.get("domain"), roles=km.get("roles"),
                     genres=km.get("genres"), tasks=km.get("tasks"), budget_tokens=km.get("budget_tokens"))
        elif rcfg["layers"]["skills"]:
            req.note("skills", sent=[], below_floor=True, reason="no skill matched")
        system = [with_lang(system, data.get("lang")), stext]
        if sk:
            active, loaded = sk[0], sk[1]
            names = [x["name"] + (f" (+{', '.join(r.split('/')[-1] for r in x['refs'])})" if x["refs"] else "")
                     + (tr.L(" · siempre", " · always") if x.get("pinned") else "") for x in loaded]
            tr.add("step", tr.L(f"Elijo skills entre {len(active)}: ", f"Picking skills out of {len(active)}: ")
                   + (", ".join(names) if names else tr.L("ninguna encaja", "none match")))
        tr.add("step", tr.L(f"Pregunto a {provider_label(cfg)}…", f"Asking {provider_label(cfg)}…"))
        def _ev(kind, text):
            if kind == "cache":
                tr.add("step", tr.L(f"Reutilizo {text} tokens de instrucciones y skills que ya tenía en caché",
                                    f"Reusing {text} tokens of instructions and skills already cached"))
            else:
                tr.add(kind, text)
        llmmod.set_cancel(tr.cancel)
        llmmod.set_json_mode(True)       # 0.38: salida estructurada (JSON mode) donde el proveedor la tiene
        llmmod.take_usage()
        req.begin("llm")
        try:
            try:
                auto_tokens = 1800 if ps else (3500 if variants_on(sess) or plan_on(sess) else 1800)
                raw = _call(cfg, system, messages, max_tokens=rcfg["max_tokens"] or auto_tokens,
                                      on_event=_ev if tr.id else None)
                u = llmmod.take_usage()
                req.add_usage("llm", u)
                req.end("llm", "hit", note=provider_label(cfg))
            except LLMTimeout as e:
                # Demasiado grande para una sola respuesta: se propone hacerlo por pasos (o reintentar solo este paso)
                tr.add("step", tr.L("La IA ha tardado demasiado", "The AI took too long"))
                return self._json({"error": str(e), "timeout": True, "plan_paso": bool(ps),
                                   "seconds": tr.public()["seconds"]}, 504)
            except LLMCancelled:
                req.detail("llm", cancelled=True)    # 0.35.1: cancelada = no a tiempo (goodput)
                return self._json({"error": "Cancelado", "cancelled": True}, 409)
            if tr.cancel.is_set():  # canceló justo cuando llegaba la respuesta: no se descarga nada
                req.detail("llm", cancelled=True)
                return self._json({"error": "Cancelado", "cancelled": True}, 409)
            # Capa de esquema: valida el JSON; si falla, reparación indulgente y, si hace falta, se le pide a la IA que lo corrija
            req.begin("schema")
            errs, repaired = check_reply(raw)
            tries = 0
            max_repairs = providers.repairs(cfg)   # 0.38: un modelo local lento solo tiene una reparación
            while errs and tries < (0 if spec else max_repairs) and not tr.cancel.is_set():
                tries += 1
                tr.add("step", tr.L(f"Formato inválido ({'; '.join(errs[:2])}): se lo pido corregido a la IA ({tries}/{max_repairs})",
                                    f"Invalid format ({'; '.join(errs[:2])}): asking the AI to fix it ({tries}/{max_repairs})"))
                try:
                    raw2 = _call(cfg, system, messages + [{"role": "assistant", "content": raw[:6000]},
                                                                    {"role": "user", "content": repair_prompt(errs)}],
                                           max_tokens=rcfg["max_tokens"] or auto_tokens, on_event=_ev if tr.id else None)
                    u = llmmod.take_usage()
                    req.add_usage("llm", u)
                except (LLMTimeout, LLMCancelled):
                    break
                raw = raw2
                errs, repaired = check_reply(raw)
            if spec and errs and not tr.cancel.is_set():   # JSON inválido: un solo reintento con el siguiente motor; si no, Maestro
                if call.escalate("JSON inválido"):
                    raw = _call(cfg, system, messages, max_tokens=rcfg["max_tokens"] or auto_tokens, on_event=_ev if tr.id else None)
                    errs, repaired = check_reply(raw)
                if errs:
                    schema_ok = False
                    raise AgentFallback("JSON inválido")
            req.end("schema", "error" if errs else "pass",
                    retries=tries, repaired=bool(repaired) or None, errors=errs[:3] or None,
                    note=("texto plano (sin JSON)" if errs else f"corregido con {tries} reintento(s)" if tries else "reparado sin reintento" if repaired else "JSON válido"))
            more = (_extract_json(raw) or {}).get("mas_skills") if sk and skill_mode(cfg) != "whole" else None
            if isinstance(more, list) and more:
                # Skills a la carta: Maestro pide una sección que no le mandé. Se la mando y pregunto otra vez (una sola vez).
                got, extra_text = skillset.sections_for(cfg, more)
                if extra_text:
                    tr.add("step", tr.L(f"Maestro pide {len(got)} sección(es) más de las skills: {', '.join(got)}",
                                        f"Maestro asks for {len(got)} more skill section(s): {', '.join(got)}"))
                    stext += extra_text
                    system = [system[0], stext]
                    req.end("skills", "pass", chars=len(stext), extra=len(got))
                    raw = _call(cfg, system, messages, max_tokens=rcfg["max_tokens"] or auto_tokens,
                                          on_event=_ev if tr.id else None)
                    u = llmmod.take_usage()
                    req.add_usage("llm", u)
                    for g in got:   # lo pedido cuenta como cargado (y se ve en el chat)
                        name, _, sec = g.partition(":")
                        cur = next((x for x in sk[1] if x["name"] == name), None)
                        if not cur:
                            cur = {"name": name, "refs": [], "sections": 0, "pinned": False, "score": 0}
                            sk[1].append(cur)
                        cur["sections"] = (cur.get("sections") or 0) + 1
                        cur["asked"] = cur.get("asked", []) + [sec]
            tr.add("step", tr.L("Respuesta recibida: aplico los cambios", "Answer received: applying the changes"))
            reply = parse_reply(raw)
            if spec and agents.needs_context(_extract_json(raw)):
                raise AgentFallback("pide más contexto")
            # Widgets (components.py): cada control se valida contra su esquema; si falla, UNA corrección a la IA y, si sigue mal,
            # su texto de reserva (nunca se descarta en silencio; el recuento sale en Ajustes › Agentes)
            w_bad = [] if reply.get("raw") else components.validate_controls(reply.get("controles"), components.track_ids(sess, reply))
            w_events, w_fixed = [], False
            if w_bad:
                if not spec and not tr.cancel.is_set():
                    tr.add("step", tr.L(f"Control inválido ({'; '.join(w_bad[0]['errors'][:1])}): se lo pido corregido a la IA",
                                        f"Invalid control ({'; '.join(w_bad[0]['errors'][:1])}): asking the AI to fix it"))
                    try:
                        raw2 = _call(cfg, system, messages + [{"role": "assistant", "content": raw[:6000]},
                                                              {"role": "user", "content": components.repair_prompt(w_bad)}],
                                     max_tokens=rcfg["max_tokens"] or auto_tokens, on_event=_ev if tr.id else None)
                        req.add_usage("llm", llmmod.take_usage())
                        if not check_reply(raw2)[0]:
                            reply2 = parse_reply(raw2)
                            if not components.validate_controls(reply2.get("controles"), components.track_ids(sess, reply2)):
                                raw, reply, w_fixed = raw2, reply2, True
                    except (LLMTimeout, LLMCancelled):
                        pass
                    components.note_repair(w_bad, w_fixed)
                if not w_fixed:
                    w_fb = components.apply_fallbacks(reply, components.track_ids(sess, reply), data.get("lang") or "es")
                    for f in w_fb:
                        tr.add("step", tr.L(f"Control «{f['tipo']}» inválido: lo enseño como texto", f"Control «{f['tipo']}» is invalid: showing it as text"))
                        w_events.append({"event": "widget_fallback", "component": f["tipo"], "errors": f["errors"][:3], "text": f["text"]})
                req.note("widgets", invalid=len(w_bad), repaired=w_fixed or None, fallbacks=0 if w_fixed else len(w_bad))
            # Etapa 2 (realidad): parámetros inventados / código roto → se repite una vez con la IA; rangos y enlaces se arreglan solos
            req.begin("reality")
            r_issues, r_tries = ([] if reply.get("raw") else reality.find_issues(reply)), 0
            if r_issues and not tr.cancel.is_set():
                r_tries = 1
                tr.add("step", tr.L(f"Datos dudosos ({'; '.join(r_issues[:2])}): se lo pido corregido a la IA",
                                    f"Doubtful data ({'; '.join(r_issues[:2])}): asking the AI to fix it"))
                try:
                    raw2 = _call(cfg, system, messages + [{"role": "assistant", "content": raw[:6000]},
                                                                    {"role": "user", "content": reality.retry_prompt(r_issues)}],
                                           max_tokens=rcfg["max_tokens"] or auto_tokens, on_event=_ev if tr.id else None)
                    u = llmmod.take_usage()
                    req.add_usage("llm", u)
                    if not check_reply(raw2)[0]:
                        raw, reply = raw2, parse_reply(raw2)
                except (LLMTimeout, LLMCancelled):
                    pass
            urls_ok = [u for mm in msgs if isinstance(mm, dict) and mm.get("role") == "user"
                       for u in re.findall(r"https?://[^\s)\]>\"']+", str(mm.get("content") or ""))]
            rc = reality.fix_reply(reply, urls_ok) if not reply.get("raw") else {}
            fixed = sum(rc.get(k, 0) for k in ("clamped", "params_removed", "urls_removed", "bad_code"))
            req.end("reality", "blocked" if fixed or r_tries else "pass", retries=r_tries or None, checked=rc.get("checked"),
                    clamped=rc.get("clamped") or None, params_removed=rc.get("params_removed") or None,
                    urls_removed=rc.get("urls_removed") or None, bad_code=rc.get("bad_code") or None,
                    note=(f"{fixed} arreglo(s)" if fixed else "") + (f", {r_tries} reintento" if r_tries else "") or "datos reales")
            _score_reply(reply, sess)
            req.begin("validate")
            blocked = router.validate(reply, sess, rcfg["max_candidates"])
            req.end("validate", "blocked" if blocked else "pass", hits=len(blocked), note=", ".join(blocked) or None)
            if blocked:
                tr.add("step", tr.L(f"Candados: descarto lo que tocaba {', '.join(blocked)}", f"Locks: dropping what touched {', '.join(blocked)}"))
                reply["bloqueado"] = blocked
            if reply.get("descargar") and fetch_on(sess):
                reply["descargas"] = fetch_samples(cfg, reply, sess, tr)
            loops.fix_reply(LIBRARY, reply, float(sess.get("bpm") or 120))
            try:
                new_recipes = save_recipes(reply, data.get("lang"))
            except Exception:  # noqa: BLE001
                new_recipes = []
            if new_recipes:
                reply["recetas_nuevas"] = new_recipes
                tr.add("step", tr.L(f"Guardo {len(new_recipes)} receta(s) nueva(s) en tu recetario", f"Saving {len(new_recipes)} new recipe(s) to your recipe book"))
            if slc.get("critic") and reply.get("variantes"):
                critic_on(reply, sess, data.get("lang"))
            # Instrumentos de la biblioteca que usa Maestro: los pequeños se descargan ya
            def _ilog(item):
                name = tr.L(item["es"], item["en"])
                tr.add("step", {"descargado": tr.L(f"Descargo el instrumento «{name}» ({item['mb']} MB) de la biblioteca", f"Downloading the «{name}» instrument ({item['mb']} MB) from the library"),
                                "permiso": tr.L(f"«{name}» pesa {item['mb']} MB: te pido permiso antes de descargarlo", f"«{name}» is {item['mb']} MB: asking before downloading it"),
                                "error": tr.L(f"No he podido descargar «{name}»: {item.get('error')}", f"Couldn't download «{name}»: {item.get('error')}")}.get(item["estado"], ""))
            try:
                inst_items = instlib.auto_install(INSTLIB, reply, _ilog)
            except Exception:  # noqa: BLE001
                inst_items = []
            if inst_items:
                reply["instrumentos"] = inst_items
        finally:
            llmmod.set_cancel(None)
            llmmod.set_json_mode(False)
            tr.finish()
            try:
                lyr = req.layers.get("llm") or {}
                hits_, miss_ = mcache.STATS["hits"] - mc0["hits"], mcache.STATS["misses"] - mc0["misses"]
                if hits_ or miss_:
                    req.note("cache", name="web lookups", hits=hits_, misses=miss_)
                if lyr.get("calls"):
                    cached_ = int(lyr.get("cached") or 0)
                    req.note("llm", calls=lyr["calls"], tokens_in=lyr.get("tokens_in"), tokens_out=lyr.get("tokens_out"),
                             prompt_cache_reused=cached_, prompt_cache_new=max(0, int(lyr.get("tokens_in") or 0) - cached_),
                             asked_more=[g for x in (sk[1] if sk else []) for g in x.get("asked", [])] or None)
            except Exception:  # noqa: BLE001  el rastro nunca rompe el chat
                pass
        if sess.get("_noted"):
            reply["memoria_nueva"] = sess["_noted"]
        try:   # eventos con nombres de AG-UI (tools.py): el modelo interno; todavía sin SSE
            w_events.insert(0, {"event": "a2ui", "messages": components.to_a2ui(reply.get("controles"), sess, data.get("lang") or "es")})
            reply["eventos"] = toolset.reply_events(reply, thread_id=str(data.get("trace") or ""), widgets=[w for w in w_events if w.get("messages") or w.get("component")])
        except Exception:  # noqa: BLE001  los eventos nunca rompen el chat
            pass
        apply_style_saves(reply, sess, data.get("lang") == "en")
        try:   # 0.38.2: cuántos tokens de la salida de Claude son código y cuántos texto (estimado)
            sp = outsplit.split(reply, (req.layers.get("llm") or {}).get("tokens_out"))
            if sp:
                req.detail("llm", **sp)
        except Exception:  # noqa: BLE001  el rastro nunca rompe el chat
            pass
        agent_info = self._agent_record(cfg, decision, call if spec else None, req, last, reply, sess, schema_ok)
        if AT and (req.layers.get("llm") or {}).get("calls"):   # Autotune: una fila pequeña por respuesta remota (para aprender recetas y ejemplos)
            AT.learn.observe(req.id, last, sess, reply, data.get("lang"), role=decision.get("specialist") if spec else None, remote=True)
        return self._json({**reply, **extras, **({"agente": agent_info} if agent_info else {}), "skills": skills_report(sk, raw), "monitor": req.id,
                           **({"command": command} if command else {}),
                           **({"trace": tr.public()} if tr.id else {})})

    def _autotune_get(self, path, q):
        """GET /api/autotune… → (json, http) o None si la ruta no es de este bloque (la etapa A sigue sirviendo /versions)."""
        one = lambda k, d="": (q.get(k) or [d])[0]  # noqa: E731
        if path == "/api/autotune":
            return AT.status(), 200
        if path == "/api/autotune/cards":
            return AT.cards(quiet=one("quiet") in ("1", "true"), deliver=one("deliver") in ("1", "true")), 200
        if path == "/api/autotune/history":
            return AT.history(one("page", "1"), one("per", "20")), 200
        if path == "/api/autotune/health":
            return AT.health(int(one("days", "30") or 30)), 200
        if path == "/api/autotune/ladder":
            return AT.ladder(), 200
        if path == "/api/autotune/recipes":
            return AT.recipes_view(), 200
        if path == "/api/autotune/registry":
            return AT.registry(), 200
        m_ = re.fullmatch(r"/api/autotune/versions/(\d+)/impact", path)
        if m_:
            r_ = M_impact(int(m_.group(1)), one("vs"))
            return (r_, 200) if r_ else ({"error": "unknown version"}, 404)
        return None

    def _autotune_post(self, path, data):
        if path == "/api/autotune/config":
            return AT.set_config(data)
        if path == "/api/autotune/run":
            return AT.run_request(bool(data.get("force"))), 200
        if path == "/api/autotune/change":
            return AT.act(str(data.get("id") or ""), str(data.get("action") or ""), data.get("days") or 0, data.get("target"))
        if path == "/api/autotune/versions/label":
            return AT.set_label(int(data.get("n") or 0), str(data.get("label") or ""))
        if path == "/api/autotune/undo-all":
            return AT.undo_all()
        if path == "/api/autotune/reset":
            return AT.reset_to_recommended(data.get("key") or None)
        if path == "/api/autotune/registry":
            return AT.registry_set(str(data.get("key") or ""), data.get("value"))
        if path == "/api/autotune/feedback":
            return AT.feedback(str(data.get("request_id") or ""), str(data.get("signal") or ""))
        if path == "/api/autotune/ack":
            return AT.ack()
        return None

    def _agents_post(self, path, data):
        """/api/agents/config · /feedback · /attribute · /proposal · /reset (0.35)."""
        cfg = load_config()
        if path == "/api/agents/config":
            cur = dict(cfg.get("agents") or {})
            for k in ("enabled", "profile", "min_confidence"):
                if k in data:
                    cur[k] = data[k]
            if isinstance(data.get("learning"), dict):
                cur["learning"] = {**(cur.get("learning") or {}), **data["learning"]}
            if isinstance(data.get("roles"), dict):
                roles = dict(cur.get("roles") or {})
                for sid, r in data["roles"].items():
                    if sid in agents.SPECIALISTS and isinstance(r, dict):
                        roles[sid] = {**(roles.get(sid) or {}), **{k: r[k] for k in ("enabled", "engines", "max_tokens") if k in r}}
                cur["roles"] = roles
            if data.get("apply_profile"):   # un perfil de un clic reemplaza los cambios por rol
                cur["roles"] = {sid: {k: v for k, v in r.items() if k != "engines"} for sid, r in (cur.get("roles") or {}).items()}
            eff = agents.settings({"agents": cur})   # valida y recorta; se guarda solo lo que se aparta de lo recomendado
            keep = {}
            for sid, r in eff["roles"].items():
                if r["engines"] or not r["enabled"] or r["max_tokens"]:
                    keep[sid] = {"enabled": r["enabled"], **({"engines": r["engines"]} if r["engines"] else {}),
                                 **({"max_tokens": r["max_tokens"]} if r["max_tokens"] else {})}
            cfg["agents"] = {"enabled": eff["enabled"], "profile": eff["profile"], "min_confidence": eff["min_confidence"],
                             "learning": eff["learning"], "roles": keep}
            save_keys(cfg, ["agents"], "user", "agents settings")
            return self._json(agents_public(cfg))
        if path == "/api/agents/reset":
            sid = str(data.get("role") or "")
            cur = dict(cfg.get("agents") or {})
            if sid in agents.SPECIALISTS:
                roles = dict(cur.get("roles") or {})
                roles.pop(sid, None)
                cur["roles"] = roles
            else:
                cur = {"enabled": bool(cur.get("enabled")), "profile": "balanced"}
            cfg["agents"] = cur
            save_keys(cfg, ["agents"], "reset", f"agents reset {sid or 'all'}")
            return self._json(agents_public(cfg))
        if not AGENTS:
            return self._json({"error": "Sin disco escribible"}, 503)
        if path == "/api/agents/feedback":
            prop = AGENTS.feedback(str(data.get("event_id") or ""), str(data.get("kind") or ""), str(data.get("text") or ""), cfg)
            return self._json({"ok": True, "proposal": self._agent_handle_proposal(cfg, prop) if prop else None})
        if path == "/api/agents/attribute":   # el alumno pulsó el chip «¿te refieres a…?»
            eid, text = str(data.get("event_id") or ""), str(data.get("text") or "")
            AGENTS.confirm_attribution(text, eid)
            prop = AGENTS.feedback(eid, "complaint", text, cfg)
            return self._json({"ok": True, "proposal": self._agent_handle_proposal(cfg, prop) if prop else None})
        if path == "/api/agents/proposal":
            act = str(data.get("action") or "")
            res = AGENTS.resolve(str(data.get("id") or ""), {"approve": "approved", "dismiss": "dismissed", "revert": "reverted"}.get(act, ""))
            if not res:
                return self._json({"error": "Propuesta no encontrada"}, 404)
            if act == "approve":
                update_config(lambda c: c.update(agentquality.apply_engine_change(c, res["role"], res["to"])), "R1" if res.get("kind") == "try_local" else "R2", f"{res['role']}: {res['from']} -> {res['to']}")
            elif act == "revert":
                update_config(lambda c: c.update(agentquality.apply_engine_change(c, res["role"], res["from"])), "undo", f"{res['role']}: back to {res['from']}")
            if AT:
                AT.sync_from_legacy(res["id"], res["status"])
            return self._json(agents_public(load_config()))
        return self._json({"error": "Ruta no encontrada"}, 404)

    def _agent_record(self, cfg, decision, caller, req, text, reply, sess, schema_ok):
        """Una fila por respuesta (quién la dio y con qué motor): base del monitor de calidad y de la atribución."""
        if not AGENTS:
            return None
        try:
            prov = agents.provenance(decision, caller, reply.get("cambios"), sess)
            lyr = req.layers.get("llm") or {}
            loc = req.layers.get("local_model") or {}
            eid = AGENTS.record(req.id, decision, caller, prov, text=text, tokens=(lyr.get("tokens_in"), lyr.get("tokens_out")), schema_ok=schema_ok,
                                ms=int((time.time() - req.t0) * 1000), free_tokens=(loc.get("tokens_in") or 0) + (loc.get("tokens_out") or 0), net=agents.enabled(cfg))
            if not eid or not agents.enabled(cfg):
                return None
            state = getattr(caller, "state", {}) if caller else {}
            used = (state.get("used") or ["maestro"])[-1]
            return {"id": eid, "who": decision.get("who"), "role": decision.get("specialist") or "maestro", "dept": decision.get("dept") or "maestro",
                    "engine": used, "escalated": bool(state.get("escalated")), "reason": decision.get("reason"), "tracks": [r["track"] for r in prov]}
        except Exception as e:  # noqa: BLE001
            print(f"[agents] {e}")
            return None

    def _score(self, path, data):
        """Partitura (release 0.15): MusicXML de ida y vuelta y traducción entre partitura y Tidal."""
        lang = data.get("lang")
        try:
            if path == "/api/score/xml":
                sc = scoremod.normalize(data.get("score")) or scoremod.empty_score()
                return self._json({"xml": scoremod.to_musicxml(sc, str(data.get("title") or ""))})
            if path == "/api/score/parse":
                return self._json({"score": scoremod.to_json(scoremod.from_musicxml(str(data.get("xml") or "")))})
            if path == "/api/score/render":
                # Una partitura (p. ej. editada en MuseScore) → el código de cada pista que sale de ella
                sc = scoremod.normalize(data.get("score")) or scoremod.empty_score()
                return self._json({"tracks": [{"id": p["track"], "part": p["id"], "role": p["role"], "name": p["name"], "code": scoremod.part_to_tidal(p)}
                                              for p in sc["parts"] if p.get("track")]})
            if path == "/api/score/from-tidal":
                code = str(data.get("code") or "")
                bars = scoremod.tidal_to_bars(code, str(data.get("meter") or "4/4"))
                if bars is None:
                    return self._json({"bars": None})
                sound, fx = scoremod.fx_of(code)
                part = scoremod.new_part("x", "", "melodia", None, sound, bars, fx)
                return self._json({"bars": scoremod.part_json(part)["bars"], "sound": sound, "fx": fx})
        except (ValueError, ET_ParseError) as e:
            msg = str(e)
            return self._json({"error": msg if lang != "en" else f"Couldn't read the score: {msg}"}, 400)
        return self._json({"error": "Ruta no encontrada"}, 404)

    # ---------- 0.16: sonidos que aprenden ----------
    def _soundlab_status(self):
        cfg = load_config()
        slc = soundlab_cfg(cfg)
        items = library_items()
        loaded, missing, ok = sound_states()
        states = {k: 0 for k in soundlab.STATES}
        for e in items:
            if e["kind"] not in ("loop",):
                states[soundlab.state_of(e, loaded, missing, ok)] += 1
        return {"settings": slc, "sources": soundlab.sources(LIBRARY.dir, items, slc.get("packs"), STEMS_DIR),
                "job": ANALYZER.status() if ANALYZER else None, "stats": SOUNDS.stats() if SOUNDS else None,
                "states": states, "engine_ok": ok, "audio_tools": audioimport.status().get("ready", False),
                "clamp": clamp.status(audioimport.TOOLS, song_counts(), int(slc.get("clamp_min") or 10), bool(slc.get("clamp_auto"))),
                "recipes": {"builtin": recipemod.BUILTIN, "mine": SOUNDS.recipes() if SOUNDS else []}}

    # ------------------------------------------------------------ 0.18: memoria, estilos, casos y almacenamiento
    def _memory_status(self):
        cfg = load_config()
        with _backup_lock:
            bk = {k: v for k, v in _backup.items() if k != "timer"}
        return {"settings": memory_cfg(cfg), "memories": MEMORY.memories() if MEMORY else [], "stats": MEMORY.stats() if MEMORY else {},
                "sync": MEMORY.sync_states() if MEMORY else {},
                "cases": MEMORY.cases() if MEMORY else [], "github": github.configured(cfg), "github_where": github.where(cfg),
                "backup": bk, "styles_list": midigen.styles_list()}

    def _memory_get(self, path):
        if path == "/api/storage":
            return self._json(storage.scan(storage_paths(), storage_counts()))
        if not MEMORY:
            return self._json({"error": "Sin carpeta de datos|No data folder"}, 500)
        if path == "/api/memory":
            try:
                learn_picks()
            except Exception:  # noqa: BLE001
                pass
            return self._json(self._memory_status())
        if path == "/api/memory/log":
            return self._json({"log": MEMORY.log()})
        if path == "/api/learning":
            return self._json(MEMORY.lab(require_approval=not bool(memory_cfg(load_config()).get("auto_approve"))))
        if path == "/api/memory/sync":
            try:
                r = sync_compare()
            except github.GitHubError as e:
                return self._json({"error": str(e)}, 502)
            if r.get("skipped"):
                return self._json({"error": "GitHub no está conectado|GitHub isn't connected"}, 400)
            return self._json(r)
        if path == "/api/styles":
            return self._json({"styles": MEMORY.styles(), "github": github.configured(load_config()), "genres": midigen.styles_list()})

    def _memory_post(self, path, data):
        lang = data.get("lang") or "es"
        if path == "/api/storage/delete":
            gid, item = str(data.get("id") or ""), (str(data["item"]) if data.get("item") else None)
            hooks = {"clear_index": lambda: SONGS and SONGS.clear_index(),
                     "clear_features": lambda: SOUNDS and SOUNDS.clear_features(),
                     "remove_instrument": INSTLIB.remove,
                     "remove_sound": lambda n: (LIBRARY.delete(n), ENGINE.free_sample(safe_name(n)) if hasattr(ENGINE, "free_sample") else None)}
            try:
                r = storage.delete(storage_paths(), gid, item, hooks)
            except KeyError:
                return self._err("No existe|Not found", lang, 404)
            except (ValueError, SampleError) as e:
                return self._err(str(e), lang)
            return self._json({**r, "storage": storage.scan(storage_paths(), storage_counts())})
        if not MEMORY:
            return self._err("Sin carpeta de datos|No data folder", lang, 500)
        cfg = load_config()
        mc = memory_cfg(cfg)
        try:
            if path == "/api/memory/settings":
                cur = cfg.get("memory") or {}
                for k in ("auto_approve", "observe_chat", "learn_picks", "backup"):
                    if k in data:
                        cur[k] = bool(data[k])
                cfg["memory"] = {**DEFAULT_CONFIG["memory"], **cur}
                save_keys(cfg, ["memory"], "user", "memory settings")
                return self._json(self._memory_status())
            if path == "/api/memory/add":
                MEMORY.add(data.get("text"), data.get("scope") or "global", data.get("scope_key") or "", source="manual", by="user")
            elif path == "/api/memory/status":
                MEMORY.set_status(int(data.get("id")), str(data.get("status")))
            elif path == "/api/memory/edit":
                MEMORY.edit(int(data.get("id")), data.get("text"), data.get("scope"), data.get("scope_key"))
            elif path == "/api/memory/merge":
                MEMORY.merge(int(data.get("keep")), int(data.get("drop")))
            elif path == "/api/memory/delete":
                MEMORY.delete(int(data.get("id")))
            elif path == "/api/memory/revert":
                MEMORY.revert(int(data.get("log_id")))
                return self._json({**self._memory_status(), "log": MEMORY.log()})
            elif path == "/api/memory/backup":
                r = backup_now()
                if r.get("error"):
                    return self._err(r["error"], lang, 502)
                if r.get("skipped"):
                    return self._err("Conecta GitHub y activa la copia|Connect GitHub and turn the backup on", lang)
            elif path == "/api/memory/import":
                link = str(data.get("link") or "").strip()
                if not link:
                    return self._err("Pega el enlace de su repositorio|Paste the link to their repository", lang)
                files = github.fetch_memory(cfg, link)
                remote, bad = MEMORY.parse_remote(files, "tidal-studio")
                who = re.sub(r"^(?:https?://)?(?:www\.)?github\.com/", "", link).split("/")[0]
                got = MEMORY.import_shared(remote, who)
                return self._json({**self._memory_status(), "imported": got, "errors": bad[:5]})
            elif path == "/api/cases/add":
                MEMORY.add_case(data)
            elif path == "/api/cases/delete":
                MEMORY.delete_case(int(data.get("id")))
            elif path == "/api/styles/save":
                st = data.get("style") if isinstance(data.get("style"), dict) else memorymod.style_from_song(
                    data.get("song") or {}, data.get("name"), data.get("genre") or "", data.get("description") or "",
                    keep_literal=data.get("literal", True) is not False)
                return self._json({"style": MEMORY.save_style(st), "styles": MEMORY.styles()})
            elif path == "/api/styles/delete":
                MEMORY.delete_style(str(data.get("id")))
                return self._json({"styles": MEMORY.styles()})
            elif path == "/api/styles/transform":
                st = MEMORY.style(str(data.get("id")))
                if not st:
                    return self._err("No existe ese estilo|That style doesn't exist", lang, 404)
                ens = {str(k): str(v) for k, v in (data.get("ensemble") or {}).items() if v}
                return self._json(memorymod.transform(st, str(data.get("genre") or ""), data.get("bpm"), str(data.get("key") or ""),
                                                      ens, int(data.get("seed") or 1), lang))
            elif path == "/api/styles/literal":
                st = MEMORY.style(str(data.get("id")))
                if not st or not st.get("literal"):
                    return self._err("Este estilo no guarda una copia literal|This style keeps no literal copy", lang, 404)
                MEMORY.log_literal(st["id"], st.get("from_song", ""))
                return self._json({"bpm": st["bpm"], "tracks": st["literal"], "name": st["name"]})
            elif path == "/api/styles/share":
                st = MEMORY.style(str(data.get("id")))
                if not st:
                    return self._err("No existe ese estilo|That style doesn't exist", lang, 404)
                if not github.configured(cfg):
                    return self._err("Conecta GitHub en Ajustes para compartir|Connect GitHub in Settings to share", lang)
                fpath = f"styles/{st['id']}.json"
                body = json.dumps(memorymod.shareable(st, bool(data.get("literal"))), ensure_ascii=False, indent=2)
                r = github.commit_files(cfg, {fpath: body}, f"Comparto mi estilo «{st['name']}» (Tidal Studio)")
                return self._json({**r, "url": github.share_url(cfg, fpath), "path": fpath})
            elif path == "/api/styles/import":
                got, errs = [], []
                for fp, txt in github.fetch_shared(cfg, str(data.get("link") or "")):
                    try:
                        raw = json.loads(txt)
                        st = memorymod.validate_style(raw)
                        st.pop("id", None)
                        st["source"] = "imported"
                        st["url"] = str(data.get("link") or "")[:200]
                        got.append(MEMORY.save_style(st))
                    except (ValueError, TypeError) as e:
                        errs.append(f"{fp}: {str(e).split('|')[0]}")
                if not got:
                    return self._err("No he encontrado ningún estilo válido|No valid style found" + (": " + "; ".join(errs[:3]) if errs else ""), lang)
                return self._json({"imported": got, "errors": errs, "styles": MEMORY.styles()})
            else:
                return self._err("No existe|Not found", lang, 404)
        except KeyError:
            return self._err("No existe|Not found", lang, 404)
        except github.GitHubError as e:
            return self._err(str(e), lang, 502)
        except (ValueError, TypeError) as e:
            return self._err(str(e), lang)
        return self._json(self._memory_status())

    def _soundlab_get(self, path):
        q = parse_qs(urlparse(self.path).query)
        arg = lambda k: q.get(k, [""])[0]  # noqa: E731
        if path == "/api/soundlab":
            return self._json(self._soundlab_status())
        if path == "/api/recipes":
            mine = SOUNDS.recipes() if SOUNDS else []
            return self._json({"builtin": [dict(r, code=recipemod.code(r)) for r in recipemod.BUILTIN],
                               "mine": [dict(r, code=recipemod.code(r)) for r in mine]})
        # /api/sounds/rank?sound=&role=&style=&n=3: los mejores para elegir de oído, con su estado
        loaded, missing, ok = sound_states()
        r = soundlab.rank(library_items(), arg("sound"), SOUNDS, arg("role"), arg("style"), loaded, missing, ok,
                          int(arg("n") or 3), playable_only=arg("all") != "1")
        r["engine_ok"] = ok
        return self._json(r)

    def _soundlab_post(self, path, data):
        lang = data.get("lang")
        en = lang == "en"
        cfg = load_config()
        slc = soundlab_cfg(cfg)
        if path == "/api/soundlab/settings":
            for k in ("critic", "clamp_auto"):
                if isinstance(data.get(k), bool):
                    slc[k] = data[k]
            if data.get("questions") in ("never", "sometimes", "often"):
                slc["questions"] = data["questions"]
            if data.get("detail") in DETAIL_LEVELS:
                slc["detail"] = data["detail"]
            if data.get("clamp_min") is not None:
                slc["clamp_min"] = max(2, min(200, int(data["clamp_min"])))
            cfg["soundlab"] = slc
            save_keys(cfg, ["soundlab"], "user", "soundlab settings")
            return self._json(self._soundlab_status())
        if path == "/api/soundlab/packs":
            # Packs comprados: se analizan donde están (solo local, nunca se suben ni se exportan)
            if not self._same_origin():
                return self._json({"error": "forbidden"}, 403)
            packs = [p for p in slc.get("packs") or [] if isinstance(p, dict)]
            pth = os.path.abspath(os.path.expanduser(str(data.get("path") or "").strip()))
            if data.get("remove"):
                packs = [p for p in packs if p.get("path") != pth]
                if SOUNDS:
                    SOUNDS.forget_source("pack")
            else:
                if not os.path.isdir(pth):
                    return self._err("No encuentro esa carpeta|I can't find that folder", lang)
                if not any(p.get("path") == pth for p in packs):
                    packs.append({"path": pth, "name": str(data.get("name") or os.path.basename(pth))[:60]})
            slc["packs"] = packs
            cfg["soundlab"] = slc
            save_keys(cfg, ["soundlab"], "user", "soundlab settings")
            return self._json(self._soundlab_status())
        if path == "/api/soundlab/analyze":
            if not ANALYZER:
                return self._err("Sin carpeta de datos|No data folder", lang, 500)
            items = library_items()
            plan = []
            for src in data.get("sources") or []:
                plan += soundlab.targets(str(src), LIBRARY.dir, items, STEMS_DIR)
            return self._json(ANALYZER.start(plan))
        if path == "/api/soundlab/stop":
            if ANALYZER:
                ANALYZER.stop()
            return self._json({"ok": True})
        if path == "/api/sounds/check":
            # 0.17: ¿suenan ya los sonidos de un curso? Para cada uno, su estado y si se puede bajar con licencia libre
            want = [str(s) for s in (data.get("sounds") or [])][:80]
            items = library_items()
            by = {}
            for e in items:
                by.setdefault(e.get("sound"), e)
            out = []
            for s in want:
                e = by.get(s)
                if e:
                    out.append({"sound": s, "state": e.get("state"), "name": e.get("en") if en else e.get("es"),
                                "kind": e.get("kind"), "license": e.get("license") or "", "installed": bool(e.get("installed"))})
                else:
                    out.append({"sound": s, "state": "unknown", "name": s, "kind": "", "license": "", "installed": False})
            loaded, _, ok = sound_states()
            return self._json({"sounds": out, "engine_ok": ok})
        if path == "/api/sounds/choice":
            learned = []
            if SOUNDS and data.get("chosen"):
                SOUNDS.choose(str(data.get("role") or ""), str(data.get("style") or ""), str(data["chosen"]),
                              [str(x) for x in data.get("others") or []][:6])
                try:  # 0.18: 3+ elecciones claras para lo mismo → una memoria de género
                    learned = learn_picks()
                except Exception:  # noqa: BLE001
                    learned = []
            return self._json({"ok": True, "memoria_nueva": learned})
        if path in ("/api/recipes/combine", "/api/recipes/save", "/api/recipes/delete", "/api/recipes/code"):
            if not SOUNDS:
                return self._err("Sin carpeta de datos|No data folder", lang, 500)
            mine = {r["id"]: r for r in SOUNDS.recipes()}
            get = lambda i: recipemod.BY_ID.get(i) or mine.get(i)  # noqa: E731
            if path == "/api/recipes/delete":
                SOUNDS.delete_recipe(str(data.get("id") or ""))
                return self._json({"ok": True})
            if path == "/api/recipes/code":
                rec = get(str(data.get("id") or "")) or data.get("recipe")
                if not isinstance(rec, dict):
                    return self._err("Esa receta no existe|That recipe doesn't exist", lang, 404)
                return self._json({"code": recipemod.code(rec, data.get("pattern") or None)})
            if path == "/api/recipes/combine":
                a, b = get(str(data.get("a") or "")), get(str(data.get("b") or ""))
                if not a or not b:
                    return self._err("Elige dos recetas|Pick two recipes", lang)
                rec = recipemod.combine(a, b, str(data.get("mode") or "layer"), en)
                if data.get("save"):
                    rec = SOUNDS.save_recipe(rec)
                return self._json({"recipe": rec, "code": recipemod.code(rec)})
            rec = data.get("recipe") if isinstance(data.get("recipe"), dict) else None
            if not rec or not rec.get("sound"):
                return self._err("Receta vacía|Empty recipe", lang)
            rec = SOUNDS.save_recipe({k: rec.get(k) for k in ("id", "name_es", "name_en", "kind", "sound", "n", "fx", "role", "tags",
                                                               "from", "mode", "layers") if rec.get(k) is not None})
            return self._json({"recipe": rec, "code": recipemod.code(rec)})
        if path == "/api/critic":
            cand = data.get("cambios") if isinstance(data.get("cambios"), dict) else {}
            return self._json(critic.judge(cand, data.get("tracks") or [], data.get("score"), lang))
        if path == "/api/clamp/install":
            try:
                return self._json(clamp.install(audioimport.tools_python, audioimport.TOOLS))
            except ValueError as e:
                return self._err(str(e), lang)
        return self._json({"error": "not found"}, 404)

    def _midi(self, path, data):
        """Teclado MIDI: notas de la web, ajustes, buscar teclados, grabar una toma y traducirla a Tidal."""
        if not self._same_origin():
            return self._json({"error": "forbidden"}, 403)
        if path == "/api/midi/note":
            return self._json(MIDI.web_note(str(data.get("type", "on")), int(data.get("note", 60)), int(data.get("vel", 90)),
                                            int(data.get("ch", 0)), str(data.get("src", "web"))[:40]))
        if path == "/api/midi/settings":
            return self._json({"settings": MIDI.set_settings(data)})
        if path == "/api/midi/panic":
            return self._json({"ok": MIDI.panic()})
        if path == "/api/midi/clock":
            return self._json({"lines": MIDI.clock_code(bool(data.get("start")))})
        if path == "/api/midi/scan":
            return self._json({"ok": MIDI.scan()})
        if path == "/api/midi/record":
            if data.get("action") == "stop":
                return self._json(MIDI.record_stop())
            if data.get("action") == "capture":
                return self._json(MIDI.capture(data.get("bpm", 120), sync=bool(data.get("sync", True))))
            return self._json(MIDI.record_start(data.get("bpm", 120), int(data.get("countin", 0) or 0), bool(data.get("sync", True)),
                                                bool(data.get("start_now"))))
        if path == "/api/midi/translate":
            return self._json(MIDI.translate_take(data))
        return self._json({"error": "not found"}, 404)

    def _import(self, path):
        """Importar una canción: MIDI (al momento) o audio (en segundo plano, con herramientas opcionales)."""
        q = parse_qs(urlparse(self.path).query)
        arg = lambda k, d="": q.get(k, [d])[0]  # noqa: E731
        lang = arg("lang", "es")
        if path in ("/api/import/midi", "/api/import/audio", "/api/import/generate"):
            if not self._origin_ok():
                return self._json({"error": "forbidden"}, 403)
            length = int(self.headers.get("Content-Length") or 0)
            if length > audioimport.MAX_AUDIO:
                return self._err("El archivo es demasiado grande|The file is too big", lang, 413)
            raw = self.rfile.read(length)
            try:
                if path == "/api/import/generate":
                    start, seed = arg("start"), arg("seed", "1")
                    return self._json(midigen.generate(raw, arg("style", "merengue"), [k for k in arg("keep").split(",") if k],
                                                       int(seed) if seed.isdigit() else 1, lang,
                                                       int(start) if start.isdigit() else None, int(arg("bars", "0") or 0), arg("name")))
                if path == "/api/import/midi":
                    start = arg("start")
                    return self._json(songimport.analyse(raw, lang, int(start) if start.isdigit() else None,
                                                         int(arg("bars", "0") or 0), arg("name"), ENGINE.tracks))
                return self._json(audioimport.start_job(arg("filename", "song.mp3"), raw, arg("engine") or None))
            except (songimport.ImportError_, ValueError) as e:
                return self._err(e, lang)
            except Exception as e:  # noqa: BLE001  un MIDI raro no debe tumbar el estudio
                return self._err(f"No he podido leer el archivo: {e}|Couldn't read the file: {e}", lang)
        if path == "/api/import/audio/stems-to-loops":
            if not self._same_origin():
                return self._json({"error": "forbidden"}, 403)
            body = self._body() or {}
            avail = dict(audioimport.job_stems(str(body.get("id") or "")))
            job = audioimport.get_job(str(body.get("id") or "")) or {}
            want = [x for x in (body.get("stems") or list(avail)) if x in avail]
            if not want:
                return self._err("No hay pistas separadas de este audio|There are no separated stems for this audio", body.get("lang") or "es", 404)
            song = job.get("name") or "song"
            added = []
            for stem in want:
                with open(avail[stem], "rb") as f:
                    data = f.read()
                added.append(loops.import_file(LIBRARY, f"{stem}.wav", data, f"{song}-{stem}", song))
            return self._json({"added": added, "n": sum(1 for a in added if a.get("name"))})
        if path in ("/api/import/audio/deformer/install", "/api/import/audio/deformer/remove"):
            if not self._same_origin():
                return self._json({"error": "forbidden"}, 403)
            body = self._body() or {}
            try:
                if path.endswith("/remove"):
                    return self._json(audioimport.remove_deformer())
                return self._json(audioimport.install_deformer(str(body.get("model") or "s"), body.get("accept_license") is True))
            except ValueError as e:
                return self._err(e, body.get("lang") or "es")
        if path == "/api/import/audio/install":
            if not self._same_origin():
                return self._json({"error": "forbidden"}, 403)
            self._body()
            return self._json(audioimport.install())
        return self._json({"error": "not found"}, 404)

    def _instrument_upload(self):
        """Añadir tus instrumentos: SoundFont (.sf2), .zip con un SFZ o con grabaciones por nota, o audio suelto."""
        if not self._origin_ok():
            return self._json({"error": "forbidden"}, 403)
        q = parse_qs(urlparse(self.path).query)
        arg = lambda k, d="": q.get(k, [d])[0]  # noqa: E731
        length = int(self.headers.get("Content-Length") or 0)
        if length > 400 * 1024 * 1024:
            return self._err("El archivo es demasiado grande (máx. 400 MB)|The file is too big (max. 400 MB)", arg("lang"), 413)
        raw = self.rfile.read(length)
        try:
            return self._json(INSTLIB.upload(arg("filename"), raw, arg("name") or None, arg("root") or None))
        except SampleError as e:
            return self._err(e, arg("lang"))
        except Exception as e:  # noqa: BLE001  un archivo raro no debe tumbar el estudio
            return self._err(f"No he podido leer el archivo: {e}|Couldn't read the file: {e}", arg("lang"))

    def _loops(self, path):
        """Loops largos: cargador (archivos sueltos o zip), análisis y correcciones."""
        if not self._origin_ok():
            return self._json({"error": "forbidden"}, 403)
        q = parse_qs(urlparse(self.path).query)
        arg = lambda k, d="": q.get(k, [d])[0]  # noqa: E731
        lang = arg("lang", "es")
        try:
            bpm = float(arg("bpm", "120") or 120)
        except ValueError:
            bpm = 120
        try:
            if path in ("/api/loops/upload", "/api/loops/zip", "/api/loops/pcm"):
                length = int(self.headers.get("Content-Length") or 0)
                if length > loops.MAX_UPLOAD:
                    return self._err("El archivo es demasiado grande|The file is too big", lang, 413)
                raw = self.rfile.read(length)
                if path == "/api/loops/pcm":
                    meta = loops.analyse_pcm(LIBRARY, safe_name(arg("name")), int(arg("i", "0") or 0), raw,
                                             float(arg("sr", str(loops.SR))), float(arg("dur", "0") or 0))
                    return self._json({"meta": {k: v for k, v in meta.items() if k != "wave"}})
                if path == "/api/loops/upload":
                    added = [loops.import_file(LIBRARY, arg("filename", "loop.wav"), raw, arg("name"), arg("folder"))]
                else:
                    added = loops.import_zip(LIBRARY, raw, arg("folder"))
                for nm in {a["name"] for a in added if a.get("name")}:
                    ENGINE.reload_sample(os.path.join(LIBRARY.dir, nm), nm)
                return self._json({"added": added, **loops.listing(LIBRARY, bpm)})
            data = self._body()
            if path == "/api/loops/scan":
                n = loops.scan(LIBRARY)
                return self._json({"analysed": n, **loops.listing(LIBRARY, bpm)})
            if path == "/api/loops/edit":
                loops.edit(LIBRARY, safe_name(data.get("name")), int(data.get("index") or 0), data)
                return self._json(loops.listing(LIBRARY, bpm))
        except (SampleError, ValueError) as e:
            return self._err(e, lang)
        return self._json({"error": "not found"}, 404)

    # ---------- rutas ----------
    def do_GET(self):
        path = urlparse(self.path).path
        if path.startswith("/api/"):
            if not self._local_only():
                return
            if path == "/api/import/audio/status":
                return self._json(audioimport.status())
            if path == "/api/import/audio/job":
                job = audioimport.get_job(parse_qs(urlparse(self.path).query).get("id", [""])[0])
                if not job:
                    return self._json({"error": "not found"}, 404)
                out = audioimport.job_public(job)
                if job["state"] == "done" and job["midi"]:
                    import base64
                    out["midi"] = base64.b64encode(job["midi"]).decode()
                return self._json(out)
            if path == "/api/status":
                cfg = load_config()
                return self._json({
                    "os": platform.system(),
                    "engine": ENGINE.status(),
                    "llm_configured": llm_configured(cfg),
                    "provider": cfg["provider"],
                    "github_configured": github.configured(cfg),
                    "github_where": github.where(cfg),
                    "github_create_new": bool(cfg["github"].get("create_new")),
                    "max_tracks": ENGINE.tracks,
                    "undo_steps": limits.values(cfg)["undo_steps"],
                    "data": startup_notice(),
                })
            if path == "/api/songs/local":
                songfiles.configure(load_config())
                return self._json({"songs": songfiles.list_local(), "folder": songfiles.root(), "status": songfiles.status()})
            if path == "/api/backups":
                return self._json(backups_status())
            if path == "/api/config":
                return self._json(public_config(load_config()))
            if path == "/api/models":    # 0.38: tabla «Modelos por rol» del proveedor actual (y de los demás)
                c_ = load_config()
                return self._json({"current": providers.role_table(c_), "all": {p_: providers.role_table(c_, p_) for p_ in providers.PROVIDERS}})
            if path == "/api/localmodel":
                return self._json(localmodel.RUNTIME.status(load_config()))
            if path == "/api/agents":
                return self._json(agents_public(load_config()))
            if path.startswith("/api/autotune") and AT:
                r_ = self._autotune_get(path, parse_qs(urlparse(self.path).query))
                if r_ is not None:
                    return self._json(r_[0], r_[1])
            if path == "/api/autotune/versions":   # Autotune etapa A: lista paginada de versiones de parámetros
                q = parse_qs(urlparse(self.path).query)
                return self._json(paramversions.list_versions(q.get("page", ["1"])[0], q.get("per", ["20"])[0]))
            if path == "/api/datarepo":
                return self._json(datarepo_status())
            if path == "/api/aiexport":   # 0.38.1: vista previa de la exportación del uso de IA (sin ficheros)
                q = parse_qs(urlparse(self.path).query)
                _f, summ = aiexport_run(q.get("days", ["30"])[0], (q.get("text") or ["full"])[0])
                return self._json({"summary": summ, "files": {k: len(v) for k, v in _f.items()}, **_aiexport,
                                   "repo_enabled": datarepo.settings(load_config())["enabled"]})
            if path == "/api/security":
                return self._json(guard.status())
            if path == "/api/capabilities":
                return self._json(capabilities.stats())
            if path == "/api/limits":
                lang = parse_qs(urlparse(self.path).query).get("lang", ["es"])[0]
                return self._json(limits.public(load_config(), lang))
            if path == "/api/appupdate":
                return self._json(appupdate.public(load_config()))
            if path == "/api/localmodel/setup":
                return self._json(localsetup.public())
            if path == "/api/samples":
                return self._json(LIBRARY.list())
            if path == "/api/loops":
                q = parse_qs(urlparse(self.path).query)
                try:
                    bpm = float(q.get("bpm", ["120"])[0])
                except ValueError:
                    bpm = 120
                return self._json(loops.listing(LIBRARY, bpm))
            if path == "/api/samples/file":
                q = parse_qs(urlparse(self.path).query)
                try:
                    fp = LIBRARY.file_path(q.get("name", [""])[0], int(q.get("i", ["0"])[0]))
                except (SampleError, ValueError) as e:
                    return self._json({"error": str(e)}, 404)
                ext = os.path.splitext(fp)[1].lower()
                ctype = {".wav": "audio/wav", ".ogg": "audio/ogg", ".flac": "audio/flac"}.get(ext, "audio/aiff")
                with open(fp, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/samples/remote":
                # Escuchar un sample remoto (GitHub/Freesound) a través del servidor
                q = parse_qs(urlparse(self.path).query)
                url = q.get("url", [""])[0]
                try:
                    check_remote(url)
                    import urllib.request as _u
                    with net.urlopen(_u.Request(url, headers={"User-Agent": "tidal-studio"}), timeout=20) as r:
                        body = r.read(25 * 1024 * 1024)
                except Exception as e:
                    return self._json({"error": str(e)}, 502)
                ext = os.path.splitext(urlparse(url).path)[1].lower()
                self.send_response(200)
                self.send_header("Content-Type", {".wav": "audio/wav", ".ogg": "audio/ogg", ".mp3": "audio/mpeg", ".flac": "audio/flac"}.get(ext, "application/octet-stream"))
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "max-age=3600")
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/export/status":
                body, code = exportrender.api_status(parse_qs(urlparse(self.path).query).get("id", [""])[0])
                return self._json(body, code)
            if path == "/api/recordings":
                d = paths.RECORDINGS
                files = sorted((f for f in os.listdir(d) if f.endswith(".wav")), reverse=True) if os.path.isdir(d) else []
                return self._json({"folder": d, "files": [{"name": f, "size": os.path.getsize(os.path.join(d, f))} for f in files[:30]]})
            if path == "/api/recordings/file":
                name = os.path.basename(parse_qs(urlparse(self.path).query).get("name", [""])[0])
                fp = pathsafe.join(paths.RECORDINGS, name)
                if not name.endswith(".wav") or not os.path.isfile(fp):
                    return self._json({"error": "No existe esa grabación"}, 404)
                with open(fp, "rb") as f:
                    body = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "audio/wav")
                self.send_header("Content-Disposition", "attachment; filename=\"%s\"" % re.sub(r"[^\w. -]", "_", name))
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/events":
                q = parse_qs(urlparse(self.path).query)
                try:
                    since = int(q.get("since", ["0"])[0])
                except ValueError:
                    since = 0
                return self._json(ENGINE.events_since(since))
            if path == "/api/sounds":
                return self._json(ENGINE.sound_list())
            if path == "/api/audio":
                return self._json(ENGINE.audio_state())
            if path in ("/api/library", "/api/library/search", "/api/library/similar"):
                q = parse_qs(urlparse(self.path).query)
                arg = lambda k: q.get(k, [""])[0]  # noqa: E731
                items = library_items()
                if path == "/api/library/similar":
                    return self._json(soundlib.suggest(items, arg("sound"), int(arg("n") or 6)))
                if path == "/api/library/search":
                    return self._json({"items": soundlib.search(items, arg("q"), arg("kind") or None, arg("origin") or None,
                                                                int(arg("limit") or 60))})
                cats = [{"id": c[0], "es": c[1], "en": c[2]} for c in instcatalog.CATEGORIES] + [{"id": "loops", "es": "Loops", "en": "Loops"}]
                return self._json({"items": items, "families": cats})
            if path == "/api/midi/state":
                q = parse_qs(urlparse(self.path).query)
                try:
                    since = int(q.get("since", ["0"])[0])
                except ValueError:
                    since = 0
                return self._json(MIDI.state(since))
            if path == "/api/instruments":
                return self._json(instrument_listing())
            if path == "/api/instruments/photo":
                q = parse_qs(urlparse(self.path).query)
                try:
                    body = PHOTOS.read(q.get("id", [""])[0])
                except SampleError as e:
                    return self._json({"error": str(e)}, 404)
                self.send_response(200)
                self.send_header("Content-Type", "image/png" if body[:4] == b"\x89PNG" else "image/jpeg")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "max-age=86400")
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/instruments/job":
                q = parse_qs(urlparse(self.path).query)
                job = instlib.InstLib.job(q.get("id", [""])[0])
                return self._json(job or {"state": "unknown"})
            if path == "/api/instruments/sample":
                # Escuchar un instrumento (instalado o no): la grabación más cercana a la nota pedida
                q = parse_qs(urlparse(self.path).query)
                try:
                    body, mime, root = INSTLIB.preview(q.get("id", [""])[0], int(q.get("midi", ["60"])[0] or 60))
                except (SampleError, ValueError) as e:
                    return self._json({"error": str(e)}, 404)
                except Exception as e:  # noqa: BLE001  sin red…
                    return self._json({"error": str(e)}, 502)
                self.send_response(200)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("X-Root-Midi", "" if root is None else str(root))
                self.send_header("Cache-Control", "max-age=3600")
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/log":
                return self._json({"log": ENGINE.log_tail(200)})
            if path == "/api/skills":
                cfg = load_config()
                return self._json({"skills": skillset.public(skillset.scan(cfg)), "folder": skillset.USER_DIR,
                                   "plugins": pluginset.public(pluginset.scan(cfg)), "plugin_folder": pluginset.PLUGIN_DIR,
                                   "default_plugins": DEFAULT_PLUGINS["state"],
                                   "plugin_updates": PLUGIN_UPDATES,
                                   "plugins_auto_update": bool(cfg.get("plugins", {}).get("auto_update", True))})
            if path in ("/api/soundlab", "/api/sounds/rank", "/api/recipes"):
                return self._soundlab_get(path)
            if path in ("/api/memory", "/api/memory/log", "/api/learning", "/api/memory/sync", "/api/styles", "/api/storage"):
                return self._memory_get(path)
            if path == "/api/knowledge":
                return self._json(knowledge_status())
            if path == "/api/ledger":
                q = parse_qs(urlparse(self.path).query)
                if not LEDGER:
                    return self._json({"baseline": [], "recent": []})
                if q.get("id"):
                    return self._json(LEDGER.get(q["id"][0]) or {})
                try:
                    n = int(q.get("limit", ["100"])[0])
                except ValueError:
                    n = 100
                return self._json({"version": APP_VERSION, "baseline": LEDGER.baseline(), "latency": LEDGER.latency(), "goodput": LEDGER.goodput(),
                                   "recent": LEDGER.recent(n, (q.get("version") or [None])[0]),
                                   "savings": LEDGER.savings_daily()})
            if path == "/api/monitor":
                q = parse_qs(urlparse(self.path).query)
                try:
                    since = float(q.get("since", ["0"])[0])
                except ValueError:
                    since = 0
                return self._json({"layers": router.LAYERS, "requests": MONITOR.public(since), "summary": MONITOR.summary(),
                                   "router": router.config(load_config()), "ai_timeout": load_config().get("ai_timeout", 300),
                                   "skills_mode": skill_mode(load_config()), "index": SONGS.stats() if SONGS else None,
                                   "knowledge": knowledge_status()})
            if path == "/api/songs/search":
                q = parse_qs(urlparse(self.path).query)
                if not SONGS:
                    return self._json({"results": []})
                return self._json({"results": SONGS.search(q.get("q", [""])[0], 20)})
            if path == "/api/ab/stats":
                return self._json({**(SONGS.votes_stats() if SONGS else {"counts": {}, "total": 0, "baseline": {}}),
                                   "index": SONGS.stats() if SONGS else None})
            if path == "/api/ab/export":
                body = (SONGS.export_jsonl() if SONGS else "").encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "application/x-ndjson; charset=utf-8")
                self.send_header("Content-Disposition", 'attachment; filename="tidal-studio-dataset.jsonl"')
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
                return
            if path == "/api/tools":   # registro de acciones: esquemas JSON (web/actions.js tiene los manejadores)
                return self._json({"actions": toolset.action_catalog(), "events": list(toolset.EVENT_TYPES)})
            if path == "/api/components":   # registro de componentes + recuento de reparaciones y textos de reserva (Ajustes › Agentes)
                return self._json(components.overview())
            if path == "/api/trace":
                q = parse_qs(urlparse(self.path).query)
                with _traces_lock:
                    tr = TRACES.get(q.get("id", [""])[0])
                return self._json(tr.public() if tr else {"events": [], "done": False, "seconds": 0})
            if path == "/api/skills/body":
                q = parse_qs(urlparse(self.path).query)
                try:
                    return self._json(skillset.body_of(load_config(), q.get("name", [""])[0]))
                except skillset.SkillError as e:
                    return self._json({"error": str(e)}, 404)
            return self._json({"error": "Ruta no encontrada"}, 404)
        return super().do_GET()

    def do_POST(self):
        path = urlparse(self.path).path
        if not self._local_only():
            return
        if path == "/api/shutdown":
            # Lo usan los lanzadores de Windows y Linux al cerrar la ventana (con un token secreto,
            # para que ninguna web pueda apagar el estudio).
            token = os.environ.get("TIDAL_STUDIO_SHUTDOWN_TOKEN")
            if not token or self.headers.get("X-Shutdown-Token") != token:
                return self._json({"error": "forbidden"}, 403)
            self._json({"ok": True})
            threading.Thread(target=SERVER.shutdown, daemon=True).start()
            return
        if path.startswith("/api/import/"):
            return self._import(path)
        if path == "/api/instruments/upload":
            return self._instrument_upload()
        if path.startswith("/api/loops/"):
            return self._loops(path)
        if path == "/api/samples/upload":
            q = parse_qs(urlparse(self.path).query)
            length = int(self.headers.get("Content-Length") or 0)
            if length > 30 * 1024 * 1024:
                return self._json({"error": "El archivo es demasiado grande (máx. 30 MB)"}, 413)
            try:
                r = LIBRARY.add_file(q.get("name", [""])[0], q.get("filename", ["sample.wav"])[0], self.rfile.read(length),
                                     q.get("type", [None])[0] if q.get("type", [""])[0] in SAMPLE_TYPES else None)
            except SampleError as e:
                return self._json({"error": str(e)}, 400)
            r["loaded"] = ENGINE.reload_sample(os.path.join(LIBRARY.dir, r["name"]), r["name"])
            return self._json(r)
        data = self._body()
        try:
            if path.startswith("/api/midi/"):
                return self._midi(path, data)
            if path in ("/api/aiexport/save", "/api/aiexport/push"):
                files, summ = aiexport_run(data.get("days", 30), data.get("text", "full"))
                if path.endswith("/save"):
                    folder = aiexport.save_local(files, os.path.join(paths.USER, "exports"))
                    _aiexport["last_save"] = {"ts": time.time(), "folder": folder, "requests": summ["requests"]}
                    return self._json({"ok": True, "folder": folder, "summary": summ})
                try:
                    r = aiexport.push(load_config(), files, summ)
                except Exception as e:  # noqa: BLE001
                    r = {"error": str(e)}
                if r.get("ok"):
                    _aiexport["last_push"] = {"ts": r["ts"], "unchanged": r["unchanged"], "commit_url": r["commit_url"], "requests": summ["requests"]}
                return self._json({**r, "summary": summ})
            if path.startswith("/api/datarepo"):
                cfg = load_config()
                if path == "/api/datarepo/settings":
                    cur = cfg.get("data_repo") if isinstance(cfg.get("data_repo"), dict) else {}
                    new = {**DEFAULT_CONFIG["data_repo"], **cur}
                    for k in ("enabled", "memory", "learning", "executions", "prompts"):
                        if k in data:
                            new[k] = bool(data[k])
                    for k in ("repo", "branch"):
                        if k in data:
                            new[k] = str(data[k] or "").strip()
                    if data.get("token"):
                        new["token"] = str(data["token"]).strip()
                    cfg["data_repo"] = new
                    save_keys(cfg, ["data_repo"], "user", "data repo settings")
                elif path == "/api/datarepo/check":
                    with _backup_lock:
                        _datarepo["check"] = datarepo.check(cfg)
                elif path == "/api/datarepo/push":
                    datarepo_push()
                elif path == "/api/datarepo/restore":
                    try:
                        r = datarepo.restore(cfg, MEMORY, LEDGER, apply=bool(data.get("apply")))
                    except Exception as e:  # noqa: BLE001
                        r = {"error": str(e)}
                    with _backup_lock:
                        _datarepo["error"] = r.get("error") or ""
                        _datarepo["check"] = r.get("check") or _datarepo["check"]
                        _datarepo["last_restore"] = {k: v for k, v in r.items() if k != "check"} | {"ts": time.time()}
                return self._json(datarepo_status(load_config()))
            if path == "/api/a2ui":   # controles de Maestro (JSON guardado) -> mensajes A2UI; "batch" = varias listas a la vez
                song = data.get("song") if isinstance(data.get("song"), dict) else {}
                lang = "en" if data.get("lang") == "en" else "es"
                batch = data.get("batch") if isinstance(data.get("batch"), list) else [data.get("controles") or []]
                if data.get("kind") in ("variantes", "sugerencias"):   # opciones A/B y sugerencias: también pasan por A2UI
                    conv = components.variants_to_a2ui if data["kind"] == "variantes" else components.ideas_to_a2ui
                    return self._json({"surfaces": [conv([x for x in (b if isinstance(b, list) else []) if isinstance(x, dict)][:8], lang)
                                                    for b in batch[:60]]})
                return self._json({"surfaces": [components.to_a2ui([c for c in (b if isinstance(b, list) else []) if isinstance(c, dict)][:12], song, lang)
                                                for b in batch[:60]]})
            if path == "/api/autotune/versions/restore":   # nueva versión que copia la de vN (nada se reescribe)
                n = int(data.get("n") or 0)
                v = paramversions.get(n)
                if not v:
                    return self._json({"error": "unknown version"}, 404)
                update_config(lambda cfg: tunables.apply_snapshot(cfg, v["snapshot"]), "undo", f"restore v{n}")
                return self._json({"ok": True, "restored": n, "current": paramversions.current_n()})
            if path.startswith("/api/autotune") and path != "/api/autotune/versions/restore":
                r_ = self._autotune_post(path, data) if AT else ({"error": "Autotune no disponible (sin disco escribible)"}, 503)
                if r_ is not None:
                    return self._json(r_[0], r_[1])
            if path.startswith("/api/agents"):
                return self._agents_post(path, data)
            if path == "/api/localmodel/install":
                return self._json(localsetup.start_install())
            if path == "/api/localmodel/cancel":
                return self._json(localsetup.cancel())
            if path == "/api/localmodel":
                cfg = load_config()
                cur = localmodel.settings(cfg)
                cfg["local_model"] = {**(cfg.get("local_model") if isinstance(cfg.get("local_model"), dict) else {}),
                                      "enabled": bool(data.get("enabled", cur["enabled"]))}
                save_keys(cfg, ["local_model"], "user", "local model")
                if cfg["local_model"]["enabled"]:
                    threading.Thread(target=localmodel.RUNTIME.start, args=(cfg,), daemon=True).start()   # se carga mientras sigues
                else:
                    localmodel.RUNTIME.stop()
                return self._json(localmodel.RUNTIME.status(cfg))
            if path == "/api/config":
                def _settings_mod(cfg):
                    if data.get("provider") in ("openai", "anthropic", "claudecode"):
                        cfg["provider"] = data["provider"]
                    for p in ("openai", "anthropic", "claudecode"):
                        for k, v in (data.get(p) or {}).items():
                            if k == "api_key" and (v is None or "…" in v or v == "••••"):
                                continue  # no sobrescribir con la versión enmascarada
                            if k in cfg[p]:
                                cfg[p][k] = v.strip() if isinstance(v, str) else v
                    for k, v in (data.get("samples") or {}).items():
                        if k == "freesound_key" and (v is None or "…" in v or v == "••••"):
                            continue
                        if k in cfg["samples"] and isinstance(v, str):
                            cfg["samples"][k] = v.strip()
                    for k, v in (data.get("github") or {}).items():
                        if k == "token" and (v is None or "…" in v or v == "••••"):
                            continue
                        if k in cfg["github"] and isinstance(v, str):
                            cfg["github"][k] = v.strip()
                        elif k == "create_new" and isinstance(v, bool):
                            cfg["github"][k] = v
                    if "temperature" in data:
                        cfg["temperature"] = float(data["temperature"])
                    if isinstance(data.get("tracks"), dict) and "count" in data["tracks"]:
                        cfg["tracks"] = {"count": tracklimit.clamp(data["tracks"]["count"])}
                        ENGINE.set_tracks(cfg["tracks"]["count"])
                    if isinstance(data.get("limits"), dict):
                        cfg["limits"] = limits.clean(data["limits"])
                        limits.apply(cfg)
                    if isinstance(data.get("models"), dict):
                        providers.clean_models(data["models"], cfg)   # 0.38: Modelos por rol (rol -> modelo, ventana, tope)
                    if "ai_timeout" in data:
                        cfg["ai_timeout"] = max(30, min(1800, int(float(data["ai_timeout"]))))
                    if isinstance(data.get("router"), dict):
                        router.update(cfg, data["router"])
                    if data.get("skills_mode") in skillset.MODES:
                        cfg.setdefault("skills", {})["mode"] = data["skills_mode"]
                cfg = update_config(lambda c: (_settings_mod(c), c)[1], "user", "settings")
                return self._json(public_config(cfg))

            if path == "/api/llm/test":
                cfg = load_config()
                text = chat_completion(cfg, "Responde solo con la palabra: listo", [
                    {"role": "user", "content": "¿Estás ahí?"}], max_tokens=20)
                return self._json({"ok": True, "reply": text.strip()[:200]})

            if path == "/api/llm/detect":
                return self._json(ccdetect.get(load_config(), bool(data.get("refresh"))))

            if path == "/api/llm/diagnose":
                return self._json(llmdiag.diagnose(load_config(), data.get("lang", "es")))

            if path == "/api/llm/models":
                cfg = load_config()
                if cfg["provider"] != "claudecode":
                    return self._json(llmdiag.diagnose_api(cfg, data.get("lang", "es")))
                return self._json(llmdiag.test_models(cfg, data.get("lang", "es")))

            if path.startswith("/api/score/"):
                return self._score(path, data)
            if path.startswith(("/api/memory/", "/api/styles/", "/api/cases/", "/api/storage/")):
                return self._memory_post(path, data)
            if path.startswith(("/api/soundlab/", "/api/sounds/choice", "/api/sounds/check", "/api/recipes/", "/api/critic", "/api/clamp/")):
                return self._soundlab_post(path, data)
            if path == "/api/course/variants":
                # «Otra versión» de un paso del curso: 3 candidatas de esa pista, el resto de la canción congelado (sin IA)
                tk = data.get("track") if isinstance(data.get("track"), dict) else {}
                role = str(tk.get("tipo") or data.get("role") or "melodia")
                try:
                    r = midigen.course_variants(str(data.get("style") or ""), role, str(tk.get("codigo") or ""),
                                                int(data.get("bars") or 0) or None, 3, int(data.get("seed") or 1), data.get("lang") or "es")
                    tid = str(tk.get("id") or "d6")
                    variantes = []
                    for v in r["variants"]:
                        pistas = [{"id": tid, "nombre": str(tk.get("nombre") or tid), "tipo": role, "codigo": v["codigo"]}]
                        scoremod.attach_parts(pistas)
                        variantes.append({"titulo": v["titulo"], "descripcion": v["descripcion"], "concepto": v["concepto"], "cambios": {"pistas": pistas}})
                    out = {"key": r["key"], "chords": r["chords"], "variantes": variantes}
                    if soundlab_cfg().get("critic"):
                        critic_on(out, {"tracks": data.get("tracks") or []}, data.get("lang"))
                    return self._json(out)
                except ValueError as e:
                    es, _, en = str(e).partition("|")
                    return self._json({"error": en if data.get("lang") == "en" and en else es}, 400)
            if path == "/api/songs/folder":
                # 0.34.7: cambiar la carpeta donde se guardan las canciones en tu ordenador (y llevarte las que ya hay)
                cfg = load_config()
                songfiles.configure(cfg)
                try:
                    r = songfiles.relocate(str(data.get("dir") or ""), move=bool(data.get("move", True)))
                except (ValueError, OSError) as e:
                    return self._err(str(e), data.get("lang") or "es", 400)
                cfg.setdefault("songs", {})["dir"] = songfiles._root or ""
                save_keys(cfg, ["songs"], "user", "songs folder")
                return self._json(r)
            if path == "/api/songs/rename":
                songfiles.configure(load_config())
                try:
                    return self._json({"folder": songfiles.rename(data.get("id"), str(data.get("name") or "")[:200])})
                except (ValueError, OSError) as e:
                    return self._err(str(e), data.get("lang") or "es", 400)
            if path == "/api/songs/sync":
                songfiles.configure(load_config())
                # Copia de SOLO LECTURA de la canción del navegador: el servidor nunca la escribe de vuelta.
                # 0.25: además queda en archivo en <datos>/songs/<nombre>/ (como en GitHub)
                song = data.get("song") if isinstance(data.get("song"), dict) else {}
                folder, ferr = None, ""
                try:
                    folder = songfiles.write(song)
                except Exception as e:  # noqa: BLE001 — el archivo nunca debe romper el guardado
                    ferr = str(e)
                if not SONGS:
                    return self._json({"ok": bool(folder), "file": folder, "error": ferr or "sin índice"})
                try:
                    return self._json({**SONGS.sync(song), "file": folder, **({"file_error": ferr} if ferr else {})})
                except ValueError as e:
                    return self._json({"ok": False, "error": str(e), "file": folder}, 400)
            if path == "/api/songs/forget":
                songfiles.configure(load_config())
                pid = str(data.get("id") or "")
                if SONGS:
                    SONGS.forget(pid)
                songfiles.forget(pid)
                return self._json({"ok": True})
            if path == "/api/songs/local/load":
                songfiles.configure(load_config())
                try:
                    return self._json(songfiles.load(str(data.get("slug") or ""), migrate.query_arc_from(TIMELINE)))
                except ValueError as e:
                    return self._err(str(e), data.get("lang") or "es", 404)
            if path == "/api/songs/local/migrate-undo":  # 0.38: «Deshacer» del aviso de migración (restaura la copia v0.37)
                songfiles.configure(load_config())
                try:
                    return self._json({"song": songfiles.undo_migration(str(data.get("slug") or ""))})
                except ValueError as e:
                    return self._err(str(e), data.get("lang") or "es", 404)
            if path == "/api/songs/migrate":  # 0.38: proyecto del navegador (con chat) -> formato actual, con copia antes
                proj = data.get("project")
                if not isinstance(proj, dict):
                    return self._err("Falta el proyecto|Missing project", data.get("lang") or "es")
                new, rep = migrate.migrate_browser_project(proj, os.path.join(paths.SONGS, ".migrations"), migrate.query_arc_from(TIMELINE))
                return self._json({"project": new, "report": rep})
            if path == "/api/songs/migrate-undo":
                old = migrate.browser_backup(data.get("id"), os.path.join(paths.SONGS, ".migrations"))
                if old is None:
                    return self._err("No hay copia que restaurar|There is no backup to restore", data.get("lang") or "es", 404)
                return self._json({"project": old})
            if path == "/api/backups/create":
                try:
                    return self._json({"ok": True, "backup": backup.create("manual", APP_VERSION), "backups": backup.list_all()})
                except OSError as e:
                    return self._json({"ok": False, "error": str(e)}, 500)
            if path == "/api/backups/restore":
                try:
                    b = backup.schedule_restore(str(data.get("id") or ""))
                except (OSError, ValueError):
                    return self._err("Copia desconocida|Unknown backup", data.get("lang") or "es", 404)
                return self._json({"ok": True, "pending": b})
            if path == "/api/backups/cancel":
                backup.cancel_restore()
                return self._json({"ok": True})
            if path == "/api/ab/vote":
                if not SONGS:
                    return self._json({"ok": False, "error": "sin índice"})
                try:
                    vid = SONGS.vote(data)
                    learned = []
                    # 0.21: elegir varias veces opciones parecidas propone una memoria (a la bandeja, decides tú)
                    if data.get("kind") == "pick" and MEMORY and memory_cfg().get("learn_picks"):
                        try:
                            learned = MEMORY.learn_from_option_picks(SONGS.pick_votes())
                        except Exception as e:  # noqa: BLE001
                            print(f"[memoria] {e}")
                    return self._json({"ok": True, "id": vid, "memoria_nueva": learned})
                except ValueError as e:
                    return self._json({"ok": False, "error": str(e)}, 400)
            if path == "/api/chat/cancel":
                # Cancelar lo que se ha mandado al chat: corta la llamada a la IA en curso (mata `claude`,
                # deja de leer el streaming) y no se aplica ni descarga nada
                with _traces_lock:
                    tr = TRACES.get(str(data.get("trace") or ""))
                if tr:
                    tr.cancel.set()
                    tr.add("step", tr.L("Cancelado por ti", "Cancelled by you"))
                return self._json({"ok": bool(tr)})

            if path == "/api/chat":
                cfg = load_config()
                rcfg = router.config(cfg)
                msgs = data.get("messages") or []
                sess = data.get("session") or {}
                last_txt = next((str(m.get("content", "")) for m in reversed(msgs) if isinstance(m, dict) and m.get("role") == "user"), "")
                req = MONITOR.start(last_txt, str(data.get("trace") or "")[:64])
                # 0.18: lo que pides que recuerde («recuerda que…», «nunca…», «prefiero…») pasa por la capa de
                # validación: lo muy claro se aprueba solo y lo dudoso va a la bandeja de Memoria
                noted, mctx = [], memory_ctx(sess)
                mc = memory_cfg(cfg)
                last_msg = msgs[-1] if msgs and isinstance(msgs[-1], dict) else {}
                if MEMORY and mc.get("observe_chat") and last_msg.get("role") == "user" and not sess.get("plan_paso"):
                    try:
                        for o in memorymod.observe(last_txt, mctx):
                            noted.append(MEMORY.add(o["text"], o["scope"], o["scope_key"], source="chat", clear=o["clear"],
                                                    auto_approve=bool(mc.get("auto_approve")), by="maestro",
                                                    excerpt=last_txt, song_id=str(sess.get("song_id") or "")))
                    except Exception:  # noqa: BLE001
                        noted = []
                sess["_memory_ctx"] = mctx
                sess["_noted"] = noted
                try:
                    if AT:   # Autotune: frases exactas («Run autotune», «Undo last tune») y quejas sobre recetas; nunca las interpreta un LLM
                        ph = None
                        try:
                            AT.on_user_message(last_txt)
                            ph = AT.chat_phrase(last_txt, data.get("lang"))
                        except Exception as e_:  # noqa: BLE001
                            print(f"[autotune] {e_}")
                        if ph:
                            if ph[1] == "run":
                                AT.run_async("manual")
                            req.end("rules", "hit", hits=1, note="local", rule="autotune-" + ph[1], source="autotune", reply=router.preview(ph[0]["mensaje"]), conf=1.0)
                            req.end("validate", "skip")
                            return self._json({**ph[0], "monitor": req.id})
                    # Capa 1: lo que se puede contestar con tus propios datos no gasta ni un token
                    req.begin("rules")
                    ans = router.local_answer(last_txt, SONGS, data.get("lang")) if rcfg["local_answers"] else None
                    if ans and ans[1] >= rcfg["confidence"]:
                        req.end("rules", "hit", hits=ans[2], note="local", rule=ans[3], source="index", reply=router.preview(ans[0].get("mensaje")),
                                conf=round(ans[1], 2))
                        req.end("validate", "skip")
                        return self._json({**ans[0], "local": True, "monitor": req.id})
                    gw = gateway.resolve(last_txt, sess, cfg, data.get("lang")) if rcfg["local_answers"] and not sess.get("plan_paso") else None
                    _gt = gw["trace"] if isinstance(gw, dict) else (gw[5] if gw else None)
                    if _gt and _gt.get("stage") == "local-model":   # 0.33: capa propia, gratis (no suma al gasto del LLM)
                        req.record("local_model", "error" if _gt.get("error") else "hit" if _gt.get("accepted") else "pass", _gt.get("ms") or 0,
                                   tokens_in=_gt.get("tokens_in"), tokens_out=_gt.get("tokens_out"), calls=1,
                                   note=_gt.get("reason") or _gt.get("error"), **localmodel.RUNTIME.last_timing())
                    if isinstance(gw, dict):   # el modelo local miró el mensaje y no actúa solo: se anota y sigue hacia Claude
                        req.note("gateway", **gw["trace"])
                    elif gw and gw[1] >= rcfg["confidence"]:
                        if AT and (str(gw[3]).startswith("recipe:") or gw[3] == "answer-cache"):
                            AT.served(req.id, gw[3], last_txt, sess, gw[0], data.get("lang"))
                        req.note("gateway", **{k: v for k, v in gw[5].items() if v is not None})
                        req.end("rules", "hit", hits=gw[2], note="local", rule=gw[3], source=gw[4], reply=router.preview(gw[0].get("mensaje")),
                                conf=round(gw[1], 2))
                        req.end("validate", "skip")
                        return self._json({**gw[0], "local": True, "monitor": req.id})
                    cap_req = capabilities.detect(last_txt) if rcfg["local_answers"] and not sess.get("plan_paso") else None
                    if cap_req:   # 0.29: bajo/ritmo/acordes de un género se construyen en local; la IA solo rellena huecos si los pides
                        def _fill(prompt):
                            llmmod.take_usage()
                            raw = chat_completion(cfg, "You complete note slots. Reply only with the JSON asked.", [{"role": "user", "content": prompt}],
                                                  max_tokens=capabilities.MAX_FILL_TOKENS)
                            u = llmmod.take_usage()
                            return raw, u.get("in", 0), u.get("out", 0)
                        cr = capabilities.build(cap_req, sess, data.get("lang"), fill=_fill if cap_req["creative"] and llm_configured(cfg) else None)
                        req.note("capability", **cr[4])
                        if cr[4]["status"] != "blocked" or cr[0]:
                            req.end("rules", "hit", hits=cr[2], note="local", rule=cr[3], source="capability", reply=router.preview(cr[0].get("mensaje")),
                                    conf=round(cr[1], 2))
                            req.end("validate", "skip")
                            return self._json({**cr[0], "local": True, "monitor": req.id})
                    if noted and memorymod.only_memory(last_txt):
                        # «Recuerda que…» y nada más: se contesta sin IA
                        req.end("rules", "hit", hits=len(noted), note="memory", rule="remember", source="memory",
                                reply=router.preview("; ".join(str(n.get("text", "")) for n in noted)))
                        req.end("validate", "skip")
                        return self._json({**memorymod.noted_reply(noted, data.get("lang") == "en"), "local": True,
                                           "memoria_nueva": noted, "monitor": req.id})
                    # 0.20.1: «guarda la A y la C como estilos» se guarda aquí de verdad, sin IA, si se entiende cuáles
                    if MEMORY and last_msg.get("role") == "user" and not sess.get("plan_paso") and stylesave.wants_save(last_txt):
                        opts = stylesave.recent_options(sess)
                        targets = stylesave.parse_targets(last_txt, opts)
                        if targets:
                            saved, errs = stylesave.save(MEMORY, sess, [{"opcion": x} for x in targets], opts, mctx["genre"])
                            req.end("rules", "hit", hits=len(saved), note="styles", rule="save-styles", source="memory",
                                    reply=router.preview(", ".join(str(x.get("nombre") or x.get("name") or x.get("id") or "") for x in saved if isinstance(x, dict))))
                            req.end("validate", "skip")
                            return self._json({**stylesave.local_reply(saved, errs, data.get("lang") == "en"), "local": True,
                                               **({"memoria_nueva": noted} if noted else {}), "monitor": req.id})
                    req.end("rules", "pass" if rcfg["local_answers"] else "off",
                            reason=("no local rule matched" if rcfg["local_answers"] else "local answers disabled in Router limits"))
                    if not llm_configured(cfg):
                        return self._json({"error": "La IA no está configurada. Abre ⚙️ Ajustes."}, 400)
                    return self._chat(cfg, rcfg, req, data, msgs, sess)
                finally:
                    req.finish()
                    if AT:
                        AT.after_reply()   # hilo de fondo: ¿toca una pasada de Autotune? (la respuesta ya se ha enviado)

            if path == "/api/explain":
                cfg = load_config()
                if not llm_configured(cfg):
                    return self._json({"error": "La IA no está configurada"}, 400)
                system, messages = build_explain(data.get("code", ""), data.get("name", ""))
                return self._json(parse_explain(chat_completion(cfg, with_lang(system, data.get("lang")), messages, max_tokens=1500)))

            if path == "/api/fix":
                cfg = load_config()
                if not llm_configured(cfg):
                    return self._json({"error": "La IA no está configurada"}, 400)
                system, messages = build_fix(data)
                system, sk = with_skills(cfg, system, f"{data.get('wish') or ''} {data.get('code') or ''}", {})
                raw = chat_completion(cfg, with_lang(system, data.get("lang")), messages, max_tokens=1500)
                return self._json({**parse_fix(raw), "skills": skills_report(sk, raw)})

            if path == "/api/brainstorm":
                cfg = load_config()
                if not llm_configured(cfg):
                    return self._json({"error": "La IA no está configurada"}, 400)
                nxt = data.get("next")
                system, messages = build_brainstorm(data.get("answers"), nxt, data.get("session"))
                sk = None
                if not nxt:
                    answers = " ".join(str(a.get("respuesta", "")) for a in data.get("answers") or [] if isinstance(a, dict))
                    system, sk = with_skills(cfg, system, answers, data.get("session") or {})
                raw = chat_completion(cfg, with_lang(system, data.get("lang")), messages, max_tokens=600 if nxt else 2500)
                out = parse_brainstorm(raw, final=not nxt)
                if sk:
                    out["skills"] = skills_report(sk, raw)
                return self._json(out)

            if path == "/api/courses/reference":
                # Un baterista real tocando el estilo del curso (Groove MIDI Dataset), convertido en pistas
                try:
                    bpm = data.get("bpm")
                    return self._json(references.example(paths.USER, data.get("ref") or {}, data.get("lang") or "es",
                                                         float(bpm) if bpm else None))
                except references.RefError as e:
                    return self._err(e, data.get("lang") or "es")

            if path.startswith("/api/instruments/") or path.startswith("/api/engines/"):
                try:
                    if path == "/api/instruments/install":
                        iid = str(data.get("id") or "")
                        it = INSTLIB.get(iid) or next((x for x in synthengines.surge_items() if x["id"] == iid), None)
                        if not it:
                            return self._json({"error": "Instrumento desconocido"}, 404)
                        if it["kind"] == "engine" and it.get("engine") in ("surge", "vital"):
                            return self._json(synthengines.vst_activate(LIBRARY.dir, ENGINE, it["sound"], it["engine"], it.get("program", "")))
                        if it["kind"] in ("synth", "engine"):
                            return self._json({"id": iid, "ready": True})
                        return self._json(INSTLIB.start_job("install", lambda prog: INSTLIB.install(iid, prog)))
                    if path == "/api/instruments/ensure":
                        # Los cursos (y lo que se escuche antes) descargan los instrumentos que usa su código
                        codes = [str(c) for c in (data.get("codes") or [])][:60]
                        if not INSTLIB.missing_in(codes):
                            return self._json({"ready": True, "installed": [], "failed": []})
                        return self._json(INSTLIB.start_job("ensure", lambda prog: INSTLIB.ensure(codes, prog)))
                    if path == "/api/instruments/remove":
                        iid = str(data.get("id") or "")
                        if iid.startswith("surge") or iid == "vital":
                            return self._json(synthengines.vst_deactivate(LIBRARY.dir, iid))
                        return self._json(INSTLIB.remove(iid))
                    if path == "/api/instruments/photos":
                        return self._json({"photos": instphotos.search(str(data.get("q") or ""))})
                    if path == "/api/instruments/photo":
                        return self._json(PHOTOS.save(data.get("id"), data.get("pick")))
                    if path == "/api/instruments/photo-remove":
                        return self._json(PHOTOS.remove(data.get("id")))
                    if path == "/api/instruments/sf2":
                        return self._json(INSTLIB.start_job("sf2", lambda prog: INSTLIB.import_sf2(data.get("file", ""), data.get("presets") or [], prog)))
                    if path == "/api/engines/install":
                        eid = str(data.get("id") or "")
                        return self._json(INSTLIB.start_job("engine", lambda prog: synthengines.install(eid)))
                    if path == "/api/engines/editor":
                        return self._json({"ok": ENGINE.sc_cmd("vsteditor", str(data.get("name") or "vital"))})
                except (SampleError, synthengines.EngineError) as e:
                    return self._json({"error": str(e)}, 400)
                return self._json({"error": "Ruta no encontrada"}, 404)

            if path.startswith("/api/samples/"):
                cfg = load_config()
                act = path[len("/api/samples/"):]
                sc = cfg["samples"]
                try:
                    if act == "type":
                        LIBRARY.set_type(data.get("name"), data.get("type"))
                        return self._json(LIBRARY.list())
                    if act == "delete":
                        LIBRARY.delete(data.get("name"), data.get("index"))
                        name = data.get("name", "")
                        if data.get("index") is not None:
                            ENGINE.reload_sample(os.path.join(LIBRARY.dir, name), name)
                        else:
                            ENGINE.free_sample(safe_name(name))
                        return self._json(LIBRARY.list())
                    if act == "pack":
                        return self._json(pack_index(data.get("url", "")))
                    if act == "pack-install":
                        r = LIBRARY.pack_install(data.get("url", ""), data.get("sound", ""), data.get("name"),
                                                 data.get("type") if data.get("type") in SAMPLE_TYPES else None)
                        r["loaded"] = ENGINE.reload_sample(os.path.join(LIBRARY.dir, safe_name(r["name"])), safe_name(r["name"]))
                        return self._json(r)
                    if act == "find":
                        # Buscar sin descargar (la guía sin IA y «buscar otro»)
                        return self._json({"descargas": fetcher.resolve(LIBRARY, ENGINE, cfg, [data], auto=bool(data.get("auto")))})
                    if act == "fetch":
                        return self._json(fetcher.install_choice(LIBRARY, ENGINE, cfg, data.get("name"), data.get("choice"), bool(data.get("replace"))))
                    if act == "search":
                        return self._json(LIBRARY.freesound_search(sc["freesound_key"], data.get("query", ""), data.get("license", "libre"),
                                                                   data.get("oneshot", True), int(data.get("page") or 1), sc["freesound_api"]))
                    if act == "add":
                        r = LIBRARY.freesound_add(sc["freesound_key"], data.get("item") or {}, data.get("name"),
                                                  data.get("type") if data.get("type") in SAMPLE_TYPES else None, sc["freesound_api"])
                        r["loaded"] = ENGINE.reload_sample(os.path.join(LIBRARY.dir, r["name"]), r["name"])
                        return self._json(r)
                except SampleError as e:
                    return self._json({"error": str(e)}, 400)
                return self._json({"error": "Ruta no encontrada"}, 404)

            if path.startswith("/api/github/"):
                cfg = load_config()
                act = path[len("/api/github/"):]
                if act == "test":
                    return self._json(github.test(cfg))
                if not github.configured(cfg):
                    return self._json({"error": "GitHub isn't set up. Open Settings." if data.get("lang") == "en" else "GitHub no está configurado. Abre Ajustes."}, 400)
                if act == "create-repo":
                    return self._json(github.create_repo(cfg))
                if act == "save":
                    return self._json(github.save_song(cfg, data.get("project") or {}, data.get("message", ""), data.get("slug")))
                if act == "relocate":
                    # 0.34.7: renombrar o mover a la ubicación de Ajustes una canción que ya está en GitHub
                    return self._json(github.relocate_song(cfg, data.get("src") or {}, data.get("slug") or "", data.get("project")))
                if act == "list":
                    return self._json({"songs": github.list_songs(cfg)})
                if act == "load":
                    return self._json(github.load_song(cfg, github.slugify(data.get("slug")), data.get("ref")))
                if act == "history":
                    return self._json({"commits": github.history(cfg, github.slugify(data.get("slug")))})
                return self._json({"error": "Ruta no encontrada"}, 404)

            if path.startswith("/api/appupdate/"):
                act = path[len("/api/appupdate/"):]
                cfg = load_config()
                lang = data.get("lang") or cfg.get("language") or "es"
                up = cfg.setdefault("updates", {})
                if act == "check":
                    appupdate.GITHUB_TOKEN = ((cfg.get("github") or {}).get("token") or "").strip()
                    appupdate.check(lang)
                elif act == "download":
                    appupdate.start_download()
                elif act == "install":
                    try:
                        r = appupdate.install(lang)
                    except ValueError as e:
                        return self._json({"error": str(e)}, 400)
                    return self._json({**appupdate.public(cfg), **r})
                elif act == "auto":
                    up["auto_check"] = bool(data.get("on"))
                    save_keys(cfg, ["updates"], "user", "updates")
                elif act == "skip":
                    up["skipped"] = str(data.get("version") or "")
                    save_keys(cfg, ["updates"], "user", "updates")
                else:
                    return self._json({"error": "Ruta no encontrada"}, 404)
                return self._json(appupdate.public(cfg))

            if path.startswith("/api/plugins/"):
                act = path[len("/api/plugins/"):]
                cfg = load_config()
                pl = cfg.setdefault("plugins", {})
                name = str(data.get("name") or "")
                try:
                    if act == "enable":
                        cur = set(pl.get("disabled") or [])
                        (cur.discard if data.get("on") else cur.add)(name)
                        pl["disabled"] = sorted(cur)
                        save_keys(cfg, ["plugins"], "user", "plugins")
                    elif act == "prefer":
                        cur = set(pl.get("preferred") or [])
                        (cur.add if data.get("on") else cur.discard)(name)
                        pl["preferred"] = sorted(cur)
                        save_keys(cfg, ["plugins"], "user", "plugins")
                    elif act == "install":
                        r = install_any(cfg, data.get("url"), data.get("names"))
                        return self._json({**r, "skills": skillset.public(skillset.scan(cfg)),
                                           "plugins": pluginset.public(pluginset.scan(cfg))})
                    elif act == "remove":
                        pluginset.remove(name)
                    elif act == "check":
                        pluginset.GITHUB_TOKEN = ((cfg.get("github") or {}).get("token") or "").strip()
                        if name:
                            pluginset.check_one(name)
                        else:
                            pluginset.check_all()
                        PLUGIN_UPDATES["checked_at"] = int(time.time())
                    elif act == "update":
                        names = [name] if name else [p["name"] for p in pluginset.scan(cfg) if (p["update"] or {}).get("available")]
                        done = []
                        for n in names:
                            pluginset.update(n)
                            done.append(n)
                        return self._json({"updated": done, "skills": skillset.public(skillset.scan(cfg)),
                                           "plugins": pluginset.public(pluginset.scan(cfg))})
                    elif act == "autoupdate":
                        pl["auto_update"] = bool(data.get("on"))
                        save_keys(cfg, ["plugins"], "user", "plugins")
                    else:
                        return self._json({"error": "Ruta no encontrada"}, 404)
                except (pluginset.PluginError, skillset.SkillError) as e:
                    return self._json({"error": str(e)}, 400)
                return self._json({"skills": skillset.public(skillset.scan(cfg)),
                                   "plugins": pluginset.public(pluginset.scan(cfg))})

            if path == "/api/knowledge/rebuild":
                # Botón «Reconstruir índice»: se borra y se rehace desde los Markdown instalados (no se pierde nada)
                r = skillset.rebuild_index(load_config())
                return self._json({**{k: v for k, v in r.items() if k != "ids"}, "knowledge": knowledge_status()},
                                  500 if r.get("error") else 200)

            if path.startswith("/api/skills/"):
                act = path[len("/api/skills/"):]
                cfg = load_config()
                sk = cfg.setdefault("skills", {})
                name = str(data.get("name") or "")
                try:
                    if act in ("enable", "pin"):
                        key = "disabled" if act == "enable" else "pinned"
                        cur = set(sk.get(key) or [])
                        on = bool(data.get("on"))
                        if (act == "enable") == on:
                            cur.discard(name)
                        else:
                            cur.add(name)
                        sk[key] = sorted(cur)
                        if act == "enable":   # 0.21: las incluidas que vienen apagadas (p. ej. prosody-checker)
                            ons = set(sk.get("enabled") or [])
                            (ons.add if on else ons.discard)(name)
                            sk["enabled"] = sorted(ons)
                        save_keys(cfg, ["skills"], "user", "skills")
                    elif act == "install":
                        r = skillset.install(data.get("url"), cfg["github"].get("token", ""))
                        return self._json({**r, "skills": skillset.public(skillset.scan(cfg))})
                    elif act == "remove":
                        skillset.remove(cfg, name)
                    else:
                        return self._json({"error": "Ruta no encontrada"}, 404)
                except skillset.SkillError as e:
                    return self._json({"error": str(e)}, 400)
                return self._json({"skills": skillset.public(skillset.scan(cfg))})

            if path == "/api/record/start":
                d = paths.RECORDINGS
                os.makedirs(d, exist_ok=True)
                import time as _t
                name = github.slugify(data.get("name") or "cancion") + _t.strftime("-%Y%m%d-%H%M%S") + ".wav"
                if not ENGINE.record_start(os.path.join(d, name)):
                    return self._json({"error": "Para grabar hace falta el motor de sonido (SuperCollider) en marcha."
                                       if data.get("lang") != "en" else "Recording needs the sound engine (SuperCollider) running."}, 400)
                # Con "seconds" la app para sola (Exportar): nadie tiene que pulsar «parar».
                secs = 0
                try:
                    secs = max(0.0, min(float(data.get("seconds") or 0), 14400.0))
                except (TypeError, ValueError):
                    secs = 0
                if secs:
                    import threading as _th
                    global _REC_TIMER
                    if _REC_TIMER:
                        _REC_TIMER.cancel()
                    _REC_TIMER = _th.Timer(secs, ENGINE.record_stop)
                    _REC_TIMER.daemon = True
                    _REC_TIMER.start()
                return self._json({"ok": True, "name": name, "folder": d, "seconds": secs})
            if path == "/api/record/stop":
                if _REC_TIMER:
                    _REC_TIMER.cancel()
                ENGINE.record_stop()
                return self._json({"ok": True})

            if path == "/api/engine/start":
                return self._json(ENGINE.start())
            if path == "/api/audio/restart":
                # «Reconectar audio» (opcional: otra salida). La salida elegida se guarda para el próximo arranque.
                if not self._same_origin():
                    return self._json({"error": "forbidden"}, 403)
                out = data.get("out")
                if out is not None:
                    update_config(lambda cfg: cfg.setdefault("audio", {}).__setitem__("out", str(out or "")[:200]), "user", "audio output")
                threading.Thread(target=ENGINE.restart_audio, args=(out,), daemon=True).start()
                return self._json({"ok": True})
            if path == "/api/engine/stop":
                ENGINE.stop()
                return self._json(ENGINE.status())
            if path.startswith("/api/file/"):
                if not self._same_origin():
                    return self._json({"error": "forbidden"}, 403)
                lang = data.get("lang")
                try:
                    if path == "/api/file/info":
                        return self._json(tfiles.info())
                    if path == "/api/file/dialog":
                        return self._json(tfiles.dialog(data.get("mode", "open"), data.get("name", ""), data.get("dir", ""), data.get("title", "")))
                    if path == "/api/file/read":
                        r = tfiles.read(data.get("path"))
                        if not str(r["path"]).lower().endswith(".txt"):
                            sx = tfiles.read_score(r["path"])
                            if sx:
                                # cancion.tidal + cancion.musicxml: la partitura viaja con el código
                                try:
                                    r["score"] = scoremod.to_json(scoremod.from_musicxml(sx["xml"]))
                                    r["score_path"], r["score_mtime"] = sx["path"], sx["mtime"]
                                except (ValueError, ET_ParseError) as e:
                                    r["score_error"] = str(e)
                        return self._json(r)
                    if path == "/api/file/write":
                        r = tfiles.write(data.get("path"), data.get("content", ""), bool(data.get("overwrite", True)))
                        sc = scoremod.normalize(data.get("score")) if data.get("score") else None
                        if sc and sc["parts"] and not r.get("exists"):
                            w = tfiles.write_score(r["path"], scoremod.to_musicxml(sc, data.get("title") or os.path.splitext(r["name"])[0]))
                            r["score_path"], r["score_mtime"] = w["path"], w["mtime"]
                        return self._json(r)
                    if path == "/api/file/list":
                        return self._json(tfiles.list_dir(data.get("dir", "")))
                    if path == "/api/file/trash":
                        return self._json(tfiles.trash(data.get("path"), data.get("mtime"), data.get("size")))
                except (tfiles.FileError, OSError) as e:
                    msg = str(e) if isinstance(e, tfiles.FileError) else f"{e.strerror or e}|{e.strerror or e}"
                    es, _, en = msg.partition("|")
                    return self._json({"error": en if lang == "en" and en else es}, 400)
            if path == "/api/eval":
                return self._json(ENGINE.eval(data.get("code", "")))
            if path == "/api/export/length":
                return self._json(*exportrender.api_length(data, TIMELINE))
            if path == "/api/export/start":
                return self._json(*exportrender.api_start(data, TIMELINE, ENGINE, paths.RECORDINGS, github.slugify))
            if path == "/api/export/status":
                return self._json(*exportrender.api_status(data.get("id")))
            if path == "/api/export/cancel":
                return self._json({"ok": exportrender.JOBS.cancel(data.get("id") or "")})
            if path == "/api/timeline":
                return self._json(TIMELINE.query(data.get("tracks") or [], data.get("from", 0), data.get("to", 4)))
            if path == "/api/hush":
                return self._json(ENGINE.eval("hush"))
            return self._json({"error": "Ruta no encontrada"}, 404)
        except LLMError as e:
            return self._json({"error": str(e)}, 502)
        except github.GitHubError as e:
            return self._json({"error": github.translate(str(e), data.get("lang")), "status": e.status}, 502)
        except Exception as e:
            return self._json({"error": f"{type(e).__name__}: {e}"}, 500)


def check():
    """Diagnóstico rápido: python server/app.py --check"""
    lang = os.environ.get("TIDAL_STUDIO_LANG") or os.environ.get("LC_ALL") or os.environ.get("LANG") or "en"
    es = lang.lower().startswith("es")
    t = (lambda a, b: a if es else b)
    g = find_ghci()
    s = find_sclang()
    cfg = load_config()
    print(f"{t('Sistema', 'System'):14}{platform.system()} {platform.release()} ({platform.machine()})")
    print(f"{'Python:':14}{sys.version.split()[0]}")
    print(f"{'GHCi (Tidal):':14}{g or t('NO encontrado', 'NOT found')}")
    print(f"{'sclang (SC):':14}{s or t('NO encontrado', 'NOT found')}")
    ok = llm_configured(cfg)
    print(f"{t('IA:', 'AI:'):14}{cfg['provider']} -> {t('configurada', 'configured') if ok else t('sin configurar', 'not configured')}")
    if not g or not s:
        print("\n" + t("Falta algo: ejecuta el instalador (install.sh / install.bat). "
                       "Mientras tanto el estudio funciona en modo simulación (sin sonido).",
                       "Something is missing: run the installer (install.sh / install.bat). "
                       "Meanwhile the studio runs in simulation mode (no sound)."))


def _studio_running(port):
    """True si en ese puerto responde un Tidal Studio (p. ej. abierto en otra ventana)."""
    import urllib.request
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=2) as r:
            return r.status == 200 and b"{" in r.read(200)
    except Exception:
        return False


def _write_port_file(port):
    if ARGS.port_file:
        tmp = ARGS.port_file + ".tmp"
        with open(tmp, "w") as f:
            f.write(str(port))
        os.replace(tmp, ARGS.port_file)


def _graceful_signals():
    """SIGINT/SIGTERM apagan el estudio ordenadamente (la app de Mac los usa al salir).
    Con TIDAL_STUDIO_WATCH_PARENT=1 (app de Mac) el servidor y todo lo que arranca (sclang, scsynth,
    ghci) van en su propio grupo de procesos, y si la app muere sin avisar el servidor se apaga solo."""
    import signal

    def stop(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    if os.environ.get("TIDAL_STUDIO_WATCH_PARENT") == "1" and hasattr(os, "setpgrp"):
        try:
            os.setpgrp()
        except OSError:
            pass
        parent = os.getppid()

        def watch():
            while os.getppid() == parent:
                time.sleep(2)
            print("[server] La app se ha cerrado: apago el estudio / app closed, shutting down")
            os.kill(os.getpid(), signal.SIGTERM)
        threading.Thread(target=watch, daemon=True).start()


def _kill_group():
    """Al salir desde la app de Mac, no dejar vivo nada de lo que arrancamos (p. ej. scsynth)."""
    if os.environ.get("TIDAL_STUDIO_WATCH_PARENT") != "1" or not hasattr(os, "killpg"):
        return
    import signal
    try:
        if os.getpgrp() == os.getpid():
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            os.killpg(os.getpid(), signal.SIGTERM)
    except OSError:
        pass


SERVER = None


def main():
    global ARGS, SERVER
    ap = argparse.ArgumentParser(description="Tidal Studio")
    ap.add_argument("--port", type=int, default=int(os.environ.get("TIDAL_STUDIO_PORT", 8765)))
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--insecure-ssl", action="store_true",
                    help="No comprobar certificados SSL en las descargas (último recurso; ver server/net.py)")
    ap.add_argument("--no-engine", action="store_true", help="No arrancar SuperCollider/Tidal automáticamente")
    ap.add_argument("--allow-remote", action="store_true", help="Permitir acceso desde otros equipos (no recomendado)")
    ap.add_argument("--check", action="store_true", help="Comprobar la instalación y salir")
    ap.add_argument("--port-file", help="Escribir aquí el puerto en uso (lo usa la app de Mac)")
    ARGS = ap.parse_args()
    if ARGS.insecure_ssl:
        net.FORCE_INSECURE = True

    shellenv.start()
    if not ARGS.check:
        ccdetect.start(load_config)
    if ARGS.check:
        shellenv.wait(12)
        check()
        return

    if ARGS.allow_remote:
        print("[AVISO] --allow-remote: cualquiera en tu red puede controlar el estudio y ejecutar código Tidal. Úsalo solo en redes de confianza.", file=sys.stderr)
    host = "0.0.0.0" if ARGS.allow_remote else "127.0.0.1"  # nosec B104
    port = ARGS.port
    server = None
    for port in range(ARGS.port, ARGS.port + 10):
        try:
            server = ThreadingHTTPServer((host, port), Handler)
            break
        except OSError:
            # ¿Ya hay un Tidal Studio abierto en este puerto? Entonces solo abrimos el navegador.
            if _studio_running(port):
                url = f"http://localhost:{port}"
                _write_port_file(port)
                print(f"\n🎛  Tidal Studio ya estaba abierto / is already running: {url}\n")
                if not ARGS.no_browser:
                    webbrowser.open(url)
                return
            print(f"[server] Puerto {port} ocupado por otro programa, pruebo el siguiente / port busy, trying the next one")
    if server is None:
        print(f"No hay puertos libres entre {ARGS.port} y {ARGS.port + 9} / no free port. Usa --port.")
        sys.exit(1)
    SERVER = server
    url = f"http://localhost:{port}"
    print(f"\n🎛  Tidal Studio listo en {url}\n   (Ctrl+C para salir)\n")
    _graceful_signals()
    _write_port_file(port)
    try:   # instrumentos WAV de antes de la 0.9: se suben de nivel antes de que SuperDirt los cargue
        lv = INSTLIB.level_old()
        if lv:
            print(f"[instrumentos] nivel corregido: {', '.join(lv)}")
    except Exception as e:  # noqa: BLE001
        print(f"[instrumentos] {e}")
    ENGINE.audio_out = str((load_config().get("audio") or {}).get("out") or "")
    ENGINE.tracks = tracklimit.count(load_config())
    limits.apply(load_config())
    ENGINE.boot_dir = paths.CACHE
    if not ARGS.no_engine:
        threading.Thread(target=ENGINE.start, daemon=True).start()
    threading.Thread(target=update_plugins_on_start, daemon=True).start()
    threading.Thread(target=index_skills_on_start, daemon=True).start()
    threading.Thread(target=app_update_loop, daemon=True).start()
    if AT:
        threading.Thread(target=autotune_loop, daemon=True).start()
    _live["backup"] = bool(MEMORY and memory_cfg().get("backup") and github.configured(load_config()))
    appupdate.GITHUB_TOKEN = pluginset.GITHUB_TOKEN = ((load_config().get("github") or {}).get("token") or "").strip()
    if _live["backup"]:
        schedule_backup(8)   # al arrancar: trae lo de GitHub (p. ej. en un ordenador nuevo) y sube lo pendiente
    if not ARGS.no_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url)).start()
    try:
        ENGINE.start_event_listener()
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        print("\nApagando…", flush=True)
        import faulthandler
        faulthandler.dump_traceback_later(8, exit=True)  # never hang on the way out (prints where it was stuck)
        ENGINE.stop()
        TIMELINE.close()
        server.server_close()
        _kill_group()
        print("[server] stopped / parado", flush=True)


ARGS = None

if __name__ == "__main__":
    main()
