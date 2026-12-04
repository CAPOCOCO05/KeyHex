# 008 · Experimentos, métricas y validación

**Responsable:** D (coordina) + todos · Cubre los puntos 5, 6 y 7 del profesor.

## Casos de prueba (≥ 30 conjuntos de palabras)
| Categoría | Ejemplos | ¿Qué prueba? |
|---|---|---|
| Emoción fuerte | terror, oscuridad · alegría, fiesta | Caso fácil, referencia |
| Dominio de software | banco, finanzas · hospital, citas | Uso real del público objetivo |
| Abstractas / neutras | sistema, gestión, datos | Debilidad conocida del NRC |
| Fuera del léxico | sostenible, minimalista, gamer | Aporte de embeddings |
| Contradictorias | calma, peligro | Robustez |
| Ruido | errores de ortografía, inglés | Robustez |

## Variantes a comparar
- **V0:** paleta aleatoria (línea base).
- **V1:** sistema de bioinspirado tal cual (NRC + AG original).
- **V2:** sistema nuevo completo (embeddings + clasificador + AG corregido + roles).
- Cada caso se corre 10 veces con semillas distintas.

## Métricas
1. **Clasificador (003):** F1-macro, MCC, kappa, AUC, matrices de confusión.
2. **Cobertura semántica:** % de palabras con `source ≠ none` (V1 vs V2).
3. **Coherencia emocional:** similitud coseno entre `target_vector` y el vector de la paleta.
4. **Accesibilidad:** % de pares de texto que cumplen AA.
5. **Optimizador:** fitness final, generaciones hasta converger, tiempo.
6. **Dashboard (006):** % válido al primer intento, colores fuera de paleta, tiempo.
7. **Usuarios:** 15 a 20 estudiantes. Prueba ciega V0 vs V2 para 3 temas: "¿qué paleta representa mejor el tema?" (escala Likert 1 a 5) + cuestionario SUS sobre la herramienta. Reportar medias y una prueba estadística (Wilcoxon).

## Análisis de fallos (punto 7)
- Clasificar los peores 10 casos por causa (palabra neutra, contradicción, alucinación del LLM, contraste imposible).
- Proponer mejoras: retroalimentación del usuario como "crítico" de un agente que aprende (Clase 4), aprender las anclas color-emoción con datos, soporte de frases completas, etc.

## Entregables
- `results/*.csv` con todas las corridas, `notebooks/analisis.ipynb` con tablas y gráficas listas para el reporte.

## Criterios de aceptación
- [x] Un solo comando (`python run_experiments.py --seed 42`) regenera todos los CSV. _(`python -m backend.scripts.run_experiments --seed 42`)_
- [ ] Cada métrica tiene una tabla o gráfica y un párrafo de interpretación en el borrador del reporte.
