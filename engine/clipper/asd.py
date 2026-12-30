"""Detección de hablante activo audiovisual (LR-ASD, ONNX, CPU) para planos con varias personas.

Para cada cara se toma un recorte de 112×112 px centrado en la boca a 25 fps y se compara con el audio (MFCC)
usando los tres modelos ONNX de LR-ASD (Liao et al., MIT; conversión a ONNX del paquete deeptalk-asd, MIT).
La puntuación es calibrada: ≈ +1 a +2 cuando esa cara habla, negativa cuando no. Con ella se decide quién
habla en cada instante (búsqueda óptima que penaliza cambios) y, si ninguna cara supera el umbral, se dice
«no lo sé» en vez de adivinar.
"""
from __future__ import annotations

import subprocess
import time
import wave
from pathlib import Path

import numpy as np

from .mfcc import mfcc
from .paths import MODELS, YUNET
from .reframe import Samples, _viterbi
from .util import ffmpeg_bin, log, probe, run_ffmpeg

ASD_DIR = MODELS / "asd"
ASD_FILES = ("audio_frontend.onnx", "visual_frontend.onnx", "av_backend.onnx")
FPS = 25
WIN = 50              # ventana de inferencia: 2 s
SPEAK_THRESHOLD = 0.35  # por debajo, «nadie habla con seguridad»
OUT_FPS = 5           # cadencia de salida (la misma que el muestreo de reframe)
SWITCH_COST = 2.5


def models_ready() -> bool:
    return all((ASD_DIR / f).exists() for f in ASD_FILES)


def _sessions():
    import onnxruntime as ort
    opts = ort.SessionOptions()
    opts.log_severity_level = 3
    prov = ["CPUExecutionProvider"]
    return [ort.InferenceSession(str(ASD_DIR / f), opts, providers=prov) for f in ASD_FILES]


