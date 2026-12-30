---
tipo: decision
estado: aceptada
resumen: Cada clip se revisa al terminar con mediciones sobre el MP4 final; si el recorte pierde la cara el motor vuelve solo a la escena completa, y las barras negras se recortan antes de encuadrar.
creado: 2026-12-20
actualizado: 2026-12-20
relacionado:
  - "[[Funcionalidad Revisión automática de clips]]"
  - "[[Casos de video que pueden romper el encuadre]]"
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
---

# D-0011 · Revisar cada clip y volver a un encuadre seguro

## Contexto
El motor se probó con una persona hablando a cámara y se comprobaba el resultado mirando un fotograma a mano. El primer stream de juego real (cámara del streamer sobre GTA 6) salió mal sin que nada lo avisara: el patrón era «el motor supone un tipo de video y no mide el resultado». Quien instala con el zip no puede enseñarnos sus fallos.

## Decisión
- **Medir el MP4 final, no lo que el motor creyó hacer** (`engine/clipper/qa.py`): tamaño, duración, imagen negra, imagen congelada, silencio al inicio, sonoridad (LUFS) y, en planos de una persona, si la cara se ve y si los subtítulos la tapan. Resultado en `manifest.json` y `resumen.md`, con una hoja de contacto de 6 fotogramas por clip.
- **Respaldo seguro solo donde el riesgo es claro:** en `layout.mode: auto`, si el recorte `fill` perdió la cara (visible en <35 % de las muestras aunque el seguimiento la vio en ≥50 %), se re-exporta con `fit_blur`. Se desactiva con `layout.safe_fallback: false`. La revisión nunca tumba un clip bueno: si falla, se registra y se sigue.
- **Barras negras fuera antes de encuadrar** (`engine/clipper/scene.py`): `cropdetect` en cinco instantes y unión de rectángulos (una escena oscura no recorta de más); el resto del pipeline trabaja con el tamaño recortado, y un vertical metido en un cuadro 16:9 pasa a `native`. Se desactiva con `layout.crop_bars: false`.
- **Autodiagnóstico** (`clipper selftest`): videos sintéticos para barras, vertical con barras laterales, juego con cámara a mano y un clip defectuoso; el CI lo ejecuta en macOS y Ubuntu.

## Alternativas descartadas
- **Cambiar a otro encuadre ante cualquier aviso:** el aviso de subtítulos sobre la cara depende del estilo elegido por la persona; solo se avisa, no se cambia.
- **Clasificador de tipos de video con modelo propio:** hoy las señales existentes (caras, cámara fija, ASD) ya deciden el encuadre; se registra el motivo en el resumen. Se reabre si aparecen tipos que esas señales no distinguen.
- **Detectar subtítulos ya quemados en el original:** necesita OCR; pendiente ([[Casos de video que pueden romper el encuadre]]).

## Consecuencias
- Cada clip cuesta unos segundos más (un paso de análisis y 8 fotogramas por detector); un respaldo vuelve a exportar el clip.
- La detección de caras reales no se puede probar con videos sintéticos: la protege la revisión de cada clip.
- Cada fallo nuevo del mundo real debe volverse un caso en `engine/clipper/selftest.py`.
