// Helpers de DOM seguros: siempre textContent para datos del usuario o del servidor.
export const $ = (id) => document.getElementById(id);

export function setStatus(text, loading = false) {
  const msg = $("status-msg");
  if (!msg) return;
  msg.textContent = "";
  if (loading) {
    const spinner = document.createElement("span");
    spinner.className = "spinner";
    msg.appendChild(spinner);
  }
  msg.appendChild(document.createTextNode(text));
}

export function makeCell(content, className) {
  const td = document.createElement("td");
  if (className) td.className = className;
  if (content instanceof Node) td.appendChild(content);
  else td.textContent = content;
  return td;
}

export function show(id, visible = true) {
  $(id).classList.toggle("hidden", !visible);
}
