import { API_BASE_URL } from "../utils/constants";

/**
 * Extract a user-friendly error message from an HTTP error payload.
 * Never exposes technical stack traces to the UI.
 */
function parseErrorMessage(status, payload) {
  if (status === 500) {
    return "The server encountered an unexpected error. Please try again shortly.";
  }

  if (payload && Array.isArray(payload.detail) && payload.detail.length > 0) {
    const first = payload.detail[0];
    if (first && typeof first.msg === "string") {
      return first.msg.replace(/^Value error,\s*/i, "");
    }
  }

  if (payload && typeof payload.detail === "string") {
    return payload.detail;
  }

  if (payload && typeof payload.message === "string") {
    return payload.message;
  }

  if (status >= 500) {
    return "The service is temporarily unavailable. Please try again shortly.";
  }

  return "Unable to process your request. Please check your input and try again.";
}

/**
 * Perform a JSON HTTP request against the configured backend API.
 * Handles network failures, HTTP errors, and unexpected response formats.
 * @param {string} endpoint - Path relative to API_BASE_URL.
 * @param {RequestInit} [options] - Optional fetch configuration.
 * @returns {Promise<any>} Parsed JSON response payload.
 */
export async function apiRequest(endpoint, options = {}) {
  const url = `${API_BASE_URL}${endpoint}`;
  let response;

  let token = "";
  try {
    token = window.localStorage.getItem("app_access_token") || "";
  } catch {
    token = "";
  }

  try {
    response = await fetch(url, {
      ...options,
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...(options.headers || {}),
      },
    });
  } catch {
    throw new Error(
      "Unable to reach the backend server. Please verify the server is running and check your connection."
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    if (!response.ok) {
      throw new Error(
        response.status >= 500
          ? "The server encountered an unexpected error. Please try again."
          : "The server returned an invalid response."
      );
    }
    throw new Error("Received an unexpected response format from the server.");
  }

  if (!response.ok) {
    throw new Error(parseErrorMessage(response.status, payload));
  }

  return payload;
}
