import { API_BASE_URL } from "../utils/constants";
import { apiRequest } from "./apiClient";

function buildQuery(params = {}) {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([key, val]) => {
    if (val !== undefined && val !== null && String(val).trim() !== "" && val !== "all") {
      qs.set(key, String(val));
    }
  });
  const encoded = qs.toString();
  return encoded ? `?${encoded}` : "";
}

function buildHeaders(options = {}) {
  const headers = { ...(options.headers || {}) };
  if (options.projectScope) {
    headers["X-Project-Scope"] = options.projectScope;
  }
  if (options.userRole) {
    headers["X-User-Role"] = options.userRole;
  }
  return headers;
}

export function fetchTestCaseMeta(briefId, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases/meta`, {
    headers: buildHeaders({ projectScope: briefId, ...access }),
  });
}

export function fetchTestCases(briefId, filters = {}, access = {}) {
  const query = buildQuery(filters);
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases${query}`, {
    headers: buildHeaders({ projectScope: briefId, ...access }),
  });
}

export function generateTestCases(briefId, payload, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases/generate`, {
    method: "POST",
    headers: buildHeaders({ projectScope: briefId, ...access }),
    body: JSON.stringify(payload),
  });
}

export function createTestCase(briefId, payload, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases`, {
    method: "POST",
    headers: buildHeaders({ projectScope: briefId, ...access }),
    body: JSON.stringify(payload),
  });
}

export function updateTestCase(briefId, testCaseId, payload, access = {}) {
  return apiRequest(
    `/api/briefs/${encodeURIComponent(briefId)}/test-cases/${encodeURIComponent(testCaseId)}`,
    {
      method: "PUT",
      headers: buildHeaders({ projectScope: briefId, ...access }),
      body: JSON.stringify(payload),
    }
  );
}

export function duplicateTestCase(briefId, testCaseId, access = {}) {
  return apiRequest(
    `/api/briefs/${encodeURIComponent(briefId)}/test-cases/${encodeURIComponent(testCaseId)}/duplicate`,
    {
      method: "POST",
      headers: buildHeaders({ projectScope: briefId, ...access }),
    }
  );
}

export function deleteTestCase(briefId, testCaseId, access = {}) {
  return apiRequest(
    `/api/briefs/${encodeURIComponent(briefId)}/test-cases/${encodeURIComponent(testCaseId)}`,
    {
      method: "DELETE",
      headers: buildHeaders({ projectScope: briefId, ...access }),
    }
  );
}

export function bulkReviewTestCases(briefId, testCaseIds, reviewStatus, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases/bulk-review`, {
    method: "POST",
    headers: buildHeaders({ projectScope: briefId, ...access }),
    body: JSON.stringify({ test_case_ids: testCaseIds, review_status: reviewStatus }),
  });
}

export function decideProposal(briefId, proposalId, decision, access = {}) {
  return apiRequest(
    `/api/briefs/${encodeURIComponent(briefId)}/test-cases/proposals/${encodeURIComponent(proposalId)}`,
    {
      method: "POST",
      headers: buildHeaders({ projectScope: briefId, ...access }),
      body: JSON.stringify({ decision }),
    }
  );
}

export function fetchCoverageSummary(briefId, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases/coverage`, {
    headers: buildHeaders({ projectScope: briefId, ...access }),
  });
}

export function fetchTraceabilityMatrix(briefId, access = {}) {
  return apiRequest(`/api/briefs/${encodeURIComponent(briefId)}/test-cases/traceability`, {
    headers: buildHeaders({ projectScope: briefId, ...access }),
  });
}

export async function downloadTestCasesCsv(briefId, filters = {}, access = {}) {
  const query = buildQuery(filters);
  const url = `${API_BASE_URL}/api/briefs/${encodeURIComponent(briefId)}/test-cases/export/csv${query}`;
  const response = await fetch(url, {
    method: "GET",
    headers: buildHeaders({ projectScope: briefId, ...access }),
  });
  if (!response.ok) {
    throw new Error("Unable to export test cases CSV. Please try again.");
  }
  const blob = await response.blob();
  const disposition = response.headers.get("Content-Disposition") || "";
  const match = disposition.match(/filename="?([^"]+)"?/i);
  const filename = match && match[1] ? match[1] : "Test_Cases.csv";
  const objectUrl = window.URL.createObjectURL(blob);
  try {
    const link = document.createElement("a");
    link.href = objectUrl;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
  } finally {
    window.URL.revokeObjectURL(objectUrl);
  }
  return filename;
}
