# Specs SDD · Generador de paletas con IA

Estructura pensada para Spec-Driven Development (sirve igual con GitHub Spec Kit o solo con Markdown en el repo).

| Archivo | Qué define | Responsable sugerido |
|---|---|---|
| `constitution.md` | Reglas que no se negocian (stack, calidad, ética, reproducibilidad) | Todo el equipo |
| `00-estado-actual.md` | Qué hace hoy el código de bioinspirado y qué falla | Todo el equipo (leer primero) |
| `specs/001-contrato-datos.md` | JSON que conecta todos los módulos | Todo el equipo (se firma primero) |
| `specs/002-percepcion-semantica.md` | Palabras → vector emocional con embeddings | A (NLP) |
| `specs/003-clasificador-emociones.md` | Modelo supervisado palabra → emociones + métricas | A (NLP) |
| `specs/004-optimizador-ag.md` | Refactor del AG existente + fitness con accesibilidad | B (Optimización) |
| `specs/005-roles-ui.md` | Asignar color a cada elemento de interfaz | B (Optimización) |
| `specs/006-dashboard-llm.md` | Prompt al LLM, generación y validación del dashboard | C (LLM) |
| `specs/007-api-frontend.md` | Endpoints Flask y la interfaz | D (Integración) |
| `specs/008-experimentos-metricas.md` | Casos de prueba, variantes, métricas y encuesta | D + todos |

## Orden de trabajo
1. Leer `00-estado-actual.md` y acordar `constitution.md`.
2. Cerrar `001-contrato-datos.md` (nadie programa antes de esto).
3. Cada quien pasa su spec a `plan.md` (cómo) y `tasks.md` (lista de tareas) en su carpeta.
4. Implementar en ramas por spec; cada PR referencia su spec y sus criterios de aceptación.
5. 008 corre al final sobre el sistema integrado; sus resultados alimentan el reporte.

## Mapeo a los puntos del profesor
- Punto 2 y 3 (problemática y justificación): `constitution.md` §Propósito + encuesta de 008.
- Punto 4 (herramientas y métodos): specs 002–007.
- Punto 5 (casos de prueba): 008 §Casos.
- Punto 6 (métricas): 003 §Métricas + 008 §Métricas.
- Punto 7 (mejoras): 008 §Análisis de fallos.
- Punto 8 (reporte): se arma con todo lo anterior.
