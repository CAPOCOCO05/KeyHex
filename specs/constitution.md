# Constitución del proyecto

## Propósito
Ayudar a estudiantes y desarrolladores sin formación en diseño a elegir colores para sus sistemas. El usuario escribe palabras clave y el sistema devuelve una paleta, el rol de cada color en la interfaz y una vista previa de un dashboard con esa paleta.

Flujo: **palabras → perfil emocional → paleta → roles de UI → dashboard de muestra**.

## Enfoque de IA (obligatorio para la materia)
El sistema se modela como un **agente basado en utilidad** (Clase 4):
- **Percepción (sensores):** palabras clave del usuario.
- **Estado interno:** vector emocional de 8 dimensiones (Plutchik / NRC).
- **Función de utilidad:** coherencia emocional + armonía + accesibilidad (contraste WCAG).
- **Acciones (actuadores):** entregar la paleta, la asignación de roles y el dashboard.
- **Entorno:** parcialmente observable, porque no todas las palabras tienen significado emocional conocido.

Se describe además con PEAS y se justifica como **paradigma híbrido** (Clase 2): reglas simbólicas (WCAG, roles) + modelos conexionistas (embeddings, clasificador, LLM).

El algoritmo genético se conserva como optimizador interno, pero **no es la aportación principal**. La aportación de IA está en los embeddings, el clasificador evaluado con métricas y el LLM.

## Principios
1. **Contrato primero.** Los módulos solo se comunican mediante el JSON de `001-contrato-datos.md`. Un cambio al contrato requiere acuerdo del equipo.
2. **Reproducibilidad.** Todo proceso aleatorio acepta `seed`. Los experimentos se corren con semillas fijas y se guardan en CSV.
3. **Accesibilidad no negociable.** Todo par texto/fondo que el sistema recomiende debe tener contraste ≥ 4.5:1 (WCAG AA). Si no se puede, el sistema lo dice.
4. **El LLM no decide los colores.** El LLM solo maqueta con la paleta recibida. Un validador rechaza cualquier color que no esté en la paleta.
5. **Degradación elegante.** Sin internet o sin API del LLM, el sistema sigue entregando paleta y roles; solo falta el dashboard generado (se muestra una plantilla fija).
6. **Medible.** Cada spec tiene criterios de aceptación verificables con pruebas automáticas (`pytest`).

## Stack
- Python 3.11+, Flask (ya existe), numpy, scikit-learn, pytest.
- Embeddings: `sentence-transformers` (modelo multilingüe, p. ej. `paraphrase-multilingual-MiniLM-L12-v2`) o fastText en español.
- LLM: uno con tier gratuito o local (p. ej. Ollama). La elección queda en `006`.
- Frontend: HTML, CSS y JS (ya existe).
- Repositorio en GitHub, una rama por spec, revisión cruzada en cada PR.

## Fuera de alcance
- Generar sistemas completos o código de producción para el usuario.
- Entrenar un LLM o una CNN propios.
- Cuentas de usuario y persistencia en base de datos.

## Ética y datos
- NRC EmoLex se usa bajo su licencia de investigación y se cita.
- La encuesta a estudiantes es anónima y voluntaria.
- El reporte menciona que las asociaciones color-emoción tienen sesgo cultural (Jonauskaite et al., 2020).
