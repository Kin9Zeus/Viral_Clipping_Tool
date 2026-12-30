---
tipo: decision
estado: aceptada
resumen: obsidian@obsidian-skills se instala con alcance proyecto (claude plugin install --scope project) en lugar de copiar carpetas a .claude/skills.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[obsidian-skills (repositorio)]]"
  - "[[Skills de proyecto tapadas por las personales]]"
---

# D-0008 · Skills de Obsidian como plugin con alcance de proyecto

## Contexto
El usuario pidió instalar las skills de Obsidian «siguiendo la estructura recomendada por el repositorio». El repositorio recomienda, para Claude Code, el marketplace de plugins.

## Decisión
`claude plugin install obsidian@obsidian-skills --scope project` (habilita el plugin en `.claude/settings.json`) y `extraKnownMarketplaces` apuntando a `obsidianmd/obsidian-skills`, para que quien clone el proyecto reciba la misma oferta. Skills incluidas: markdown, bases, json-canvas, cli, headless, defuddle, knap.

## Alternativas descartadas
- **Copiar `plugins/obsidian/skills/*` a `.claude/skills/`:** quedarían tapadas por las copias antiguas de `~/.claude/skills/` (las personales ganan a las de proyecto: [[Skills de proyecto tapadas por las personales]]) y no se actualizarían.

## Consecuencias
- Actualizar: `claude plugin update obsidian@obsidian-skills`.
- Las skills salen con prefijo (`obsidian:obsidian-markdown`…). Tras instalar, aparecen en la lista de skills de la siguiente sesión.
