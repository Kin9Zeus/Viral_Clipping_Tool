---
tipo: decision
estado: aceptada
resumen: Whisper corre local con faster-whisper; usa GPU solo si CTranslate2 la ve (hoy no, por driver antiguo) y cae a CPU int8 con el modelo small.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Driver NVIDIA antiguo sin CUDA 12 ni NVENC]]"
  - "[[Medidas de rendimiento con el video de prueba]]"
---

# D-0005 · Transcripción local con faster-whisper en CPU

## Contexto
Se necesitan marcas de tiempo por palabra para subtítulos precisos. Máquina: 8 hilos CPU, GTX 1650 con driver 496.

## Decisión
`faster-whisper` (CTranslate2) con auto-detección: GPU (`large-v3-turbo`, int8_float16) si `get_cuda_device_count() > 0`; si no, CPU int8 con `small`. El modelo se puede cambiar por perfil (`transcription.model`) o con `--model`. El audio se pasa como array NumPy ya decodificado.

## Alternativas descartadas
- **API de transcripción en la nube:** coste y envío de contenido de terceros.
- **Subtítulos automáticos de YouTube:** sin marcas por palabra.

## Consecuencias
- 16,6 min de audio → 149 s en CPU con `small` ([[Medidas de rendimiento con el video de prueba]]).
- Para mejor precisión en español conviene probar `medium` (más lento) en un video propio.
- Actualizar el driver habilitaría GPU sin cambiar código.
