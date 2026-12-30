"""Perfiles de estilo por persona/canal (perfiles/<nombre>.yaml) y valores por defecto."""
from __future__ import annotations

from pathlib import Path

import yaml

from .paths import PROFILES
from .util import deep_merge, slugify

DEFAULTS: dict = {
    "version": 1,
    "persona": {"name": "", "channel": "", "niche": "", "audience": "", "languages": ["es"]},
    "output": {
        "platforms": ["youtube_shorts", "tiktok"],
        "clips_per_video": 5,
        "clip_length": {"min": 20, "target": 40, "max": 60},
        "fps": 30,
    },
    "selection": {
        # 1 = poco importante · 5 = lo más importante
        "criteria": {"insight": 3, "humor": 3, "story": 3, "emotion": 3, "controversy": 3, "practical_value": 3},
        "hook_style": "curiosity",  # curiosity | bold_claim | question | story
        "avoid": [],
        "output_language": "auto",  # idioma de títulos/descripciones: auto = el del video
        "notes": "",
    },
    "captions": {
        "enabled": True,
        "preset": "pop",  # pop | karaoke | clean | box | neon | comic
        "font": None,  # None = la del preset
        "size_scale": 1.0,
        "uppercase": None,  # None = el del preset
        "words_per_line": None,  # None = el del preset
        "position": "lower",  # lower | middle | upper
        "primary_color": "#FFFFFF",
        "highlight_color": "#FFE600",
        "outline_color": "#000000",
        "animation": "pop",  # pop | none
    },
    "layout": {
        "mode": "auto",  # auto | fill | fit_blur | stack
        "face_tracking": True,
        # Juego + cámara del streamer (facecam): `auto` lo detecta; `stack` lo fuerza.
        "game_share": "auto",  # alto del juego: «auto» = la cámara toma el alto de su proporción (600–864 px) · o una fracción 0,35–0,7
        "game_fit": "crop",  # crop = ventana central a pantalla completa · full = juego entero sobre fondo difuminado
        "facecam": None,  # [x, y, ancho, alto] en fracciones 0–1 del cuadro; None = detectarla sola
        "zoom": "subtle",  # none | subtle | dynamic
        "trim_pauses": "light",  # off | light | tight
        "crop_bars": True,  # quitar las barras negras del video original antes de encuadrar
        "safe_fallback": True,  # en layout auto: si el recorte pierde la cara, volver a la escena completa
    },
    "overlays": {
        "hook_title": True,
        "hook_seconds": 2.8,
        "progress_bar": True,
        "progress_color": "#FFE600",
        "handle": "",
    },
    "variety": {  # cada clip toma un estilo distinto (fuente, colores, animación, efectos, emojis y resaltados)
        "enabled": True,
        "emojis": True,
        "effects": True,   # color, golpes de zoom, sacudidas, destellos, entradas
        "highlight": True,  # resaltar con seguimiento lo que se menciona
        "sfx": True,       # sonidos cortos que subrayan momentos (independiente de `enabled`)
        "sfx_volume": 1.0,  # 0.5 = la mitad · 1.5 = más presentes
        "seed": None,      # cambia el número para barajar de otra forma
    },
    "audio": {"loudness_lufs": -14.0, "denoise": False, "music_file": None, "music_volume": 0.08},
    "transcription": {"model": "auto", "language": "auto"},
    "download": {"max_height": 1080, "cookies_from_browser": None, "cookies_file": None},
    "publish": {"hashtags": [], "hashtag_count": 5, "cta": ""},
}

ENUMS = {
    ("captions", "preset"): {"pop", "karaoke", "clean", "box", "neon", "comic"},
    ("captions", "position"): {"lower", "middle", "upper"},
    ("captions", "animation"): {"pop", "none"},
    ("layout", "mode"): {"auto", "fill", "fit_blur", "stack"},
    ("layout", "game_fit"): {"crop", "full"},
    ("layout", "zoom"): {"none", "subtle", "dynamic"},
    ("layout", "trim_pauses"): {"off", "light", "tight"},
    ("selection", "hook_style"): {"curiosity", "bold_claim", "question", "story"},
}


class NoProfile(RuntimeError):
    pass


