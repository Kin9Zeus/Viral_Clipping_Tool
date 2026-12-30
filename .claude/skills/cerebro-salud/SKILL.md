---
name: cerebro-salud
description: Revisa la salud del cerebro de Obsidian (notas huérfanas, enlaces rotos, frontmatter incompleto, notas obsoletas, nombres duplicados) y propone correcciones. Úsala con /cerebro-salud, o cuando el usuario pida ordenar, auditar o limpiar el cerebro.
---

# Salud del cerebro

1. Ejecuta el informe:
   ```bash
   node .claude/hooks/brain.mjs lint
   ```
2. Corrige lo que sea seguro y mecánico, y **propón** (no apliques) lo que implique juicio:
   - **Enlaces rotos** → corrige el nombre; si la nota no existe, créala solo si tiene contenido real, o quita el enlace.
   - **Huérfanas** → enlázalas desde la nota de su tema o desde `Clipping Editing Automation Tool`; si no aportan, propón archivarlas (`estado: obsoleto`), nunca borres sin permiso.
   - **Frontmatter incompleto** → rellena `tipo`, `resumen`, `creado`.
   - **Obsoletas (>90 días en estado activo)** → pregunta a el usuario si siguen vigentes; actualiza `actualizado:` o márcalas `obsoleto`/`reemplazada`.
   - **Duplicadas** → fusiona en una nota y enlaza la otra con `estado: obsoleto`.
3. Con Obsidian abierto puedes complementar con `Obsidian.com orphans`, `Obsidian.com unresolved` y `Obsidian.com backlinks file="..."` (skill `obsidian:obsidian-cli`; el CLI devuelve código 0 incluso si falla: lee la salida).
4. No analices `Cerebro/Bandeja/` (notas de el usuario) ni `Cerebro/Plantillas/`.
5. Vuelve a ejecutar el informe y resume el antes/después en 3 líneas.
