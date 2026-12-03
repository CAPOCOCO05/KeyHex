"""Cobertura semantica (spec 002 / 008): % de palabras con source != 'none'.

Uso (desde la raiz): python -m backend.scripts.measure_coverage  -> imprime la linea base (solo lexico) y el sistema con modelo,
y guarda results/coverage.csv.
"""
import csv
import os
import time

from backend.app import container
from backend.app.config import DATA_DIR, RESULTS_DIR
from backend.app.services.perception import perceive

WORDS_PATH = str(DATA_DIR / "project_words_es.txt")
OUT_PATH = str(RESULTS_DIR / "coverage.csv")


def coverage(words: list[str], predictor) -> tuple:
    words_out = perceive(words, container.get_lexicon(), predictor=predictor)["perception"]["words"]
    covered = sum(w["source"] != "none" for w in words_out)
    return 100.0 * covered / len(words), words_out


def main() -> None:
    with open(WORDS_PATH, encoding="utf-8") as f:
        words = [line.strip() for line in f if line.strip()]
    predictor = container.get_predictor()
    base_pct, _ = coverage(words, None)
    start = time.perf_counter()
    full_pct, detail = coverage(words, predictor)
    elapsed = time.perf_counter() - start
    print(f"Palabras: {len(words)}")
    print(f"Cobertura solo lexico (V1): {base_pct:.1f} %")
    print(f"Cobertura con modelo  (V2): {full_pct:.1f} %  ({elapsed:.2f} s)")
    with open(OUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["word", "source", "confidence"])
        writer.writerows([[w["word"], w["source"], w.get("confidence", "")] for w in detail])
        writer.writerow([])
        writer.writerow(["coverage_lexicon_only_pct", round(base_pct, 1)])
        writer.writerow(["coverage_with_model_pct", round(full_pct, 1)])


if __name__ == "__main__":
    main()
