"""Reencuadre 9:16 inteligente: detección de caras (YuNet/OpenCV), hablante activo y cámara virtual.

Resultado: un archivo de comandos `sendcmd` de ffmpeg con la ruta (x, y, ancho, alto) del recorte para cada
fotograma. La cámara se mueve como un operador humano: quieta dentro de una zona muerta, y se desliza con
suavidad cuando el hablante se sale de ella. Los «punch-ins» de zoom van sobre la misma ruta.
"""
from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from .paths import YUNET
from .util import ffmpeg_bin, log, probe

SAMPLE_FPS = 5
DET_W = 640


@dataclass
class FaceTrack:
    tid: int
    cx: float
    cy: float
    last_t: float
    hist: list = field(default_factory=list)  # aspecto de la boca (desviación típica del ROI) por muestra


@dataclass
class Samples:
    t: list[float] = field(default_factory=list)
    cx: list[float | None] = field(default_factory=list)   # centro del hablante activo (px del video fuente)
    cy: list[float | None] = field(default_factory=list)
    fh: list[float | None] = field(default_factory=list)   # alto de la cara (px fuente)
    face_ratio: float = 0.0
    n_tracks: int = 0
    n_switches: int = 0
    asd_coverage: float = 0.0  # fracción del clip con hablante seguro según LR-ASD
    multi_ratio: float = 0.0  # fracción del tiempo con ≥2 personas de tamaño similar a la vez (no se sabe quién habla)


SWITCH_COST = 4.0   # coste de cambiar de hablante, en «muestras de actividad media»
MIN_TRACK_SAMPLES = 8  # pistas más cortas (1,6 s) se consideran ruido (cabezas del público, falsos positivos)


def _viterbi(score: np.ndarray, cost: float) -> list[int]:
    """Mejor secuencia de hablantes: maximiza la actividad acumulada penalizando cada cambio."""
    K, T = score.shape
    best = score[:, 0].copy()
    back = np.zeros((K, T), dtype=np.int32)
    for i in range(1, T):
        prev_best = best.max()
        prev_arg = int(best.argmax())
        stay = best
        switch = prev_best - cost
        new = np.where(stay >= switch, stay, switch) + score[:, i]
        back[:, i] = np.where(stay >= switch, np.arange(K), prev_arg)
        best = new
    seq = [int(best.argmax())]
    for i in range(T - 1, 0, -1):
        seq.append(int(back[seq[-1], i]))
    return seq[::-1]


