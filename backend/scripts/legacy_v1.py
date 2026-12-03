"""V1 = sistema de Computo Bioinspirado tal cual (spec 008): NRC + AG original.

Reproduce el fitness original (varianza de tono no circular, bono de luminosidad, sin
contraste WCAG) y la percepcion original (palabras neutras cuentan como encontradas y las
desconocidas se ignoran). Sin parada temprana: siempre 300 generaciones.
"""
import contextlib
import io

import numpy as np

from backend.app.domain.genetic_palette import palette_to_emotion_vector, run_genetic_algorithm
from backend.app.infrastructure.nrc_loader import words_to_emotion_vector


def legacy_fitness(individual: list, target: np.ndarray) -> float:
    emotional_score = float(np.dot(palette_to_emotion_vector(individual), target))
    variety_score = min(np.var([c[0] for c in individual]) / 10000, 1.0)
    muddy_penalty = sum(0.1 for _, s, l in individual if s < 30 and (l < 25 or l > 78))
    lightness = [c[2] for c in individual]
    contrast_bonus = (max(lightness) - min(lightness)) / 100 * 0.2
    return max(0, emotional_score * 0.6 + variety_score * 0.2 + contrast_bonus - muddy_penalty)


def legacy_target(words: list[str], lexicon: dict) -> np.ndarray:
    with contextlib.redirect_stdout(io.StringIO()):  # la funcion original imprime
        return words_to_emotion_vector(words, lexicon)


def run_legacy(words: list[str], lexicon: dict, palette_size: int, seed: int) -> dict:
    return run_genetic_algorithm(
        legacy_target(words, lexicon), palette_size=palette_size, generations=300, verbose=False,
        seed=seed, fitness_fn=legacy_fitness, patience=10**9)
