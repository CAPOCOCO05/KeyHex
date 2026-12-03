"""Pruebas del pipeline de 003 con embeddings sinteticos (sin torch ni red)."""
import numpy as np
import pytest

import backend.scripts.train_classifier as tc
from backend.app.infrastructure.emotion_model import EmotionPredictor, predict_proba_matrix
from backend.app.domain.emotions import EMOTIONS, NEUTRAL_VALUE

RNG = np.random.default_rng(0)


def fake_lexicon(n=1200):
    """Lexico sintetico: cada emocion depende de una direccion del embedding."""
    lex = {}
    for i in range(n):
        vec = np.zeros(8)
        active = RNG.choice(8, size=RNG.integers(0, 3), replace=False)
        vec[active] = 1.0
        lex[f"w{i:05d}"] = vec if len(active) else np.full(8, NEUTRAL_VALUE)
    return lex


class FakeEmbedder:
    """Embedding que codifica las etiquetas del lexico (con ruido) para que sea aprendible."""
    model_name = "fake"

    def __init__(self, lexicon):
        self.lexicon = lexicon

    def __call__(self, words):
        out = []
        for w in words:
            vec = self.lexicon.get(w, np.zeros(8))
            base = np.where(vec > NEUTRAL_VALUE, vec, 0.0)
            noise = np.random.default_rng(abs(hash(w)) % 2**32).normal(0, 0.3, 24)
            out.append(np.concatenate([base * 2, noise[:16]]))
        return np.array(out, dtype=np.float32)


@pytest.fixture()
def dataset():
    return tc.build_dataset(fake_lexicon())


def test_dataset_neutras_son_cero(dataset):
    words, labels = dataset
    assert labels.shape == (len(words), 8)
    assert labels.sum(axis=1).min() == 0


def test_particion_70_15_15_estratificada_y_reproducible(dataset):
    _, labels = dataset
    a, b = tc.split_dataset(labels, 42), tc.split_dataset(labels, 42)
    assert all((x == y).all() for x, y in zip(a, b))
    train, val, test = a
    n = len(labels)
    assert abs(len(train) / n - 0.70) < 0.02 and abs(len(val) / n - 0.15) < 0.02
    assert len(set(train) & set(test)) == 0 and len(set(train) & set(val)) == 0
    for j in range(8):  # proporciones parecidas entre train y test
        assert abs(labels[train, j].mean() - labels[test, j].mean()) < 0.04


def test_metricas_valores_conocidos():
    y = np.array([1, 1, 0, 0, 0, 0, 1, 0])
    probs = np.array([0.9, 0.8, 0.7, 0.1, 0.2, 0.1, 0.4, 0.3])
    m = tc.binary_metrics(y, probs, 0.5)
    assert (m["tp"], m["fp"], m["fn"], m["tn"]) == (2, 1, 1, 4)
    assert m["sensitivity"] == pytest.approx(2 / 3)
    assert m["specificity"] == pytest.approx(4 / 5)
    assert m["precision"] == pytest.approx(2 / 3)
    assert m["f1"] == pytest.approx(2 / 3)
    assert m["accuracy"] == pytest.approx(6 / 8)
    assert m["auc"] > 0.9


def test_modelo_supera_linea_base_y_es_reproducible(tmp_path):
    lex = fake_lexicon()
    path = tmp_path / "lex.txt"
    path.write_text("header\n" + "\n".join(
        "x\t" + "\t".join("0" for _ in range(10)) + f"\t{w}" for w in lex), encoding="utf-8")
    kwargs = dict(embedder=FakeEmbedder(lex), results_dir=str(tmp_path / "res"),
                  model_path=str(tmp_path / "m" / "clf.joblib"))

    # el lexico sintetico se inyecta directamente para no depender del formato del archivo
    tc.load_lexicon = lambda _path: lex
    tc.load_or_build_embeddings = lambda words, embedder, **kw: embedder(words)
    first = tc.run(42, **kwargs)
    second = tc.run(42, **kwargs)

    base, best = first["test"]["baseline_estratificada"]["macro"], first["test"][first["best"]]["macro"]
    assert best["f1"] > base["f1"] and best["mcc"] > base["mcc"]
    assert first["test"] == second["test"]
    assert (tmp_path / "res" / "classifier_metrics.csv").exists()
    assert (tmp_path / "res" / "confusion_matrices.png").exists()
    assert (tmp_path / "res" / "roc_curves.png").exists()
    assert (tmp_path / "m" / "clf.joblib").exists()


def test_predictor_devuelve_probabilidades_y_confianza():
    class Est:
        def predict_proba(self, X):
            return np.tile(np.linspace(0.1, 0.8, 8), (len(X), 1))

    pred = EmotionPredictor(lambda words: np.zeros((len(words), 4)), Est())
    out = pred.predict(["a", "b"])
    assert len(out) == 2 and out[0]["confidence"] == pytest.approx(0.8)
    assert pred.predict([]) == []


def test_predict_proba_matrix_acepta_lista_por_etiqueta():
    class ListEst:
        def predict_proba(self, X):
            return [np.column_stack([np.full(len(X), 0.7), np.full(len(X), 0.3)]) for _ in EMOTIONS]

    m = predict_proba_matrix(ListEst(), np.zeros((3, 2)))
    assert m.shape == (3, 8) and np.allclose(m, 0.3)
