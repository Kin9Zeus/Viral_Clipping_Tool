# Instalación (para Claude Code y para personas)

> **Si eres Claude Code y el usuario te dijo «instala esto» junto a un `.zip` (o esta carpeta): sigue estos pasos tal cual.** No hagas nada más (no uses cookies, no descargues videos, no publiques nada).

## Pasos

1. **Elige dónde instalar.** Pregunta una sola vez (con `AskUserQuestion` si la tienes) o usa por defecto `~/ViralClippingTool` (Windows: `%USERPROFILE%\ViralClippingTool`). Si esa carpeta ya existe y no está vacía, **no la sobrescribas**: pregunta.
2. **Descomprime el zip allí.**
   - macOS/Linux: `unzip -q "<ruta.zip>" -d "<destino>"`
   - Windows (PowerShell): `Expand-Archive -LiteralPath "<ruta.zip>" -DestinationPath "<destino>"`. **En Windows no uses el `unzip` de Git Bash**: daña los acentos de los nombres de archivo (también sirven `tar -xf` y `python -m zipfile -e "<ruta.zip>" "<destino>"`).
   Si el zip trae una única carpeta raíz, esa es la carpeta del proyecto (`INSTALL.md` debe quedar dentro).
3. **Ejecuta el instalador** desde la carpeta del proyecto (tarda 5-10 min y descarga ≈1 GB; ejecútalo en segundo plano y espera el aviso):
   - macOS/Linux: `bash install.sh`
   - Windows: `powershell -ExecutionPolicy Bypass -File install.ps1`

   Instala lo que falte (Node 20+, Python 3.10+, FFmpeg con libass) y luego `node scripts/setup.mjs` (entorno `.venv`, dependencias, modelos de caras y de hablante con hash verificado).
   - **macOS sin Homebrew:** el script se detiene y muestra el comando de Homebrew, que **pide la contraseña del usuario**. No puedes escribirla tú: pídele que lo ejecute en su Terminal y luego repite `bash install.sh`.
   - **Linux sin permisos de administrador:** muestra el comando `sudo apt …` para que lo ejecute el usuario.
4. **Verifica:** `node scripts/clipper.mjs doctor`. Debe mostrar ✓ en todo salvo «perfil de estilo activo» (es normal: se crea en la primera sesión). Cualquier ✗ más: resuélvelo con la tabla de abajo y repite el diagnóstico. Opcional y recomendado si algo se ve raro: `node scripts/clipper.mjs selftest` (≈1 min) renderiza videos sintéticos y comprueba que el motor funciona en esta máquina; no descarga nada ni toca `output/`.
5. **Despídete bien.** Dile al usuario, en pocas líneas:
   - Que abra Claude Code **dentro de la carpeta instalada** (`cd <carpeta>` y `claude`; las skills y hooks del proyecto solo cargan allí).
   - Que en esa primera sesión le haré preguntas de estilo (subtítulos, encuadre, animaciones…), y después basta con `/clip <link de YouTube>` o con pasar un video descargado.
   - Opcional: abrir la carpeta como *vault* en Obsidian para ver el «cerebro» (`Cerebro/Inicio.md`). Claude Code puede ofrecer instalar el plugin `obsidian@obsidian-skills` del proyecto: es opcional y seguro aceptarlo.
   - Que la primera transcripción descarga el modelo de Whisper (≈0,5 GB).

## Problemas habituales

| Síntoma | Qué hacer |
| --- | --- |
| `No encuentro Python 3.10+` (macOS) | El Python del sistema es 3.9: `brew install python@3.12` y repite. |
| `Falta Homebrew` | Que el usuario instale Homebrew (pide contraseña) y repita `bash install.sh`. |
| `python3-venv` (Debian/Ubuntu) | `sudo apt install python3-venv` |
| `⚠ Este FFmpeg no incluye libass` | Instala un FFmpeg completo (macOS: `brew install ffmpeg-full` — la fórmula `ffmpeg` no trae subtítulos; Windows: `winget install Gyan.FFmpeg`). |
| Error compilando dependencias | Usa Python 3.11 o 3.12 (hay ruedas precompiladas para macOS Intel/Apple Silicon, Windows y Linux). |
| `Sign in to confirm you're not a bot` al descargar de YouTube | No es de la instalación. No lo esquives: que el usuario espere, use su propio `cookies.txt` (`download.cookies_file` en su perfil) o pase un archivo de video local. |

