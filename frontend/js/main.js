// Punto de entrada del frontend: conecta la interfaz con la API.
import { requestPalette } from "./api.js";
import { addWord, clearWords, getKeywords, renderChips, setOnChange } from "./chips.js";
import { $, setStatus, show } from "./dom.js";
import * as view from "./render.js";

async function generatePalette() {
  const words = getKeywords();
  if (!words.length) { setStatus("Agrega al menos una palabra clave."); return; }

  const btn = $("gen-btn");
  btn.disabled = true;
  setStatus("Evolucionando colores...", true);
  try {
    const data = await requestPalette({
      words,
      palette_size: parseInt($("pal-size").value, 10),
      mode: $("mode-select").value,
    });
    const hexes = data.palette.map(c => c.hex);
    view.renderPalette(hexes);
    view.renderMonochromatic(hexes);
    view.renderRoles(data.roles);
    view.renderAccessibility(data.accessibility);
    view.renderWordSources(data.perception.words);
    view.renderConvergence(data.optimizer);
    view.renderWarnings(data.warnings || []);
    view.renderDashboard(data.dashboard);
    show("palette-result");
    ["roles-card", "access-card", "percept-card", "converge-card", "mono-card"].forEach(id => show(id));
    setStatus(`Generado en ${data.optimizer.time_ms}ms`);
  } catch (err) {
    setStatus(`Error: ${err.message}`);
  } finally {
    btn.disabled = false;
  }
}

$("word-input").addEventListener("keydown", e => {
  if (e.key === "Enter") { addWord(e.target.value); e.target.value = ""; }
});
$("pal-size").addEventListener("input", e => { $("pal-size-out").textContent = e.target.value; });
$("gen-btn").addEventListener("click", generatePalette);
$("clear-btn").addEventListener("click", clearWords);
setOnChange(view.hideResults);
renderChips();
