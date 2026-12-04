"""Caso de uso principal: palabras -> percepcion -> paleta (AG) -> roles -> dashboard.

No conoce HTTP ni archivos: recibe sus dependencias por parametro.
"""
from functools import partial

from backend.app.config import LLM_RUNS_CSV
from backend.app.domain.genetic_palette import run_genetic_algorithm
from backend.app.infrastructure.run_log import append_llm_run
from backend.app.services.dashboard.service import generate_dashboard
from backend.app.services.perception import perceive
from backend.app.services.roles import assign_roles


def _palette_block(result: dict) -> list[dict]:
    return [{"hex": hex_, "hsl": [round(h), round(s), round(l)]}
            for hex_, (h, s, l) in zip(result["palette_hex"], result["palette_hsl"])]


def _optimizer_block(result: dict) -> dict:
    return {
        "fitness": round(float(result["best_fitness"]), 4),
        "fitness_history": [round(float(f), 4) for f in result["fitness_history"]],
        "generations_run": result["generations_run"],
        "time_ms": result["time_ms"],
    }


def _dashboard_block(params: dict, roles: dict, llm_client, llm_settings) -> dict:
    if not params["generate_dashboard"]:
        return {"status": "skipped", "html": None, "provider": None, "violations": []}
    roles_hex = {role: info["hex"] for role, info in roles.items()}
    variant = llm_settings.prompt_variant if llm_settings else "zero_shot"
    timeout = llm_settings.timeout_s if llm_settings else 30.0
    budget = llm_settings.total_budget_s if llm_settings else 35.0
    return generate_dashboard(roles_hex, params["words"], llm_client, variant, timeout,
                              run_logger=partial(append_llm_run, LLM_RUNS_CSV), total_budget_s=budget)


def build_palette_response(params: dict, lexicon: dict, predictor=None,
                           llm_client=None, llm_settings=None) -> dict:
    """Ejecuta el flujo completo y arma la respuesta del contrato 001."""
    perceived = perceive(params["words"], lexicon, predictor=predictor)
    result = run_genetic_algorithm(
        target_vector=perceived["target"],
        palette_size=params["palette_size"],
        generations=params["generations"],
        verbose=False,
        seed=params["seed"],
    )
    assigned = assign_roles(result["palette_hex"], perceived["perception"]["target_vector"],
                            params["mode"])
    return {
        "perception": perceived["perception"],
        "palette": _palette_block(result),
        "roles": assigned["roles"],
        "accessibility": assigned["accessibility"],
        "optimizer": _optimizer_block(result),
        "dashboard": _dashboard_block(params, assigned["roles"], llm_client, llm_settings),
        "warnings": perceived["warnings"],
    }
