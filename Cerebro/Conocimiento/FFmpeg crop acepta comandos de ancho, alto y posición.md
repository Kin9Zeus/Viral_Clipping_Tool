---
tipo: conocimiento
estado: vigente
resumen: sendcmd puede cambiar x, y, w y h del filtro crop por fotograma; con un scale fijo detrás da zoom y paneo suaves sin reconfigurar el grafo.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
---

# FFmpeg crop acepta comandos de ancho, alto y posición

**Verificado con ffmpeg 8.1.1:** `sendcmd=f=cam.txt,crop=w=…:h=…:x=…:y=…,scale=1080:1920` donde cada línea de `cam.txt` es `T crop w W, crop h H, crop x X, crop y Y;`. La salida mantiene 1080×1920 y el zoom se ve en el fotograma.
**Detalles:** la entrada debe tener fps constante (el paso de corte fuerza `fps=30`); posiciones enteras (el sub-píxel no existe en `crop`); w y h pares.