def _file(name: str) -> Path:
    return PROFILES / f"{slugify(name)}.yaml"


def list_profiles() -> list[str]:
    PROFILES.mkdir(parents=True, exist_ok=True)
    return sorted(p.stem for p in PROFILES.glob("*.yaml") if not p.stem.endswith(".example"))


def active_name() -> str | None:
    marker = PROFILES / ".activo"
    if marker.exists():
        name = marker.read_text(encoding="utf-8").strip()
        if name and _file(name).exists():
            return slugify(name)
    profiles = list_profiles()
    return profiles[0] if len(profiles) == 1 else None


def set_active(name: str) -> None:
    if not _file(name).exists():
        raise NoProfile(f"No existe el perfil '{name}'. Perfiles: {', '.join(list_profiles()) or '(ninguno)'}")
    (PROFILES / ".activo").write_text(slugify(name), encoding="utf-8")


def validate(data: dict) -> list[str]:
    """Devuelve una lista de problemas (vacía si el perfil es válido)."""
    problems: list[str] = []

    def walk(ref: dict, cur: dict, path: str) -> None:
        for k, v in cur.items():
            if k not in ref:
                problems.append(f"clave desconocida: {path}{k}")
            elif isinstance(ref[k], dict) and isinstance(v, dict) and k not in ("criteria",):
                walk(ref[k], v, f"{path}{k}.")

    walk(DEFAULTS, data, "")
    for (sec, key), allowed in ENUMS.items():
        val = data.get(sec, {}).get(key)
        if val is not None and val not in allowed:
            problems.append(f"{sec}.{key}='{val}' no es válido (usa: {', '.join(sorted(allowed))})")
    lay = data.get("layout", {})
    share = lay.get("game_share")
    if share is not None and share != "auto" and not (isinstance(share, (int, float)) and 0.35 <= share <= 0.7):
        problems.append("layout.game_share debe ser un número entre 0,35 y 0,7 o «auto»")
    for key in ("enabled", "emojis", "effects", "highlight", "sfx"):
        if key in data.get("variety", {}) and not isinstance(data["variety"][key], bool):
            problems.append(f"variety.{key} debe ser true o false")
    vol = data.get("variety", {}).get("sfx_volume", 1.0)
    if not isinstance(vol, (int, float)) or isinstance(vol, bool) or not 0 <= vol <= 2:
        problems.append("variety.sfx_volume debe ser un número entre 0 y 2")
    for key in ("crop_bars", "safe_fallback"):
        if key in lay and not isinstance(lay[key], bool):
            problems.append(f"layout.{key} debe ser true o false")
    fc = lay.get("facecam")
    if fc is not None and not (isinstance(fc, list) and len(fc) == 4 and all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in fc)
                               and fc[2] > 0 and fc[3] > 0 and fc[0] + fc[2] <= 1.001 and fc[1] + fc[3] <= 1.001):
        problems.append("layout.facecam debe ser [x, y, ancho, alto] en fracciones 0–1 del cuadro (o null)")
    return problems


def load_profile(name: str | None = None) -> dict:
    name = slugify(name) if name else active_name()
    if not name:
        raise NoProfile("No hay perfil de estilo activo. Ejecuta /estilo para crearlo (onboarding).")
    path = _file(name)
    if not path.exists():
        raise NoProfile(f"No existe el perfil '{name}'.")
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    prof = deep_merge(DEFAULTS, raw)
    prof["_name"] = name
    return prof


def save_profile(name: str, data: dict, activate: bool = True) -> Path:
    problems = validate(data)
    if problems:
        raise ValueError("Perfil inválido:\n- " + "\n- ".join(problems))
    PROFILES.mkdir(parents=True, exist_ok=True)
    path = _file(name)
    merged = deep_merge(DEFAULTS, data)
    merged.pop("_name", None)
    header = (
        "# Perfil de estilo de clipping. Edítalo a mano o vuelve a ejecutar /estilo.\n"
        "# Los valores que faltan toman el valor por defecto de engine/clipper/config.py.\n"
    )
    path.write_text(header + yaml.safe_dump(merged, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")
    if activate:
        set_active(name)
    return path
