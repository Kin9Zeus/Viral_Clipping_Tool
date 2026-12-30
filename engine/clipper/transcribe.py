"""Paso 2: transcripción con marcas de tiempo por palabra (faster-whisper, local, sin API ni coste)."""
from __future__ import annotations

import os
import time

import numpy as np

from .download import Job
from .paths import CACHE
from .util import log, probe, read_json, run_ffmpeg, write_json

os.environ.setdefault("HF_HOME", str(CACHE / "huggingface"))
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")


def cuda_available() -> bool:
    try:
        import ctranslate2
        return ctranslate2.get_cuda_device_count() > 0
    except Exception:
        return False


def pick_model(requested: str) -> tuple[str, str, str]:
    """Devuelve (modelo, dispositivo, tipo de cómputo). GPU solo si CTranslate2 la ve de verdad."""
    if cuda_available():
        return (requested if requested != "auto" else "large-v3-turbo"), "cuda", "int8_float16"
    return (requested if requested != "auto" else "small"), "cpu", "int8"


def extract_audio(job: Job) -> None:
    if job.audio_file.exists():
        return
    run_ffmpeg(["-i", str(job.source), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(job.audio_file)],
               desc="extraer audio")


def heat_ranges(job: Job, top: int = 6, span: float = 300.0) -> list[tuple[float, float]]:
    """Tramos (≈5 min) alrededor de los picos del heatmap «más reproducido»; [] si el video no lo tiene."""
    from .analysis import heat_profile
    dur = job.info.get("duration") or 0
    hp = heat_profile(job.info, dur)
    if hp is None:
        return []
    peaks: list[int] = []
    for k in np.argsort(-hp):
        if all(abs(int(k) - p) > span / 2 for p in peaks):
            peaks.append(int(k))
        if len(peaks) >= top:
            break
    rng = sorted((max(0.0, p - span / 2), min(float(dur), p + span / 2)) for p in peaks)
    out: list[tuple[float, float]] = []
    for a, b in rng:
        if out and a <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], b))
        else:
            out.append((a, b))
    return out


def transcribe(job: Job, model_name: str = "auto", language: str = "auto", force: bool = False,
               ranges: list[tuple[float, float]] | None = None) -> dict:
    if job.transcript_file.exists() and not force:
        log(f"✓ Transcripción ya hecha: {job.transcript_file}")
        return read_json(job.transcript_file)

    extract_audio(job)
    duration = probe(job.audio_file)["duration"]
    model, device, compute = pick_model(model_name)
    log(f"🎙  Transcribiendo {duration/60:.1f} min con Whisper «{model}» en {device.upper()} ({compute})…")
    if device == "cpu" and duration > 1800:
        log("   (en CPU tarda aprox. 0,3–0,6× la duración; para videos largos conviene dejarlo trabajar)")

    import wave

    import numpy as np
    from faster_whisper import WhisperModel

    # Pasamos el audio ya decodificado (16 kHz mono) en vez de una ruta: evita depender de PyAV.
    with wave.open(str(job.audio_file), "rb") as wf:
        audio = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0

    wm = WhisperModel(model, device=device, compute_type=compute, cpu_threads=os.cpu_count() or 4,
                      download_root=str(CACHE / "whisper"))
    spans = ranges or [(0.0, duration)]
    total = sum(b - a for a, b in spans)
    if ranges:
        log("   solo los tramos del heatmap: " + ", ".join(f"{a/60:.0f}-{b/60:.0f} min" for a, b in spans)
            + f" ({total/60:.0f} de {duration/60:.0f} min)")
    words, segments = [], []
    t0 = time.time()
    done = 0.0
    next_report = 0.1
    lang_arg = None if language in ("auto", "", None) else language
    detected = None
    for a, b in spans:
        sub = audio[int(a * 16000): int(b * 16000)]
        seg_iter, info = wm.transcribe(
            sub,
            language=lang_arg,
            multilingual=lang_arg is None,   # idioma por tramo: directos con varias lenguas (p. ej. inglés + chino)
            word_timestamps=True,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500},
            beam_size=5 if device == "cuda" else 2,
            condition_on_previous_text=False,  # evita bucles/alucinaciones en silencios largos
        )
        detected = detected or info.language
        for seg in seg_iter:
            segments.append({"s": round(seg.start + a, 2), "e": round(seg.end + a, 2), "text": seg.text.strip()})
            for w in seg.words or []:
                text = w.word.strip()
                if text:
                    words.append({"w": text, "s": round(w.start + a, 2), "e": round(w.end + a, 2), "p": round(w.probability, 2)})
            if total and (done + seg.end) / total >= next_report:
                log(f"   {(done + seg.end)/total:4.0%} · {time.time() - t0:5.0f}s transcurridos")
                next_report += 0.1
        done += b - a

    data = {
        "language": detected or info.language,
        "language_probability": round(info.language_probability, 3),
        "ranges": [list(r) for r in ranges] if ranges else None,
        "model": model,
        "device": device,
        "duration": duration,
        "words": words,
        "segments": segments,
    }
    write_json(job.transcript_file, data)
    log(f"✓ {len(words)} palabras · idioma detectado: {data['language']} · {time.time()-t0:.0f}s")
    return data
