---
tipo: funcionalidad
estado: hecha
resumen: Doce fuentes, ocho paletas, animaciones, ganchos, efectos, emojis sincronizados y marcas con seguimiento que cambian solos entre clips.
creado: 2026-12-22
actualizado: 2026-12-22
relacionado:
  - "[[D-0012 Estilo distinto y repetible en cada clip]]"
  - "[[Funcionalidad Subtítulos animados]]"
  - "[[Pipeline de clipping]]"
---

# Funcionalidad Estilos variados, emojis y resaltados

- **Código:** `engine/clipper/styles.py` (barajas), `effects.py`, `emoji.py`, `highlight.py`, integración en `captions.py` y `render.py`.
- **Recursos:** `assets/fonts/`, `assets/emoji/` (Noto), `assets/models/yolox_nano.onnx` (lo descarga y verifica `setup.mjs`).
- **Opcional en `selection.json`:** `emojis` y `highlights` (segundo del video fuente y zona en fracciones 0–1).
- **Trampas resueltas:** barajas del mismo tamaño iban a la par (clip 9 = clip 1); las marcas se duplicaban en el fondo difuminado; fuera del recorte vertical se descartan.
- **Pruebas:** `clipper selftest` exporta todas las cartas en los cuatro encuadres.
- **Pendiente:** verlo en un stream de juego real y comparar retención por estilo.
