// Comunicación con la API. Traduce los errores de red y de servidor a mensajes legibles.

const CONNECTION_ERROR = "No se pudo conectar con el servidor. Revisa que run.py esté en ejecución.";

async function request(url, options) {
  try {
    return await fetch(url, options);
  } catch (_) {
    throw new Error(CONNECTION_ERROR);
  }
}

export async function fetchMethods() {
  const response = await request("/methods");
  if (!response.ok) throw new Error("No se pudo cargar la lista de métodos.");
  return response.json();
}

export async function fetchPreview(expression, variable) {
  const response = await request("/preview", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ expression, variable }),
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorMessage(body, response.status));
  return body;
}

export async function solveIntegral(payload) {
  const response = await request("/solve", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const body = await response.json().catch(() => null);
  if (!response.ok) throw new Error(errorMessage(body, response.status));
  return body;
}

function errorMessage(body, status) {
  if (body && typeof body.detail === "string") return body.detail;
  if (body && Array.isArray(body.detail)) {
    // Errores de validación de Pydantic: { loc: ["body", "campo"], msg }
    return body.detail
      .map((item) => {
        const field = (item.loc || []).slice(1).join(".");
        return field ? `${field}: ${item.msg}` : item.msg;
      })
      .join("\n");
  }
  if (status === 504) return "El cálculo tardó demasiado. Prueba con una función más simple o menos intervalos.";
  return `El servidor respondió con un error (${status}).`;
}
