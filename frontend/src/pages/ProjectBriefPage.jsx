import { useRef, useState } from "react";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { InputField } from "../components/InputField";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { TextArea } from "../components/TextArea";
import {
  saveBriefToHistory,
  updateSavedBrief,
} from "../services/briefHistoryService";
import { exportProjectBrief, generateProjectBrief } from "../services/requestService";
import "./ProjectBriefPage.css";

const STATUS_META = {
  confirmed: { status: "success", label: "Confirmed" },
  unclear: { status: "warning", label: "Unclear" },
  to_be_confirmed: { status: "neutral", label: "To be confirmed" },
};

const SOURCE_LABELS = {
  client_provided: "Client Provided",
  ai_suggested: "AI Suggested",
  user_edited: "User Edited",
};

function deepClone(value) {
  return JSON.parse(JSON.stringify(value));
}

function formatChecklistForClipboard(confirmedDeliverables, checkedIds) {
  if (confirmedDeliverables.length === 0) {
    return "Confirmed Deliverables Checklist: No confirmed deliverables yet (To be confirmed).";
  }
  const lines = ["Confirmed Deliverables Checklist:"];
  confirmedDeliverables.forEach((item, idx) => {
    const key = item.id || `deliv-${idx}`;
    const mark = checkedIds.has(key) ? "x" : " ";
    const evidenceSuffix = item.evidence ? ` (Evidence: "${item.evidence}")` : "";
    lines.push(`- [${mark}] ${item.title}: ${item.description}${evidenceSuffix}`);
  });
  return lines.join("\n");
}

function formatBriefForClipboard(brief) {
  const sections = brief.sections || {};
  const lines = [
    `# ${brief.project_title?.value || "Project Brief"}`,
    `Project Type: ${brief.project_type || "To be confirmed"}`,
    `Status: ${brief.generation_status || "completed"}`,
    "",
    "## Project Overview",
    brief.project_overview || "To be confirmed",
    "",
    `Main Objective: ${brief.main_objective || "To be confirmed"}`,
    `Intended Outcome: ${brief.intended_outcome || "To be confirmed"}`,
    "",
    "## Original Client Request",
    brief.original_request || "",
  ];

  const listSections = [
    ["Confirmed Requirements", sections.confirmed_requirements],
    ["Unclear Requirements", sections.unclear_requirements],
    ["Missing Information (To be confirmed)", sections.missing_requirements],
    ["Functional Requirements", sections.functional_requirements],
    ["Non-Functional Requirements", sections.non_functional_requirements],
    ["Design & UI Requirements", sections.design_requirements],
    ["Technical Requirements", sections.technical_requirements],
    ["User Roles & Responsibilities", sections.user_roles],
    ["Deliverables", sections.deliverables],
    ["Constraints & Dependencies", sections.constraints],
    ["Acceptance Criteria", sections.acceptance_criteria],
  ];

  listSections.forEach(([heading, items]) => {
    lines.push("", `## ${heading}`);
    if (!items || items.length === 0) {
      lines.push("- To be confirmed");
      return;
    }
    items.forEach((item) => {
      const statusLabel = STATUS_META[item.status]?.label || item.status;
      const evidenceText = item.evidence ? ` | Evidence: "${item.evidence}"` : "";
      lines.push(`- [${statusLabel}] ${item.title}: ${item.description}${evidenceText}`);
    });
  });

  lines.push(
    "",
    "## Timeline & Budget",
    `- Start Date: ${sections.timeline?.start_date || "To be confirmed"}`,
    `- Expected Deadline: ${sections.timeline?.expected_deadline || "To be confirmed"}`,
    `- Delivery Expectations: ${sections.timeline?.delivery_expectations || "To be confirmed"}`,
    `- Budget / Cost Range: ${sections.budget?.amount_or_range || "To be confirmed"}`,
    `- Payment Expectations: ${sections.budget?.payment_expectations || "To be confirmed"}`,
    `- Cost Constraints: ${sections.budget?.constraints || "To be confirmed"}`
  );

  const questions = sections.clarification_questions || [];
  if (questions.length > 0) {
    lines.push("", "## Clarification Questions");
    questions.forEach((q) => {
      lines.push(`- ${q.question_id} [${q.priority.toUpperCase()} | ${q.category}]: ${q.question}`);
    });
  }

  return lines.join("\n");
}

