---
name: clip
description: Convierte un video de YouTube (link, largo o corto) o un archivo local en clips verticales 9:16 virales listos para YouTube Shorts y TikTok — busca los mejores momentos, los corta, reencuadra, subtitula y exporta con el estilo del perfil activo. Úsala cuando el usuario pegue un link de YouTube, escriba /clip, o pida «haz clips», «saca los mejores momentos», «shorts», «tiktoks» o «clipping» de un video.
argument-hint: "<url de YouTube o ruta de video> [n.º de clips] [notas]"
---

# /clip — de un video a clips listos para subir

Entrada: `$ARGUMENTS` (URL o ruta; opcionalmente cuántos clips o indicaciones: «solo humor», «máx 45 s»…). Si no hay URL ni ruta, pídela.

## 0. Prerrequisitos (rápido)
- ¿Hay perfil activo? Mira el bloque del cerebro o `node scripts/clipper.mjs profile list`. **Si no hay, invoca `estilo` primero** y luego sigue aquí.
- Si falla por falta de `.venv`: `node scripts/setup.mjs`. Para cualquier duda del entorno: `node scripts/clipper.mjs doctor`.
- Lee `Cerebro/Conocimiento/Qué funciona en mis clips.md` (corta): aplica lo aprendido de clips anteriores.

## 1. Descargar, transcribir y preseleccionar
```bash
node scripts/clipper.mjs fetch "<url o ruta>"
```
Tarda (descarga + Whisper en CPU ≈ 0,15× la duración; 1 h de video ≈ 9 min). **Para videos de más de ~40 min añade `--heat`** (transcribe solo los tramos de los picos de «más reproducido»: ≈5 min en vez de decenas). **Ejecútalo con `run_in_background: true`** y espera el aviso; no hagas polling. Al terminar imprime el `job` (id del video) y las rutas. Si dice «Sign in to confirm you're not a bot»: **no lo esquives**; explícaselo al usuario y ofrécele (1) usar las cookies de su navegador (`download.cookies_from_browser` en el perfil, solo con su visto bueno), (2) que descargue el video y pase la ruta, o (3) otro video (ver `Cerebro/Conocimiento/YouTube pide iniciar sesión…`). Otros fallos: actualiza yt-dlp (`.venv` → `pip install -U yt-dlp`) y reintenta; si pide sesión, configura `download.cookies_from_browser` en el perfil.

## 2. Elegir los momentos (aquí está tu valor)
Lee con criterio, no con prisa:
- **Video ≤ ~25 min** → lee `workspace/<job>/transcript.md` entero (frases numeradas `s83 [08:48.7] texto`).
- **Video más largo** → lee `workspace/<job>/candidates.md` (ventanas ya preseleccionadas con señales: heatmap de «más reproducido», energía, gancho). Para revisar un tramo concreto sin leer todo: `node scripts/clipper.mjs window <job> <seg_ini> <seg_fin>`. Si el heatmap marca un pico fuera de los candidatos, mira ese tramo.
- Aplica la rúbrica de [viralidad.md](viralidad.md) **y** los criterios del perfil (`node scripts/clipper.mjs profile show`: `selection.criteria` 1-5, `hook_style`, `avoid`, `notes`) **y** las indicaciones del usuario en este pedido.
- Cantidad: `output.clips_per_video` del perfil (o lo que pida el usuario). **Calidad antes que cantidad:** si solo hay 3 momentos buenos, entrega 3 y dilo. Duración dentro de `output.clip_length` (min–max).
- Cortes por **número de frase** (`from`/`to`, ambos inclusive): empieza en una frase que arranque con fuerza y se entienda sola; termina en el remate o la conclusión. Nunca a media idea. Sin solapes entre clips.
- Textos (`title`, `hook`, `description`, `hashtags`) en el idioma de `selection.output_language` del perfil (`auto` = idioma del video). `hook` ≤ 7 palabras, es el texto que sale arriba en pantalla los primeros segundos (según `hook_style`: curiosidad, afirmación audaz, pregunta o historia). `title` ≤ 70 caracteres. 3-5 hashtags relevantes (sin spam). `emphasis`: 2-5 palabras clave del clip que se pintan con el color de resalte.

Escribe `workspace/<job>/selection.json`:
```json
{"clips": [{
  "from": 83, "to": 89, "score": 91,
  "title": "…", "hook": "…", "reason": "una línea: por qué funciona",
  "description": "1-2 frases para la descripción", "hashtags": ["#a", "#b"],
  "emphasis": ["palabra", "clave"]
}]}
```
(`caption_preset` opcional por clip para variar el estilo; por defecto el del perfil.) Ordena de mayor a menor `score` — el render numera los clips en el orden del archivo.

Muestra al usuario una tabla corta (n.º, rango, duración, score, hook, razón) y **continúa sin pedir permiso** salvo que el usuario haya pedido revisar antes.

