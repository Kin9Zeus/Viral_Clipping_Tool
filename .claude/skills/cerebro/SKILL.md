---
name: cerebro
description: Consultar y guardar conocimiento en el cerebro de Obsidian de este proyecto (carpeta Cerebro/). Úsala cuando necesites recordar decisiones o contexto previo, cuando se tome una decisión, se resuelva un error no trivial, se cree una funcionalidad o el usuario diga «recuerda», «anota», «guarda en el cerebro» o «qué decidimos sobre…».
---

# Cerebro del proyecto

Memoria persistente en `Cerebro/` (vault de Obsidian). El hook de inicio ya te dio *Estado actual* y el índice; esta skill es el procedimiento para consultar y escribir sin gastar tokens.

## Consultar (barato → caro)
1. **Índice ya inyectado**: ¿hay una nota cuyo `resumen` responde? Léela por ruta (`Cerebro/<carpeta>/<nota>.md`).
2. **Buscar**: `Grep` de la palabra clave en `Cerebro/` (modo `files_with_matches`, luego lee solo 1-3 notas). Con Obsidian abierto también sirve `Obsidian.com search query="..." limit=10` (la skill `obsidian:obsidian-cli` explica el uso).
3. **Seguir enlaces** de la nota (`relacionado:` y `[[...]]`) solo si hace falta contexto adicional.
4. Nunca leas todo `Cerebro/`. Si falta información, dilo y pregunta a el usuario.

## Guardar
1. **¿Ya existe?** Busca el tema. Si existe, **actualiza** esa nota (y su `actualizado:`/`resumen:`) en vez de crear otra.
2. **Elige el tipo** con la tabla de `.claude/rules/cerebro-notas.md` (decisión, funcionalidad, conocimiento, referencia, sesión).
3. **Crea el archivo** con el formato de `Cerebro/Plantillas/` (sin las llaves `{{ }}`: pon la fecha real de hoy). Escribe directamente el `.md` con Write; para contenido con barras invertidas o >4 KB no uses `obsidian create`.
4. **Conéctala**: al menos un `[[enlace]]` saliente y, si procede, añade el enlace de vuelta en la nota relacionada (p. ej. la decisión enlazada desde la funcionalidad).
5. **Videos y clips** los crea el motor solo (`Videos/`, `Clips/`, `Perfiles/`): no los crees a mano; para métricas usa la skill `clip-aprender`.
6. **Número de decisión**: lista `Cerebro/Decisiones/`, toma el mayor `D-NNNN` y suma 1.
7. Si cambió el foco o los pendientes, reescribe `Cerebro/Estado actual.md` (≤25 líneas).

## Calidad de nota (lo que de verdad ahorra tokens)
- `resumen` = qué contiene + cuándo importa, en una línea.
- Hechos verificados, rutas exactas, el porqué de cada decisión y la alternativa descartada.
- Sin copiar documentación externa: resume y enlaza (para traer una web usa la skill `defuddle`).
- Sin secretos ni datos personales.

## Qué NO guardar
Lo que ya está en el código o el historial de git, pasos triviales de una sesión, y especulación.
