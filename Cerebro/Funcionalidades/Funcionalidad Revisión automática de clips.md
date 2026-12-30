---
tipo: funcionalidad
estado: hecha
resumen: Revisión de cada clip terminado (negro, congelado, silencio, LUFS, cara visible o tapada), hoja de contacto, recorte de barras negras y autodiagnóstico con videos sintéticos.
creado: 2026-12-20
actualizado: 2026-12-20
relacionado:
  - "[[D-0011 Revisar cada clip y volver a un encuadre seguro]]"
  - "[[Funcionalidad Reencuadre 9x16 con seguimiento]]"
  - "[[Pipeline de clipping]]"
---

# Funcionalidad Revisión automática de clips

- **Código:** `engine/clipper/qa.py` (revisión y hoja de contacto), `scene.py` (barras negras), `selftest.py` (autodiagnóstico), integración en `render.py`.
- **Dónde se ve:** `output/<video>/resumen.md` («Encuadre» y «Revisión automática» por clip), `manifest.json` (`revision`, `encuadre_motivo`, `recorte_barras`) y `workspace/<job>/clips/NN/contacto.jpg`.
- **Umbrales:** más de 1 s de negro, imagen congelada >2,5 s seguidos, silencio ≥0,7 s al inicio o >40 % del clip, ±2 LUFS del objetivo, subtítulos sobre la cara en ≥30 % de las muestras.
- **Comandos:** `node scripts/clipper.mjs selftest` (≈1 min, sin red) y `update-ytdlp` (`doctor` avisa si yt-dlp tiene más de 75 días).
- **Pendiente:** subtítulos quemados en el original, pantalla compartida, dos cámaras, videos de horas ([[Casos de video que pueden romper el encuadre]]).
