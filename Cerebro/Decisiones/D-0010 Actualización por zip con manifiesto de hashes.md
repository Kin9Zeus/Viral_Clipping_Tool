---
tipo: decision
estado: aceptada
resumen: Quien instaló con el zip se actualiza con el zip nuevo; update.mjs reemplaza lo del producto y respeta lo personal usando un MANIFEST.json con el hash de cada archivo.
creado: 2026-12-20
actualizado: 2026-12-20
relacionado:
  - "[[D-0009 Distribución por zip con instalador en un paso]]"
  - "[[Clipping Editing Automation Tool]]"
---

# D-0010 · Actualización por zip con manifiesto de hashes

## Contexto
Tras instalar con el zip, la carpeta no es un repositorio y las personas no necesitan git ni cuenta de GitHub. Descomprimir el zip nuevo encima pisaría `Cerebro/` y cualquier skill que hubieran tocado.

## Decisión
- `make-zip` añade al zip `MANIFEST.json` (versión = commit y fecha, y SHA-256 de cada archivo) y `NOVEDADES.md` (últimos commits).
- `scripts/update.mjs` **se ejecuta desde el zip nuevo descomprimido aparte** y recibe `--target <instalación>`: así funciona también con instalaciones antiguas que aún no lo tienen. Pasos para el asistente en `INSTALL.md` («Actualizar»); mensaje para la persona en `INSTRUCCIONES.txt`.
- Política por ruta: código (`engine/`, `scripts/`, `assets/`, instaladores, documentos) se sobrescribe y `engine/` y `scripts/` se espejan; skills, hooks y notas del cerebro (`.claude/`, `Cerebro/`) se actualizan solo si no los cambió la persona (hash local = hash del manifiesto instalado); si los cambió, se conserva lo suyo y la versión nueva queda en `.actualizaciones/<fecha>/nuevas-versiones/`. `Estado actual` y `.obsidian/` solo se añaden si faltan. **Nunca** se tocan `perfiles/`, `workspace/`, `output/`, `.venv/` ni `Cerebro/{Bandeja,Sesiones,Videos,Clips,Perfiles,Adjuntos}`.
- Sin `MANIFEST.json` (instalación anterior a esta decisión) las skills se reemplazan guardando la copia anterior y las notas distintas se conservan.
- Reinstala dependencias solo si cambian `engine/requirements.txt` o `scripts/setup.mjs`; siempre termina con `doctor`, que ahora muestra la versión instalada. Se niega a actuar sobre un repositorio git o una carpeta que no sea una instalación.

## Alternativas descartadas
- **Descomprimir encima:** pisa notas, skills y ajustes de la persona.
- **`git pull` en la instalación:** exige git; sigue siendo el camino de quien desarrolla.
- **GitHub Releases con descarga automática:** solo sirve si el repo o los releases son accesibles para todos; se puede añadir encima de este mecanismo sin cambiarlo.

## Consecuencias
- Cada publicación exige regenerar el zip (`node scripts/make-zip.mjs`); el número de versión es el commit.
- `scripts/test-update.mjs` (carpetas sintéticas) y el CI protegen la política; si cambias qué es «personal», actualiza `policy()` y la prueba.
- Una edición de la persona a un archivo gestionado impide recibir sus cambios hasta que la reconcilie con la copia de `nuevas-versiones`.
- Un zip mal descomprimido se rechaza antes de tocar nada ([[El unzip de Git Bash en Windows daña los acentos de los nombres]]).
- El CI en macOS encontró un fallo real: `/var` es un enlace a `/private/var` y la comprobación «origen = destino» comparaba rutas sin resolver; ahora usa `realpath`.
