"""Modelo emocional del dominio: las 8 emociones de Plutchik/NRC y utilidades de texto."""
import unicodedata

import numpy as np

EMOTIONS = ["anger", "anticipation", "disgust", "fear", "joy", "sadness", "surprise", "trust"]
EMOTION_INDEX = {e: i for i, e in enumerate(EMOTIONS)}

NEUTRAL_VALUE = 0.01  # valor con el que se marca una palabra del lexico sin emociones


def is_neutral(vec: np.ndarray) -> bool:
    #True si la palabra esta en el lexico pero no tiene ninguna emocion asociada
    return float(np.max(vec)) <= NEUTRAL_VALUE + 1e-9


def normalize_text(text: str) -> str:
    #elimina acentos, tildes y convierte a minusculas
    text = unicodedata.normalize('NFD', text)
    text = "".join([c for c in text if unicodedata.category(c) != 'Mn'])
    return text.lower().strip()
