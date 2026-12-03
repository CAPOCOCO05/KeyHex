"""Predictor palabra -> vector de emociones usando el clasificador de la spec 003."""
import os

import joblib
import numpy as np

from backend.app.config import CLASSIFIER_PATH
from backend.app.domain.emotions import EMOTIONS
from backend.app.infrastructure.embeddings import SentenceEmbedder

MODEL_PATH = str(CLASSIFIER_PATH)


def predict_proba_matrix(estimator, features: np.ndarray) -> np.ndarray:
    """Probabilidades (n, n_emociones) para cualquier estimador multietiqueta de sklearn."""
    proba = estimator.predict_proba(features)
    if isinstance(proba, list):  # algunos estimadores devuelven una lista por etiqueta
        proba = np.column_stack([p[:, 1] if p.shape[1] > 1 else np.zeros(len(p)) for p in proba])
    return np.asarray(proba, dtype=float)


class EmotionPredictor:
    """Embedding + clasificador. `embed` es un callable lista[str] -> matriz (n, d)."""

    def __init__(self, embed, estimator, emotions: list[str] | None = None):
        self.embed = embed
        self.estimator = estimator
        self.emotions = list(emotions or EMOTIONS)

    def predict(self, words: list[str]) -> list[dict]:
        """Por palabra: {'vector': probabilidades por emocion, 'confidence': max(vector)}."""
        if not words:
            return []
        probs = predict_proba_matrix(self.estimator, self.embed(words))
        return [{"vector": row, "confidence": float(row.max())} for row in probs]


def classifier_available(path: str = MODEL_PATH) -> bool:
    return os.path.exists(path)


def load_predictor(path: str = MODEL_PATH, embedder=None) -> EmotionPredictor:
    """Carga el clasificador guardado por train_classifier.py. Lanza FileNotFoundError."""
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"No se encontro el clasificador en {path}. Ejecuta: python train_classifier.py --seed 42")
    bundle = joblib.load(path)
    embedder = embedder or SentenceEmbedder(bundle.get("embedding_model"))
    return EmotionPredictor(embedder, bundle["estimator"], bundle.get("emotions"))
