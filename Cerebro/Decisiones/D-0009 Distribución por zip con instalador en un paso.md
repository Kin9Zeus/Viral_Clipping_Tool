---
tipo: decision
estado: aceptada
resumen: El proyecto se reparte como un zip limpio generado del último commit; INSTALL.md le dice al asistente cómo descomprimir, instalar prerrequisitos y verificar en Windows, macOS y Linux.
creado: 2026-12-17
actualizado: 2026-12-20
relacionado:
  - "[[Clipping Editing Automation Tool]]"
  - "[[Portabilidad a macOS y Linux qué se revisó y qué no se probó]]"
---

# D-0009 · Distribución por zip con instalador en un paso

## Contexto
Cualquier persona debe poder decirle a Claude Code «instala esto» junto a un zip y quedar lista, sin pasos manuales.

## Decisión
- `INSTALL.md` en la raíz es el guion para el asistente: elegir carpeta, descomprimir, ejecutar `install.sh` (macOS/Linux) o `install.ps1` (Windows), verificar con `doctor` y explicar que la primera sesión abre el onboarding de estilo.
- `install.*` instalan solo lo que falte (Node 20+, Python 3.10+, FFmpeg) con Homebrew, winget o apt, y llaman a `scripts/setup.mjs` (venv, dependencias, modelos verificados por hash).
- `node scripts/make-zip.mjs` genera `dist/ViralClippingTool.zip` **desde el último commit** (nada personal: ni `.venv`, ni perfiles, ni videos, ni cookies), sustituye `Estado actual` por una plantilla, quita las sesiones y neutraliza el nombre del autor. Exporta con git y comprime con `zipfile` de Python (nombres UTF-8) porque `tar` de Git Bash y `tar` de Windows rompen las rutas con «C:» y las tildes.
- Lo que requiere contraseña de administrador (Homebrew, `apt`) **no se automatiza**: el instalador se detiene, muestra el comando y el asistente se lo pide al usuario.

- `.github/workflows/install-test.yml` repite el flujo en runners macOS y Ubuntu (a mano o desde ramas `ci/**`).
- `make-zip` deja también `dist/INSTRUCCIONES.txt`: el mensaje exacto que la persona pega en Claude Code.

## Alternativas descartadas
- **Un binario empaquetado (PyInstaller/Electron):** pesado, hay que compilar por sistema, y se pierde el modelo «Claude Code opera el proyecto».
- **Instalar Homebrew/Node por script remoto sin avisar:** ejecuta código descargado con privilegios; mejor que lo lance el usuario.

## Consecuencias
- Las skills y hooks del proyecto solo cargan si Claude Code se abre **dentro** de la carpeta instalada: el paso final lo explica.
- Cada actualización exige regenerar el zip; quien ya instaló se actualiza con `update.mjs`: [[D-0010 Actualización por zip con manifiesto de hashes]].
