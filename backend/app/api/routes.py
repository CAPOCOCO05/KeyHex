"""Capa HTTP: valida la entrada, llama al servicio y serializa. Sin logica de negocio."""
from functools import partial

from flask import Blueprint, jsonify, request

from backend.app import container
from backend.app.api.validation import (ValidationError, validate_dashboard_request,
                                        validate_palette_request)
from backend.app.config import LLM_RUNS_CSV, get_llm_settings
from backend.app.domain.emotions import EMOTIONS
from backend.app.infrastructure.run_log import append_llm_run
from backend.app.services.dashboard.service import generate_dashboard
from backend.app.services.palette_service import build_palette_response

api = Blueprint("api", __name__)


@api.route("/api/palette", methods=["POST"])
def generate_palette():
    try:
        params = validate_palette_request(request.get_json(silent=True))
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    response = build_palette_response(
        params, container.get_lexicon(), predictor=container.get_predictor(),
        llm_client=container.get_llm_client(), llm_settings=get_llm_settings())
    return jsonify(response)


@api.route("/api/dashboard", methods=["POST"])
def dashboard():
    """Dashboard de muestra para unos roles. `use_llm=false` devuelve al instante la plantilla."""
    try:
        params = validate_dashboard_request(request.get_json(silent=True))
    except ValidationError as exc:
        return jsonify({"error": str(exc)}), 400
    settings = get_llm_settings()
    client = container.get_llm_client() if params["use_llm"] else None
    return jsonify(generate_dashboard(
        params["roles"], params["words"], client, settings.prompt_variant, settings.timeout_s,
        run_logger=partial(append_llm_run, LLM_RUNS_CSV), total_budget_s=settings.total_budget_s))


@api.route("/api/emotions", methods=["GET"])
def list_emotions():
    #Devuelve la lista de emociones y el tamaño del lexico actual
    return jsonify({"emotions": EMOTIONS, "lexicon_size": len(container.get_lexicon())})


@api.route("/api/health", methods=["GET"])
@api.route("/health", methods=["GET"])
def health():
    settings = get_llm_settings()
    return jsonify({
        "status": "ok",
        "lexicon_loaded": len(container.get_lexicon()) > 0,
        "classifier_loaded": container.classifier_loaded(),
        "llm_available": container.get_llm_client() is not None,
        "llm_provider": settings.provider,
    })
