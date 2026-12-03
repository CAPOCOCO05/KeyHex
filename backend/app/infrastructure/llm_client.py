"""Clientes de LLM sin dependencias externas (urllib).

Proveedores: `ollama` (local) y `openai` (cualquier API compatible con la de OpenAI:
OpenAI, Groq, OpenRouter, Gemini via endpoint compatible, etc.).
"""
import json
import urllib.error
import urllib.request
from dataclasses import dataclass

from backend.app.config import LLMSettings


class LLMError(RuntimeError):
    """Fallo al llamar al LLM (red, tiempo limite, respuesta invalida). Mensaje accionable."""


@dataclass
class LLMResponse:
    text: str
    tokens: int | None = None


def _post_json(url: str, payload: dict, headers: dict, timeout: float) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", **headers}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        raise LLMError(f"El LLM respondio HTTP {exc.code} en {url}. Revisa LLM_MODEL y LLM_API_KEY.") from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LLMError(f"No se pudo contactar al LLM en {url} ({exc}). "
                       "Revisa LLM_BASE_URL o que el servicio este activo.") from exc
    except json.JSONDecodeError as exc:
        raise LLMError("El LLM devolvio una respuesta que no es JSON.") from exc


class OllamaClient:
    def __init__(self, settings: LLMSettings):
        self.s = settings
        self.name = f"ollama:{settings.model}"

    def generate(self, prompt: str, timeout: float) -> LLMResponse:
        data = _post_json(f"{self.s.base_url}/api/generate",
                          {"model": self.s.model, "prompt": prompt, "stream": False,
                           "options": {"temperature": 0.2}}, {}, timeout)
        if "response" not in data:
            raise LLMError("Respuesta de Ollama sin el campo 'response'.")
        tokens = (data.get("prompt_eval_count") or 0) + (data.get("eval_count") or 0)
        return LLMResponse(data["response"], tokens or None)


class OpenAICompatibleClient:
    def __init__(self, settings: LLMSettings):
        self.s = settings
        self.name = f"openai:{settings.model}"

    def generate(self, prompt: str, timeout: float) -> LLMResponse:
        headers = {"Authorization": f"Bearer {self.s.api_key}"} if self.s.api_key else {}
        data = _post_json(f"{self.s.base_url}/chat/completions",
                          {"model": self.s.model, "temperature": 0.2,
                           "messages": [{"role": "user", "content": prompt}]}, headers, timeout)
        try:
            text = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError("Respuesta del LLM sin 'choices[0].message.content'.") from exc
        return LLMResponse(text, (data.get("usage") or {}).get("total_tokens"))


def build_client(settings: LLMSettings):
    """Cliente segun LLM_PROVIDER, o None si no hay LLM configurado."""
    if settings.provider == "ollama":
        return OllamaClient(settings)
    if settings.provider == "openai":
        if not settings.api_key:
            return None  # sin llave no se puede llamar: se usa la plantilla fija
        return OpenAICompatibleClient(settings)
    return None