def detect_speaker_path(video: Path) -> Samples:
    """Muestrea a 5 fps, detecta y sigue caras, mide la actividad de la boca de cada una y decide quién habla.

    La actividad = variación temporal del aspecto de la zona de la boca (boca abierta/cerrada al hablar), que es
    poco sensible a mover la cabeza. El hablante de cada instante sale de una búsqueda óptima (Viterbi) que
    penaliza los cambios, así un gesto o un falso positivo de pocos segundos no roba la cámara.
    """
    import cv2

    meta = probe(video)
    W, H = meta["width"], meta["height"]
    dw = DET_W if W > DET_W else W
    dh = int(round(dw * H / W / 2)) * 2
    scale = W / dw
    if not YUNET.exists():
        raise RuntimeError(f"Falta el modelo de caras: {YUNET}. Ejecuta `node scripts/setup.mjs`.")
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (dw, dh), 0.6, 0.3, 50)

    # Se decodifica a resolución completa (máx. 1920 de ancho): la caras se detectan en pequeño, pero la boca
    # se mide en el original, donde en un plano abierto ocupa decenas de píxeles en vez de unos pocos.
    fw = min(W, 1920)
    fh_ = int(round(fw * H / W / 2)) * 2
    k_full = fw / dw
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-an",
           "-vf", f"fps={SAMPLE_FPS},scale={fw}:{fh_}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    frame_bytes = fw * fh_ * 3

    tracks: dict[int, FaceTrack] = {}
    obs: dict[int, dict[int, tuple]] = {}   # tid -> {muestra: (cx, cy, alto, std_boca)}
    next_id = 0
    n = 0
    any_face: list[bool] = []
    while True:
        buf = proc.stdout.read(frame_bytes)
        if len(buf) < frame_bytes:
            break
        t = n / SAMPLE_FPS
        full = np.frombuffer(buf, dtype=np.uint8).reshape(fh_, fw, 3)
        frame = cv2.resize(full, (dw, dh), interpolation=cv2.INTER_AREA) if fw != dw else full
        _, faces = det.detect(frame)
        faces = faces if faces is not None else []
        gray = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY)
        pool = [(f[0] + f[2] / 2, f[1] + f[3] / 2, f[2], f[3]) for f in faces]
        pairs = sorted(
            ((abs(p[0] - tr.cx) + abs(p[1] - tr.cy), pi, tid)
             for pi, p in enumerate(pool) for tid, tr in tracks.items() if t - tr.last_t < 1.5),
            key=lambda z: z[0],
        )
        assigned: dict[int, tuple] = {}
        used: set[int] = set()
        for dist, pi, tid in pairs:
            if pi in used or tid in assigned or dist > 0.25 * dw:
                continue
            assigned[tid] = pool[pi]
            used.add(pi)
        for pi, p in enumerate(pool):
            if pi not in used:
                tracks[next_id] = FaceTrack(next_id, p[0], p[1], t)
                assigned[next_id] = p
                next_id += 1
        for tid, (cx, cy, w, h) in assigned.items():
            x0, x1 = int(max(0, (cx - 0.3 * w) * k_full)), int(min(fw, (cx + 0.3 * w) * k_full))
            y0, y1 = int(max(0, (cy + 0.05 * h) * k_full)), int(min(fh_, (cy + 0.5 * h) * k_full))
            mouth = float(cv2.resize(gray[y0:y1, x0:x1], (32, 16), interpolation=cv2.INTER_AREA).astype(np.float32).std()) if x1 > x0 and y1 > y0 else 0.0
            tr = tracks[tid]
            tr.cx, tr.cy, tr.last_t = cx, cy, t
            obs.setdefault(tid, {})[n] = (cx * scale, cy * scale, h * scale, mouth)
        any_face.append(bool(assigned))
        n += 1
    proc.wait()

    out = Samples(t=[i / SAMPLE_FPS for i in range(n)], cx=[None] * n, cy=[None] * n, fh=[None] * n)
    out.face_ratio = sum(any_face) / max(1, n)
    keep = [tid for tid, o in obs.items() if len(o) >= MIN_TRACK_SAMPLES]
    out.n_tracks = len(keep)
    if not keep or n == 0:
        return out

    # ¿varias personas a la vez? (ignora caras mucho más pequeñas: público, reflejos)
    heights = {tid: float(np.median([v[2] for v in obs[tid].values()])) for tid in keep}
    big = [tid for tid in keep if heights[tid] >= 0.5 * max(heights.values())]
    simult = sum(1 for i in range(n) if sum(1 for tid in big if i in obs[tid]) >= 2)
    out.multi_ratio = simult / max(1, n)

    K = len(keep)
    pos = np.full((K, n, 3), np.nan)
    act = np.zeros((K, n))
    for ki, tid in enumerate(keep):
        series = obs[tid]
        idx = sorted(series)
        mouth = np.array([series[i][3] for i in idx])
        # actividad: desviación típica móvil (≈2 s) del aspecto de la boca
        for j, i in enumerate(idx):
            win = mouth[max(0, j - 9): j + 1]
            act[ki, i] = float(win.std()) if len(win) >= 4 else 0.0
        for i in idx:
            pos[ki, i] = series[i][:3]
        # mantener la última posición en huecos y rellenar el inicio con la primera conocida
        last = None
        for i in range(n):
            if not np.isnan(pos[ki, i, 0]):
                last = pos[ki, i].copy()
            elif last is not None:
                pos[ki, i] = last
        first = next(i for i in range(n) if not np.isnan(pos[ki, i, 0]))
        pos[ki, :first] = pos[ki, first]
    present = np.array([[1.0 if (i in obs[tid]) else 0.0 for i in range(n)] for tid in keep])
    med = float(np.median(act[act > 0])) if (act > 0).any() else 1.0
    score = act / (med or 1.0) - (1.0 - present) * 0.5
    seq = _viterbi(score, SWITCH_COST) if K > 1 else [0] * n
    out.n_switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b)
    for i, k in enumerate(seq):
        out.cx[i], out.cy[i], out.fh[i] = (float(v) for v in pos[k, i])
    return out


def _hold_interp(ts: list[float], vals: list[float | None], t: float) -> float | None:
    """Interpolación lineal entre muestras con valor; mantiene el último valor en los huecos."""
    known = [(a, b) for a, b in zip(ts, vals) if b is not None]
    if not known:
        return None
    xs, ys = zip(*known)
    return float(np.interp(t, xs, ys))


