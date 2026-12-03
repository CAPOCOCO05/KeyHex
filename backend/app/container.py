"""Contenedor de dependencias: crea (una sola vez y bajo demanda) los recursos pesados.

Las capas superiores piden aqui el lexico, el clasificador o el cliente LLM; en las
pruebas se reemplazan estas funciones para no depender de torch ni de la red.
"""
import logging
import threading

from backend.app.config import LEXICON_PATH, get_llm_settings
from backend.app.infrastructure.emotion_model import classifier_available, load_predictor
from backend.app.infrastructure.llm_client import build_client
from backend.app.infrastructure.nrc_loader import load_lexicon

logger = logging.getLogger(__name__)

_lexicon = None
_predictor = None
_predictor_error = None
_predictor_lock = threading.Lock()


def get_lexicon() -> dict:
    global _lexicon
    if _lexicon is None:
        _lexicon = load_lexicon(spanish_path=str(LEXICON_PATH))
        logger.info("Lexico NRC cargado: %d palabras", len(_lexicon))
    return _lexicon


def get_predictor():
    """Clasificador de emociones. None si no existe o fallo (degradacion elegante)."""
    global _predictor, _predictor_error
    with _predictor_lock:  # evita cargar el modelo dos veces si llegan peticiones en paralelo
        if _predictor is None and _predictor_error is None and classifier_available():
            try:
                _predictor = load_predictor()
            except Exception as exc:  # se registra el motivo; el sistema sigue solo con el lexico
                _predictor_error = str(exc)
                logger.warning("No se pudo cargar el clasificador: %s", exc)
    return _predictor


def classifier_loaded() -> bool:
    return classifier_available() and _predictor_error is None


def get_llm_client():
    """Cliente del LLM segun .env. None si LLM_PROVIDER=none (se usara la plantilla fija)."""
    return build_client(get_llm_settings())


def warm_up_async() -> threading.Thread:
    """Carga el clasificador y el modelo de embeddings en segundo plano.

    Evita que la primera peticion pague la carga en frio (decenas de segundos).
    """
    def _warm():
        predictor = get_predictor()
        if predictor is not None:
            predictor.predict(["calentamiento"])
            logger.info("Clasificador precalentado")

    thread = threading.Thread(target=_warm, name="warm-up", daemon=True)
    thread.start()
    return thread
