"""Fabrica de la aplicacion Flask (capa de presentacion: API + frontend estatico)."""
import logging

from flask import Flask, send_from_directory

from backend.app import container
from backend.app.api.routes import api
from backend.app.config import FRONTEND_DIR, load_dotenv


def create_app() -> Flask:
    load_dotenv()
    logging.basicConfig(level=logging.INFO, format="[%(name)s] %(message)s")
    # El frontend (HTML/CSS/JS) vive en /frontend y Flask lo sirve como archivos estaticos
    app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
    app.register_blueprint(api)

    @app.route("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    container.get_lexicon()  # falla temprano si falta el lexico
    return app
