import { useRef, useState } from "react";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { InputField } from "../components/InputField";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { TextArea } from "../components/TextArea";
import { analyzeProjectRequirements } from "../services/requestService";
import {
  MAX_REQUEST_LENGTH,
  SAMPLE_CLIENT_REQUEST,
} from "../utils/constants";
import "./NewAnalysisPage.css";

const REQUEST_PLACEHOLDER =
  "Example: I need a modern e-commerce website with user login, product listings, payment integration, and an admin dashboard. I need it completed quickly.";

/**
 * Module 03 & 04: Project Request Input Page with FastAPI backend integration.
 */
export function NewAnalysisPage({ initialData, onSubmitRequest }) {
  const [projectTitle, setProjectTitle] = useState(
    initialData?.projectTitle || ""
  );
  const [requestText, setRequestText] = useState(
    initialData?.originalRequest || ""
  );
  const [hasInteracted, setHasInteracted] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const submissionLockRef = useRef(false);

  const trimmedRequest = requestText.trim();
  const charCount = requestText.length;
  const isEmpty = trimmedRequest.length === 0;
  const isOverLimit = charCount > MAX_REQUEST_LENGTH;
  const isNearLimit =
    !isOverLimit && charCount >= Math.floor(MAX_REQUEST_LENGTH * 0.9);
  const isValid = !isEmpty && !isOverLimit;

  let validationMessage = "";
  if (isOverLimit) {
    validationMessage = `Your request exceeds the ${MAX_REQUEST_LENGTH.toLocaleString()}-character limit. Please shorten it before continuing.`;
  } else if (hasInteracted && isEmpty) {
    validationMessage =
      "Please enter or paste a client project request before continuing.";
  }

  function handleRequestChange(event) {
    setRequestText(event.target.value);
    if (!hasInteracted) {
      setHasInteracted(true);
    }
    if (submitError) {
      setSubmitError("");
    }
  }

  function handleTryExample() {
    setProjectTitle((prev) =>
      prev.trim() ? prev : "Clinic Appointment & Schedule Portal"
    );
    setRequestText(SAMPLE_CLIENT_REQUEST);
    setHasInteracted(true);
    setSubmitError("");
  }

  function handleClear() {
    setRequestText("");
    setProjectTitle("");
    setHasInteracted(true);
    setSubmitError("");
  }

  async function submitToBackend(mode = "ai") {
    setHasInteracted(true);

    if (!isValid || submissionLockRef.current) {
      return;
    }

    submissionLockRef.current = true;
    setIsSubmitting(true);
    setSubmitError("");

    try {
      const response = await analyzeProjectRequirements(requestText, mode);
      const preparedPayload = {
        mode,
        projectTitle: projectTitle.trim(),
        requestId: response.data.request_id,
        originalRequest: response.data.original_request,
        projectOverview: response.data.project_overview,
        projectType: response.data.project_type,
        requirements: response.data.requirements,
        vagueStatements: response.data.vague_statements,
        missingInformation: response.data.missing_information,
        message: response.message,
        characterCount: response.data.original_request.length,
        submittedAt: new Date().toISOString(),
      };

      if (onSubmitRequest) {
        onSubmitRequest(preparedPayload);
      }
    } catch (err) {
      setSubmitError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to submit your project request. Please try again."
      );
    } finally {
      submissionLockRef.current = false;
      setIsSubmitting(false);
    }
  }

  function handleSubmit(event) {
    event.preventDefault();
    submitToBackend("ai");
  }

  const charCountClass = [
    "new-analysis__char-count",
    isOverLimit
      ? "new-analysis__char-count--error"
      : isNearLimit
        ? "new-analysis__char-count--warning"
        : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <div className="new-analysis">
      <div>
        <PageHeading
          title="Let's Understand Your Project"
          description="Paste your client's original project request below to identify confirmed requirements, vague statements, and missing details."
          action={
            <StatusBadge
              status={
                isSubmitting
                  ? "warning"
                  : submitError
                    ? "error"
                    : isValid
                      ? "success"
                      : "info"
              }
              label={
                isSubmitting
                  ? "Submitting..."
                  : submitError
                    ? "Submission Failed"
                    : isValid
                      ? "Ready to Analyze"
                      : "Awaiting Input"
              }
            />
          }
        />
      </div>

      <div className="new-analysis__layout">
        <Card title="Client Project Request">
          <form className="new-analysis__form" onSubmit={handleSubmit} noValidate>
            {submitError && (
              <div
                className="new-analysis__error-banner"
                role="alert"
                aria-live="assertive"
              >
                <span className="new-analysis__error-text">{submitError}</span>
                <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                  <Button
                    variant="secondary"
                    type="button"
                    onClick={() => submitToBackend("ai")}
                    disabled={!isValid || isSubmitting}
                  >
                    Retry AI
                  </Button>
                  <Button
                    variant="primary"
                    type="button"
                    onClick={() => submitToBackend("rule_based")}
                    disabled={!isValid || isSubmitting}
                  >
                    Use Rule-Based Mode
                  </Button>
                </div>
              </div>
            )}

            {isSubmitting && (
              <LoadingState label="Analyzing project requirements with AI..." />
            )}

            <InputField
              id="project-title"
              label="Project Name (Optional)"
              placeholder="e.g., E-Commerce Storefront Redesign"
              value={projectTitle}
              onChange={(e) => setProjectTitle(e.target.value)}
              disabled={isSubmitting}
              maxLength={120}
            />

            <TextArea
              id="client-request"
              label="Original Client Request"
              placeholder={REQUEST_PLACEHOLDER}
              rows={10}
              value={requestText}
              onChange={handleRequestChange}
              onBlur={() => setHasInteracted(true)}
              disabled={isSubmitting}
              error={validationMessage}
              hint={
                !validationMessage
                  ? "Your original wording is preserved exactly as entered."
                  : undefined
              }
              required
            />

            <div className="new-analysis__meta-row">
              <span className={charCountClass} aria-live="polite">
                {charCount.toLocaleString()} /{" "}
                {MAX_REQUEST_LENGTH.toLocaleString()} characters
              </span>
            </div>

            <div className="new-analysis__actions">
              <div className="new-analysis__actions-group">
                <Button
                  variant="secondary"
                  type="button"
                  onClick={handleTryExample}
                  disabled={isSubmitting}
                >
                  Try an Example
                </Button>
                <Button
                  variant="secondary"
                  type="button"
                  onClick={handleClear}
                  disabled={
                    isSubmitting ||
                    (requestText.length === 0 && projectTitle.length === 0)
                  }
                >
                  Clear
                </Button>
              </div>

              <div className="new-analysis__actions-group">
                <Button
                  variant="secondary"
                  type="button"
                  onClick={() => submitToBackend("rule_based")}
                  disabled={!isValid || isSubmitting}
                >
                  Rule-Based Demo
                </Button>
                <Button
                  variant="primary"
                  type="submit"
                  disabled={!isValid || isSubmitting}
                >
                  {isSubmitting ? "Submitting..." : "Analyze My Request"}
                </Button>
              </div>
            </div>
          </form>
        </Card>

        <Card
          title="Sample Client Request"
          action={
            <Button
              variant="secondary"
              type="button"
              onClick={handleTryExample}
              disabled={isSubmitting}
            >
              Try an Example
            </Button>
          }
        >
          <div className="example-box">{SAMPLE_CLIENT_REQUEST}</div>
          <ul className="example-tips">
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Contains confirmed features like appointment booking.</span>
            </li>
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Uses vague terms like &ldquo;modern&rdquo; and &ldquo;fast&rdquo;.</span>
            </li>
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Omits reminder channels, user roles, and exact launch date.</span>
            </li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
