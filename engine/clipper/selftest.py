"""Autodiagnóstico: renderiza videos sintéticos (sin red, sin cuenta y sin tocar `output/` ni el cerebro) y comprueba
el resultado. Sirve para tres cosas: que el CI detecte regresiones, que cualquier persona compruebe que su instalación
renderiza bien (`node scripts/clipper.mjs selftest`) y que cada fallo nuevo del mundo real se convierta en un caso fijo.

Lo que NO cubre, a propósito: la detección de caras reales (no se pueden sintetizar caras). Esa parte se vigila con la
revisión automática de cada clip (`qa.py`) y con la hoja de contacto que deja cada render.
"""
from __future__ import annotations

import json
import shutil
import tempfile
import time
import wave
from pathlib import Path

import numpy as np

from . import effects, facecam, emoji, highlight, qa, scene, sfx, styles
from .captions import build_ass
from .config import DEFAULTS
from .download import Job
from .paths import FONTS, YUNET
from .render import final_encode, render_job
from .util import log, probe, run_ffmpeg, write_json

SECONDS = 8
SENTENCES = [
    "Esto es una prueba del motor de clips.",
    "Comprobamos que el encuadre sea correcto.",
    "Y que los subtítulos se vean bien.",
]


def _source(dst: Path, content: tuple[int, int], canvas: tuple[int, int], offset: tuple[int, int]) -> None:
    """Video sintético: patrón de prueba de `content` centrado en un lienzo negro de `canvas`, con un tono de audio."""
    cw, ch = content
    W, H = canvas
    x, y = offset
    run_ffmpeg(["-f", "lavfi", "-i", f"testsrc2=size={cw}x{ch}:rate=24:duration={SECONDS}",
                "-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=44100:duration={SECONDS}",
                "-vf", f"pad={W}:{H}:{x}:{y}:black,format=yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20",
                "-c:a", "aac", "-shortest", str(dst)], desc="video sintético")


def _prepare_job(job: Job, make_source) -> None:
    for sub in ("clips", "out", "sentences.json"):
        p = job.dir / sub
        shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    job.dir.mkdir(parents=True, exist_ok=True)
    make_source(job.source)
    words, t = [], 0.5
    for sent in SENTENCES:
        toks = sent.split()
        for j, w in enumerate(toks):
            words.append({"w": w, "s": round(t, 2), "e": round(t + 0.36, 2)})
            t += 0.4
        t += 0.2
    write_json(job.transcript_file, {"words": words, "duration": float(SECONDS), "language": "es"})
    write_json(job.info_file, {"title": "Autodiagnóstico", "duration": float(SECONDS), "webpage_url": ""})


def _profile() -> dict:
    prof = json.loads(json.dumps(DEFAULTS))
    prof["_name"] = "selftest"
    prof["output"]["clip_length"] = {"min": 3, "target": 8, "max": 60}
    prof["layout"]["face_tracking"] = YUNET.exists()
    return prof


def _near(got, want, tol: int = 8) -> bool:
    return got is not None and len(got) == len(want) and all(abs(a - b) <= tol for a, b in zip(got, want))


