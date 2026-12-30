---
tipo: guia
estado: vigente
resumen: Etapas del flujo URL → clips (archivos intermedios, formato de selection.json, opciones y problemas conocidos).
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Clipping Editing Automation Tool]]"
  - "[[D-0003 Claude hace el juicio de viralidad y el script solo preselecciona]]"
---

# Pipeline de clipping

Cada etapa es reanudable: si el archivo ya existe se reutiliza.

| # | Etapa | Comando | Salida en `workspace/<job>/` |
| --- | --- | --- | --- |
| 1 | Descarga **solo del audio** (yt-dlp, ~32 MB por 16 min) | `fetch` | `audio.wav`, `info.json` (título, capítulos, heatmap). El video no se baja aquí |
| 2 | Transcripción con palabras | `fetch` | `transcript.json` |
| 3 | Frases + candidatos | `fetch` | `sentences.json`, `candidates.md`, `candidates.json`, `transcript.md` |
| 4 | **Selección (Claude)** | skill `clip` | `selection.json` |
| 5 | Render por clip | `render` | `clips/NN/…` y **`output/<video>/NN-título.mp4`** |

## Dentro del render (por clip)
0. Si el trabajo viene de una URL, se descarga **solo el tramo de video del clip** (`workspace/<job>/sections/`, ≤1080p) con yt-dlp; si es un archivo local o ya hay `source.mp4`, se usa ese. *Estado: la descarga por tramos funcionó con ffmpeg a ≈2× tiempo real en un panel, pero no se pudo reverificar de punta a punta por el bloqueo de YouTube de [[YouTube pide iniciar sesión en algunos videos (verificación de bot)]]; con `-rw_timeout` para no colgarse.*
1. Ajuste de límites a frases + colchón (0,12 s antes, 0,35 s después).
2. Corte con pausas comprimidas según el perfil (`trim_pauses`).
3. Detección de caras a 5 fps → hablante activo → cámara virtual por fotograma (`sendcmd` + `crop`).
4. Subtítulos ASS (palabra activa, pop), gancho arriba, barra de progreso, handle.
5. Audio: `loudnorm` en dos pasadas a −14 LUFS (configurable).
6. Export H.264 High + AAC, 1080×1920, 30 fps, `+faststart`; portada JPG; `.txt` de publicación; `resumen.md`; `manifest.json`.
7. Notas en `Cerebro/Videos/` y `Cerebro/Clips/`.

## Formato de `selection.json`
```json
{"clips": [{
  "from": 83, "to": 89,
  "title": "…", "hook": "≤7 palabras en pantalla", "score": 91,
  "reason": "por qué funciona", "description": "…",
  "hashtags": ["#a", "#b"], "emphasis": ["palabra", "clave"],
  "caption_preset": null
}]}
```
`from`/`to` son números de frase (`s83`…) del archivo de candidatos; alternativa: `start`/`end` en segundos (se ajustan a frase).

## Videos largos
`fetch` activa solo `--heat` automáticamente en videos de más de 40 min (`--full` lo desactiva; `--heat N` lo fuerza). Transcribe solo N tramos de ~5 min (por defecto 6) alrededor de los picos del heatmap «más reproducido» en vez de todo el video: un directo de 3 h pasa de ≈30 min de Whisper en CPU a ≈5 min. Los candidatos salen solo de esos tramos. Si el video no trae heatmap, transcribe entero. Verificado con el video de prueba (timestamps globales correctos).

## Opciones útiles
`render --clips 2,3` (solo esos) · `--preset karaoke` (forzar estilo) · `--profile otro` · `--auto N` (sin Claude) · `--keep-work`.

## Problemas conocidos
Por tema: [[Directos IRL con varios idiomas y personas]], [[YouTube pide iniciar sesión en algunos videos (verificación de bot)]], [[yt-dlp necesita Node y expone el heatmap]], [[faster-whisper con PyAV nuevo falla con rutas de archivo]], [[libass en Windows y rutas con espacios o unidad]].
