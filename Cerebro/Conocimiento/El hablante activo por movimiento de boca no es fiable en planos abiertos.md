---
tipo: conocimiento
estado: vigente
resumen: En un panel de 4 personas el movimiento de boca eligió al hablante equivocado la mayor parte del clip; con varias caras a la vez el motor muestra la escena completa.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
  - "[[Funcionalidad Reencuadre 9x16 con seguimiento]]"
---

# El hablante activo por movimiento de boca no es fiable en planos abiertos

**Prueba:** panel «Educating the Next Generation of Open Source…» (Linux Foundation, CC-BY, 1080p, 4 panelistas sentados, caras de ~100 px en el original). Se tomaron dos tramos de 38 s en los que habla siempre la misma persona (camisa rosa, con micrófono delante de la boca).

**Resultado:** tanto con la diferencia de fotogramas de la zona de la boca (a 640 px) como con la desviación típica del ROI a resolución completa + búsqueda óptima (Viterbi), el motor eligió a otra persona (la del pelo morado, que se mueve) durante gran parte del clip y la cámara viajó o cortó a ella. Causas probables: boca pequeña o tapada por el micrófono, movimiento de cabeza de quien escucha, 5 fps.

**Qué se hizo primero:** escena completa (`fit_blur`) cuando hay ≥2 personas a la vez. **Después:** LR-ASD decide quién habla; la escena completa queda como respaldo si no hay certeza. Con una sola cara a la vez (primer plano, podcast con cámaras alternas) se sigue a la persona con cortes directos.

**Qué falta para seguir al hablante en planos abiertos:** se resolvió con un detector de hablante activo audiovisual: ver [[LR-ASD resuelve el hablante activo en planos con varias personas]].

**Limitación honesta:** probado solo con este panel y con un monólogo en primer plano; un podcast de dos cámaras alternas (una persona por plano) no se probó.
