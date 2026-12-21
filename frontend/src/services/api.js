const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

export function getToken() {
  return localStorage.getItem("twiggy_token") || "";
}

export function setToken(token) {
  if (token) {
    localStorage.setItem("twiggy_token", token);
  } else {
    localStorage.removeItem("twiggy_token");
  }
}

async function request(path, options = {}) {
  const headers = {
    "Content-Type": "application/json",
    ...(options.headers || {}),
  };
  const token = getToken();
  if (token) {
    headers.Authorization = `Bearer ${token}`;
  }
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }
  if (!response.ok) {
    const message = (data && (data.detail || data.error)) || `Request failed (${response.status})`;
    const error = new Error(message);
    error.status = response.status;
    error.data = data;
    throw error;
  }
  return data;
}

export const api = {
  health: () => request("/api/health"),
  register: (payload) => request("/api/auth/register", { method: "POST", body: JSON.stringify(payload) }),
  login: (payload) => request("/api/auth/login", { method: "POST", body: JSON.stringify(payload) }),
  getMe: () => request("/api/auth/me"),
  updateMe: (payload) => request("/api/auth/me", { method: "PUT", body: JSON.stringify(payload) }),
  searchRestaurants: (params = {}) => {
    const search = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "" && value !== false) {
        search.set(key, String(value));
      }
    });
    const qs = search.toString();
    return request(`/api/restaurants${qs ? `?${qs}` : ""}`);
  },
  getRestaurant: (restaurantId) => request(`/api/restaurants/${restaurantId}`),
  getMenu: (restaurantId, params = {}) => {
    const search = new URLSearchParams();
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== null && value !== "") {
        search.set(key, String(value));
      }
    });
    const qs = search.toString();
    return request(`/api/restaurants/${restaurantId}/menu${qs ? `?${qs}` : ""}`);
  },
  getCart: () => request("/api/cart"),
  addToCart: (dishId, quantity = 1) =>
    request("/api/cart/items", {
      method: "POST",
      body: JSON.stringify({ dish_id: dishId, quantity }),
    }),
  updateCartItem: (dishId, quantity) =>
    request(`/api/cart/items/${dishId}`, {
      method: "PUT",
      body: JSON.stringify({ quantity }),
    }),
  removeCartItem: (dishId) =>
    request(`/api/cart/items/${dishId}`, {
      method: "DELETE",
    }),
  clearCart: () => request("/api/cart", { method: "DELETE" }),
  previewOrder: (payload = {}) =>
    request("/api/orders/preview", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  placeOrder: (payload) =>
    request("/api/orders/place", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  listOrders: () => request("/api/orders"),
  trackOrder: (orderId) => request(`/api/orders/${orderId}`),
  cancelOrder: (orderId) => request(`/api/orders/${orderId}/cancel`, { method: "POST" }),
  advanceOrder: (orderId) => request(`/api/orders/${orderId}/advance`, { method: "POST" }),
  sendChat: (userMessage) =>
    request("/api/chat", {
      method: "POST",
      body: JSON.stringify({ user_message: userMessage }),
    }),
  getChatHistory: () => request("/api/chat/history"),
  clearChatHistory: () => request("/api/chat/history", { method: "DELETE" }),
  transcribeAudio: async (audioBlob, filename = "voice.webm") => {
    const formData = new FormData();
    formData.append("audio", audioBlob, filename);
    const headers = {};
    const token = getToken();
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }
    const response = await fetch(`${API_BASE}/api/voice/transcribe`, {
      method: "POST",
      headers,
      body: formData,
    });
    let data = null;
    try {
      data = await response.json();
    } catch {
      data = null;
    }
    if (!response.ok) {
      throw new Error((data && (data.detail || data.error)) || "Voice transcription failed.");
    }
    return data;
  },
};
