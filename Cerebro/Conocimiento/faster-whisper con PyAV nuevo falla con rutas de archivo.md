---
tipo: conocimiento
estado: vigente
resumen: faster-whisper 1.2.1 + av 19 lanza TypeError (metadata_errors) al decodificar una ruta; se evita pasando un array NumPy.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0005 Transcripción local con faster-whisper en CPU]]"
---

# faster-whisper con PyAV nuevo falla con rutas de archivo

**Síntoma:** `TypeError: open() got an unexpected keyword argument 'metadata_errors'` en `decode_audio`.
**Causa:** versión de PyAV (19.x) incompatible con la llamada de faster-whisper 1.2.1.
**Solución aplicada:** ffmpeg extrae `audio.wav` (16 kHz mono) y se pasa a `WhisperModel.transcribe` como `float32` NumPy: no se usa PyAV en absoluto.
**Ojo al actualizar:** si una versión futura lo arregla, el array sigue funcionando; no hace falta revertir.
