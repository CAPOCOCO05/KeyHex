"""Validacion y saneado del HTML generado por el LLM (spec 006).

El LLM no decide los colores: cualquier color fuera de los roles es una violacion.
Tambien se eliminan scripts, manejadores on*, recursos externos y enlaces peligrosos.
"""
import html as html_lib
import re
from dataclasses import dataclass, field
from html.parser import HTMLParser

from backend.app.domain.color_utils import hsl_to_hex

CSS_NAMED_COLORS = frozenset("""
    aliceblue antiquewhite aqua aquamarine azure beige bisque black blanchedalmond blue blueviolet
    brown burlywood cadetblue chartreuse chocolate coral cornflowerblue cornsilk crimson cyan darkblue
    darkcyan darkgoldenrod darkgray darkgreen darkgrey darkkhaki darkmagenta darkolivegreen darkorange
    darkorchid darkred darksalmon darkseagreen darkslateblue darkslategray darkslategrey darkturquoise
    darkviolet deeppink deepskyblue dimgray dimgrey dodgerblue firebrick floralwhite forestgreen
    fuchsia gainsboro ghostwhite gold goldenrod gray green greenyellow grey honeydew hotpink indianred
    indigo ivory khaki lavender lavenderblush lawngreen lemonchiffon lightblue lightcoral lightcyan
    lightgoldenrodyellow lightgray lightgreen lightgrey lightpink lightsalmon lightseagreen
    lightskyblue lightslategray lightslategrey lightsteelblue lightyellow lime limegreen linen magenta
    maroon mediumaquamarine mediumblue mediumorchid mediumpurple mediumseagreen mediumslateblue
    mediumspringgreen mediumturquoise mediumvioletred midnightblue mintcream mistyrose moccasin
    navajowhite navy oldlace olive olivedrab orange orangered orchid palegoldenrod palegreen
    paleturquoise palevioletred papayawhip peachpuff peru pink plum powderblue purple rebeccapurple red
    rosybrown royalblue saddlebrown salmon sandybrown seagreen seashell sienna silver skyblue slateblue
    slategray slategrey snow springgreen steelblue tan teal thistle tomato turquoise violet wheat white
    whitesmoke yellow yellowgreen
""".split())

DROP_WITH_CONTENT = {"script"}
DROP_TAGS = {"iframe", "frame", "frameset", "object", "embed", "link", "base", "applet"}
VOID_TAGS = {"area", "br", "col", "hr", "img", "input", "meta", "source", "track", "wbr"}
# Propiedades cuyo valor puede contener palabras que no son colores (p. ej. "Arial Black")
NON_COLOR_PROPS = ("font", "content", "grid", "animation", "transition", "will-change", "counter")
COLOR_TOLERANCE = 2  # diferencia maxima por canal al comparar rgb()/hsl() con un hex permitido

HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
RGB_RE = re.compile(r"rgba?\(\s*([\d.]+%?)[\s,]+([\d.]+%?)[\s,]+([\d.]+%?)", re.I)
HSL_RE = re.compile(r"hsla?\(\s*([\d.]+)(?:deg)?[\s,]+([\d.]+)%[\s,]+([\d.]+)%", re.I)
DECL_RE = re.compile(r"([a-zA-Z-]+)\s*:\s*([^;{}]+)")
COMMENT_RE = re.compile(r"/\*.*?\*/", re.S)
FENCE_RE = re.compile(r"```(?:html)?\s*(.*?)```", re.S | re.I)


def extract_html(text: str) -> str:
    """Quita bloques markdown y texto previo/posterior al documento HTML."""
    fenced = FENCE_RE.search(text)
    if fenced:
        text = fenced.group(1)
    start = re.search(r"<!doctype html|<html", text, re.I)
    return text[start.start():].strip() if start else text.strip()


def _expand_hex(token: str) -> str:
    digits = token.lstrip("#").lower()
    if len(digits) in (3, 4):
        digits = "".join(c * 2 for c in digits[:3])
    return "#" + digits[:6]


def _channel(value: str) -> int:
    return round(float(value[:-1]) * 2.55) if value.endswith("%") else round(float(value))


def _declarations(css: str):
    for prop, value in DECL_RE.findall(COMMENT_RE.sub("", css)):
        yield prop.lower(), value


def extract_colors(css: str) -> list[str]:
    """Colores usados en un bloque CSS, normalizados a '#rrggbb' o al nombre CSS."""
    found = []
    for prop, value in _declarations(css):
        found += [_expand_hex(m) for m in HEX_RE.findall(value)]
        found += ["#%02x%02x%02x" % tuple(min(max(_channel(c), 0), 255) for c in m)
                  for m in RGB_RE.findall(value)]
        found += [hsl_to_hex(float(h), float(s), float(l)) for h, s, l in HSL_RE.findall(value)]
        if not prop.startswith(NON_COLOR_PROPS) and not prop.startswith("--font"):
            cleaned = re.sub(r"var\([^)]*\)|url\([^)]*\)", " ", value)
            found += [w for w in re.findall(r"[a-zA-Z]+", cleaned.lower()) if w in CSS_NAMED_COLORS]
    return found


def _is_allowed(color: str, allowed: set) -> bool:
    if color in allowed:
        return True
    if not color.startswith("#"):
        return False  # los nombres CSS nunca estan permitidos
    rgb = [int(color[i:i + 2], 16) for i in (1, 3, 5)]
    return any(all(abs(a - int(h[i:i + 2], 16)) <= COLOR_TOLERANCE for a, i in zip(rgb, (1, 3, 5)))
               for h in allowed)


@dataclass
class _Scan:
    out: list = field(default_factory=list)
    css: list = field(default_factory=list)
    tags: set = field(default_factory=set)
    class_tokens: list = field(default_factory=list)
    buttons: int = 0
    cards: int = 0


