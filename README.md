# KeyHex · Generador de paletas de color con IA

El usuario escribe palabras clave y el sistema devuelve una **paleta**, el **rol de cada color** en la
interfaz (con contraste WCAG AA) y una **vista previa de un dashboard** con esa paleta.

Flujo: **palabras → perfil emocional → paleta → roles de UI → dashboard de muestra**.

Es un agente basado en utilidad (percepción → estado emocional de 8 dimensiones → utilidad = coherencia
emocional + armonía + accesibilidad). Detalle en [`specs/`](specs/README.md) (Spec-Driven Development).

## Arquitectura en capas

```
frontend/                      Capa de presentación (HTML + CSS + módulos JS, sin build)
  index.html, css/, js/        api.js · chips.js · render.js · color.js · dom.js · main.js

backend/
  run.py                       Punto de entrada (python -m backend.run)
  app/
    api/                       Capa HTTP: rutas Flask y validación de entrada (sin lógica de negocio)
    services/                  Casos de uso: percepción, roles, dashboard (LLM), orquestación
    domain/                    Reglas puras: color/WCAG, algoritmo genético, modelo emocional
    infrastructure/            E/S: léxico NRC, embeddings, clasificador, cliente LLM, bitácora CSV
    container.py               Crea bajo demanda los recursos pesados (inyección de dependencias)
    config.py                  Rutas y variables de entorno (.env)
  scripts/                     train_classifier · run_experiments · measure_coverage
  schemas/                     JSON Schema del contrato de datos (specs/001)
  data/, models/, tests/
results/                       CSV y gráficas de clasificador y experimentos
specs/                         Especificaciones (qué y por qué)
```

Dependencias permitidas: `api → services → domain` e `infrastructure → domain`. El dominio no importa
nada de las otras capas. Flask sirve `frontend/` como estáticos y expone la API en `/api/*`.

## Puesta en marcha

```bash
pip install -r backend/requirements.txt
python -m backend.run            # http://localhost:5000
pytest -q                        # pruebas
```

Opcional: copia `.env.example` a `.env` para activar el LLM (`LLM_PROVIDER=ollama|openai`). Sin LLM se
muestra una plantilla fija de dashboard con los colores de los roles.
Con modelos locales pequeños en CPU (p. ej. `llama2` 7B) el dashboard del LLM casi nunca pasa la
validación y se usa la plantilla fija; el sistema funciona igual. Ver `results/llm_summary.csv`.

## Comandos útiles (desde la raíz)

| Comando | Qué hace |
|---|---|
| `python -m backend.scripts.train_classifier --seed 42` | Entrena y evalúa el clasificador palabra→emociones (`results/classifier_metrics.csv`, gráficas) |
| `python -m backend.scripts.run_experiments --seed 42 --runs 10` | Compara V0 (aleatoria), V1 (sistema original) y V2 (nuevo) en 30 casos |
| `python -m backend.scripts.measure_coverage` | Cobertura semántica sobre 50 palabras de proyectos |

La primera ejecución descarga el modelo de embeddings `paraphrase-multilingual-MiniLM-L12-v2` (~470 MB).

## API

`POST /api/palette` (contrato en `specs/001-contrato-datos.md`), `GET /api/health`, `GET /api/emotions`.

## Datos y ética

- `backend/data/Spanish-NRC-EmoLex.txt`: NRC Emotion Lexicon (Mohammad & Turney), de uso libre para
  investigación; **revisa su licencia antes de redistribuirlo o usarlo comercialmente**.
- Las asociaciones color-emoción del optimizador están definidas a mano y tienen sesgo cultural
  (Jonauskaite et al., 2020); se declaran como limitación.
- Las llaves del LLM van solo en `.env` (ignorado por git).
