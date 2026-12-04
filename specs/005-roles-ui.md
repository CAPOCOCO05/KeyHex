# 005 · Asignación de roles de interfaz

**Responsable:** B · **Temas:** agente basado en utilidad, reglas simbólicas (paradigma híbrido)

## Objetivo
Decir qué color usar para cada elemento: `primary` (botones principales), `secondary`, `accent` (alertas, enlaces), `background`, `surface` (tarjetas), `text`, `text_on_primary`.

## Comportamiento
1. Generar candidatos: los colores de la paleta y, para fondos y texto, variantes muy claras u oscuras del mismo tono (no colores nuevos).
2. Puntuar cada asignación completa con:
   - contraste WCAG de `text` vs `background`, `text` vs `surface` y `text_on_primary` vs `primary` (restricción dura ≥ 4.5:1);
   - afinidad emocional del `primary` con la emoción dominante del `target_vector`;
   - separación perceptual entre `primary` y `accent`.
3. Elegir la asignación de mayor utilidad (búsqueda exhaustiva: el espacio es pequeño).
4. Generar una razón corta en español por rol (`reason`) a partir de reglas, sin LLM.
5. Respetar `mode: light | dark`.

## Criterios de aceptación
- [x] En los 30 casos de 008, el 100 % de los pares de texto cumple AA o la respuesta marca `all_aa=false` con explicación. _(90 de 90 corridas con `all_aa=true`)_
- [x] Ningún `hex` en `roles` está fuera de la paleta o de sus variantes de tono. _(`tests/test_roles.py`)_
- [x] Prueba con una paleta conocida produce la asignación esperada.
