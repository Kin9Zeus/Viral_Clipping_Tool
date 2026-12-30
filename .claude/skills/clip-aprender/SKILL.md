---
name: clip-aprender
description: Aprende de los clips ya publicados — registra vistas, retención y fecha en las notas de Cerebro/Clips/ y destila patrones en «Qué funciona en mis clips» para elegir mejor los próximos momentos. Úsala con /clip-aprender, cuando el usuario comparta métricas (vistas, likes, retención, capturas o un CSV de analytics) o pregunte qué clips funcionaron y por qué.
argument-hint: "[métricas pegadas o ruta de un CSV] (opcional)"
---

# /clip-aprender — del rendimiento a mejores selecciones

## 1. Recoger datos
- Si el usuario pegó métricas (o un CSV/captura), identifica a qué clip corresponde cada fila por título o por el nombre del archivo (`output/<video>/NN-título.mp4`).
- Si no hay datos, muestra los clips publicables sin métricas (`Cerebro/Bases/Clips.base`, vista «Por estado») y pregunta cuáles ya subió y cómo les fue. **No inventes cifras.**

## 2. Escribir en las notas de clips
Edita **solo** el frontmatter de cada `Cerebro/Clips/<video> · Clip NN.md`: `estado` (`publicado`/`descartado`), `publicado` (fecha AAAA-MM-DD), `vistas`, `likes`, `retencion` (% medio visto, número). No toques el resto; el motor conserva estos campos al re-renderizar. Actualiza `actualizado:`.

## 3. Buscar patrones (con datos suficientes: ≥ 8 clips con métricas; con menos, di que es pronto y anota solo observaciones)
Compara por: longitud, tipo de gancho (curiosidad/pregunta/afirmación/historia), tema, si hay humor o polémica, plataforma, hora de publicación, `puntuacion` que se dio (¿predijo bien?), `encuadre`. Busca diferencias claras y consistentes, no anécdotas. Cita ejemplos con `[[Video · Clip NN]]`.

## 4. Reescribir la nota viva
Sobrescribe `Cerebro/Conocimiento/Qué funciona en mis clips.md` (no acumules): qué funciona (con ejemplos enlazados), qué no, ajustes concretos para la próxima selección (p. ej. «clips de 25-35 s con remate al final retienen +18 %»), nivel de confianza (nº de clips) y fecha. Máximo ~40 líneas: la skill `clip` la lee cada vez.

## 5. Proponer, no imponer
Si los datos sugieren cambiar el perfil (duración, estilo de gancho, criterios), **propónlo** al usuario con la razón; no edites `perfiles/` sin su visto bueno. Si el sesgo de la puntuación es sistemático, anótalo como lección en `Cerebro/Conocimiento/` y ajusta `.claude/skills/clip/viralidad.md` solo con su acuerdo.
