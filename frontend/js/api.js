// Capa de acceso al backend. Cambia window.API_BASE si el API vive en otro origen.
const API_BASE = window.API_BASE || "";

export async function requestPalette(body) {
  const res = await fetch(`${API_BASE}/api/palette`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Error del servidor");
  return data;
}