function BriefSectionCard({
  title,
  sectionKey,
  items,
  isEditing,
  onItemChange,
  onAddItem,
  onRemoveItem,
  emptyText = "To be confirmed",
}) {
  return (
    <Card title={title}>
      {items.length === 0 ? (
        <p className="brief-item__desc">{emptyText}</p>
      ) : (
        <div className="brief-items-list">
          {items.map((item, idx) => {
            const statusMeta = STATUS_META[item.status] || STATUS_META.to_be_confirmed;
            return (
              <article key={item.id || `${sectionKey}-${idx}`} className="brief-item">
                {isEditing ? (
                  <div className="brief-edit-row">
                    <InputField
                      id={`${sectionKey}-title-${idx}`}
                      label="Title"
                      value={item.title}
                      onChange={(e) =>
                        onItemChange(sectionKey, idx, "title", e.target.value)
                      }
                    />
                    <TextArea
                      id={`${sectionKey}-desc-${idx}`}
                      label="Description"
                      rows={3}
                      value={item.description}
                      onChange={(e) =>
                        onItemChange(sectionKey, idx, "description", e.target.value)
                      }
                    />
                    <div className="brief-edit-controls">
                      <select
                        className="brief-select"
                        aria-label={`Status for ${item.title}`}
                        value={item.status}
                        onChange={(e) =>
                          onItemChange(sectionKey, idx, "status", e.target.value)
                        }
                      >
                        <option value="confirmed">Confirmed</option>
                        <option value="unclear">Unclear</option>
                        <option value="to_be_confirmed">To be confirmed</option>
                      </select>
                      <Button
                        variant="secondary"
                        onClick={() => onRemoveItem(sectionKey, idx)}
                      >
                        Remove
                      </Button>
                    </div>
                  </div>
                ) : (
                  <>
                    <div className="brief-item__top">
                      <h3 className="brief-item__title">{item.title}</h3>
                      <div className="brief-item__badges">
                        <StatusBadge
                          status={item.source === "user_edited" ? "info" : "neutral"}
                          label={SOURCE_LABELS[item.source] || "AI Suggested"}
                        />
                        <StatusBadge
                          status={statusMeta.status}
                          label={statusMeta.label}
                        />
                      </div>
                    </div>
                    <p className="brief-item__desc">{item.description}</p>
                    {item.evidence && (
                      <div className="brief-item__evidence">
                        <strong>Evidence:</strong> &ldquo;{item.evidence}&rdquo;
                      </div>
                    )}
                    {item.note && (
                      <p className="brief-item__note">{item.note}</p>
                    )}
                  </>
                )}
              </article>
            );
          })}
        </div>
      )}

      {isEditing && (
        <div className="brief-add-row">
          <Button variant="secondary" onClick={() => onAddItem(sectionKey)}>
            + Add Item
          </Button>
        </div>
      )}
    </Card>
  );
}

/**
 * Module 07: Structured Project Brief Display & Editing Page.
 */
