"""Paso 3: frases, señales de interés (heatmap de YouTube, energía de audio, ritmo, gancho) y candidatos.

El juicio final de "qué es viral" lo hace Claude leyendo `candidates.md` (barato en tokens);
este módulo solo preselecciona ventanas prometedoras y numera las frases (s0, s1, …) para que
Claude pueda indicar los cortes con precisión.
"""
from __future__ import annotations

import re
import wave

import numpy as np

from .download import Job
from .util import fmt_ts, log, read_json, write_json

END_PUNCT = (".", "?", "!", "…", "。", "？", "！")
WEAK_STARTERS = {
    "and", "but", "so", "because", "which", "then", "or", "also", "well", "like", "cause",
    "y", "pero", "entonces", "porque", "que", "o", "pues", "también", "ni", "sino",
}
PRONOUN_STARTERS = {
    "it", "this", "that", "they", "he", "she", "those", "these", "there",
    "eso", "esto", "ellos", "él", "ella", "ese", "esa", "esos", "esas", "allí",
}
HOOK_WORDS = {
    "you", "your", "stop", "never", "don't", "why", "how", "secret", "truth", "mistake", "wrong", "biggest",
    "nobody", "everyone", "always", "worst", "best", "only", "real", "actually", "lie", "money", "free",
    "tú", "tu", "usted", "nunca", "no", "por", "cómo", "como", "secreto", "verdad", "error", "mentira",
    "nadie", "todos", "siempre", "peor", "mejor", "único", "realmente", "dinero", "gratis", "ojo", "mira",
}


# ---------------------------------------------------------------- frases
def build_sentences(words: list[dict]) -> list[dict]:
    sents: list[dict] = []
    cur: list[int] = []

    def flush() -> None:
        if not cur:
            return
        ws = [words[k] for k in cur]
        sents.append({
            "id": len(sents), "s": ws[0]["s"], "e": ws[-1]["e"],
            "text": " ".join(w["w"] for w in ws), "w0": cur[0], "w1": cur[-1],
        })
        cur.clear()

    for i, w in enumerate(words):
        cur.append(i)
        gap = (words[i + 1]["s"] - w["e"]) if i + 1 < len(words) else 99
        if w["w"].endswith(END_PUNCT) or gap > 1.0 or len(cur) >= 45:
            flush()
    flush()
    return sents


