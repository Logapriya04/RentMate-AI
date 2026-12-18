// Change this to your Render backend URL when deploying
const API_BASE_URL = "https://rentmates-ai.onrender.com";
const AuthStore = {
  getToken() {
    return localStorage.getItem("rentmate_token");
  },
  setToken(token) {
    localStorage.setItem("rentmate_token", token);
  },
  getUser() {
    try {
      return JSON.parse(localStorage.getItem("rentmate_user") || "null");
    } catch {
      return null;
    }
  },
  setUser(user) {
    localStorage.setItem("rentmate_user", JSON.stringify(user));
  },
  clear() {
    localStorage.removeItem("rentmate_token");
    localStorage.removeItem("rentmate_user");
  },
};

// Reusable JSON fetch wrapper with JWT Authorization
async function apiRequest(endpoint, options = {}) {
  const token = AuthStore.getToken();
  const isFormData = options.body instanceof FormData;

  const headers = {
    ...(isFormData ? {} : { "Content-Type": "application/json" }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  };

  const response = await fetch(`${API_BASE_URL}${endpoint}`, {
    ...options,
    headers,
  });

  if (response.status === 204) return null;

  let data = null;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message =
      (data && (data.detail || data.message)) ||
      `Request failed (${response.status})`;
    throw new Error(typeof message === "string" ? message : JSON.stringify(message));
  }

  return data;
}

// Protect dashboard pages based on role
function requireAuth(expectedRole = null) {
  const token = AuthStore.getToken();
  const user = AuthStore.getUser();

  if (!token || !user) {
    window.location.href = "login.html";
    return null;
  }

  if (expectedRole && user.role !== expectedRole) {
    window.location.href =
      user.role === "owner" ? "owner-dashboard.html" : "tenant-dashboard.html";
    return null;
  }

  return user;
}

// Format currency in INR
function formatINR(amount) {
  return `₹${Number(amount || 0).toLocaleString("en-IN")}`;
}

// Logout helper
async function logoutUser() {
  try {
    await apiRequest("/api/auth/logout", { method: "POST" });
  } catch {
    // Proceed with local logout even if backend fails
  }
  AuthStore.clear();
  window.location.href = "login.html";
}