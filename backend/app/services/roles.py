"""Asignacion de roles de interfaz (spec 005).

Reglas simbolicas + busqueda exhaustiva. Ningun color se inventa: los roles
salen de la paleta, de blanco/negro o de variantes de luminosidad de un tono
de la paleta.
"""
from itertools import permutations, product

from backend.app.domain.color_utils import (WCAG_AA_NORMAL, circular_hue_distance, contrast_ratio,
                         delta_e, hex_to_hsl, hsl_to_hex)
from backend.app.domain.genetic_palette import hsl_to_emotion_vector
from backend.app.domain.emotions import EMOTIONS

WHITE, BLACK = "#ffffff", "#000000"
GOOD_CONTRAST = 7.0  # AAA: a partir de aqui el contraste extra ya no suma


def _tint(hex_color: str, lightness: float, max_sat: float) -> str:
    #Variante de luminosidad del mismo tono, con saturacion acotada
    h, s, _ = hex_to_hsl(hex_color)
    return hsl_to_hex(h, min(s, max_sat), lightness)


def neutral_candidates(palette: list[str], mode: str) -> dict:
    """Candidatos para background, surface y text (blanco/negro + variantes de tono)."""
    if mode == "dark":
        bgs = [BLACK] + [_tint(c, l, 30) for c in palette for l in (8, 12)]
        surfaces = [_tint(c, l, 30) for c in palette for l in (16, 20, 24)]
        texts = [WHITE] + [_tint(c, l, 20) for c in palette for l in (92, 96)]
    else:
        bgs = [WHITE] + [_tint(c, l, 30) for c in palette for l in (94, 97)]
        surfaces = [WHITE] + [_tint(c, l, 30) for c in palette for l in (90, 94)]
        texts = [BLACK] + [_tint(c, l, 30) for c in palette for l in (10, 15)]
    return {"background": list(dict.fromkeys(bgs)),
            "surface": list(dict.fromkeys(surfaces)),
            "text": list(dict.fromkeys(texts))}


def _dominant_emotion(target_vector: list[float]) -> int:
    return max(range(len(target_vector)), key=lambda i: target_vector[i])


def _affinity(hex_color: str, emotion_idx: int) -> float:
    h, s, l = hex_to_hsl(hex_color)
    return float(hsl_to_emotion_vector(h, s, l)[emotion_idx])


def _pick_accent_group(palette: list[str], emotion_idx: int) -> tuple:
    """Elige (primary, secondary, accent) maximizando la utilidad (exhaustivo)."""
    affinity = {c: _affinity(c, emotion_idx) for c in palette}

    def utility(p: str, s: str, a: str) -> float:
        return (0.5 * affinity[p] + 0.15 * affinity[s]
                + 0.2 * min(delta_e(p, a) / 50.0, 1.0)
                + 0.15 * min(delta_e(p, s) / 30.0, 1.0))

    return max(permutations(palette, 3), key=lambda t: utility(*t))


def _pick_text_on_primary(primary: str) -> str:
    #Blanco o negro: uno de los dos siempre llega a >= 4.5:1
    return max((WHITE, BLACK), key=lambda c: contrast_ratio(c, primary))


def _neutral_utility(bg: str, surface: str, text: str, primary: str) -> float:
    ratio_bg, ratio_surface = contrast_ratio(text, bg), contrast_ratio(text, surface)
    hue_match = 1.0 - circular_hue_distance(hex_to_hsl(bg)[0], hex_to_hsl(primary)[0]) / 180.0
    separation = min(delta_e(bg, surface) / 8.0, 1.0)
    return (0.4 * min(ratio_bg / GOOD_CONTRAST, 1.0)
            + 0.2 * min(ratio_surface / GOOD_CONTRAST, 1.0)
            + 0.15 * hue_match + 0.25 * separation)


