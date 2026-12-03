"""Plantilla fija del dashboard, llenada con los roles (se usa sin LLM o si falla)."""
import html

from backend.app.config import TEMPLATES_DIR

TEMPLATE_PATH = TEMPLATES_DIR / "dashboard_fallback.html"


def render_fallback(roles_hex: dict, words: list[str]) -> str:
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    values = {role.upper(): hex_ for role, hex_ in roles_hex.items()}
    values["TITLE"] = html.escape(", ".join(words)[:60])
    for key, value in values.items():
        template = template.replace("{{" + key + "}}", value)
    return template
