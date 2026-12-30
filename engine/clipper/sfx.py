"""Sonidos cortos que subrayan momentos: golpes, «ding», caja registradora, redobles de tensión…

Todos se **sintetizan** aquí con numpy (no hay audios de terceros ni problemas de derechos). Si alguien prefiere
grabaciones propias, basta con dejar archivos en `assets/sfx/<nombre>/` (wav, mp3, ogg) y se usan esas.

Colocación, por prioridad: lo que Claude indique en `selection.json` (`"sfx": [{"word": "pero", "sound": "scratch"}]`),
la aparición de una marca, dinero/cifras/énfasis y los emojis. Los sonidos con carga cómica o emocional (scratch,
fallo, latido, suspenso) **solo** suenan si se piden: un «fallo» gracioso sobre una frase seria arruina el clip.
"""
from __future__ import annotations

import random
import subprocess
import unicodedata
import wave
from pathlib import Path

import numpy as np

from .paths import ASSETS
from .util import ffmpeg_bin, log

SR = 48000
USER_DIR = ASSETS / "sfx"
MIN_GAP = 2.6          # s entre sonidos
EVERY = 4.5            # como mucho un sonido por cada tantos segundos de clip
ON_WORD = 0.75         # si cae encima de una palabra suena algo más bajo que en una pausa


# ---------------------------------------------------------------- piezas
def _t(d: float) -> np.ndarray:
    return np.arange(int(d * SR)) / SR


def _sine(f, d: float) -> np.ndarray:
    """Seno de frecuencia fija o variable (`f` puede ser un vector)."""
    freq = np.full(int(d * SR), f, float) if np.isscalar(f) else f
    return np.sin(2 * np.pi * np.cumsum(freq) / SR)


def _noise(d: float, rng: np.random.Generator, low: float = 0, high: float = SR / 2) -> np.ndarray:
    spec = np.fft.rfft(rng.standard_normal(int(d * SR)))
    f = np.fft.rfftfreq(int(d * SR), 1 / SR)
    spec[(f < low) | (f > high)] = 0
    out = np.fft.irfft(spec, int(d * SR))
    return out / (np.abs(out).max() or 1)


def _sweep(d: float, rng, f0: float, f1: float, width: float = 0.8) -> np.ndarray:
    """Ruido cuyo color sube o baja de `f0` a `f1` (se filtra por trozos solapados)."""
    n, hop = int(d * SR), 1024
    out, src = np.zeros(n + 2 * hop), rng.standard_normal(n + 2 * hop)
    win = np.hanning(2 * hop)
    f = np.fft.rfftfreq(2 * hop, 1 / SR)
    for i in range(0, n, hop):
        fc = f0 * (f1 / f0) ** (i / n)
        band = np.exp(-((np.log2((f + 1) / fc) / width) ** 2))
        out[i:i + 2 * hop] += np.fft.irfft(np.fft.rfft(src[i:i + 2 * hop] * win) * band, 2 * hop)
    return out[:n]


def _bell(freq: float, d: float, decay: float) -> np.ndarray:
    t = _t(d)
    parts = ((1, 1.0), (2.01, 0.5), (2.98, 0.25), (4.2, 0.12))
    return sum(a * np.sin(2 * np.pi * freq * m * t) * np.exp(-t * decay * m ** 0.5) for m, a in parts)


def _place(total: float, *items: tuple[float, np.ndarray]) -> np.ndarray:
    out = np.zeros(int(total * SR))
    for at, x in items:
        i = int(at * SR)
        out[i:i + len(x)] += x[: max(0, len(out) - i)]
    return out


# ---------------------------------------------------------------- sonidos
def whoosh(v: int, rng) -> np.ndarray:
    d = (0.34, 0.45, 0.28)[v]
    f0, f1 = ((300, 4500), (5000, 350), (600, 7000))[v]
    return _sweep(d, rng, f0, f1) * np.sin(np.pi * _t(d) / d) ** 2


