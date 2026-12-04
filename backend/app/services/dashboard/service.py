"""Caso de uso: generar el dashboard de muestra (spec 006).

Flujo: prompt -> LLM -> validar/sanear -> (un reintento con los errores) -> plantilla fija.
"""
import time

from backend.app.infrastructure.llm_client import LLMError
from backend.app.services.dashboard.fallback import render_fallback
from backend.app.services.dashboard.prompt import build_prompt
from backend.app.services.dashboard.validator import extract_html, validate_dashboard

TOTAL_BUDGET_S = 35.0  # por defecto, deja margen para cumplir "flujo completo < 40 s con LLM"


def _result(status, html, provider, violations, message=None) -> dict:
    out = {"status": status, "html": html, "provider": provider, "violations": violations}
    if message:
        out["message"] = message
    return out


def _attempt(client, prompt: str, allowed: list[str], roles_hex: dict, timeout: float) -> tuple:
    """Una llamada al LLM. Devuelve (validacion|None, tokens, mensaje_de_error|None)."""
    try:
        response = client.generate(prompt, timeout)
    except LLMError as exc:
        return None, None, str(exc)
    return validate_dashboard(extract_html(response.text), allowed, roles_hex), response.tokens, None


def generate_dashboard(roles_hex: dict, words: list[str], client, variant: str = "zero_shot",
                       timeout_s: float = 30.0, run_logger=None,
                       clock=time.monotonic, total_budget_s: float = TOTAL_BUDGET_S) -> dict:
    """Devuelve el bloque `dashboard` del contrato 001. Nunca lanza por fallos del LLM."""
    if client is None:
        return _result("fallback", render_fallback(roles_hex, words), None, [],
                       "LLM no configurado; se muestra la plantilla fija.")

    allowed, start = list(roles_hex.values()), clock()
    errors, attempts, tokens, valid_first, validation, llm_error = None, 0, 0, False, None, None
    while attempts < 2:
        remaining = total_budget_s - (clock() - start)
        if attempts and remaining < 5:
            break
        attempts += 1
        prompt = build_prompt(roles_hex, words, variant, errors)
        validation, used, llm_error = _attempt(client, prompt, allowed, roles_hex,
                                               min(timeout_s, remaining))
        tokens += used or 0
        if llm_error or validation.valid:
            valid_first = attempts == 1 and validation is not None and validation.valid
            break
        errors = validation.violations

    elapsed = clock() - start
    ok = validation is not None and validation.valid
    violations = [llm_error] if llm_error else (validation.violations if validation else [])
    if run_logger:
        run_logger({"provider": client.name, "prompt_variant": variant, "valid_first_try": valid_first,
                    "valid_final": ok, "attempts": attempts,
                    "off_palette_colors": len(validation.off_palette) if validation else "",
                    "missing_components": len(validation.missing_components) if validation else "",
                    "time_s": round(elapsed, 2), "tokens": tokens or "",
                    "status": "ok" if ok else "fallback"})
    if ok:
        return _result("ok", validation.html, client.name, [])
    return _result("fallback", render_fallback(roles_hex, words), client.name, violations,
                   "El dashboard del LLM no paso la validacion; se muestra la plantilla fija.")
