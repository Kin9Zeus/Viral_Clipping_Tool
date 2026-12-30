---
tipo: conocimiento
estado: vigente
resumen: Lista de tipos de video que el motor puede encuadrar mal, qué está cubierto con prueba y qué son solo hipótesis sin probar.
creado: 2026-12-20
actualizado: 2026-12-20
relacionado:
  - "[[D-0011 Revisar cada clip y volver a un encuadre seguro]]"
  - "[[Funcionalidad Revisión automática de clips]]"
  - "[[Streams con la cámara del streamer sobre un juego]]"
---

# Casos de video que pueden romper el encuadre

El motor nació probado con una persona hablando a cámara; cada tipo nuevo ha mostrado un fallo (el stream de juego fue el primero). Esta lista es el mapa de lo que falta vigilar. Cuando se confirme un fallo real, conviértelo en un caso de `engine/clipper/selftest.py`.

## Cubierto y probado
- Una persona a cámara (`fill`), panel de varias personas (LR-ASD o escena completa), directo IRL con varios idiomas ([[Directos IRL con varios idiomas y personas]]).
- Juego con cámara del streamer: detección automática y manual (`stack`); solo se probó con videos sintéticos, **no con un stream real**.
- Barras negras arriba/abajo o a los lados y vertical dentro de un cuadro 16:9: `selftest`.
- Recorte que pierde la cara: respaldo a escena completa, comprobado forzándolo sobre un clip real.
- Video sin caras (pantalla, diapositivas, dibujos): cae a escena completa por la regla `face_ratio < 0.5`; no hay prueba con un video real de ese tipo.

## Hipótesis sin probar (no sabemos si fallan)
- **Subtítulos ya quemados en el original:** saldrían dobles; detectarlos pide OCR.
- **Pantalla compartida o diapositivas:** la cara es pequeña y lo importante es la pantalla; escena completa lo deja legible pero pequeño.
- **Dos cámaras en un stream (dúo):** la regla «una sola cara pequeña» las descartaría.
- **Animación o dibujos:** YuNet no detecta caras; cae a escena completa.
- **Videos de varias horas:** no se midieron tiempo ni memoria (existe el modo de tramos calientes).
- **Fotogramas variables (VFR), HDR, varias pistas de audio:** sin probar.

Las zonas seguras de TikTok y Shorts ya estaban resueltas por la línea base de los subtítulos (`BASE_Y` en `captions.py`).
