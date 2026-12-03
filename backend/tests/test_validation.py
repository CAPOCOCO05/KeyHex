import pytest
from backend.app.api.validation import ValidationError, validate_palette_request


def test_entrada_valida_aplica_valores_por_defecto():
    p = validate_palette_request({"words": ["  alegria "]})
    assert p["words"] == ["alegria"]
    assert (p["palette_size"], p["mode"], p["seed"], p["generate_dashboard"]) == (5, "light", None, True)


@pytest.mark.parametrize("body", [
    None, [], "texto", {}, {"words": []}, {"words": "abc"}, {"words": [""]}, {"words": ["  "]},
    {"words": [1]}, {"words": ["a"] * 11}, {"words": ["x" * 31]},
    {"words": ["a"], "palette_size": 0}, {"words": ["a"], "palette_size": -2},
    {"words": ["a"], "palette_size": 7}, {"words": ["a"], "palette_size": "abc"},
    {"words": ["a"], "palette_size": 4.5}, {"words": ["a"], "palette_size": True},
    {"words": ["a"], "mode": "sepia"}, {"words": ["a"], "seed": "uno"},
    {"words": ["a"], "generate_dashboard": "si"}, {"words": ["a"], "generations": 0},
])
def test_entradas_invalidas_lanzan_error(body):
    with pytest.raises(ValidationError):
        validate_palette_request(body)
