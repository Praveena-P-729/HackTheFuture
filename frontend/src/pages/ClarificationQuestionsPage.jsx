import { useMemo, useRef, useState } from "react";
import { Button } from "../components/Button";
import { EmptyState } from "../components/EmptyState";
import { CheckCircleIcon, MessageQuestionIcon } from "../components/Icons";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { generateClarificationQuestions, generateProjectBrief } from "../services/requestService";
import "./ClarificationQuestionsPage.css";

const PRIORITY_BADGES = {
  high: { status: "error", label: "High Priority" },
  medium: { status: "warning", label: "Medium Priority" },
  low: { status: "info", label: "Low Priority" },
};

const FILTER_OPTIONS = [
  { id: "all", label: "All Questions" },
  { id: "high", label: "High Priority" },
  { id: "medium", label: "Medium Priority" },
  { id: "low", label: "Low Priority" },
];

function formatQuestionsForClipboard(questions) {
  return questions
    .map(
      (q, index) =>
        `${index + 1}. [${q.category} | ${q.priority.toUpperCase()}] ${q.question}`
    )
    .join("\n");
}

/**
 * Module 06: Intelligent Client Clarification Questions Page.
 */
export function ClarificationQuestionsPage({
  analysisData,
  questionsData,
  selectedQuestionIds,
  onSelectedQuestionIdsChange,
  hasExistingBrief = false,
  onViewExistingBrief,
  onQuestionsUpdated,
  onBackToAnalysis,
  onBriefGenerated,
}) {
  const questions = questionsData?.questions || [];
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [localSelectedIds, setLocalSelectedIds] = useState(() => new Set());
  const selectedIds = selectedQuestionIds || localSelectedIds;
  const setSelectedIds = onSelectedQuestionIdsChange || setLocalSelectedIds;
  const [clipboardFeedback, setClipboardFeedback] = useState(null);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [regenError, setRegenError] = useState("");
  const [isGeneratingBrief, setIsGeneratingBrief] = useState(false);
  const [briefError, setBriefError] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editDraft, setEditDraft] = useState({ question: "", category: "", priority: "medium" });
  const regenLockRef = useRef(false);
  const briefLockRef = useRef(false);

  function startEditQuestion(q) {
    setEditingId(q.question_id);
    setEditDraft({
      question: q.question,
      category: q.category,
      priority: q.priority,
    });
  }

  function cancelEditQuestion() {
    setEditingId(null);
  }

  function saveEditQuestion(questionId) {
    const trimmed = editDraft.question.trim();
    if (!trimmed || !onQuestionsUpdated) {
      return;
    }
    const nextQuestions = questions.map((q) =>
      q.question_id === questionId
        ? {
            ...q,
            question: trimmed,
            category: editDraft.category.trim() || q.category,
            priority: editDraft.priority,
          }
        : q
    );
    onQuestionsUpdated({
      ...questionsData,
      total_questions: nextQuestions.length,
      questions: nextQuestions,
    });
    setEditingId(null);
    setClipboardFeedback({
      type: "success",
      message: `Updated ${questionId}.`,
    });
  }

  function handleRemoveQuestion(questionId) {
    if (!onQuestionsUpdated) return;
    const nextQuestions = questions.filter((q) => q.question_id !== questionId);
    setSelectedIds((prev) => {
      const next = new Set(prev);
      next.delete(questionId);
      return next;
    });
    if (editingId === questionId) {
      setEditingId(null);
    }
    onQuestionsUpdated({
      ...questionsData,
      total_questions: nextQuestions.length,
      questions: nextQuestions,
    });
    setClipboardFeedback({
      type: "success",
      message: `Removed ${questionId} from clarification questions.`,
    });
  }

  const summary = useMemo(() => {
    return questions.reduce(
      (acc, q) => {
        acc.total += 1;
        if (q.priority === "high") acc.high += 1;
        else if (q.priority === "medium") acc.medium += 1;
        else if (q.priority === "low") acc.low += 1;
        return acc;
      },
      { total: 0, high: 0, medium: 0, low: 0 }
    );
  }, [questions]);

  const filteredQuestions = useMemo(() => {
    if (priorityFilter === "all") return questions;
    return questions.filter((q) => q.priority === priorityFilter);
  }, [questions, priorityFilter]);

  function toggleQuestion(questionId) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(questionId)) next.delete(questionId);
      else next.add(questionId);
      return next;
    });
  }

  function handleSelectAll() {
    setSelectedIds(new Set(filteredQuestions.map((q) => q.question_id)));
  }

  function handleDeselectAll() {
    setSelectedIds(new Set());
  }

  async function copyText(text, successMessage) {
    if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") {
      setClipboardFeedback({
        type: "error",
        message: "Clipboard access is not available in this browser context.",
      });
      return;
    }

    try {
      await navigator.clipboard.writeText(text);
      setClipboardFeedback({ type: "success", message: successMessage });
    } catch {
      setClipboardFeedback({
        type: "error",
        message: "Unable to copy to clipboard. Please check browser permissions.",
      });
    }
  }

  function handleCopySingle(question) {
    copyText(
      formatQuestionsForClipboard([question]),
      `Copied ${question.question_id} to clipboard.`
    );
  }

  function handleCopySelected() {
    const selectedList = questions.filter((q) =>
      selectedIds.has(q.question_id)
    );
    if (selectedList.length === 0) return;
    copyText(
      formatQuestionsForClipboard(selectedList),
      `Copied ${selectedList.length} selected question(s) to clipboard.`
    );
  }

  function handleCopyAll() {
    if (questions.length === 0) return;
    copyText(
      formatQuestionsForClipboard(questions),
      `Copied all ${questions.length} question(s) to clipboard.`
    );
  }

  async function handleRegenerate() {
    if (regenLockRef.current) return;

    regenLockRef.current = true;
    setIsRegenerating(true);
    setRegenError("");
    setClipboardFeedback(null);

    try {
      const response = await generateClarificationQuestions(
        analysisData.requestId,
        analysisData.originalRequest,
        analysisData,
        analysisData.mode || "ai"
      );
      setSelectedIds(new Set());
      setPriorityFilter("all");
      if (onQuestionsUpdated) {
        onQuestionsUpdated(response.data);
      }
    } catch (err) {
      setRegenError(
        err instanceof Error && err.message
          ? err.message
          : "Failed to regenerate questions. Your previous questions have been preserved."
      );
    } finally {
      regenLockRef.current = false;
      setIsRegenerating(false);
    }
  }

  async function handleGenerateBrief() {
    if (briefLockRef.current || isRegenerating) return;

    briefLockRef.current = true;
    setIsGeneratingBrief(true);
    setBriefError("");

    try {
      const selectedQuestions =
        selectedIds.size > 0
          ? questions.filter((q) => selectedIds.has(q.question_id))
          : questions;
      const response = await generateProjectBrief(
        analysisData.requestId,
        analysisData.originalRequest,
        analysisData.projectTitle,
        analysisData,
        selectedQuestions,
        analysisData.mode || "ai"
      );
      if (onBriefGenerated) {
        onBriefGenerated(response.data);
      }
    } catch (err) {
      setBriefError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to generate project brief. Please try again."
      );
    } finally {
      briefLockRef.current = false;
      setIsGeneratingBrief(false);
    }
  }

  return (
    <div className="questions-page">
      <PageHeading
        title="Questions to Ask Your Client"
        description="Review these questions to clarify project expectations before development begins."
        action={
          <div className="questions-page__header-actions">
            <Button
              variant="secondary"
              onClick={onBackToAnalysis}
              disabled={isRegenerating || isGeneratingBrief}
            >
              Back to Analysis
            </Button>
            <Button
              variant="secondary"
              onClick={handleRegenerate}
              disabled={isRegenerating || isGeneratingBrief}
            >
              {isRegenerating ? "Regenerating..." : "Regenerate Questions"}
            </Button>
            {hasExistingBrief && onViewExistingBrief && (
              <Button
                variant="secondary"
                onClick={onViewExistingBrief}
                disabled={isRegenerating || isGeneratingBrief}
              >
                View Current Brief
              </Button>
            )}
            <Button
              variant="primary"
              onClick={handleGenerateBrief}
              disabled={isRegenerating || isGeneratingBrief}
            >
              {isGeneratingBrief
                ? "Generating Brief..."
                : selectedIds.size > 0
                  ? `Generate Project Brief (${selectedIds.size} selected)`
                  : "Generate Project Brief"}
            </Button>
          </div>
        }
      />

      {briefError && (
        <div
          className="feedback-banner feedback-banner--error"
          role="alert"
          aria-live="assertive"
        >
          <span>{briefError}</span>
          <Button
            variant="secondary"
            onClick={handleGenerateBrief}
            disabled={isGeneratingBrief}
          >
            Retry
          </Button>
        </div>
      )}

      {isGeneratingBrief && (
        <LoadingState label="Generating structured project brief..." />
      )}

      {regenError && (
        <div
          className="feedback-banner feedback-banner--error"
          role="alert"
          aria-live="assertive"
        >
          <span>{regenError}</span>
          <Button
            variant="secondary"
            onClick={handleRegenerate}
            disabled={isRegenerating}
          >
            Retry
          </Button>
        </div>
      )}

      {clipboardFeedback && (
        <div
          className={`feedback-banner feedback-banner--${clipboardFeedback.type}`}
          role="status"
          aria-live="polite"
        >
          <span>{clipboardFeedback.message}</span>
        </div>
      )}

      {isRegenerating && (
        <LoadingState label="Regenerating client clarification questions..." />
      )}

      <section className="questions-summary" aria-label="Question Summary">
        <div className="summary-tile">
          <span className="summary-tile__label">Total Questions</span>
          <span className="summary-tile__value">{summary.total}</span>
        </div>
        <div className="summary-tile">
          <span className="summary-tile__label">High Priority</span>
          <span className="summary-tile__value summary-tile__value--high">
            {summary.high}
          </span>
        </div>
        <div className="summary-tile">
          <span className="summary-tile__label">Medium Priority</span>
          <span className="summary-tile__value summary-tile__value--medium">
            {summary.medium}
          </span>
        </div>
        <div className="summary-tile">
          <span className="summary-tile__label">Low Priority</span>
          <span className="summary-tile__value summary-tile__value--low">
            {summary.low}
          </span>
        </div>
      </section>

      {questions.length === 0 ? (
        <EmptyState
          icon={<CheckCircleIcon />}
          title="No Additional Clarification Needed"
          description="Your project request contains enough information for the current analysis. No additional clarification questions were identified."
        />
      ) : (
        <>
          <div className="questions-toolbar">
            <div className="filter-tabs" role="group" aria-label="Filter by priority">
              {FILTER_OPTIONS.map((option) => (
                <button
                  key={option.id}
                  type="button"
                  className={`filter-tab ${
                    priorityFilter === option.id ? "filter-tab--active" : ""
                  }`.trim()}
                  onClick={() => setPriorityFilter(option.id)}
                >
                  {option.label}
                </button>
              ))}
            </div>

            <div className="selection-controls">
              <span className="selection-controls__count">
                Selected: {selectedIds.size}
              </span>
              <Button variant="secondary" onClick={handleSelectAll}>
                Select All
              </Button>
              <Button
                variant="secondary"
                onClick={handleDeselectAll}
                disabled={selectedIds.size === 0}
              >
                Deselect All
              </Button>
              <Button
                variant="secondary"
                onClick={handleCopySelected}
                disabled={selectedIds.size === 0}
              >
                Copy Selected
              </Button>
              <Button variant="primary" onClick={handleCopyAll}>
                Copy All
              </Button>
            </div>
          </div>

          {filteredQuestions.length === 0 ? (
            <EmptyState
              icon={<MessageQuestionIcon />}
              title="No questions in this priority level"
              description="Try selecting a different priority filter above."
              action={
                <Button
                  variant="secondary"
                  onClick={() => setPriorityFilter("all")}
                >
                  Show All Questions
                </Button>
              }
            />
          ) : (
            <div className="questions-list">
              {filteredQuestions.map((q) => {
                const isSelected = selectedIds.has(q.question_id);
                const priorityMeta = PRIORITY_BADGES[q.priority] || {
                  status: "neutral",
                  label: q.priority,
                };

                return (
                  <article
                    key={q.question_id}
                    className={`question-card ${
                      isSelected ? "question-card--selected" : ""
                    }`.trim()}
                  >
                    <div className="question-card__top">
                      <div className="question-card__left">
                        <input
                          type="checkbox"
                          className="question-card__checkbox"
                          checked={isSelected}
                          onChange={() => toggleQuestion(q.question_id)}
                          aria-label={`Select question ${q.question_id}`}
                        />
                        <span className="question-card__number">
                          {q.question_id}
                        </span>
                        <StatusBadge status="neutral" label={q.category} />
                      </div>

                      <StatusBadge
                        status={priorityMeta.status}
                        label={priorityMeta.label}
                      />
                    </div>

                    {editingId === q.question_id ? (
                      <div style={{ display: "grid", gap: "10px", margin: "8px 0" }}>
                        <textarea
                          rows={3}
                          aria-label={`Edit question ${q.question_id}`}
                          value={editDraft.question}
                          onChange={(e) =>
                            setEditDraft((prev) => ({
                              ...prev,
                              question: e.target.value,
                            }))
                          }
                          style={{
                            width: "100%",
                            padding: "8px 10px",
                            borderRadius: "6px",
                            border: "1px solid var(--color-border)",
                            fontSize: "var(--text-sm)",
                            fontFamily: "inherit",
                          }}
                        />
                        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap", alignItems: "center" }}>
                          <input
                            type="text"
                            aria-label={`Category for ${q.question_id}`}
                            value={editDraft.category}
                            onChange={(e) =>
                              setEditDraft((prev) => ({
                                ...prev,
                                category: e.target.value,
                              }))
                            }
                            style={{
                              padding: "6px 10px",
                              borderRadius: "6px",
                              border: "1px solid var(--color-border)",
                              fontSize: "var(--text-xs)",
                            }}
                          />
                          <select
                            aria-label={`Priority for ${q.question_id}`}
                            value={editDraft.priority}
                            onChange={(e) =>
                              setEditDraft((prev) => ({
                                ...prev,
                                priority: e.target.value,
                              }))
                            }
                            style={{
                              padding: "6px 10px",
                              borderRadius: "6px",
                              border: "1px solid var(--color-border)",
                              fontSize: "var(--text-xs)",
                            }}
                          >
                            <option value="high">High</option>
                            <option value="medium">Medium</option>
                            <option value="low">Low</option>
                          </select>
                          <Button
                            variant="primary"
                            onClick={() => saveEditQuestion(q.question_id)}
                            disabled={!editDraft.question.trim()}
                          >
                            Save
                          </Button>
                          <Button variant="secondary" onClick={cancelEditQuestion}>
                            Cancel
                          </Button>
                        </div>
                      </div>
                    ) : (
                      <h2 className="question-card__text">{q.question}</h2>
                    )}

                    <div className="question-card__meta">
                      <div>
                        <span className="question-card__meta-label">
                          Reason for asking:
                        </span>
                        <span>{q.reason}</span>
                      </div>
                      <div>
                        <span className="question-card__meta-label">
                          Related detail:
                        </span>
                        <span>{q.related_issue}</span>
                      </div>
                    </div>

                    <div className="question-card__footer">
                      <span className="question-card__source">
                        Source: {q.source_type.replace(/_/g, " ")} &middot;{" "}
                        {q.source_reference}
                      </span>
                      <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
                        {editingId !== q.question_id && (
                          <Button
                            variant="secondary"
                            onClick={() => startEditQuestion(q)}
                          >
                            Edit
                          </Button>
                        )}
                        <Button
                          variant="secondary"
                          onClick={() => handleRemoveQuestion(q.question_id)}
                        >
                          Remove
                        </Button>
                        <Button
                          variant="secondary"
                          onClick={() => handleCopySingle(q)}
                        >
                          Copy Question
                        </Button>
                      </div>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}
