"""Alimenta el cerebro de Obsidian (Cerebro/) automáticamente con cada video y cada clip procesado.

Cada video y cada clip es una nota con frontmatter y enlaces; así el grafo crece solo y Claude puede consultar
qué se hizo, con qué perfil y cómo rindió, sin releer nada. No pisa lo que el usuario escribe: conserva las
métricas (estado, vistas, likes…) y la sección «## Notas» de las notas existentes.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .styles import describe
from .paths import BRAIN, ROOT
from .util import fmt_ts, note_name, read_json, today

PRESERVE_KEYS = ("estado", "vistas", "likes", "comentarios", "retencion", "publicado")


def _q(value) -> str:
    return json.dumps(value, ensure_ascii=False)


def _existing(path: Path) -> tuple[dict, str]:
    """(campos a preservar, texto de '## Notas' en adelante) de una nota previa."""
    if not path.exists():
        return {}, ""
    text = path.read_text(encoding="utf-8")
    kept: dict[str, str] = {}
    m = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
    if m:
        for line in m.group(1).splitlines():
            kv = re.match(r"^([\wáéíóúñ]+):\s*(.*)$", line)
            if kv and kv.group(1) in PRESERVE_KEYS:
                kept[kv.group(1)] = kv.group(2)
    notes = ""
    idx = text.find("## Notas")
    if idx != -1:
        notes = text[idx:]
    return kept, notes


def profile_note_name(profile: dict) -> str:
    return f"Perfil {profile['_name']}"


def sync_profile(profile: dict) -> Path:
    """Refleja el perfil de estilo (YAML) como nota legible y enlazable."""
    c, l, o, a = profile["captions"], profile["layout"], profile["overlays"], profile["audio"]
    sel, per, out = profile["selection"], profile["persona"], profile["output"]
    crit = ", ".join(f"{k} {v}" for k, v in sel["criteria"].items())
    body = f"""---
tipo: perfil
estado: activo
resumen: {_q(f"Estilo de clipping de {per.get('name') or profile['_name']}: subtítulos {c['preset']}, encuadre {l['mode']}, zoom {l['zoom']}, clips de {out['clip_length']['min']}-{out['clip_length']['max']} s.")}
creado: {today()}
actualizado: {today()}
archivo: {_q('perfiles/' + profile['_name'] + '.yaml')}
relacionado:
  - "[[Clipping Editing Automation Tool]]"
  - "[[Estado actual]]"
---

# {profile_note_name(profile)}

Fuente de verdad: `perfiles/{profile['_name']}.yaml` (se edita con `/estilo`). Esta nota es un espejo legible.

| Área | Valor |
| --- | --- |
| Persona / canal | {per.get('name') or '—'} · {per.get('channel') or '—'} · nicho: {per.get('niche') or '—'} |
| Plataformas | {', '.join(out['platforms'])} · {out['clips_per_video']} clips por video |
| Duración de clip | {out['clip_length']['min']}–{out['clip_length']['max']} s (objetivo {out['clip_length']['target']} s) |
| Subtítulos | preset `{c['preset']}` · posición {c['position']} · resalte {c['highlight_color']} · animación {c['animation']} |
| Encuadre | {l['mode']} · seguimiento de cara: {l['face_tracking']} · zoom: {l['zoom']} · pausas: {l['trim_pauses']} |
| Overlays | gancho: {o['hook_title']} · barra de progreso: {o['progress_bar']} · handle: {o.get('handle') or '—'} |
| Audio | {a['loudness_lufs']} LUFS · reducción de ruido: {a['denoise']} |
| Criterios de viralidad (1-5) | {crit} |
| Estilo de gancho | {sel['hook_style']} · evitar: {', '.join(sel['avoid']) or '—'} |