def _all_styles(job: Job, prof: dict) -> int:
    """Exporta un tramo corto con cada carta de cada baraja (y los cuatro encuadres), emoji y resaltado incluidos."""
    from . import facecam as fcam
    total = max(len(deck) for deck in styles.DECKS.values())
    W, H = 1280, 720
    cut = job.dir / "corto.mp4"
    _source(cut, (W, H), (W, H), (0, 0))
    (job.dir / "fonts").mkdir(exist_ok=True)
    for font in FONTS.glob("*.ttf"):
        shutil.copy2(font, job.dir / "fonts" / font.name)
    words = [{"w": w, "s": round(0.2 + i * 0.35, 2), "e": round(0.5 + i * 0.35, 2)}
             for i, w in enumerate("Mira cuanto dinero internacionalizacion ganamos hoy con fuego".split())]
    track = [(0.5 + k / 6, (500.0 + 20 * k, 250.0, 200.0, 200.0)) for k in range(10)]
    lay = prof["layout"]
    cam = fcam.Facecam(0, 518, 320, 202, 160, 610, 85, "manual")
    stack = fcam.stack_geometry(cam, W, H, lay["game_share"], lay["game_fit"])
    layouts = [("fill", (437, 0, 405, 720)), ("fit_blur", None), ("native", None), ("stack", None)]
    for i in range(total):
        style = styles.pick_style("_selftest", i + 1)
        layout, cam0 = layouts[i % len(layouts)]
        work = job.dir / "estilos" / f"{i:02d}"
        work.mkdir(parents=True, exist_ok=True)
        rel = f"estilos/{i:02d}"
        (job.dir / "s.ass").write_text(build_ass(words, 3.0, prof, hook="Prueba de estilo", emphasis=["dinero"], style=style),
                                       encoding="utf-8")
        (job.dir / "cam.txt").write_text("0.000 crop x 437;\n", encoding="utf-8")
        color = styles.PALETTES[style["palette"]][1]
        picks = emoji.pick(words, 3.0)
        marks = [{"t": 0.5, "end": 2.0, "track": track, "kind": "prueba"}]
        extras = {"marks": highlight.build_filter(marks, style["marker"], color, W, H, work, rel),
                  "fx": effects.video_chain(style, [1.2]),
                  "emojis": emoji.overlay_chain(picks, job.dir, 1500, style["emoji_move"]),
                  "sfx": f"{rel}/sfx.wav"}
        sfx.mix(sfx.plan(words, 3.0, [{"t": 2.0, "sound": "riser"}], marks, picks, ["dinero"], f"prueba{i}"), 3.0, work / "sfx.wav")
        dst = work / "clip.mp4"
        music = job.dir / "musica.wav"
        if not music.exists():
            sfx.mix([{"t": 0.1, "sound": "suspenso", "variant": 0, "gain": 0.3}], 2.0, music)
        final_encode(job, cut, work, "s.ass", "cam.txt", layout, cam0, "anull", prof, dst, music if i % 2 else None, stack, extras)
        if not picks or probe(dst)["height"] != 1920:
            raise RuntimeError(f"estilo {i + 1} ({layout}) sin emojis o con tamaño incorrecto")
    return total


