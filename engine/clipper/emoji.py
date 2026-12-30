"""Emojis sobre los subtítulos, sincronizados con la palabra.

libass no pinta emojis en color, así que van como imágenes (Noto Emoji) superpuestas con `overlay`. Claude puede
elegirlos por clip en `selection.json` (`"emojis": [{"word": "dinero", "emoji": "💰"}]`); si no, salen de un
diccionario de palabras clave en español e inglés.
"""
from __future__ import annotations

import json
import shutil
import unicodedata
from functools import lru_cache
from pathlib import Path

from .paths import ASSETS

EMOJI_DIR = ASSETS / "emoji"
SIZE = 165
MAX_PER_CLIP = 8
MIN_GAP = 2.2   # s entre emojis
LIFE = 1.3


def _norm(word: str) -> str:
    base = unicodedata.normalize("NFD", word.lower())
    return "".join(c for c in base if c.isalnum())


@lru_cache(maxsize=1)
def _dictionary() -> dict[str, str]:
    data = json.loads((EMOJI_DIR / "emojis.json").read_text(encoding="utf-8"))
    return {_norm(k): cp for cp, keys in data.items() for k in keys}


def codepoint(char: str) -> str | None:
    cp = "_".join(f"{ord(c):x}" for c in char.strip() if ord(c) != 0xFE0F)
    return cp if (EMOJI_DIR / f"{cp}.png").exists() else None


def pick(words: list[dict], duration: float, chosen: list[dict] | None = None) -> list[dict]:
    """[{t, end, cp}] con los emojis del clip; `words` ya están en tiempo del clip."""
    manual = {}
    for item in chosen if isinstance(chosen, list) else []:
        if not isinstance(item, dict):
            continue
        cp = codepoint(str(item.get("emoji", "")))
        if cp and item.get("word"):
            manual[_norm(str(item["word"]).split()[0])] = cp
    table = manual or _dictionary()
    out: list[dict] = []
    used: dict[str, int] = {}
    for w in words:
        key = _norm(w["w"])
        cp = table.get(key) or (table.get(key[:-1]) if key.endswith("s") and len(key) > 3 else None)
        if not cp or used.get(cp, 0) >= 2 or (out and w["s"] - out[-1]["t"] < MIN_GAP) or w["s"] > duration - 0.6:
            continue
        used[cp] = used.get(cp, 0) + 1
        out.append({"t": round(w["s"], 2), "end": round(min(w["s"] + LIFE, duration), 2), "cp": cp})
        if len(out) >= MAX_PER_CLIP:
            break
    return out


def overlay_chain(picks: list[dict], job_dir: Path, y: int, move: str) -> str:
    """Grafo que toma [pre] y entrega [v] con los emojis encima. `y` es su borde superior; rutas relativas al job."""
    if not picks:
        return ""
    (job_dir / "emoji").mkdir(exist_ok=True)
    chains, cur = [], "[pre]"
    for i, p in enumerate(picks):
        shutil.copy2(EMOJI_DIR / f"{p['cp']}.png", job_dir / "emoji" / f"{p['cp']}.png")
        a, b = p["t"], p["end"]
        side = -1 if i % 2 else 1
        x = f"(W-w)/2+{side * 140}"
        yy = str(y)
        if move == "rebote":
            yy = f"{y}+70*exp(-7*(t-{a}))*abs(cos(14*(t-{a})))"
        elif move == "caida":
            yy = f"{y}+260*max(0,1-(t-{a})/0.22)"
        else:  # lateral
            x = f"(W-w)/2+{side * 140}+{side * 500}*max(0,1-(t-{a})/0.22)"
        nxt = "[v]" if i == len(picks) - 1 else f"[em{i}o]"
        chains.append(f"movie=emoji/{p['cp']}.png,scale={SIZE}:{SIZE}:flags=lanczos,format=rgba[em{i}]")
        chains.append(f"{cur}[em{i}]overlay=x='{x}':y='{yy}':enable='between(t,{a},{b})':eval=frame,format=yuv420p{nxt}")
        cur = nxt
    return ";" + ";".join(chains)
