"""Entrena y evalua clasificadores palabra -> emociones (spec 003).

Uso (desde la raiz): python -m backend.scripts.train_classifier --seed 42
Genera results/classifier_metrics.csv, graficas en results/ y models/emotion_clf.joblib.
"""
import argparse
import csv
import os

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (cohen_kappa_score, confusion_matrix, f1_score,
                             matthews_corrcoef, roc_auc_score, roc_curve)
from sklearn.model_selection import train_test_split
from sklearn.multiclass import OneVsRestClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier

from backend.app.config import LEXICON_PATH as _LEXICON, RESULTS_DIR as _RESULTS
from backend.app.domain.emotions import EMOTIONS, is_neutral
from backend.app.infrastructure.embeddings import SentenceEmbedder, load_or_build_embeddings
from backend.app.infrastructure.emotion_model import MODEL_PATH, predict_proba_matrix
from backend.app.infrastructure.nrc_loader import load_lexicon

LEXICON_PATH = str(_LEXICON)
RESULTS_DIR = str(_RESULTS)
THRESHOLD_GRID = np.arange(0.05, 0.96, 0.05)
BASELINES = ("baseline_mayoritaria", "baseline_estratificada")


# --- Datos -------------------------------------------------------------------

def build_dataset(lexicon: dict) -> tuple:
    """(palabras, etiquetas binarias (n, 8)). Las palabras neutras tienen todo en 0."""
    words = sorted(lexicon)
    labels = np.zeros((len(words), len(EMOTIONS)), dtype=int)
    for i, word in enumerate(words):
        vec = lexicon[word]
        if not is_neutral(vec):
            labels[i] = (vec >= 0.5).astype(int)
    return words, labels


def stratification_key(labels: np.ndarray) -> np.ndarray:
    """Clave de estratificacion multietiqueta: la emocion activa mas rara (o -1 si ninguna)."""
    freq = labels.sum(axis=0)
    keys = np.full(len(labels), -1)
    for i, row in enumerate(labels):
        active = np.flatnonzero(row)
        if len(active):
            keys[i] = active[np.argmin(freq[active])]
    return keys


def split_dataset(labels: np.ndarray, seed: int) -> tuple:
    """Particion estratificada 70/15/15. Devuelve indices (train, val, test)."""
    idx = np.arange(len(labels))
    keys = stratification_key(labels)
    train, rest = train_test_split(idx, test_size=0.30, random_state=seed, stratify=keys)
    val, test = train_test_split(rest, test_size=0.50, random_state=seed, stratify=keys[rest])
    return train, val, test


# --- Modelos -----------------------------------------------------------------

def make_models(seed: int) -> dict:
    return {
        "baseline_mayoritaria": OneVsRestClassifier(DummyClassifier(strategy="prior")),
        "baseline_estratificada": OneVsRestClassifier(
            DummyClassifier(strategy="stratified", random_state=seed)),
        "regresion_logistica": OneVsRestClassifier(
            LogisticRegression(C=1.0, class_weight="balanced", max_iter=2000, random_state=seed)),
        "mlp": MLPClassifier(hidden_layer_sizes=(128,), alpha=1e-3, early_stopping=True,
                             max_iter=300, random_state=seed),
        "knn_coseno": OneVsRestClassifier(
            KNeighborsClassifier(n_neighbors=15, metric="cosine", weights="distance",
                                 algorithm="brute")),
    }


def tune_thresholds(y_true: np.ndarray, probs: np.ndarray) -> np.ndarray:
    """Umbral por emocion que maximiza F1 en validacion."""
    thresholds = []
    for j in range(y_true.shape[1]):
        scores = [f1_score(y_true[:, j], probs[:, j] >= t, zero_division=0) for t in THRESHOLD_GRID]
        thresholds.append(THRESHOLD_GRID[int(np.argmax(scores))])
    return np.array(thresholds)


# --- Metricas ----------------------------------------------------------------

def binary_metrics(y_true: np.ndarray, probs: np.ndarray, threshold: float) -> dict:
    """Metricas de una etiqueta binaria (matriz de confusion incluida)."""
    pred = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    div = lambda a, b: float(a / b) if b else 0.0
    return {
        "tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp),
        "accuracy": div(tp + tn, tp + tn + fp + fn),
        "sensitivity": div(tp, tp + fn),
        "specificity": div(tn, tn + fp),
        "precision": div(tp, tp + fp),
        "f1": f1_score(y_true, pred, zero_division=0),
        "auc": float(roc_auc_score(y_true, probs)),
        "mcc": float(matthews_corrcoef(y_true, pred)),
        "kappa": float(cohen_kappa_score(y_true, pred)),
    }


def evaluate(y_true: np.ndarray, probs: np.ndarray, thresholds: np.ndarray) -> dict:
    """Metricas por emocion + promedio macro + micro (sobre todas las decisiones)."""
    rows = {e: binary_metrics(y_true[:, j], probs[:, j], thresholds[j])
            for j, e in enumerate(EMOTIONS)}
    metric_names = [k for k in next(iter(rows.values())) if k not in ("tn", "fp", "fn", "tp")]
    rows["macro"] = {m: float(np.mean([rows[e][m] for e in EMOTIONS])) for m in metric_names}
    micro = binary_metrics(y_true.ravel(), probs.ravel(), 0.5)  # confusion global
    pred_micro = (probs >= thresholds).astype(int)
    micro_cm = confusion_matrix(y_true.ravel(), pred_micro.ravel(), labels=[0, 1]).ravel()
    micro.update(dict(zip(("tn", "fp", "fn", "tp"), map(int, micro_cm))))
    micro["f1"] = float(f1_score(y_true.ravel(), pred_micro.ravel(), zero_division=0))
    micro["mcc"] = float(matthews_corrcoef(y_true.ravel(), pred_micro.ravel()))
    micro["kappa"] = float(cohen_kappa_score(y_true.ravel(), pred_micro.ravel()))
    rows["micro"] = micro
    return rows


