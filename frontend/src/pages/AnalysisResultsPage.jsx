import { useRef, useState } from "react";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { CheckCircleIcon, SearchIcon } from "../components/Icons";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { generateClarificationQuestions } from "../services/requestService";
import "./AnalysisResultsPage.css";

const STATUS_BADGE_MAP = {
  confirmed: { status: "success", label: "Confirmed" },
  unclear: { status: "warning", label: "Unclear" },
  missing: { status: "error", label: "Missing" },
};

/**
 * Module 05 & 06 Integration: AI Analysis Results Interface with
 * Clarification Question Generation trigger.
 */
export function AnalysisResultsPage({
  analysisData,
  hasExistingQuestions = false,
  onViewExistingQuestions,
  onEditRequest,
  onQuestionsGenerated,
}) {
  const {
    projectTitle,
    requestId,
    originalRequest,
    projectOverview,
    projectType,
    requirements = [],
    vagueStatements = [],
    missingInformation = [],
  } = analysisData;

  const [isGenerating, setIsGenerating] = useState(false);
  const [genError, setGenError] = useState("");
  const genLockRef = useRef(false);

  async function handleGenerateQuestions() {
    if (genLockRef.current) {
      return;
    }

    genLockRef.current = true;
    setIsGenerating(true);
    setGenError("");

    try {
      const response = await generateClarificationQuestions(
        requestId,
        originalRequest,
        analysisData,
        analysisData.mode || "ai"
      );
      if (onQuestionsGenerated) {
        onQuestionsGenerated(response.data);
      }
    } catch (err) {
      setGenError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to generate clarification questions. Please try again."
      );
    } finally {
      genLockRef.current = false;
      setIsGenerating(false);
    }
  }

  return (
    <div className="results">
      <PageHeading
        title={projectTitle || "Project Requirement Analysis"}
        description="Review extracted requirements, supporting evidence from the original request, unclear phrases, and missing details."
        action={
          <div className="results__header-actions">
            <Button
              variant="secondary"
              onClick={onEditRequest}
              disabled={isGenerating}
            >
              Edit Request
            </Button>
            {hasExistingQuestions && onViewExistingQuestions && (
              <Button
                variant="secondary"
                onClick={onViewExistingQuestions}
                disabled={isGenerating}
              >
                View Questions
              </Button>
            )}
            <Button
              variant="primary"
              onClick={handleGenerateQuestions}
              disabled={isGenerating}
            >
              {isGenerating
                ? "Generating Questions..."
                : hasExistingQuestions
                  ? "Regenerate Questions"
                  : "Generate Clarification Questions"}
            </Button>
          </div>
        }
      />

      {genError && (
        <div
          className="results__error-banner"
          role="alert"
          aria-live="assertive"
        >
          <span className="results__error-text">{genError}</span>
          <Button
            variant="secondary"
            onClick={handleGenerateQuestions}
            disabled={isGenerating}
          >
            Retry
          </Button>
        </div>
      )}

      {isGenerating && (
        <LoadingState label="Generating prioritised clarification questions for your client..." />
      )}

      <Card
        title="Project Overview"
        action={
          <StatusBadge status="info" label={projectType || "Software Project"} />
        }
      >
        <div className="results__summary-meta">
          <StatusBadge status="neutral" label={`Request ID: ${requestId}`} />
          <StatusBadge
            status={analysisData.mode === "rule_based" ? "warning" : "info"}
            label={
              analysisData.mode === "rule_based"
                ? "Engine: Rule-Based Fallback"
                : "Engine: AI Analysis"
            }
          />
        </div>
        <p className="results__overview-text">{projectOverview}</p>
        <div className="results__original-box">{originalRequest}</div>
      </Card>

      <Card
        title="Extracted Requirements"
        action={
          <span className="results__section-count">
            {requirements.length} item{requirements.length === 1 ? "" : "s"}
          </span>
        }
      >
        {requirements.length === 0 ? (
          <EmptyState
            icon={<CheckCircleIcon />}
            title="No requirements extracted"
            description="No explicit requirements were identified from this request."
          />
        ) : (
          <div className="results__list">
            {requirements.map((req, index) => {
              const badge = STATUS_BADGE_MAP[req.status] || {
                status: "neutral",
                label: req.status,
              };
              const confidencePct = Math.round((req.confidence || 0) * 100);

              return (
                <article key={`${req.title}-${index}`} className="req-item">
                  <div className="req-item__top">
                    <div className="req-item__title-group">
                      <span className="req-item__category">{req.category}</span>
                      <h3 className="req-item__title">{req.title}</h3>
                    </div>

                    <div className="req-item__badges">
                      <span className="req-item__confidence">
                        Confidence: {confidencePct}%
                      </span>
                      <StatusBadge status={badge.status} label={badge.label} />
                    </div>
                  </div>

                  <p className="req-item__description">{req.description}</p>

                  {req.evidence && (
                    <div className="req-item__evidence">
                      <span className="req-item__evidence-label">Evidence:</span>
                      <span>&ldquo;{req.evidence}&rdquo;</span>
                    </div>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </Card>

      <Card
        title="Vague or Unclear Statements"
        action={
          <span className="results__section-count">
            {vagueStatements.length} item{vagueStatements.length === 1 ? "" : "s"}
          </span>
        }
      >
        {vagueStatements.length === 0 ? (
          <EmptyState
            icon={<SearchIcon />}
            title="No vague statements flagged"
            description="No ambiguous expressions were detected in the client request."
          />
        ) : (
          <div className="results__list">
            {vagueStatements.map((item, index) => (
              <article key={`${item.phrase}-${index}`} className="vague-item">
                <div className="vague-item__phrase">
                  &ldquo;{item.phrase}&rdquo;
                </div>
                <p className="vague-item__row">
                  <span className="vague-item__label">Why it is unclear:</span>
                  <span>{item.reason}</span>
                </p>
                <p className="vague-item__row">
                  <span className="vague-item__label">Clarification needed:</span>
                  <span>{item.clarification_needed}</span>
                </p>
                {item.suggested_clarification && (
                  <p className="vague-item__row">
                    <span className="vague-item__label">Suggested direction:</span>
                    <span>{item.suggested_clarification}</span>
                  </p>
                )}
              </article>
            ))}
          </div>
        )}
      </Card>

      <Card
        title="Missing Information"
        action={
          <span className="results__section-count">
            {missingInformation.length} item
            {missingInformation.length === 1 ? "" : "s"}
          </span>
        }
      >
        {missingInformation.length === 0 ? (
          <EmptyState
            icon={<CheckCircleIcon />}
            title="No missing details flagged"
            description="All key project planning areas were covered."
          />
        ) : (
          <div className="missing-grid">
            {missingInformation.map((item, index) => (
              <article key={`${item.category}-${index}`} className="missing-item">
                <div className="missing-item__header">
                  <h3 className="missing-item__category">{item.category}</h3>
                  <StatusBadge status="warning" label="To be confirmed" />
                </div>
                <p className="missing-item__desc">{item.description}</p>
                {item.why_it_matters && (
                  <p className="missing-item__impact">
                    <strong>Why it matters:</strong> {item.why_it_matters}
                  </p>
                )}
              </article>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
