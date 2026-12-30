"""Revisión automática de cada clip ya renderizado: mide en vez de suponer.

Qué mira (todo sobre el MP4 final, no sobre lo que el motor «creyó» hacer):
- formato (1080x1920) y duración respecto a lo esperado;
- imagen negra, imagen congelada, silencio (sobre todo al inicio) y sonoridad (LUFS);
- en planos con una persona (fill / native): si la cara se ve y si los subtítulos la tapan;
- una hoja de contacto (6 fotogramas) para revisarla de un vistazo.

Devuelve avisos en español; el render decide qué hacer (p. ej. volver a un encuadre más seguro si se perdió la cara).
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .util import ffmpeg_bin, probe, run_ffmpeg

LUFS_TOLERANCE = 2.0
BLACK_MAX = 1.0        # s de negro total tolerados
FREEZE_MAX = 2.5       # s seguidos de imagen congelada
SILENCE_START_MAX = 0.7
SILENCE_SHARE_MAX = 0.4
FACE_SAMPLES = 8
FACE_MIN_SCORE = 0.6
CAPTION_BAND_H = 300   # alto aproximado del bloque de subtítulos sobre su línea base
CAPTION_OVERLAP = 0.25  # fracción del rostro tapada que se considera un problema

_BLACK = re.compile(r"black_start:([\d.]+)\s+black_end:([\d.]+)\s+black_duration:([\d.]+)")
_FREEZE_START = re.compile(r"freeze_start:\s*([\d.]+)")
_FREEZE_DUR = re.compile(r"freeze_duration:\s*([\d.]+)")
_SIL_START = re.compile(r"silence_start:\s*(-?[\d.]+)")
_SIL_END = re.compile(r"silence_end:\s*(-?[\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)")
_LUFS = re.compile(r"Integrated loudness:\s*I:\s*(-?[\d.]+|-inf)\s*LUFS")


def parse_report(text: str, duration: float) -> dict:
    """Interpreta la salida de blackdetect, freezedetect, silencedetect y ebur128."""
    black = sum(float(m.group(3)) for m in _BLACK.finditer(text))
    freezes: list[float] = []
    f_start = None
    silences: list[tuple[float, float]] = []   # (inicio, duración)
    start = None
    for line in text.splitlines():
        mf = _FREEZE_START.search(line)
        if mf:
            f_start = float(mf.group(1))
        md = _FREEZE_DUR.search(line)
        if md:
            freezes.append(float(md.group(1)))
            f_start = None
        ms = _SIL_START.search(line)
        if ms:
            start = max(0.0, float(ms.group(1)))
        me = _SIL_END.search(line)
        if me and start is not None:
            silences.append((start, float(me.group(2))))
            start = None
    if f_start is not None:   # congelado hasta el final del clip (ffmpeg no escribe su duración)
        freezes.append(max(0.0, duration - f_start))
    if start is not None:   # silencio hasta el final del clip
        silences.append((start, max(0.0, duration - start)))
    m = _LUFS.search(text)
    lufs = None
    if m:
        lufs = float("-inf") if m.group(1) == "-inf" else float(m.group(1))
    return {"negro_s": round(black, 2), "congelado_max_s": round(max(freezes), 2) if freezes else 0.0,
            "silencios": silences, "lufs": lufs}


def _analysis(video: Path, duration: float) -> dict:
    cmd = [ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(video),
           "-vf", "blackdetect=d=0.5:pic_th=0.97:pix_th=0.08,freezedetect=n=-60dB:d=1.5",
           "-af", "silencedetect=n=-45dB:d=0.6,ebur128=framelog=quiet", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    return parse_report(res.stderr, duration)


def contact_sheet(video: Path, dst: Path, duration: float, n: int = 6) -> Path:
    """Hoja de n fotogramas repartidos por el clip (para mirarla de un vistazo)."""
    fps = n / max(duration, 0.5)
    run_ffmpeg(["-i", str(video), "-vf", f"fps={fps:.4f},scale=270:480:flags=bicubic,tile={n}x1:padding=4:margin=4:color=0x202020",
                "-frames:v", "1", "-q:v", "3", str(dst)], desc="hoja de contacto")
    return dst


def face_stats(video: Path, duration: float, band_top: int | None) -> dict | None:
    """Fotogramas del clip final con una cara visible y con la cara tapada por los subtítulos (None si no hay detector)."""
    from .paths import YUNET
    if not YUNET.exists():
        return None
    import cv2
    import numpy as np

    W, H = 540, 960
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (W, H), FACE_MIN_SCORE, 0.3, 50)
    fps = FACE_SAMPLES / max(duration, 0.5)
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-an",
           "-vf", f"fps={fps:.4f},scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = seen = covered = 0
    k = 1920 / H
    while True:
        buf = proc.stdout.read(W * H * 3)
        if len(buf) < W * H * 3:
            break
        n += 1
        _, faces = det.detect(np.frombuffer(buf, dtype=np.uint8).reshape(H, W, 3))
        if faces is None or len(faces) == 0:
            continue
        seen += 1
        if band_top is not None:
            fx, fy, fw, fh = faces[int(np.argmax(faces[:, 2] * faces[:, 3]))][:4]
            top, bottom = fy * k, (fy + fh) * k
            over = max(0.0, bottom - max(top, band_top)) / max(1.0, bottom - top)
            if over >= CAPTION_OVERLAP:
                covered += 1
    proc.wait()
    if n == 0:
        return None
    return {"caras_visibles": round(seen / n, 2), "cara_tapada_por_subtitulos": round(covered / n, 2)}


def check_clip(video: Path, expected_duration: float, target_lufs: float, sheet: Path | None = None,
               band_top: int | None = None, faces: bool = False) -> dict:
    """Revisa un clip terminado. `faces=True` solo en planos de una persona (fill / native)."""
    avisos: list[str] = []
    meta = probe(video)
    if (meta["width"], meta["height"]) != (1080, 1920):
        avisos.append(f"tamaño {meta['width']}x{meta['height']} (se esperaba 1080x1920)")
    if abs(meta["duration"] - expected_duration) > 0.6:
        avisos.append(f"dura {meta['duration']:.1f}s y se esperaban {expected_duration:.1f}s")
    if not meta["has_audio"]:
        avisos.append("el clip no tiene audio")
    rep = _analysis(video, meta["duration"])
    if rep["negro_s"] > BLACK_MAX:
        avisos.append(f"{rep['negro_s']:.1f}s de imagen negra")
    if rep["congelado_max_s"] > FREEZE_MAX:
        avisos.append(f"imagen congelada {rep['congelado_max_s']:.1f}s seguidos")
    if rep["silencios"]:
        first_start, first_dur = rep["silencios"][0]
        if first_start <= 0.1 and first_dur >= SILENCE_START_MAX:
            avisos.append(f"silencio de {first_dur:.1f}s al inicio (mala retención)")
        share = sum(d for _, d in rep["silencios"]) / max(meta["duration"], 0.1)
        if share > SILENCE_SHARE_MAX:
            avisos.append(f"{share:.0%} del clip es silencio")
    lufs = rep["lufs"]
    if lufs is not None and lufs != float("-inf") and abs(lufs - target_lufs) > LUFS_TOLERANCE:
        avisos.append(f"sonoridad {lufs:.1f} LUFS (objetivo {target_lufs:.0f})")
    metr = {"duracion": round(meta["duration"], 1), "lufs": None if lufs is None else (None if lufs == float("-inf") else round(lufs, 1)),
            "negro_s": rep["negro_s"], "congelado_max_s": rep["congelado_max_s"]}
    if faces:
        try:
            fs = face_stats(video, meta["duration"], band_top)
        except Exception as exc:   # la revisión nunca debe tumbar el render
            fs = None
            metr["caras_error"] = str(exc)[:120]
        if fs:
            metr.update(fs)
            if fs["cara_tapada_por_subtitulos"] >= 0.3:
                avisos.append(f"los subtítulos tapan la cara en el {fs['cara_tapada_por_subtitulos']:.0%} de las muestras "
                              "(prueba captions.position: lower)")
    if sheet is not None:
        try:
            contact_sheet(video, sheet, meta["duration"])
        except Exception as exc:
            metr["hoja_error"] = str(exc)[:120]
            sheet = None
    return {"estado": "ok" if not avisos else "aviso", "avisos": avisos, "metricas": metr,
            "hoja": str(sheet) if sheet else None}
