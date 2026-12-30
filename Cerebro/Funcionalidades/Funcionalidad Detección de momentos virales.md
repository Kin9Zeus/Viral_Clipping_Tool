---
tipo: funcionalidad
estado: hecha
resumen: Preselección heurística + decisión de Claude con rúbrica y criterios del perfil.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[D-0003 Claude hace el juicio de viralidad y el script solo preselecciona]]"
  - "[[Qué funciona en mis clips]]"
---

# Funcionalidad Detección de momentos virales

`engine/clipper/analysis.py` + skill `clip` (rúbrica en `.claude/skills/clip/viralidad.md`). Señales: heatmap, energía, ritmo, gancho, cierre. Mejora pendiente: [[Funcionalidad Aprendizaje por métricas]].
