const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const err = await response.json();
      if (typeof err.detail === "string") message = err.detail;
    } catch {
      // ignore non-JSON errors
    }
    throw new Error(message);
  }

  return response.json();
}

export function fetchPlatforms() {
  return request("/platforms");
}

export function fetchProducts({ q = "", platform = "", availableOnly = false, sort = "price_asc" } = {}) {
  const params = new URLSearchParams();
  if (q.trim()) params.set("q", q.trim());
  if (platform) params.set("platform", platform);
  if (availableOnly) params.set("available_only", "true");
  if (sort) params.set("sort", sort);

  const query = params.toString();
  return request(`/products${query ? `?${query}` : ""}`);
}

export function fetchProductHistory(productId) {
  return request(`/products/${productId}/history`);
}

export function triggerProviderRefresh() {
  return request("/providers/refresh", { method: "POST" });
}
