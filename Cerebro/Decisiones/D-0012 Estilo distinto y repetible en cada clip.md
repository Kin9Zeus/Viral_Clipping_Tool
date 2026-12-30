---
tipo: decision
estado: aceptada
resumen: Cada clip sale con fuente, colores, animación, efectos y emojis distintos, elegidos por barajas repetibles por video; activado por defecto y el resaltado solo marca lo que tiene sentido.
creado: 2026-12-22
actualizado: 2026-12-22
relacionado:
  - "[[Funcionalidad Estilos variados, emojis y resaltados]]"
  - "[[D-0004 Un solo motor de render con FFmpeg y libass]]"
---

# D-0012 · Estilo distinto y repetible en cada clip

## Contexto
La persona pidió efectos, animaciones, resaltado con seguimiento, fuentes y emojis que cambien solos entre los clips de un mismo video, sin tener que especificarlos.

## Decisión
- **Barajas, no azar suelto:** cada dimensión (fuente, colores, animación, gancho, barra, color, entrada, énfasis, marca, emoji) se baraja con `job + seed`; el clip n toma la carta n y cada vuelta se vuelve a barajar. Repetir `--clips 3` devuelve el mismo estilo.
- **Activado por defecto** (`variety.enabled`), también sobre perfiles ya creados: manda sobre `captions.preset` y sus colores. `--preset`, `--no-variety` o `variety.enabled: false` lo quitan. La posición de los subtítulos no cambia.
- **Emojis como imágenes superpuestas** (libass no pinta emojis en color) y **sonidos sintetizados** con numpy, sin audio de terceros ([[Funcionalidad Música y efectos de sonido]]); son independientes de la variedad.
- **Resaltar solo con motivo:** zona indicada por Claude en `selection.json`, objeto mencionado y detectado (YOLOX-nano) o una cara pequeña y centrada. «Persona/gente» no cuenta: marcaba a cualquiera.
- El estilo queda en `manifest.json` y en la nota de cada clip para cruzarlo con métricas ([[Funcionalidad Aprendizaje por métricas]]).

## Alternativas descartadas
- **Azar sin semilla:** re-renderizar un clip cambiaba su aspecto.
- **Rodear la cara en primeros planos:** estorba y no aporta.
- **Remotion:** sigue descartado ([[D-0004 Un solo motor de render con FFmpeg y libass]]).

## Consecuencias
- Cada clip tarda más en renderizar (en una prueba, 54 s frente a 36 s para 20 s de clip).
- Los primeros planos de una persona casi nunca llevan marca.
- Los sonidos no se han comprobado de oído.