# ---------------------------------------------------------------- señales
def audio_energy(job: Job, frame: float = 0.5) -> np.ndarray:
    """RMS en dB por ventana de 0,5 s, normalizado (z-score). Vacío si no hay audio."""
    if not job.audio_file.exists():
        return np.zeros(0)
    with wave.open(str(job.audio_file), "rb") as wf:
        sr = wf.getframerate()
        data = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    n = int(sr * frame)
    if len(data) < n:
        return np.zeros(0)
    frames = data[: len(data) // n * n].reshape(-1, n)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-9)
    db = 20 * np.log10(rms)
    voiced = db > (np.percentile(db, 20) + 3)
    mu = db[voiced].mean() if voiced.any() else db.mean()
    sd = db[voiced].std() if voiced.any() and db[voiced].std() > 1e-3 else 1.0
    return (db - mu) / sd


def heat_profile(info: dict, duration: float) -> np.ndarray | None:
    """'Most replayed' de YouTube reescalado a 0-1, muestreado cada segundo. None si el video no lo tiene."""
    hm = info.get("heatmap")
    if not hm:
        return None
    n = int(duration) + 1
    arr = np.zeros(n)
    for b in hm:
        a, z = int(b["start_time"]), int(np.ceil(b["end_time"]))
        arr[a: min(z, n)] = b["value"]
    lo, hi = arr.min(), arr.max()
    return (arr - lo) / (hi - lo) if hi - lo > 1e-6 else None


def _win(arr: np.ndarray | None, a: float, b: float, per_sec: float) -> tuple[float, float]:
    if arr is None or len(arr) == 0:
        return 0.0, 0.0
    i, j = int(a * per_sec), max(int(b * per_sec), int(a * per_sec) + 1)
    seg = arr[i:j]
    return (float(seg.mean()), float(seg.max())) if len(seg) else (0.0, 0.0)


# ---------------------------------------------------------------- puntuación
def _hook_score(first: str) -> float:
    toks = re.findall(r"[\wÀ-ÿ']+", first.lower())
    if not toks:
        return 0.0
    score = 0.0
    if "?" in first or first.startswith("¿"):
        score += 0.30
    if re.search(r"\d", first):
        score += 0.15
    score += min(0.30, 0.10 * sum(t in HOOK_WORDS for t in toks))
    if len(toks) <= 16:
        score += 0.15
    if toks[0] in WEAK_STARTERS:
        score -= 0.35
    elif toks[0] in PRONOUN_STARTERS:
        score -= 0.15
    return float(min(1.0, max(0.0, score + 0.2)))


def build_candidates(job: Job, sentences: list[dict], words: list[dict], cfg: dict, top_k: int) -> list[dict]:
    info = job.info
    duration = info.get("duration") or (words[-1]["e"] if words else 0)
    lo, target, hi = cfg["min"], cfg["target"], cfg["max"]
    energy = audio_energy(job)
    heat = heat_profile(info, duration)
    paces = np.array([(len(s["text"].split()) / max(0.5, s["e"] - s["s"])) for s in sentences]) if sentences else np.zeros(1)
    pace_mu, pace_sd = float(np.median(paces)), float(paces.std() or 1.0)

    # prefijos para contar palabras rápido
    wstarts = np.array([w["s"] for w in words]) if words else np.zeros(0)
    cands: list[dict] = []
    n = len(sentences)
    for i in range(n):
        s0 = sentences[i]["s"]
        hook = _hook_score(sentences[i]["text"])
        gap_before = s0 - sentences[i - 1]["e"] if i else 1.0
        for j in range(i, n):
            e1 = sentences[j]["e"]
            dur = e1 - s0
            if dur > hi:
                break
            if dur < lo:
                continue
            last = sentences[j]["text"]
            closure = (0.6 if last.rstrip().endswith(END_PUNCT) else 0.1) + (0.4 if len(last.split()) <= 14 else 0.1)
            nwords = int(np.searchsorted(wstarts, e1) - np.searchsorted(wstarts, s0))
            pace = nwords / dur
            pace_s = float(np.clip(((pace - pace_mu) / pace_sd + 1) / 3, 0, 1))
            en_mean, en_max = _win(energy, s0, e1, 2.0)
            energy_s = 0.5 * float(np.clip((en_mean + 0.5) / 2.5, 0, 1)) + 0.5 * float(np.clip(en_max / 3.5, 0, 1))
            h_mean, h_max = _win(heat, s0, e1, 1.0)
            length_s = float(np.exp(-0.5 * ((dur - target) / max(6.0, (hi - lo) * 0.45)) ** 2))
            start_s = 0.15 if gap_before > 0.6 else 0.0
            if heat is not None:
                total = (0.32 * (0.6 * h_mean + 0.4 * h_max) + 0.16 * energy_s + 0.22 * hook + 0.08 * pace_s
                         + 0.07 * closure + 0.15 * length_s)
            else:
                total = 0.20 * energy_s + 0.35 * hook + 0.12 * pace_s + 0.10 * closure + 0.23 * length_s
            total = min(1.0, total + 0.05 * start_s / 0.15)
            cands.append({
                "from": i, "to": j, "start": s0, "end": e1, "duration": round(dur, 1), "score": round(100 * total),
                "heat": round(h_mean, 2) if heat is not None else None,
                "energy": round(en_mean, 1), "hook": round(hook, 2), "pace": round(pace, 1),
            })

    cands.sort(key=lambda c: c["score"], reverse=True)
    picked: list[dict] = []
    for c in cands:
        ok = True
        for p in picked:
            ov = min(c["end"], p["end"]) - max(c["start"], p["start"])
            if ov > 0.2 * min(c["end"] - c["start"], p["end"] - p["start"]):
                ok = False
                break
        if ok:
            picked.append(c)
            if len(picked) >= top_k:
                break
    picked.sort(key=lambda c: c["start"])
    for k, c in enumerate(picked, 1):
        c["id"] = f"C{k:02d}"
    return picked


# ---------------------------------------------------------------- salidas legibles
def _sentence_lines(sentences: list[dict], a: int, b: int) -> list[str]:
    return [f"s{s['id']} [{fmt_ts(s['s'])}] {s['text']}" for s in sentences[a: b + 1]]


def write_outputs(job: Job, data: dict, sentences: list[dict], cands: list[dict]) -> None:
    info = job.info
    dur = info.get("duration") or data.get("duration", 0)
    head = [
        f"# {info.get('title', job.id)}",
        f"Canal: {info.get('channel', '?')} · Duración: {fmt_ts(dur, 0)} · Idioma: {data.get('language')} · Frases: {len(sentences)}",
        "Formato de línea: `s<N> [mm:ss.d] texto` — usa los números de frase (s<N>) para indicar los cortes.",
    ]
    if data.get("ranges"):
        head.append("**Solo se transcribieron estos tramos** (alrededor de los picos de «más reproducido»): "
                    + ", ".join(f"{fmt_ts(a, 0)}–{fmt_ts(b, 0)}" for a, b in data["ranges"]))
    ch = info.get("chapters") or []
    if ch:
        head.append("\n## Capítulos\n" + "\n".join(f"- {fmt_ts(c['start_time'], 0)} {c['title']}" for c in ch))
    hp = heat_profile(info, dur)
    if hp is not None:
        # picos del "most replayed" (mínimo 25 s de separación)
        order = np.argsort(-hp)
        peaks: list[int] = []
        for k in order:
            if all(abs(int(k) - p) > 25 for p in peaks):
                peaks.append(int(k))
            if len(peaks) >= 6:
                break
        head.append("\n## Más reproducido (heatmap de YouTube)\n" + ", ".join(f"{fmt_ts(p, 0)} ({hp[p]:.2f})" for p in sorted(peaks)))
    else:
        head.append("\n(Este video no trae heatmap de «más reproducido»; la preselección usa audio, ritmo y gancho.)")

    # transcripción completa
    full = list(head) + ["\n## Transcripción completa"]
    chapter_starts = {int(c["start_time"]): c["title"] for c in ch}
    shown: set[int] = set()
    for s in sentences:
        for t, title in chapter_starts.items():
            if t <= s["s"] and t not in shown:
                full.append(f"\n### {title} ({fmt_ts(t, 0)})")
                shown.add(t)
        full.append(f"s{s['id']} [{fmt_ts(s['s'])}] {s['text']}")
    job.transcript_md.write_text("\n".join(full) + "\n", encoding="utf-8")

    # candidatos
    out = list(head) + [
        f"\n## {len(cands)} ventanas preseleccionadas (ordenadas por tiempo; «heur» es una puntuación heurística 0-100, no la decisión final)",
    ]
    for c in cands:
        meta = f"heur {c['score']} · hook {c['hook']} · energía {c['energy']:+.1f}σ · {c['pace']} pal/s"
        if c["heat"] is not None:
            meta += f" · heat {c['heat']}"
        out.append(f"\n### {c['id']} · s{c['from']}–s{c['to']} · {fmt_ts(c['start'])}–{fmt_ts(c['end'])} ({c['duration']:.0f} s) · {meta}")
        out.extend(_sentence_lines(sentences, c["from"], c["to"]))
    job.candidates_file.write_text("\n".join(out) + "\n", encoding="utf-8")
    write_json(job.dir / "candidates.json", cands)
    write_json(job.dir / "sentences.json", sentences)


def analyze(job: Job, profile: dict, top_k: int | None = None) -> list[dict]:
    data = read_json(job.transcript_file)
    if not data:
        raise RuntimeError("Falta la transcripción. Ejecuta primero `transcribe`.")
    cfg = profile["output"]["clip_length"]
    k = top_k or min(30, max(12, profile["output"]["clips_per_video"] * 4))
    sentences = build_sentences(data["words"])
    cands = build_candidates(job, sentences, data["words"], cfg, k)
    write_outputs(job, data, sentences, cands)
    log(f"✓ {len(sentences)} frases · {len(cands)} candidatos → {job.candidates_file}")
    return cands


def window_text(job: Job, start: float, end: float) -> str:
    """Texto de un rango de tiempo con ids de frase (para revisar un tramo concreto sin leer todo)."""
    sents = read_json(job.dir / "sentences.json", [])
    rows = [f"s{s['id']} [{fmt_ts(s['s'])}] {s['text']}" for s in sents if s["e"] >= start and s["s"] <= end]
    return "\n".join(rows) or "(sin texto en ese rango)"