def _pick_neutrals(palette: list[str], mode: str, primary: str) -> tuple:
    """Elige (background, surface, text). Restriccion dura: contraste >= 4.5 si existe."""
    cands = neutral_candidates(palette, mode)
    combos = list(product(cands["background"], cands["surface"], cands["text"]))
    valid = [c for c in combos
             if contrast_ratio(c[2], c[0]) >= WCAG_AA_NORMAL
             and contrast_ratio(c[2], c[1]) >= WCAG_AA_NORMAL
             and c[0] != c[1]]
    if valid:
        return max(valid, key=lambda c: _neutral_utility(*c, primary))
    # Sin solucion AA: la de mayor contraste minimo (se informara all_aa=false)
    return max(combos, key=lambda c: min(contrast_ratio(c[2], c[0]),
                                         contrast_ratio(c[2], c[1])))


def _build_reasons(roles: dict, emotion_name: str, mode: str) -> dict:
    ratio = lambda a, b: contrast_ratio(roles[a], roles[b])
    return {
        "primary": f"Es el color de la paleta con mayor afinidad a '{emotion_name}', la emocion dominante.",
        "secondary": "Complementa al principal y mantiene distancia perceptual con el.",
        "accent": "Se distingue claramente del principal; sirve para alertas y enlaces.",
        "background": f"Tono muy {'oscuro' if mode == 'dark' else 'claro'} que deja respirar la interfaz "
                      f"(contraste con el texto {ratio('text', 'background'):.1f}:1).",
        "surface": f"Ligeramente distinto del fondo para separar tarjetas "
                   f"(contraste con el texto {ratio('text', 'surface'):.1f}:1).",
        "text": "Maximiza la legibilidad sobre fondo y superficies.",
        "text_on_primary": f"{'Blanco' if roles['text_on_primary'] == WHITE else 'Negro'} "
                           f"da el mejor contraste sobre el color principal "
                           f"({ratio('text_on_primary', 'primary'):.1f}:1).",
    }


ACCESSIBILITY_PAIRS = [("text", "background"), ("text", "surface"),
                       ("text_on_primary", "primary")]


def check_accessibility(roles: dict) -> dict:
    """Calcula el contraste de los pares de texto (bloque `accessibility`)."""
    pairs = []
    for fg, bg in ACCESSIBILITY_PAIRS:
        ratio = contrast_ratio(roles[fg], roles[bg])
        pairs.append({"fg": fg, "bg": bg, "ratio": round(ratio, 2),
                      "aa": ratio >= WCAG_AA_NORMAL})
    result = {"pairs": pairs, "all_aa": all(p["aa"] for p in pairs)}
    if not result["all_aa"]:
        failing = ", ".join(f"{p['fg']}/{p['bg']} ({p['ratio']}:1)" for p in pairs if not p["aa"])
        result["note"] = (f"No se alcanzo el contraste AA (4.5:1) en: {failing}. "
                          "Considera ajustar la paleta manualmente.")
    return result


def assign_roles(palette: list[str], target_vector: list[float], mode: str = "light") -> dict:
    """Devuelve {'roles': {...}, 'accessibility': {...}} segun el contrato 001."""
    if len(palette) < 3:
        raise ValueError("Se necesitan al menos 3 colores para asignar roles.")
    if mode not in ("light", "dark"):
        raise ValueError("El modo debe ser 'light' o 'dark'.")

    emotion_idx = _dominant_emotion(target_vector)
    primary, secondary, accent = _pick_accent_group(palette, emotion_idx)
    background, surface, text = _pick_neutrals(palette, mode, primary)
    hexes = {"primary": primary, "secondary": secondary, "accent": accent,
             "background": background, "surface": surface, "text": text,
             "text_on_primary": _pick_text_on_primary(primary)}

    reasons = _build_reasons(hexes, EMOTIONS[emotion_idx], mode)
    return {"roles": {role: {"hex": hexes[role], "reason": reasons[role]} for role in hexes},
            "accessibility": check_accessibility(hexes)}
