import { apiRequest } from "./apiClient";

const TOKEN_KEY = "app_access_token";
const USER_KEY = "app_user";

export function getStoredToken() {
  try {
    return window.localStorage.getItem(TOKEN_KEY) || "";
  } catch {
    return "";
  }
}

export function getStoredUser() {
  try {
    const raw = window.localStorage.getItem(USER_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveSession(accessToken, user) {
  try {
    window.localStorage.setItem(TOKEN_KEY, accessToken);
    window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  } catch {
    // Ignore storage quota / privacy mode errors
  }
}

export function clearSession() {
  try {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(USER_KEY);
  } catch {
    // Ignore storage errors
  }
}

export function fetchAuthConfig() {
  return apiRequest("/api/auth/config");
}

export function registerAccount({ fullName, email, password, role }) {
  return apiRequest("/api/auth/register", {
    method: "POST",
    body: JSON.stringify({
      full_name: fullName,
      email,
      password,
      role,
    }),
  });
}

export function loginWithEmail({ email, password }) {
  return apiRequest("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
}

export function loginWithGoogle({ idToken, role }) {
  return apiRequest("/api/auth/google", {
    method: "POST",
    body: JSON.stringify({ id_token: idToken, role }),
  });
}

export function fetchCurrentUser() {
  return apiRequest("/api/auth/me");
}

export function loginWithFirebaseGoogle({ idToken, role }) {
  return apiRequest("/api/auth/firebase-google", {
    method: "POST",
    body: JSON.stringify({ id_token: idToken, role }),
  });
}
