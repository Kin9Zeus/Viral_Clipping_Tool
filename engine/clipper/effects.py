"""Efectos de video que acompañan al estilo del clip: color, golpes de zoom, sacudidas, destellos, glitch,
y entradas. Los sonidos están en `sfx.py`.

Todo se aplica sobre el cuadro ya compuesto y **antes** de los subtítulos, para que el texto no tiemble.
"""
from __future__ import annotations

GRADES = {
    "natural": "",
    "calido": "colorbalance=rs=.06:gs=.01:bs=-.06:rm=.05:bm=-.05,eq=saturation=1.12",
    "frio": "colorbalance=rs=-.05:bs=.07:rm=-.03:bm=.05,eq=saturation=1.08",
    "intenso": "eq=contrast=1.12:saturation=1.18:gamma=0.97",
    "vivo": "eq=saturation=1.35:contrast=1.03",
    "vineta": "vignette=PI/4.5,eq=saturation=1.1",
}
HIT_LEN = 0.45


def _pulse(a: float, length: float) -> str:
    """1 al empezar y decae a 0 en `length` segundos."""
    return f"between(t,{a:.2f},{a + length:.2f})*(1-(t-{a:.2f})/{length:.2f})"


def video_chain(style: dict, moments: list[float]) -> str:
    """Filtros (separados por comas, terminados en coma) que se insertan justo antes de `ass`."""
    parts: list[str] = []
    grade = GRADES.get(style["grade"], "")
    if grade:
        parts.append(grade)

    zoom, shake, flash, extra = [], [], [], []
    hit = style["hit"]
    for a in moments:
        if hit == "zoom":
            zoom.append(f"0.10*{_pulse(a, HIT_LEN)}")
        elif hit == "sacudida":
            shake.append(_pulse(a, 0.35))
            zoom.append(f"0.05*between(t,{a:.2f},{a + 0.35:.2f})")
        elif hit == "destello":
            flash.append(f"0.35*{_pulse(a, 0.2)}")
        elif hit == "glitch":
            extra.append(f"rgbashift=rh=16:bh=-16:gv=6:enable='between(t,{a:.2f},{a + 0.18:.2f})'")

    intro = style["intro"]
    if intro == "destello":
        flash.append(f"0.6*{_pulse(0.0, 0.35)}")
    elif intro == "alejar":
        zoom.append(f"0.18*{_pulse(0.0, 0.6)}")
    elif intro == "desenfoque":
        extra.append("gblur=sigma=14:enable='lt(t,0.16)',gblur=sigma=6:enable='between(t,0.16,0.34)'")

    if zoom or shake:
        z = "+".join(zoom) or "0"
        s = "+".join(shake) or "0"
        # el cuadro ampliado se centra sobre el original: `scale` cambia de tamaño por fotograma y `overlay` lo admite
        parts.append("split[fxa][fxb];"
                     f"[fxb]scale=w='2*trunc(540*(1+{z}))':h='2*trunc(960*(1+{z}))':eval=frame:flags=bilinear[fxz];"
                     f"[fxa][fxz]overlay=x='(W-w)/2+24*sin(t*83)*({s})':y='(H-h)/2+18*cos(t*71)*({s})':eval=frame")
    if flash:
        parts.append(f"eq=brightness='{'+'.join(flash)}':eval=frame")
    parts += extra
    return "".join(p + "," for p in parts)