Relacionado: [[Qué funciona en mis clips]] · [[Pipeline de clipping]]
"""
    d = BRAIN / "Perfiles"
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{profile_note_name(profile)}.md"
    p.write_text(body, encoding="utf-8")
    return p


def record(job, profile: dict, results: list[dict]) -> None:
    """Crea/actualiza la nota del video y una nota por clip renderizado."""
    info = job.info
    vname = note_name(info.get("title") or job.id)
    pname = profile_note_name(profile)
    if not (BRAIN / "Perfiles" / f"{pname}.md").exists():
        sync_profile(profile)
    ok = [r for r in results if r.get("ok")]
    vdir, cdir = BRAIN / "Videos", BRAIN / "Clips"
    vdir.mkdir(parents=True, exist_ok=True)
    cdir.mkdir(parents=True, exist_ok=True)

    clip_links = []
    for r in ok:
        cname = f"{vname} · Clip {r['n']:02d}"
        clip_links.append((cname, r))
        path = cdir / f"{cname}.md"
        kept, notes = _existing(path)
        resumen_clip = f"{r['title'] or r['hook']} — {r.get('score') or '?'}/100, {r['final_duration']} s"
        text = " ".join(w["w"] for w in (read_json(job.transcript_file) or {}).get("words", [])
                        if r["start"] - 0.02 <= w["s"] and w["e"] <= r["end"] + 0.1)
        fm = [
            "---", "tipo: clip",
            f"estado: {kept.get('estado', 'listo')}",
            f"resumen: {_q(resumen_clip)}",
            f"creado: {today()}", f"actualizado: {today()}",
            f"video: {_q(f'[[{vname}]]')}", f"puntuacion: {r.get('score') if r.get('score') is not None else 'null'}",
            f"inicio: {_q(fmt_ts(r['start']))}", f"duracion: {r['final_duration']}",
            f"gancho: {_q(r['hook'])}", f"archivo: {_q(r['file'])}", f"encuadre: {r['layout']}",
            *[f"{k}: {v}" for k, v in (("fuente", (r.get("estilo") or {}).get("look")),
                                       ("animacion", (r.get("estilo") or {}).get("anim")),
                                       ("color", (r.get("estilo") or {}).get("palette"))) if v],
            f"vistas: {kept.get('vistas', '')}", f"likes: {kept.get('likes', '')}",
            f"retencion: {kept.get('retencion', '')}", f"publicado: {kept.get('publicado', '')}",
            "relacionado:", f"  - {_q(f'[[{vname}]]')}", f"  - {_q(f'[[{pname}]]')}", "---", "",
        ]
        body = [
            f"# {cname}", "", f"> {r['hook']}" if r["hook"] else "", "",
            f"**Por qué se eligió:** {r['reason'] or '—'}", "",
            *([f"**Estilo:** {describe(r['estilo'])}", ""] if r.get("estilo") else []),
            f"**Texto:** {text[:700]}{'…' if len(text) > 700 else ''}", "",
            f"Archivo: `{r['file']}` · Origen: {fmt_ts(r['start'])} del video fuente · Perfil: [[{pname}]]", "",
        ]
        path.write_text("\n".join(fm + body) + ("\n" + notes if notes else "\n## Notas\n(métricas y observaciones tuyas: vistas, retención, qué comentaron…)\n"),
                        encoding="utf-8")

    vpath = vdir / f"{vname}.md"
    kept, notes = _existing(vpath)
    rows = "\n".join(f"- [[{c}]] — {r.get('score') or '?'}/100 · {r['hook'] or r['title']}" for c, r in clip_links)
    dur = info.get("duration") or 0
    resumen_video = f"{info.get('title')} ({fmt_ts(dur, 0)}) — {len(ok)} clips con el perfil {profile['_name']}"
    fm = [
        "---", "tipo: video", "estado: procesado",
        f"resumen: {_q(resumen_video)}",
        f"creado: {today()}", f"actualizado: {today()}",
        f"fuente: {_q(info.get('webpage_url', ''))}", f"canal: {_q(info.get('channel', ''))}",
        f"duracion: {_q(fmt_ts(dur, 0))}", f"id_video: {_q(job.id)}", f"clips: {len(ok)}",
        "relacionado:", f"  - {_q(f'[[{pname}]]')}", "  - \"[[Pipeline de clipping]]\"", "---", "",
    ]
    body = [f"# {info.get('title')}", "", f"Canal: {info.get('channel', '?')} · Perfil: [[{pname}]]", "",
            "## Clips", rows, ""]
    vpath.write_text("\n".join(fm + body) + ("\n" + notes if notes else "\n## Notas\n(lo que aprendiste de este video: qué tramos funcionaron, qué no…)\n"),
                     encoding="utf-8")
    print(f"🧠 Cerebro actualizado: Videos/{vname}.md + {len(ok)} notas en Clips/", flush=True)