# --- Salidas -----------------------------------------------------------------

def write_metrics_csv(path: str, all_results: dict) -> None:
    fields = ["model", "scope", "tn", "fp", "fn", "tp", "accuracy", "sensitivity",
              "specificity", "precision", "f1", "auc", "mcc", "kappa"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for model, rows in all_results.items():
            for scope, metrics in rows.items():
                row = {"model": model, "scope": scope}
                row.update({k: (round(v, 4) if isinstance(v, float) else v)
                            for k, v in metrics.items() if k in fields})
                writer.writerow(row)


def write_label_distribution(path: str, labels: np.ndarray, splits: dict) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["emotion", "positives_total", "pct_total"] + [f"pct_{s}" for s in splits])
        for j, e in enumerate(EMOTIONS):
            writer.writerow([e, int(labels[:, j].sum()), round(labels[:, j].mean() * 100, 2)]
                            + [round(labels[idx, j].mean() * 100, 2) for idx in splits.values()])


def plot_confusion_and_roc(name: str, y_true: np.ndarray, probs: np.ndarray,
                           thresholds: np.ndarray, results_dir: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(2, 4, figsize=(14, 6))
    for j, (ax, e) in enumerate(zip(axes.ravel(), EMOTIONS)):
        cm = confusion_matrix(y_true[:, j], probs[:, j] >= thresholds[j], labels=[0, 1])
        ax.imshow(cm, cmap="Blues")
        ax.set_title(e)
        ax.set_xticks([0, 1], ["pred 0", "pred 1"])
        ax.set_yticks([0, 1], ["real 0", "real 1"])
        for (r, c), v in np.ndenumerate(cm):
            ax.text(c, r, str(v), ha="center", va="center",
                    color="white" if v > cm.max() / 2 else "black")
    fig.suptitle(f"Matrices de confusion por emocion ({name}, prueba)")
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "confusion_matrices.png"), dpi=120)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 5))
    for j, e in enumerate(EMOTIONS):
        fpr, tpr, _ = roc_curve(y_true[:, j], probs[:, j])
        ax.plot(fpr, tpr, label=f"{e} (AUC={roc_auc_score(y_true[:, j], probs[:, j]):.2f})")
    ax.plot([0, 1], [0, 1], "k--", lw=1)
    ax.set(xlabel="Tasa de falsos positivos", ylabel="Sensibilidad",
           title=f"Curvas ROC ({name}, prueba)")
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(os.path.join(results_dir, "roc_curves.png"), dpi=120)
    plt.close(fig)


# --- Flujo principal ---------------------------------------------------------

def run(seed: int, embedder=None, results_dir: str = RESULTS_DIR,
        model_path: str = MODEL_PATH, lexicon_path: str = LEXICON_PATH) -> dict:
    os.makedirs(results_dir, exist_ok=True)
    os.makedirs(os.path.dirname(model_path), exist_ok=True)
    embedder = embedder or SentenceEmbedder()

    words, labels = build_dataset(load_lexicon(lexicon_path))
    features = load_or_build_embeddings(words, embedder)
    train, val, test = split_dataset(labels, seed)
    write_label_distribution(os.path.join(results_dir, "label_distribution.csv"), labels,
                             {"train": train, "val": val, "test": test})

    fitted, val_f1, test_results, thresholds = {}, {}, {}, {}
    for name, model in make_models(seed).items():
        model.fit(features[train], labels[train])
        val_probs = predict_proba_matrix(model, features[val])
        thr = np.full(len(EMOTIONS), 0.5) if name in BASELINES else tune_thresholds(labels[val], val_probs)
        val_f1[name] = evaluate(labels[val], val_probs, thr)["macro"]["f1"]
        test_probs = predict_proba_matrix(model, features[test])
        test_results[name] = evaluate(labels[test], test_probs, thr)
        fitted[name], thresholds[name] = model, thr
        print(f"{name:24s} val F1-macro={val_f1[name]:.3f}  test F1-macro="
              f"{test_results[name]['macro']['f1']:.3f}  MCC={test_results[name]['macro']['mcc']:.3f}")

    best = max((n for n in fitted if n not in BASELINES), key=lambda n: val_f1[n])
    write_metrics_csv(os.path.join(results_dir, "classifier_metrics.csv"), test_results)
    best_probs = predict_proba_matrix(fitted[best], features[test])
    plot_confusion_and_roc(best, labels[test], best_probs, thresholds[best], results_dir)
    joblib.dump({"estimator": fitted[best], "name": best, "thresholds": thresholds[best],
                 "emotions": list(EMOTIONS), "embedding_model": getattr(embedder, "model_name", None),
                 "seed": seed}, model_path)
    print(f"Mejor modelo (por F1-macro en validacion): {best} -> {model_path}")
    return {"best": best, "test": test_results, "val_f1": val_f1}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    run(parser.parse_args().seed)
