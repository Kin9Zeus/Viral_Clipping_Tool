---
paths:
  - "Cerebro/**"
---

# Formato de las notas del cerebro

Se carga solo al leer/escribir en `Cerebro/`. Para sintaxis Obsidian detallada, usa la skill `obsidian:obsidian-markdown`.

## Frontmatter
```yaml
---
tipo: decision | funcionalidad | conocimiento | referencia | sesion | proyecto | estado | guia | perfil | video | clip
estado: ver tabla
resumen: una línea (≤130 caracteres) que diga qué contiene y cuándo importa
creado: AAAA-MM-DD
actualizado: AAAA-MM-DD      # actualízalo cada vez que cambies la nota
relacionado:
  - "[[Otra nota]]"          # los enlaces en propiedades van entre comillas
---
```

| tipo | carpeta | estado válido | nombre de archivo |
| --- | --- | --- | --- |
| decision | `Decisiones/` | propuesta, aceptada, reemplazada, descartada | `D-NNNN Título` (siguiente número libre) |
| funcionalidad | `Funcionalidades/` | idea, planificada, en-curso, hecha, pausada | `Nombre de la pieza` |
| conocimiento | `Conocimiento/` | vigente, obsoleto | frase que describe la lección |
| referencia | `Referencias/` | vigente, obsoleto | nombre de la fuente (+ campo `fuente:` con la URL) |
| sesion | `Sesiones/` | — (usa `fecha:`) | `AAAA-MM-DD Tema` |
| perfil | `Perfiles/` | activo, archivado | `Perfil <nombre>` — **lo escribe el motor** (`/estilo`); no lo edites a mano |
| video | `Videos/` | procesado | título del video — **lo escribe el motor** en cada render |
| clip | `Clips/` | listo, publicado, descartado | `<video> · Clip NN` — **lo escribe el motor**; tú solo completas `estado`, `vistas`, `likes`, `retencion`, `publicado` y `## Notas` |

`Estado actual`, `Inicio`, `Clipping Editing Automation Tool`, `Pipeline de clipping`, `Qué funciona en mis clips` y `Cómo funciona el cerebro` son notas fijas: se **reescriben**, no se duplican.

## Cómo escribir
- Español, directo, sin relleno. Prefiere listas y tablas cortas; una nota ≤ ~60 líneas.
- Enlaza con `[[Nombre exacto]]` (los enlaces resuelven por nombre de archivo, no por alias). Enlaza decisiones ↔ funcionalidades ↔ conocimiento: así se forma el grafo.
- Una decisión reemplazada no se borra: `estado: reemplazada` y enlaza a la nueva en el cuerpo.
- Si un `resumen` queda desactualizado, corrígelo: es lo que se carga al iniciar cada sesión.
- Renombrar o mover notas: con `obsidian rename|move` (actualiza los enlaces), no con `mv`.
- No toques `Cerebro/Bandeja/` (notas del usuario) ni `Cerebro/Plantillas/` salvo petición expresa.
- Las notas de `Videos/` y `Clips/` conservan lo que escribe el usuario: al re-renderizar el motor mantiene `estado`, métricas y la sección `## Notas`. Para anotar métricas edita solo el frontmatter y esa sección.
