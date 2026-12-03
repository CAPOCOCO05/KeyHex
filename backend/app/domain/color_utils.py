"""Utilidades de color: conversiones, contraste WCAG 2.x y distancia perceptual."""
import colorsys
import math
from functools import lru_cache

WCAG_AA_NORMAL = 4.5  # contraste minimo AA para texto normal


def hsl_to_hex(h: float, s: float, l: float) -> str:
    """Convierte HSL (0-360, 0-100, 0-100) a '#rrggbb'."""
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l / 100.0, s / 100.0)
    return "#{:02x}{:02x}{:02x}".format(round(r * 255), round(g * 255), round(b * 255))


def hex_to_rgb(hex_color: str) -> tuple:
    """Convierte '#rrggbb' a (r, g, b) en 0-255. Lanza ValueError si es invalido."""
    value = hex_color.strip().lstrip("#")
    if len(value) != 6:
        raise ValueError(f"Color HEX invalido: '{hex_color}'. Se espera '#rrggbb'.")
    try:
        return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))
    except ValueError as exc:
        raise ValueError(f"Color HEX invalido: '{hex_color}'.") from exc


def hex_to_hsl(hex_color: str) -> tuple:
    """Convierte '#rrggbb' a (h 0-360, s 0-100, l 0-100)."""
    r, g, b = (c / 255.0 for c in hex_to_rgb(hex_color))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    return h * 360.0, s * 100.0, l * 100.0


@lru_cache(maxsize=4096)
def relative_luminance(hex_color: str) -> float:
    """Luminancia relativa segun WCAG 2.x (0 = negro, 1 = blanco)."""
    def channel(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in hex_to_rgb(hex_color))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast_ratio(hex_a: str, hex_b: str) -> float:
    """Razon de contraste WCAG entre dos colores (1 a 21)."""
    la, lb = relative_luminance(hex_a), relative_luminance(hex_b)
    lighter, darker = max(la, lb), min(la, lb)
    return (lighter + 0.05) / (darker + 0.05)


def circular_hue_distance(h1: float, h2: float) -> float:
    """Distancia angular minima entre dos tonos (0 a 180 grados)."""
    d = abs(h1 - h2) % 360
    return min(d, 360 - d)


def hex_to_lab(hex_color: str) -> tuple:
    """Convierte '#rrggbb' a CIELAB (iluminante D65)."""
    def linear(c: int) -> float:
        v = c / 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4

    r, g, b = (linear(c) for c in hex_to_rgb(hex_color))
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116

    fx, fy, fz = f(x), f(y), f(z)
    return 116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz)


def delta_e(hex_a: str, hex_b: str) -> float:
    """Distancia perceptual CIE76 entre dos colores (0 = identicos, ~100 = extremos)."""
    la, lb = hex_to_lab(hex_a), hex_to_lab(hex_b)
    return math.dist(la, lb)
