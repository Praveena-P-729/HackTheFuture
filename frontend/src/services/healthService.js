import { apiRequest } from "./apiClient";

/**
 * Fetch the backend health-check status.
 * @returns {Promise<{status: string, service: string, version: string, environment: string, timestamp: string}>}
 */
export function fetchHealthStatus() {
  return apiRequest("/api/v1/health");
}
