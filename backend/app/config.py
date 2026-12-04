"""Configuracion central: rutas y variables de entorno (.env, nunca con llaves en el repo)."""
import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BACKEND_DIR.parent
DATA_DIR = BACKEND_DIR / "data"
MODELS_DIR = BACKEND_DIR / "models"
RESULTS_DIR = ROOT_DIR / "results"
FRONTEND_DIR = ROOT_DIR / "frontend"
TEMPLATES_DIR = BACKEND_DIR / "app" / "templates"

LEXICON_PATH = DATA_DIR / "Spanish-NRC-EmoLex.txt"
EMBEDDINGS_NPY = DATA_DIR / "embeddings.npy"
EMBEDDING_WORDS_JSON = DATA_DIR / "embedding_words.json"
CLASSIFIER_PATH = MODELS_DIR / "emotion_clf.joblib"
LLM_RUNS_CSV = RESULTS_DIR / "llm_runs.csv"


def load_dotenv(path: Path = ROOT_DIR / ".env") -> None:
    """Carga KEY=VALUE de `.env` sin pisar variables ya definidas (sin dependencias externas)."""
    if not path.exists():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class LLMSettings:
    provider: str      # "none" | "ollama" | "openai" (cualquier API compatible con OpenAI)
    model: str
    base_url: str
    api_key: str
    timeout_s: float
    total_budget_s: float  # tiempo total para intento + reintento
    prompt_variant: str  # "zero_shot" | "few_shot"


def get_llm_settings() -> LLMSettings:
    provider = os.environ.get("LLM_PROVIDER", "none").strip().lower()
    default_url = "http://localhost:11434" if provider == "ollama" else "https://api.openai.com/v1"
    return LLMSettings(
        provider=provider,
        model=os.environ.get("LLM_MODEL", "llama3.1"),
        base_url=os.environ.get("LLM_BASE_URL", default_url).rstrip("/"),
        api_key=os.environ.get("LLM_API_KEY", ""),
        timeout_s=float(os.environ.get("LLM_TIMEOUT_S", "30")),
        total_budget_s=float(os.environ.get("LLM_TOTAL_BUDGET_S", "35")),
        prompt_variant=os.environ.get("LLM_PROMPT_VARIANT", "zero_shot"),
    )