def _decode_audio(video: Path) -> np.ndarray:
    wav = video.with_suffix(".asd.wav")
    run_ffmpeg(["-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], desc="audio para ASD")
    with wave.open(str(wav), "rb") as wf:
        a = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16)
    wav.unlink(missing_ok=True)
    return a


def _face_tracks(video: Path):
    """Pistas de caras a 25 fps con el recorte de la boca por fotograma. Devuelve (pistas, nº de fotogramas)."""
    import cv2

    meta = probe(video)
    W, H = meta["width"], meta["height"]
    fw = min(W, 1920)
    fh = int(round(fw * H / W / 2)) * 2
    dw = 640 if fw > 640 else fw
    dh = int(round(dw * H / fw / 2)) * 2
    k_det, k_full = fw / dw, 1.0
    det = cv2.FaceDetectorYN.create(str(YUNET), "", (dw, dh), 0.6, 0.3, 50)
    cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(video), "-an",
           "-vf", f"fps={FPS},scale={fw}:{fh}", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    tracks: list[dict] = []
    n = 0
    fb = fw * fh * 3
    while True:
        buf = proc.stdout.read(fb)
        if len(buf) < fb:
            break
        full = np.frombuffer(buf, np.uint8).reshape(fh, fw, 3)
        small = cv2.resize(full, (dw, dh), interpolation=cv2.INTER_AREA) if fw != dw else full
        _, faces = det.detect(small)
        gray = None
        for f in (faces if faces is not None else []):
            x, y, w, h = (float(v) * k_det for v in f[:4])
            lm = f[4:14].reshape(5, 2) * k_det
            cx, cy = x + w / 2, y + h / 2
            tr = next((t for t in tracks if abs(t["cx"] - cx) < 0.12 * fw and n - t["last"] < 50), None)
            if tr is None:
                tr = {"cx": cx, "cy": cy, "last": n, "crop": {}, "pos": {}}
                tracks.append(tr)
            tr["cx"], tr["cy"], tr["last"] = cx, cy, n
            if gray is None:
                gray = cv2.cvtColor(full, cv2.COLOR_BGR2GRAY)
            x0, y0, x1, y1 = int(max(x, 0)), int(max(y, 0)), int(min(x + w, fw)), int(min(y + h, fh))
            face = gray[y0:y1, x0:x1]
            if face.size == 0:
                continue
            F = cv2.resize(face, (224, 224))
            mx = ((lm[3][0] + lm[4][0]) / 2 - x0) * 224 / max(1, face.shape[1])
            my = ((lm[3][1] + lm[4][1]) / 2 - y0) * 224 / max(1, face.shape[0])
            c1, r1 = int(min(max(mx - 56, 0), 112)), int(min(max(my - 56, 0), 112))
            tr["crop"][n] = F[r1:r1 + 112, c1:c1 + 112].astype(np.float32)
            tr["pos"][n] = (cx * W / fw, cy * W / fw, h * W / fw)   # px del video fuente
        n += 1
    proc.wait()
    return _merge(tracks, fw), n


def _merge(tracks: list[dict], fw: int) -> list[dict]:
    """Une pistas de la misma persona partidas por un hueco de detección (no se solapan y están en el mismo sitio)."""
    tracks = sorted((t for t in tracks if len(t["crop"]) >= 10), key=lambda t: min(t["crop"]))
    merged: list[dict] = []
    for t in tracks:
        first = min(t["crop"])
        for m in merged:
            if max(m["crop"]) < first and abs(m["cx"] - t["cx"]) < 0.08 * fw:
                m["crop"].update(t["crop"])
                m["pos"].update(t["pos"])
                m["cx"] = t["cx"]
                break
        else:
            merged.append(t)
    return merged


def speaker_path(video: Path) -> Samples | None:
    """Samples (5 Hz) con la posición del hablante activo, o None si no hay modelos o ninguna cara."""
    if not models_ready():
        log(f"   ⚠ Faltan los modelos de hablante activo en {ASD_DIR}; ejecuta `node scripts/setup.mjs`.")
        return None
    t0 = time.time()
    tracks, n = _face_tracks(video)
    tracks = [t for t in tracks if len(t["crop"]) >= WIN]
    if not tracks or n < WIN:
        return None
    audio = _decode_audio(video)
    mf = mfcc(audio)
    sa, sv, sb = _sessions()
    K = len(tracks)
    raw = np.full((K, n), np.nan)
    for ki, t in enumerate(tracks):
        for a0 in range(0, n - WIN + 1, WIN // 2):   # ventanas solapadas al 50 %
            idx = range(a0, a0 + WIN)
            if sum(i in t["crop"] for i in idx) < WIN * 0.8 or mf[a0 * 4:(a0 + WIN) * 4].shape[0] < WIN * 4:
                continue
            first = next(t["crop"][i] for i in idx if i in t["crop"])   # relleno de huecos al inicio de la ventana
            last, vf = first, []
            for i in idx:
                last = t["crop"].get(i, last)
                vf.append(last)
            ae = sa.run(None, {"audio_feature": mf[a0 * 4:(a0 + WIN) * 4][None]})[0]
            ve = sv.run(None, {"visual_feature": np.stack(vf)[None]})[0]
            sc = np.asarray(sb.run(None, {"audio_embed": ae, "visual_embed": ve})[0]).reshape(-1)[:WIN]
            seg = raw[ki, a0:a0 + WIN]
            raw[ki, a0:a0 + WIN] = np.where(np.isnan(seg), sc, (seg + sc) / 2)

    # a 5 Hz: media por tramo de 1 s centrado; estados = pistas + «nadie con seguridad»
    step = FPS // OUT_FPS
    ns = n // step
    score = np.zeros((K + 1, ns))
    for ki in range(K):
        for i in range(ns):
            seg = raw[ki, max(0, i * step - FPS // 2): i * step + FPS // 2 + step]
            score[ki, i] = np.clip(np.nanmean(seg), -1.5, 2.5) if np.isfinite(seg).any() else -1.5
    score[K, :] = SPEAK_THRESHOLD
    seq = _viterbi(score, SWITCH_COST)

    out = Samples(t=[i / OUT_FPS for i in range(ns)], cx=[None] * ns, cy=[None] * ns, fh=[None] * ns)
    out.n_tracks = K
    out.face_ratio = 1.0
    known = [s for s in seq if s != K]
    out.asd_coverage = len(known) / max(1, ns)
    out.n_switches = sum(1 for a, b in zip(seq, seq[1:]) if a != b and a != K and b != K)
    for i, k in enumerate(seq):
        if k == K:
            continue
        pos = tracks[k]["pos"]
        near = [j for j in range(i * step - 10, i * step + 11) if j in pos]
        if near:
            j = min(near, key=lambda q: abs(q - i * step))
            out.cx[i], out.cy[i], out.fh[i] = pos[j]
    log(f"   🗣 hablante activo (LR-ASD): {K} caras, {out.asd_coverage:.0%} del clip con hablante seguro, "
        f"{out.n_switches} cambios, {time.time() - t0:.0f}s")
    return out
