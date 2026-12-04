# 007 · API e interfaz

**Responsable:** D · Integra 002 a 006.

## API
- `POST /api/palette` según 001. Validación completa de entrada (tipos, rangos, longitud); errores 400 en español.
- `GET /api/health` reporta léxico, clasificador y LLM disponibles.
- Configuración en `.env` (nunca subir llaves al repo; `.env.example` sí).

## Interfaz (sobre la actual)
1. Entrada de palabras con chips (ya existe). Escapar texto: usar `textContent`, no `innerHTML`.
2. Selector de número de colores (3 a 6) y modo claro/oscuro.
3. Resultado en 4 bloques, en el orden del flujo:
   1. Paleta con HEX copiable (ya existe).
   2. **Roles**: tabla "elemento → color → por qué".
   ~~3. **Accesibilidad**: pares con su contraste y una marca AA.~~ _(retirado de la interfaz por decisión del equipo; la API sigue devolviendo esos datos)_
   4. **Dashboard**: iframe sandbox + botón para descargar el HTML. _(Se muestra en una columna a la derecha. Primero aparece al instante la plantilla con la paleta y, si hay LLM, se reemplaza al terminar; endpoint `POST /api/dashboard`.)_
~~4. Indicadores por palabra: de dónde salió su emoción (léxico, modelo o ninguna).~~ _(retirado de la interfaz por decisión del equipo; la API sigue devolviendo esos datos)_
~~5. Gráfica de convergencia del AG (`fitness_history`).~~ _(retirado de la interfaz por decisión del equipo; la API sigue devolviendo esos datos)_

## Mantenimiento
- `requirements.txt`, quitar imports sin uso, `pytest` en GitHub Actions.

## Criterios de aceptación
- [x] `palette_size=0`, `"abc"` o `words=[]` devuelven 400, no 500. _(`tests/test_api.py`)_
- [x] Una palabra `<img src=x onerror=alert(1)>` se muestra como texto. _(verificado en Chrome headless: se ve como texto y no se ejecuta)_
- [x] Flujo completo en menos de 40 s con LLM y menos de 5 s sin él. _(sin LLM ≈ 2 s con el modelo precalentado y hasta ≈ 5 s según la máquina; con LLM, límite total de 35 s)_