**Resaltado (parte normal de la elección, sin que lo pidan).** Para cada clip elegido, mira un fotograma del momento fuerte (`ffmpeg -ss <segundo> -i workspace/<job>/source.mp4 -frames:v 1 -vf scale=960:-1 <tmp.png>` y Read; si se descargó por tramos, usa el archivo de `sections/` que lo cubra) y, si hay algo que merezca señalarse (el objeto del que se habla, algo que aparece o pasa, una persona concreta dentro de un grupo), añádelo al clip en `selection.json`: `"highlights": [{"time": 754.2, "box": [x, y, ancho, alto], "duration": 2}]` (segundo del video fuente; rectángulo en fracciones 0–1 medido sobre ese fotograma). El motor lo sigue en movimiento. No marques por marcar: un primer plano de alguien hablando no lleva marca.

**Sonidos (parte normal de la elección, sin que lo pidan).** El motor ya pone solos los neutros (entrada, énfasis, cifras, dinero, emojis, marcas). Tú añade en cada clip los que dependen del sentido, cuando de verdad ayuden: `"sfx": [{"word": "pero", "sound": "scratch"}, {"time": 754.2, "sound": "riser"}]` (`word`: tal como se oye; `time`: segundo del video fuente; el `riser` **termina** en ese instante). Sonidos: `whoosh`, `impacto`, `riser`, `pop`, `ding`, `dinero`, `obturador`, `glitch`, `brillo` y, solo si lo pides tú, `scratch` («¿qué?»), `fallo` (chiste), `latido` (nervios), `suspenso`. Uno o dos pedidos por clip bastan; nunca un sonido cómico sobre algo serio. `--no-sfx` los quita; `variety.sfx_volume` cambia el volumen.

**Estilos variados (activos por defecto, `variety`):** cada clip sale con fuente, colores, animación, gancho, efectos y emojis distintos; no hay que pedirlo. Opcional por clip: `"emojis": [{"word": "dinero", "emoji": "💰"}]` (la palabra tal como se oye; si no, salen de un diccionario). Para un estilo fijo: `--no-variety`; para otro reparto: `--seed 7`.

## 3. Renderizar
```bash
node scripts/clipper.mjs render <job>
```
En segundo plano si son varios clips (≈2-3 min de render por minuto de clip en CPU con la variedad de estilos; ≈2 min sin ella). Para rehacer solo algunos: `--clips 2,3`; para otro estilo de subtítulos: `--preset karaoke`. **Streams con la cámara del streamer sobre un juego:** el motor la detecta solo y apila juego arriba y cámara abajo (`encuadre: stack` en el log). Si la detecta mal o no la ve: mira un fotograma del video, calcula el rectángulo de la cámara como fracciones 0–1 del cuadro y repite con `--facecam x,y,ancho,alto` (p. ej. `--facecam 0,0.75,0.25,0.25` para una cámara abajo a la izquierda); `--layout fill|fit_blur|stack` fuerza otro encuadre. **Barras negras** del video original se recortan solas (`layout.crop_bars`) y, en `auto`, si el recorte pierde la cara el clip vuelve solo a la escena completa (`layout.safe_fallback`; el log lo dice con 🔁). Cada clip se revisa al terminar (negro, imagen congelada, silencio al inicio, sonoridad, cara visible o tapada por los subtítulos) y deja una **hoja de contacto** de 6 fotogramas. Crea `output/<video>/NN-título.mp4` + `.jpg` (portada) + `.txt` (título/descripción/hashtags por plataforma) + `resumen.md` (con el motivo del encuadre y la revisión de cada clip), y **escribe solo** las notas de `Cerebro/Videos/` y `Cerebro/Clips/`.

## 4. Comprobar y entregar
1. Lee `output/<video>/resumen.md`: cada clip trae «Revisión automática» (si dice avisos, resuélvelos o cuéntaselos al usuario) y la ruta de su **hoja de contacto** (`workspace/<job>/clips/NN/contacto.jpg`). **Mira al menos una hoja de contacto real** con Read (si no existe, un fotograma suelto: `ffmpeg -ss 5 -i <clip.mp4> -frames:v 1 -vf scale=540:-1 <tmp.png>`) y comprueba: cara encuadrada (en `stack`: se ven el juego **y** la cámara, sin tiras del juego dentro de la cámara ni la cámara repetida), subtítulos legibles y dentro de la zona segura, gancho visible. Si algo falla, ajusta (`--preset`, perfil) y re-renderiza ese clip.
2. Responde con: lista de clips con enlace markdown a cada MP4 (`[01-…mp4](output/…)`), duración, score, hook y razón en una línea; la ruta de `resumen.md` y los `.txt` de publicación; y **qué no pudiste verificar**.
3. Recuerda que **la herramienta no sube nada**: el usuario publica (los textos ya están listos en los `.txt`).
4. Si surgió una lección, un error resuelto o una decisión: guárdala con la skill `cerebro`. Si el usuario publica y te da métricas: skill `clip-aprender`.

## Reglas
- Nunca inventes tiempos ni texto: todo corte sale de los números de frase del archivo.
- No modifiques el perfil por tu cuenta; si crees que algo no encaja con el contenido (p. ej. captions en un idioma distinto), proponlo.
- No publiques, no uses cuentas del usuario, no descargues nada que no sea el video pedido.
- Es contenido de terceros: respeta los derechos; si el video tiene licencia restrictiva, recuérdaselo al usuario en una línea.
