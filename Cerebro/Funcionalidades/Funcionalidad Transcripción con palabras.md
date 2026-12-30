---
tipo: funcionalidad
estado: hecha
resumen: Whisper local con marcas por palabra, idioma automático y VAD.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0005 Transcripción local con faster-whisper en CPU]]"
---

# Funcionalidad Transcripción con palabras

`engine/clipper/transcribe.py`. Salida `transcript.json` con palabras `{w,s,e,p}`. Probado en inglés; **falta probar español** con un video propio.
