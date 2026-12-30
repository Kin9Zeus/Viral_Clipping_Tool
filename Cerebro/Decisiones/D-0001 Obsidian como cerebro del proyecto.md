---
tipo: decision
estado: aceptada
resumen: La carpeta del proyecto es a la vez código y vault de Obsidian; la memoria vive en Cerebro/ como notas Markdown enlazadas.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Cómo funciona el cerebro]]"
  - "[[Inicio]]"
  - "[[D-0002 Automatizar el cerebro con hooks de Claude Code]]"
---

# D-0001 · Obsidian como cerebro del proyecto

## Contexto
Claude Code pierde el contexto entre sesiones y releer todo cuesta tokens. La carpeta ya estaba abierta como vault.

## Decisión
La raíz del proyecto es el vault. Todas las notas del cerebro van bajo `Cerebro/` (decisiones, funcionalidades, conocimiento, referencias, sesiones, perfiles, videos, clips). Las carpetas de código y medios (`workspace/`, `output/`, `engine/`, `assets/`, `perfiles/`, `scripts/`) se **excluyen** del vault en Obsidian para que no ensucien el grafo ni la búsqueda.

## Alternativas descartadas
- **Vault solo en una subcarpeta:** habría obligado a abrir otra ventana de Obsidian; el usuario ya tenía abierta la raíz.
- **Memoria solo en `CLAUDE.md`:** crece sin control y se carga entera cada sesión.

## Consecuencias
- Las notas nuevas del usuario caen en `Cerebro/Bandeja/` (ajuste `newFileFolderPath`) y Claude nunca las modifica.
- Mismo diseño que en otro proyecto, para mantener un solo modo de trabajar.
