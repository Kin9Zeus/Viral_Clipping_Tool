---
name: estilo
description: Onboarding de la primera sesión y edición del perfil de estilo — hace preguntas por rondas (plataformas, idioma, subtítulos, encuadre, animaciones, criterios de viralidad, audio) y crea perfiles/<nombre>.yaml que se aplica a todos los clips. Úsala cuando el hook diga «ONBOARDING PENDIENTE», cuando no exista perfil activo, y cuando el usuario escriba /estilo o pida cambiar el estilo de subtítulos, edición, animaciones o criterios.
argument-hint: "[nombre del perfil] (opcional)"
---

# /estilo — conocer a la persona y fijar su estilo

Objetivo: que **cada persona** deje en su primera sesión un perfil exacto de cómo quiere sus clips. Todo clip posterior lo respeta. Hazlo con `AskUserQuestion` en rondas de **máximo 4 preguntas** (2-4 opciones cada una; «Other» ya existe para texto libre). Sé breve: una frase de contexto antes de cada ronda, sin repetir las opciones en prosa.

## Antes de empezar
1. Mira los perfiles existentes: `node scripts/clipper.mjs profile list`.
   - **Hay perfiles y el usuario quiere cambiar algo** → pregunta qué parte (subtítulos / encuadre y animaciones / criterios de selección / publicación), muestra el perfil (`profile show`) y haz solo esa ronda; luego guarda con el mismo nombre.
   - **Perfil nuevo** (primera sesión u otra persona/canal) → sigue las rondas completas.
2. Genera y **enseña la hoja de estilos** (los 6 presets de subtítulos, uno al lado del otro):
   ```bash
   node scripts/clipper.mjs preview-styles
   ```
   Sin perfil usa los valores por defecto (`--lang es|en` cambia el texto de muestra). Muestra `output/_previews/estilos.png` (ábrela con el visor del panel o envíala al usuario con `SendUserFile` si está disponible) y di el orden: *pop, karaoke, clean / box, neon, comic*.

## Ronda 1 — contenido y destino
1. **Plataformas** (multiSelect): YouTube Shorts · TikTok · Instagram Reels → `output.platforms` = `youtube_shorts`, `tiktok`, `instagram_reels`.
2. **Idioma** del video y de los clips: Español · English · Varía / ambos → `persona.languages`, `transcription.language` (`es`/`en`/`auto`) y `selection.output_language` (`es`/`en`/`auto`).
3. **Tipo de contenido** (Other para describirlo): Podcasts y entrevistas · Educativo y tips · Negocios y motivación · Gaming y entretenimiento → `persona.niche` (texto) y `persona.audience` si lo dice.
4. **Cuántos clips y de qué duración**: «3 clips · 15-30 s» → `clips_per_video 3`, `clip_length {min 15, target 25, max 30}` · «5 clips · 20-45 s» → 5 / 20, 35, 45 · «5 clips · 30-60 s» → 5 / 30, 45, 60 · «8 clips · 30-90 s» → 8 / 30, 55, 90.

## Ronda 2 — subtítulos (con la hoja de estilos a la vista)
1. **Estilo**: pop (Anton, 1-2 palabras grandes, estilo Hormozi) · karaoke (frase con la palabra activa resaltada) · box (texto sobre caja oscura) · neon (brillo) — con «Other» el usuario puede pedir `clean` (discreto), `comic` o «sin subtítulos» (`captions.enabled false`) → `captions.preset`.
2. **Color de resalte**: Amarillo #FFE600 · Cian #00FFF9 · Verde lima #39FF14 · Magenta #FF00C1 (Other: hex o color de marca) → `captions.highlight_color` y `overlays.progress_color`.
3. **Posición**: Abajo (zona segura, recomendado) · Centro · Arriba → `captions.position` = `lower`/`middle`/`upper`.
4. **Palabras por pantalla**: 1-2 (ritmo rápido) → `words_per_line 2` · 3-4 → 3 · 5-7 (frases) → 6 · «El del estilo» → `null`.

> **Variedad (`variety.enabled`, activada por defecto):** pregunta si quiere que cada clip salga con un estilo distinto al azar (fuentes, colores, animaciones, efectos, emojis, resaltados) o un único estilo fijo. Pregunta también si quiere sonidos cortos que subrayen momentos (`variety.sfx`, activados) y si más suaves o más presentes (`variety.sfx_volume`, 0.5–1.5). Si elige fijo, `variety.enabled: false`; con la variedad activa, el preset y los colores elegidos arriba solo se usan cuando se desactiva.

