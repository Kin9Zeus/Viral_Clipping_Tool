---
tipo: conocimiento
estado: vigente
resumen: Tiempos reales en CPU: transcripción 0,15× la duración con Whisper small y render ≈1× la duración del clip.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0005 Transcripción local con faster-whisper en CPU]]"
  - "[[Driver NVIDIA antiguo sin CUDA 12 ni NVENC]]"
---

# Medidas de rendimiento con el video de prueba

**Video de prueba:** «Leadership Lessons from Gen. James Mattis (Ret.)» (canal Marines, licencia CC-BY, 16:36, 1080p, 166 MB), un solo hablante en primer plano.

| Etapa | Medida |
| --- | --- |
| Transcripción (small, CPU int8, 8 hilos) | 149 s para 16,6 min (≈0,15×); 2 598 palabras |
| Frases + candidatos | < 1 s (143 frases, 20 candidatos) |
| Render por clip | 68 s (clip de 58 s) · 45 s (36 s) · 60 s (43 s) · 26 s (19 s) |
| Salida | 1080×1920 H.264 High + AAC, ~3,8 Mb/s |
| Sonoridad | −14,8 LUFS integrada, pico real −1,2 dBFS (objetivo −14 LUFS) |

Un video de 1 h ≈ 9 min de transcripción + ~1 min de render por minuto de clip. Las cifras cambian con otra CPU.
