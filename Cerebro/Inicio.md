---
tipo: guia
estado: vigente
resumen: Portada del cerebro del proyecto — mapa de qué hay y cómo navegarlo.
creado: 2026-12-17
actualizado: 2026-12-17
---

# 🧠 Cerebro · Clipping Editing Automation Tool

Memoria persistente del proyecto. Claude Code la lee al iniciar cada sesión y la va nutriendo mientras trabajamos (y cada video procesado añade sus propias notas); tú la ves aquí como un grafo de notas conectadas.

> [!tip] Por dónde empezar
> - Qué está pasando ahora → [[Estado actual]]
> - De qué va la herramienta → [[Clipping Editing Automation Tool]]
> - Cómo funciona el flujo de video a clips → [[Pipeline de clipping]]
> - Cómo funciona este cerebro → [[Cómo funciona el cerebro]]
> - Gráfico: abre la **Vista gráfica** (ya viene coloreada por tipo de nota).

## Mapa

| Carpeta | Qué guarda | Vista |
| --- | --- | --- |
| `Decisiones/` | Qué se decidió y **por qué** (alternativas, consecuencias) | [[Decisiones.base]] |
| `Funcionalidades/` | Piezas de la herramienta y su estado | [[Funcionalidades.base]] |
| `Conocimiento/` | Lecciones, trampas, recetas, medidas | [[Todo el cerebro.base]] |
| `Referencias/` | Material externo resumido (repos, docs) | [[Todo el cerebro.base]] |
| `Perfiles/` | Estilo de cada persona/canal (espejo del YAML) | [[Todo el cerebro.base]] |
| `Videos/` | Un video fuente procesado = una nota (se crea sola) | [[Videos.base]] |
| `Clips/` | Un clip renderizado = una nota con métricas (se crea sola) | [[Clips.base]] |
| `Sesiones/` | Bitácora: qué se hizo en cada sesión de trabajo | [[Sesiones.base]] |
| `Bandeja/` | **Tus** notas sueltas. Claude las lee, nunca las modifica | — |
| `Plantillas/` | Moldes para cada tipo de nota | — |
| `Bases/` | Vistas tipo base de datos sobre las notas | — |

## Pendiente de resolver

![[Pendientes.base]]

## Últimas sesiones

![[Sesiones.base#Recientes]]

## Producción

![[Clips.base#Mejores]]

## Mapa visual

[[Mapa del cerebro.canvas]]
