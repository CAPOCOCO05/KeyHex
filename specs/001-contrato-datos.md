# 001 · Contrato de datos

**Estado:** borrador · **Dueños:** todo el equipo · **Bloquea:** 002–008

## Objetivo
Definir el único formato con el que se comunican los módulos, para que los 4 integrantes trabajen en paralelo.

## Entrada (`POST /api/palette`)
```json
{
  "words": ["tecnología", "sostenible"],
  "palette_size": 5,
  "mode": "light",
  "seed": 42,
  "generate_dashboard": true
}
```
- `words`: 1 a 10 cadenas no vacías, máx. 30 caracteres cada una.
- `palette_size`: entero 3 a 6 (por defecto 5).
- `mode`: `"light"` o `"dark"` (por defecto `"light"`).
- `seed`: entero opcional.
- `generate_dashboard`: booleano (por defecto `true`).

## Salida
```json
{
  "perception": {
    "words": [
      {"word": "tecnologia", "source": "lexicon", "vector": [0,0.5,0,0,0.2,0,0.1,0.7]},
      {"word": "sostenible", "source": "model",   "vector": [0,0.3,0,0,0.4,0,0,0.6], "confidence": 0.71}
    ],
    "target_vector": [0,0.42,0,0,0.31,0,0.05,0.66],
    "emotions": ["anger","anticipation","disgust","fear","joy","sadness","surprise","trust"]
  },
  "palette": [
    {"hex": "#1f6f5c", "hsl": [165, 56, 28]}
  ],
  "roles": {
    "primary":    {"hex": "#1f6f5c", "reason": "Tono con mayor afinidad a 'trust'"},
    "secondary":  {"hex": "...", "reason": "..."},
    "accent":     {"hex": "...", "reason": "..."},
    "background": {"hex": "...", "reason": "..."},
    "surface":    {"hex": "...", "reason": "..."},
    "text":       {"hex": "...", "reason": "..."},
    "text_on_primary": {"hex": "...", "reason": "..."}
  },
  "accessibility": {
    "pairs": [{"fg": "text", "bg": "background", "ratio": 9.8, "aa": true}],
    "all_aa": true
  },
  "optimizer": {"fitness": 0.81, "fitness_history": [0.42, 0.55], "generations_run": 150, "time_ms": 2300},
  "dashboard": {"status": "ok", "html": "<!DOCTYPE html>...", "provider": "ollama:llama3.1", "violations": []}
}
```

## Reglas
- `source` ∈ {`lexicon`, `model`, `none`}. `none` significa que la palabra no aportó vector.
- Los colores de `roles` **siempre** salen de `palette` o son blanco/negro/derivados de tono de la paleta; ningún módulo inventa colores.
- `dashboard.status` ∈ {`ok`, `fallback`, `skipped`, `error`}.
- Errores de entrada: HTTP 400 con `{"error": "mensaje en español"}`.

## Criterios de aceptación
- [x] Existe `schemas/palette_response.json` (JSON Schema) y una prueba valida una respuesta real contra él. _(`tests/test_api.py`)_
- [ ] Los cuatro integrantes aprobaron el PR del contrato.
