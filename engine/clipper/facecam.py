"""Streams con la cámara del streamer sobre un juego («facecam»): detección y composición juego + cámara en 9:16.

Un reencuadre que sigue la cara del streamer deja el juego fuera de cuadro. Aquí se reconoce el patrón (una sola
cara pequeña y fija en una esquina o lateral, con el resto del cuadro en movimiento) y se calcula el recorte de
la cámara y el de la zona de juego para apilarlos: juego arriba, cámara abajo.

El rectángulo de la cámara sale de los bordes: la media temporal del video deja nítidas las líneas fijas del
marco de la cámara y borrosa la acción del juego. Si no hay un borde claro se estima a partir del tamaño de la cara.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .paths import YUNET
from .util import ffmpeg_bin, probe

DET_W = 960            # ancho de análisis: una cara de cámara pequeña sigue siendo detectable
MAX_SAMPLES = 120
PRESENCE_MIN = 0.35    # fracción de muestras en las que debe verse la cara fija
MAX_FACE_H = 0.30      # una cara más alta que esto (del alto del cuadro) es un plano normal, no una facecam
MAX_FACE_W = 0.22
# Sin ningún borde del marco, la única pista es la cara: una cámara superpuesta está en pantalla casi siempre,
# mientras que alguien que pasa por una esquina en un directo en la calle, no.
PRESENCE_ESTIMATED = 0.6
CAM_ZONE_FACE_Y = 0.45  # a qué altura de la zona de cámara queda el centro de la cara


@dataclass
class Facecam:
    x: int
    y: int
    w: int
    h: int                 # rectángulo de la cámara en píxeles del video fuente
    fx: float
    fy: float
    fh: float              # centro y alto de la cara (px fuente)
    source: str            # «bordes» | «estimada» | «manual»
    presence: float = 1.0
    edges: tuple = (True, True, True, True)   # lados (izq., arriba, der., abajo) con borde confirmado; el resto es una estimación

    def as_dict(self) -> dict:
        return {"rect": [self.x, self.y, self.w, self.h], "fuente": self.source, "presencia": round(self.presence, 2)}


def _even(v: float) -> int:
    return int(round(v / 2)) * 2


def _frames(video: Path, dw: int, dh: int, fps: float):
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-an",
           "-vf", f"fps={fps:.4f},scale={dw}:{dh}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    size = dw * dh * 3
    try:
        while True:
            buf = proc.stdout.read(size)
            if len(buf) < size:
                break
            yield np.frombuffer(buf, dtype=np.uint8).reshape(dh, dw, 3)
    finally:
        proc.kill()
        proc.stdout.close()
        proc.wait()


def _edge(profile: np.ndarray, act: np.ndarray, lo: float, hi: float, near: str) -> int | None:
    """Borde de la cámara dentro de [lo, hi] en un perfil 1D (media de filas o columnas).

    Un candidato es un escalón claro en la imagen media (el marco fijo sobrevive a la media, la acción no) y,
    además, a su lado de fuera hay mucha más actividad temporal que dentro de la cámara (fondo quieto frente a
    un juego en movimiento). Se prueba del más cercano a la cara al más lejano (`near`: «hi» si la cara queda
    hacia el final del rango): así el marco gana al horizonte del juego y a los muebles del fondo de la cámara.
    """
    n = len(profile)
    a, b = int(max(8, min(lo, hi))), int(min(n - 9, max(lo, hi)))
    if b - a < 4:
        return None
    xs = np.arange(a, b + 1)
    step = np.abs(profile[xs + 1] - profile[xs - 1]) / 2.0
    thr = max(6.0, 2.5 * (float(np.median(step)) + 0.5))
    cand = xs[step >= thr]
    cand = cand[::-1] if near == "hi" else cand
    w = 6
    for x in sorted(cand.tolist(), key=lambda v: -v if near == "hi" else v):
        if near == "hi":
            inside, outside = act[x + 3: x + 3 + w], act[x - 3 - w: x - 3]
        else:
            inside, outside = act[x - 3 - w: x - 3], act[x + 3: x + 3 + w]
        if len(inside) == w and len(outside) == w and np.median(outside) >= 1.6 * np.median(inside) + 1.0:
            return int(x)
    return None


def _find_rect(mean: np.ndarray, sd: np.ndarray, face: tuple[float, float, float, float], dw: int, dh: int) -> tuple[tuple, tuple]:
    """Rectángulo de la cámara alrededor de la cara. Devuelve ((x0, y0, x1, y1), (izq., arriba, der., abajo) confirmados)."""
    fx0, fy0, fx1, fy1 = face
    fw, fh = fx1 - fx0, fy1 - fy0
    flags = [False] * 4
    r0, r1 = int(max(0, fy0)), int(min(dh, fy1))
    rows = mean[r0:r1, :].mean(axis=0)                  # perfil por columnas (franja de la cara)
    rows_act = np.median(sd[r0:r1, :], axis=0)
    # perfil por filas con las columnas a ambos lados de la cabeza: sin pelo ni hombros que parezcan un borde
    spans = [(int(max(0, a)), int(min(dw, b))) for a, b in ((fx0 - 0.7 * fw, fx0 - 0.1 * fw), (fx1 + 0.1 * fw, fx1 + 0.7 * fw))]
    spans = [(a, b) for a, b in spans if b - a >= 3] or [(int(fx0), int(fx1))]
    cols = np.concatenate([mean[:, a:b] for a, b in spans], axis=1).mean(axis=1)
    cols_act = np.median(np.concatenate([sd[:, a:b] for a, b in spans], axis=1), axis=1)

    if (e := _edge(rows, rows_act, fx0 - 2.6 * fw, fx0 - 0.1 * fw, "hi")) is not None:
        x0, flags[0] = float(e), True
    else:
        x0 = 0.0 if fx0 <= 2.4 * fw else fx0 - 0.85 * fw
    if (e := _edge(rows, rows_act, fx1 + 0.1 * fw, fx1 + 2.6 * fw, "lo")) is not None:
        x1, flags[2] = float(e), True
    else:
        x1 = float(dw) if dw - fx1 <= 2.4 * fw else fx1 + 0.85 * fw
    if (e := _edge(cols, cols_act, fy0 - 2.2 * fh, fy0 - 0.05 * fh, "hi")) is not None:
        y0, flags[1] = float(e), True
    else:
        y0 = 0.0 if fy0 <= 2.0 * fh else fy0 - 0.8 * fh
    if (e := _edge(cols, cols_act, fy1 + 0.1 * fh, fy1 + 2.2 * fh, "lo")) is not None:
        y1, flags[3] = float(e), True
    else:
        y1 = float(dh) if dh - fy1 <= 2.2 * fh else fy1 + 0.9 * fh
    return (max(0.0, x0), max(0.0, y0), min(float(dw), x1), min(float(dh), y1)), tuple(flags)


def _plausible(found: int, corner: bool, presence: float) -> bool:
    """¿Bastan las pistas? `found` = lados del marco confirmados; `corner` = la cara está en una esquina."""
    if found == 0:
        return corner and presence >= PRESENCE_ESTIMATED
    return corner or found >= 2


def detect_facecam(video: Path) -> Facecam | None:
    """¿Hay una cámara de streamer superpuesta a un juego u otro contenido? Devuelve su rectángulo o None."""
    import cv2

    meta = probe(video)
    W, H = meta["width"], meta["height"]
    if H >= W or not YUNET.exists():
        return None
    dw = min(W, DET_W)
    dh = _even(dw * H / W)
    k = W / dw
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (dw, dh), 0.6, 0.3, 50)
    fps = min(2.0, MAX_SAMPLES / max(meta["duration"], 1.0))

    acc = np.zeros((dh, dw), dtype=np.float32)
    acc2 = np.zeros((dh, dw), dtype=np.float32)
    clusters: list[dict] = []
    n = 0
    for frame in _frames(video, dw, dh, fps):
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY).astype(np.float32)
        acc += g
        acc2 += g * g
        _, faces = det.detect(frame)
        for f in (faces if faces is not None else []):
            x, y, w, h = (float(v) for v in f[:4])
            cx, cy = x + w / 2, y + h / 2
            for c in clusters:
                if c["last"] != n and abs(cx - c["cx"]) < 0.05 * dw and abs(cy - c["cy"]) < 0.07 * dh:
                    c["obs"].append((x, y, w, h))
                    c["cx"] += (cx - c["cx"]) / len(c["obs"])
                    c["cy"] += (cy - c["cy"]) / len(c["obs"])
                    c["last"] = n
                    break
            else:
                clusters.append({"cx": cx, "cy": cy, "obs": [(x, y, w, h)], "last": n})
        n += 1
    if n < 4:
        return None

    persistent = sorted(((len(c["obs"]) / n, np.median(np.array(c["obs"]), axis=0)) for c in clusters), key=lambda t: -t[0])
    persistent = [t for t in persistent if t[0] >= PRESENCE_MIN]
    if not persistent:
        return None
    # Las caras que aparecen de pasada (personajes del juego, público) no cuentan: solo las que compiten en presencia con la principal.
    rivals = [t for t in persistent if t[0] >= 0.6 * persistent[0][0]]
    if any(m[3] > MAX_FACE_H * dh or m[2] > MAX_FACE_W * dw for _, m in rivals):
        return None  # hay un primer plano normal: no es un juego con cámara
    if len(rivals) != 1:
        return None  # varias caras fijas (panel, dos cámaras): no se sabe cuál es «la cámara»
    persistent = rivals

    pres, (x, y, w, h) = persistent[0]
    cxr, cyr = (x + w / 2) / dw, (y + h / 2) / dh
    corner = (cxr < 0.30 or cxr > 0.70) and (cyr < 0.35 or cyr > 0.58)
    mean = acc / n
    sd = cv2.blur(np.sqrt(np.maximum(acc2 / n - mean * mean, 0.0)), (5, 5))   # actividad temporal por píxel
    (x0, y0, x1, y1), flags = _find_rect(mean, sd, (x, y, x + w, y + h), dw, dh)
    found = sum(flags)
    if not _plausible(found, corner, pres):
        return None
    if (x1 - x0) > 0.5 * dw or (y1 - y0) > 0.6 * dh or (x1 - x0) < 1.5 * w or (y1 - y0) < 1.3 * h:
        return None
    return Facecam(int(x0 * k), int(y0 * k), int((x1 - x0) * k), int((y1 - y0) * k),
                   (x + w / 2) * k, (y + h / 2) * k, h * k, "bordes" if found else "estimada", pres, flags)


def from_config(rect: list, W: int, H: int) -> Facecam:
    """Cámara indicada a mano en el perfil: [x, y, ancho, alto] como fracciones (0–1) del cuadro."""
    x, y, w, h = (float(v) for v in rect)
    px, py, pw, ph = int(x * W), int(y * H), int(w * W), int(h * H)
    return Facecam(px, py, pw, ph, px + pw / 2, py + ph * 0.45, ph * 0.42, "manual")


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def stack_geometry(fc: Facecam, W: int, H: int, share: float | str, fit: str) -> dict:
    """Recortes y tamaños para componer 1080×1920: zona de juego arriba y cámara debajo.

    `share` es la fracción del alto para el juego; con «auto» la cámara toma el alto que le corresponde por su
    proporción (entre 600 y 864 px), así no se recorta ni se amplía de más.
    """
    if share == "auto":
        C = _even(_clamp(1080 * fc.h / fc.w, 600, 864))
        G = 1920 - C
    else:
        G = _even(1920 * _clamp(float(share), 0.35, 0.7))
        C = 1920 - G
    # --- cámara: recorte que rellena la zona sin salirse del rectángulo detectado
    ins = [0.015 if ok else 0.04 for ok in fc.edges]   # un lado estimado deja más margen para no colar el juego
    rx, ry = fc.x + ins[0] * fc.w, fc.y + ins[1] * fc.h
    rw, rh = fc.w * (1 - ins[0] - ins[2]), fc.h * (1 - ins[1] - ins[3])
    a = 1080 / C
    if rw / rh > a:
        ch, cw = rh, rh * a
    else:
        cw, ch = rw, rw / a
    cx0 = _clamp(fc.fx - cw / 2, rx, rx + rw - cw)
    cy0 = _clamp(fc.fy - CAM_ZONE_FACE_Y * ch, ry, ry + rh - ch)
    cam = (_even(cw), _even(ch), int(cx0) // 2 * 2, int(cy0) // 2 * 2)

    geo = {"G": G, "C": C, "fit": fit, "cam": cam}
    if fit == "full":
        m = 0.015 * W   # zona que se difumina en la copia del juego para que la cámara no salga repetida
        mx, my = _clamp(fc.x - m, 0, W - 2), _clamp(fc.y - m, 0, H - 2)
        geo["mask"] = (_even(min(fc.w + 2 * m, W - mx)), _even(min(fc.h + 2 * m, H - my)), int(mx) // 2 * 2, int(my) // 2 * 2)
        return geo
    # --- juego: ventana centrada de la proporción de su zona, desplazada si hace falta para no repetir la cámara
    ag = 1080 / G
    gh, gw = float(H), H * ag
    if gw > W:
        gw, gh = float(W), W / ag
    gx, gy = (W - gw) / 2, (H - gh) / 2

    pad = 0.02 * W   # el marco de la cámara queda unos píxeles fuera del rectángulo detectado

    def overlaps(x: float) -> bool:
        return (x < fc.x + fc.w + pad and x + gw > fc.x - pad and gy < fc.y + fc.h + pad and gy + gh > fc.y - pad)

    if overlaps(gx):
        options = [_clamp(fc.x + fc.w + pad, 0, W - gw), _clamp(fc.x - pad - gw, 0, W - gw)]
        free = [x for x in options if not overlaps(x)]
        if free:
            gx = min(free, key=lambda x: abs(x - gx))
    geo["game"] = (_even(gw), _even(gh), int(gx) // 2 * 2, int(gy) // 2 * 2)
    geo["game_overlaps_cam"] = overlaps(gx)
    return geo


def stack_filter(geo: dict, assf: str) -> str:
    """Grafo de ffmpeg (entrada [0:v], salida [v]) que apila juego y cámara y dibuja los subtítulos."""
    G, C = geo["G"], geo["C"]
    cw, ch, cx, cy = geo["cam"]
    cam = f"crop={cw}:{ch}:{cx}:{cy},scale=1080:{C}:flags=lanczos" + (",unsharp=5:5:0.5" if cw < 700 else "") + ",setsar=1[cam]"
    if geo["fit"] == "full":
        small = max(2, round(G / 10))
        game = (
            "[0:v]split=3[g1][g2][c];"
            f"[g1]scale=108:{small}:force_original_aspect_ratio=increase,crop=108:{small},gblur=sigma=3,"
            f"scale=1080:{G}:flags=bicubic,eq=brightness=-0.14:saturation=1.15[gbg];"
            f"[g2]split[gf][gm];[gm]crop={geo['mask'][0]}:{geo['mask'][1]}:{geo['mask'][2]}:{geo['mask'][3]},boxblur={max(1, min(40, min(geo['mask'][0], geo['mask'][1]) // 4))}:3[mb];"
            f"[gf][mb]overlay={geo['mask'][2]}:{geo['mask'][3]},scale=1080:-2:flags=lanczos[gfg];"
            "[gbg][gfg]overlay=0:(H-h)/2,setsar=1[game];"
        )
    else:
        gw, gh, gx, gy = geo["game"]
        game = (
            "[0:v]split=2[g][c];"
            f"[g]crop={gw}:{gh}:{gx}:{gy},scale=1080:{G}:flags=lanczos,setsar=1[game];"
        )
    return f"{game}[c]{cam};[game][cam]vstack=inputs=2,{assf},format=yuv420p[v]"


def caption_base_y(position: str, G: int) -> int:
    """Línea base de los subtítulos en el diseño apilado: sobre la costura entre juego y cámara."""
    return {"lower": G + 40, "middle": G - 330, "upper": 640}.get(position, G + 40)


def describe(fc: Facecam | None) -> str:
    return "sin cámara" if fc is None else f"cámara {fc.w}x{fc.h} en ({fc.x},{fc.y}) [{fc.source}]"
