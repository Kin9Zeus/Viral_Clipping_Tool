"""Subtítulos animados palabra por palabra, gancho en pantalla y barra de progreso, todo en un archivo ASS.

Se renderiza con libass (ffmpeg): una sola ruta de render, rápida y reproducible. Las fuentes (OFL) van en
assets/fonts y se pasan con `fontsdir`, así el resultado es idéntico en Windows, macOS y Linux.
"""
from __future__ import annotations

import re

from .styles import LOOKS, PALETTES
from .util import ass_ts

W, H = 1080, 1920

# size/outline/shadow en píxeles sobre un lienzo de 1080x1920
PRESETS: dict[str, dict] = {
    "pop":     {"font": "Anton", "size": 124, "upper": True, "words": 2, "outline": 9, "shadow": 4, "mode": "word"},
    "karaoke": {"font": "Poppins ExtraBold", "size": 76, "upper": False, "words": 6, "outline": 6, "shadow": 3, "mode": "line"},
    "clean":   {"font": "Poppins ExtraBold", "size": 64, "upper": False, "words": 7, "outline": 4, "shadow": 2, "mode": "plain"},
    "box":     {"font": "Archivo Black", "size": 74, "upper": True, "words": 4, "outline": 16, "shadow": 0, "mode": "line", "box": True},
    "neon":    {"font": "Bebas Neue", "size": 150, "upper": True, "words": 3, "outline": 4, "shadow": 0, "mode": "word", "glow": True},
    "comic":   {"font": "Bangers", "size": 136, "upper": True, "words": 3, "outline": 10, "shadow": 5, "mode": "word", "cycle": True},
}
BASE_Y = {"lower": 1490, "middle": 1130, "upper": 640}   # línea base del bloque (zona segura de Shorts/TikTok)


def ass_color(hex_color: str, alpha: int = 0) -> str:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        h = "FFFFFF"
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H{alpha:02X}{b}{g}{r}".upper()


def _c(hex_color: str) -> str:  # color para override inline
    return ass_color(hex_color)[3:] + "&"  # &HBBGGRR&


def _esc(text: str) -> str:
    return text.replace("\\", "").replace("{", "(").replace("}", ")").replace("\n", " ")


_CJK = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7af]")


def _norm(word: str) -> str:
    return re.sub(r"[^\wÀ-ÿ]", "", word.lower())


def _chunks(words: list[dict], max_words: int, max_chars: int) -> list[list[dict]]:
    chunks: list[list[dict]] = []
    cur: list[dict] = []
    for i, w in enumerate(words):
        cur.append(w)
        nxt = words[i + 1] if i + 1 < len(words) else None
        chars = sum(len(x["w"]) + 1 for x in cur)
        sentence_end = w["w"].endswith((".", "?", "!", "…"))
        soft_end = w["w"].endswith((",", ";", ":")) and len(cur) >= max(2, max_words - 1)
        gap = (nxt["s"] - w["e"]) if nxt else 9
        if len(cur) >= max_words or chars >= max_chars or sentence_end or soft_end or gap > 0.45:
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    return chunks


