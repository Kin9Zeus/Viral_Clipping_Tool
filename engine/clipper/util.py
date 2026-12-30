"""Utilidades comunes: ffmpeg/ffprobe, JSON, nombres de archivo y tiempos."""
from __future__ import annotations

import glob
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path


def setup_console() -> None:
    """Windows usa cp1252 por defecto: forzamos UTF-8 para títulos con emoji o tildes."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def log(msg: str) -> None:
    print(msg, flush=True)


def _has_ass(ffmpeg: str) -> bool:
    """¿Este ffmpeg trae libass (filtro «ass»)? Sin él no se pueden dibujar los subtítulos."""
    try:
        out = subprocess.run([ffmpeg, "-hide_banner", "-filters"], capture_output=True, text=True, timeout=20).stdout
    except Exception:
        return False
    return re.search(r"\bass\b", out) is not None


def _candidates(name: str) -> list[str]:
    """Rutas posibles de ffmpeg/ffprobe, en orden de preferencia, sin repetir."""
    c: list[str] = []
    found = shutil.which(name)
    if found:
        c.append(found)
    if os.name == "nt":
        local = os.environ.get("LOCALAPPDATA", "")
        c += glob.glob(os.path.join(local, "Microsoft", "WinGet", "Packages", "Gyan.FFmpeg*", "**", "bin", name + ".exe"), recursive=True)
    else:
        # Homebrew: la fórmula `ffmpeg` actual NO incluye libass; `ffmpeg-full` sí, pero es keg-only (no está en el PATH).
        # Además las apps lanzadas desde Finder/Dock no heredan el PATH de la terminal.
        for d in ("/opt/homebrew/opt/ffmpeg-full/bin", "/usr/local/opt/ffmpeg-full/bin", "/opt/homebrew/bin",
                  "/usr/local/bin", "/opt/local/bin", "/usr/bin", os.path.expanduser("~/.local/bin")):
            cand = os.path.join(d, name)
            if os.path.isfile(cand) and os.access(cand, os.X_OK):
                c.append(cand)
    seen: set[str] = set()
    return [x for x in c if not (x in seen or seen.add(x))]


_FFMPEG_CACHE: dict[str, str] = {}


def which_tool(name: str) -> str:
    """ffmpeg: el primero que tenga libass (si ninguno, el primero). ffprobe: el de la misma carpeta que ese ffmpeg."""
    if name in _FFMPEG_CACHE:
        return _FFMPEG_CACHE[name]
    cands = _candidates(name)
    if not cands:
        raise RuntimeError(
            f"No encuentro '{name}'. Instala FFmpeg con libass (Windows: winget install Gyan.FFmpeg · macOS: brew install ffmpeg-full · Linux: apt install ffmpeg)."
        )
    if name == "ffmpeg":
        pick = next((x for x in cands if _has_ass(x)), cands[0])
    else:
        ff_dir = os.path.dirname(which_tool("ffmpeg"))
        pick = next((x for x in cands if os.path.dirname(x) == ff_dir), cands[0])
    _FFMPEG_CACHE[name] = pick
    return pick


def ffmpeg_bin() -> str:
    return which_tool("ffmpeg")


def ffprobe_bin() -> str:
    return which_tool("ffprobe")


def run_ffmpeg(args: list[str], cwd: Path | None = None, desc: str = "ffmpeg") -> subprocess.CompletedProcess:
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y", *args]
    res = subprocess.run(cmd, cwd=str(cwd) if cwd else None, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"{desc} falló (código {res.returncode}):\n{res.stderr.strip()[-1800:]}")
    return res


def probe(path: Path) -> dict:
    res = subprocess.run(
        [ffprobe_bin(), "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if res.returncode != 0:
        raise RuntimeError(f"ffprobe no pudo leer {path}: {res.stderr.strip()}")
    data = json.loads(res.stdout)
    v = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fr = v.get("avg_frame_rate", "0/1")
    try:
        n, d = fr.split("/")
        fps = float(n) / float(d) if float(d) else 0.0
    except Exception:
        fps = 0.0
    return {
        "width": int(v.get("width", 0)),
        "height": int(v.get("height", 0)),
        "fps": fps,
        "duration": float(data.get("format", {}).get("duration", 0) or 0),
        "has_audio": bool(a),
        "vcodec": v.get("codec_name"),
        "acodec": a.get("codec_name"),
    }


def read_json(path: Path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path: Path, data) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def slugify(text: str, maxlen: int = 60) -> str:
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return (text[:maxlen].strip("-")) or "sin-titulo"


def note_name(text: str, maxlen: int = 90) -> str:
    """Nombre válido de nota de Obsidian: sin caracteres prohibidos en archivos ni en wikilinks."""
    text = re.sub(r'[\\/:*?"<>|#^\[\]]', " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .")
    return text[:maxlen].strip() or "Sin título"


def fmt_ts(seconds: float, decimals: int = 1) -> str:
    seconds = max(0.0, float(seconds))
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds - h * 3600 - m * 60
    sec = f"{s:0{3 + decimals}.{decimals}f}" if decimals else f"{int(s):02d}"
    return f"{h}:{m:02d}:{sec}" if h else f"{m:02d}:{sec}"


def ass_ts(seconds: float) -> str:
    seconds = max(0.0, seconds)
    cs = int(round(seconds * 100))
    h, rem = divmod(cs, 360000)
    m, rem = divmod(rem, 6000)
    s, c = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{c:02d}"


def deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in (over or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def today() -> str:
    import datetime as _dt
    return _dt.date.today().isoformat()
