"""Variedad de estilos: a cada clip le toca una combinación distinta de subtítulos, colores, animación y efectos.

No se elige nada a mano: cada dimensión es una «baraja» barajada con una semilla (el video + `variety.seed`) y el
clip n toma la carta n. Así 10 clips no repiten fuente ni animación mientras queden cartas, y repetir el render del
clip 3 devuelve exactamente el mismo estilo. La elección queda registrada en manifest.json para poder relacionarla
con las métricas.
"""
from __future__ import annotations

import random

# `char`: ancho medio de una mayúscula por punto de tamaño (medido con libass); sirve para que ninguna palabra se salga.
LOOKS: dict[str, dict] = {
    "anton":     {"font": "Anton", "size": 126, "upper": True, "words": 2, "outline": 9, "shadow": 4, "mode": "word", "char": 0.28},
    "luckiest":  {"font": "Luckiest Guy", "size": 108, "upper": True, "words": 2, "outline": 10, "shadow": 5, "mode": "word", "char": 0.49},
    "marker":    {"font": "Permanent Marker", "size": 98, "upper": True, "words": 3, "outline": 8, "shadow": 4, "mode": "word", "char": 0.48},
    "titan":     {"font": "Titan One", "size": 92, "upper": True, "words": 3, "outline": 9, "shadow": 4, "mode": "line", "char": 0.60},
    "russo":     {"font": "Russo One", "size": 88, "upper": True, "words": 3, "outline": 8, "shadow": 3, "mode": "word", "char": 0.57},
    "righteous": {"font": "Righteous", "size": 96, "upper": True, "words": 3, "outline": 8, "shadow": 3, "mode": "line", "char": 0.51},
    "mono":      {"font": "Rubik Mono One", "size": 68, "upper": True, "words": 2, "outline": 9, "shadow": 4, "mode": "word", "char": 0.69},
    "bangers":   {"font": "Bangers", "size": 140, "upper": True, "words": 3, "outline": 10, "shadow": 5, "mode": "word", "cycle": True, "char": 0.25},
    "bebas":     {"font": "Bebas Neue", "size": 150, "upper": True, "words": 3, "outline": 5, "shadow": 0, "mode": "word", "glow": True, "char": 0.30},
    "box":       {"font": "Archivo Black", "size": 74, "upper": True, "words": 4, "outline": 16, "shadow": 0, "mode": "line", "box": True, "char": 0.58},
    "poppins":   {"font": "Poppins ExtraBold", "size": 80, "upper": False, "words": 5, "outline": 7, "shadow": 3, "mode": "line", "char": 0.40},
    "lilita":    {"font": "Lilita One", "size": 100, "upper": True, "words": 3, "outline": 9, "shadow": 4, "mode": "word", "char": 0.54},
}
# (texto, resalte, contorno)
PALETTES: dict[str, tuple[str, str, str]] = {
    "amarillo": ("#FFFFFF", "#FFE600", "#000000"),
    "menta": ("#FFFFFF", "#00FFC2", "#001B14"),
    "rosa": ("#FFFFFF", "#FF4D6D", "#21000A"),
    "naranja": ("#FFF7E6", "#FF9F1C", "#1A0F00"),
    "celeste": ("#FFFFFF", "#4DD2FF", "#001A2E"),
    "lima": ("#FFFFFF", "#B8FF3D", "#0B1400"),
    "magenta": ("#FFFFFF", "#FF5CF4", "#23002E"),
    "rojo": ("#FFFFFF", "#FF3B30", "#000000"),
}
DECKS: dict[str, list[str]] = {
    "look": list(LOOKS),
    "palette": list(PALETTES),
    "anim": ["pop", "bounce", "slide", "flip", "zoomblur", "shake", "type"],
    "hook": ["tarjeta", "etiqueta", "grito", "sticker", "lateral"],
    "bar": ["abajo", "arriba", "gruesa"],
    "grade": ["natural", "calido", "frio", "intenso", "vivo", "vineta"],
    "intro": ["destello", "alejar", "desenfoque", "ninguna"],
    "hit": ["zoom", "sacudida", "destello", "glitch"],
    "marker": ["esquinas", "circulo", "foco", "flecha"],
    "emoji_move": ["rebote", "caida", "lateral"],
}


def pick_style(job_id: str, n: int, seed: int | str | None = None) -> dict:
    """Estilo del clip número `n` (desde 1) de este video."""
    style = {}
    for dim, deck in DECKS.items():
        cycle, pos = divmod(n - 1, len(deck))
        style[dim] = _shuffled(f"{job_id}:{seed or 0}:{dim}", deck, cycle)[pos]
    return style


def _shuffled(key: str, deck: list[str], cycle: int) -> list[str]:
    """Cada vuelta a la baraja se vuelve a barajar (si no, las barajas de 4 cartas irían a la par y el clip 9 saldría
    como el 1), sin que la primera carta repita la última de la vuelta anterior."""
    last = None
    for c in range(cycle + 1):
        cards = list(deck)
        random.Random(f"{key}:{c}").shuffle(cards)
        if cards[0] == last:
            cards[0], cards[1] = cards[1], cards[0]
        last = cards[-1]
    return cards


def describe(style: dict) -> str:
    return (f"{style['look']} · {style['palette']} · animación {style['anim']} · gancho {style['hook']} · "
            f"color {style['grade']} · entrada {style['intro']} · énfasis {style['hit']}")
