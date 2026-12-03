import pytest

from backend.scripts import run_experiments as rx
from backend.scripts.experiment_cases import CASES, all_cases
from backend.scripts.legacy_v1 import legacy_fitness


def test_hay_30_casos_en_6_categorias():
    assert len(all_cases()) == 30 and len(CASES) == 6
    assert len({c[0] for c in all_cases()}) == 30


def test_palette_aa_blanco_negro():
    pct, has = rx.palette_aa(["#ffffff", "#000000", "#fefefe"])
    assert has == 1.0 and pct == pytest.approx(200 / 3, abs=0.1)  # 2 de 3 pares (blanco/negro y negro/casi blanco)
    assert rx.palette_aa(["#777777", "#787878"]) == (0.0, 0.0)


def _rows(v2_better=True):
    rows = []
    for i in range(12):
        for variant, base in (("V0_aleatoria", 0.5), ("V2_nuevo", 0.5 + (0.2 if v2_better else 0) + i * 0.001)):
            rows.append({"case_id": f"c{i}", "category": "x", "variant": variant, "seed": 0,
                         "coherence": base + i * 0.001 * (variant == "V0_aleatoria"), "fitness": base,
                         "coverage_pct": 50, "aa_pair_pct": 10, "has_aa_pair": 1, "roles_all_aa": "",
                         "generations": 1, "time_ms": 1})
    return rows


def test_summarize_agrupa_por_variante_y_categoria():
    out = {(r["variant"], r["category"]): r for r in rx.summarize(_rows())}
    assert out[("V2_nuevo", "TODAS")]["n"] == 12 and out[("V0_aleatoria", "x")]["fitness"] == pytest.approx(0.5)


def test_wilcoxon_detecta_diferencia_significativa(monkeypatch):
    rows = _rows() + [dict(r, variant="V1_original") for r in _rows() if r["variant"] == "V0_aleatoria"]
    stats = {(s["comparison"], s["metric"]): s for s in rx.significance(rows)}
    s = stats[("V2 vs V0_aleatoria", "coherence")]
    assert s["wilcoxon_p"] < 0.01 and s["median_diff"] > 0.1


def test_causa_probable():
    none, ok = {"source": "none"}, {"source": "lexicon"}
    assert "contradiccion" in rx.probable_cause("contradictorias", [ok])
    assert "sin significado" in rx.probable_cause("abstractas", [none, none])
    assert "no aporta" in rx.probable_cause("abstractas", [none, ok])


def test_fitness_original_usa_varianza_no_circular():
    # 350 y 10 grados: el fitness original los ve muy distintos (el defecto documentado en 00-estado-actual)
    near = [(350, 50, 40), (10, 50, 40)]
    far = [(0, 50, 40), (180, 50, 40)]
    import numpy as np
    target = np.ones(8) / np.sqrt(8)
    assert legacy_fitness(near, target) > legacy_fitness(far, target) - 0.2
