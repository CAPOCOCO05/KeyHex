// Punto de entrada del frontend: conecta la interfaz con la API.
import { fetchHealth, requestDashboard, requestPalette } from "./api.js";
import { addWord, clearWords, getKeywords, renderChips, setOnChange } from "./chips.js";
import { $, setStatus, show } from "./dom.js";
import * as view from "./render.js";

let currentRun = 0;       // invalida respuestas viejas si el usuario genera otra paleta
let llmAvailable = false;

function rolesToHex(roles) {
  return Object.fromEntries(Object.entries(roles).map(([role, info]) => [role, info.hex]));
}

// Paso 1: plantilla con los colores al instante. Paso 2 (si hay LLM): se reemplaza al terminar.
async function loadDashboard(roles, words, run) {
  const body = { roles: rolesToHex(roles), words };
  const preview = await requestDashboard({ ...body, use_llm: false });
  if (run !== currentRun) return;
  view.renderDashboard(preview, llmAvailable ? "Vista previa con tu paleta. Mejorando con IA (puede tardar un par de minutos)..." : "Vista previa con tu paleta");
  if (!llmAvailable) return;
  try {
    const generated = await requestDashboard({ ...body, use_llm: true });
    if (run !== currentRun) return;
    view.renderDashboard(generated, generated.status === "ok" ? undefined
      : "Se mantiene la plantilla con tu paleta: el dashboard de la IA no paso la validacion.");
  } catch (err) {
    if (run === currentRun) view.renderDashboard(preview, `Vista previa con tu paleta (IA no disponible: ${err.message})`);
  }
}

async function generatePalette() {
  const words = getKeywords();
  if (!words.length) { setStatus("Agrega al menos una palabra clave."); return; }

  const btn = $("gen-btn");
  const run = ++currentRun;
  btn.disabled = true;
  setStatus("Evolucionando colores...", true);
  try {
    const data = await requestPalette({
      words,
      palette_size: parseInt($("pal-size").value, 10),
      mode: $("mode-select").value,
      generate_dashboard: false,  // el dashboard se pide aparte para no hacer esperar a la paleta
    });
    const hexes = data.palette.map(c => c.hex);
    view.renderPalette(hexes);
    view.renderMonochromatic(hexes);
    view.renderRoles(data.roles);
    view.renderWarnings(data.warnings || []);
    show("palette-result");
    ["roles-card", "mono-card"].forEach(id => show(id));
    setStatus(`Generado en ${data.optimizer.time_ms}ms`);
    btn.disabled = false;
    await loadDashboard(data.roles, words, run);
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
setOnChange(() => { currentRun++; view.hideResults(); });  // Limpiar tambien descarta respuestas en curso
renderChips();
view.renderEdgeStrips();
fetchHealth().then(h => { llmAvailable = Boolean(h.llm_available); }).catch(() => {});
