---
name: cerebro-cierre
description: Cierra una sesión de trabajo guardando lo importante en el cerebro de Obsidian — nota de sesión, decisiones y conocimiento nuevos, y reescritura de Estado actual. Úsala cuando el hook del cerebro te lo pida al parar, cuando el usuario escriba /cerebro-cierre o diga «cierra la sesión», «guarda lo de hoy», «resume y guarda».
---

# Cierre de sesión

Hazlo en pocos pasos y con pocas lecturas: ya tienes el contexto de la conversación.

1. **Inventario** (de memoria, sin releer archivos): qué se hizo, qué se decidió y por qué, qué se aprendió (errores resueltos, trampas), qué quedó pendiente. Si no hay nada que valga la pena conservar, dilo en una línea y termina sin escribir nada.
2. **Decisiones y conocimiento primero**: por cada decisión o lección crea/actualiza su nota siguiendo la skill `cerebro` (tipo correcto, `resumen`, enlaces). Una nota por idea.
3. **Nota de sesión**: `Cerebro/Sesiones/AAAA-MM-DD Tema.md` con la plantilla `Plantilla Sesión`. Si ya existe una de hoy con el mismo tema, amplíala. Enlaza cada decisión/lección/funcionalidad tocada con `[[...]]`; no repitas su contenido.
4. **Reescribe `Cerebro/Estado actual.md`** (no acumules): Foco, Siguiente paso, Abiertos, Bloqueos, enlace a la sesión. ≤25 líneas. Actualiza `actualizado:`.
5. **Funcionalidades**: si cambió el estado de una (`en-curso` → `hecha`…), actualiza su `estado:`.
6. **Comprobación rápida**: `node .claude/hooks/brain.mjs lint` y corrige solo lo que hayas causado tú (enlaces rotos, frontmatter, huérfanas).
7. Responde a el usuario con 3-5 líneas: qué quedó guardado y dónde (con rutas).

No toques `Cerebro/Bandeja/`. No guardes secretos.
