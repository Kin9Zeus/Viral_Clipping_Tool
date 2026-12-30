---
tipo: conocimiento
estado: vigente
resumen: Un directo IRL de 61 min en chino e inglés con muchas personas exigió transcripción multilingüe, ocultar palabras CJK en subtítulos en inglés y corregir un fallo del detector de hablante.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[LR-ASD resuelve el hablante activo en planos con varias personas]]"
  - "[[Pipeline de clipping]]"
---

# Directos con varios idiomas y varias personas (IRL en China)

Prueba con un archivo local (61 min, 720p/60 fps, 1,5 GB) de un directo IRL en un pueblo de Guizhou: gente hablando chino y el protagonista en inglés.

- **Idioma:** con `language=auto` Whisper detecta el de los primeros 30 s (chino) y transcribe todo como chino, destrozando el inglés. Solución: `multilingual=True` cuando el idioma es automático (detecta por tramo). Resultado mezclado, con el chino palabra a palabra.
- **Subtítulos:** si el perfil no es CJK, `captions.py` descarta las palabras CJK para que no aparezcan ideogramas en subtítulos en inglés.
- **Fallo corregido en `asd.py`:** si faltaban fotogramas de cara al inicio de una ventana, `np.stack` fallaba («all input arrays must have the same shape»); se rellena con el primer recorte disponible.
- **Tiempos (CPU, small):** transcripción ≈ 17 min para 61 min (≈0,28×, más lento que en inglés); render 26-61 s por clip de ~20 s (el ASD añade ~15-30 s).
- **Calidad del resultado:** los dos clips con muchas personas cayeron en escena completa (`fit_blur`, 24 % de certeza); en un directo caótico con cámara en mano el ASD rara vez está seguro. El clip con una persona dominante se recortó siguiendo a Speed. La transcripción en directos así es ruidosa; la selección de momentos es más difícil que en una charla.
- Un archivo local copia el video a `workspace/` (1,5 GB); se puede borrar tras renderizar.
