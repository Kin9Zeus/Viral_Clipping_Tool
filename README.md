# Clipping Editing Automation Tool

Convierte un link de YouTube (video largo o corto) en **clips verticales 9:16 listos para YouTube Shorts y TikTok**: busca los momentos más virales, los corta, reencuadra al hablante (o, en un stream con juego, muestra el juego arriba y la cámara abajo), subtitula con animación, normaliza el audio y deja el título, la descripción y los hashtags listos para pegar. Se maneja desde [Claude Code](https://claude.com/claude-code): **Claude elige los momentos**; el motor local hace el resto, sin claves de API.

```
link  →  descarga  →  transcripción por palabra  →  candidatos  →  Claude elige  →  corte + cámara + subtítulos  →  MP4 1080×1920
```

## Requisitos
- **Windows, macOS o Linux**. Desarrollado y probado en Windows 11; la instalación desde el zip se probó de punta a punta en Windows y, por CI, en **macOS (Apple Silicon)** y Ubuntu. En Mac se instala `ffmpeg-full` (el `ffmpeg` de Homebrew no trae subtítulos). No probado: Mac con Intel.
- **Node.js 20+** (lanzador, hooks y runtime JS que YouTube exige a yt-dlp), **Python 3.10+**, **FFmpeg con libass** (en Windows lo instala `winget`; en macOS/Linux el instalador te indica el comando).
- GPU no necesaria. Con CPU de 8 hilos: transcribir ≈ 0,15× la duración del video y renderizar ≈ 1× la duración del clip.

## Instalación
**La forma más fácil:** abre Claude Code y dile *«instala esto»* junto con el `.zip` del proyecto: seguirá [`INSTALL.md`](INSTALL.md) (descomprime, instala lo que falte y verifica). Para generar el zip: `node scripts/make-zip.mjs`.

**A mano:**
```bash
bash install.sh                                              # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1         # Windows
```
Instalan lo que falte (Node 20+, Python 3.10+, FFmpeg con libass) y ejecutan `node scripts/setup.mjs`, que crea `.venv`, instala `engine/requirements.txt`, descarga y verifica por hash los modelos (caras y hablante activo) y corre `clipper doctor`. macOS necesita [Homebrew](https://brew.sh).

**Actualizar** una instalación hecha con el zip: descomprime el zip nuevo aparte y ejecuta `node <zip nuevo>/scripts/update.mjs --target <carpeta instalada>` (`--dry-run` para simular). Conserva `perfiles/`, `workspace/`, `output/`, `.venv/` y tus notas; los pasos para Claude Code están en `INSTALL.md`.

## Uso
1. Abre esta carpeta con **Claude Code**. En tu **primera sesión** te hará preguntas de estilo (subtítulos, encuadre, animaciones, qué es «viral» para ti…) y guardará tu perfil en `perfiles/`.
2. Pásale un link: `/clip https://www.youtube.com/watch?v=…` (o pega el link sin más).
3. Recoge los MP4 en `output/<video>/`: `NN-título.mp4`, portada `.jpg` y `.txt` con título/descripción/hashtags por plataforma. **La herramienta no sube nada**: eso lo decides tú.

Comandos útiles (también los usa Claude): `node scripts/clipper.mjs doctor | status | fetch <url> | render <job> | preview-styles | profile list|use|show | selftest | update-ytdlp`.

**Calidad automática:** cada clip se revisa al terminar (negro, imagen congelada, silencio al inicio, sonoridad, cara visible o tapada) y deja una hoja de contacto en `workspace/<job>/clips/NN/contacto.jpg`; las barras negras del video original se recortan solas y, si el recorte pierde la cara, el clip vuelve a la escena completa. `selftest` repite todo esto con videos sintéticos para comprobar una instalación.

## Estilo por persona
Cada persona o canal tiene su `perfiles/<nombre>.yaml`; todo clip lo respeta. Seis estilos de subtítulo (`pop`, `karaoke`, `clean`, `box`, `neon`, `comic`), color de resalte, posición dentro de la zona segura de Shorts/TikTok, seguimiento del hablante o fondo desenfocado, zoom (sin/sutil/dinámico), compresión de pausas, gancho en pantalla, barra de progreso, @handle, normalización a −14 LUFS, música de fondo opcional. Ejemplo comentado: `perfiles/ejemplo.example.yaml`. `node scripts/clipper.mjs preview-styles` genera una hoja con los seis estilos.

## Cómo elige los momentos
1. El motor puntúa ventanas de 20-60 s con: **heatmap «más reproducido» de YouTube** (si el video lo tiene), energía de audio, ritmo de habla, fuerza del gancho y cierre de frase.
2. Claude lee la transcripción (completa si el video es corto, solo los candidatos si es largo) y decide con una rúbrica de viralidad y tus criterios; cada corte se indica por número de frase, así nunca se corta a media idea ni se inventan tiempos.
3. Con tus métricas reales (`/clip-aprender`) el criterio se afina con el tiempo.

## Cerebro (Obsidian)
La carpeta es también un **vault de Obsidian**: `Cerebro/` guarda decisiones, lecciones, perfiles y una nota por cada video y clip procesado, enlazadas como un grafo. Claude lo consulta al iniciar cada sesión (con un resumen compacto que ahorra tokens) y lo nutre solo; ver `Cerebro/Cómo funciona el cerebro.md`. Las skills de Obsidian ([obsidianmd/obsidian-skills](https://github.com/obsidianmd/obsidian-skills)) se instalan como plugin del proyecto.

## Estructura
```
engine/      motor Python (clipper): descarga, transcripción, análisis, reencuadre, subtítulos, render, notas
scripts/     clipper.mjs (lanzador) y setup.mjs (instalación)
assets/      fuentes OFL y modelo de caras YuNet
perfiles/    un YAML por persona (no se versiona)
workspace/   intermedios por video (borrable)       output/   clips finales
Cerebro/     vault de Obsidian                      .claude/  skills, reglas y hooks de Claude Code
```

## Limitaciones conocidas
- YouTube puede pedir iniciar sesión («confirm you're not a bot») si se hacen muchas peticiones seguidas; la herramienta no lo esquiva: espera, usa `download.cookies_from_browser` (decisión tuya) o pasa un archivo local.
- Probado con un monólogo en primer plano (16 min, inglés) y con un panel de 4 personas en plano abierto. Con **varias personas a la vez** el motor decide quién habla con un detector audiovisual (LR-ASD, ONNX, CPU; ≈0,8× la duración del clip) y corta al hablante; si no está seguro muestra la escena completa sobre fondo desenfocado. **Sin probar:** podcast de cámaras alternas, español, macOS/Linux, videos de más de 1 h.
- El render usa solo CPU/libx264. Con el driver NVIDIA 496 de la máquina de desarrollo ni CUDA 12 ni NVENC funcionan; con un driver ≥570 se habilitaría Whisper en GPU.
- Sin emojis a color, transiciones ni B-roll (el motor es FFmpeg + libass a propósito; ver `Cerebro/Decisiones/D-0004…`).
- La zona segura de subtítulos usa valores de diseño habituales, no verificados con capturas de las apps.
- Respeta los derechos del contenido que descargues.

## Licencias de terceros
Fuentes (Anton, Archivo Black, Bangers, Bebas Neue, Lilita One, Poppins): SIL Open Font License 1.1, vía google/fonts. Modelo YuNet (opencv_zoo): MIT. yt-dlp: Unlicense. faster-whisper: MIT. LR-ASD (detector de hablante activo, pesos en ONNX vía Hugging Face, revisión fijada): MIT según sus autores; **confirma la licencia de los datos de entrenamiento antes de uso comercial**. FFmpeg: se instala aparte con su propia licencia.
