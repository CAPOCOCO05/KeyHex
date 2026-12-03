"""Validacion de la entrada de POST /api/palette (contrato 001)."""

MAX_WORDS = 10
MAX_WORD_LENGTH = 30
MIN_PALETTE_SIZE, MAX_PALETTE_SIZE = 3, 6
MIN_GENERATIONS, MAX_GENERATIONS = 10, 500
MODES = ("light", "dark")


class ValidationError(ValueError):
    """Error de entrada; el mensaje esta en espanol y es apto para mostrarse al usuario."""


def _is_int(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _validate_words(words) -> list[str]:
    if not isinstance(words, list) or not words:
        raise ValidationError("'words' debe ser una lista con al menos una palabra.")
    if len(words) > MAX_WORDS:
        raise ValidationError(f"'words' admite como maximo {MAX_WORDS} palabras.")
    cleaned = []
    for w in words:
        if not isinstance(w, str) or not w.strip():
            raise ValidationError("Cada palabra debe ser texto no vacio.")
        if len(w.strip()) > MAX_WORD_LENGTH:
            raise ValidationError(f"Cada palabra admite como maximo {MAX_WORD_LENGTH} caracteres.")
        cleaned.append(w.strip())
    return cleaned


def _validate_int_range(data: dict, key: str, default: int, low: int, high: int) -> int:
    value = data.get(key, default)
    if not _is_int(value) or not low <= value <= high:
        raise ValidationError(f"'{key}' debe ser un entero entre {low} y {high}.")
    return value


def validate_palette_request(data) -> dict:
    """Valida y normaliza el cuerpo JSON. Lanza ValidationError si algo es invalido."""
    if not isinstance(data, dict):
        raise ValidationError("El cuerpo debe ser un objeto JSON con el campo 'words'.")
    if "words" not in data:
        raise ValidationError("Se requiere el campo 'words'.")

    mode = data.get("mode", "light")
    if mode not in MODES:
        raise ValidationError("'mode' debe ser 'light' o 'dark'.")

    seed = data.get("seed")
    if seed is not None and not _is_int(seed):
        raise ValidationError("'seed' debe ser un entero.")

    generate_dashboard = data.get("generate_dashboard", True)
    if not isinstance(generate_dashboard, bool):
        raise ValidationError("'generate_dashboard' debe ser verdadero o falso.")

    return {
        "words": _validate_words(data["words"]),
        "palette_size": _validate_int_range(data, "palette_size", 5, MIN_PALETTE_SIZE, MAX_PALETTE_SIZE),
        "generations": _validate_int_range(data, "generations", 300, MIN_GENERATIONS, MAX_GENERATIONS),
        "mode": mode,
        "seed": seed,
        "generate_dashboard": generate_dashboard,
    }
