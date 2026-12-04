"""Experimentos y metricas (spec 008).

Uso (desde la raiz): python -m backend.scripts.run_experiments --seed 42 --runs 10
Variantes: V0 paleta aleatoria, V1 sistema original (NRC + AG original), V2 sistema nuevo.
Genera en results/: experiments_runs.csv, experiments_summary.csv, experiments_stats.csv,
experiments_worst_cases.csv y, con --dashboard, results/llm_runs.csv.
"""
import argparse
import csv
import random
import statistics
import time
from collections import defaultdict

import numpy as np

from backend.app import container
from backend.app.config import RESULTS_DIR, get_llm_settings, load_dotenv
from backend.app.domain.color_utils import WCAG_AA_NORMAL, contrast_ratio, hsl_to_hex
from backend.app.domain.genetic_palette import (fitness, palette_to_emotion_vector,
                                                random_color, run_genetic_algorithm)
from backend.app.services.perception import perceive
from backend.app.services.roles import assign_roles
from backend.scripts.experiment_cases import all_cases
from backend.scripts.legacy_v1 import run_legacy

PALETTE_SIZE = 5
VARIANTS = ("V0_aleatoria", "V1_original", "V2_nuevo")
RUN_FIELDS = ["case_id", "category", "variant", "seed", "coverage_pct", "coherence", "fitness",
              "aa_pair_pct", "has_aa_pair", "roles_all_aa", "generations", "time_ms"]


def coverage_pct(words: list[str], lexicon: dict, predictor) -> tuple:
    """(cobertura solo lexico = V1, cobertura con modelo = V2) como % de palabras con source != none."""
    def pct(pred) -> float:
        out = perceive(words, lexicon, predictor=pred)["perception"]["words"]
        return 100.0 * sum(w["source"] != "none" for w in out) / len(words)

    return pct(None), pct(predictor)


def palette_aa(hexes: list[str]) -> tuple:
    """(% de pares de la paleta con contraste >= 4.5, hay algun par AA)."""
    ratios = [contrast_ratio(a, b) for i, a in enumerate(hexes) for b in hexes[i + 1:]]
    passing = sum(r >= WCAG_AA_NORMAL for r in ratios)
    return 100.0 * passing / len(ratios), float(passing > 0)


def measure(palette_hsl: list, target_ref: np.ndarray) -> dict:
    hexes = [hsl_to_hex(*c) for c in palette_hsl]
    pct, has_pair = palette_aa(hexes)
    return {"coherence": float(np.dot(palette_to_emotion_vector(palette_hsl), target_ref)),
            "fitness": fitness(palette_hsl, target_ref),
            "aa_pair_pct": pct, "has_aa_pair": has_pair, "hexes": hexes}


def run_v0(seed: int) -> dict:
    rng = random.Random(seed)
    return {"palette_hsl": [random_color(rng) for _ in range(PALETTE_SIZE)],
            "generations_run": 0, "time_ms": 0}


def run_v2(perceived: dict, seed: int) -> dict:
    return run_genetic_algorithm(perceived["target"], palette_size=PALETTE_SIZE, seed=seed,
                                 verbose=False)


def run_case(case: tuple, seeds: list, lexicon: dict, predictor) -> list[dict]:
    case_id, category, words = case
    perceived = perceive(words, lexicon, predictor=predictor)
    target_ref = perceived["target"]  # referencia comun: la mejor percepcion disponible
    cov_v1, cov_v2 = coverage_pct(words, lexicon, predictor)
    rows = []
    for seed in seeds:
        runs = {"V0_aleatoria": run_v0(seed), "V1_original": run_legacy(words, lexicon, PALETTE_SIZE, seed),
                "V2_nuevo": run_v2(perceived, seed)}
        for variant, result in runs.items():
            m = measure(result["palette_hsl"], target_ref)
            roles_ok = ""
            if variant == "V2_nuevo":
                roles_ok = float(assign_roles(m["hexes"], perceived["perception"]["target_vector"]
                                              )["accessibility"]["all_aa"])
            rows.append({"case_id": case_id, "category": category, "variant": variant, "seed": seed,
                         "coverage_pct": cov_v2 if variant == "V2_nuevo" else cov_v1,
                         "coherence": m["coherence"], "fitness": m["fitness"],
                         "aa_pair_pct": m["aa_pair_pct"], "has_aa_pair": m["has_aa_pair"],
                         "roles_all_aa": roles_ok, "generations": result["generations_run"],
                         "time_ms": result["time_ms"]})
    return rows


