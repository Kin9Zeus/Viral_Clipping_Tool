---
tipo: conocimiento
estado: vigente
resumen: YouTube empezó a responder «Sign in to confirm you're not a bot» a yt-dlp desde esta IP tras muchas peticiones seguidas; no se esquiva: esperar, cookies del usuario o archivo local.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[yt-dlp necesita Node y expone el heatmap]]"
  - "[[Pipeline de clipping]]"
---

# YouTube pide iniciar sesión en algunos videos (verificación de bot)

**Síntoma (2026-12-17):** la descarga del directo `iqaqNA77Vj0` (IShowSpeed, 3 h 22 min) falló con «Sign in to confirm you're not a bot» mientras otros videos aún bajaban. Una hora y decenas de peticiones después, **también** fallaron videos que antes bajaban (el de Mattis y las secciones del panel): el bloqueo es de la IP/sesión, no de un video concreto. Las descargas por secciones con ffmpeg llegaron además a quedarse sin avanzar (2 MB en 9 min).

**Lección:** en una sesión de pruebas se hicieron demasiadas peticiones a YouTube seguidas (decenas de extracciones y descargas). Hay que **dejar de insistir** cuando aparece el aviso: reintentar lo empeora.

**Qué NO hacer:** esquivar la verificación (cambiar clientes, falsear cabeceras). Es evasión de detección de bots y puede dar problemas a la cuenta/IP.

**Cookies del navegador en Windows (verificado 2026-12-17):** `cookies_from_browser` NO funciona aquí: Chrome y Comet fallan con «Failed to decrypt with DPAPI» (cifrado app-bound de Chromium) y Edge con «Could not copy cookie database» (base bloqueada con el navegador abierto). Firefox no está instalado. Lo que sí funciona: que el usuario **exporte un `cookies.txt`** (formato Netscape) y se use `download.cookies_file` (p. ej. `perfiles/cookies.txt`, ya ignorado por git). Pasos para el usuario: ventana privada → iniciar sesión en YouTube → abrir `youtube.com/robots.txt` → exportar con una extensión tipo «Get cookies.txt LOCALLY» → cerrar la ventana privada (así YouTube no rota las cookies). El archivo es una credencial: no se imprime, no se copia, no se versiona. Riesgo: YouTube puede marcar la cuenta si se abusa; conviene una cuenta secundaria.

**Opciones legítimas (decide el usuario):**
0. Esperar un tiempo (horas) sin hacer más peticiones y reintentar una sola vez.
1. `download.cookies_from_browser: chrome` (o `firefox`, `edge`…) en el perfil: yt-dlp usa la sesión del navegador del usuario. Implica dar acceso a las cookies de su cuenta de YouTube: solo con su visto bueno explícito.
2. Que el usuario descargue el video por su cuenta y pase la ruta: `fetch <archivo>`.
3. Elegir otro video.

El motor muestra el error tal cual; la skill `clip` debe explicárselo al usuario y ofrecer estas tres salidas en vez de reintentar.
