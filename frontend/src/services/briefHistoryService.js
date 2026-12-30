import { API_BASE_URL } from "../utils/constants";
import { apiRequest } from "./apiClient";

/**
 * Retrieve paginated saved project briefs with search, filter, and sort.
 */
export function listSavedBriefs({
  search = "",
  status = "all",
  sort = "newest",
  page = 1,
  pageSize = 6,
} = {}) {
  const params = new URLSearchParams();
  if (search.trim()) params.set("search", search.trim());
  if (status && status !== "all") params.set("status", status);
  if (sort) params.set("sort", sort);
  params.set("page", String(page));
  params.set("page_size", String(pageSize));
  return apiRequest(`/api/briefs?${params.toString()}`);
}

/**
 * Retrieve a single complete saved project brief by ID.
 */
export function getSavedBrief(briefId) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}`);
}

/**
 * Save a new project brief to the backend database.
 * Backend prevents duplicates if the same request_id already exists.
 */
export function saveBriefToHistory(
  briefData,
  userModified = false,
  generationStatus = "completed"
) {
  const { userModified: _unused, ...cleanBrief } = briefData;
  return apiRequest("/api/briefs", {
    method: "POST",
    body: JSON.stringify({
      brief: cleanBrief,
      user_modified: Boolean(userModified),
      generation_status: generationStatus,
    }),
  });
}

/**
 * Update an existing saved project brief in the backend database.
 */
export function updateSavedBrief(
  briefId,
  briefData,
  userModified = true,
  generationStatus = "completed"
) {
  const { userModified: _unused, ...cleanBrief } = briefData;
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}`, {
    method: "PUT",
    body: JSON.stringify({
      brief: cleanBrief,
      user_modified: Boolean(userModified),
      generation_status: generationStatus,
    }),
  });
}

/**
 * Delete a saved project brief by ID (handles HTTP 204 No Content).
 */
export async function deleteSavedBrief(briefId) {
  const url = `${API_BASE_URL}/api/briefs/${encodeURIComponent(briefId)}`;
  let response;
  try {
    response = await fetch(url, { method: "DELETE" });
  } catch {
    throw new Error(
      "Unable to reach the backend server. Please try again."
    );
  }

  if (!response.ok) {
    throw new Error("Unable to delete the project brief. Please try again.");
  }
}
