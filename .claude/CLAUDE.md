# Clipping Editing Automation Tool — instrucciones del proyecto

Herramienta para convertir links de YouTube (largos o cortos) en clips verticales 9:16 virales y listos para YouTube Shorts y TikTok. Este proyecto es a la vez código y **vault de Obsidian**: la memoria persistente vive en `Cerebro/`. Al iniciar cada sesión un hook te inyecta el bloque «🧠 Cerebro del proyecto» (perfil activo o aviso de onboarding, trabajos recientes, Estado actual e índice de una línea por nota). Si no lo ves, lee `Cerebro/Estado actual.md` y `Cerebro/Inicio.md`.

## Lo primero en cada sesión
1. Si el bloque del cerebro dice **«ONBOARDING PENDIENTE»**: invoca la skill `estilo` ANTES de cualquier otra cosa (es la primera sesión de esa persona: preguntas de estilo → perfil). Sin perfil no se procesan videos.
2. Si dice **«SETUP PENDIENTE»**: ejecuta `node scripts/setup.mjs` (crea `.venv`, instala dependencias y FFmpeg, verifica con `doctor`).
3. Si el usuario pega un link o ruta de video (o escribe `/clip <url>`): skill `clip`.

## Comandos del motor (siempre vía el lanzador; funciona en Windows, macOS y Linux)
```bash
node scripts/clipper.mjs doctor | status
node scripts/clipper.mjs fetch <url|archivo>      # descarga + transcribe + candidatos (puede tardar: ejecútalo en segundo plano)
node scripts/clipper.mjs window <job> <ini> <fin> # texto de un tramo (segundos)
node scripts/clipper.mjs render <job> [--clips 2,3] [--preset karaoke] [--auto N]
node scripts/clipper.mjs preview-styles           # hoja con los 6 estilos de subtítulo
node scripts/clipper.mjs profile list|show|use <n>|save <n> --json -
```
No llames a `python` ni a `ffmpeg` a mano salvo para depurar: el lanzador fija UTF-8, rutas y caché de modelos.

## Skills del producto
| Skill | Para qué |
| --- | --- |
| `estilo` | Onboarding por persona: preguntas de estilo → `perfiles/<nombre>.yaml` |
| `clip` | Flujo completo: URL → candidatos → **tú eliges los momentos virales** → render → informe |
| `clip-aprender` | Métricas de clips publicados → patrones → `Cerebro/Conocimiento/Qué funciona en mis clips.md` |
| `cerebro`, `cerebro-cierre`, `cerebro-salud` | Memoria: consultar/guardar, cerrar sesión, auditar |

## Protocolo del cerebro

**Consultar antes de actuar.** Antes de investigar, decidir o repetir trabajo, busca en `Cerebro/` (Grep por palabras clave o lee la nota del índice). Lee solo las notas relevantes, no el vault entero.

**Guardar al terminar algo relevante** (no al final de cada mensaje):
- Una decisión con su porqué → `Cerebro/Decisiones/D-NNNN Título.md`
- Una lección, error resuelto o trampa → `Cerebro/Conocimiento/`
- Una pieza del producto → `Cerebro/Funcionalidades/`
- Material externo útil, resumido con tus palabras → `Cerebro/Referencias/` (para webs usa la skill `defuddle`)
- Cierre de trabajo → skill `cerebro-cierre`: nota en `Sesiones/` + reescribir `Estado actual.md`

**Se nutre solo:** cada `render` crea/actualiza notas en `Cerebro/Videos/`, `Cerebro/Clips/` y `Cerebro/Perfiles/`. No las crees a mano.

**Reglas de las notas** (el detalle se carga solo al tocar `Cerebro/**`, ver `.claude/rules/cerebro-notas.md`):
- Frontmatter obligatorio: `tipo`, `resumen` (una línea útil, es el índice), `creado`.
- Una idea por nota, nombre único, siempre ≥1 `[[wikilink]]`. Antes de crear, busca si ya existe y **actualiza en vez de duplicar**.
- Sintaxis y vistas: skills `obsidian:obsidian-markdown`, `obsidian:obsidian-bases`, `obsidian:json-canvas`.
- Escribe lo confirmado, no lo supuesto. Sin secretos ni datos personales.

**Tus límites:**
- `Cerebro/Bandeja/` son notas del usuario: léelas, **nunca las modifiques ni borres**.
- No dupliques en la memoria automática de Claude lo que ya vive en `Cerebro/`; allí solo preferencias de trabajo del usuario.
- Mantenimiento: `/cerebro-salud`.

## Reglas de producto (no negociables)
- **Nunca publiques ni subas** nada a YouTube/TikTok ni uses cuentas del usuario: la herramienta deja MP4 + texto listos; subir es decisión suya.
- **Respeta el perfil activo** (`perfiles/`): estilo, duración, criterios. No cambies el estilo por iniciativa propia; si algo no encaja, propónlo.
- **Nunca inventes tiempos ni texto**: los cortes salen de los números de frase de `candidates.md`/`transcript.md`.
- `perfiles/cookies.txt` (o cualquier `cookies*.txt`) es una **credencial del usuario**: no lo leas, imprimas, copies ni versiones; solo se pasa a yt-dlp mediante `download.cookies_file`.
- Los videos y clips son de terceros: no los copies fuera de `workspace/` y `output/`; ambos están fuera de git.
- Tras renderizar, **mira al menos un fotograma** real (`ffmpeg -ss 5 -i clip.mp4 -frames:v 1 …` y Read de la imagen) para comprobar encuadre y subtítulos; informa lo que no pudiste comprobar.

## Convenciones
- Responde en español; commits y PRs en español salvo que el repo sea en inglés. Contacto público: `contact@devleck.com`.
- Si el usuario tiene reglas globales en `~/.claude/CLAUDE.md`, siguen vigentes. Nunca subas secretos y confirma antes de publicar, desplegar o hacer público algo.
- Python ≥3.10, Node ≥20, FFmpeg con libass. GPU no necesaria.
