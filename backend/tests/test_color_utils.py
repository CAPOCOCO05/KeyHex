import pytest
from backend.app.domain.color_utils import (circular_hue_distance, contrast_ratio, delta_e, hex_to_hsl,
                         hsl_to_hex, relative_luminance)


def test_contraste_blanco_negro_es_21():
    assert contrast_ratio("#ffffff", "#000000") == pytest.approx(21.0)


def test_contraste_es_simetrico_y_1_para_iguales():
    assert contrast_ratio("#336699", "#336699") == pytest.approx(1.0)
    assert contrast_ratio("#336699", "#ffffff") == pytest.approx(contrast_ratio("#ffffff", "#336699"))


def test_contraste_valor_conocido_wcag():
    # #767676 sobre blanco es el gris minimo que cumple AA (4.54:1)
    assert contrast_ratio("#767676", "#ffffff") == pytest.approx(4.54, abs=0.01)


def test_luminancia_extremos():
    assert relative_luminance("#000000") == 0
    assert relative_luminance("#ffffff") == pytest.approx(1.0)


def test_distancia_circular_de_tono():
    assert circular_hue_distance(350, 10) == 20
    assert circular_hue_distance(0, 180) == 180


def test_hex_invalido_da_error_claro():
    with pytest.raises(ValueError, match="invalido"):
        relative_luminance("#12")
    with pytest.raises(ValueError, match="invalido"):
        relative_luminance("#zzzzzz")


def test_hsl_hex_ida_y_vuelta():
    h, s, l = hex_to_hsl("#1f6f5c")
    assert hsl_to_hex(h, s, l) in ("#1f6f5c", "#1f6f5b")


def test_delta_e():
    assert delta_e("#336699", "#336699") == 0
    assert delta_e("#ffffff", "#000000") > 90
