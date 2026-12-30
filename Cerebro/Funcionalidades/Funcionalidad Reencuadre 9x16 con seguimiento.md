---
tipo: funcionalidad
estado: hecha
resumen: Recorte vertical que sigue al hablante, con zoom opcional y respaldo de fondo desenfocado.
creado: 2026-12-17
actualizado: 2026-12-20
relacionado:
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
---

# Funcionalidad Reencuadre 9x16 con seguimiento

`engine/clipper/reframe.py`. Probado: un hablante en primer plano (`fill`), `fit_blur` y un panel de 4 personas en plano abierto, donde el movimiento de boca fallaba ([[El hablante activo por movimiento de boca no es fiable en planos abiertos]]) y ahora decide LR-ASD, con respaldo de escena completa si no hay certeza ([[LR-ASD resuelve el hablante activo en planos con varias personas]]). **Streams con la cámara del streamer sobre un juego:** `engine/clipper/facecam.py` detecta la cámara y apila juego arriba y cámara abajo (`stack`), ver [[Streams con la cámara del streamer sobre un juego]]. **Pendiente:** podcasts de cámaras alternas, probar con un stream de juego real y confirmar la licencia de los pesos para uso comercial. **Revisión y respaldo:** cada clip se mide al terminar y, si el recorte pierde la cara, vuelve a la escena completa ([[Funcionalidad Revisión automática de clips]], [[D-0011 Revisar cada clip y volver a un encuadre seguro]]).