def run() -> int:

    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        print(f"{'✓' if ok else '✗'} {name}{(' — ' + detail) if detail else ''}", flush=True)

    # ---- unidad: lógica pura
    check("barras: sin suficientes muestras no se recorta", scene.decide_crop([(1280, 540, 0, 90)] * 2, 1280, 720) is None)
    check("barras: una escena oscura no recorta de más",
          scene.decide_crop([(1280, 540, 0, 90), (1280, 300, 0, 210), (1280, 540, 0, 90), (1280, 540, 0, 90)], 1280, 720) == (1280, 540, 0, 90))
    check("barras: bandas del 1 % se ignoran", scene.decide_crop([(1280, 712, 0, 4)] * 4, 1280, 720) is None)
    check("barras: medidas pares", all(v % 2 == 0 for v in (scene.decide_crop([(1279, 539, 1, 91)] * 4, 1280, 720) or (0, 0, 0, 0))))
    rep = qa.parse_report("[blackdetect @ 0x1] black_start:0 black_end:2 black_duration:2\n"
                          "[silencedetect @ 0x2] silence_start: 0\n[silencedetect @ 0x2] silence_end: 1.5 | silence_duration: 1.5\n"
                          "[freezedetect @ 0x3] lavfi.freezedetect.freeze_duration: 3\n  Integrated loudness:\n    I:         -14.2 LUFS\n", 8.0)
    rep2 = qa.parse_report("lavfi.freezedetect.freeze_start: 5\n", 8.0)
    check("revisión: un congelado que llega hasta el final se mide", rep2["congelado_max_s"] == 3.0)
    check("revisión: interpreta la salida de ffmpeg",
          rep["negro_s"] == 2 and rep["congelado_max_s"] == 3 and rep["silencios"] == [(0.0, 1.5)] and rep["lufs"] == -14.2)
    from .cli import _ytdlp_age_days
    check("doctor: edad de yt-dlp", _ytdlp_age_days("2020.01.01") > 1000 and _ytdlp_age_days("raro") is None)

    first = [styles.pick_style("video", n) for n in range(1, 11)]
    check("estilos: repetir el render da el mismo estilo", first == [styles.pick_style("video", n) for n in range(1, 11)])
    check("estilos: 10 clips no repiten fuente", len({s["look"] for s in first}) == 10)
    many = [styles.pick_style("video", n) for n in range(1, 25)]
    combos = [(s["palette"], s["marker"], s["hit"]) for s in many[:10]]
    check("estilos: 10 clips no repiten color + marca + énfasis", len(set(combos)) == 10)
    check("estilos: ninguna dimensión repite en clips seguidos (24 clips)",
          all(a[k] != b[k] for a, b in zip(many, many[1:]) for k in styles.DECKS))
    two = [[(100.0, 100, 50, 50), (600.0, 100, 50, 50)], [(610.0, 100, 50, 50), (104.0, 100, 50, 50)], [(620.0, 100, 50, 50)]]
    check("resaltado: la pista no salta de un objeto a otro", [b[0] for _, b in highlight._follow(two)] == [100.0, 104.0])
    boxes = highlight.manual_boxes([{"time": 5, "box": [0.5, 0.5, 0.1, 0.1]}, {"time": "x"}, "mal"], 0, 9, lambda t: t,
                                   (1280, 720), (1280, 540, 0, 90))
    check("resaltado: las zonas a mano siguen el recorte de barras y lo mal escrito se salta",
          len(boxes) == 1 and abs(boxes[0]["box"][1] - 0.5) < 0.01 and abs(boxes[0]["box"][3] - 0.1333) < 0.01)
    check("cámara: sin marco y vista a ratos (alguien en una esquina de un directo) no apila",
          not any(facecam._plausible(0, True, p) for p in (0.35, 0.36, 0.45)))
    check("cámara: con marco, o sin él pero casi siempre en pantalla, sí apila",
          facecam._plausible(0, True, 0.9) and facecam._plausible(1, True, 0.4) and facecam._plausible(2, False, 0.4))
    waves = [sfx.render_sound(n, v) for n in sfx.SOUNDS for v in range(sfx.VARIANTS)]
    check("sonidos: todos se generan sin errores ni saturación",
          all(len(x) > 0 and np.isfinite(x).all() and np.abs(x).max() <= 1.0 and abs(x[0]) < 0.05 and abs(x[-1]) < 0.05 for x in waves),
          f"{len(waves)} variantes")
    said = [{"w": w, "s": i * 0.5, "e": i * 0.5 + 0.4} for i, w in enumerate(("gane mil dolares hoy " * 15).split())]
    ev = sfx.plan(said, 30.0, [], [], [{"t": 9.0}], ["hoy"], "x")
    check("sonidos: separados, sin pasarse de cantidad y sin repetir seguidos",
          0 < len(ev) <= 6 and all(b["t"] - a["t"] >= sfx.MIN_GAP and b["sound"] != a["sound"] for a, b in zip(ev, ev[1:])),
          sfx.describe(ev))
    check("sonidos: los cómicos o dramáticos nunca salen solos",
          not {"scratch", "fallo", "latido", "suspenso"} & {e["sound"] for s in range(40) for e in
                                                           sfx.plan(said, 30.0, [], [], [], ["hoy", "mil"], str(s))})
    asked = sfx.manual_events([{"time": 12, "sound": "scratch"}, {"word": "mil", "sound": "fallo"}, {"word": "nada", "sound": "ding"},
                               {"sound": "no"}, "mal"], 10, 20, lambda t: t - 10, said)
    check("sonidos: lo pedido va a su sitio y lo mal escrito se salta", [(e["sound"], e["t"]) for e in asked] == [("scratch", 2), ("fallo", 0.5)])
    track = Path(tempfile.gettempdir()) / "clipper_selftest_riser.wav"
    sfx.mix([{"t": 2.0, "sound": "riser", "variant": 0, "gain": 0.5}], 3.0, track)
    with wave.open(str(track)) as f:
        x = np.abs(np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(float))
    track.unlink()
    check("sonidos: el redoble de tensión termina en su momento", x[int(2.05 * sfx.SR):].max() == 0 and x[int(1.9 * sfx.SR):int(2.0 * sfx.SR)].max() > 1000)
    check("estilos: dos clips seguidos no comparten animación ni entrada",
          all(a["anim"] != b["anim"] and a["intro"] != b["intro"] for a, b in zip(first, first[1:])))

    # ---- render de videos sintéticos
    job = Job("_selftest")
    prof = _profile()
    selection = {"clips": [{"from": 0, "to": len(SENTENCES) - 1, "title": "Prueba", "hook": "Prueba del motor"}]}
    scenarios = [
        ("barras negras arriba y abajo se quitan", lambda d: _source(d, (1280, 540), (1280, 720), (0, 90)), {},
         lambda r: (_near(r.get("recorte_barras"), (1280, 540, 0, 90)) and r["layout"] == "fit_blur",
                    f"recorte {r.get('recorte_barras')} · encuadre {r['layout']}")),
        ("un video sin barras no se recorta", lambda d: _source(d, (1280, 720), (1280, 720), (0, 0)), {},
         lambda r: (r.get("recorte_barras") is None, f"recorte {r.get('recorte_barras')}")),
        ("un video vertical dentro de un cuadro 16:9 pasa a vertical nativo",
         lambda d: _source(d, (608, 1080), (1920, 1080), (656, 0)), {},
         lambda r: (_near(r.get("recorte_barras"), (608, 1080, 656, 0)) and r["layout"] == "native",
                    f"recorte {r.get('recorte_barras')} · encuadre {r['layout']}")),
        ("juego + cámara indicada a mano (stack)", lambda d: _source(d, (1280, 720), (1280, 720), (0, 0)),
         {"mode": "stack", "facecam": [0.0, 0.72, 0.25, 0.28]},
         lambda r: (r["layout"] == "stack", f"encuadre {r['layout']}")),
    ]
    for name, make, layout_over, assertion in scenarios:
        t0 = time.time()
        try:
            _prepare_job(job, make)
            p = json.loads(json.dumps(prof))
            p["layout"].update(layout_over)
            out = render_job(job, p, selection, out_root=job.dir / "out", record=False)
            r = out[0]
            if not r.get("ok"):
                check(name, False, f"el render falló: {r.get('error')}")
                continue
            good, detail = assertion(r)
            rev = r.get("revision") or {}
            size_ok = r["size"] == "1080x1920"
            clean = not any(k in " ".join(rev.get("avisos", [])) for k in ("negra", "congelada", "silencio", "tamaño"))
            sheet_ok = bool(rev.get("hoja")) and (job.dir.parents[1] / rev["hoja"]).exists() if rev else False
            check(name, good and size_ok and clean and sheet_ok,
                  f"{detail} · {r['size']} · revisión {rev.get('estado')} · {time.time() - t0:.0f}s"
                  + ("" if clean else f" · avisos: {rev.get('avisos')}") + ("" if sheet_ok else " · falta la hoja de contacto"))
        except Exception as exc:
            check(name, False, f"excepción: {exc}")

    try:
        t0 = time.time()
        n = _all_styles(job, prof)
        check("todos los estilos, efectos, emojis y resaltados se exportan", True, f"{n} combinaciones · {time.time() - t0:.0f}s")
    except Exception as exc:
        check("todos los estilos, efectos, emojis y resaltados se exportan", False, f"excepción: {exc}")

    # ---- la revisión detecta un clip malo (negro + silencio al inicio + imagen congelada)
    bad = job.dir / "malo.mp4"
    try:
        run_ffmpeg(["-filter_complex",
                    "color=c=black:s=1080x1920:r=24:d=2[b];testsrc2=s=1080x1920:r=24:d=3[t];color=c=blue:s=1080x1920:r=24:d=3[f];"
                    "[b][t][f]concat=n=3:v=1:a=0[v];anullsrc=r=44100:cl=mono:d=2[s0];sine=f=440:d=6:r=44100[s1];"
                    "[s0][s1]concat=n=2:v=0:a=1[a]", "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "ultrafast",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(bad)], desc="clip defectuoso")
        rv = qa.check_clip(bad, probe(bad)["duration"], -14.0)
        text = " ".join(rv["avisos"])
        check("la revisión detecta negro, imagen congelada y silencio al inicio",
              all(k in text for k in ("negra", "congelada", "silencio")), text or "sin avisos")
    except Exception as exc:
        check("la revisión detecta negro, imagen congelada y silencio al inicio", False, f"excepción: {exc}")

    failed = [n for n, ok, _ in results if not ok]
    print("\n" + ("✓ Autodiagnóstico correcto" if not failed else f"✗ Fallaron {len(failed)}: " + "; ".join(failed)))
    print("ℹ No cubre la detección de caras reales: se revisa en cada clip (hoja de contacto en workspace/<job>/clips/NN/).")
    if not failed:
        shutil.rmtree(job.dir, ignore_errors=True)
    else:
        log(f"Se conservan los archivos de la prueba en {job.dir}")
    return 0 if not failed else 1
