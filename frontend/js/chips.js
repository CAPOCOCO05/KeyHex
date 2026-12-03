// Estado y vista de las palabras clave (chips).
import { $, setStatus } from "./dom.js";

export const MAX_WORDS = 10;
let keywords = [];
let onChange = () => {};

export const getKeywords = () => [...keywords];
export const setOnChange = (fn) => { onChange = fn; };

export function addWord(word) {
  const w = word.trim().toLowerCase();
  if (!w || keywords.includes(w)) return;
  if (keywords.length >= MAX_WORDS) { setStatus(`Maximo ${MAX_WORDS} palabras.`); return; }
  keywords.push(w);
  renderChips();
}

export function removeWord(w) {
  keywords = keywords.filter(k => k !== w);
  renderChips();
}

export function clearWords() {
  keywords = [];
  renderChips();
  onChange();
}

export function renderChips() {
  const c = $("chips");
  c.replaceChildren();
  if (!keywords.length) {
    const hint = document.createElement("span");
    hint.className = "placeholder-text";
    hint.textContent = "Agrega palabras arriba para comenzar";
    c.appendChild(hint);
    return;
  }
  keywords.forEach(w => {
    const div = document.createElement("div");
    div.className = "chip";
    div.appendChild(document.createTextNode(w));  // textContent: evita XSS
    const btn = document.createElement("button");
    btn.textContent = "×";
    btn.addEventListener("click", () => removeWord(w));
    div.appendChild(btn);
    c.appendChild(div);
  });
}
