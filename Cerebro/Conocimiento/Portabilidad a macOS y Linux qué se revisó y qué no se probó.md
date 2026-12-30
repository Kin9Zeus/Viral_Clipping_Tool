---
tipo: conocimiento
estado: vigente
resumen: Qué se revisó para que funcione en macOS y Linux (PATH de Homebrew, Python 3.10+, venv, FFmpeg con libass, ruedas arm64) y qué NO se ha ejecutado en un Mac real.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0009 Distribución por zip con instalador en un paso]]"
  - "[[Driver NVIDIA antiguo sin CUDA 12 ni NVENC]]"
---

# Portabilidad a macOS y Linux

## Revisado en el código
- **Lanzador y hooks en Node**, sin rutas de Windows; `.venv/bin/python` en POSIX; `PYTHONUTF8` siempre.
- **PATH:** las apps lanzadas desde Finder/Dock no heredan el de la terminal, así que `clipper.mjs` y `util.which_tool` añaden `/opt/homebrew/bin`, `/usr/local/bin` y `/opt/local/bin`.
- **Python:** `setup.mjs` busca `python3.12…3.10`, incluidas rutas de Homebrew; el del sistema en macOS es 3.9 y no sirve (se avisa con el comando). Sintaxis comprobada con `ast.parse(feature_version=(3,10))`; sin f-strings anidadas de 3.12.
- **venv en Debian/Ubuntu:** falta `python3-venv` por defecto; `install.sh` lo detecta (`ensurepip`) y da el comando `apt`.
- **FFmpeg:** se exige el filtro `ass` (libass); el de Homebrew lo trae. `setup.mjs` avisa si falta.
- **Dependencias:** faster-whisper/CTranslate2, onnxruntime, OpenCV y NumPy tienen ruedas para macOS Intel y Apple Silicon y para Linux; no se usa CUDA (en Mac solo CPU, int8). `sherpa-onnx` y MFCC propio evitan SciPy.
- **Nombres de archivo:** el zip se crea con nombres UTF-8 (verificado extrayendo con `Expand-Archive` y con `python -m zipfile` en Ubuntu); los instaladores tienen finales de línea LF (`.gitattributes`).
- **Cookies de YouTube:** `cookies_from_browser` en macOS (Safari/Chrome) puede pedir permiso al llavero; la vía fiable sigue siendo un `cookies.txt` exportado.

## Probado
Windows 11: instalación desde un zip limpio (75 s con caché de pip; «Todo listo»), y en esa copia `fetch` (descarga el modelo de Whisper, ≈1 min) y un render con detector de hablante, todo correcto. Ubuntu 24.04 (WSL): descompresión, finales de línea y el camino de error de `install.sh` sin permisos de administrador (muestra el comando `sudo apt …`).

## Probado en macOS real (CI, 2026-12-17)
Workflow `.github/workflows/install-test.yml` en un runner **macOS arm64 (Apple Silicon)** y en Ubuntu: genera el zip, lo descomprime con `unzip`, ejecuta `install.sh`, `doctor` y procesa un video sintético con voz (transcripción con Whisper, render) hasta un clip 1080×1920. **Pasa en ambos** (~2,5 min).

Hallazgos reales que corrigió esa prueba:
- **La fórmula `ffmpeg` de Homebrew ya NO incluye libass** (ni freetype ni fontconfig): `brew install ffmpeg` daba un ffmpeg sin subtítulos. Hace falta **`ffmpeg-full`**, que es *keg-only* (no entra en el PATH): `util.which_tool` elige el primer ffmpeg que tenga el filtro `ass`, mirando también `/opt/homebrew/opt/ffmpeg-full/bin`. `install.sh` y `setup.mjs` exigen libass y, en Mac, instalan `ffmpeg-full` (63 dependencias, unos minutos).
- Avisos `objc: Class AVFFrameReceiver is implemented in both … av … cv2` al importar a la vez PyAV y OpenCV (ambos traen libavdevice). Salen en `doctor`; no rompieron nada en la prueba. En `fetch` solo se importa `av` y en `render` solo `cv2`.
- Node 24 y Python 3.15 de serie en el runner: el instalador eligió Python 3.12 de Homebrew.

## NO probado
Mac con Intel; un Mac **sin** Homebrew (el instalador se detiene con el comando); Mac con Python 3.9 del sistema como único Python; flujo con Claude Code real (el CI ejecuta los mismos comandos que INSTALL.md pero sin el asistente).
