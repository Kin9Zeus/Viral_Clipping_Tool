---
tipo: conocimiento
estado: vigente
resumen: Para el filtro ass de ffmpeg en Windows: ejecutar con cwd en la carpeta del job y pasar rutas relativas (sin «K:») y fontsdir relativo con TTF estáticas.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0004 Un solo motor de render con FFmpeg y libass]]"
---

# libass en Windows y rutas con espacios o unidad

**Trampa:** una ruta como `K:/Proyectos Devleck/...` dentro de `ass=`/`subtitles=` choca con el `:` de las opciones del filtro y con los espacios.
**Solución aplicada:** `final_encode` lanza ffmpeg con `cwd=workspace/<job>` y usa `ass=clips/01/clip.ass:fontsdir=fonts` (las fuentes se copian a `workspace/<job>/fonts`).
**Fuentes:** solo TTF estáticas (Anton, Archivo Black, Bangers, Bebas Neue, Lilita One, Poppins ExtraBold, todas OFL de google/fonts). Montserrat en google/fonts es variable y libass no elige bien su peso.
**Verificado:** resultado visual correcto con los 6 presets (`preview-styles`).
