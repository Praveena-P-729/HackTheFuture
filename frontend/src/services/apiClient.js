import { API_BASE_URL } from "../utils/constants";

/**
 * Perform a JSON HTTP request against the configured backend API.
 * @param {string} endpoint - Path relative to API_BASE_URL.
 * @param {RequestInit} [options] - Optional fetch configuration.
 * @returns {Promise<any>} Parsed JSON response payload.
 */
export async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(errorText || `Request failed with status ${response.status}`);
  }

  return response.json();
}
