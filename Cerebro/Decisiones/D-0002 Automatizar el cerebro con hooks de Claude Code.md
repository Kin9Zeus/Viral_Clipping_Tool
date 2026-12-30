---
tipo: decision
estado: aceptada
resumen: Cuatro hooks en Node (SessionStart, PostToolUse, Stop, PreCompact) cargan, vigilan y piden registrar el cerebro sin intervención manual.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0001 Obsidian como cerebro del proyecto]]"
  - "[[Cómo funciona el cerebro]]"
---

# D-0002 · Automatizar el cerebro con hooks de Claude Code

## Contexto
Las instrucciones de `CLAUDE.md` son contexto, no obligación: Claude puede olvidarse de registrar. Los hooks los ejecuta el programa, no el modelo.

## Decisión
Un único script sin dependencias, `.claude/hooks/brain.mjs`, en modo exec (`node` + `args`, válido con rutas con espacios en Windows):

| Hook | Modo | Qué hace |
| --- | --- | --- |
| `SessionStart` (`startup\|resume\|clear\|compact`) | `start` | Inyecta: aviso de **onboarding pendiente** o perfil activo, trabajos recientes, *Estado actual* y un índice de una línea por nota (tope ~9 000 caracteres). Videos y clips solo como recuento. |
| `PostToolUse` (`Write\|Edit\|MultiEdit\|NotebookEdit`) | `track` | Anota qué archivos del proyecto se editan; guardar en `Cerebro/` reinicia la cuenta. Ignora `workspace/`, `output/`, `perfiles/`. |
| `Stop` | `gate` | Si hay ≥3 archivos editados sin registrar, bloquea **una vez** y pide aplicar `cerebro-cierre`. Respeta `stop_hook_active`. |
| `PreCompact` | `precompact` | Indica al resumen qué conservar, incluido el job de clipping en curso. |

Además, el propio pipeline escribe notas de `Videos/`, `Clips/` y `Perfiles/` sin pasar por Claude ([[Pipeline de clipping]]).

## Alternativas descartadas
- **Bloquear en cada Stop:** consume justo los tokens que se quieren ahorrar.
- **Resumir con otro modelo en `SessionEnd`:** presupuesto de segundos y coste extra; el registro lo hace Claude con contexto completo.
- **Importar todo el vault con `@`:** carga contexto innecesario.

## Consecuencias
- Si un hook falla, la sesión sigue (el script siempre sale con código 0).
- Los umbrales (`GATE_MIN_FILES`, `START_CHAR_CAP`) se ajustan al inicio del script.
- No se añadió lista de permisos (`permissions.allow`) a `.claude/settings.json`: la primera vez Claude Code pedirá confirmar `node scripts/clipper.mjs …`; el usuario puede marcar «permitir siempre».
