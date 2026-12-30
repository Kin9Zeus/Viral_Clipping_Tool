"""Paso 1: descargar el video (YouTube u otro sitio compatible con yt-dlp) o adoptar un archivo local."""
from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .paths import ROOT, WORK
from .util import ffmpeg_bin, log, probe, read_json, slugify, write_json


class Job:
    """Carpeta de trabajo de un video: workspace/<id>/ con todos los intermedios."""

    def __init__(self, job_id: str):
        self.id = job_id
        self.dir = WORK / job_id
        self.source = self.dir / "source.mp4"
        self.info_file = self.dir / "info.json"
        self.transcript_file = self.dir / "transcript.json"
        self.audio_file = self.dir / "audio.wav"
        self.candidates_file = self.dir / "candidates.md"
        self.transcript_md = self.dir / "transcript.md"
        self.selection_file = self.dir / "selection.json"

    @classmethod
    def existing(cls, job_id: str) -> "Job":
        job = cls(job_id)
        if not job.dir.exists():
            known = ", ".join(sorted(p.name for p in WORK.glob("*") if p.is_dir())) or "(ninguno)"
            raise RuntimeError(f"No existe el trabajo '{job_id}'. Trabajos: {known}")
        return job

    @property
    def info(self) -> dict:
        return read_json(self.info_file, {}) or {}


def _is_url(text: str) -> bool:
    return text.lower().startswith(("http://", "https://"))


def _trim_info(info: dict) -> dict:
    keep = [
        "id", "title", "channel", "uploader", "duration", "upload_date", "language", "license",
        "description", "webpage_url", "width", "height", "chapters", "heatmap", "view_count",
        "like_count", "categories", "tags", "thumbnail",
    ]
    out = {k: info.get(k) for k in keep if info.get(k) is not None}
    if out.get("description"):
        out["description"] = out["description"][:1500]
    if out.get("tags"):
        out["tags"] = out["tags"][:15]
    return out


def _cookie_path(cookies_file: str | None) -> str | None:
    if not cookies_file:
        return None
    p = Path(cookies_file)
    p = p if p.is_absolute() else ROOT / p
    if not p.exists():
        raise RuntimeError(f"No encuentro el archivo de cookies: {p}")
    return str(p)


def _ydl_base(cookies_browser: str | None, cookies_file: str | None = None) -> dict:
    opts = {
        "quiet": True, "no_warnings": True, "noprogress": True, "noplaylist": True,
        "js_runtimes": {"node": {}}, "ffmpeg_location": str(Path(ffmpeg_bin()).parent),
        "retries": 5, "socket_timeout": 30,
    }
    cf = _cookie_path(cookies_file)
    if cf:
        opts["cookiefile"] = cf          # archivo Netscape exportado por el usuario; nunca se imprime ni se copia
    elif cookies_browser:
        opts["cookiesfrombrowser"] = (cookies_browser,)
    return opts


