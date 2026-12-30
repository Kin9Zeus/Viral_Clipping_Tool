---
tipo: conocimiento
estado: vigente
resumen: Valores de diseño usados para colocar subtítulos, gancho y barra dentro de la zona libre de la interfaz (a verificar con capturas reales).
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
---

# Zona segura de subtítulos en Shorts y TikTok

**Valores en `captions.py` (lienzo 1080×1920):** subtítulos con línea base en y=1490 («lower»), 1130 («middle»), 640 («upper»); gancho anclado arriba en y=250; handle en y=140; barra de progreso en los últimos 22 px; márgenes laterales de 120 px.
**Origen:** práctica habitual (la interfaz ocupa ~el 18 % inferior y ~el 10 % superior y el borde derecho). **No verificado** con capturas de las apps: si un subtítulo queda tapado, ajustar `BASE_Y`.
