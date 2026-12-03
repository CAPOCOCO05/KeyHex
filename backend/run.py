"""Punto de entrada: python -m backend.run  (desde la raiz del repositorio)."""
import os

from backend.app import container, create_app

app = create_app()

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "1") == "1"
    # Con el recargador de debug, solo el proceso hijo sirve peticiones: se precalienta alli
    if not debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        container.warm_up_async()
    app.run(debug=debug, port=int(os.environ.get("PORT", "5000")))
