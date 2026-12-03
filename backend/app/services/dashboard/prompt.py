"""Construccion del prompt para el LLM (spec 006). El LLM solo maqueta; no elige colores."""

ROLE_ORDER = ["primary", "secondary", "accent", "background", "surface", "text", "text_on_primary"]
VARIANTS = ("zero_shot", "few_shot")

REQUIREMENTS = """Requisitos obligatorios:
- Entrega UN solo archivo HTML completo (<!DOCTYPE html>) con CSS dentro de una etiqueta <style>.
- Sin JavaScript, sin archivos externos ni imagenes remotas.
- Define estas variables CSS en :root y usa SOLO var(--nombre) para colorear. No escribas ningun otro color (ni #hex, ni rgb(), ni hsl(), ni nombres como "white" o "gray"; tampoco sombras con rgba):
{variables}
- Componentes minimos, con estas clases: una barra lateral (<aside class="sidebar">), un encabezado (<header class="header">), 3 tarjetas de metricas (class="card"), una <table>, un boton primario (class="btn btn-primary"), un boton secundario (class="btn btn-secondary"), una alerta (class="alert", usa --accent) y un formulario con campos <input>.
- Todo el texto en espanol. Responde SOLO con el HTML, sin explicaciones ni bloques de markdown."""

EXAMPLE = """Ejemplo de la estructura esperada (abreviado):
<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Panel</title>
<style>:root{--primary:#000000;--background:#ffffff;--text:#111111}
body{margin:0;background:var(--background);color:var(--text);display:flex}
.sidebar{background:var(--primary)}.card{background:var(--surface)}</style></head>
<body><aside class="sidebar">...</aside><main><header class="header">...</header>
<div class="card">...</div><table>...</table></main></body></html>"""


def build_prompt(roles_hex: dict, words: list[str], variant: str = "zero_shot",
                 errors: list[str] | None = None) -> str:
    """Prompt completo. `errors` (intento de correccion) lista los fallos del intento anterior."""
    if variant not in VARIANTS:
        raise ValueError(f"Variante de prompt desconocida: '{variant}'. Usa una de {VARIANTS}.")
    variables = "\n".join(f"  --{role.replace('_', '-')}: {roles_hex[role]};" for role in ROLE_ORDER)
    parts = [
        "Eres un desarrollador front-end. Disena un panel de administracion (dashboard) de muestra "
        f"para un sistema sobre estos temas: {', '.join(words)}.",
        REQUIREMENTS.format(variables=variables),
    ]
    if variant == "few_shot":
        parts.append(EXAMPLE)
    if errors:
        parts.append("Tu respuesta anterior fue rechazada por estos problemas; corrigelos:\n"
                     + "\n".join(f"- {e}" for e in errors))
    return "\n\n".join(parts)
