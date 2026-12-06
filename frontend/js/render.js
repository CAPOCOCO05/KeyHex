// Vistas del resultado: paleta, variaciones, roles y dashboard.
import { hexToHsl, hslToHex, luminance } from "./color.js";
import { $, makeCell, show } from "./dom.js";

export const RESULT_CARDS = ["roles-card", "mono-card"];

const ROLE_LABELS = {
  primary: "Principal", secondary: "Secundario", accent: "Acento",
  background: "Fondo", surface: "Superficie", text: "Texto", text_on_primary: "Texto sobre principal",
};

// Margen lateral: degradado vertical difuminado que cicla por los colores de la paleta (o una muestra neutra).
const DEFAULT_STRIP_COLORS = ["#d9d5cc", "#b8b2a7", "#8e8a82", "#c9c2b4", "#a39e94", "#e4e0d6"];
const STRIP_STOPS = 12;

export function renderEdgeStrips(colors = DEFAULT_STRIP_COLORS) {
  [["edge-left", 0], ["edge-right", Math.floor(colors.length / 2) + 1]].forEach(([id, offset]) => {
    const stops = Array.from({ length: STRIP_STOPS }, (_, i) => colors[(i + offset) % colors.length]);
    $(id).style.background = `linear-gradient(to bottom, ${stops.join(", ")})`;
  });
}

export function hideResults() {
  renderEdgeStrips();
  show("palette-result", false);
  RESULT_CARDS.forEach(id => show(id, false));
  resetDashboard();
}

function copyHex(hex, idx) {
  navigator.clipboard.writeText(hex);
  const t = $(`toast-${idx}`);
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 1200);
}

export function renderPalette(hexes) {
  renderEdgeStrips(hexes);
  const row = $("swatch-row");
  row.replaceChildren();
  hexes.forEach((hex, i) => {
    const sw = document.createElement("div");
    sw.className = "swatch";
    sw.style.backgroundColor = hex;
    const label = document.createElement("span");
    label.className = "swatch-hex";
    label.style.color = luminance(hex) > 0.5 ? "#1a1a18" : "#ffffff";
    label.textContent = hex;
    const toast = document.createElement("div");
    toast.className = "toast";
    toast.id = `toast-${i}`;
    toast.textContent = "Copiado";
    sw.append(label, toast);
    sw.addEventListener("click", () => copyHex(hex, i));
    row.appendChild(sw);
  });
}

export function renderMonochromatic(palette) {
  const container = $("mono-container");
  container.replaceChildren();
  const steps = [20, 35, 50, 65, 80];
  // Filtrar colores con tonos demasiado similares (diferencia < 20 grados)
  const unique = [];
  palette.forEach(hex => {
    const [h] = hexToHsl(hex);
    const dup = unique.some(prev => {
      const [ph] = hexToHsl(prev);
      return Math.min(Math.abs(h - ph), 360 - Math.abs(h - ph)) < 20;
    });
    if (!dup) unique.push(hex);
  });
  unique.forEach(hex => {
    const [h, s] = hexToHsl(hex);
    const row = document.createElement("div");
    row.className = "mono-row";
    steps.forEach(l => {
      const varHex = hslToHex(h, s, l);
      const swatch = document.createElement("div");
      swatch.className = "mono-swatch";
      swatch.style.backgroundColor = varHex;
      const label = document.createElement("span");
      label.className = "swatch-hex";
      label.style.cssText = `color:${luminance(varHex) > 0.5 ? "#1a1a18" : "#ffffff"};position:absolute;bottom:4px;left:0;right:0;text-align:center;`;
      label.textContent = varHex;
      swatch.appendChild(label);
      swatch.addEventListener("click", () => navigator.clipboard.writeText(varHex));
      row.appendChild(swatch);
    });
    container.appendChild(row);
  });
}

function colorChip(hex) {
  const wrap = document.createElement("span");
  const dot = document.createElement("span");
  dot.style.cssText = `display:inline-block;width:1.1em;height:1.1em;border-radius:3px;border:1px solid #0003;vertical-align:middle;margin-right:.4em;background:${hex}`;
  wrap.append(dot, document.createTextNode(hex));
  return wrap;
}

export function renderRoles(roles) {
  const body = document.querySelector("#roles-table tbody");
  body.replaceChildren();
  Object.entries(roles).forEach(([role, info]) => {
    const tr = document.createElement("tr");
    tr.append(makeCell(ROLE_LABELS[role] || role), makeCell(colorChip(info.hex)), makeCell(info.reason));
    body.appendChild(tr);
  });
}

export function renderWarnings(warnings) {
  $("warnings").textContent = warnings.join(" ");
}

// El dashboard es solo una imagen de ejemplo: nada dentro del iframe debe responder a clics.
const INERT_STYLE = "<style>a,button,input,select,textarea,label,summary{pointer-events:none!important;cursor:default!important}</style>";

export function makeInert(html) {
  return /<\/head>/i.test(html) ? html.replace(/<\/head>/i, `${INERT_STYLE}</head>`) : INERT_STYLE + html;
}

export function resetDashboard() {
  show("dashboard-placeholder", true);
  show("dashboard-frame", false);
  show("dashboard-download", false);
  $("dashboard-frame").srcdoc = "";
  $("dashboard-note").textContent = "";
}

// Muestra el HTML del dashboard en el iframe con sandbox (sin scripts). `note` reemplaza la nota por defecto.
export function renderDashboard(dash, note) {
  if (!dash.html) { resetDashboard(); return; }
  show("dashboard-placeholder", false);
  show("dashboard-frame", true);
  show("dashboard-download", true);
  $("dashboard-frame").srcdoc = makeInert(dash.html);
  const defaults = { ok: `Generado por ${dash.provider}`, fallback: dash.message || "Plantilla fija" };
  $("dashboard-note").textContent = note ?? defaults[dash.status] ?? "";
  $("dashboard-download").onclick = () => {
    const url = URL.createObjectURL(new Blob([dash.html], { type: "text/html" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "dashboard.html" });
    a.click();
    URL.revokeObjectURL(url);
  };
}
