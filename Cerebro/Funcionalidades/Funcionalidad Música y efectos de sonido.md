---
tipo: funcionalidad
estado: hecha
resumen: Música de fondo con un archivo propio y sonidos cortos sintetizados que se colocan solos según lo que pasa en el clip.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Funcionalidad Exportación y metadatos]]"
---

# Funcionalidad Música y efectos de sonido

`audio.music_file` y `audio.music_volume` ya mezclan una pista propia en bucle. Faltan una biblioteca libre de derechos y SFX (whoosh/pop) sincronizados con los punch-ins.

## Sonidos cortos (2026-12-22)
- **Código:** `engine/clipper/sfx.py`: 13 sonidos sintetizados con numpy (3 variantes), una pista `sfx.wav` por clip que se mezcla con la voz. Archivos propios en `assets/sfx/<nombre>/` los sustituyen.
- **Colocación:** lo pedido en `selection.json` > marca > dinero/énfasis > cifra > emoji > entrada. Mínimo 2,6 s entre sonidos; los cómicos o dramáticos solo si se piden.
- **Trampa:** `alimiter` retrasa la señal y por defecto vuelve a subir el nivel: usar `latency=1:level=disabled`.
- **Aprobados de oído (2026-12-22):** se quedan los sintetizados y sus volúmenes. Ver [[D-0012 Estilo distinto y repetible en cada clip]].