export function ProjectBriefPage({
  briefData,
  savedBriefId = null,
  initialEditMode = false,
  analysisData,
  clarificationQuestions = [],
  onSaveBrief,
  onBriefPersisted,
  onBackToQuestions,
  onBackToHistory,
}) {
  const [isEditing, setIsEditing] = useState(initialEditMode);
  const [draft, setDraft] = useState(() => deepClone(briefData));
  const [hasUserEdits, setHasUserEdits] = useState(
    Boolean(briefData.userModified)
  );
  const [saveMessage, setSaveMessage] = useState("");
  const [saveError, setSaveError] = useState("");
  const [isPersisting, setIsPersisting] = useState(false);
  const [regenWarning, setRegenWarning] = useState(false);
  const [isRegenerating, setIsRegenerating] = useState(false);
  const [regenError, setRegenError] = useState("");
  const [exportingFormat, setExportingFormat] = useState(null);
  const [exportFeedback, setExportFeedback] = useState(null);
  const [copyFeedback, setCopyFeedback] = useState(null);
  const [checkedDeliverableIds, setCheckedDeliverableIds] = useState(() => new Set());
  const regenLockRef = useRef(false);
  const exportLockRef = useRef(false);
  const persistLockRef = useRef(false);

  async function copyTextToClipboard(text, successMessage) {
    if (!navigator.clipboard || typeof navigator.clipboard.writeText !== "function") {
      setCopyFeedback({
        type: "error",
        message: "Clipboard access is not available in this browser context.",
      });
      return;
    }
    try {
      await navigator.clipboard.writeText(text);
      setCopyFeedback({ type: "success", message: successMessage });
    } catch {
      setCopyFeedback({
        type: "error",
        message: "Unable to copy to clipboard. Please check browser permissions.",
      });
    }
  }

  function toggleDeliverableCheck(key) {
    setCheckedDeliverableIds((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  async function persistBrief(briefToSave, modifiedFlag) {
    if (persistLockRef.current) return;
    persistLockRef.current = true;
    setIsPersisting(true);
    setSaveError("");

    try {
      const response = savedBriefId
        ? await updateSavedBrief(savedBriefId, briefToSave, modifiedFlag)
        : await saveBriefToHistory(briefToSave, modifiedFlag);

      const savedId = response?.data?.id || savedBriefId;
      setSaveMessage(
        savedBriefId
          ? "Project brief updated successfully."
          : "Project brief saved successfully."
      );
      if (onBriefPersisted && savedId) {
        onBriefPersisted(savedId);
      }
    } catch (err) {
      setSaveError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to save the project brief. Please try again."
      );
    } finally {
      persistLockRef.current = false;
      setIsPersisting(false);
    }
  }

  async function handleExport(format) {
    if (exportLockRef.current || isEditing) return;
    exportLockRef.current = true;
    setExportingFormat(format);
    setExportFeedback({
      type: "info",
      message:
        format === "pdf"
          ? "Your PDF is being prepared..."
          : "Your Word document is being prepared...",
    });

    try {
      const filename = await exportProjectBrief(
        briefData.request_id,
        briefData,
        format
      );
      setExportFeedback({
        type: "success",
        message:
          format === "pdf"
            ? `Your PDF (${filename}) has been downloaded successfully.`
            : `Your Word document (${filename}) has been downloaded successfully.`,
      });
    } catch (err) {
      setExportFeedback({
        type: "error",
        format,
        message:
          err instanceof Error && err.message
            ? err.message
            : "Unable to generate the document. Please try again.",
      });
    } finally {
      exportLockRef.current = false;
      setExportingFormat(null);
    }
  }

  const activeBrief = isEditing ? draft : briefData;
  const sections = activeBrief.sections;

  function startEdit() {
    setDraft(deepClone(briefData));
    setSaveMessage("");
    setRegenWarning(false);
    setIsEditing(true);
  }

  function cancelEdit() {
    setDraft(deepClone(briefData));
    setIsEditing(false);
  }

  async function handleSave() {
    const updated = {
      ...deepClone(draft),
      userModified: true,
    };
    setHasUserEdits(true);
    setIsEditing(false);
    if (onSaveBrief) {
      onSaveBrief(updated);
    }
    await persistBrief(updated, true);
  }

  function updateOverviewField(field, value) {
    setDraft((prev) => ({
      ...prev,
      [field]: value,
    }));
  }

  function updateTitle(value) {
    setDraft((prev) => ({
      ...prev,
      project_title: { value, source: "user_edited" },
    }));
  }

  function updateNested(group, field, value) {
    setDraft((prev) => ({
      ...prev,
      sections: {
        ...prev.sections,
        [group]: {
          ...prev.sections[group],
          [field]: value,
        },
      },
    }));
  }

  function handleItemChange(sectionKey, index, field, value) {
    setDraft((prev) => {
      const nextList = prev.sections[sectionKey].map((item, idx) =>
        idx === index
          ? {
              ...item,
              [field]: value,
              source: "user_edited",
            }
          : item
      );
      return {
        ...prev,
        sections: {
          ...prev.sections,
          [sectionKey]: nextList,
        },
      };
    });
  }

  function handleAddItem(sectionKey) {
    setDraft((prev) => {
      const nextItem = {
        id: `${sectionKey}-user-${Date.now()}`,
        title: "New Requirement",
        description: "Describe the requirement or detail.",
        status: "to_be_confirmed",
        evidence: "",
        note: "Added manually by user.",
        source: "user_edited",
      };
      return {
        ...prev,
        sections: {
          ...prev.sections,
          [sectionKey]: [...prev.sections[sectionKey], nextItem],
        },
      };
    });
  }

  function handleRemoveItem(sectionKey, index) {
    setDraft((prev) => ({
      ...prev,
      sections: {
        ...prev.sections,
        [sectionKey]: prev.sections[sectionKey].filter((_, idx) => idx !== index),
      },
    }));
  }

  async function executeRegenerate() {
    if (regenLockRef.current) return;
    regenLockRef.current = true;
    setIsRegenerating(true);
    setRegenError("");
    setRegenWarning(false);
    setSaveMessage("");

    try {
      const response = await generateProjectBrief(
        analysisData.requestId,
        analysisData.originalRequest,
        analysisData.projectTitle,
        analysisData,
        clarificationQuestions,
        analysisData.mode || "ai"
      );
      setDraft(deepClone(response.data));
      setHasUserEdits(false);
      setIsEditing(false);
      if (onSaveBrief) {
        onSaveBrief(response.data);
      }
      setSaveMessage("Project brief regenerated from the latest analysis.");
    } catch (err) {
      setRegenError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to regenerate project brief. Your current brief is preserved."
      );
    } finally {
      regenLockRef.current = false;
      setIsRegenerating(false);
    }
  }

  function handleRegenerateClick() {
    if (hasUserEdits && !regenWarning) {
      setRegenWarning(true);
      return;
    }
    executeRegenerate();
  }

  const questions = sections.clarification_questions || [];
  const highQuestions = questions.filter((q) => q.priority === "high");
  const mediumQuestions = questions.filter((q) => q.priority === "medium");
  const lowQuestions = questions.filter((q) => q.priority === "low");

  const allDeliverables = sections.deliverables || [];
  const seenDeliverableTitles = new Set();
  const confirmedDeliverables = allDeliverables.filter((item) => {
    if (item.status !== "confirmed") return false;
    const key = (item.title || "").trim().toLowerCase();
    if (!key || seenDeliverableTitles.has(key)) return false;
    seenDeliverableTitles.add(key);
    return true;
  });
  const pendingDeliverables = allDeliverables.filter(
    (item) => item.status !== "confirmed"
  );
  const checkedCount = confirmedDeliverables.filter((item, idx) =>
    checkedDeliverableIds.has(item.id || `deliv-${idx}`)
  ).length;

  return (
    <div className="brief-page">
      <PageHeading
        title="Your Project Brief"
        description="Review your project requirements and make sure everything is clear before development begins."
        action={
          <div className="brief-page__actions">
            {onBackToHistory ? (
              <Button
                variant="secondary"
                onClick={onBackToHistory}
                disabled={isRegenerating || isPersisting}
              >
                Back to History
              </Button>
            ) : (
              <Button
                variant="secondary"
                onClick={onBackToQuestions}
                disabled={isRegenerating || isPersisting}
              >
                Back to Questions
              </Button>
            )}
            {isEditing ? (
              <>
                <Button variant="secondary" onClick={cancelEdit} disabled={isPersisting}>
                  Cancel
                </Button>
                <Button variant="primary" onClick={handleSave} disabled={isPersisting}>
                  {isPersisting ? "Saving..." : savedBriefId ? "Update Brief" : "Save Changes"}
                </Button>
              </>
            ) : (
              <>
                {analysisData && (
                  <Button
                    variant="secondary"
                    onClick={handleRegenerateClick}
                    disabled={isRegenerating || isPersisting}
                  >
                    {isRegenerating ? "Regenerating..." : "Regenerate Brief"}
                  </Button>
                )}
                <Button
                  variant="secondary"
                  onClick={() =>
                    copyTextToClipboard(
                      formatBriefForClipboard(briefData),
                      "Project brief copied to clipboard."
                    )
                  }
                  disabled={isRegenerating || isPersisting}
                >
                  Copy Brief
                </Button>
                <Button
                  variant="secondary"
                  onClick={() => persistBrief(briefData, hasUserEdits)}
                  disabled={isRegenerating || isPersisting}
                >
                  {isPersisting
                    ? "Saving..."
                    : savedBriefId
                      ? "Update Saved Brief"
                      : "Save to History"}
                </Button>
                <Button
                  variant="primary"
                  onClick={startEdit}
                  disabled={isRegenerating || isPersisting}
                >
                  Edit Brief
                </Button>
              </>
            )}
          </div>
        }
      />

      {saveError && (
        <div className="brief-banner brief-banner--error" role="alert">
          <span>{saveError}</span>
        </div>
      )}

      {regenWarning && (
        <div className="brief-banner brief-banner--warning" role="alert">
          <span>
            Regenerating will replace your edited brief. Continue?
          </span>
          <div className="brief-page__actions">
            <Button
              variant="secondary"
              onClick={() => setRegenWarning(false)}
            >
              Keep My Edits
            </Button>
            <Button variant="primary" onClick={executeRegenerate}>
              Confirm Regenerate
            </Button>
          </div>
        </div>
      )}

      {regenError && (
        <div className="brief-banner brief-banner--error" role="alert">
          <span>{regenError}</span>
        </div>
      )}

      {saveMessage && (
        <div className="brief-banner brief-banner--success" role="status">
          <span>{saveMessage}</span>
        </div>
      )}

      {copyFeedback && (
        <div
          className={`brief-banner brief-banner--${copyFeedback.type}`}
          role={copyFeedback.type === "error" ? "alert" : "status"}
          aria-live="polite"
        >
          <span>{copyFeedback.message}</span>
        </div>
      )}

      {isRegenerating && (
        <LoadingState label="Regenerating structured project brief..." />
      )}

      <Card
        title="Export Your Project Brief"
        action={
          <StatusBadge
            status={isEditing ? "warning" : "success"}
            label={isEditing ? "Save changes to export" : "Ready to export"}
          />
        }
      >
        <p className="brief-item__desc">
          Download your completed project brief in your preferred document
          format. Exports always use your latest saved brief content.
        </p>

        {exportFeedback && (
          <div
            className={`brief-banner brief-banner--${
              exportFeedback.type === "error"
                ? "error"
                : exportFeedback.type === "success"
                  ? "success"
                  : "warning"
            }`}
            style={{ marginTop: "12px" }}
            role={exportFeedback.type === "error" ? "alert" : "status"}
          >
            <span>{exportFeedback.message}</span>
            {exportFeedback.type === "error" && exportFeedback.format && (
              <Button
                variant="secondary"
                onClick={() => handleExport(exportFeedback.format)}
                disabled={Boolean(exportingFormat)}
              >
                Retry
              </Button>
            )}
          </div>
        )}

        <div className="export-grid">
          <div className="export-option">
            <h3 className="export-option__title">PDF Document (.pdf)</h3>
            <p className="export-option__desc">
              Selectable-text PDF with cover section, formatted tables, status
              labels, and page numbers — ideal for sharing and sign-off.
            </p>
            <Button
              variant="primary"
              onClick={() => handleExport("pdf")}
              disabled={isEditing || Boolean(exportingFormat) || isRegenerating}
            >
              {exportingFormat === "pdf" ? "Preparing PDF..." : "Download PDF"}
            </Button>
          </div>

          <div className="export-option">
            <h3 className="export-option__title">Word Document (.docx)</h3>
            <p className="export-option__desc">
              Fully editable Microsoft Word file with structured headings,
              tables, and footer — ready for further customization.
            </p>
            <Button
              variant="secondary"
              onClick={() => handleExport("docx")}
              disabled={isEditing || Boolean(exportingFormat) || isRegenerating}
            >
              {exportingFormat === "docx"
                ? "Preparing Word..."
                : "Download Word (.docx)"}
            </Button>
          </div>
        </div>
      </Card>

      <Card
        title="Project Overview"
        action={
          <div className="brief-item__badges">
            {hasUserEdits && (
              <StatusBadge status="info" label="User Modified" />
            )}
            <StatusBadge
              status="success"
              label={activeBrief.generation_status || "completed"}
            />
          </div>
        }
      >
        <div className="brief-overview-grid">
          <div className="brief-field-group">
            <span className="brief-field-label">Project Title</span>
            {isEditing ? (
              <InputField
                id="brief-title"
                value={activeBrief.project_title.value}
                onChange={(e) => updateTitle(e.target.value)}
              />
            ) : (
              <div className="brief-item__badges">
                <span className="brief-field-value">
                  <strong>{activeBrief.project_title.value}</strong>
                </span>
                <StatusBadge
                  status={
                    activeBrief.project_title.source === "user_edited"
                      ? "info"
                      : "neutral"
                  }
                  label={
                    SOURCE_LABELS[activeBrief.project_title.source] ||
                    "AI Suggested"
                  }
                />
              </div>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Project Type</span>
            {isEditing ? (
              <InputField
                id="brief-type"
                value={activeBrief.project_type}
                onChange={(e) =>
                  updateOverviewField("project_type", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {activeBrief.project_type}
              </span>
            )}
          </div>

          <div className="brief-field-group brief-field-group--full">
            <span className="brief-field-label">Project Description</span>
            {isEditing ? (
              <TextArea
                id="brief-overview"
                rows={3}
                value={activeBrief.project_overview}
                onChange={(e) =>
                  updateOverviewField("project_overview", e.target.value)
                }
              />
            ) : (
              <p className="brief-field-value">{activeBrief.project_overview}</p>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Main Objective</span>
            {isEditing ? (
              <TextArea
                id="brief-objective"
                rows={2}
                value={activeBrief.main_objective}
                onChange={(e) =>
                  updateOverviewField("main_objective", e.target.value)
                }
              />
            ) : (
              <p className="brief-field-value">{activeBrief.main_objective}</p>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Intended Outcome</span>
            {isEditing ? (
              <TextArea
                id="brief-outcome"
                rows={2}
                value={activeBrief.intended_outcome}
                onChange={(e) =>
                  updateOverviewField("intended_outcome", e.target.value)
                }
              />
            ) : (
              <p className="brief-field-value">{activeBrief.intended_outcome}</p>
            )}
          </div>

          <div className="brief-field-group brief-field-group--full">
            <span className="brief-field-label">
              Original Client Request (Preserved)
            </span>
            <div className="brief-original-box">
              {activeBrief.original_request}
            </div>
          </div>
        </div>
      </Card>

      <BriefSectionCard
        title="Confirmed Requirements"
        sectionKey="confirmed_requirements"
        items={sections.confirmed_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="Unclear Requirements"
        sectionKey="unclear_requirements"
        items={sections.unclear_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
        emptyText="No unclear requirements recorded."
      />

      <BriefSectionCard
        title="Missing Information (To be confirmed)"
        sectionKey="missing_requirements"
        items={sections.missing_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
        emptyText="No missing requirements recorded."
      />

      <BriefSectionCard
        title="Functional Requirements"
        sectionKey="functional_requirements"
        items={sections.functional_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="Non-Functional Requirements"
        sectionKey="non_functional_requirements"
        items={sections.non_functional_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="Design & UI Requirements"
        sectionKey="design_requirements"
        items={sections.design_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="Technical Requirements"
        sectionKey="technical_requirements"
        items={sections.technical_requirements}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="User Roles & Responsibilities"
        sectionKey="user_roles"
        items={sections.user_roles}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <Card title="Project Timeline & Budget">
        <div className="brief-planning-grid">
          <div className="brief-field-group">
            <span className="brief-field-label">Start Date</span>
            {isEditing ? (
              <InputField
                id="timeline-start"
                value={sections.timeline.start_date}
                onChange={(e) =>
                  updateNested("timeline", "start_date", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.timeline.start_date || "To be confirmed"}
              </span>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Expected Deadline</span>
            {isEditing ? (
              <InputField
                id="timeline-deadline"
                value={sections.timeline.expected_deadline}
                onChange={(e) =>
                  updateNested("timeline", "expected_deadline", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.timeline.expected_deadline || "To be confirmed"}
              </span>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Delivery Expectations</span>
            {isEditing ? (
              <InputField
                id="timeline-delivery"
                value={sections.timeline.delivery_expectations}
                onChange={(e) =>
                  updateNested(
                    "timeline",
                    "delivery_expectations",
                    e.target.value
                  )
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.timeline.delivery_expectations || "To be confirmed"}
              </span>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Budget / Cost Range</span>
            {isEditing ? (
              <InputField
                id="budget-amount"
                value={sections.budget.amount_or_range}
                onChange={(e) =>
                  updateNested("budget", "amount_or_range", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.budget.amount_or_range || "To be confirmed"}
              </span>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Payment Expectations</span>
            {isEditing ? (
              <InputField
                id="budget-payment"
                value={sections.budget.payment_expectations}
                onChange={(e) =>
                  updateNested("budget", "payment_expectations", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.budget.payment_expectations || "To be confirmed"}
              </span>
            )}
          </div>

          <div className="brief-field-group">
            <span className="brief-field-label">Cost Constraints</span>
            {isEditing ? (
              <InputField
                id="budget-constraints"
                value={sections.budget.constraints}
                onChange={(e) =>
                  updateNested("budget", "constraints", e.target.value)
                }
              />
            ) : (
              <span className="brief-field-value">
                {sections.budget.constraints || "To be confirmed"}
              </span>
            )}
          </div>
        </div>
      </Card>

      <BriefSectionCard
        title="Deliverables"
        sectionKey="deliverables"
        items={sections.deliverables}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <Card
        title="Deliverables Checklist (Confirmed Only)"
        action={
          <div className="brief-item__badges">
            <StatusBadge
              status={confirmedDeliverables.length > 0 ? "success" : "neutral"}
              label={`${checkedCount} / ${confirmedDeliverables.length} complete`}
            />
            <Button
              variant="secondary"
              onClick={() =>
                copyTextToClipboard(
                  formatChecklistForClipboard(
                    confirmedDeliverables,
                    checkedDeliverableIds
                  ),
                  "Confirmed deliverables checklist copied to clipboard."
                )
              }
            >
              Copy Checklist
            </Button>
          </div>
        }
      >
        {confirmedDeliverables.length === 0 ? (
          <p className="brief-item__desc">
            No confirmed deliverables yet. Items marked &ldquo;Unclear&rdquo; or
            &ldquo;To be confirmed&rdquo; are intentionally excluded so
            assumptions are never presented as confirmed commitments.
          </p>
        ) : (
          <ul className="checklist-list" aria-label="Confirmed deliverables checklist">
            {confirmedDeliverables.map((item, idx) => {
              const key = item.id || `deliv-${idx}`;
              const isChecked = checkedDeliverableIds.has(key);
              return (
                <li
                  key={key}
                  className={`checklist-item ${isChecked ? "checklist-item--checked" : ""}`.trim()}
                >
                  <input
                    id={`checklist-${key}`}
                    type="checkbox"
                    className="checklist-item__checkbox"
                    checked={isChecked}
                    onChange={() => toggleDeliverableCheck(key)}
                    aria-label={`Mark ${item.title} as complete`}
                  />
                  <div className="checklist-item__content">
                    <label
                      htmlFor={`checklist-${key}`}
                      className="checklist-item__title"
                    >
                      {item.title}
                    </label>
                    <p className="brief-item__desc">{item.description}</p>
                    {item.evidence && (
                      <div className="brief-item__evidence">
                        <strong>Evidence:</strong> &ldquo;{item.evidence}&rdquo;
                      </div>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}

        {pendingDeliverables.length > 0 && (
          <p className="checklist-pending">
            <strong>Pending clarification ({pendingDeliverables.length}):</strong>{" "}
            {pendingDeliverables.map((d) => d.title).join(", ")} — excluded from
            the confirmed checklist until confirmed by the client.
          </p>
        )}
      </Card>

      <BriefSectionCard
        title="Constraints & Dependencies"
        sectionKey="constraints"
        items={sections.constraints}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <BriefSectionCard
        title="Acceptance Criteria"
        sectionKey="acceptance_criteria"
        items={sections.acceptance_criteria}
        isEditing={isEditing}
        onItemChange={handleItemChange}
        onAddItem={handleAddItem}
        onRemoveItem={handleRemoveItem}
      />

      <Card title="Clarification Questions (from Module 6)">
        {questions.length === 0 ? (
          <p className="brief-item__desc">No clarification questions attached.</p>
        ) : (
          [
            { label: "High Priority", items: highQuestions, badge: "error" },
            { label: "Medium Priority", items: mediumQuestions, badge: "warning" },
            { label: "Low Priority", items: lowQuestions, badge: "info" },
          ].map(
            (group) =>
              group.items.length > 0 && (
                <div key={group.label} className="brief-question-group">
                  <h3 className="brief-question-group__title">
                    {group.label} ({group.items.length})
                  </h3>
                  <div className="brief-items-list">
                    {group.items.map((q) => (
                      <article key={q.question_id} className="brief-item">
                        <div className="brief-item__top">
                          <span className="brief-item__title">
                            {q.question_id}: {q.question}
                          </span>
                          <div className="brief-item__badges">
                            <StatusBadge status="neutral" label={q.category} />
                            <StatusBadge status={group.badge} label={q.priority} />
                          </div>
                        </div>
                        <p className="brief-item__note">{q.reason}</p>
                      </article>
                    ))}
                  </div>
                </div>
              )
          )
        )}
      </Card>

      <p className="brief-session-note">
        Saved briefs are stored in the backend SQLite database. Authentication is not enabled in this prototype, so all briefs are shared within the workspace.
      </p>
    </div>
  );
}