def mean(rows: list, key: str) -> float:
    values = [float(r[key]) for r in rows if r[key] != ""]
    return statistics.fmean(values) if values else float("nan")


def _fmt(v):
    #4 decimales, pero conserva cifras significativas en valores muy pequenos (p-valores)
    if isinstance(v, float) and v == v and v != 0 and abs(v) < 1e-3:
        return float(f"{v:.3g}")
    return round(v, 4) if isinstance(v, float) else v


def write_csv(path, fields: list, rows: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: _fmt(v) for k, v in row.items()})


def summarize(rows: list) -> list[dict]:
    metrics = ["coverage_pct", "coherence", "fitness", "aa_pair_pct", "has_aa_pair",
               "roles_all_aa", "generations", "time_ms"]
    groups = defaultdict(list)
    for r in rows:
        groups[(r["variant"], "TODAS")].append(r)
        groups[(r["variant"], r["category"])].append(r)
    return [{"variant": v, "category": c, "n": len(g), **{m: mean(g, m) for m in metrics}}
            for (v, c), g in sorted(groups.items())]


def per_case_means(rows: list, variant: str, key: str) -> dict:
    groups = defaultdict(list)
    for r in rows:
        if r["variant"] == variant:
            groups[r["case_id"]].append(float(r[key]))
    return {case: statistics.fmean(v) for case, v in groups.items()}


def significance(rows: list) -> list[dict]:
    """Wilcoxon pareado por caso (medias de las corridas de cada caso), V2 contra V0 y V1."""
    from scipy.stats import wilcoxon
    out = []
    for other in ("V0_aleatoria", "V1_original"):
        for key in ("coherence", "fitness"):
            a, b = per_case_means(rows, "V2_nuevo", key), per_case_means(rows, other, key)
            cases = sorted(a)
            diffs = [a[c] - b[c] for c in cases]
            try:
                p = float(wilcoxon([a[c] for c in cases], [b[c] for c in cases]).pvalue)
            except ValueError:  # todas las diferencias son cero
                p = float("nan")
            out.append({"comparison": f"V2 vs {other}", "metric": key, "n_cases": len(cases),
                        "mean_V2": statistics.fmean(a.values()), "mean_other": statistics.fmean(b.values()),
                        "median_diff": statistics.median(diffs), "wilcoxon_p": p})
    return out


def probable_cause(category: str, words_out: list) -> str:
    if category == "contradictorias":
        return "contradiccion emocional"
    if all(w["source"] == "none" for w in words_out):
        return "palabras sin significado emocional (neutras o desconocidas)"
    if any(w["source"] == "none" for w in words_out):
        return "parte de las palabras no aporta emocion"
    return "anclas color-emocion hechas a mano limitan la coherencia"


def worst_cases(rows: list, lexicon: dict, predictor, top: int = 10) -> list[dict]:
    means = per_case_means(rows, "V2_nuevo", "coherence")
    cases = {c[0]: c for c in all_cases()}
    out = []
    for case_id in sorted(means, key=means.get)[:top]:
        _, category, words = cases[case_id]
        words_out = perceive(words, lexicon, predictor=predictor)["perception"]["words"]
        out.append({"case_id": case_id, "category": category, "words": " ".join(words),
                    "coherence_v2": means[case_id], "probable_cause": probable_cause(category, words_out)})
    return out