def impacto(v: int, rng) -> np.ndarray:
    d, base = 0.7, (55, 48, 65)[v]
    t = _t(d)
    body = _sine(base + 70 * np.exp(-t * 18), d) * np.exp(-t * 6)
    # armónicos en 150–400 Hz: el grave puro no se oye en el altavoz de un móvil
    mid = (_sine(170 + 120 * np.exp(-t * 25), d) + 0.6 * _sine(330 + 90 * np.exp(-t * 30), d)) * np.exp(-t * 11)
    hit = _noise(d, rng, 200, 3000) * np.exp(-t * 45)
    return np.tanh(1.6 * (body + 0.8 * mid + 0.7 * hit))


def riser(v: int, rng) -> np.ndarray:
    d = (1.2, 1.5, 0.9)[v]
    t = _t(d)
    tone = _sine(200 * (1400 / 200) ** (t / d), d)
    return (_sweep(d, rng, 300, 6000) * 0.7 + 0.35 * tone) * (t / d) ** 2.2


def pop(v: int, rng) -> np.ndarray:
    d, f = 0.11, (520, 680, 420)[v]
    t = _t(d)
    return _sine(f * (1 + 1.4 * t / d), d) * np.exp(-t * 32)


def ding(v: int, rng) -> np.ndarray:
    return _bell((1320, 1568, 1175)[v], 0.9, 4.5)


def dinero(v: int, rng) -> np.ndarray:
    k = (1.0, 1.12, 0.9)[v]
    click = _noise(0.04, rng, 1500, 9000) * np.exp(-_t(0.04) * 90)
    return _place(0.8, (0.0, click), (0.07, click * 0.8), (0.12, 0.7 * _bell(1760 * k, 0.6, 6)),
                  (0.19, _bell(2350 * k, 0.6, 6)))


def obturador(v: int, rng) -> np.ndarray:
    a = _noise(0.035, rng, 1200, (7000, 9000, 5500)[v]) * np.exp(-_t(0.035) * 110)
    b = _noise(0.06, rng, 700, 5000) * np.exp(-_t(0.06) * 70)
    return _place(0.22, (0.0, a), ((0.09, 0.11, 0.075)[v], b))


def glitch(v: int, rng) -> np.ndarray:
    out = np.zeros(int(0.24 * SR))
    for i in range(8):
        d = 0.03
        f = rng.choice([220, 440, 880, 1760, 3520])
        piece = np.sign(_sine(f, d)) * 0.6 if rng.random() < 0.6 else _noise(d, rng, 800, 8000)
        j = int(i * d * SR)
        out[j:j + len(piece)] = piece * (rng.random() > 0.2)
    return out


def brillo(v: int, rng) -> np.ndarray:
    notes = ((1568, 1976, 2349, 3136), (1319, 1661, 1976, 2637), (1760, 2217, 2637, 3520))[v]
    return _place(1.0, *[(i * 0.07, _bell(f, 0.6, 7)) for i, f in enumerate(notes)])


def scratch(v: int, rng) -> np.ndarray:
    d = 0.42
    t = _t(d)
    speed = np.abs(np.sin(2 * np.pi * (4.5, 3.5, 5.5)[v] * t))
    tone = _sine(150 + 1100 * speed, d)
    return (0.6 * tone + 0.6 * _noise(d, rng, 500, 4000)) * speed * np.exp(-t * 2.5)


def fallo(v: int, rng) -> np.ndarray:
    """Trombón que baja («wah, wah, waah»)."""
    notes = [(0.0, 233, 0.24), (0.28, 220, 0.24), (0.56, 196, 0.6)]
    k = (1.0, 0.9, 1.1)[v]
    items = []
    for at, f, d in notes:
        t = _t(d)
        freq = f * k * (1 + 0.012 * np.sin(2 * np.pi * 6 * t)) * (1 - 0.05 * t / d)
        saw = sum(_sine(freq * h, d) / h for h in range(1, 7))
        items.append((at, saw * np.sin(np.pi * t / d) ** 0.4))
    return _place(1.2, *items)


