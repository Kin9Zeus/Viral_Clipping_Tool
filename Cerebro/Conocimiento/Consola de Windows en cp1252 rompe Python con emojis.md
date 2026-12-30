---
tipo: conocimiento
estado: vigente
resumen: Python en Windows imprime en cp1252 y falla con títulos con emoji/tildes; el lanzador fuerza UTF-8.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Clipping Editing Automation Tool]]"
---

# Consola de Windows en cp1252 rompe Python con emojis

**Síntoma:** `UnicodeEncodeError: 'charmap' codec can't encode characters` al imprimir títulos de YouTube.
**Solución:** `scripts/clipper.mjs` define `PYTHONUTF8=1` y `PYTHONIOENCODING=utf-8`; `setup_console()` reconfigura stdout/stderr. Si se lanza Python a mano: `PYTHONUTF8=1`.
