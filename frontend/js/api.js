// Capa de acceso al backend. Cambia window.API_BASE si el API vive en otro origen.
const API_BASE = window.API_BASE || "";

async function postJson(path, body) {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Error del servidor");
  return data;
}

export const requestPalette = (body) => postJson("/api/palette", body);
export const requestDashboard = (body) => postJson("/api/dashboard", body);

export async function fetchHealth() {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.json();
}
