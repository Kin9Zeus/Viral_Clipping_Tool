---
tipo: decision
estado: aceptada
resumen: Detección de caras con YuNet (OpenCV), hablante activo por movimiento de boca y una cámara virtual que solo se mueve cuando el hablante sale de una zona muerta.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[Funcionalidad Reencuadre 9x16 con seguimiento]]"
---

# D-0007 · Reencuadre con YuNet y cámara virtual con zona muerta

## Contexto
Pasar de 16:9 a 9:16 recortando al centro corta caras; seguir la cara fotograma a fotograma marea.

## Decisión
- YuNet (OpenCV `FaceDetectorYN`, modelo MIT de ~230 KB, hash verificado en `scripts/setup.mjs`) muestrea a 5 fps (caras detectadas a 640 px de ancho; la boca se mide a resolución completa).
- Pistas por vecino más cercano; hablante activo = mayor variación temporal del aspecto de la boca.
- Cámara virtual a la resolución de salida: zona muerta del 10 % del ancho, suavizado exponencial (τ=0,35 s), velocidad limitada. Punch-ins de zoom (sutil 1,08× / dinámico 1,16×) en inicios de frase, limitados para no cortar la cabeza.
- Se aplica con `sendcmd` + `crop` de FFmpeg (verificado: `crop` acepta `x,y,w,h` por comando).
- Si hay cara en <50 % de las muestras → `fit_blur` (video completo sobre fondo desenfocado).
- **Varias personas a la vez** (≥2 caras de tamaño similar en ≥30 % del clip): el movimiento de boca no sirve ([[El hablante activo por movimiento de boca no es fiable en planos abiertos]]); se pregunta a **LR-ASD** ([[LR-ASD resuelve el hablante activo en planos con varias personas]]). Si hay hablante seguro en ≥60 % del clip → recorte que sigue al hablante con cortes directos; si no → `fit_blur` (escena completa). Con `layout.mode: fill` el usuario fuerza el recorte (mejor esfuerzo).
- La actividad de cada cara se decide con una búsqueda óptima (Viterbi) que penaliza los cambios; un cambio de hablante es un **corte directo** de cámara (no un barrido) cuando supera el 45 % del ancho de recorte.

## Alternativas descartadas
- **MediaPipe:** dependencia pesada y conflictos de versiones con NumPy/OpenCV.
- **Recorte centrado fijo:** corta personas.

## Consecuencias
- **Probado (2026-12-17):** un hablante en primer plano (`fill`, sin zoom porque la cara llena el plano) y `fit_blur`; un panel de 4 personas en plano abierto (CC-BY, Linux Foundation) donde el zoom dinámico sí actuó (ventana 524×932) y los cambios de posición se aplicaron, **pero la detección del hablante activo falló** y se rediseñó la política (arriba).
- **Resuelto después:** LR-ASD identificó al hablante donde fallaron boca, cuerpo y diarización ([[LR-ASD resuelve el hablante activo en planos con varias personas]]). Pendiente: podcast de cámaras alternas y confirmar licencia de los pesos para uso comercial.