## Ronda 3 — edición y animaciones
1. **Encuadre**: Auto (sigue al hablante en primer plano; con varias personas decide quién habla y corta a esa persona; si no hay cara o no está seguro, video completo sobre fondo desenfocado) → `layout.mode auto` · Siempre seguir al hablante (recorte vertical) → `fill` · Siempre video completo con fondo desenfocado → `fit_blur`. En `auto`, si el video es un **stream con la cámara del streamer sobre un juego**, se muestran las dos cosas (juego arriba, cámara abajo, `stack`); díselo a quien hace clips de streamers de juegos y, si prefiere ver el juego entero con fondo desenfocado en vez de una ventana central, `layout.game_fit full` (por defecto `crop`).
2. **Zoom**: Sin zoom → `none` · Sutil (punch-ins suaves) → `subtle` · Dinámico (más cortes y energía) → `dynamic`. (Con primeros planos muy cerrados el zoom se limita solo para no cortar la cabeza; díselo si pregunta por qué no se nota.)
3. **Pausas y silencios**: Dejarlos → `trim_pauses off` · Quitar pausas largas → `light` · Ritmo agresivo → `tight`.
4. **Extras** (multiSelect): Gancho en pantalla al inicio → `overlays.hook_title` · Barra de progreso → `overlays.progress_bar` · Mi @handle sobre el video → pídelo en la Ronda 5. Lo no marcado va en `false`.

## Ronda 4 — qué es «viral» para esta persona y cómo se publica
1. **Qué buscar** (multiSelect): Humor y momentos graciosos → `criteria.humor` · Tips accionables y enseñanzas → `insight` y `practical_value` · Historias y emoción → `story` y `emotion` · Polémica y opiniones fuertes → `controversy`. Marcados = 5, no marcados = 2; si no marca nada, todo 3.
2. **Estilo de gancho**: Curiosidad → `curiosity` · Afirmación audaz → `bold_claim` · Pregunta → `question` · Historia → `story` (→ `selection.hook_style`).
3. **Audio**: Estándar (normalizado a −14 LUFS) → `audio.denoise false` · Con reducción de ruido de fondo → `true`.
4. **Llamada a la acción** en las descripciones: «Sígueme / suscríbete» · «Link en mi bio» · Ninguna (Other: texto propio) → `publish.cta` (en el idioma elegido; vacío si ninguna).

## Ronda 5 — nombre y matices (texto libre, en un mensaje normal)
Pregunta en una sola línea: *nombre o canal con el que guardo este perfil, tu @handle (si lo quieres sobre el video) y, si hay, un creador cuyo estilo quieres parecerte / algo que NUNCA quieres en tus clips.* Mapea: `persona.name`, `persona.channel`, `overlays.handle`, `selection.notes` (referencia de estilo) y `selection.avoid` (lista de cosas a evitar). Con la respuesta, nombre del archivo = slug corto (`mi-canal`). Pregunta también, solo si YouTube les ha dado problemas, si quiere usar un `cookies.txt` exportado por él (`download.cookies_file`; explícale los pasos de `Cerebro/Conocimiento/YouTube pide iniciar sesión…`; nunca leas el archivo).

## Guardar y comprobar
1. Escribe el JSON con **solo las claves que difieren del valor por defecto** (el resto se completa solo; mira `node scripts/clipper.mjs profile defaults` si dudas del nombre de una clave) en `workspace/_perfil.json` con Write, y guarda:
   ```bash
   node scripts/clipper.mjs profile save <slug> --json workspace/_perfil.json
   ```
   Si devuelve «Perfil inválido», corrige la clave que indique y repite. Borra el JSON temporal. Esto activa el perfil y crea su nota espejo `Cerebro/Perfiles/Perfil <slug>.md`.
2. Genera la hoja de muestra con **su** configuración (`preview-styles --profile <slug>`) o, si ya tiene un video, ofrece probar con `/clip`.
3. Resume al usuario en una tabla corta cómo quedó su perfil y cómo cambiarlo (`/estilo`, o editar `perfiles/<slug>.yaml`); cambiar de perfil: `node scripts/clipper.mjs profile use <slug>`.
4. Registra en el cerebro con la skill `cerebro` solo si surgió algo no trivial (p. ej. una preferencia que el motor aún no soporta → nota en `Cerebro/Funcionalidades/` con estado `idea`).

## Reglas
- No asumas respuestas: si el usuario salta una pregunta, usa el valor por defecto y dilo.
- Una preferencia que el motor no soporta (emojis a color, transiciones, B-roll…) se anota como idea; no la prometas.
- No guardes nada personal fuera de `perfiles/` y la nota espejo. Ninguno de los dos se versiona.
