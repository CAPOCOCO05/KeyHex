# 002 · Percepción semántica (embeddings)

**Responsable:** A · **Temas:** tokens, embeddings, word2vec (Clases 9 y 10)

## Problema
El sistema actual ignora las palabras que no están en el NRC y trata como "neutras" el 69 % de las que sí están. Palabras comunes en proyectos de software ("sostenible", "fintech", "minimalista") no aportan nada.

## Comportamiento esperado
1. Normalizar cada palabra (minúsculas, sin acentos, sin espacios sobrantes). Reutilizar `normalize_text`.
2. Si la palabra está en el NRC **con alguna emoción**, usar ese vector (`source: "lexicon"`).
3. Si no está, o está pero es neutra, obtener su **embedding** y pedir al clasificador de 003 el vector de emociones (`source: "model"`, con `confidence`).
4. Si la confianza es menor que el umbral `τ` (configurable, inicial 0.3), marcar `source: "none"`.
5. Combinar las palabras con `source ≠ none` en un promedio normalizado (igual que hoy). Si ninguna aporta, usar distribución uniforme y avisarlo en la respuesta.

## Decisiones
- Modelo de embeddings: multilingüe de `sentence-transformers` (permite palabras en inglés y frases cortas). Alternativa más ligera: fastText español.
- Los embeddings del léxico se precalculan una vez y se guardan en `data/embeddings.npy`.

## Criterios de aceptación
- [x] `perceive(["alegría"])` devuelve `source="lexicon"` y `joy` como emoción máxima. _(`tests/test_perception.py`)_
- [x] `perceive(["sostenible"])` devuelve `source="model"` con un vector no uniforme. _(prueba de integración con el modelo real)_
- [x] Cobertura: sobre una lista de 50 palabras típicas de proyectos estudiantiles, al menos 90 % obtienen `source ≠ none` (hoy es mucho menor; medirlo como línea base). _(solo léxico 24 % → con modelo 96 %; `python measure_coverage.py`, `results/coverage.csv`)_
- [x] Tiempo de percepción < 300 ms para 5 palabras con el modelo ya cargado. _(≈40 ms)_
