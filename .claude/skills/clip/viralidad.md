# Rúbrica de viralidad para clips cortos

Úsala para puntuar (0-100) cada candidato. Pondera con los criterios 1-5 del perfil (`selection.criteria`): lo que el usuario marcó con 5 pesa el doble; lo marcado con 1, la mitad.

## Qué hace que un clip funcione (en orden de importancia)
1. **Gancho en los primeros 3 s (30 %)** — la primera frase debe ser una afirmación fuerte, una pregunta, una cifra, una contradicción o una promesa. Si empieza con «Entonces…», «Y como te decía…», «Bueno…» o un pronombre sin referente («eso es lo que…»), es un mal inicio: busca una frase anterior/posterior que sí abra, o descarta.
2. **Autocontenido (20 %)** — se entiende sin haber visto el resto del video. Si necesita contexto, ¿se puede dar en una frase dentro del clip? Si no, descarta.
3. **Arco con remate (20 %)** — tesis → desarrollo → pago (remate, giro, conclusión citable, chiste). Termina **en** el pago o apenas después; jamás a media idea ni con relleno posterior.
4. **Emoción o valor (15 %)** — humor genuino, sorpresa, indignación sana, vulnerabilidad, un dato contraintuitivo, un consejo accionable concreto. Lo genérico («hay que esforzarse») no vale.
5. **Compartibilidad (10 %)** — frase citable, opinión que invita a comentar o a etiquetar a alguien, polémica sana (sin ataques personales ni desinformación).
6. **Ritmo y presencia (5 %)** — habla con energía, cara visible, sin larguísimas pausas ni muletillas continuas.

## Señales extra del motor
- `heat` alto = mucha gente rebobinó ahí (de lo más fiables); un pico fuera de los candidatos merece revisión manual.
- `energía` y `pal/s` altas suelen acompañar a momentos intensos; no sustituyen al contenido.
- `hook` heurístico solo mira la primera frase: tú juzgas el sentido.

## Descartar sin dudar
Saludos e intros, presentaciones de invitados, avisos de patrocinio, «suscríbete», logística («ahora vamos a ver la pantalla»), preguntas del entrevistador sin respuesta dentro del clip, historias que se explican en otro tramo, contenido que depende de imagen que no se ve, información personal sensible de terceros, discurso de odio, afirmaciones médicas/financieras peligrosas presentadas como hecho.

## Cómo cortar
- `from`: la frase que mejor abre. Si la frase previa da el contexto imprescindible, inclúyela; si estorba, empieza después.
- `to`: la frase del remate. Respeta la duración del perfil (`clip_length.min–max`); lo ideal es el `target`.
- El motor añade un colchón de 0,12 s al inicio y 0,35 s al final y quita pausas largas según el perfil.
- Variedad: no entregues cinco clips del mismo minuto ni de la misma idea; reparte temas y tonos (uno de humor, uno de insight, uno de historia…).

## Título, gancho y textos
- **Gancho en pantalla (`hook`)**: ≤ 7 palabras, promete o provoca, no resume. Estilos: *curiosidad* («La palabra que gana guerras»), *afirmación audaz* («Nadie te enseña esto»), *pregunta* («¿Por qué fallan los líderes?»), *historia* («Mi peor decisión en el Cuerpo de Marines»).
- **Título (`title`)**: ≤ 70 caracteres, palabras que la gente buscaría, sin clickbait que el clip no cumpla.
- **Descripción**: 1-2 frases + llamada a la acción del perfil si existe. **Hashtags**: 3-5, una mezcla de nicho y generales.
- Cumple lo prometido: un gancho que el clip no paga hunde la retención.

## Puntuación orientativa
90-100: lo publicarías ya, sin dudar · 75-89: sólido · 60-74: aceptable si faltan clips · <60: no lo incluyas.
