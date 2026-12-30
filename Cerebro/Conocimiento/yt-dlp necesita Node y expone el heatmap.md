---
tipo: conocimiento
estado: vigente
resumen: YouTube exige un runtime JS a yt-dlp (se usa node) y el JSON de info trae el heatmap de «más reproducido» y los capítulos.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[D-0003 Claude hace el juicio de viralidad y el script solo preselecciona]]"
---

# yt-dlp necesita Node y expone el heatmap

**Verificado (2026-12-17, yt-dlp 2026.12.12):**
- Con `yt-dlp[default]` (incluye `yt-dlp-ejs`) y `js_runtimes={'node': {}}` la extracción de YouTube funciona.
- `extract_info` devuelve `heatmap` (lista `{start_time, end_time, value}` normalizada 0-1) y `chapters`. No todos los videos lo traen (los muy recientes o con pocas vistas no).
- Si el video requiere sesión, la opción `download.cookies_from_browser` del perfil (p. ej. `chrome`) pasa las cookies.
- Con `quiet` hay que poner también `noprogress`, o el registro se llena de líneas de progreso.
