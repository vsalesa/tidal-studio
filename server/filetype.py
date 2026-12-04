"""Valida que un archivo importado es lo que dice ser: extensión permitida + cabecera real (no solo los primeros bytes).

check_audio / check_image / check_zip / check_midi lanzan FileTypeError(«es|en») con un mensaje listo para la interfaz.
Es una barrera contra archivos corruptos o disfrazados; el resto de defensas (límites de tamaño, confinamiento de rutas
con pathsafe) siguen haciendo falta."""
import os
import struct

EXEC_EXT = (".exe", ".dll", ".sh", ".bat", ".cmd", ".ps1", ".command", ".app", ".py", ".pyc", ".js", ".mjs", ".jar",
            ".msi", ".dmg", ".pkg", ".deb", ".so", ".dylib", ".scpt", ".vbs", ".lnk", ".com", ".scr")
AUDIO_KINDS = {".wav": "wav", ".aif": "aiff", ".aiff": "aiff", ".flac": "flac", ".ogg": "ogg", ".mp3": "mp3"}
IMAGE_KINDS = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png"}


class FileTypeError(ValueError):
    pass


def _tracked(fn):
    """Cuenta en el panel Ajustes → Seguridad cada archivo revisado y cada rechazado (si el panel está disponible)."""
    def run(*a, **k):
        try:
            import guard
        except ImportError:  # usado fuera del servidor
            return fn(*a, **k)
        guard.STATS.bump("files_checked")
        try:
            return fn(*a, **k)
        except FileTypeError as e:
            guard.STATS.event("blocked_file", f"{(str(a[0]) if a and isinstance(a[0], str) else '')[:60]}: {str(e).split('|')[-1]}")
            raise
    run.__name__ = fn.__name__
    run.__doc__ = fn.__doc__
    return run


def _bad(es, en):
    raise FileTypeError(f"{es}|{en}")


