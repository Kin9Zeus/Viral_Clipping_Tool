"""Paso 5: de la selección de Claude a clips 9:16 listos para subir (corte → cámara → subtítulos → audio → export)."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
import time
import traceback
from pathlib import Path

from . import brain
from .analysis import build_sentences
from .captions import BASE_Y, build_ass
from .download import Job
from .paths import FONTS, OUT, ROOT
from . import facecam as fcam
from . import effects, emoji, highlight, qa, scene, sfx, styles
from .reframe import build_camera, detect_speaker_path, write_sendcmd, zoom_beats
from .util import (ffmpeg_bin, fmt_ts, log, note_name, probe, read_json, run_ffmpeg, slugify, write_json)

PAD_START, PAD_END = 0.12, 0.35


# ------------------------------------------------------------------ selección → especificación de cada clip
def resolve_clips(job: Job, selection: dict, profile: dict) -> list[dict]:
    data = read_json(job.transcript_file)
    sents = read_json(job.dir / "sentences.json") or build_sentences(data["words"])
    words = data["words"]
    dur_total = (job.info.get("duration") or data.get("duration") or words[-1]["e"])
    lo, hi = profile["output"]["clip_length"]["min"], profile["output"]["clip_length"]["max"]
    specs = []
    for n, c in enumerate(selection.get("clips", []), 1):
        if "from" in c and "to" in c:
            a_i, b_i = int(c["from"]), int(c["to"])
            if not (0 <= a_i <= b_i < len(sents)):
                raise ValueError(f"Clip {n}: frases fuera de rango (hay s0–s{len(sents)-1}).")
            start, end = sents[a_i]["s"], sents[b_i]["e"]
        else:
            start, end = float(c["start"]), float(c["end"])
            for s in sents:  # ajustar a límites de frase cercanos
                if s["s"] <= start <= s["e"] and start - s["s"] < 3.0:
                    start = s["s"]
                if s["s"] <= end <= s["e"] and s["e"] - end < 3.0:
                    end = s["e"]
        prev_end = max([s["e"] for s in sents if s["e"] <= start + 0.01] or [0.0])
        next_start = min([s["s"] for s in sents if s["s"] >= end - 0.01] or [dur_total])
        start = max(start - PAD_START, prev_end + 0.02, 0.0)
        end = min(end + PAD_END, next_start - 0.02 if next_start > end else end + PAD_END, dur_total)
        d = end - start
        warn = None
        if d < lo * 0.7 or d > hi * 1.3:
            warn = f"duración {d:.0f}s fuera del rango del perfil ({lo}–{hi}s)"
        specs.append({
            "n": n, "start": round(start, 2), "end": round(end, 2), "duration": round(d, 1),
            "title": (c.get("title") or "").strip(), "hook": (c.get("hook") or "").strip(),
            "score": c.get("score"), "reason": c.get("reason", ""), "description": c.get("description", ""),
            "hashtags": c.get("hashtags", []), "emphasis": c.get("emphasis", []),
            "caption_preset": c.get("caption_preset"), "warning": warn,
            "emojis": c.get("emojis", []), "highlights": c.get("highlights", []), "sfx": c.get("sfx", []),
        })
    return specs


def auto_selection(job: Job, count: int) -> dict:
    """Selección sin Claude: las mejores ventanas heurísticas (útil para pruebas o modo 100 % automático)."""
    cands = read_json(job.dir / "candidates.json") or []
    sents = read_json(job.dir / "sentences.json") or []
    best = sorted(cands, key=lambda c: c["score"], reverse=True)[:count]
    clips = []
    for c in sorted(best, key=lambda c: c["start"]):
        first = sents[c["from"]]["text"]
        hook = " ".join(first.split()[:9]).rstrip(".,;:")
        clips.append({"from": c["from"], "to": c["to"], "title": hook, "hook": hook, "score": c["score"],
                      "reason": "Selección automática por heurística (sin revisión de Claude)."})
    return {"clips": clips}


# ------------------------------------------------------------------ recorte con pausas comprimidas
def plan_segments(words: list[dict], start: float, end: float, mode: str) -> list[tuple[float, float]]:
    if mode == "off" or not words:
        return [(start, end)]
    thresh, keep_total = (0.8, 0.35) if mode == "light" else (0.45, 0.2)
    keep_a = keep_total * 0.45
    keep_b = keep_total - keep_a
    cuts: list[tuple[float, float]] = []
    for w0, w1 in zip(words, words[1:]):
        gap = w1["s"] - w0["e"]
        if gap > thresh:
            cuts.append((w0["e"] + keep_a, w1["s"] - keep_b))
    segs, cur = [], start
    for a, b in cuts:
        if a - cur >= 0.3:
            segs.append((cur, a))
            cur = b
    segs.append((cur, end))
    return [(a, b) for a, b in segs if b - a > 0.05]


class Remap:
    def __init__(self, segs: list[tuple[float, float]]):
        self.segs = segs
        self.off, acc = [], 0.0
        for a, b in segs:
            self.off.append(acc)
            acc += b - a
        self.total = acc

    def __call__(self, t: float) -> float:
        for (a, b), o in zip(self.segs, self.off):
            if t <= b + 1e-3:
                return o + max(0.0, min(t, b) - a)
        return self.total


def cut_clip(job: Job, segs: list[tuple[float, float]], dst: Path, fps: int, src: Path, off: float = 0.0,
             crop: tuple[int, int, int, int] | None = None) -> None:
    """`src` puede ser un tramo descargado: `off` es el instante del video original en el que empieza.
    `crop` = (w, h, x, y) quita las barras negras del original antes de todo lo demás."""
    vcrop = f",crop={crop[0]}:{crop[1]}:{crop[2]}:{crop[3]}" if crop else ""
    ss = max(0.0, segs[0][0] - off - 1.0)
    span = segs[-1][1] - off - ss + 1.0
    vparts, aparts, n = [], [], len(segs)
    for k, (a, b) in enumerate(segs):
        a0, b0 = a - off - ss, b - off - ss
        vparts.append(f"[0:v]trim=start={a0:.3f}:end={b0:.3f},setpts=PTS-STARTPTS{vcrop}[v{k}]")
        d = b - a
        fade = f"afade=t=in:st=0:d=0.012,afade=t=out:st={max(0, d - 0.012):.3f}:d=0.012"
        aparts.append(f"[0:a]atrim=start={a0:.3f}:end={b0:.3f},asetpts=PTS-STARTPTS,{fade}[a{k}]")
    if n == 1:
        graph = ";".join(vparts + aparts).replace("[v0]", "[vv]").replace("[a0]", "[aa]")
        graph += f";[vv]fps={fps}[v];[aa]anull[a]"
    else:
        join = "".join(f"[v{k}][a{k}]" for k in range(n))
        graph = ";".join(vparts + aparts) + f";{join}concat=n={n}:v=1:a=1[vc][a];[vc]fps={fps}[v]"
    run_ffmpeg([
        "-ss", f"{ss:.3f}", "-t", f"{span:.3f}", "-i", str(src), "-filter_complex", graph,
        "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "14", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(dst),
    ], desc="cortar clip")


def key_moments(words: list[dict], duration: float, emphasis: list[str], extra: list[float]) -> list[float]:
    """Instantes fuertes del clip (énfasis, cifras, exclamaciones, emojis) donde caen los efectos, separados entre sí."""
    clean = lambda w: re.sub(r"\W", "", w.lower())
    emph = {clean(e) for e in emphasis}
    strong = [w["s"] for w in words if clean(w["w"]) in emph or any(c.isdigit() for c in w["w"]) or w["w"].endswith("!")]
    pool = sorted(strong + extra)
    if len(pool) < max(1, int(duration // 12)):   # poco donde agarrarse: inicios de frase
        pool = sorted(pool + [b["s"] for a, b in zip(words, words[1:]) if a["w"].endswith((".", "?", "!"))])
    out: list[float] = []
    for t in pool:
        if 1.2 <= t <= duration - 1.0 and (not out or t - out[-1] >= 5.0):
            out.append(round(t, 2))
    return out[: max(1, int(duration // 7))]


# ------------------------------------------------------------------ audio
def measure_loudness(path: Path, target: float, denoise: bool) -> dict | None:
    pre = "afftdn=nf=-25," if denoise else ""
    cmd = [ffmpeg_bin(), "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af",
           f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", res.stderr, re.S)
    return json.loads(m.group(0)) if m else None


def audio_filter(m: dict | None, target: float, denoise: bool) -> str:
    pre = "afftdn=nf=-25," if denoise else ""
    if not m:
        return f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11"
    return (f"{pre}loudnorm=I={target}:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
            f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")


# ------------------------------------------------------------------ exportación final
def final_encode(job: Job, cut: Path, work: Path, ass_name: str, cam_name: str | None, layout: str, cam0: tuple,
                 af: str, profile: dict, dst: Path, music: Path | None, stack: dict | None = None,
                 extras: dict | None = None) -> None:
    ex = extras or {}
    fonts_rel = "fonts"
    assf = f"{ex.get('fx', '')}ass={ass_name}:fontsdir={fonts_rel}"
    if layout == "stack":
        vf = fcam.stack_filter(stack, assf)
    elif layout == "fill":
        x, y, w, h = cam0
        vf = (f"[0:v]sendcmd=f={cam_name},crop=w={w}:h={h}:x={x}:y={y},scale=1080:1920:flags=lanczos,"
              f"setsar=1,{assf},format=yuv420p[v]")
    elif layout == "fit_blur":
        vf = ("[0:v]split=2[bg][fg];"
              "[bg]scale=108:192:force_original_aspect_ratio=increase,crop=108:192,gblur=sigma=3,"
              "scale=1080:1920:flags=bicubic,eq=brightness=-0.14:saturation=1.15[bgb];"
              "[fg]scale=1080:-2:flags=lanczos[fgs];"
              f"[bgb][fgs]overlay=(W-w)/2:(H-h)/2,setsar=1,{assf},format=yuv420p[v]")
    else:  # native (el video ya es vertical)
        vf = ("[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,"
              f"{assf},format=yuv420p[v]")
    if ex.get("marks"):      # marcas con seguimiento: se dibujan sobre el video fuente, antes de reencuadrar
        if layout == "fit_blur":   # solo en la imagen nítida: en el fondo difuminado se verían duplicadas
            marks = ex["marks"].replace("[0:v]", "[fg]")
            vf = vf.replace("[bg][fg];", f"[bg][fg];{marks};", 1).replace("[fg]scale=1080:-2", "[src]scale=1080:-2", 1)
        else:
            vf = ex["marks"] + ";" + vf.replace("[0:v]", "[src]", 1)
    if ex.get("emojis"):     # emojis: encima de los subtítulos
        assert vf.endswith("[v]")
        vf = vf[:-3] + "[pre]" + ex["emojis"]
    inputs = ["-i", str(cut.relative_to(job.dir)).replace("\\", "/")]
    graph, voice, beds = vf, f"[0:a]{af}", []
    if music:
        inputs += ["-stream_loop", "-1", "-i", str(music)]
        graph += f";[1:a]volume={float(profile['audio'].get('music_volume', 0.08))}[bgm]"
        beds.append("[bgm]")
    if ex.get("sfx"):        # pista de sonidos ya montada (misma duración que el clip)
        inputs += ["-i", ex["sfx"]]
        graph += f";[{2 if music else 1}:a]aresample=48000,aformat=channel_layouts=stereo[fxa_t]"
        beds.append("[fxa_t]")
    if beds:
        # level=disabled: si no, alimiter vuelve a subir la mezcla y deshace la normalización
        graph += (f";{voice},aformat=sample_rates=48000:channel_layouts=stereo[voice];[voice]{''.join(beds)}"
                  f"amix=inputs={len(beds) + 1}:duration=first:normalize=0,alimiter=limit=0.87:level=disabled:latency=1[a]")
    else:
        graph += f";{voice}[a]"
    fps = profile["output"]["fps"]
    run_ffmpeg([
        *inputs, "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-profile:v", "high", "-level", "4.2",
        "-r", str(fps), "-g", str(fps * 2), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
        "-color_trc", "bt709", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", str(dst),
    ], cwd=job.dir, desc="exportar clip")


# ------------------------------------------------------------------ metadatos para subir
def write_publish_text(spec: dict, profile: dict, path: Path) -> None:
    tags = list(dict.fromkeys(spec.get("hashtags") or profile["publish"].get("hashtags") or []))
    tags = [t if t.startswith("#") else f"#{t}" for t in tags][: int(profile["publish"].get("hashtag_count", 5))]
    title = (spec["title"] or spec["hook"])[:100]
    desc = spec.get("description") or spec["reason"] or ""
    cta = profile["publish"].get("cta", "")
    lines = []
    plats = profile["output"]["platforms"]
    if "youtube_shorts" in plats:
        yt_tags = (["#Shorts"] + [t for t in tags if t.lower() != "#shorts"])[:6]
        lines += ["=== YouTube Shorts ===", f"Título: {title}", "Descripción:", desc, cta, " ".join(yt_tags), ""]
    if "tiktok" in plats:
        caption = f"{spec['hook'] or title} {' '.join(tags)}".strip()
        lines += ["=== TikTok ===", f"Texto: {caption[:150]}", ""]
    if "instagram_reels" in plats:
        lines += ["=== Instagram Reels ===", f"Texto: {desc or title}\n{' '.join(tags)}", ""]
    path.write_text("\n".join(l for l in lines if l is not None) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ orquestación
def render_job(job: Job, profile: dict, selection: dict, only: list[int] | None = None, keep_work: bool = False,
               out_root: Path | None = None, record: bool = True) -> list[dict]:
    """`out_root` y `record=False` los usa el autodiagnóstico para no tocar `output/` ni el cerebro."""
    data = read_json(job.transcript_file)
    sents = read_json(job.dir / "sentences.json") or build_sentences(data["words"])
    specs = resolve_clips(job, selection, profile)
    if only:
        specs = [s for s in specs if s["n"] in only]
    info = job.info
    fps = int(profile["output"]["fps"])
    video_slug = slugify(info.get("title", job.id), 50)
    out_dir = (out_root or OUT) / video_slug
    out_dir.mkdir(parents=True, exist_ok=True)

    fonts_dst = job.dir / "fonts"
    fonts_dst.mkdir(exist_ok=True)   # trabajos antiguos: se copian también las fuentes añadidas después
    for font in FONTS.glob("*.ttf"):
        if not (fonts_dst / font.name).exists():
            shutil.copy2(font, fonts_dst / font.name)

    music = None
    mf = profile["audio"].get("music_file")
    if mf:
        mp = Path(mf) if Path(mf).is_absolute() else ROOT / mf
        music = mp if mp.exists() else None
        if not music:
            log(f"⚠ No encuentro la música {mf}; se exporta sin música.")

    results = []
    for spec in specs:
        n = spec["n"]
        t0 = time.time()
        log(f"\n━━ Clip {n} ({specs.index(spec) + 1}/{len(specs)}) · {fmt_ts(spec['start'])}–{fmt_ts(spec['end'])} ({spec['duration']:.0f}s) · {spec['title'][:60]}")
        if spec["warning"]:
            log(f"   ⚠ {spec['warning']}")
        work = job.dir / "clips" / f"{n:02d}"
        work.mkdir(parents=True, exist_ok=True)
        try:
            clip_words = [w for w in data["words"] if w["s"] >= spec["start"] - 0.02 and w["e"] <= spec["end"] + 0.1]
            segs = plan_segments(clip_words, spec["start"], spec["end"], profile["layout"]["trim_pauses"])
            remap = Remap(segs)
            cut = work / "cut.mp4"
            from .download import fetch_section
            srcfile, off = fetch_section(job, segs[0][0] - 2.5, segs[-1][1] + 2.5)
            src = probe(srcfile)
            full_size = (src["width"], src["height"])
            crop = None
            if profile["layout"].get("crop_bars", True):
                crop = scene.detect_content_rect(srcfile, segs[0][0] - off, segs[-1][1] - off, src["width"], src["height"])
                if crop:
                    log(f"   ▭ barras negras: se recorta el original de {src['width']}x{src['height']} a {crop[0]}x{crop[1]}")
                    src = {**src, "width": crop[0], "height": crop[1]}
            cut_clip(job, segs, cut, fps, srcfile, off, crop)
            cmeta = probe(cut)
            dur = cmeta["duration"]
            log(f"   ✂ corte listo: {dur:.1f}s (pausas quitadas: {spec['end']-spec['start']-remap.total:.1f}s)")

            # --- cámara
            vertical = src["height"] >= src["width"]
            layout = profile["layout"]["mode"]
            cam_name, cam0, cam_info, cam_path = None, (0, 0, 0, 0), {}, []
            stack = None
            motivo = "elegido en el perfil" if layout not in ("auto",) else ""
            track_ratio = None
            if vertical:
                layout = "native"
                motivo = "el video ya es vertical"
            else:
                tracking = profile["layout"]["face_tracking"]
                if layout in ("auto", "stack"):
                    # Streamer con su cámara sobre un juego: se muestran las dos cosas (juego arriba, cámara abajo).
                    cfg = profile["layout"].get("facecam")
                    fc = fcam.from_config(cfg, src["width"], src["height"]) if cfg else fcam.detect_facecam(cut)
                    if fc:
                        lay = profile["layout"]
                        stack = fcam.stack_geometry(fc, src["width"], src["height"], lay["game_share"], lay["game_fit"])
                        layout = "stack"
                        motivo = "cámara del streamer sobre un juego"
                        cam_info = fc.as_dict()
                        log(f"   🎮 {fcam.describe(fc)}: juego arriba y cámara abajo")
                        if stack.get("game_overlaps_cam"):
                            log("   ℹ la cámara cae dentro de la ventana de juego; usa game_fit: full si se repite")
                    elif layout == "stack":
                        log("   ⚠ no encuentro la cámara del streamer: indica su zona con --facecam x,y,w,h; se usa el encuadre automático")
                        layout = "auto"
                        motivo = ""
                if layout != "stack":
                    samples = detect_speaker_path(cut) if tracking else None
                    if samples and samples.multi_ratio >= 0.3 and layout in ("auto", "fill"):
                        # Varias personas a la vez: el movimiento de boca no basta; se pregunta a LR-ASD (audio + labios).
                        from . import asd
                        asd_s = asd.speaker_path(cut)
                        if asd_s is not None and asd_s.asd_coverage >= 0.6:
                            samples, layout = asd_s, "fill"
                            motivo = "varias personas: sigue al hablante (LR-ASD)"
                        elif layout == "auto":
                            layout = "fit_blur"
                            motivo = "varias personas y sin hablante claro: escena completa"
                            log("   ℹ varias personas y sin hablante claro: se muestra la escena completa "
                                "(para forzar el recorte usa layout.mode: fill)")
                        elif asd_s is not None:
                            samples = asd_s   # fill forzado: mejor esfuerzo con lo que haya
                    if layout == "auto":
                        layout = "fill" if (samples and samples.face_ratio >= 0.5) else ("fit_blur" if tracking else "fill")
                        if not motivo:
                            motivo = ("una persona a cámara" if layout == "fill" and tracking else
                                      "sin caras claras (pantalla, diapositivas, dibujos…): escena completa" if tracking else
                                      "seguimiento de caras desactivado")
                    track_ratio = samples.face_ratio if samples else None
                    if layout == "fill":
                        from .reframe import Samples
                        samples = samples or Samples()
                        starts = [remap(s["s"]) for s in sents if spec["start"] <= s["s"] <= spec["end"]]
                        beats = zoom_beats(starts, dur, profile["layout"]["zoom"])
                        frames, cam_info = build_camera(samples, src["width"], src["height"], dur, fps,
                                                        profile["layout"]["zoom"], beats)
                        write_sendcmd(frames, fps, work / "cam.txt")
                        cam_name = f"clips/{n:02d}/cam.txt"
                        cam0, cam_path = frames[0], frames
                    elif samples is not None:
                        cam_info = {"face_ratio": round(samples.face_ratio, 2), "multi": round(samples.multi_ratio, 2)}
            log(f"   🎥 encuadre: {layout} {cam_info}")

            # --- subtítulos
            rel_words = [{"w": w["w"], "s": remap(w["s"]), "e": remap(w["e"])} for w in clip_words]
            hook = spec["hook"] or spec["title"]
            cap_y = fcam.caption_base_y(profile["captions"].get("position", "lower"), stack["G"]) if stack else None
            var = profile.get("variety") or {}
            style = styles.pick_style(job.id, n, var.get("seed")) if var.get("enabled") else None
            emph = list(spec["emphasis"])
            picks, moments, marks = [], [], []
            if style:
                log(f"   🎨 {styles.describe(style)}")
                if var.get("emojis"):
                    picks = emoji.pick(rel_words, dur, spec["emojis"])
                moments = key_moments(rel_words, dur, emph, [p["t"] for p in picks])
            ass = build_ass(rel_words, dur, profile, hook=hook, emphasis=emph,
                            preset_override=spec["caption_preset"], base_y=cap_y, style=style)
            (work / "clip.ass").write_text(ass, encoding="utf-8")

            extras: dict = {}
            if style:
                rel = f"clips/{n:02d}"
                color = styles.PALETTES[style["palette"]][1]
                if var.get("highlight"):
                    manual = highlight.manual_boxes(spec["highlights"], spec["start"], spec["end"], remap, full_size, crop)
                    cw, ch = cmeta["width"], cmeta["height"]
                    marks = highlight.safe_find(cut, rel_words, cw, ch, dur, manual, moments)

                    def on_screen(t):   # qué parte del video original sale en pantalla en cada instante
                        if layout == "fill" and cam_path:
                            return [cam_path[min(int(t * fps), len(cam_path) - 1)]]
                        if layout == "stack" and stack["fit"] != "full":
                            return [(r[2], r[3], r[0], r[1]) for r in (stack["game"], stack["cam"])]
                        return [(0, 0, cw, ch)]
                    marks = highlight.visible(marks, on_screen)
                    if marks:
                        extras["marks"] = highlight.build_filter(marks, style["marker"], color, cw, ch, work, rel)
                        log(f"   ◎ resaltado ({style['marker']}): {highlight.describe(marks)}")
                if var.get("effects"):
                    extras["fx"] = effects.video_chain(style, moments)
                cap_base = cap_y if cap_y is not None else BASE_Y.get(profile["captions"].get("position", "lower"), 1490)
                # abajo de los subtítulos (la boca queda encima); si no hay sitio o es el diseño apilado, por encima
                below = stack is None and profile["captions"].get("position", "lower") == "lower"
                emoji_y = cap_base + 18 if below else max(380, cap_base - 400)
                extras["emojis"] = emoji.overlay_chain(picks, job.dir, emoji_y, style["emoji_move"])

            # --- sonidos cortos (también sin variedad de estilos: son una opción aparte)
            sounds = []
            if var.get("sfx"):
                asked = sfx.manual_events(spec["sfx"], spec["start"], spec["end"], remap, rel_words)
                sounds = sfx.plan(rel_words, dur, asked, marks, picks, emph, f"{job.id}:{var.get('seed') or 0}:{n}")
                if sounds:
                    sfx.mix(sounds, dur, work / "sfx.wav", float(var.get("sfx_volume", 1.0)))
                    extras["sfx"] = f"clips/{n:02d}/sfx.wav"
                    log(f"   🔊 {sfx.describe(sounds)}")

            # --- audio + export
            target = float(profile["audio"]["loudness_lufs"])
            m = measure_loudness(cut, target, bool(profile["audio"]["denoise"]))
            af = audio_filter(m, target, bool(profile["audio"]["denoise"]))
            fname = f"{n:02d}-{slugify(spec['title'] or spec['hook'] or 'clip', 40)}"
            dst = out_dir / f"{fname}.mp4"
            final_encode(job, cut, work, f"clips/{n:02d}/clip.ass", cam_name, layout, cam0, af, profile, dst, music, stack, extras)

            # --- revisión automática del clip terminado (y vuelta a un encuadre seguro si el recorte perdió la cara)
            cap_base = cap_y if cap_y is not None else BASE_Y.get(profile["captions"].get("position", "lower"), 1490)
            band_top = (cap_base - qa.CAPTION_BAND_H) if profile["captions"].get("enabled", True) else None
            sheet = work / "contacto.jpg"
            review = _review(dst, dur, target, sheet, band_top, layout in ("fill", "native"))
            seen = (review or {}).get("metricas", {}).get("caras_visibles")
            if (layout == "fill" and profile["layout"]["mode"] == "auto" and profile["layout"].get("safe_fallback", True)
                    and seen is not None and seen < 0.35 and (track_ratio or 0) >= 0.5):
                why = f"el recorte perdió la cara (se ve en {seen:.0%} de las muestras): se muestra la escena completa"
                log(f"   🔁 {why}")
                layout, cam_name, motivo = "fit_blur", None, why
                final_encode(job, cut, work, f"clips/{n:02d}/clip.ass", None, layout, cam0, af, profile, dst, music, stack, extras)
                review = _review(dst, dur, target, sheet, band_top, False)
                if review:
                    review["avisos"].insert(0, "encuadre cambiado a escena completa: " + why)
                    review["estado"] = "aviso"
            if review:
                if review.get("hoja"):
                    review["hoja"] = str(Path(review["hoja"]).relative_to(ROOT)).replace("\\", "/")
                log("   ✓ revisión: sin avisos" if not review["avisos"] else "   ⚠ revisión: " + " · ".join(review["avisos"]))

            cover = out_dir / f"{fname}.jpg"
            run_ffmpeg(["-ss", f"{min(1.0, dur / 3):.2f}", "-i", str(dst), "-frames:v", "1", "-q:v", "2", str(cover)],
                       desc="portada")
            write_publish_text(spec, profile, out_dir / f"{fname}.txt")
            if not keep_work:
                cut.unlink(missing_ok=True)

            meta = probe(dst)
            res = {**spec, "file": str(dst.relative_to(ROOT)).replace("\\", "/"), "cover": str(cover.relative_to(ROOT)).replace("\\", "/"),
                   "final_duration": round(meta["duration"], 1), "size": f"{meta['width']}x{meta['height']}",
                   "layout": layout, "encuadre_motivo": motivo, "recorte_barras": list(crop) if crop else None,
                   "revision": review, "estilo": style, "emojis_puestos": len(picks), "resaltados": [m["kind"] for m in marks], "sonidos": sounds, "ok": True, "seconds": round(time.time() - t0)}
            log(f"   ✓ {dst.name} · {meta['width']}x{meta['height']} · {meta['duration']:.1f}s · {res['seconds']}s de render")
        except Exception as exc:  # un clip fallido no tumba el resto
            log(f"   ✗ Clip {n} falló: {exc}")
            traceback.print_exc()
            res = {**spec, "ok": False, "error": str(exc)}
        results.append(res)

    # fusionar con lo ya renderizado antes (p. ej. al repetir solo el clip 3)
    prev = (read_json(out_dir / "manifest.json", {}) or {}).get("clips", [])
    merged = {r["n"]: r for r in prev if r.get("ok")}
    merged.update({r["n"]: r for r in results if r.get("ok")})
    allr = [merged[k] for k in sorted(merged)]
    ok = [r for r in results if r.get("ok")]
    write_json(out_dir / "manifest.json", {"video": info.get("title"), "source": info.get("webpage_url"),
                                           "profile": profile["_name"], "clips": allr})
    _write_summary(out_dir, info, profile, allr)
    if ok and record:
        brain.record(job, profile, allr)
    flagged = [r["n"] for r in ok if (r.get("revision") or {}).get("avisos")]
    log(f"\n✓ {len(ok)}/{len(results)} clips renderizados en {out_dir}")
    if flagged:
        log(f"⚠ Revisa los clips {', '.join(str(n) for n in flagged)}: la revisión automática dejó avisos (ver resumen.md y la hoja de contacto de cada uno).")
    return results


def _review(dst: Path, dur: float, target: float, sheet: Path, band_top: int | None, faces: bool) -> dict | None:
    try:
        return qa.check_clip(dst, dur, target, sheet, band_top, faces)
    except Exception as exc:   # la revisión nunca debe tumbar un clip bueno
        log(f"   ⚠ no pude revisar el clip: {exc}")
        return None


def _write_summary(out_dir: Path, info: dict, profile: dict, results: list[dict]) -> None:
    rows = [f"# {info.get('title')}", f"Fuente: {info.get('webpage_url')} · Perfil: {profile['_name']}", ""]
    for r in results:
        if r.get("ok"):
            rev = r.get("revision") or {}
            check = ("sin avisos" if not rev.get("avisos") else "; ".join(rev["avisos"])) if rev else "no se pudo revisar"
            rows.append(f"## {r['n']:02d} · {r['title']} — {r.get('score') or '–'}/100\n- Archivo: `{Path(r['file']).name}` ({r['final_duration']}s, {r['layout']})\n"
                        f"- Gancho: {r['hook']}\n- Por qué: {r['reason']}\n"
                        f"- Encuadre: {r.get('encuadre_motivo') or r['layout']}\n- Revisión automática: {check}\n"
                        + (f"- Estilo: {styles.describe(r['estilo'])}\n" if r.get("estilo") else "")
                        + (f"- Sonidos: {sfx.describe(r['sonidos'])}\n" if r.get("sonidos") else "")
                        + (f"- Hoja de contacto: `{rev['hoja']}`\n" if rev.get("hoja") else ""))
    (out_dir / "resumen.md").write_text("\n".join(rows), encoding="utf-8")
