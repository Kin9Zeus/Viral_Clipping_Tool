---
tipo: decision
estado: aceptada
resumen: El repositorio es público con licencia de uso personal; los modelos se descargan al instalar y el estado y las sesiones de cada persona quedan fuera de git.
creado: 2026-12-29
actualizado: 2026-12-29
relacionado:
  - "[[D-0009 Distribución por zip con instalador en un paso]]"
  - "[[D-0010 Actualización por zip con manifiesto de hashes]]"
---

# D-0013 · Repositorio público sin modelos ni bitácora versionados

## Contexto
El proyecto se publica para que cualquiera lo instale y lo use. El repositorio versionaba pesos de modelos de terceros y la bitácora de trabajo.

## Decisión
- `assets/models/` no se versiona: `scripts/setup.mjs` descarga cada modelo de una versión fijada y lo verifica por SHA-256. `update.mjs` nunca borra los ya instalados.
- `Cerebro/Estado actual.md` y `Cerebro/Sesiones/` son de cada persona y están en `.gitignore`; `setup.mjs` crea el estado desde `scripts/template/`.
- Licencia: uso personal gratuito (incluidos canales monetizados); vender, redistribuir o hacer un producto requiere permiso de Devleck.
- La portada (README, `docs/`) no viaja en el zip.

## Consecuencias
- La instalación necesita internet para los modelos, igual que ya la necesitaba para las dependencias.
- La demostración del README es salida del motor sobre escenas sintéticas: nunca se usan videos de terceros en material público.
