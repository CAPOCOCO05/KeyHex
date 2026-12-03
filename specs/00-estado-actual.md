# Estado actual del código (proyecto de Cómputo Bioinspirado)

Carpeta revisada: `PF/` (app.py, nrc_loader.py, genetic_palette.py, static/app.js, templates/index.html, Spanish-NRC-EmoLex.txt).

## Qué hace hoy
| Archivo | Función |
|---|---|
| `app.py` | Flask. `POST /api/palette` recibe `words`, `palette_size`, `generations`; devuelve `palette` (HEX), `palette_hsl`, `fitness`, `time_ms`. También `GET /api/emotions` y `GET /health`. |
| `nrc_loader.py` | Carga el NRC en español (14,154 filas, 11,250 palabras únicas), normaliza acentos y promedia los vectores de 8 emociones por palabra. Convierte la lista de palabras en un vector normalizado. |
| `genetic_palette.py` | AG: población 80, 300 generaciones, torneo k=7, cruce uniforme por color, mutación gaussiana en H/S/L, elitismo 2. Mapea color→emoción con 13 "anclas" definidas a mano. Fitness = 0.6·similitud coseno + 0.2·variedad de tono + bono de contraste de luminosidad − penalización por colores sucios. |
| `static/app.js` | Chips de palabras, llamada a la API, muestra la paleta y variaciones monocromáticas. |

## Lo que se reutiliza
- Toda la estructura Flask y el frontend.
- Lectura y normalización del NRC (sirve como **dataset etiquetado** para el clasificador de 003).
- El AG completo, con ajustes (spec 004).

## Problemas detectados (entran como tareas)
1. **Cobertura baja del léxico.** Solo 4,454 de 14,154 filas (≈31 %) tienen alguna emoción. Las palabras sin emoción reciben un vector uniforme de 0.01 y cuentan como "encontradas", lo que diluye el promedio. Las palabras que no están en el léxico se ignoran. → Lo resuelve 002/003.
2. **Anclas color-emoción hechas a mano** sin fuente citada. → Justificarlas con literatura o aprenderlas (004).
3. **Variedad de tono mal medida.** `np.var(hues)` no es circular: 350° y 10° parecen muy distintos cuando son casi iguales. → Usar distancia circular (004).
4. **No se mide contraste real.** El bono de luminosidad no equivale a contraste WCAG. → 004/005.
5. **No hay semilla.** Los resultados no se pueden repetir, lo que impide experimentar. → 004.
6. **`fitness_history` se calcula pero no se devuelve.** Se necesita para la gráfica de convergencia. → 001/007.
7. **Validación incompleta.** `palette_size` puede ser 0 o negativo; `int()` sobre texto truncaría con error 500. → 007.
8. **Riesgo XSS menor en el frontend.** Las palabras se insertan con `innerHTML`. → 007.
9. **Sin pruebas, sin `requirements.txt`, import sin uso (`from unittest import result`).** → 007.
10. **Tiempo de 8 a 15 s por paleta.** → 004 fija una meta de tiempo.
