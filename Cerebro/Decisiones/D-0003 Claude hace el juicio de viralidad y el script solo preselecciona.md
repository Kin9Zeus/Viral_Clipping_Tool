---
tipo: decision
estado: aceptada
resumen: El motor local entrega ventanas candidatas con señales; Claude (en la sesión, sin API key) lee y decide qué clips son virales según el perfil.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[Pipeline de clipping]]"
  - "[[Clipping Editing Automation Tool]]"
  - "[[Qué funciona en mis clips]]"
---

# D-0003 · Claude hace el juicio de viralidad y el script solo preselecciona

## Contexto
Elegir «lo más viral» requiere entender el contenido; una heurística pura es ciega al sentido. Pero mandar horas de transcripción a un modelo cuesta tokens.

## Decisión
1. El script calcula señales baratas: heatmap «más reproducido» de YouTube (si existe), energía de audio, ritmo de habla, fuerza del gancho, cierre de frase. Con ellas puntúa ventanas y se queda con las mejores sin solaparse.
2. Escribe `candidates.md` con frases numeradas (`s83 [08:48.7] …`). Para videos ≤ ~25 min Claude lee la transcripción completa (`transcript.md`); para largos, solo los candidatos y mira tramos concretos con `clipper window`.
3. **Claude decide** con la rúbrica de la skill `clip` + los criterios del perfil + lo aprendido en [[Qué funciona en mis clips]], y escribe `selection.json` (cortes por número de frase, título, gancho, razón, hashtags).

## Alternativas descartadas
- **LLM por API dentro del script:** exigiría claves y facturación aparte; Claude Code ya está en la sesión.
- **Solo heurística:** sirve de modo `--auto`, pero sin criterio semántico.

## Consecuencias
- No hay claves que guardar ni filtrar.
- La calidad depende de la rúbrica; se afina con métricas reales vía `/clip-aprender`.
