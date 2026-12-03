import pytest
from backend.app.domain.color_utils import contrast_ratio, hex_to_hsl, hsl_to_hex
from backend.app.services.roles import assign_roles, neutral_candidates

PALETTE = ["#1f6f5c", "#e8a33d", "#3b5bdb", "#c92a63", "#7a8b99"]
TRUST = [0, 0, 0, 0, 0, 0, 0, 1.0]
JOY = [0, 0, 0, 0, 1.0, 0, 0, 0]


def allowed_hexes(palette, mode):
    cands = neutral_candidates(palette, mode)
    return set(palette) | {"#ffffff", "#000000"} | {c for v in cands.values() for c in v}


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_contraste_aa_en_pares_de_texto(mode):
    out = assign_roles(PALETTE, TRUST, mode)
    assert out["accessibility"]["all_aa"] is True
    assert all(p["ratio"] >= 4.5 for p in out["accessibility"]["pairs"])


@pytest.mark.parametrize("mode", ["light", "dark"])
def test_ningun_rol_fuera_de_paleta_o_variantes(mode):
    out = assign_roles(PALETTE, JOY, mode)
    assert {r["hex"] for r in out["roles"].values()} <= allowed_hexes(PALETTE, mode)


def test_modo_claro_fondo_claro_y_oscuro_fondo_oscuro():
    light = assign_roles(PALETTE, TRUST, "light")["roles"]
    dark = assign_roles(PALETTE, TRUST, "dark")["roles"]
    assert hex_to_hsl(light["background"]["hex"])[2] > 85
    assert hex_to_hsl(dark["background"]["hex"])[2] < 20


def test_primary_secondary_accent_son_distintos_y_de_la_paleta():
    roles = assign_roles(PALETTE, TRUST)["roles"]
    trio = [roles[r]["hex"] for r in ("primary", "secondary", "accent")]
    assert len(set(trio)) == 3 and set(trio) <= set(PALETTE)


def test_paleta_conocida_asignacion_esperada():
    # Con tonos de afinidad muy distinta, 'trust' (azul/verde azulado) elige el azul como primary
    palette = ["#d62828", "#2a6fdb", "#f4d03f"]
    roles = assign_roles(palette, TRUST)["roles"]
    assert roles["primary"]["hex"] == "#2a6fdb"
    assert roles["text_on_primary"]["hex"] == "#ffffff"
    assert roles["background"]["hex"] != roles["surface"]["hex"]


def test_cada_rol_tiene_razon_en_espanol():
    roles = assign_roles(PALETTE, JOY)["roles"]
    assert all(len(r["reason"]) > 10 for r in roles.values())
    assert "joy" in roles["primary"]["reason"]


def test_paleta_muy_pequena_o_modo_invalido_da_error():
    with pytest.raises(ValueError):
        assign_roles(["#ffffff", "#000000"], TRUST)
    with pytest.raises(ValueError):
        assign_roles(PALETTE, TRUST, "sepia")


def test_text_on_primary_siempre_cumple_aa():
    for color in ("#808080", "#777777", "#ffff00", "#000080", "#00ff00"):
        pal = [color, "#336699", "#cc3366"]
        out = assign_roles(pal, TRUST)
        pair = [p for p in out["accessibility"]["pairs"] if p["fg"] == "text_on_primary"][0]
        assert pair["aa"], color
