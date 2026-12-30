---
tipo: guia
estado: vigente
resumen: Cómo se alimenta y se consulta el cerebro (hooks, skills, notas automáticas de videos y clips, convenciones, git y privacidad).
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Inicio]]"
  - "[[D-0001 Obsidian como cerebro del proyecto]]"
  - "[[D-0002 Automatizar el cerebro con hooks de Claude Code]]"
---

# Cómo funciona el cerebro

## La idea
Claude Code olvida todo entre sesiones. Este vault es su memoria: notas Markdown **pequeñas, atómicas y enlazadas** con `[[wikilinks]]`. Obsidian las dibuja como un grafo; Claude las lee de forma selectiva para no gastar tokens.

```mermaid
flowchart LR
  A[Inicio de sesión] -->|hook start| B[Perfil + estado + índice compacto]
  B --> C[Claude trabaja]
  C -->|Grep / lectura puntual| D[(Cerebro/)]
  C -->|/clip| P[Pipeline]
  P -->|escribe solo| V[Videos/ y Clips/]
  V --> D
  C -->|hook track| E{¿Editó 3+ archivos<br/>sin registrar?}
  E -->|sí, al parar| F[hook gate: pide registrar]
  F --> G[skill cerebro-cierre]
  G --> D
  C -->|compactación| H[hook precompact conserva lo clave]
```

## Dónde vive cada cosa
| Pieza | Ruta | Para qué |
| --- | --- | --- |
| Notas (el cerebro) | `Cerebro/` | Visible en Obsidian y en el grafo |
| Protocolo para Claude | `.claude/CLAUDE.md` + `.claude/rules/cerebro-notas.md` | Reglas cortas; el detalle se carga solo al tocar notas |
| Skills de memoria | `.claude/skills/cerebro*` | `cerebro` (consultar/guardar), `cerebro-cierre`, `cerebro-salud` |
| Skills del producto | `.claude/skills/clip`, `estilo`, `clip-aprender` | Procesar un video, onboarding de estilo, aprender de las métricas |
| Skills de Obsidian | plugin `obsidian@obsidian-skills` (alcance proyecto) | Markdown, Bases, Canvas, CLI, Defuddle, Knap, Headless |
| Automatización | `.claude/hooks/brain.mjs` + `.claude/settings.json` | Carga al inicio, vigila, recuerda registrar |
| Notas automáticas | `engine/clipper/brain.py` | Cada render crea/actualiza `Videos/`, `Clips/` y `Perfiles/` |

## Se nutre solo
- **El pipeline** escribe una nota por video y por clip (con puntuación, gancho, archivo, perfil y campos vacíos `vistas`/`retencion` para tus métricas). Al re-renderizar conserva tus métricas y tu sección «## Notas».
- **Los hooks** inyectan el contexto al abrir sesión y piden registrar decisiones/lecciones al cerrar trabajo real.
- **`/estilo`** crea el perfil y su nota espejo en `Perfiles/`.

## Ahorro de tokens
1. `CLAUDE.md` es corto; el detalle de formato solo se carga al editar `Cerebro/**`.
2. Al iniciar solo entra **perfil + estado actual + una línea por nota** (campo `resumen`), con tope de ~9 000 caracteres; videos y clips solo como recuento.
3. El contenido completo de una nota se lee solo cuando hace falta (búsqueda o enlace).
4. El pipeline entrega a Claude un archivo compacto con frases numeradas (`candidates.md`) en vez de la transcripción entera cuando el video es largo.
5. Escribir buenos `resumen` en el frontmatter es lo que más ahorra.

## Convenciones de nota
Frontmatter obligatorio: `tipo`, `resumen`, `creado`. Recomendados: `estado`, `actualizado`, `relacionado`. Detalle en `.claude/rules/cerebro-notas.md`.

## Tus notas
`Cerebro/Bandeja/` es tuya (las notas nuevas de Obsidian caen ahí por defecto). Claude las lee pero **nunca** las modifica; si valen la pena las promueve a una nota propia que las enlaza.

## Git y privacidad
> [!warning] Al hacer `git init` y publicar
> Regla global: cero rastro de herramientas de IA en repos públicos. Decide con calma qué se versiona: `.claude/` y `CLAUDE.md` son parte del *funcionamiento* de esta herramienta (skills y onboarding), pero también son rastro de IA. `Cerebro/`, `perfiles/`, `workspace/` y `output/` contienen datos personales y videos de terceros: **no se versionan** (ya están en `.gitignore`). Excluir con `.git/info/exclude` lo que no deba salir.

## Mantenimiento
- `/cerebro-salud` → huérfanas, enlaces rotos, frontmatter incompleto, notas viejas.
- Actualizar las skills de Obsidian: `claude plugin update obsidian@obsidian-skills`.
- `workspace/` y `output/` están excluidos del vault en Obsidian (Ajustes → Archivos y enlaces → Archivos excluidos): ahí hay transcripciones enormes que ensuciarían el grafo.
