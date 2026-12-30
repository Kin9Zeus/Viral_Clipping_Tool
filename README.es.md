<div align="center">

<img src="docs/media/banner-es.svg" alt="Viral Clipping Tool: entra un video largo y salen clips verticales" width="100%">

[![CI](https://github.com/Kin9Zeus/Viral_Clipping_Tool/actions/workflows/install-test.yml/badge.svg?branch=main)](https://github.com/Kin9Zeus/Viral_Clipping_Tool/actions/workflows/install-test.yml)
[![Versión](https://img.shields.io/github/v/release/Kin9Zeus/Viral_Clipping_Tool?color=EFFF00&labelColor=050505&label=versi%C3%B3n)](https://github.com/Kin9Zeus/Viral_Clipping_Tool/releases/latest)
![Plataformas](https://img.shields.io/badge/plataformas-Windows%20%7C%20macOS%20%7C%20Linux-00FFF9?labelColor=050505)
![Python](https://img.shields.io/badge/python-3.10%2B-00FFF9?labelColor=050505)
![Node](https://img.shields.io/badge/node-20%2B-00FFF9?labelColor=050505)
[![Licencia](https://img.shields.io/badge/licencia-uso%20personal-FF00C1?labelColor=050505)](LICENSE)

[English](README.md) · **Español**

</div>

Pega un link de YouTube (o indica un archivo de video) y recibe **clips verticales 9:16 para YouTube Shorts y TikTok**: los mejores momentos, cortados en límites de frase, reencuadrados, con subtítulos animados, audio normalizado y título, descripción y hashtags listos para pegar.

Funciona dentro de [Claude Code](https://claude.com/claude-code): **Claude elige los momentos** y un motor local hace todo lo demás. Sin claves de API extra, sin granja de render y sin necesitar GPU.

<div align="center">
<img src="docs/media/demo-es.webp" alt="Tres clips renderizados por el motor: subtítulos animados con emoji, una marca que sigue un objeto en movimiento y un juego apilado sobre la cámara" width="100%">
<br>
<sub>Salida real del motor. El video de entrada es sintético, dibujado para esta demostración.</sub>
</div>

## Qué hace

| Función | Qué obtienes |
| --- | --- |
| 🎯 **Encuentra los momentos** | Puntúa ventanas con el mapa de «más reproducido» de YouTube (si existe), energía del audio, ritmo de habla, fuerza del gancho y cierre de frase. Después Claude lee la transcripción y elige. |
| 🎥 **Encuadra** | Seguimiento de caras con cámara virtual, detección de quién habla cuando hay varias personas y escena completa sobre fondo desenfocado cuando no está seguro. |
| 🎮 **Entiende los streams** | Detecta la cámara del streamer sobre un juego y apila **juego arriba y cámara abajo**. |
| 💬 **Subtitula** | Subtítulos animados palabra por palabra, gancho en pantalla, barra de progreso y emojis a color en las palabras que importan. |
| 🔦 **Señala cosas** | Círculos, focos o flechas que **siguen** aquello de lo que se habla. |
| 🔊 **Pone acentos** | 13 sonidos cortos, sintetizados por el propio motor, colocados donde el clip lo pide. |
| 🔍 **Se revisa solo** | Cada clip se inspecciona (negro, imagen congelada, silencio inicial, sonoridad, cara tapada) y deja una hoja de contacto. |

## Cada clip sale distinto

Pide diez clips y obtienes diez estilos sin especificar nada: **12 fuentes, 8 paletas, 7 animaciones de subtítulo y 5 tipos de gancho**, además de color, entradas, efectos de énfasis y marcas. El reparto es repetible: volver a renderizar el clip 3 da el mismo clip 3.

<img src="docs/media/styles.webp" alt="El mismo momento renderizado seis veces con fuente, color y gancho distintos" width="100%">

¿Prefieres un estilo fijo de marca? Desactívalo en tu perfil o renderiza con `--no-variety`. Hay seis estilos base: `pop`, `karaoke`, `clean`, `box`, `neon`, `comic`.

## Cómo funciona

<img src="docs/media/pipeline-es.svg" alt="Link, descarga, transcripción, elección, render, MP4 9:16" width="100%">

1. **Descarga** con yt-dlp, o adopta un archivo local.
2. **Transcribe** en tu equipo con faster-whisper, palabra por palabra.
3. **Elige**: Claude lee la transcripción y escoge por número de frase, así nunca se corta a media idea ni se inventan tiempos.
4. **Renderiza** con FFmpeg + libass a 1080×1920 y revisa el resultado.

## Instalación

**Necesitas** [Claude Code](https://claude.com/claude-code). El instalador se ocupa de Node.js 20+, Python 3.10+ y FFmpeg con libass (con `winget` en Windows, Homebrew en macOS y apt en Linux; si necesita permisos de administrador te muestra el comando). Calcula ≈1 GB de descarga.

### La forma fácil

Descarga `ViralClippingTool.zip` de la [última versión](https://github.com/Kin9Zeus/Viral_Clipping_Tool/releases/latest), abre Claude Code y dile:

```text
Instala esto. Descomprime este zip, lee el archivo INSTALL.md y sigue sus pasos: /ruta/a/ViralClippingTool.zip
```

### Desde el repositorio

```bash
git clone https://github.com/Kin9Zeus/Viral_Clipping_Tool.git
cd Viral_Clipping_Tool
bash install.sh                                            # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1       # Windows
```

La instalación crea `.venv`, instala las dependencias, descarga los modelos de caras, hablante y objetos (versión fijada y verificada con SHA-256) y ejecuta un diagnóstico. En macOS hace falta [Homebrew](https://brew.sh).

## Uso

Abre la carpeta con Claude Code. La primera vez te hace unas preguntas de estilo y las guarda como tu perfil. Después:

```text
/clip https://www.youtube.com/watch?v=…
```

Los archivos quedan en `output/<video>/`: `NN-título.mp4`, portada `.jpg` y un `.txt` con título, descripción y hashtags por plataforma. **La herramienta no sube nada.**

| Comando | Para qué |
| --- | --- |
| `node scripts/clipper.mjs doctor` | Comprueba la instalación |
| `node scripts/clipper.mjs selftest` | Renderiza videos sintéticos y verifica el resultado |
| `node scripts/clipper.mjs preview-styles` | Hoja con los estilos de subtítulo |
| `node scripts/clipper.mjs render <job> --clips 2,3` | Vuelve a renderizar algunos clips |
| `node scripts/clipper.mjs update-ytdlp` | Actualiza el descargador cuando YouTube cambia |

**Actualizar:** si instalaste con el zip, descomprime el nuevo aparte y pide a Claude Code que actualice siguiendo `INSTALL.md`; se conservan tu perfil, tus videos y tus notas. Si clonaste el repositorio: `git pull` y `node scripts/setup.mjs`.

## Tiene memoria

La carpeta es también un vault de [Obsidian](https://obsidian.md). `Cerebro/` guarda decisiones de diseño, lecciones aprendidas y una nota por cada video y clip. Anota cómo rindieron tus clips publicados (`/clip-aprender`) y el criterio de selección se ajusta.

```text
engine/      motor Python: descarga, transcripción, análisis, encuadre, subtítulos, render
scripts/     lanzador, instalación, actualizador y generador del zip
assets/      fuentes y emojis (los modelos se descargan al instalar)
perfiles/    un perfil de estilo por persona (nunca se versiona)
Cerebro/     vault de Obsidian
workspace/   intermedios              output/   clips terminados
```

## Probado y sin probar

- **Probado:** desarrollado en Windows 11; la instalación desde el zip, el autodiagnóstico y un render completo corren en CI en **macOS (Apple Silicon)** y **Ubuntu**.
- **Sin probar:** Mac con Intel, videos de varias horas, pódcast con cámaras alternas. La detección de la cámara del streamer ha visto pocos streams de juego reales; si falla, indica la zona con `--facecam x,y,ancho,alto`.
- **Velocidad con CPU de 8 hilos:** transcribir ≈ 0,15× la duración del video (monólogo en inglés); renderizar ≈ 2-3 minutos por minuto de clip con la variedad de estilos.
- YouTube puede pedir «confirma que no eres un bot» tras muchas peticiones. La herramienta no lo esquiva: espera, usa tus propias cookies (decisión tuya) o pasa un archivo local.
- Con varias personas en pantalla, la detección de quién habla no siempre está segura; en ese caso muestra la escena completa.

## Uso responsable

Haz clips solo de contenido propio o que tengas permiso de editar, y respeta las condiciones de las plataformas de las que descargas y en las que publicas. El video se procesa en tu equipo; la **transcripción** la lee Claude Code para elegir los momentos. Un `cookies.txt` es una credencial: se queda en tu equipo y nunca se versiona.

## Licencia

© 2026 Devleck. **Gratis para uso personal**: instálala, úsala para tus propios clips (también en canales monetizados) y adáptala para ti. Venderla, redistribuirla o construir un producto o servicio sobre ella requiere permiso por escrito. Ver [`LICENSE`](LICENSE). Los componentes de terceros conservan sus licencias: [`THIRD-PARTY-NOTICES.md`](THIRD-PARTY-NOTICES.md).

Dudas o permisos: **contact@devleck.com** · Reportes de seguridad: [`SECURITY.md`](SECURITY.md)

<div align="center">
<sub>Hecho por <a href="https://devleck.com">Devleck</a></sub>
</div>
