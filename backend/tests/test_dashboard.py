import pytest

from backend.app.infrastructure.llm_client import (LLMError, LLMResponse, OllamaClient,
                                                   OpenAICompatibleClient, build_client)
from backend.app.config import LLMSettings
from backend.app.services.dashboard.fallback import render_fallback
from backend.app.services.dashboard.prompt import build_prompt
from backend.app.services.dashboard.service import generate_dashboard
from backend.app.services.dashboard.validator import (extract_colors, extract_html,
                                                      validate_dashboard)

ROLES = {"primary": "#1f6f5c", "secondary": "#3b5bdb", "accent": "#c92a63", "background": "#f6f8f7",
         "surface": "#e3ece9", "text": "#0b1512", "text_on_primary": "#ffffff"}
ALLOWED = list(ROLES.values())


def good_html(extra_css="", extra_body=""):
    css = ("body{background:var(--background);color:#0b1512}.card{background:#e3ece9}"
           ".btn-primary{background:#1f6f5c;color:#ffffff}" + extra_css)
    return (f"<!DOCTYPE html><html><head><style>{css}</style></head><body>"
            '<aside class="sidebar">Menu</aside><header class="header">Titulo</header>'
            '<div class="card">a</div><div class="card">b</div><div class="card">c</div>'
            '<table><tr><td>x</td></tr></table><button class="btn btn-primary">Ok</button>'
            '<button class="btn btn-secondary">No</button><div class="alert">Ojo</div>'
            f"{extra_body}</body></html>")


class FakeClient:
    name = "fake:modelo"

    def __init__(self, replies):
        self.replies, self.prompts = list(replies), []

    def generate(self, prompt, timeout):
        self.prompts.append(prompt)
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return LLMResponse(reply, 100)


# --- validador ---------------------------------------------------------------

def test_dashboard_bueno_es_valido():
    assert validate_dashboard(good_html(), ALLOWED).valid


@pytest.mark.parametrize("css,color", [
    ("a{color:#ff0000}", "#ff0000"),
    ("a{color:#f00}", "#ff0000"),
    ("a{color:rgb(255,0,0)}", "#ff0000"),
    ("a{color:rgba(0,0,0,.2)}", "#000000"),
    ("a{background:hsl(120,100%,50%)}", "#00ff00"),
    ("a{border:1px solid gray}", "gray"),
    ("a{background:linear-gradient(red,blue)}", "red"),
])
def test_colores_fuera_de_la_paleta_se_rechazan(css, color):
    result = validate_dashboard(good_html(css), ALLOWED)
    assert not result.valid and color in result.off_palette


def test_colores_permitidos_en_distintas_notaciones_pasan():
    css = "a{color:rgb(31,111,92)}b{color:#1F6F5C}c{color:#fff}d{color:var(--primary)}"
    result = validate_dashboard(good_html(css), ALLOWED)
    assert result.valid, result.violations


def test_palabras_de_fuente_no_cuentan_como_color():
    result = validate_dashboard(good_html("a{font-family:Arial Black,sans-serif}"), ALLOWED)
    assert result.valid, result.violations


def test_color_en_atributo_style_se_detecta():
    result = validate_dashboard(good_html(extra_body='<p style="color:#123456">x</p>'), ALLOWED)
    assert "#123456" in result.off_palette


def test_se_eliminan_scripts_y_manejadores_on():
    dirty = good_html(extra_body='<script>alert(1)</script><img src="http://x/y.png" onerror="alert(2)">'
                                 '<a href="javascript:alert(3)" onclick="evil()">l</a><iframe src="//e"></iframe>')
    clean = validate_dashboard(dirty, ALLOWED).html.lower()
    for bad in ("<script", "alert(", "onerror", "onclick", "javascript:", "http://", "<iframe", " src="):
        assert bad not in clean, bad


def test_componentes_faltantes_se_reportan():
    result = validate_dashboard("<html><body><p>" + "x" * 80 + "</p></body></html>", ALLOWED)
    assert not result.valid
    assert any("tabla" in m for m in result.missing_components)
    assert any("3 tarjetas" in m for m in result.missing_components)


def test_documento_no_parseable_o_vacio():
    assert not validate_dashboard("hola", ALLOWED).valid


def test_extract_html_quita_markdown_y_texto():
    raw = "Claro, aqui esta:\n```html\n<!DOCTYPE html><html><body>x</body></html>\n```\nListo."
    assert extract_html(raw).startswith("<!DOCTYPE html>") and extract_html(raw).endswith("</html>")


def test_extract_colors_ignora_comentarios():
    assert extract_colors("/* color:#ff0000 */ a{color:#00ff00}") == ["#00ff00"]


# --- plantilla de respaldo ---------------------------------------------------

def test_plantilla_de_respaldo_es_valida_y_usa_solo_los_roles():
    html = render_fallback(ROLES, ["salud", "<b>x</b>"])
    result = validate_dashboard(html, ALLOWED)
    assert result.valid, result.violations
    assert "{{" not in html and "<b>x</b>" not in html  # titulo escapado


# --- prompt ------------------------------------------------------------------

def test_prompt_incluye_roles_palabras_y_errores():
    p = build_prompt(ROLES, ["fintech"], "few_shot", ["Colores fuera de la paleta: #ff0000"])
    assert "#1f6f5c" in p and "fintech" in p and "Ejemplo" in p and "#ff0000" in p
    assert "Ejemplo" not in build_prompt(ROLES, ["fintech"], "zero_shot")
    with pytest.raises(ValueError):
        build_prompt(ROLES, ["x"], "otra")


# --- servicio ----------------------------------------------------------------

