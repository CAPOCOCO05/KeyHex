# 006 · Dashboard de muestra generado por LLM

**Responsable:** C · **Temas:** modelos de lenguaje, transformers, prompting (Clases 8 a 10)

## Objetivo
Mostrar cómo se vería la paleta en un sistema real: un panel con barra lateral, encabezado, tarjetas de métricas, una tabla, botones y un formulario.

## Comportamiento
1. Construir el prompt a partir de `roles` y de las palabras clave (tema del dashboard). El prompt exige:
   - un solo archivo HTML con CSS interno, sin JS externo ni imágenes remotas;
   - usar **solo** variables CSS definidas con los hex de `roles`;
   - componentes mínimos: sidebar, header, 3 tarjetas, tabla, botón primario y secundario, alerta con `accent`.
2. Llamar al proveedor configurado (`LLM_PROVIDER`, `LLM_MODEL` en `.env`), con tiempo límite de 30 s.
3. **Validar** la respuesta:
   - HTML parseable;
   - extraer todos los colores (`#hex`, `rgb()`, nombres) y comparar con los permitidos;
   - quitar `<script>` y manejadores `on*` antes de mostrar;
   - componentes mínimos presentes.
4. Si falla la validación, reintentar una vez con los errores en el prompt; si vuelve a fallar, usar la plantilla fija `templates/dashboard_fallback.html` llenada con los roles (`status: "fallback"`).
5. Mostrar el HTML en un `<iframe sandbox>`.

## Experimentos propios
- Comparar al menos 2 versiones del prompt (zero-shot vs con ejemplo) y, si se puede, 2 modelos.
- Registrar por corrida: válido sí/no, colores fuera de paleta, componentes faltantes, tiempo, tokens.

## Criterios de aceptación
- [x] Sin API configurada, el sistema responde con `status: "fallback"` y el dashboard se ve. _(`backend/tests/test_dashboard.py`)_
- [x] Ningún dashboard mostrado contiene colores fuera de la lista permitida ni `<script>`. _(validador + sanear; pruebas con LLM falso)_
- [x] Tasa de dashboards válidos al primer intento reportada en `results/llm_runs.csv`. _(`llama2` 7B en CPU: **0 de 6** válidos (3 casos × zero-shot y con ejemplo; `results/llm_summary.csv`). En el diagnóstico, `llama2` declara las variables CSS en `:root` pero nunca las usa; el sistema siempre cayó a la plantilla fija con la paleta. Un modelo de mayor capacidad podría mejorar la tasa.)_
