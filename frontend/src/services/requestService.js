import { API_BASE_URL } from "../utils/constants";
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

/**
 * Submit a client project request for AI-powered requirement extraction.
 */
export async function analyzeProjectRequirements(projectRequest, mode = "ai") {
  const query = mode === "rule_based" ? "?mode=rule_based" : "";
  const response = await apiRequest(`/api/requests/analyze-ai${query}`, {
    method: "POST",
    body: JSON.stringify({ project_request: projectRequest }),
  });

  if (
    !response ||
    response.success !== true ||
    !response.data ||
    !response.data.request_id ||
    !Array.isArray(response.data.requirements)
  ) {
    throw new Error("Received an incomplete analysis response from the server.");
  }

  return response;
}

/**
 * Generate prioritised client clarification questions from Module 5 analysis.
 */
export async function generateClarificationQuestions(
  requestId,
  originalRequest,
  analysisData,
  mode = "ai"
) {
  const payload = {
    original_request: originalRequest,
    analysis: {
      request_id: requestId,
      original_request: originalRequest,
      project_overview: analysisData.projectOverview,
      project_type: analysisData.projectType || "Software Project",
      requirements: analysisData.requirements || [],
      vague_statements: analysisData.vagueStatements || [],
      missing_information: analysisData.missingInformation || [],
    },
  };

  const query = mode === "rule_based" ? "?mode=rule_based" : "";
  const response = await apiRequest(
    `/api/requests/${encodeURIComponent(requestId)}/generate-questions${query}`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );

  if (
    !response ||
    response.success !== true ||
    !response.data ||
    !Array.isArray(response.data.questions)
  ) {
    throw new Error(
      "Received an incomplete clarification questions response from the server."
    );
  }

  return response;
}

/**
 * Generate a structured project brief from Modules 3, 5, and 6 data.
 */
export async function generateProjectBrief(
  requestId,
  originalRequest,
  projectTitle,
  analysisData,
  clarificationQuestions = [],
  mode = "ai"
) {
  const payload = {
    original_request: originalRequest,
    project_title: projectTitle || "",
    analysis: {
      request_id: requestId,
      original_request: originalRequest,
      project_overview: analysisData.projectOverview,
      project_type: analysisData.projectType || "Software Project",
      requirements: analysisData.requirements || [],
      vague_statements: analysisData.vagueStatements || [],
      missing_information: analysisData.missingInformation || [],
    },
    clarification_questions: clarificationQuestions,
  };

  const query = mode === "rule_based" ? "?mode=rule_based" : "";
  const response = await apiRequest(
    `/api/requests/${encodeURIComponent(requestId)}/generate-brief${query}`,
    {
      method: "POST",
      body: JSON.stringify(payload),
    }
  );

  if (
    !response ||
    response.success !== true ||
    !response.data ||
    !response.data.sections
  ) {
    throw new Error(
      "Received an incomplete project brief response from the server."
    );
  }

  return response;
}

function parseFilenameFromHeader(headerValue, fallbackName) {
  if (!headerValue) return fallbackName;
  const match = headerValue.match(/filename="?([^"]+)"?/i);
  return match && match[1] ? match[1] : fallbackName;
}

/**
 * Download the latest saved project brief as a PDF or Word (.docx) document.
 * Uses Blob + object URL and releases the URL after triggering the download.
 * @param {string} requestId
 * @param {object} briefData
 * @param {"pdf"|"docx"} format
 * @returns {Promise<string>} Downloaded filename.
 */
export async function exportProjectBrief(requestId, briefData, format) {
  const safeFormat = format === "docx" ? "docx" : "pdf";
  const url = `${API_BASE_URL}/api/requests/${encodeURIComponent(requestId)}/export/${safeFormat}`;
  const { userModified: _unused, ...cleanBrief } = briefData;

  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(cleanBrief),
    });
  } catch {
    throw new Error(
      "Unable to reach the backend server. Please verify the server is running and try again."
    );
  }

  if (!response.ok) {
    throw new Error(
      `Unable to generate the ${safeFormat.toUpperCase()} document. Please try again.`
    );
  }

  const blob = await response.blob();
  const fallbackName = `Project_Brief.${safeFormat}`;
  const filename = parseFilenameFromHeader(
    response.headers.get("Content-Disposition"),
    fallbackName
  );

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
