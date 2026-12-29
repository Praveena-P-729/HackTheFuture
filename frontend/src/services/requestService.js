import { apiRequest } from "./apiClient";

/**
 * Submit a client project request to the FastAPI backend for validation and intake.
 */
export async function analyzeProjectRequest(projectRequest) {
  const response = await apiRequest("/api/requests/analyze", {
    method: "POST",
    body: JSON.stringify({ project_request: projectRequest }),
  });

  if (
    !response ||
    response.success !== true ||
    !response.data ||
    !response.data.request_id
  ) {
    throw new Error("Received an incomplete response from the server.");
  }

  return response;
}
