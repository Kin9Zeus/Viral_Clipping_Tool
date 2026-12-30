---
tipo: decision
estado: aceptada
resumen: Cada persona tiene un YAML en perfiles/ creado en su primera sesión con la skill estilo; un hook avisa si no hay perfil activo.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Clipping Editing Automation Tool]]"
  - "[[D-0002 Automatizar el cerebro con hooks de Claude Code]]"
---

# D-0006 · Perfiles de estilo por persona y onboarding con estilo

## Contexto
El requisito: cada persona que abra su primera sesión responde preguntas de estilo (subtítulos, edición, animaciones…) y todo clip posterior lo respeta.

## Decisión
- `perfiles/<nombre>.yaml` (+ `perfiles/.activo`) con secciones: persona, salida, selección, subtítulos, encuadre, overlays, audio, transcripción, descarga, publicación. Valores por defecto en `engine/clipper/config.py`.
- El hook `start` detecta que no hay perfil y ordena a Claude invocar `estilo` **antes de cualquier otra cosa**.
- `estilo` enseña una hoja de muestra con los 6 estilos de subtítulo (`preview-styles`) y pregunta por rondas con opciones (máx. 4 por pregunta).
- Cada perfil tiene una nota espejo en `Cerebro/Perfiles/`.
- Los perfiles personales **no se versionan** (están en `.gitignore`).

## Alternativas descartadas
- **Un único `config.yaml`:** no sirve cuando hay varias personas o canales.
- **Cuestionario en un script interactivo:** peor experiencia que hacerlo dentro de Claude Code con vista previa.

## Consecuencias
- Cambiar de canal: `node scripts/clipper.mjs profile use <nombre>`.
- Retocar un detalle: `/estilo` o editar el YAML.
