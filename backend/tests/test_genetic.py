import numpy as np
from backend.app.domain.genetic_palette import (FitnessWeights, contrast_score, fitness, hue_variety,
                             run_genetic_algorithm)

TARGET = np.array([0, 0.2, 0, 0, 0.3, 0, 0.1, 0.9])
TARGET = TARGET / np.linalg.norm(TARGET)


def run(seed, **kw):
    return run_genetic_algorithm(TARGET, palette_size=5, seed=seed, verbose=False, **kw)


def test_misma_semilla_misma_paleta():
    a, b = run(7), run(7)
    assert a["palette_hex"] == b["palette_hex"]
    assert a["fitness_history"] == b["fitness_history"]


def test_semillas_distintas_dan_paletas_distintas():
    assert run(1)["palette_hex"] != run(2)["palette_hex"]


def test_hue_variety_usa_distancia_circular():
    near = hue_variety([(350, 50, 50), (10, 50, 50)])
    far = hue_variety([(0, 50, 50), (180, 50, 50)])
    assert near < 0.2
    assert far == 1.0


def test_contrast_score_premia_claro_oscuro():
    low = contrast_score([(200, 50, 50), (210, 50, 52)])
    high = contrast_score([(200, 50, 10), (200, 50, 95)])
    assert low < 0.5 and high == 1.0


def test_pesos_configurables():
    ind = [(0, 60, 30), (120, 60, 60), (240, 60, 90)]
    only_variety = FitnessWeights(w_emocion=0, w_variedad=1, w_contraste=0, w_suciedad=0)
    assert fitness(ind, TARGET, only_variety) == hue_variety(ind)


def test_devuelve_historial_y_generaciones():
    r = run(3)
    assert r["generations_run"] == len(r["fitness_history"])
    assert r["generations_run"] <= 300
    assert r["time_ms"] >= 0


def test_parada_temprana_antes_del_maximo():
    assert run(3)["generations_run"] < 300


def test_sin_parada_temprana_corre_todo():
    r = run(3, generations=40, patience=10_000)
    assert r["generations_run"] == 40


def test_tiempo_medio_menor_a_4s():
    times = [run(s)["time_ms"] for s in range(3)]
    assert sum(times) / len(times) < 4000


def test_vector_emocional_vectorizado_equivale_al_color_por_color():
    import random
    from backend.app.domain.genetic_palette import (hsl_to_emotion_vector, palette_to_emotion_vector,
                                                    random_color)
    rng = random.Random(3)
    for _ in range(50):
        pal = [random_color(rng) for _ in range(5)]
        expected = np.mean([hsl_to_emotion_vector(*c) for c in pal], axis=0)
        expected /= np.linalg.norm(expected)
        assert np.allclose(expected, palette_to_emotion_vector(pal))