def sniff(data):
    """Tipo según los primeros bytes: wav aiff flac ogg mp3 png jpeg zip midi sf2 xml, o None."""
    h = bytes(data[:16])
    if h[:4] == b"RIFF" and h[8:12] == b"WAVE":
        return "wav"
    if h[:4] == b"RIFF" and h[8:12] == b"sfbk":
        return "sf2"
    if h[:4] == b"FORM" and h[8:12] in (b"AIFF", b"AIFC"):
        return "aiff"
    if h[:4] == b"fLaC":
        return "flac"
    if h[:4] == b"OggS":
        return "ogg"
    if h[:3] == b"ID3" or (len(h) >= 2 and h[0] == 0xFF and h[1] & 0xE0 == 0xE0):
        return "mp3"
    if h[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if h[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if h[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
        return "zip"
    if h[:4] == b"MThd":
        return "midi"
    if bytes(data[:512]).lstrip(b"\xef\xbb\xbf \t\r\n")[:1] == b"<":
        return "xml"
    return None


def _wav(data):
    if len(data) < 44:
        _bad("WAV demasiado corto", "WAV too short")
    i = 12
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack("<I", data[i + 4:i + 8])[0]
        if cid == b"fmt ":
            if size < 16 or i + 8 + 16 > len(data):
                break
            fmt, ch, rate, _, _, bits = struct.unpack("<HHIIHH", data[i + 8:i + 24])
            if not 1 <= ch <= 8 or not 8000 <= rate <= 384000 or bits not in (8, 16, 24, 32, 64) or fmt not in (1, 3, 0xFFFE):
                _bad("Cabecera WAV no válida (canales, frecuencia o bits)", "Invalid WAV header (channels, sample rate or bits)")
            return
        i += 8 + size + (size & 1)
    _bad("WAV sin bloque «fmt»", "WAV without a 'fmt' chunk")


def _aiff(data):
    i = 12
    while i + 8 <= len(data):
        cid, size = data[i:i + 4], struct.unpack(">I", data[i + 4:i + 8])[0]
        if cid == b"COMM":
            if size < 18 or i + 8 + 18 > len(data):
                break
            ch, _, bits = struct.unpack(">hIh", data[i + 8:i + 16])
            if not 1 <= ch <= 8 or bits not in (8, 16, 24, 32):
                _bad("Cabecera AIFF no válida", "Invalid AIFF header")
            return
        i += 8 + size + (size & 1)
    _bad("AIFF sin bloque «COMM»", "AIFF without a 'COMM' chunk")


def _flac(data):
    if len(data) < 42 or data[4] & 0x7F != 0 or struct.unpack(">I", b"\0" + data[5:8])[0] != 34:
        _bad("Cabecera FLAC no válida", "Invalid FLAC header")
    rate = (data[18] << 12) | (data[19] << 4) | (data[20] >> 4)
    ch = ((data[20] >> 1) & 7) + 1
    if not 1000 <= rate <= 655350 or not 1 <= ch <= 8:
        _bad("FLAC con frecuencia o canales imposibles", "FLAC with impossible sample rate or channels")


def _ogg(data):
    if len(data) < 27 or data[4] != 0:
        _bad("Cabecera OGG no válida", "Invalid OGG header")


def _mp3(data):
    i = 0
    if data[:3] == b"ID3":
        if len(data) < 10:
            _bad("MP3 cortado", "Truncated MP3")
        i = 10 + ((data[6] & 0x7F) << 21 | (data[7] & 0x7F) << 14 | (data[8] & 0x7F) << 7 | (data[9] & 0x7F))
    j = data.find(b"\xff", i, i + 65536)
    while j >= 0 and j + 4 <= len(data):
        b1, b2 = data[j + 1], data[j + 2]
        if b1 & 0xE0 == 0xE0 and (b1 >> 3) & 3 != 1 and (b1 >> 1) & 3 != 0 and b2 >> 4 not in (0, 15) and (b2 >> 2) & 3 != 3:
            return
        j = data.find(b"\xff", j + 1, i + 65536)
    _bad("MP3 sin ningún fotograma válido", "MP3 without a valid frame")


_AUDIO_CHECK = {"wav": _wav, "aiff": _aiff, "flac": _flac, "ogg": _ogg, "mp3": _mp3}


@_tracked
def check_audio(filename, data):
    """Extensión de audio + cabecera real que coincide con ella. Devuelve el tipo (wav, aiff, flac, ogg, mp3)."""
    ext = os.path.splitext(str(filename or ""))[1].lower()
    want = AUDIO_KINDS.get(ext)
    if not want:
        _bad("Formato de audio no soportado (usa WAV, AIFF, FLAC, OGG o MP3)", "Unsupported audio format (use WAV, AIFF, FLAC, OGG or MP3)")
    got = sniff(data)
    if got != want:
        _bad(f"El archivo dice ser {want.upper()} pero por dentro es {got.upper() if got else 'otra cosa'}",
             f"The file claims to be {want.upper()} but it is {got.upper() if got else 'something else'} inside")
    _AUDIO_CHECK[want](bytes(data))
    return want


@_tracked
def check_image(filename, data):
    ext = os.path.splitext(str(filename or ""))[1].lower()
    want = IMAGE_KINDS.get(ext)
    if not want or sniff(data) != want:
        _bad("No es una imagen PNG o JPEG válida", "Not a valid PNG or JPEG image")
    return want


@_tracked
def check_midi(data):
    if sniff(data) != "midi" or len(data) < 14 or struct.unpack(">I", data[4:8])[0] < 6:
        _bad("No es un archivo MIDI válido", "Not a valid MIDI file")


@_tracked
def check_zip_names(names):
    """Un zip de instrumentos solo puede traer audio, SFZ/SF2 y texto: nada ejecutable ni rutas que salgan de la carpeta."""
    for n in names:
        norm = str(n).replace("\\", "/")
        parts = [p for p in norm.split("/") if p]
        if norm.startswith("/") or ".." in parts or (len(norm) > 1 and norm[1] == ":"):
            _bad(f"El zip trae una ruta peligrosa: {n}", f"The zip has a dangerous path: {n}")
        if os.path.splitext(norm)[1].lower() in EXEC_EXT:
            _bad(f"El zip trae un archivo ejecutable ({n}); no se importa", f"The zip contains an executable file ({n}); not imported")
