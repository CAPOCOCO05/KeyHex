"""Embeddings de palabras (spec 002).

El modelo de sentence-transformers se carga de forma perezosa: importar este
modulo no arrastra torch hasta que se necesita un embedding real.
"""
import json
import os

import numpy as np

DEFAULT_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"
from backend.app.config import EMBEDDINGS_NPY, EMBEDDING_WORDS_JSON

EMBEDDINGS_NPY = str(EMBEDDINGS_NPY)
EMBEDDING_WORDS_JSON = str(EMBEDDING_WORDS_JSON)


class SentenceEmbedder:
    """Callable: lista de textos -> matriz (n, d) de embeddings normalizados (L2)."""

    def __init__(self, model_name: str | None = None):
        self.model_name = model_name or os.environ.get("EMBEDDING_MODEL", DEFAULT_MODEL)
        self._model = None

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer  # import perezoso
            self._model = SentenceTransformer(self.model_name)
        return self._model

    def __call__(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.zeros((0, 0), dtype=np.float32)
        return self._load().encode(list(texts), normalize_embeddings=True,
                                   show_progress_bar=False).astype(np.float32)


def load_or_build_embeddings(words: list[str], embedder, npy_path: str = EMBEDDINGS_NPY,
                             words_path: str = EMBEDDING_WORDS_JSON) -> np.ndarray:
    """Devuelve los embeddings de `words`, usando la cache en disco si coincide la lista."""
    if os.path.exists(npy_path) and os.path.exists(words_path):
        with open(words_path, encoding="utf-8") as f:
            cached_words = json.load(f)
        if cached_words == words:
            return np.load(npy_path)

    chunks = [embedder(words[i:i + 512]) for i in range(0, len(words), 512)]
    matrix = np.vstack(chunks)
    os.makedirs(os.path.dirname(npy_path), exist_ok=True)
    np.save(npy_path, matrix)
    with open(words_path, "w", encoding="utf-8") as f:
        json.dump(words, f, ensure_ascii=False)
    return matrix
