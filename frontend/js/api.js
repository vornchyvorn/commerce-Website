// Base URL of the Flask API. Change this if you deploy the backend elsewhere.
const API_BASE = "http://127.0.0.1:5000/api";

function getToken() {
  return localStorage.getItem("shirtco_token");
}

function setToken(token) {
  localStorage.setItem("shirtco_token", token);
}

function clearToken() {
  localStorage.removeItem("shirtco_token");
  localStorage.removeItem("shirtco_user");
}

function getUser() {
  const raw = localStorage.getItem("shirtco_user");
  return raw ? JSON.parse(raw) : null;
}

function setUser(user) {
  localStorage.setItem("shirtco_user", JSON.stringify(user));
}

/**
 * Thin wrapper around fetch that adds the JSON content type, the auth
 * header (when logged in), and throws with the server's error message
 * so callers can just try/catch and show err.message.
 */
async function apiFetch(path, { method = "GET", body, auth = false } = {}) {
  const headers = { "Content-Type": "application/json" };
  if (auth) {
    const token = getToken();
    if (token) headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  let data = null;
  try {
    data = await res.json();
  } catch (_) {
    // no JSON body (e.g. 204)
  }

  if (!res.ok) {
    throw new Error((data && data.error) || `Request failed (${res.status})`);
  }
  return data;
}

// Updates the little cart-count badge in the navbar, if present on the page.
async function refreshCartBadge() {
  const badge = document.getElementById("cart-count");
  if (!badge) return;
  if (!getToken()) {
    badge.classList.add("hidden");
    return;
  }
  try {
    const cart = await apiFetch("/cart", { auth: true });
    const count = cart.items.reduce((sum, i) => sum + i.qty, 0);
    badge.textContent = count;
    badge.classList.toggle("hidden", count === 0);
  } catch (_) {
    badge.classList.add("hidden");
  }
}