## Qué NO está en el zip a propósito
El entorno (`.venv`), cachés de modelos, videos, clips, perfiles y cookies de nadie: todo eso se genera en cada instalación.

## Actualizar (para Claude Code y para personas)

> **Si el usuario te dijo «actualiza esto» junto a un `.zip` nuevo (y a veces la carpeta donde instaló):** sigue estos pasos. No reinstales ni sobrescribas la carpeta a mano: el script de actualización respeta todo lo personal. **Va antes que cualquier otra cosa:** si el bloque del cerebro de la sesión dice «ONBOARDING PENDIENTE» o «SETUP PENDIENTE», déjalo para después de actualizar. Estás leyendo el `INSTALL.md` del zip **nuevo**; el de la carpeta instalada puede ser antiguo y no traer esta sección.

El zip nuevo trae `scripts/update.mjs`, que reemplaza el motor, los scripts, las skills y los modelos de la carpeta instalada y añade las notas nuevas del cerebro. **No toca** `perfiles/` (estilo y cookies), `workspace/`, `output/`, `.venv/` ni las notas de la persona (`Estado actual`, `Sesiones`, `Bandeja`, `Videos`, `Clips`, `Perfiles`, `Adjuntos`). Si la persona cambió a mano una skill o una nota del producto, se conserva su versión y la nueva queda en `.actualizaciones/<fecha>/nuevas-versiones/`.

1. **Ubica la instalación.** Es la carpeta que contiene `scripts/clipper.mjs` y `.venv` (si la sesión ya está abierta dentro de ella, esa; si no, la que dijo el usuario o `~/ViralClippingTool`). Si hay duda, pregunta una sola vez. Si es un repositorio git (copia de desarrollo), no uses este método: actualiza con git.
2. **Descomprime el zip nuevo en una carpeta temporal fuera de la instalación** (nunca sobre ella ni dentro de ella: un segundo `Cerebro/` dentro del vault lo indexarían Obsidian y los hooks): `python -m zipfile -e "<zip>" "<temporal>"` con el Python de la instalación (`.venv/bin/python`, en Windows `.venv\Scripts\python.exe`), que respeta los acentos en cualquier sistema; también sirven `unzip -q` (macOS/Linux) o `Expand-Archive` (Windows). **Nunca el `unzip` de Git Bash en Windows**: daña los nombres con acentos y `update.mjs` se negará a seguir (no toca nada) si el zip quedó mal descomprimido.
3. **Simula primero:** `node "<temporal>/ViralClippingTool/scripts/update.mjs" --target "<instalada>" --dry-run`. Resume al usuario en pocas líneas qué cambiaría (nuevos, actualizados, eliminados) y, **si aparece algo en «Conservados»**, que son archivos suyos distintos de la versión nueva y no se pisan.
4. **Aplica:** el mismo comando sin `--dry-run`. Si cambiaron las dependencias ejecuta `setup.mjs` solo (puede tardar unos minutos: ponlo en segundo plano) y siempre termina con `doctor`. Debe acabar en «Actualización completada». Después ejecuta `node scripts/clipper.mjs selftest` (≈1 min, sin red; debe terminar en «Autodiagnóstico correcto»): si falla, enséñale el fallo al usuario en vez de darlo por bueno.
5. **Cuéntale las novedades:** lee `NOVEDADES.md` del zip nuevo y resume 3-5 líneas. Dile que **cierre y vuelva a abrir Claude Code dentro de la carpeta** para cargar las skills y hooks nuevos, y borra la carpeta temporal.

Notas:
- Ya al día: el script lo dice y no cambia nada. Cada instalación registra su versión en `MANIFEST.json` (`node scripts/clipper.mjs doctor` la muestra).
- Una instalación anterior al registro de versiones (sin `MANIFEST.json`) también se actualiza: las skills se reemplazan guardando la copia anterior en `.actualizaciones/<fecha>/anteriores/` y las notas distintas se conservan.
- Si algo sale mal, lo anterior está en `.actualizaciones/`; el entorno (`.venv`) y los videos no se tocaron.