def test_sin_llm_responde_fallback_visible():
    out = generate_dashboard(ROLES, ["salud"], None)
    assert out["status"] == "fallback" and "<table" in out["html"]


def test_llm_valido_al_primer_intento():
    logs = []
    out = generate_dashboard(ROLES, ["salud"], FakeClient([good_html()]), run_logger=logs.append)
    assert out["status"] == "ok" and out["provider"] == "fake:modelo"
    assert logs[0]["valid_first_try"] is True and logs[0]["attempts"] == 1


def test_reintenta_una_vez_con_los_errores_en_el_prompt():
    client = FakeClient([good_html("a{color:#ff0000}"), good_html()])
    logs = []
    out = generate_dashboard(ROLES, ["salud"], client, run_logger=logs.append)
    assert out["status"] == "ok" and len(client.prompts) == 2
    assert "#ff0000" in client.prompts[1]
    assert logs[0]["valid_first_try"] is False and logs[0]["valid_final"] is True


def test_dos_fallos_de_validacion_usan_plantilla():
    client = FakeClient([good_html("a{color:#ff0000}")] * 2)
    out = generate_dashboard(ROLES, ["salud"], client)
    assert out["status"] == "fallback" and out["violations"]
    assert "#ff0000" not in out["html"]


def test_error_del_llm_cae_a_plantilla_sin_reintentar():
    client = FakeClient([LLMError("sin red")])
    out = generate_dashboard(ROLES, ["salud"], client)
    assert out["status"] == "fallback" and "sin red" in out["violations"][0]
    assert len(client.prompts) == 1


def test_nunca_se_muestra_html_con_script_ni_color_ajeno():
    evil = good_html(extra_body="<script>x()</script>")
    out = generate_dashboard(ROLES, ["a"], FakeClient([evil]))
    assert out["status"] == "ok" and "<script" not in out["html"].lower()


# --- clientes ----------------------------------------------------------------

def _settings(provider, key=""):
    return LLMSettings(provider, "m", "http://localhost:1", key, 1.0, 35.0, "zero_shot")


def test_build_client_segun_proveedor():
    assert build_client(_settings("none")) is None
    assert isinstance(build_client(_settings("ollama")), OllamaClient)
    assert build_client(_settings("openai")) is None  # sin llave
    assert isinstance(build_client(_settings("openai", "k")), OpenAICompatibleClient)


def test_cliente_sin_servicio_da_error_accionable():
    with pytest.raises(LLMError, match="LLM_BASE_URL"):
        OllamaClient(_settings("ollama")).generate("hola", 1.0)


def test_presupuesto_total_configurable_evita_el_reintento():
    ticks = iter([0.0, 0.0, 100.0, 100.0, 100.0, 100.0])  # el primer intento "tarda" 100 s
    client = FakeClient([good_html("a{color:#ff0000}"), good_html()])
    out = generate_dashboard(ROLES, ["x"], client, clock=lambda: next(ticks), total_budget_s=50.0)
    assert len(client.prompts) == 1 and out["status"] == "fallback"


# --- el dashboard debe usar la paleta, no solo declararla ---------------------

def _root_vars():
    return ":root{" + ";".join(f"--{r.replace('_', '-')}:{h}" for r, h in ROLES.items()) + "}"


def test_declarar_variables_sin_usarlas_no_cuenta():
    html = good_html(_root_vars()).replace("color:#0b1512", "").replace(".card{background:#e3ece9}", "") \
                                  .replace(".btn-primary{background:#1f6f5c;color:#ffffff}", "") \
                                  .replace("background:var(--background)", "")
    result = validate_dashboard(html, ALLOWED, ROLES)
    assert not result.valid and any("casi no usa los colores" in v for v in result.violations)


def test_usar_la_paleta_con_var_o_hex_es_valido():
    html = good_html(_root_vars() + "a{color:var(--accent)}b{border-color:var(--text-on-primary)}")
    assert validate_dashboard(html, ALLOWED, ROLES).valid


def test_dashboard_gris_se_rechaza_y_la_plantilla_usa_todos_los_roles():
    plain = good_html().replace("#0b1512", "#e3ece9").replace("var(--background)", "#e3ece9") \
                       .replace("#1f6f5c", "#e3ece9").replace("#ffffff", "#e3ece9")
    assert not validate_dashboard(plain, ALLOWED, ROLES).valid
    assert validate_dashboard(render_fallback(ROLES, ["x"]), ALLOWED, ROLES).valid


def test_servicio_reintenta_si_no_usa_la_paleta():
    plain = good_html().replace("#0b1512", "#e3ece9").replace("var(--background)", "#e3ece9") \
                       .replace("#1f6f5c", "#e3ece9").replace("#ffffff", "#e3ece9")
    client = FakeClient([plain, good_html()])
    out = generate_dashboard(ROLES, ["x"], client)
    assert out["status"] == "ok" and "casi no usa los colores" in client.prompts[1]


# --- el dashboard es inerte: nada navega ni envia -----------------------------

def test_dashboard_sin_enlaces_ni_botones_de_envio():
    dirty = good_html(extra_body='<a href="#">x</a><a href="https://e.com">y</a>'
                                 '<form action="/x"><button>Enviar</button><button type="submit">S</button></form>')
    clean = validate_dashboard(dirty, ALLOWED, ROLES).html.lower()
    assert "href" not in clean and "action" not in clean and "submit" not in clean
    assert clean.count('type="button"') == clean.count("<button")


def test_plantilla_de_respaldo_no_tiene_enlaces_navegables():
    html = render_fallback(ROLES, ["x"]).lower()
    assert "href" not in html and "<form" in html  # el formulario se muestra pero no envia (iframe sandbox)
