---
tipo: conocimiento
estado: vigente
resumen: Un stream con la cámara del streamer sobre un juego se encuadraba solo a la cara; ahora se detecta la cámara y se apila juego arriba y cámara abajo (stack).
creado: 2026-12-20
relacionado:
  - "[[Funcionalidad Reencuadre 9x16 con seguimiento]]"
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
---

# Streams con la cámara del streamer sobre un juego

**Problema (reportado con un stream de IShowSpeed jugando):** el reencuadre seguía la cara del streamer, que en el cuadro era la pequeña cámara de la esquina, y el juego no salía en el clip.

**Solución:** `engine/clipper/facecam.py` (diseño `stack`, el modo `auto` lo elige solo).
- **Detección:** una sola cara pequeña y fija (≤30 % del alto) en una esquina o lateral, presente en ≥35 % de las muestras. Si hay un primer plano grande o varias caras fijas de presencia parecida (panel, dos cámaras) no se considera cámara de streamer. Las caras que aparecen de pasada (personajes del juego, público) se ignoran.
- **Rectángulo de la cámara:** salta de la imagen media del clip (el marco fijo sobrevive, la acción no) y de la actividad temporal por píxel (dentro de la cámara el fondo está quieto, fuera el juego se mueve). El borde más cercano a la cara que cumple las dos cosas gana: así el marco gana al horizonte del juego y al pelo o los muebles. Lado sin borde claro: pegado al borde del cuadro si la cara está cerca, o estimado a partir del tamaño de la cara (con más margen de seguridad).
- **Composición 1080×1920:** juego arriba y cámara abajo, subtítulos sobre la costura. `game_share: auto` da a la cámara el alto de su proporción (600–864 px); `game_fit: crop` toma una ventana central del juego desplazada lo justo para no repetir la cámara; `game_fit: full` muestra el juego entero sobre fondo difuminado y difumina la cámara repetida.
- **A mano:** `render --facecam x,y,ancho,alto` (fracciones 0–1) o `layout.facecam` en el perfil; `--layout stack|fill|fit_blur` fuerza el encuadre.

**Probado (2026-12-20):** videos sintéticos de 1920×1080 con una cámara 16:9 con marco abajo a la izquierda y otra sin marco arriba a la derecha sobre fondos en movimiento; rectángulo correcto con marco, con un par de píxeles de margen sin marco; un plano normal sigue en `fill`; forzar `stack` sin cámara avisa y vuelve al encuadre automático. **No probado con un stream de juego real** (YouTube sigue bloqueando la descarga, ver [[YouTube pide iniciar sesión en algunos videos (verificación de bot)]]): con juegos muy quietos (menús) o cámaras sin marco y de brillo parecido al juego el borde sale estimado; entonces conviene indicar la zona con `--facecam`.
**Límites:** la cámara abajo cae en la zona que tapa la interfaz de TikTok (los últimos ≈480 px); el recorte de una cámara pequeña (≈480 px de ancho) se amplía 2–3×, por eso `auto` no la recorta de más.