def run_dashboard_experiment(cases: list, lexicon: dict, predictor) -> None:
    """Corre el dashboard con cada variante de prompt (registra en results/llm_runs.csv)."""
    from backend.app.config import LLM_RUNS_CSV
    from backend.app.infrastructure.run_log import append_llm_run
    from backend.app.services.dashboard.service import generate_dashboard

    client = container.get_llm_client()
    if client is None:
        print("[dashboard] LLM_PROVIDER no configurado: se omite el experimento del LLM.")
        return
    settings = get_llm_settings()
    for case_id, _, words in cases:
        perceived = perceive(words, lexicon, predictor=predictor)
        res = run_genetic_algorithm(perceived["target"], PALETTE_SIZE, seed=0, verbose=False)
        roles = assign_roles(res["palette_hex"], perceived["perception"]["target_vector"])["roles"]
        roles_hex = {k: v["hex"] for k, v in roles.items()}
        for variant in ("zero_shot", "few_shot"):
            generate_dashboard(roles_hex, words, client, variant, settings.timeout_s,
                               run_logger=lambda row: append_llm_run(LLM_RUNS_CSV, row),
                               total_budget_s=settings.total_budget_s)
        print(f"[dashboard] {case_id} listo", flush=True)
    summarize_llm_runs(LLM_RUNS_CSV)


def summarize_llm_runs(path) -> None:
    """Tasa de dashboards validos al primer intento y final, por variante de prompt."""
    with open(path, encoding="utf-8") as f:
        runs = list(csv.DictReader(f))
    out = []
    for variant in sorted({r["prompt_variant"] for r in runs}):
        group = [r for r in runs if r["prompt_variant"] == variant]
        rate = lambda key: 100.0 * sum(r[key] == "True" for r in group) / len(group)
        out.append({"prompt_variant": variant, "runs": len(group),
                    "valid_first_try_pct": rate("valid_first_try"), "valid_final_pct": rate("valid_final"),
                    "avg_time_s": statistics.fmean(float(r["time_s"]) for r in group),
                    "avg_off_palette": statistics.fmean(float(r["off_palette_colors"] or 0) for r in group)})
        print(out[-1])
    write_csv(RESULTS_DIR / "llm_summary.csv", list(out[0]), out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42, help="semilla base")
    parser.add_argument("--runs", type=int, default=10, help="corridas por caso y variante")
    parser.add_argument("--limit-cases", type=int, default=0, help="usar solo los primeros N casos")
    parser.add_argument("--dashboard", action="store_true", help="tambien evaluar el dashboard con el LLM")
    parser.add_argument("--only-dashboard", action="store_true",
                        help="solo el experimento del dashboard (no repite los de paleta)")
    args = parser.parse_args()

    load_dotenv()
    lexicon, predictor = container.get_lexicon(), container.get_predictor()
    cases = all_cases()[:args.limit_cases or None]
    seeds = [args.seed + i for i in range(args.runs)]
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.only_dashboard:
        run_dashboard_experiment(cases, lexicon, predictor)
        return

    rows, start = [], time.perf_counter()
    for i, case in enumerate(cases, 1):
        rows += run_case(case, seeds, lexicon, predictor)
        print(f"[{i}/{len(cases)}] {case[0]} {case[2]}  ({time.perf_counter() - start:.0f} s)", flush=True)

    write_csv(RESULTS_DIR / "experiments_runs.csv", RUN_FIELDS, rows)
    write_csv(RESULTS_DIR / "experiments_summary.csv",
              ["variant", "category", "n", "coverage_pct", "coherence", "fitness", "aa_pair_pct",
               "has_aa_pair", "roles_all_aa", "generations", "time_ms"], summarize(rows))
    write_csv(RESULTS_DIR / "experiments_stats.csv",
              ["comparison", "metric", "n_cases", "mean_V2", "mean_other", "median_diff", "wilcoxon_p"],
              significance(rows))
    write_csv(RESULTS_DIR / "experiments_worst_cases.csv",
              ["case_id", "category", "words", "coherence_v2", "probable_cause"],
              worst_cases(rows, lexicon, predictor))
    if args.dashboard:
        run_dashboard_experiment(cases, lexicon, predictor)
    print("Listo. Resultados en", RESULTS_DIR)


if __name__ == "__main__":
    main()
