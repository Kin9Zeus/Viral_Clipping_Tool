---
tipo: conocimiento
estado: vigente
resumen: Si una skill personal (~/.claude/skills) y una de proyecto tienen el mismo nombre, gana la personal; por eso las skills de Obsidian se instalan como plugin con espacio de nombres.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0008 Skills de Obsidian como plugin con alcance de proyecto]]"
  - "[[obsidian-skills (repositorio)]]"
---

# Skills de proyecto tapadas por las personales

**Regla (docs de Claude Code):** enterprise > personal > proyecto. Con una skill del mismo nombre en `~/.claude/skills/` y en `.claude/skills/`, `/nombre` ejecuta la personal.

**Caso real:** `~/.claude/skills/` ya contiene `obsidian-markdown`, `obsidian-bases`, `obsidian-cli`, `json-canvas`, `defuddle` y `knap` (copias anteriores). Copiar las skills del repo a `.claude/skills/` habría quedado tapado por ellas.

**Solución adoptada:** plugin `obsidian@obsidian-skills` con alcance proyecto → skills con prefijo (`obsidian:obsidian-markdown`…), sin choque y actualizables con `claude plugin update`.

> [!note] Duplicados
> Con las copias personales y el plugin, la lista de skills repite descripciones y cuesta algunos tokens por sesión. Quitar las personales es decisión de cada persona.