class _Sanitizer(HTMLParser):
    """Reconstruye el HTML sin elementos peligrosos y junta datos para validar."""

    def __init__(self):
        super().__init__(convert_charrefs=False)
        self.scan = _Scan()
        self._skip = 0       # profundidad dentro de un elemento descartado con su contenido
        self._in_style = False

    def _attrs(self, tag, attrs):
        kept = []
        for name, value in attrs:
            name, value = name.lower(), value or ""
            if name.startswith("on") or name in ("srcdoc", "src", "srcset", "action", "formaction"):
                continue
            if name == "href":
                continue  # un enlace dentro del iframe navegaria a la pagina de la app: el dashboard es inerte
            if tag == "button" and name == "type":
                continue  # se fuerza type="button" mas abajo (nada de submit/reset)
            if name == "style":
                self.scan.css.append("x{" + value + "}")
            if name in ("class", "id"):
                self.scan.class_tokens += value.lower().split()
            kept.append(f' {name}="{html_lib.escape(value, quote=True)}"')
        if tag == "button":
            kept.append(' type="button"')
        return "".join(kept)

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in DROP_WITH_CONTENT:
            self._skip += 1
            return
        if self._skip or tag in DROP_TAGS:
            return
        if tag == "meta" and not any(n == "charset" for n, _ in attrs):
            return
        self.scan.tags.add(tag)
        self._in_style = tag == "style"
        self.scan.buttons += tag == "button"
        self.scan.out.append(f"<{tag}{self._attrs(tag, attrs)}>")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in DROP_WITH_CONTENT:
            self._skip = max(0, self._skip - 1)
            return
        if self._skip or tag in DROP_TAGS or tag in VOID_TAGS:
            return
        self._in_style = False
        self.scan.out.append(f"</{tag}>")

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_style:
            self.scan.css.append(data)
        self.scan.out.append(data)

    def handle_entityref(self, name):
        if not self._skip:
            self.scan.out.append(f"&{name};")

    def handle_charref(self, name):
        if not self._skip:
            self.scan.out.append(f"&#{name};")

    def handle_decl(self, decl):
        self.scan.out.append("<!DOCTYPE html>" if decl.lower().startswith("doctype") else "")


@dataclass
class DashboardValidation:
    html: str                       # HTML saneado (sin scripts ni on*)
    violations: list                # mensajes en espanol, aptos para reintentar
    off_palette: list               # colores fuera de la lista permitida
    missing_components: list

    @property
    def valid(self) -> bool:
        return not self.violations


def _missing_components(scan: _Scan) -> list[str]:
    tokens = " ".join(scan.class_tokens)
    cards = sum(1 for t in scan.class_tokens if "card" in t)
    checks = {
        "barra lateral (aside/.sidebar)": "aside" in scan.tags or "sidebar" in tokens,
        "encabezado (header/.header)": "header" in scan.tags or "header" in tokens or "topbar" in tokens,
        "3 tarjetas (.card)": cards >= 3,
        "tabla (<table>)": "table" in scan.tags,
        "boton primario y secundario": scan.buttons + tokens.count("btn") >= 2,
        "alerta (.alert)": "alert" in tokens,
    }
    return [name for name, ok in checks.items() if not ok]


VAR_RE = re.compile(r"var\(\s*--([a-z0-9-]+)")
MIN_ROLES_USED = 5  # el dashboard debe verse con la paleta, no solo declararla


def used_roles(css: str, roles_hex: dict) -> set:
    """Roles que se usan de verdad en declaraciones (no solo se definen como --variable)."""
    hex_to_roles = {}
    for role, hex_ in roles_hex.items():
        hex_to_roles.setdefault(hex_.lower(), set()).add(role)
    used = set()
    for prop, value in _declarations(css):
        if prop.startswith("--"):
            continue  # definir la variable no cuenta como usarla
        for name in VAR_RE.findall(value.lower()):
            role = name.replace("-", "_")
            if role in roles_hex:
                used.add(role)
        for token in HEX_RE.findall(value):
            used |= hex_to_roles.get(_expand_hex(token), set())
    return used


def validate_dashboard(raw_html: str, allowed_hexes: list[str],
                       roles_hex: dict | None = None) -> DashboardValidation:
    """Sanea y valida el HTML. `allowed_hexes`: los hex de `roles` (unicos colores permitidos).

    Con `roles_hex` ademas exige que el dashboard use al menos MIN_ROLES_USED roles.
    """
    allowed = {h.lower() for h in allowed_hexes}
    parser = _Sanitizer()
    parser.feed(raw_html)
    parser.close()
    scan = parser.scan
    clean = "".join(scan.out)

    violations = []
    if not ({"html", "body"} & scan.tags) or len(clean.strip()) < 50:
        violations.append("El HTML no es un documento valido (falta <html>/<body> o esta vacio).")
    off = sorted({c for c in extract_colors("\n".join(scan.css)) if not _is_allowed(c, allowed)})
    if off:
        violations.append("Colores fuera de la paleta permitida: " + ", ".join(off)
                          + ". Usa solo var(--nombre) con los colores definidos.")
    if roles_hex is not None:
        used = used_roles("\n".join(scan.css), roles_hex)
        if len(used) < MIN_ROLES_USED:
            violations.append(f"El dashboard casi no usa los colores de la paleta ({len(used)} de "
                              f"{len(roles_hex)} roles). Aplica var(--primary), var(--background), "
                              "var(--surface), var(--text) y var(--accent) en los estilos.")
    missing = _missing_components(scan)
    if missing:
        violations.append("Faltan componentes: " + ", ".join(missing) + ".")
    return DashboardValidation(clean, violations, off, missing)
