// Vistas del resultado: paleta, variaciones, roles, accesibilidad, percepcion, convergencia y dashboard.
import { hexToHsl, hslToHex, luminance } from "./color.js";
import { $, makeCell, show } from "./dom.js";

export const RESULT_CARDS = ["roles-card", "access-card", "percept-card", "converge-card",
                             "dashboard-card", "mono-card"];

const ROLE_LABELS = {
  primary: "Principal", secondary: "Secundario", accent: "Acento",
  background: "Fondo", surface: "Superficie", text: "Texto", text_on_primary: "Texto sobre principal",
};
const SOURCE_LABELS = {
  lexicon: "Lexico NRC", model: "Modelo (embeddings + clasificador)", none: "Sin emocion conocida (ignorada)",
};

export function hideResults() {
  show("palette-result", false);
  RESULT_CARDS.forEach(id => show(id, false));
}

function copyHex(hex, idx) {
  navigator.clipboard.writeText(hex);
  const t = $(`toast-${idx}`);
  t.classList.add("show");
  setTimeout(() => t.classList.remove("show"), 1200);
}

export function renderPalette(hexes) {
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

export function renderAccessibility(acc) {
  const body = document.querySelector("#access-table tbody");
  body.replaceChildren();
  acc.pairs.forEach(p => {
    const tr = document.createElement("tr");
    tr.append(makeCell(ROLE_LABELS[p.fg] || p.fg), makeCell(ROLE_LABELS[p.bg] || p.bg),
              makeCell(`${p.ratio}:1`), makeCell(p.aa ? "✔ AA" : "✘ No cumple"));
    body.appendChild(tr);
  });
  $("access-note").textContent = acc.note || "";
}

export function renderWordSources(words) {
  const box = $("word-sources");
  box.replaceChildren();
  words.forEach(w => {
    const line = document.createElement("div");
    const conf = w.confidence !== undefined ? ` (confianza ${w.confidence})` : "";
    line.textContent = `${w.word}: ${SOURCE_LABELS[w.source] || w.source}${conf}`;
    box.appendChild(line);
  });
}

export function renderWarnings(warnings) {
  $("warnings").textContent = warnings.join(" ");
}

export function renderConvergence(opt) {
  const canvas = $("converge-chart");
  const ctx = canvas.getContext("2d");
  const hist = opt.fitness_history;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  const pad = 24, w = canvas.width - 2 * pad, h = canvas.height - 2 * pad;
  const min = Math.min(...hist), max = Math.max(...hist), span = (max - min) || 1;
  ctx.strokeStyle = "#194c47";
  ctx.lineWidth = 2;
  ctx.beginPath();
  hist.forEach((f, i) => {
    const x = pad + (hist.length > 1 ? (i / (hist.length - 1)) * w : 0);
    const y = pad + h - ((f - min) / span) * h;
    if (i === 0) ctx.moveTo(x, y); else ctx.lineTo(x, y);
  });
  ctx.stroke();
  ctx.fillStyle = "#444";
  ctx.font = "11px sans-serif";
  ctx.fillText(max.toFixed(3), 2, pad);
  ctx.fillText(min.toFixed(3), 2, pad + h);
  $("converge-note").textContent = `${opt.generations_run} generaciones · fitness final ${opt.fitness}`;
}

export function renderDashboard(dash) {
  if (!dash.html) { show("dashboard-card", false); return; }
  show("dashboard-card", true);
  $("dashboard-frame").srcdoc = dash.html;  // iframe con sandbox (sin scripts)
  const labels = { ok: `Generado por ${dash.provider}`, fallback: dash.message || "Plantilla fija" };
  $("dashboard-note").textContent = labels[dash.status] || "";
  $("dashboard-download").onclick = () => {
    const url = URL.createObjectURL(new Blob([dash.html], { type: "text/html" }));
    const a = Object.assign(document.createElement("a"), { href: url, download: "dashboard.html" });
    a.click();
    URL.revokeObjectURL(url);
  };
}
