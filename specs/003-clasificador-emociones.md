# 003 · Clasificador palabra → emociones

**Responsable:** A · **Temas:** aprendizaje supervisado (Clase 5), métricas de clasificación (Clase 7)

## Objetivo
Entrenar un modelo que, dado el embedding de una palabra, prediga sus emociones. Es el componente que aporta las **métricas de clasificación** que pide el punto 6.

## Datos
- Fuente: `Spanish-NRC-EmoLex.txt` (ya está en el proyecto). Las etiquetas son las 8 emociones (0/1 cada una): problema **multietiqueta**.
- Entrada: embedding de la palabra en español (de 002).
- Partición estratificada 70/15/15 (train/val/test) con semilla fija. Se reporta el desbalance por emoción.

## Modelos a comparar (mínimo 3)
1. Línea base: clase mayoritaria / aleatorio estratificado.
2. Regresión logística one-vs-rest.
3. Red neuronal pequeña (MLP de 1 a 2 capas ocultas).
4. (Opcional) k-NN por similitud coseno con las palabras del léxico.

## Métricas (Clase 7)
Por emoción y promediadas (macro y micro):
- Matriz de confusión, exactitud, sensibilidad, especificidad, precisión, F1.
- ROC y AUC.
- MCC y kappa de Cohen (útiles por el desbalance).

## Criterios de aceptación
- [x] Script `train_classifier.py --seed 42` reproduce los mismos números. _(dos corridas dan CSV idéntico)_
- [x] Tabla comparativa de modelos en `results/classifier_metrics.csv`.
- [x] Gráficas: matrices de confusión por emoción y curvas ROC. _(`results/confusion_matrices.png`, `results/roc_curves.png`)_
- [x] El mejor modelo supera a la línea base en F1-macro y MCC en el conjunto de prueba. _(regresión logística: F1-macro 0.33, MCC 0.28 vs. línea base 0.06 / -0.01)_
- [x] El modelo se guarda en `models/emotion_clf.joblib` y 002 lo carga.
