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
export async function analyzeProjectRequirements(projectRequest) {
  const response = await apiRequest("/api/requests/analyze-ai", {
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
 * Generate prioritised client clarification questions from requirement analysis.
 */
export async function generateClarificationQuestions(
  requestId,
  originalRequest,
  analysisData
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

  const response = await apiRequest(
    `/api/requests/${encodeURIComponent(requestId)}/generate-questions`,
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
 * Generate a structured project brief from analysis and clarification questions.
 */
export async function generateProjectBrief(
  requestId,
  originalRequest,
  projectTitle,
  analysisData,
  clarificationQuestions = []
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

  const response = await apiRequest(
    `/api/requests/${encodeURIComponent(requestId)}/generate-brief`,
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
