---
tipo: decision
estado: aceptada
resumen: Todo el render (corte, cámara, subtítulos animados, audio) va por FFmpeg + libass; Remotion queda descartado por ahora para no mantener dos caminos.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[libass en Windows y rutas con espacios o unidad]]"
---

# D-0004 · Un solo motor de render con FFmpeg y libass

## Contexto
Se evaluó Remotion (React) por su flexibilidad de animación frente a FFmpeg + subtítulos ASS.

## Decisión
FFmpeg + libass como única ruta: rápido (≈1× tiempo real en CPU), reproducible, sin navegador headless y con animación suficiente (pop por palabra, resalte, glow, caja, gancho, barra de progreso). Fuentes OFL incluidas en `assets/fonts` y pasadas con `fontsdir`.

## Alternativas descartadas
- **Remotion:** más expresivo, pero añade Node + Chromium, render más lento y licencia comercial para equipos de 4+ personas (confirmar condiciones vigentes antes de adoptarlo).
- **Dos motores a la vez:** doble mantenimiento.

## Consecuencias
- Emojis a color, transiciones complejas o B-roll quedan fuera de v1; si se necesitan, reevaluar Remotion como motor opcional.
- Variable fonts no funcionan bien en libass: se usan TTF estáticas.
