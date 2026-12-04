import json
import os

import pytest
from jsonschema import Draft202012Validator

from backend.app import container, create_app

SCHEMA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "schemas", "palette_response.json")


@pytest.fixture(scope="module")
def client():
    # Sin clasificador ni LLM: las pruebas de la API no dependen de torch ni de la red
    mp = pytest.MonkeyPatch()
    mp.setattr(container, "get_predictor", lambda: None)
    mp.setattr(container, "get_llm_client", lambda: None)
    mp.setenv("LLM_PROVIDER", "none")
    mp.setattr("backend.app.services.palette_service.LLM_RUNS_CSV", os.devnull)
    yield create_app().test_client()
    mp.undo()


@pytest.fixture(scope="module")
def schema():
    with open(SCHEMA_PATH, encoding="utf-8") as f:
        return json.load(f)


def post(client, body):
    return client.post("/api/palette", json=body)


def test_respuesta_real_cumple_el_esquema(client, schema):
    r = post(client, {"words": ["alegria", "fiesta", "sostenible"], "seed": 42, "palette_size": 5})
    assert r.status_code == 200
    Draft202012Validator(schema).validate(r.get_json())


@pytest.mark.parametrize("mode,size", [("light", 3), ("dark", 6)])
def test_esquema_en_modos_y_tamanos(client, schema, mode, size):
    r = post(client, {"words": ["terror"], "mode": mode, "palette_size": size, "seed": 1})
    data = r.get_json()
    Draft202012Validator(schema).validate(data)
    assert len(data["palette"]) == size


def test_misma_semilla_misma_respuesta(client):
    body = {"words": ["calma"], "seed": 5}
    a, b = post(client, body).get_json(), post(client, body).get_json()
    assert a["palette"] == b["palette"] and a["roles"] == b["roles"]


def test_fuente_de_cada_palabra(client):
    data = post(client, {"words": ["alegría", "zzzxqj"], "seed": 1}).get_json()
    sources = {w["word"]: w["source"] for w in data["perception"]["words"]}
    assert sources == {"alegria": "lexicon", "zzzxqj": "none"}


def test_sin_palabras_con_emocion_usa_uniforme_y_avisa(client):
    data = post(client, {"words": ["zzzxqj"], "seed": 1}).get_json()
    assert data["warnings"]
    assert len(set(data["perception"]["target_vector"])) == 1


@pytest.mark.parametrize("body", [
    {"words": []}, {"words": ["a"], "palette_size": 0}, {"words": ["a"], "palette_size": "abc"}, {},
])
def test_entradas_invalidas_devuelven_400_con_mensaje(client, body):
    r = post(client, body)
    assert r.status_code == 400
    assert isinstance(r.get_json()["error"], str)


def test_json_malformado_devuelve_400(client):
    r = client.post("/api/palette", data="{no es json", content_type="application/json")
    assert r.status_code == 400


def test_palabra_con_html_se_devuelve_como_texto(client):
    data = post(client, {"words": ["<img src=x onerror=alert(1)>"], "seed": 1}).get_json()
    assert data["perception"]["words"][0]["word"] == "<img src=x onerror=alert(1)>"


def test_health(client):
    for path in ("/health", "/api/health"):
        data = client.get(path).get_json()
        assert data["status"] == "ok" and data["lexicon_loaded"] is True


@pytest.mark.parametrize("path,needle", [
    ("/", "GENERADOR DE PALETAS"), ("/css/style.css", ".card"), ("/js/main.js", "requestPalette"),
    ("/js/render.js", "renderRoles"),
])
def test_frontend_se_sirve_como_estaticos(client, path, needle):
    r = client.get(path)
    assert r.status_code == 200 and needle in r.get_data(as_text=True)


def test_frontend_no_usa_innerhtml_con_datos():
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "frontend", "js")
    for name in os.listdir(root):
        with open(os.path.join(root, name), encoding="utf-8") as f:
            assert "innerHTML" not in f.read(), name


def test_dashboard_de_respaldo_en_la_respuesta(client, schema):
    data = post(client, {"words": ["salud"], "seed": 3}).get_json()
    assert data["dashboard"]["status"] == "fallback" and "<table" in data["dashboard"]["html"]
    assert post(client, {"words": ["salud"], "seed": 3, "generate_dashboard": False}
                ).get_json()["dashboard"]["status"] == "skipped"


ROLES_BODY = {"primary": "#1f6f5c", "secondary": "#3b5bdb", "accent": "#c92a63", "background": "#f6f8f7",
              "surface": "#e3ece9", "text": "#0b1512", "text_on_primary": "#ffffff"}


def test_endpoint_dashboard_devuelve_plantilla_con_los_colores(client):
    r = client.post("/api/dashboard", json={"roles": ROLES_BODY, "words": ["salud"], "use_llm": False})
    data = r.get_json()
    assert r.status_code == 200 and data["status"] == "fallback"
    assert "#1f6f5c" in data["html"] and "#c92a63" in data["html"]


@pytest.mark.parametrize("body", [
    {}, {"roles": {}, "words": ["a"]}, {"roles": dict(ROLES_BODY, primary="rojo"), "words": ["a"]},
    {"roles": dict(ROLES_BODY, text="#fff"), "words": ["a"]}, {"roles": ROLES_BODY, "words": []},
    {"roles": ROLES_BODY, "words": ["a"], "use_llm": "si"},
])
def test_endpoint_dashboard_valida_entrada(client, body):
    assert client.post("/api/dashboard", json=body).status_code == 400
