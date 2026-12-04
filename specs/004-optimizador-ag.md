# 004 · Optimizador genético (refactor)

**Responsable:** B · **Temas:** algoritmos evolutivos (Clase 5), función de utilidad del agente (Clase 4)

## Objetivo
Conservar el AG de `genetic_palette.py` como optimizador de la utilidad del agente, corrigiendo sus fallas y añadiendo accesibilidad.

## Cambios
1. Aceptar `seed` y usar un generador propio (`random.Random(seed)`, `np.random.default_rng(seed)`).
2. Variedad de tono con **distancia circular** (mínima distancia angular entre pares), no `np.var`.
3. Agregar término de **accesibilidad**: proporción de pares (más claro, más oscuro) con contraste ≥ 4.5:1 según la fórmula WCAG de luminancia relativa.
4. Pesos de la utilidad configurables y documentados: `w_emocion`, `w_variedad`, `w_contraste`, `w_suciedad`. Valores iniciales 0.55 / 0.15 / 0.25 / penalización.
5. **Parada temprana:** detener si el mejor fitness no mejora más de 0.001 en 30 generaciones.
6. Devolver `fitness_history` y `generations_run`.
7. Justificar o citar las 13 anclas color-emoción; si no hay fuente, decirlo en el reporte como limitación.

## Criterios de aceptación
- [x] Misma semilla y misma entrada → misma paleta (prueba automática). _(`tests/test_genetic.py`)_
- [x] `hue_variety([(350,..),(10,..)])` es baja; `hue_variety([(0,..),(180,..)])` es alta.
- [x] Tiempo medio < 4 s para 5 colores (hoy 8 a 15 s). _(≈1–4 s según la carga de la máquina; medir con calma en 008)_
- [x] En 30 corridas, el fitness final medio supera al de una paleta aleatoria con diferencia significativa (lo mide 008). _(V2 0.86 vs. V0 0.71, Wilcoxon p < 0.001, 30 casos × 3 semillas; `results/experiments_stats.csv`)_
