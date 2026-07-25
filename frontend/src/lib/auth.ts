// Step 10: Auth utilities — JWT token management (store, get, refresh, logout)

const DJANGO_API = "";
const COOKIE_MAX_AGE = 1800; // 30 min — must match JWT_ACCESS_TOKEN_LIFETIME_MINUTES

// ============================================
// Token storage (using cookies for middleware access)
// ============================================
export function storeTokens(access: string, refresh: string) {
  // Store in cookies so middleware can read them
  document.cookie = `access_token=${access}; path=/; max-age=${COOKIE_MAX_AGE}`;
  document.cookie = `refresh_token=${refresh}; path=/; max-age=604800`; // 7 days
  // Also store in localStorage for API client access
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
}

export function getAccessToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function getRefreshToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("refresh_token");
}

export function clearTokens() {
  document.cookie = "access_token=; path=/; max-age=0";
  document.cookie = "refresh_token=; path=/; max-age=0";
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

// Proactively refresh the access token before it expires.
// Call this from layout/header so the middleware cookie stays alive.
let refreshTimer: ReturnType<typeof setTimeout> | null = null;

export function scheduleTokenRefresh() {
  if (typeof window === "undefined") return;
  if (refreshTimer) clearTimeout(refreshTimer);

  // Refresh at 25 min (5 min before the 30-min cookie expires)
  const REFRESH_AT_MS = 25 * 60 * 1000;
  refreshTimer = setTimeout(async () => {
    const newToken = await refreshToken();
    if (newToken) {
      // Schedule the next refresh recursively
      scheduleTokenRefresh();
    }
  }, REFRESH_AT_MS);
}

export function startAuthWatchdog() {
  if (typeof window === "undefined") return;
  // On mount: schedule proactive refresh if logged in
  if (getAccessToken()) {
    scheduleTokenRefresh();
  }
  // Also refresh immediately if cookie is missing but localStorage has a token
  // (edge case: cookie expired but user still has localStorage token)
  const interval = setInterval(() => {
    const cookieExists = document.cookie
      .split(";")
      .some((c) => c.trim().startsWith("access_token="));
    const localToken = localStorage.getItem("access_token");
    if (localToken && !cookieExists) {
      // Cookie expired — refresh to re-set it
      refreshToken().then((t) => {
        if (t) scheduleTokenRefresh();
      });
    }
  }, 60_000); // check every 60s

  return () => {
    if (refreshTimer) clearTimeout(refreshTimer);
    clearInterval(interval);
  };
}

// ============================================
// Auth API calls
// ============================================
export async function register(data: {
  email: string;
  username: string;
  password: string;
  first_name?: string;
  last_name?: string;
}) {
  const res = await fetch(`${DJANGO_API}/api/auth/register/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(data),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || JSON.stringify(err));
  }
  return res.json();
}

export async function login(email: string, password: string) {
  const res = await fetch(`${DJANGO_API}/api/auth/jwt/create/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || "Login failed");
  }
  const data = await res.json();
  storeTokens(data.access, data.refresh);
  return data;
}

export async function refreshToken(): Promise<string | null> {
  const refresh = getRefreshToken();
  if (!refresh) return null;

  const res = await fetch(`${DJANGO_API}/api/auth/jwt/refresh/`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ refresh }),
  });
  if (!res.ok) {
    return null;
  }
  const data = await res.json();
  storeTokens(data.access, data.refresh);
  return data.access;
}

export async function getProfile() {
  const token = getAccessToken();
  if (!token) return null;

  const res = await fetch(`${DJANGO_API}/api/auth/profile/`, {
    headers: { Authorization: `Bearer ${token}` },
  });
  if (res.status === 401) {
    const newToken = await refreshToken();
    if (!newToken) return null;
    const retry = await fetch(`${DJANGO_API}/api/auth/profile/`, {
      headers: { Authorization: `Bearer ${newToken}` },
    });
    if (!retry.ok) return null;
    return retry.json();
  }
  if (!res.ok) return null;
  return res.json();
}

export function logout() {
  clearTokens();
  window.location.href = "/auth/login";
}
