---
tipo: conocimiento
estado: vigente
resumen: Con el driver 496 (CUDA 11.5) ni faster-whisper/CTranslate2 4.x ni h264_nvenc de ffmpeg 8 funcionan; el motor usa CPU y libx264.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0005 Transcripción local con faster-whisper en CPU]]"
  - "[[Medidas de rendimiento con el video de prueba]]"
---

# Driver NVIDIA antiguo sin CUDA 12 ni NVENC

**Verificado (2026-12-17):**
- `ctranslate2.get_cuda_device_count()` devuelve 0.
- `ffmpeg -c:v h264_nvenc` falla: «Driver does not support the required nvenc API version. Required: 13.0 Found: 11.1; minimum driver 570».
- Máquina de desarrollo: GTX 1650 (4 GB), driver 496.49.

**Qué hace el motor:** autodetecta y cae a CPU (Whisper int8 + libx264). `clipper doctor` lo informa.
**Si se actualiza el driver a ≥570:** Whisper usará `large-v3-turbo` en GPU sin tocar código (instalar también cuBLAS/cuDNN 12 en el venv si faster-whisper lo pide). El render seguirá en libx264 salvo que se añada NVENC.
Actualizar el driver es un cambio de sistema: decisión del dueño del equipo.
