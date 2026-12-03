"""Percepcion: palabras clave -> vector emocional (spec 002).

Orden de fuentes por palabra:
1. `lexicon`: esta en el NRC con alguna emocion.
2. `model`: embedding + clasificador (003), si la confianza >= tau.
3. `none`: no aporta vector (sin modelo, o confianza baja).
"""
import logging

import numpy as np

from backend.app.domain.emotions import EMOTIONS, is_neutral, normalize_text

logger = logging.getLogger(__name__)

DEFAULT_TAU = 0.3  # umbral de confianza del modelo (spec 002 §4)
UNIFORM_WARNING = ("Ninguna palabra aporto significado emocional; "
                   "se uso una distribucion emocional uniforme.")
NO_MODEL_WARNING = ("El clasificador no esta disponible; solo se usaron palabras del lexico.")


def _round_vector(vec) -> list[float]:
    return [round(float(x), 4) for x in vec]


def _lexicon_entry(normalized: str, lexicon: dict) -> dict | None:
    vec = lexicon.get(normalized)
    if vec is None or is_neutral(vec):
        return None
    return {"word": normalized, "source": "lexicon", "vector": _round_vector(vec)}


def _model_entry(normalized: str, prediction: dict | None, tau: float) -> dict:
    if prediction is None:
        return {"word": normalized, "source": "none", "vector": [0.0] * len(EMOTIONS)}
    confidence = round(float(prediction["confidence"]), 4)
    if confidence < tau:
        return {"word": normalized, "source": "none",
                "vector": [0.0] * len(EMOTIONS), "confidence": confidence}
    return {"word": normalized, "source": "model",
            "vector": _round_vector(prediction["vector"]), "confidence": confidence}


def _predict_missing(words: list[str], predictor, warnings: list[str]) -> dict:
    """Pide al clasificador las palabras sin lexico. Si falla, degrada sin romper."""
    if not words or predictor is None:
        if words:
            warnings.append(NO_MODEL_WARNING)
        return {}
    try:
        return dict(zip(words, predictor.predict(words)))
    except Exception as exc:  # degradacion elegante: no se silencia, se registra y se avisa
        logger.warning("Fallo el clasificador de emociones: %s", exc)
        warnings.append(NO_MODEL_WARNING)
        return {}


def perceive(words: list[str], lexicon: dict, predictor=None, tau: float = DEFAULT_TAU) -> dict:
    """Convierte palabras en el bloque `perception` del contrato 001.

    Solo las palabras con source != 'none' entran al promedio normalizado.
    Si ninguna aporta, el vector objetivo es uniforme y se agrega una advertencia.
    """
    normalized = [normalize_text(w) for w in words]
    entries = {w: _lexicon_entry(w, lexicon) for w in dict.fromkeys(normalized)}
    warnings: list[str] = []

    missing = [w for w, entry in entries.items() if entry is None]
    predictions = _predict_missing(missing, predictor, warnings)
    for w in missing:
        entries[w] = _model_entry(w, predictions.get(w), tau)

    perceived = [entries[w] for w in normalized]
    contributing = [np.array(p["vector"]) for p in perceived if p["source"] != "none"]
    if contributing:
        combined = np.mean(contributing, axis=0)
        target = combined / np.linalg.norm(combined)
    else:
        target = np.ones(len(EMOTIONS)) / np.sqrt(len(EMOTIONS))
        warnings.append(UNIFORM_WARNING)

    return {
        "perception": {"words": perceived, "target_vector": _round_vector(target),
                       "emotions": list(EMOTIONS)},
        "target": target,
        "warnings": warnings,
    }
