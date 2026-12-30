---
tipo: conocimiento
estado: vigente
resumen: El unzip de Git Bash en Windows descomprime los nombres con acentos mal (aunque el zip es UTF-8 correcto); update.mjs ahora rechaza un zip así antes de tocar nada y se recomienda el extractor de Python.
creado: 2026-12-20
relacionado:
  - "[[D-0010 Actualización por zip con manifiesto de hashes]]"
  - "[[D-0009 Distribución por zip con instalador en un paso]]"
---

# El unzip de Git Bash en Windows daña los acentos de los nombres

**Síntoma:** al actualizar una instalación antigua, `update.mjs` planeaba copiar `Cerebro/Conocimiento/…posición.md` y la copia fallaba con `ENOENT` a mitad de la aplicación, dejando la instalación con versiones mezcladas.

**Causa:** el zip es correcto (nombres UTF-8 con el indicador 0x800), pero el `unzip` de Info-ZIP que trae Git Bash en Windows no lo respeta y escribe `posici+¦n`. Comprobado con el mismo zip: `Expand-Archive` (Windows PowerShell 5.1 y PowerShell 7), `tar -xf` y `python -m zipfile -e` extraen bien. Claude Code en Windows ejecuta Bash, así que es un riesgo real.

**Qué se hizo:** `update.mjs` comprueba **antes de escribir** que todos los archivos del manifiesto existen y coinciden con su hash; si no, se detiene sin modificar nada y dice cómo descomprimir. `INSTALL.md` recomienda `python -m zipfile -e` con el Python de la instalación y avisa del `unzip` de Git Bash.

**Lección general:** un instalador que copia por lotes debe validar todo el origen antes de escribir el primer archivo.
