---
tipo: funcionalidad
estado: hecha
resumen: Descarga de YouTube (≤1080p) o adopción de un archivo local, reutilizable.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[yt-dlp necesita Node y expone el heatmap]]"
---

# Funcionalidad Descarga de video

`engine/clipper/download.py`. Guarda `source.mp4` e `info.json` recortado (título, capítulos, heatmap). Reanuda si ya existe. Probado con un video de YouTube.
