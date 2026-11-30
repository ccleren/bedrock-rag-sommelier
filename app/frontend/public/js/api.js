// Cliente de la API (mismo origen: nginx hace de proxy de /api/ al backend).

const BASE = "/api";

export class ApiError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

const FALLBACK = {
  0: "No hemos podido conectar con la tienda. Revisa tu conexión e inténtalo de nuevo.",
  404: "No hemos encontrado lo que buscas.",
  429: "Has hecho muchas preguntas seguidas. Espera un minuto y vuelve a intentarlo.",
  502: "El sumiller no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.",
  503: "El sumiller no está disponible ahora mismo. Inténtalo de nuevo en unos minutos.",
};

async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      headers: { Accept: "application/json", ...(options.body ? { "Content-Type": "application/json" } : {}) },
      ...options,
    });
  } catch {
    throw new ApiError(0, FALLBACK[0]);
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const detail = data && typeof data.detail === "string" ? data.detail : null;
    throw new ApiError(
      response.status,
      detail || FALLBACK[response.status] || "Algo ha fallado. Inténtalo de nuevo.",
    );
  }
  return data;
}

const cache = new Map();

function cached(path) {
  if (!cache.has(path)) {
    cache.set(
      path,
      request(path).catch((err) => {
        cache.delete(path);
        throw err;
      }),
    );
  }
  return cache.get(path);
}

export const api = {
  filters: () => cached("/filters"),
  wines: (params = {}) => {
    const query = new URLSearchParams();
    for (const [key, value] of Object.entries(params)) {
      if (value !== "" && value !== null && value !== undefined) query.set(key, value);
    }
    const qs = query.toString();
    return request(`/wines${qs ? `?${qs}` : ""}`);
  },
  wine: (id) => cached(`/wines/${encodeURIComponent(id)}`),
  pages: () => cached("/guides"),
  page: (id) => cached(`/guides/${encodeURIComponent(id)}`),
  chat: (message, wineId) =>
    request("/chat", {
      method: "POST",
      body: JSON.stringify({ message, wine_id: wineId || null }),
    }),
};