def latido(v: int, rng) -> np.ndarray:
    t = _t(0.2)
    beat = (_sine(70 + 60 * np.exp(-t * 25), 0.2) + 0.7 * _sine(180 + 80 * np.exp(-t * 30), 0.2)) * np.exp(-t * 18)
    gap = (0.62, 0.52, 0.72)[v]
    return _place(2 * gap + 0.4, (0.0, beat), (0.18, beat * 0.7), (gap, beat), (gap + 0.18, beat * 0.7))


def suspenso(v: int, rng) -> np.ndarray:
    d = 1.6
    t = _t(d)
    root = (146.8, 130.8, 164.8)[v]
    chord = sum(_sine(root * r * (1 + 0.004 * np.sin(2 * np.pi * 5 * t)), d) + 0.3 * _sine(root * r * 2, d)
                for r in (1, 1.189, 1.414))   # acorde disminuido
    return chord * np.minimum(1, t / 0.05) * np.exp(-t * 1.6)


# nombre → (generador, nivel de pico respecto a la voz ya normalizada)
SOUNDS = {
    "whoosh": (whoosh, 0.30), "impacto": (impacto, 0.42), "riser": (riser, 0.22), "pop": (pop, 0.42),
    "ding": (ding, 0.32), "dinero": (dinero, 0.32), "obturador": (obturador, 0.40), "glitch": (glitch, 0.13),
    "brillo": (brillo, 0.16), "scratch": (scratch, 0.24), "fallo": (fallo, 0.18), "latido": (latido, 0.45),
    "suspenso": (suspenso, 0.14),
}
DESCRIPTIONS = {
    "whoosh": "transición o algo que entra", "impacto": "golpe en una afirmación fuerte", "riser": "tensión antes de un remate",
    "pop": "algo que aparece", "ding": "acierto, dato clave, idea", "dinero": "dinero, precios, ganancias",
    "obturador": "se señala algo en pantalla", "glitch": "error o algo raro", "brillo": "algo bonito o emotivo",
    "scratch": "«espera, ¿qué?»", "fallo": "chiste o metedura de pata", "latido": "nervios, miedo", "suspenso": "revelación o amenaza",
}
VARIANTS = 3