def fetch_video(source: str, max_height: int = 1080, cookies_browser: str | None = None,
                cookies_file: str | None = None) -> Job:
    """Prepara el trabajo. Para URLs descarga SOLO el audio (≈60 MB por cada 3 h, en segundos): el video se baja
    después, únicamente los tramos de los clips elegidos (`fetch_section`). Los archivos locales se adoptan tal cual."""
    if not _is_url(source):
        return _adopt_local(Path(source))

    import yt_dlp

    base = _ydl_base(cookies_browser, cookies_file)
    with yt_dlp.YoutubeDL({**base, "skip_download": True}) as ydl:
        info = ydl.extract_info(source, download=False)
    vid = info.get("id") or slugify(info.get("title", "video"))
    job = Job(str(vid))
    job.dir.mkdir(parents=True, exist_ok=True)
    write_json(job.info_file, {**_trim_info(info), "max_height": max_height, "cookies_browser": cookies_browser, "cookies_file": cookies_file})

    if job.audio_file.exists() or job.source.exists():
        log("✓ Audio/video ya descargado")
        return job

    log(f"↓ Descargando solo el audio de «{info.get('title')}» ({(info.get('duration') or 0) // 60} min)…")
    opts = {**base, "format": "ba[abr<=70]/wa/ba", "outtmpl": str(job.dir / "audio_src.%(ext)s"),
            "concurrent_fragment_downloads": 4}
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([source])
    src = next((p for p in job.dir.glob("audio_src.*") if p.suffix not in (".part", ".ytdl")), None)
    if src is None:
        raise RuntimeError("yt-dlp terminó sin generar el audio.")
    from .util import run_ffmpeg
    run_ffmpeg(["-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(job.audio_file)],
               desc="audio a 16 kHz")
    src.unlink(missing_ok=True)
    log(f"✓ Audio listo ({job.audio_file.stat().st_size / 1e6:.0f} MB)")
    return job


def fetch_section(job: Job, start: float, end: float) -> tuple[Path, float]:
    """Video (≤max_height) solo del tramo [start, end] → (archivo, instante del video original en el que empieza).
    Si el trabajo ya tiene `source.mp4` completo se usa ese (desplazamiento 0)."""
    if job.source.exists():
        return job.source, 0.0
    info = job.info
    dur = info.get("duration") or end
    start, end = max(0.0, start), min(float(dur), end)
    dest = job.dir / "sections" / f"{int(start)}-{int(end)}.mp4"
    if dest.exists():
        return dest, start
    dest.parent.mkdir(parents=True, exist_ok=True)
    import yt_dlp
    from yt_dlp.utils import download_range_func

    mh = int(info.get("max_height") or 1080)
    opts = {
        **_ydl_base(info.get("cookies_browser"), info.get("cookies_file")),
        "format": f"bv*[height<={mh}][ext=mp4]+ba[ext=m4a]/bv*[height<={mh}]+ba/b[height<={mh}]/b",
        "merge_output_format": "mp4",
        "outtmpl": str(dest.with_suffix(".%(ext)s")),
        "download_ranges": download_range_func(None, [(start, end)]),
        "force_keyframes_at_cuts": True,
        "concurrent_fragment_downloads": 4,
        "external_downloader_args": {"ffmpeg_i": ["-rw_timeout", "30000000"]},   # no colgarse si el servidor estrangula
    }
    log(f"   ↓ Descargando solo el tramo {start:.0f}–{end:.0f} s ({(end - start):.0f} s de video)…")
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([info["webpage_url"]])
    if not dest.exists():
        found = [p for p in dest.parent.glob(dest.stem + ".*") if p.suffix not in (".part", ".ytdl")]
        if not found:
            raise RuntimeError("yt-dlp no generó el tramo de video.")
        _remux_to_mp4(found[0], dest)
    return dest, start


def _remux_to_mp4(src: Path, dst: Path) -> None:
    from .util import run_ffmpeg
    run_ffmpeg(["-i", str(src), "-c", "copy", str(dst)], desc="remux a mp4")
    if src != dst:
        src.unlink(missing_ok=True)


def _adopt_local(path: Path) -> Job:
    path = path.expanduser().resolve()
    if not path.exists():
        raise RuntimeError(f"No existe el archivo: {path}")
    digest = hashlib.sha1(str(path).encode("utf-8") + str(path.stat().st_size).encode()).hexdigest()[:6]
    job = Job(f"{slugify(path.stem, 40)}-{digest}")
    job.dir.mkdir(parents=True, exist_ok=True)
    if not job.source.exists():
        if path.suffix.lower() == ".mp4":
            shutil.copy2(path, job.source)
        else:
            _remux_to_mp4_transcode(path, job.source)
    meta = probe(job.source)
    write_json(
        job.info_file,
        {"id": job.id, "title": path.stem, "duration": meta["duration"], "width": meta["width"],
         "height": meta["height"], "webpage_url": str(path), "channel": "(archivo local)"},
    )
    log(f"✓ Archivo local adoptado: {job.source}")
    return job


def _remux_to_mp4_transcode(src: Path, dst: Path) -> None:
    from .util import run_ffmpeg
    try:
        run_ffmpeg(["-i", str(src), "-c", "copy", "-movflags", "+faststart", str(dst)], desc="remux a mp4")
    except RuntimeError:
        run_ffmpeg(["-i", str(src), "-c:v", "libx264", "-crf", "18", "-c:a", "aac", str(dst)], desc="transcodificar a mp4")
