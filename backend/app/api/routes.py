"""Capa HTTP: valida la entrada, llama al servicio y serializa. Sin logica de negocio."""
from flask import Blueprint, jsonify, request

from backend.app import container
from backend.app.api.validation import ValidationError, validate_palette_request
from backend.app.config import get_llm_settings
from backend.app.domain.emotions import EMOTIONS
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
