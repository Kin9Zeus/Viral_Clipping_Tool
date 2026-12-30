"""Lectura del video fuente antes de encuadrarlo: barras negras (letterbox / pillarbox).

Muchos videos traen bandas negras arriba y abajo (o a los lados, si son verticales metidos en un cuadro 16:9).
Si no se quitan, el recorte `fill` las incluye y el `fit_blur` las deja dentro del video pequeño. Aquí se
detecta el rectángulo de contenido con `cropdetect` en varios instantes y se usa la unión de todos (una escena
oscura no puede recortar de más); el corte del clip lo aplica antes de cualquier otra cosa, y el resto del
pipeline trabaja con el tamaño ya recortado.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from .util import ffmpeg_bin

_CROP = re.compile(r"crop=(\d+):(\d+):(\d+):(\d+)")
SAMPLES = 5            # instantes repartidos por el tramo
SAMPLE_SECONDS = 1.5   # duración de cada muestra
MIN_CUT = 0.03         # menos de un 3 % de banda no merece recorte
MIN_AREA = 0.25        # nunca dejar menos de la cuarta parte del cuadro
MIN_VALID = 3          # muestras válidas necesarias para fiarse


def parse_cropdetect(text: str) -> tuple[int, int, int, int] | None:
    """Último `crop=w:h:x:y` de la salida de cropdetect (con reset=0 es el acumulado de la muestra)."""
    found = _CROP.findall(text)
    if not found:
        return None
    w, h, x, y = (int(v) for v in found[-1])
    return (w, h, x, y) if w > 0 and h > 0 else None


def union_rect(rects: list[tuple[int, int, int, int]]) -> tuple[int, int, int, int]:
    x1 = min(x for _, _, x, _ in rects)
    y1 = min(y for _, _, _, y in rects)
    x2 = max(x + w for w, _, x, _ in rects)
    y2 = max(y + h for _, h, _, y in rects)
    return (x2 - x1, y2 - y1, x1, y1)


def decide_crop(rects: list[tuple[int, int, int, int]], W: int, H: int) -> tuple[int, int, int, int] | None:
    """Del conjunto de rectángulos medidos al recorte final, o None si no hay bandas que valga la pena quitar."""
    if len(rects) < MIN_VALID:
        return None
    w, h, x, y = union_rect(rects)
    w, h = min(w, W), min(h, H)
    x, y = max(0, x), max(0, y)
    if 1 - w / W < MIN_CUT:      # sin bandas laterales: se conserva todo el ancho
        w, x = W, 0
    if 1 - h / H < MIN_CUT:      # sin bandas arriba/abajo: se conserva todo el alto
        h, y = H, 0
    if (w, h) == (W, H):
        return None
    if w * h < MIN_AREA * W * H:
        return None
    w, h, x, y = w - w % 2, h - h % 2, x + x % 2, y + y % 2   # YUV 4:2:0 exige medidas pares
    if x + w > W:
        w = (W - x) - (W - x) % 2
    if y + h > H:
        h = (H - y) - (H - y) % 2
    return (w, h, x, y)


def detect_content_rect(video: Path, t0: float, t1: float, W: int, H: int) -> tuple[int, int, int, int] | None:
    """Rectángulo (w, h, x, y) del contenido real de `video` entre los segundos t0 y t1, o None si ocupa todo el cuadro."""
    t0, t1 = max(0.0, t0), max(t0 + 0.5, t1)
    span = max(0.0, t1 - t0 - SAMPLE_SECONDS)
    rects = []
    for k in range(SAMPLES):
        t = t0 + span * (k / (SAMPLES - 1) if SAMPLES > 1 else 0)
        cmd = [ffmpeg_bin(), "-hide_banner", "-nostats", "-ss", f"{t:.3f}", "-t", f"{SAMPLE_SECONDS}", "-i", str(video),
               "-an", "-vf", "cropdetect=limit=24:round=2:reset=0", "-f", "null", "-"]
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        except subprocess.TimeoutExpired:
            continue
        r = parse_cropdetect(res.stderr)
        if r:
            rects.append(r)
    return decide_crop(rects, W, H)
