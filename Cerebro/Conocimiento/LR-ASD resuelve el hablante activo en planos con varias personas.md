---
tipo: conocimiento
estado: vigente
resumen: LR-ASD (ONNX, CPU) identifica al hablante entre varias caras donde fallaron la boca, el movimiento corporal y la diarización; se integró con respaldo de escena completa si no hay certeza.
creado: 2026-12-17
actualizado: 2026-12-17
relacionado:
  - "[[El hablante activo por movimiento de boca no es fiable en planos abiertos]]"
  - "[[D-0007 Reencuadre con YuNet y cámara virtual con zona muerta]]"
  - "[[Funcionalidad Reencuadre 9x16 con seguimiento]]"
---

# LR-ASD resuelve el hablante activo en planos con varias personas

Investigación del 2026-12-17 con un panel CC-BY de la Linux Foundation (planos abiertos de 3-4 personas, caras de ~100 px, micrófonos delante de la boca).

## Lo que no funcionó
| Intento | Resultado |
| --- | --- |
| Movimiento de boca (diferencia o desviación del ROI) | Eligió a la persona equivocada gran parte del tiempo; correlación con el audio ≈ 0 |
| Energía de movimiento corporal por voz | 1 acierto de 3 (quien más gesticula gana) |
| Diarización por voz sola (`sherpa-onnx` + pyannote + `wespeaker_en_voxceleb_CAM++`) | Separa muy bien las voces y sus turnos (0,16× tiempo real), pero no dice a qué cara pertenece cada una; `nemo_en_titanet_small` partía a una persona en dos |

## Lo que sí: LR-ASD
- Modelo audiovisual de hablante activo (Liao et al., MIT) en **tres ONNX** (`audio_frontend`, `visual_frontend`, `av_backend`, 3,3 MB). Entrada: recorte de 112×112 px en gris centrado en la boca a 25 fps + MFCC de 13 coeficientes (25 ms / 10 ms). Salida: puntuación por fotograma, calibrada (≈ +1 a +2 si esa cara habla, negativa si no).
- Se usa con las caras y puntos de YuNet; no se usa el paquete que los distribuye.
- **Resultados** (ventanas de 10 s, tramo con una oradora principal): 21/21 correctas, también la moderadora de los primeros 10 s. Tramo con cambio de hablante: cada hablante seguro (puntuación > 1) correcto; un turno con la oradora girada y el micrófono bajo quedó con puntuaciones débiles (≈ −0,3…+0,3) → «no lo sé».
- **Render de punta a punta:** clip de 57 s con cambio de oradora a hombre: cobertura 80 %, 1 cambio, la cámara corta al hombre de azul y lo sigue; clip con turno ambiguo: cobertura 37 % → escena completa (`fit_blur`), sin adivinar.
- **Coste en CPU (8 hilos):** ≈ 0,8× la duración del clip (decodificar a 25 fps y detectar caras domina; la inferencia son ~15 s por minuto). Solo se ejecuta cuando hay varias personas a la vez.

## Cómo está en el motor
`engine/clipper/asd.py` (+ `mfcc.py`, MFCC en NumPy idéntico a `python_speech_features`, diferencia 0,0). Búsqueda óptima (Viterbi) sobre las puntuaciones con un estado «nadie con seguridad» (umbral 0,35) y coste de cambio; cambios = corte directo. Si la cobertura es < 60 % en `auto` → escena completa. Con `layout.mode: fill` se usa mejor esfuerzo.

## Procedencia y licencias (revisar antes de redistribuir)
- Los ONNX vienen del paquete PyPI `deeptalk-asd` 0.3.2.post1 (código MIT, autor huyyxy; pesos de LR-ASD «MIT» según su README, afinados con TalkSet). `scripts/setup.mjs` los descarga de Hugging Face con la revisión fijada por commit y verifica el SHA-256. El paquete **no se instaló en el proyecto**: se probó en un entorno aislado (se instaló solo con ruedas salvo `python_speech_features`, de código fuente) y se descartó su dependencia InspireFace (pesos de uso no comercial).
- Pendiente: confirmar que los datos de entrenamiento de los pesos permiten uso comercial.

## Limitaciones
Probado solo con este panel y en inglés; un hablante de espaldas, de perfil o con la boca tapada baja la puntuación. No se probó un podcast de cámaras alternas ni videos de más de 10 min con muchos turnos.
