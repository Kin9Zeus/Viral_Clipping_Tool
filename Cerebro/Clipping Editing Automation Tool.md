---
tipo: proyecto
estado: vigente
resumen: Herramienta que convierte un link de YouTube en clips 9:16 virales listos para Shorts y TikTok; Claude elige los momentos, el motor local corta, encuadra y subtitula.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[Estado actual]]"
  - "[[Inicio]]"
---

# Clipping Editing Automation Tool

## Qué hace
Le pasas un link de YouTube (video largo o corto) o un archivo local. Claude Code y el motor local:
1. descargan y transcriben con marcas por palabra,
2. preseleccionan ventanas prometedoras (heatmap «más reproducido», energía de audio, gancho, ritmo),
3. **Claude lee y elige los momentos más virales** con tus criterios,
4. cortan, reencuadran a 9:16 siguiendo al hablante, subtitulan con animación y normalizan el audio,
5. entregan MP4 1080×1920 + portada + texto de título/descripción/hashtags, y anotan todo en este cerebro.

Cada persona define su estilo una sola vez en la primera sesión (`/estilo`, ver [[D-0006 Perfiles de estilo por persona y onboarding con estilo]]).

## Piezas
| Etapa | Herramienta | Nota |
| --- | --- | --- |
| Descarga | yt-dlp + runtime Node | [[yt-dlp necesita Node y expone el heatmap]] |
| Transcripción | faster-whisper (local) | [[D-0005 Transcripción local con faster-whisper en CPU]] |
| Selección | Claude (en la sesión) | [[D-0003 Claude hace el juicio de viralidad y el script solo preselecciona]] |
| Reencuadre | OpenCV YuNet + cámara virtual | [[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]] |
| Render | FFmpeg + libass | [[D-0004 Un solo motor de render con FFmpeg y libass]] |
| Memoria | Obsidian + hooks | [[D-0001 Obsidian como cerebro del proyecto]] |

## Instalación y distribución
Ver [[D-0013 Repositorio público sin modelos ni bitácora versionados]], [[D-0009 Distribución por zip con instalador en un paso]] y [[Portabilidad a macOS y Linux qué se revisó y qué no se probó]].

## Comandos
```bash
node scripts/setup.mjs                         # instalación única
node scripts/clipper.mjs doctor                # diagnóstico
node scripts/clipper.mjs fetch <url|archivo>   # descarga + transcribe + candidatos
node scripts/clipper.mjs render <job>          # render de workspace/<job>/selection.json
node scripts/clipper.mjs render <job> --auto 3 # sin Claude: 3 mejores ventanas heurísticas
node scripts/clipper.mjs preview-styles        # hoja con los 6 estilos de subtítulo
node scripts/clipper.mjs profile list|show|use|save
node scripts/clipper.mjs status
```
En Claude Code: `/clip <url>`, `/estilo`, `/clip-aprender`, `/cerebro-salud`.

## Carpetas
`engine/` motor Python · `scripts/` lanzador y setup · `assets/` fuentes OFL y modelo de caras · `perfiles/` estilos por persona · `workspace/` intermedios (borrables) · `output/` clips finales · `Cerebro/` este vault · `.claude/` skills, reglas y hooks.

## Entorno donde se desarrolló
Windows 11, 8 hilos de CPU, GTX 1650 con driver 496 → todo en CPU: [[Driver NVIDIA antiguo sin CUDA 12 ni NVENC]]. Medidas reales: [[Medidas de rendimiento con el video de prueba]].

Estado de cada pieza: [[Funcionalidades.base]].

## Funcionalidades (estado en [[Funcionalidades.base]])
[[Funcionalidad Descarga de video]] · [[Funcionalidad Transcripción con palabras]] · [[Funcionalidad Detección de momentos virales]] · [[Funcionalidad Reencuadre 9x16 con seguimiento]] · [[Funcionalidad Subtítulos animados]] · [[Funcionalidad Onboarding de estilo]] · [[Funcionalidad Exportación y metadatos]] · [[Funcionalidad Aprendizaje por métricas]] · [[Funcionalidad Publicación automática]] · [[Funcionalidad Música y efectos de sonido]] · [[Funcionalidad Aceleración por GPU]]

## Referencias
[[obsidian-skills (repositorio)]] · [[yt-dlp]] · [[faster-whisper]]