def render_sound(name: str, variant: int = 0) -> np.ndarray:
    """Onda mono a 48 kHz con pico 1 y sin clics en los extremos."""
    folder = USER_DIR / name
    files = sorted(p for p in folder.glob("*") if p.suffix.lower() in (".wav", ".mp3", ".ogg", ".m4a")) if folder.is_dir() else []
    x = None
    if files:
        cmd = [ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(files[variant % len(files)]),
               "-t", "3", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
        x = np.frombuffer(subprocess.run(cmd, capture_output=True, check=False).stdout, np.float32).astype(float)
        if not len(x):
            log(f"   ⚠ no pude leer {files[variant % len(files)].name}; uso el sonido sintetizado")
    if x is None or not len(x):
        rng = np.random.default_rng(sum(map(ord, name)) * 10 + variant % VARIANTS)
        x = SOUNDS[name][0](variant % VARIANTS, rng)
    x = x / (np.abs(x).max() or 1)
    fade = min(len(x) // 4, int(0.004 * SR))
    x[:fade] *= np.linspace(0, 1, fade)
    x[-fade * 3:] *= np.linspace(1, 0, fade * 3)
    return x


# ---------------------------------------------------------------- cuándo suena qué
def _norm(word: str) -> str:
    base = unicodedata.normalize("NFD", str(word).lower())
    return "".join(c for c in base if c.isalnum())


MONEY = set("dinero plata pesos dolares dolar euros millones millon rico ganar gane ganamos precio gratis sueldo "
            "money dollars dollar cash million millions billion rich paid price free salary profit".split())


def manual_events(items, start: float, end: float, remap, words: list[dict]) -> list[dict]:
    """`"sfx"` de selection.json → [{t, sound}] en tiempo del clip. `time` es del video fuente; `word`, lo que se oye
    (en `words`, ya en tiempo del clip). Lo mal escrito se salta con un aviso."""
    out = []
    for item in items if isinstance(items, list) else []:
        try:
            sound = str(item["sound"])
            if sound not in SOUNDS:
                raise ValueError(f"no existe el sonido «{sound}»")
            if "time" in item:
                t = float(item["time"])
                if not start <= t <= end:
                    continue
                t = remap(t)
            else:
                key = _norm(str(item["word"]).split()[0])
                t = next((w["s"] for w in words if _norm(w["w"]) == key), None)
                if t is None:
                    raise ValueError(f"la palabra «{item['word']}» no se oye en el clip")
            out.append({"t": t, "sound": sound})
        except (KeyError, IndexError, TypeError, ValueError, AttributeError) as exc:
            log(f"   ⚠ sonido ignorado en selection.json ({exc})")
    return out


def plan(words: list[dict], duration: float, manual: list[dict], marks: list[dict], picks: list[dict],
         emphasis: list[str], seed: str) -> list[dict]:
    """[{t, sound, variant, gain}] ordenado; `t` es el instante que se subraya (el riser termina ahí)."""
    rng = random.Random(seed)
    emph = {_norm(e) for e in emphasis}
    cands: list[tuple[int, float, str]] = [(0, e["t"], e["sound"]) for e in manual]
    cands += [(1, m["t"], "obturador") for m in marks]
    strong = []
    for w in words:
        key = _norm(w["w"])
        if key in MONEY or "$" in w["w"] or "€" in w["w"]:
            cands.append((2, w["s"], "dinero"))
        elif key in emph:
            strong.append(w["s"])
        elif any(c.isdigit() for c in w["w"]):
            cands.append((3, w["s"], "ding"))
    turns = rng.sample(["impacto", "ding", "whoosh", "impacto"], 4)
    cands += [(2, t, turns[i % 4]) for i, t in enumerate(strong)]
    cands += [(4, p["t"], "pop") for p in picks]
    cands.append((5, 0.0, "whoosh"))   # la entrada del clip

    limit = max(2, int(duration / EVERY))
    chosen: list[dict] = []
    for prio, t, sound in sorted(cands):
        t = max(0.0, float(t))
        if t > duration - 0.3 or (prio > 0 and len(chosen) >= limit):
            continue
        if any(abs(t - e["t"]) < (0.8 if prio == 0 else MIN_GAP) for e in chosen):
            continue
        chosen.append({"t": round(t, 3), "sound": sound, "prio": prio})
    chosen.sort(key=lambda e: e["t"])
    # sin repetir el mismo dos veces seguidas (salvo que se haya pedido)
    for prev, e in zip(chosen, chosen[1:]):
        if e["sound"] == prev["sound"] and e["prio"] > 0:
            e["sound"] = rng.choice([s for s in ("impacto", "ding", "whoosh", "pop") if s != prev["sound"]])
    for e in chosen:
        talking = any(w["s"] - 0.05 <= e["t"] <= w["e"] for w in words)
        e["variant"] = rng.randrange(VARIANTS)
        e["gain"] = round(SOUNDS[e["sound"]][1] * (ON_WORD if talking else 1.0), 3)
        del e["prio"]
    return chosen


def mix(events: list[dict], duration: float, path: Path, volume: float = 1.0) -> None:
    """Escribe una pista de `duration` segundos (wav mono 48 kHz) con todos los sonidos en su sitio."""
    track = np.zeros(int(duration * SR) + 1)
    for e in events:
        x = render_sound(e["sound"], e["variant"]) * e["gain"] * volume
        start = int(e["t"] * SR)
        if e["sound"] == "riser":     # el redoble acaba en el momento; si no cabe, pierde el principio
            start -= len(x)
        if start < 0:
            x, start = x[-start:], 0
        x = x[: max(0, len(track) - start)]
        track[start:start + len(x)] += x
    data = (np.clip(track, -0.98, 0.98) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes(data.tobytes())


def describe(events: list[dict]) -> str:
    return ", ".join(f"{e['sound']} ({e['t']:.1f}s)" for e in events)
