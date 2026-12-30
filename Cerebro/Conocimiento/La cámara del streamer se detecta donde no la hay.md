---
tipo: conocimiento
estado: vigente
resumen: Un directo IRL salía apilado como juego + cámara por alguien en una esquina; sin bordes de marco ahora se exige la cara en ≥60 % de las muestras.
creado: 2026-12-22
actualizado: 2026-12-22
relacionado:
  - "[[Streams con la cámara del streamer sobre un juego]]"
  - "[[Casos de video que pueden romper el encuadre]]"
---

# La cámara del streamer se detecta donde no la hay

En un directo IRL sin cámara superpuesta, alguien que pasaba por una esquina salía apilado como «juego + cámara» (`fuente: estimada`, sin ningún borde de marco, presencia 0,35–0,45; reproducido en ≈18:33 con `rect [877, 0, 402, 375]`).

**Arreglo (2026-12-22):** sin ningún borde confirmado, la cara debe estar en ≥60 % de las muestras (`PRESENCE_ESTIMATED` en `facecam.py`); con borde no cambia. Comprobado: ese tramo pasa a `fit_blur` y tres cámaras superpuestas de prueba (con marco, sin marco y sobre metraje de calle) se siguen detectando. No probado con un stream de juego real: si una cámara sin marco dejara de detectarse, usar `--facecam`.