def wrap_lines(text: str, width: int, max_lines: int = 3) -> str:
    """Reparte el texto en líneas equilibradas (sin palabras huérfanas) usando \\N de ASS."""
    words = text.split()
    total = len(text)
    n = max(1, min(max_lines, -(-total // width)))
    target = -(-total // n) + 2
    out, line = [], ""
    for word in words:
        if line and len(line) + 1 + len(word) > target and len(out) < n - 1:
            out.append(line)
            line = word
        else:
            line = f"{line} {word}".strip()
    if line:
        out.append(line)
    return "\\N".join(out)


def _word_anim(name: str, s: int) -> str:
    """Entrada de la palabra que se está diciendo; `s` es su escala final (100 salvo palabras largas)."""
    def sc(pct: int) -> str:
        return f"\\fscx{s * pct // 100}\\fscy{s * pct // 100}"
    if name == "bounce":
        return f"{sc(135)}\\t(0,80,{sc(90)})\\t(80,150,{sc(112)})\\t(150,230,{sc(100)})"
    if name == "flip":
        return f"{sc(100)}\\frx60\\t(0,85,\\frx0)"
    if name == "zoomblur":
        return f"{sc(160)}\\blur9\\t(0,130,{sc(100)}\\blur0)"
    if name == "shake":
        return f"{sc(108)}\\t(0,50,\\frz6)\\t(50,100,\\frz-6)\\t(100,150,\\frz4)\\t(150,200,\\frz0{sc(100)})"
    if name in ("slide", "type"):
        return sc(106)
    return f"{sc(86)}\\t(0,90,{sc(110)})\\t(90,190,{sc(100)})"


def _hook_style(kind: str, font: str, p: dict, hl: str) -> str:
    white, black = ass_color("#FFFFFF"), ass_color("#111111")
    head = "Style: Hook,"
    tail = ",8,110,110,0,1"
    mid = lambda name, size, fg, border, back, bs, outl, shad: (
        f"{head}{name},{size},{fg},&H000000FF,{border},{back},0,0,0,0,100,100,0,0,{bs},{outl},{shad}{tail}")
    if kind == "etiqueta":
        return mid("Poppins ExtraBold", 68, black, ass_color(hl), "&H00000000", 3, 22, 0)
    if kind == "grito":
        size = int(min(132, 40 / max(0.25, p.get("char", 0.4))))
        return mid(font, size, ass_color(hl), ass_color("#000000"), ass_color("#000000", 0x40), 1, 9, 6)
    if kind == "sticker":
        return mid("Luckiest Guy", 80, white, ass_color(hl), ass_color("#000000", 0x50), 1, 12, 8)
    if kind == "lateral":
        return mid("Russo One", 62, white, ass_color("#111111"), "&H00000000", 3, 22, 0)
    return mid("Poppins ExtraBold", 70, black, ass_color(hl) if kind == "color" else white, "&H00000000", 3, 20, 0)


def _hook_tags(kind: str) -> str:
    x = W // 2
    if kind == "sticker":
        return f"\\an8\\pos({x},260)\\frz4\\fad(120,300)\\fscx40\\fscy40\\t(0,180,\\fscx108\\fscy108)\\t(180,280,\\fscx100\\fscy100)"
    if kind == "lateral":
        return f"\\an8\\move({-x},250,{x},250,0,280)\\fad(0,300)"
    if kind == "grito":
        return f"\\an8\\pos({x},240)\\fad(60,300)\\fscx170\\fscy170\\blur6\\t(0,200,\\fscx100\\fscy100\\blur0)"
    return f"\\an8\\pos({x},250)\\fad(160,300)\\fscx85\\fscy85\\t(0,200,\\fscx100\\fscy100)"


def build_ass(words: list[dict], duration: float, profile: dict, hook: str = "", emphasis: list[str] | None = None,
              preset_override: str | None = None, base_y: int | None = None, style: dict | None = None) -> str:
    """`base_y` fija la línea base de los subtítulos (p. ej. sobre la costura del diseño juego + cámara).
    `style` (de `styles.pick_style`) cambia fuente, colores, animación, gancho y barra; la posición no se toca."""
    cap = profile["captions"]
    ov = profile["overlays"]
    preset_name = preset_override or cap["preset"]
    # un preset pedido a propósito (--preset o por clip) manda sobre la variedad
    look = style and not preset_override
    p = dict(LOOKS[style["look"]] if look else PRESETS[preset_name])
    font = p["font"] if look else (cap.get("font") or p["font"])
    size = int(p["size"] * float(cap.get("size_scale") or 1.0))
    upper = p["upper"] if cap.get("uppercase") is None else bool(cap["uppercase"])
    max_words = int(cap.get("words_per_line") or p["words"])
    primary, hl, outline_c = PALETTES[style["palette"]] if look else (cap["primary_color"], cap["highlight_color"], cap["outline_color"])
    pop_anim = cap.get("animation", "pop") == "pop"
    anim_name = style["anim"] if style and pop_anim else "pop"
    emph = {_norm(e) for e in (emphasis or [])}
    base_y = base_y or BASE_Y.get(cap.get("position", "lower"), BASE_Y["lower"])
    mode = p["mode"]
    box = p.get("box", False)

    styles = [
        # Name, Font, Size, Primary, Secondary, Outline, Back, Bold, It, Ul, So, ScX, ScY, Spc, Ang, BStyle, Outl, Shad, Align, ML, MR, MV, Enc
        f"Style: Cap,{font},{size},{ass_color(primary)},&H000000FF,{ass_color(outline_c)},"
        f"{ass_color('#000000', 0x60) if not box else ass_color('#000000', 0x30)},0,0,0,0,100,100,1,0,"
        f"{3 if box else 1},{p['outline']},{p['shadow']},2,120,120,0,1",
        f"Style: Glow,{font},{size},{ass_color(hl)},&H000000FF,{ass_color(hl)},&H00000000,0,0,0,0,100,100,1,0,1,14,0,2,120,120,0,1",
        _hook_style(style["hook"] if style else "tarjeta", font, p, hl),
        f"Style: Handle,Poppins ExtraBold,40,{ass_color('#FFFFFF', 0x70)},&H000000FF,{ass_color('#000000', 0x90)},&H00000000,0,0,0,0,100,100,2,0,1,3,0,8,60,60,0,1",
        f"Style: Bar,Poppins ExtraBold,20,{ass_color(ov['progress_color'])},&H000000FF,{ass_color(ov['progress_color'])},&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1",
    ]
    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\nScaledBorderAndShadow: yes\n"
        "YCbCr Matrix: TV.709\n\n[V4+ Styles]\n"
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
        "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
        "MarginL, MarginR, MarginV, Encoding\n" % (W, H)
        + "\n".join(styles)
        + "\n\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    )

    ev: list[str] = []

    def add(layer: int, a: float, b: float, style: str, text: str) -> None:
        if b - a > 0.01:
            ev.append(f"Dialogue: {layer},{ass_ts(a)},{ass_ts(b)},{style},,0,0,0,,{text}")

    # ---------- subtítulos
    # Directos con varias lenguas: si el perfil no es de un idioma CJK, no se pintan las palabras en chino/japonés/coreano.
    langs = [str(x).lower() for x in (profile["persona"].get("languages") or [])]
    if langs and not any(x.startswith(("zh", "ja", "ko")) for x in langs):
        words = [w for w in words if not _CJK.search(w["w"])]
    if cap.get("enabled", True) and words:
        max_chars = 17 if p["size"] >= 110 else 30
        if look:
            max_chars = min(max_chars, max(9, int(1500 / (p["char"] * size))))   # como mucho dos líneas
        chunks = _chunks(words, max_words, max_chars)
        pos = f"\\an2\\pos({W // 2},{base_y})"
        palette = [hl, primary, "#FF4D6D", "#4DD2FF"]
        for ci, ch in enumerate(chunks):
            nxt_start = chunks[ci + 1][0]["s"] if ci + 1 < len(chunks) else duration
            chunk_end = min(ch[-1]["e"] + 0.30, nxt_start, duration)
            toks = [(_esc(w["w"].upper() if upper else w["w"])) for w in ch]
            if mode == "plain":
                body = " ".join(toks)
                fade = "\\fad(70,60)" if pop_anim else ""
                add(1, max(0, ch[0]["s"] - 0.03), chunk_end, "Cap", f"{{{pos}{fade}}}{body}")
                continue
            for wi, w in enumerate(ch):
                a = max(0.0, w["s"] - 0.03) if wi else max(0.0, w["s"] - 0.04)
                b = ch[wi + 1]["s"] if wi + 1 < len(ch) else chunk_end
                if wi + 1 < len(ch):
                    b = max(b, a + 0.05)
                parts = []
                for j, tk in enumerate(toks):
                    is_active = j == wi
                    permanent = _norm(ch[j]["w"]) in emph
                    # una palabra larga en una fuente ancha se encoge para no salirse del cuadro
                    fit = min(100, int(80000 / (p["char"] * size * max(1, len(tk))))) if look else 100
                    base = f"\\fscx{fit}\\fscy{fit}" if fit < 100 else ""
                    if is_active:
                        color = palette[(ci + j) % len(palette)] if p.get("cycle") else hl
                        anim = _word_anim(anim_name, fit) if pop_anim else base
                        parts.append(f"{{\\1c{_c(color)}{anim}}}{tk}{{\\r}}")
                    else:
                        # «type»: las palabras todavía no dichas no se ven
                        hidden = "\\alpha&HFF&" if anim_name == "type" and j > wi else ""
                        tint = f"\\1c{_c(hl)}" if permanent else ""
                        tag = base + tint + hidden
                        parts.append(f"{{{tag}}}{tk}{{\\r}}" if tag else tk)
                body = " ".join(parts)
                line_pos = pos
                if anim_name == "slide" and wi == 0:
                    line_pos = f"\\an2\\move({W // 2},{base_y + 70},{W // 2},{base_y},0,130)\\fad(90,0)"
                tilt = "\\frz-2" if p.get("cycle") and ci % 2 else ("\\frz2" if p.get("cycle") else "")
                add(1, a, b, "Cap", f"{{{line_pos}{tilt}}}{body}")
                if p.get("glow"):
                    add(0, a, b, "Glow", f"{{{pos}\\blur14\\alpha&H60&}}{' '.join(toks)}")

    # ---------- gancho en pantalla (arriba, zona segura)
    if ov.get("hook_title") and hook:
        end = min(float(ov.get("hook_seconds", 2.8)), max(1.0, duration - 0.5))
        txt = wrap_lines(_esc(hook.upper()), 22)
        add(2, 0.15, end, "Hook", f"{{{_hook_tags(style['hook'] if style else 'tarjeta')}}}{txt}")

    # ---------- handle / marca
    if ov.get("handle"):
        add(2, 0.0, duration, "Handle", f"{{\\an8\\pos({W // 2},140)}}{_esc(ov['handle'])}")

    # ---------- barra de progreso
    if ov.get("progress_bar"):
        d_ms = int(duration * 1000)
        kind = style["bar"] if style else "abajo"
        thick, top = {"abajo": (14, H - 22), "arriba": (12, 0), "gruesa": (28, H - 28)}[kind]
        color = f"\\1c{_c(hl)}" if style else ""
        add(3, 0.0, duration, "Bar",
            f"{{\\an7\\pos(0,{top}){color}\\fscx0\\t(0,{d_ms},\\fscx100)\\bord0\\shad0\\p1}}m 0 0 l {W} 0 {W} {thick} 0 {thick}{{\\p0}}")

    return head + "\n".join(ev) + "\n"