def _zoh(ts: list[float], vals: list[float | None], t: float) -> float | None:
    """Último valor conocido en o antes de t (retención de orden cero)."""
    best = None
    for a, b in zip(ts, vals):
        if a > t + 1e-9:
            break
        if b is not None:
            best = b
    return best


def _smoothstep(x: float) -> float:
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def zoom_beats(sentence_starts: list[float], duration: float, mode: str) -> list[float]:
    """Instantes en los que la cámara alterna entre plano normal y punch-in."""
    if mode == "none":
        return []
    gap = 4.0 if mode == "subtle" else 2.8
    beats: list[float] = []
    for s in sentence_starts:
        if s < 1.5 or s > duration - 2.0:
            continue
        if not beats or s - beats[-1] >= gap:
            beats.append(s)
    return beats


def build_camera(samples: Samples, src_w: int, src_h: int, duration: float, fps: int, zoom_mode: str,
                 beats: list[float]) -> tuple[list[tuple[int, int, int, int]], dict]:
    """Ruta de cámara por fotograma: lista de (x, y, w, h) enteros sobre el video fuente."""
    base_h = src_h
    base_w = int(round(base_h * 9 / 16 / 2)) * 2
    nframes = int(math.ceil(duration * fps))
    z_peak = {"none": 1.0, "subtle": 1.08, "dynamic": 1.16}[zoom_mode]
    fhs = [v for v in samples.fh if v]
    if fhs and z_peak > 1:  # no recortar la cabeza: la cara debe ocupar ≤ 1/2,2 del alto de la ventana
        z_peak = max(1.0, min(z_peak, src_h / (float(np.median(fhs)) * 2.2)))

    first = _hold_interp(samples.t, samples.cx, 0.0)
    cam_x = first if first is not None else src_w / 2
    fy0 = _hold_interp(samples.t, samples.cy, 0.0)
    cam_y = fy0 if fy0 is not None else src_h * 0.4
    frames: list[tuple[int, int, int, int]] = []
    dt = 1.0 / fps
    tau = 0.35
    for k in range(nframes):
        t = k * dt
        # zoom: alterna en cada beat con transición de 0,25 s
        z = 1.0
        for bi, b in enumerate(beats):
            if t >= b:
                target = z_peak if bi % 2 == 0 else 1.0
                prev = 1.0 if bi % 2 == 0 else z_peak
                z = prev + (target - prev) * _smoothstep((t - b) / 0.25)
        win_h = base_h / z
        win_w = win_h * 9 / 16

        tgt = _zoh(samples.t, samples.cx, t)
        if tgt is not None:
            err = tgt - cam_x
            if abs(err) > 0.45 * base_w:   # cambio de hablante: corte directo, como hace un editor
                cam_x = tgt
            else:
                dz = 0.10 * base_w
                if abs(err) > dz:
                    want = err - math.copysign(dz * 0.5, err)
                    step = want * (1 - math.exp(-dt / tau))
                    cam_x += max(-0.5 * base_w * dt, min(0.5 * base_w * dt, step))
        tgy = _zoh(samples.t, samples.cy, t)
        if tgy is not None:
            if abs(tgy - cam_y) > 0.45 * base_w:
                cam_y = tgy
            else:
                cam_y += (tgy - cam_y) * (1 - math.exp(-dt / 0.8))

        w = int(round(win_w / 2)) * 2
        h = int(round(win_h / 2)) * 2
        x = int(round(min(max(cam_x - w / 2, 0), src_w - w)))
        # con zoom, la cara va en el tercio superior de la ventana; sin zoom y = 0
        y = int(round(min(max(cam_y - 0.38 * h, 0), src_h - h))) if h < src_h else 0
        frames.append((x, y, w, h))
    info = {"face_ratio": round(samples.face_ratio, 2), "tracks": samples.n_tracks, "switches": samples.n_switches,
            "multi": round(samples.multi_ratio, 2),
            "zoom_peak": round(z_peak, 2), "beats": len(beats)}
    return frames, info


def write_sendcmd(frames: list[tuple[int, int, int, int]], fps: int, path: Path) -> None:
    lines = []
    for k, (x, y, w, h) in enumerate(frames):
        lines.append(f"{k / fps:.4f} crop w {w}, crop h {h}, crop x {x}, crop y {y};")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
