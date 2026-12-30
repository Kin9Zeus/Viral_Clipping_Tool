"""Línea de comandos del motor:  node scripts/clipper.mjs <comando> …"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from . import __version__
from .util import fmt_ts, log, read_json, setup_console, slugify


# ------------------------------------------------------------------ doctor
def _ytdlp_age_days(version: str) -> int | None:
    """Días desde la fecha de la versión de yt-dlp (se numera AAAA.MM.DD), o None si no se reconoce."""
    import datetime
    import re
    m = re.match(r"(\d{4})\.(\d{1,2})\.(\d{1,2})", version)
    if not m:
        return None
    try:
        return (datetime.date.today() - datetime.date(int(m[1]), int(m[2]), int(m[3]))).days
    except ValueError:
        return None


def cmd_update_ytdlp(_a) -> int:
    print("Actualizando yt-dlp (lo único del motor que envejece rápido)…")
    r = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp[default]"])
    return r.returncode


def cmd_selftest(_a) -> int:
    from .selftest import run
    return run()


def cmd_doctor(_a) -> int:
    from .paths import FONTS, MODELS, ROOT, YUNET
    problems = 0

    def row(ok: bool, label: str, detail: str = "") -> None:
        nonlocal problems
        problems += 0 if ok else 1
        print(f"{'✓' if ok else '✗'} {label}{(' — ' + detail) if detail else ''}")

    print(f"clipper {__version__} · Python {sys.version.split()[0]} · raíz {ROOT}")
    try:  # versión del producto instalada (la escribe el zip; update.mjs la actualiza)
        mf = json.loads((ROOT / "MANIFEST.json").read_text(encoding="utf-8")).get("version", {})
        print(f"versión instalada {mf.get('commit', '?')} ({mf.get('fecha', '?')})")
    except Exception:
        pass
    from .util import ffmpeg_bin, ffprobe_bin
    try:
        ff = ffmpeg_bin()
        ver = subprocess.run([ff, "-version"], capture_output=True, text=True).stdout.splitlines()[0]
        filt = subprocess.run([ff, "-hide_banner", "-filters"], capture_output=True, text=True).stdout
        row(True, "ffmpeg", ver.split(" Copyright")[0])
        row(" ass " in filt, "libass (filtro ass, subtítulos animados)")
        ffprobe_bin()
        row(True, "ffprobe")
    except Exception as e:
        row(False, "ffmpeg", str(e))
    try:
        import yt_dlp
        ver = yt_dlp.version.__version__
        row(True, "yt-dlp", ver)
        age = _ytdlp_age_days(ver)
        if age is not None and age > 75:
            print(f"ℹ yt-dlp tiene {age} días: YouTube cambia a menudo y una versión vieja deja de descargar. "
                  "Actualízalo con: node scripts/clipper.mjs update-ytdlp")
    except Exception as e:
        row(False, "yt-dlp", str(e))
    node = shutil.which("node")
    row(bool(node), "node (runtime JS que YouTube exige a yt-dlp)", node or "instala Node.js 20+")
    try:
        import faster_whisper  # noqa: F401
        row(True, "faster-whisper", getattr(faster_whisper, "__version__", ""))
    except Exception as e:
        row(False, "faster-whisper", str(e))
    try:
        import cv2
        row(True, "OpenCV", cv2.__version__)
    except Exception as e:
        row(False, "OpenCV", str(e))
    row(YUNET.exists(), "modelo de caras YuNet", str(YUNET.relative_to(ROOT)) if YUNET.exists() else "falta; ejecuta scripts/setup.mjs")
    from .asd import ASD_DIR, models_ready
    row(models_ready(), "modelos de hablante activo (LR-ASD, ONNX)", str(ASD_DIR.relative_to(ROOT)) if models_ready() else "faltan; ejecuta scripts/setup.mjs")
    fonts = sorted(p.name for p in FONTS.glob("*.ttf"))
    row(len(fonts) >= 5, "fuentes incluidas (OFL)", ", ".join(fonts))
    from .transcribe import cuda_available, pick_model
    model, dev, comp = pick_model("auto")
    row(True, "transcripción", f"{model} en {dev.upper()} ({comp})" + ("" if dev == "cuda" else " · sin GPU CUDA utilizable (CPU es suficiente)"))
    smi = shutil.which("nvidia-smi")
    if smi:
        out = subprocess.run([smi, "--query-gpu=name,driver_version", "--format=csv,noheader"], capture_output=True, text=True).stdout.strip()
        print(f"ℹ GPU: {out}")
        try:
            drv = float(out.split(",")[-1].strip().split(".")[0])
            if drv < 570:
                print("ℹ El driver NVIDIA es antiguo (<570): ni CUDA 12 (Whisper en GPU) ni NVENC de ffmpeg 8 funcionan. "
                      "Se usa CPU/libx264 automáticamente. Actualizar el driver acelera el render.")
        except Exception:
            pass
    from .config import active_name, list_profiles
    prof = active_name()   # informativo: sin perfil es lo normal justo después de instalar (el onboarding lo crea)
    print(("✓ " if prof else "ℹ ") + "perfil de estilo activo — " + (prof or "ninguno todavía: se crea en tu primera sesión con /estilo"))
    return 0 if problems == 0 else 1


# ------------------------------------------------------------------ fetch
def cmd_fetch(a) -> int:
    from .analysis import analyze
    from .config import load_profile
    from .download import fetch_video
    from .transcribe import transcribe

    prof = load_profile(a.profile)
    job = fetch_video(a.source, max_height=prof["download"]["max_height"],
                      cookies_browser=prof["download"].get("cookies_from_browser"),
                      cookies_file=prof["download"].get("cookies_file"))
    ranges = None
    dur = job.info.get("duration") or 0
    heat_n = a.heat if a.heat else (6 if (dur > 2400 and not a.full) else 0)  # videos >40 min: solo tramos calientes
    if heat_n:
        from .transcribe import heat_ranges
        ranges = heat_ranges(job, top=heat_n) or None
        if ranges is None:
            print("ℹ Este video no trae heatmap: se transcribe entero.")
    transcribe(job, a.model or prof["transcription"]["model"], prof["transcription"]["language"], force=a.force, ranges=ranges)
    cands = analyze(job, prof, a.top)
    info = job.info
    dur = info.get("duration") or 0
    print("\n" + "─" * 60)
    print(f"LISTO PARA SELECCIONAR · job: {job.id}")
    print(f"Título: {info.get('title')} · {fmt_ts(dur, 0)} · {len(cands)} candidatos")
    print(f"Candidatos:     {job.candidates_file}")
    print(f"Transcripción:  {job.transcript_md}")
    print(f"Escribe la selección en: {job.selection_file}")
    return 0


def cmd_window(a) -> int:
    from .analysis import window_text
    from .download import Job
    print(window_text(Job.existing(a.job), a.start, a.end))
    return 0


# ------------------------------------------------------------------ render
def cmd_render(a) -> int:
    from .config import load_profile
    from .download import Job
    from .render import auto_selection, render_job

    job = Job.existing(a.job)
    prof = load_profile(a.profile)
    if a.preset:
        prof["captions"]["preset"] = a.preset
    if a.no_sfx:
        prof["variety"]["sfx"] = False
    if a.no_variety:
        prof["variety"]["enabled"] = False
    if a.seed is not None:
        prof["variety"]["seed"] = a.seed
    if a.layout:
        prof["layout"]["mode"] = a.layout
    if a.facecam:
        prof["layout"]["facecam"] = [float(v) for v in a.facecam.split(",")]
        prof["layout"]["mode"] = "stack"
    if a.auto:
        selection = auto_selection(job, a.auto)
    else:
        sel_path = Path(a.selection) if a.selection else job.selection_file
        selection = read_json(sel_path)
        if not selection:
            print(f"No encuentro la selección en {sel_path}. Escríbela (skill clip) o usa --auto N.")
            return 2
    only = [int(x) for x in a.clips.split(",")] if a.clips else None
    results = render_job(job, prof, selection, only=only, keep_work=a.keep_work)
    return 0 if all(r.get("ok") for r in results) else 1


# ------------------------------------------------------------------ perfiles
def cmd_profile(a) -> int:
    from . import brain
    from .config import DEFAULTS, active_name, list_profiles, load_profile, save_profile, set_active, validate

    if a.action == "list":
        act = active_name()
        for n in list_profiles():
            print(("* " if n == act else "  ") + n)
        if not list_profiles():
            print("(no hay perfiles: ejecuta /estilo)")
    elif a.action == "show":
        import yaml
        prof = load_profile(a.name)
        print(yaml.safe_dump({k: v for k, v in prof.items() if not k.startswith("_")}, allow_unicode=True, sort_keys=False))
    elif a.action == "defaults":
        import yaml
        print(yaml.safe_dump(DEFAULTS, allow_unicode=True, sort_keys=False))
    elif a.action == "use":
        set_active(a.name)
        print(f"Perfil activo: {a.name}")
    elif a.action == "sync":
        print(brain.sync_profile(load_profile(a.name)))
    elif a.action == "save":
        raw = sys.stdin.read() if a.json == "-" else Path(a.json).read_text(encoding="utf-8")
        data = json.loads(raw)
        problems = validate(data)
        if problems:
            print("Perfil inválido:\n- " + "\n- ".join(problems))
            return 2
        path = save_profile(a.name, data, activate=True)
        prof = load_profile(a.name)
        note = brain.sync_profile(prof)
        print(f"✓ Perfil guardado y activado: {path}\n✓ Nota del cerebro: {note}")
    return 0


# ------------------------------------------------------------------ vista previa de estilos
def cmd_preview(a) -> int:
    from .captions import PRESETS, build_ass
    from .config import load_profile
    from .paths import FONTS, OUT, WORK
    from .util import run_ffmpeg

    from .config import DEFAULTS, NoProfile
    try:
        prof = load_profile(a.profile)
    except NoProfile:  # primera sesión: se muestra con los valores por defecto
        prof = json.loads(json.dumps(DEFAULTS))
        prof["_name"] = "(por defecto)"
    lang = a.lang or (prof["persona"].get("languages") or ["es"])[0]
    text = "Esto cambia todo lo que creías saber hoy" if lang.startswith("es") else "This changes everything you thought you knew"
    hook = "Lo que nadie te cuenta" if lang.startswith("es") else "What nobody tells you"
    words = []
    t = 0.9
    for w in text.split():
        words.append({"w": w, "s": round(t, 2), "e": round(t + 0.38, 2)})
        t += 0.42
    pdir = WORK / "_previews"
    pdir.mkdir(parents=True, exist_ok=True)
    fonts = pdir / "fonts"
    if not fonts.exists():
        shutil.copytree(FONTS, fonts, ignore=shutil.ignore_patterns("*.txt"))
    names = list(PRESETS)
    for name in names:
        prof2 = json.loads(json.dumps(prof))
        ass = build_ass(words, 3.5, prof2, hook=hook, emphasis=[], preset_override=name)
        ass += f"Dialogue: 4,0:00:00.00,0:00:03.50,Handle,,0,0,0,,{{\\an8\\pos(540,70)}}{name}\n"
        (pdir / f"{name}.ass").write_text(ass, encoding="utf-8")
        run_ffmpeg([
            "-f", "lavfi", "-i", "gradients=s=1080x1920:c0=0x16213e:c1=0x3a1c5c:x0=0:y0=0:x1=1080:y1=1920:d=3.5:speed=0:rate=10",
            "-vf", f"ass={name}.ass:fontsdir=fonts", "-ss", "1.6", "-frames:v", "1", f"{name}.png",
        ], cwd=pdir, desc=f"vista previa {name}")
    inputs = []
    for n in names:
        inputs += ["-i", f"{n}.png"]
    scaled = "".join(f"[{i}:v]scale=540:960[s{i}];" for i in range(len(names)))
    row = lambda ids: "".join(f"[s{i}]" for i in ids) + f"hstack=inputs={len(ids)}[r{ids[0]}];"
    graph = scaled + row([0, 1, 2]) + row([3, 4, 5]) + "[r0][r3]vstack=inputs=2[out]"
    OUT.mkdir(exist_ok=True)
    dest = OUT / "_previews"
    dest.mkdir(exist_ok=True)
    run_ffmpeg([*inputs, "-filter_complex", graph, "-map", "[out]", "-frames:v", "1", str(dest / "estilos.png")], cwd=pdir, desc="hoja de estilos")
    print(f"✓ Hoja de estilos: {dest / 'estilos.png'}\n   Orden: pop, karaoke, clean / box, neon, comic")
    return 0


# ------------------------------------------------------------------ estado
def cmd_status(_a) -> int:
    from .paths import OUT, WORK
    from .config import active_name
    print(f"Perfil activo: {active_name() or '(ninguno)'}")
    jobs = sorted(p for p in WORK.glob("*") if p.is_dir() and not p.name.startswith("_"))
    if not jobs:
        print("Sin videos procesados todavía.")
    for j in jobs:
        info = read_json(j / "info.json", {}) or {}
        stages = [("descarga", (j / "audio.wav").exists() or (j / "source.mp4").exists()), ("transcripción", (j / "transcript.json").exists()),
                  ("candidatos", (j / "candidates.md").exists()), ("selección", (j / "selection.json").exists())]
        out_dir = OUT / slugify(info.get("title") or "x", 50)
        nclips = len(list(out_dir.glob("*.mp4"))) if info.get("title") else 0
        print(f"- {j.name} · {info.get('title', '?')[:50]} · " + " ".join(("✓" if ok else "·") + n for n, ok in stages) + f" · {nclips} clips")
    return 0


def main(argv: list[str] | None = None) -> int:
    setup_console()
    ap = argparse.ArgumentParser(prog="clipper", description="Motor de clipping automático (YouTube → 9:16)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("doctor", help="comprueba dependencias").set_defaults(fn=cmd_doctor)

    f = sub.add_parser("fetch", help="descarga + transcribe + candidatos")
    f.add_argument("source", help="URL de YouTube (u otro sitio) o ruta a un video local")
    f.add_argument("--profile"); f.add_argument("--model"); f.add_argument("--top", type=int)
    f.add_argument("--force", action="store_true", help="rehacer la transcripción")
    f.add_argument("--full", action="store_true", help="transcribir todo aunque el video sea largo")
    f.add_argument("--heat", type=int, nargs="?", const=6, metavar="N",
                   help="videos largos: transcribir solo N tramos de ~5 min alrededor de los picos del heatmap (por defecto 6)")
    f.set_defaults(fn=cmd_fetch)

    w = sub.add_parser("window", help="texto de un rango de tiempo")
    w.add_argument("job"); w.add_argument("start", type=float); w.add_argument("end", type=float)
    w.set_defaults(fn=cmd_window)

    r = sub.add_parser("render", help="renderiza los clips de la selección")
    r.add_argument("job"); r.add_argument("--profile"); r.add_argument("--selection")
    r.add_argument("--auto", type=int, help="sin Claude: usa las N mejores ventanas heurísticas")
    r.add_argument("--clips", help="solo estos números, p. ej. 1,3"); r.add_argument("--preset", help="forzar preset de subtítulos")
    r.add_argument("--layout", choices=["auto", "fill", "fit_blur", "stack"], help="forzar el encuadre")
    r.add_argument("--facecam", metavar="X,Y,W,H", help="cámara del streamer a mano (fracciones 0-1 del cuadro); fuerza stack")
    r.add_argument("--keep-work", action="store_true")
    r.add_argument("--no-sfx", action="store_true", help="sin sonidos cortos")
    r.add_argument("--no-variety", action="store_true", help="sin estilos aleatorios: solo el preset del perfil")
    r.add_argument("--seed", type=int, help="barajar los estilos de otra forma")
    r.set_defaults(fn=cmd_render)

    p = sub.add_parser("profile", help="perfiles de estilo")
    p.add_argument("action", choices=["list", "show", "defaults", "use", "sync", "save"])
    p.add_argument("name", nargs="?"); p.add_argument("--json", help="ruta del JSON del perfil o '-' para stdin")
    p.set_defaults(fn=cmd_profile)

    v = sub.add_parser("preview-styles", help="hoja de muestra de los presets de subtítulos")
    v.add_argument("--profile"); v.add_argument("--lang", choices=["es", "en"], help="idioma del texto de muestra")
    v.set_defaults(fn=cmd_preview)

    sub.add_parser("status", help="videos y clips").set_defaults(fn=cmd_status)
    sub.add_parser("update-ytdlp", help="actualiza yt-dlp (YouTube cambia a menudo)").set_defaults(fn=cmd_update_ytdlp)
    sub.add_parser("selftest", help="autodiagnóstico: renderiza videos sintéticos y revisa el resultado").set_defaults(fn=cmd_selftest)

    args = ap.parse_args(argv)
    try:
        return args.fn(args)
    except Exception as exc:  # mensajes limpios para el usuario; traza con CLIPPER_DEBUG=1
        if os.environ.get("CLIPPER_DEBUG"):
            raise
        print(f"✗ {exc}")
        return 1
