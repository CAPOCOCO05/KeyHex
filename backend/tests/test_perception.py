import os

import numpy as np
import pytest

from backend.app.infrastructure.emotion_model import EmotionPredictor
from backend.app.domain.emotions import EMOTIONS, NEUTRAL_VALUE
from backend.app.services.perception import DEFAULT_TAU, perceive

JOY = np.array([0, 0, 0, 0, 1.0, 0, 0, 0])
LEXICON = {
    "alegria": JOY,
    "sostenible": np.full(8, NEUTRAL_VALUE),  # en el lexico pero neutra
}


class FakePredictor:
    """Predictor falso: devuelve vectores fijos por palabra, sin torch ni sklearn."""

    def __init__(self, table):
        self.table, self.calls = table, []

    def predict(self, words):
        self.calls.append(list(words))
        return [self.table.get(w, {"vector": np.full(8, 0.05), "confidence": 0.05}) for w in words]


TRUST = np.array([0, 0.1, 0, 0, 0.2, 0, 0, 0.8])
PREDICTOR = FakePredictor({"sostenible": {"vector": TRUST, "confidence": 0.8}})


def test_palabra_del_lexico_usa_lexico_y_joy_es_maxima():
    out = perceive(["alegría"], LEXICON)
    word = out["perception"]["words"][0]
    assert word["source"] == "lexicon"
    assert EMOTIONS[int(np.argmax(word["vector"]))] == "joy"


def test_palabra_neutra_usa_modelo_con_vector_no_uniforme():
    out = perceive(["sostenible"], LEXICON, predictor=PREDICTOR)
    word = out["perception"]["words"][0]
    assert word["source"] == "model" and word["confidence"] == 0.8
    assert len(set(word["vector"])) > 1


def test_palabra_fuera_del_lexico_usa_modelo():
    pred = FakePredictor({"gamer": {"vector": JOY, "confidence": 0.9}})
    assert perceive(["gamer"], LEXICON, predictor=pred)["perception"]["words"][0]["source"] == "model"


def test_confianza_baja_marca_none_y_no_aporta():
    out = perceive(["alegria", "zzzxqj"], LEXICON, predictor=PREDICTOR)
    junk = out["perception"]["words"][1]
    assert junk["source"] == "none" and junk["confidence"] < DEFAULT_TAU
    assert out["perception"]["target_vector"][EMOTIONS.index("joy")] == 1.0


def test_umbral_tau_es_configurable():
    pred = FakePredictor({"gamer": {"vector": JOY, "confidence": 0.2}})
    assert perceive(["gamer"], LEXICON, pred)["perception"]["words"][0]["source"] == "none"
    assert perceive(["gamer"], LEXICON, pred, tau=0.1)["perception"]["words"][0]["source"] == "model"


def test_sin_predictor_degrada_a_solo_lexico_con_aviso():
    out = perceive(["alegria", "sostenible"], LEXICON)
    sources = [w["source"] for w in out["perception"]["words"]]
    assert sources == ["lexicon", "none"]
    assert any("clasificador" in w for w in out["warnings"])


def test_si_el_predictor_falla_no_rompe():
    class Broken:
        def predict(self, words):
            raise RuntimeError("sin modelo")

    out = perceive(["sostenible"], LEXICON, predictor=Broken())
    assert out["perception"]["words"][0]["source"] == "none"
    assert out["warnings"]


def test_todo_none_da_distribucion_uniforme_y_aviso():
    out = perceive(["zzzxqj"], LEXICON, predictor=PREDICTOR)
    assert len(set(out["perception"]["target_vector"])) == 1
    assert any("uniforme" in w for w in out["warnings"])


def test_solo_se_llama_al_modelo_una_vez_con_las_palabras_faltantes():
    pred = FakePredictor({})
    perceive(["alegria", "gamer", "gamer", "fintech"], LEXICON, predictor=pred)
    assert pred.calls == [["gamer", "fintech"]]


def test_vector_objetivo_normalizado():
    out = perceive(["alegria", "sostenible"], LEXICON, predictor=PREDICTOR)
    assert np.linalg.norm(out["target"]) == pytest.approx(1.0)


@pytest.mark.skipif(
    bool(os.environ.get("CI")) or not __import__(
        "backend.app.infrastructure.emotion_model", fromlist=["x"]).classifier_available(),
    reason="requiere el clasificador y descargar el modelo de embeddings (se omite en CI)")
def test_integracion_modelo_real_sostenible_y_tiempo():
    import time
    from backend.app import container
    from backend.app.infrastructure.emotion_model import load_predictor

    LEXICON = container.get_lexicon()

    predictor = load_predictor()
    perceive(["calentar"], LEXICON, predictor)  # carga del modelo fuera de la medicion
    start = time.perf_counter()
    out = perceive(["sostenible", "gamer", "fintech", "moderno", "juvenil"], LEXICON, predictor)
    assert (time.perf_counter() - start) < 0.3
    sost = out["perception"]["words"][0]
    assert sost["source"] == "model" and len(set(sost["vector"])) > 1
