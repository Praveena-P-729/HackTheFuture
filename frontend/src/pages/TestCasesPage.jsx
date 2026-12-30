import { useCallback, useEffect, useState } from "react";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { EmptyState } from "../components/EmptyState";
import { InputField } from "../components/InputField";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { TextArea } from "../components/TextArea";
import { listSavedBriefs } from "../services/briefHistoryService";
import {
  bulkReviewTestCases,
  createTestCase,
  decideProposal,
  deleteTestCase,
  downloadTestCasesCsv,
  duplicateTestCase,
  fetchCoverageSummary,
  fetchTestCaseMeta,
  fetchTestCases,
  fetchTraceabilityMatrix,
  generateTestCases,
  updateTestCase,
} from "../services/testCaseService";
import "./TestCasesPage.css";

const REVIEW_BADGE = {
  Draft: "neutral",
  Reviewed: "info",
  Approved: "success",
  "Needs Update": "warning",
};

const EXEC_BADGE = {
  "Not Run": "neutral",
  Passed: "success",
  Failed: "error",
  Blocked: "warning",
};

const EMPTY_FORM = {
  title: "",
  linked_requirement_id: "",
  linked_requirement_title: "",
  linked_user_story: "",
  linked_criterion_id: "",
  linked_criterion_text: "",
  case_type: "positive",
  priority: "medium",
  preconditions: "",
  test_data: "",
  stepsText: "",
  expected_result: "",
  notes: "",
};

/**
 * Module 18: Requirement-to-Test Case Generator workspace.
 */
export function TestCasesPage({ initialBriefId = "", onOpenNewBrief }) {
  const [briefs, setBriefs] = useState([]);
  const [selectedBriefId, setSelectedBriefId] = useState(initialBriefId);
  const [activeTab, setActiveTab] = useState("cases");

  const [meta, setMeta] = useState(null);
  const [testCases, setTestCases] = useState([]);
  const [coverage, setCoverage] = useState(null);
  const [traceability, setTraceability] = useState([]);

  const [selectedReqIds, setSelectedReqIds] = useState(new Set());
  const [selectedCaseIds, setSelectedCaseIds] = useState(new Set());
  const [skippedReport, setSkippedReport] = useState([]);
  const [partialFailures, setPartialFailures] = useState([]);

  const [filters, setFilters] = useState({
    search: "",
    requirement_id: "all",
    case_type: "all",
    priority: "all",
    review_status: "all",
    execution_status: "all",
  });

  const [isLoadingBriefs, setIsLoadingBriefs] = useState(true);
  const [isLoadingData, setIsLoadingData] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState("");

  const [modalMode, setModalMode] = useState(null); // null | "create" | "edit"
  const [editingCase, setEditingCase] = useState(null);
  const [formState, setFormState] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState("");
  const [deleteTarget, setDeleteTarget] = useState(null);

  useEffect(() => {
    let active = true;
    setIsLoadingBriefs(true);
    listSavedBriefs({ page: 1, pageSize: 50, sort: "recently_updated" })
      .then((res) => {
        if (!active) return;
        const list = res?.data?.items || [];
        setBriefs(list);
        if (!selectedBriefId && list.length > 0) {
          setSelectedBriefId(initialBriefId || list[0].id);
        }
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Unable to load saved briefs.");
      })
      .finally(() => {
        if (active) setIsLoadingBriefs(false);
      });
    return () => {
      active = false;
    };
  }, [initialBriefId]);

  const loadWorkspace = useCallback(async (briefId, currentFilters) => {
    if (!briefId) return;
    setIsLoadingData(true);
    setError("");
    try {
      const [metaRes, casesRes, covRes, traceRes] = await Promise.all([
        fetchTestCaseMeta(briefId),
        fetchTestCases(briefId, currentFilters),
        fetchCoverageSummary(briefId),
        fetchTraceabilityMatrix(briefId),
      ]);
      setMeta(metaRes.data);
      setTestCases(casesRes.data || []);
      setCoverage(covRes.data);
      setTraceability(traceRes.data || []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load test case workspace.");
    } finally {
      setIsLoadingData(false);
    }
  }, []);

  useEffect(() => {
    if (selectedBriefId) {
      loadWorkspace(selectedBriefId, filters);
    }
  }, [selectedBriefId, filters, loadWorkspace]);

  function toggleReq(reqId) {
    setSelectedReqIds((prev) => {
      const next = new Set(prev);
      if (next.has(reqId)) next.delete(reqId);
      else next.add(reqId);
      return next;
    });
  }

  function toggleCase(caseId) {
    setSelectedCaseIds((prev) => {
      const next = new Set(prev);
      if (next.has(caseId)) next.delete(caseId);
      else next.add(caseId);
      return next;
    });
  }

  async function handleGenerate(mode, regenerate = false) {
    if (!selectedBriefId || isGenerating) return;
    setIsGenerating(true);
    setError("");
    setFeedback("");
    setPartialFailures([]);
    try {
      const payload = {
        mode,
        regenerate,
        requirement_ids:
          selectedReqIds.size > 0 ? Array.from(selectedReqIds) : undefined,
      };
      const res = await generateTestCases(selectedBriefId, payload);
      setSkippedReport(res.data.skipped_requirements || []);
      setPartialFailures(res.data.partial_failures || []);
      setFeedback(res.message);
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Test case generation failed. Existing data was not modified."
      );
    } finally {
      setIsGenerating(false);
    }
  }

  function openCreateModal() {
    setModalMode("create");
    setEditingCase(null);
    setFormState(EMPTY_FORM);
    setFormError("");
  }

  function openEditModal(tc) {
    setModalMode("edit");
    setEditingCase(tc);
    setFormState({
      title: tc.title,
      linked_requirement_id: tc.linked_requirement_id,
      linked_requirement_title: tc.linked_requirement_title,
      linked_user_story: tc.linked_user_story,
      linked_criterion_id: tc.linked_criterion_id,
      linked_criterion_text: tc.linked_criterion_text,
      case_type: tc.case_type,
      priority: tc.priority,
      preconditions: tc.preconditions,
      test_data: tc.test_data,
      stepsText: (tc.steps || []).join("\n"),
      expected_result: tc.expected_result,
      notes: tc.notes,
    });
    setFormError("");
  }

  async function handleSaveForm(event) {
    event.preventDefault();
    const steps = formState.stepsText
      .split("\n")
      .map((s) => s.trim())
      .filter(Boolean);
    if (formState.title.trim().length < 3) {
      setFormError("Title must be at least 3 characters.");
      return;
    }
    if (steps.length === 0) {
      setFormError("Please enter at least one test step.");
      return;
    }
    if (formState.expected_result.trim().length < 3) {
      setFormError("Expected result must be at least 3 characters.");
      return;
    }

    const payload = {
      title: formState.title.trim(),
      linked_requirement_id: formState.linked_requirement_id.trim(),
      linked_requirement_title: formState.linked_requirement_title.trim(),
      linked_user_story: formState.linked_user_story.trim(),
      linked_criterion_id: formState.linked_criterion_id.trim(),
      linked_criterion_text: formState.linked_criterion_text.trim(),
      case_type: formState.case_type,
      priority: formState.priority,
      preconditions: formState.preconditions.trim(),
      test_data: formState.test_data.trim(),
      steps,
      expected_result: formState.expected_result.trim(),
      notes: formState.notes.trim(),
    };

    try {
      if (modalMode === "create") {
        await createTestCase(selectedBriefId, payload);
        setFeedback("Test case created.");
      } else if (editingCase) {
        await updateTestCase(selectedBriefId, editingCase.id, payload);
        setFeedback(`Updated ${editingCase.test_case_code} (marked as manually edited).`);
      }
      setModalMode(null);
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setFormError(err instanceof Error ? err.message : "Unable to save test case.");
    }
  }

  async function handleQuickStatus(tc, field, value) {
    try {
      await updateTestCase(selectedBriefId, tc.id, { [field]: value });
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to update status.");
    }
  }

  async function handleDuplicate(tc) {
    try {
      const res = await duplicateTestCase(selectedBriefId, tc.id);
      setFeedback(`Duplicated as ${res.data.test_case_code}.`);
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to duplicate test case.");
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget) return;
    try {
      await deleteTestCase(selectedBriefId, deleteTarget.id);
      setFeedback(`Deleted ${deleteTarget.test_case_code}. Its ID will not be reused.`);
      setDeleteTarget(null);
      setSelectedCaseIds((prev) => {
        const next = new Set(prev);
        next.delete(deleteTarget.id);
        return next;
      });
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to delete test case.");
    }
  }

  async function handleBulkReview(statusValue) {
    if (selectedCaseIds.size === 0) return;
    try {
      const res = await bulkReviewTestCases(
        selectedBriefId,
        Array.from(selectedCaseIds),
        statusValue
      );
      setFeedback(res.message);
      setSelectedCaseIds(new Set());
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bulk update failed.");
    }
  }

  async function handleProposalDecision(proposalId, decision) {
    try {
      const res = await decideProposal(selectedBriefId, proposalId, decision);
      setFeedback(res.message);
      await loadWorkspace(selectedBriefId, filters);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to resolve proposal.");
    }
  }

  async function handleExportCsv() {
    try {
      const filename = await downloadTestCasesCsv(selectedBriefId, filters);
      setFeedback(`Exported ${filename} with spreadsheet formula-injection protection.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV export failed.");
    }
  }

  if (isLoadingBriefs) {
    return <LoadingState label="Loading saved project briefs..." />;
  }

  if (briefs.length === 0) {
    return (
      <div className="tc-page">
        <PageHeading
          title="Test Case Generator"
          description="Turn confirmed requirements and acceptance criteria into structured, traceable test cases."
        />
        <EmptyState
          title="No Saved Project Briefs Yet"
          description="Create and save a project brief first to generate traceable test cases from confirmed requirements."
          actionLabel="Create New Brief"
          onAction={onOpenNewBrief}
        />
      </div>
    );
  }

  const eligibleReqs = (meta?.requirements || []).filter((r) => r.eligible);
  const ineligibleReqs = (meta?.requirements || []).filter((r) => !r.eligible);
  const pendingProposals = meta?.pending_proposals || [];
  const openQuestions = meta?.open_questions || [];

  return (
    <div className="tc-page">
      <PageHeading
        title="Requirement-to-Test Case Generator"
        description="Generate, review, edit, trace, and export test cases strictly from confirmed requirements and acceptance criteria."
        action={
          <div className="tc-actions-row">
            <Button variant="secondary" onClick={openCreateModal} disabled={!selectedBriefId}>
              + New Test Case
            </Button>
            <Button variant="secondary" onClick={handleExportCsv} disabled={testCases.length === 0}>
              Export CSV
            </Button>
          </div>
        }
      />

      <Card>
        <div className="tc-brief-bar">
          <div className="tc-brief-select">
            <label className="tc-label" htmlFor="tc-brief-picker">
              Project Brief
            </label>
            <select
              id="tc-brief-picker"
              className="tc-select"
              value={selectedBriefId}
              onChange={(e) => {
                setSelectedBriefId(e.target.value);
                setSelectedReqIds(new Set());
                setSelectedCaseIds(new Set());
              }}
            >
              {briefs.map((b) => (
                <option key={b.id} value={b.id}>
                  {b.project_title}
                </option>
              ))}
            </select>
          </div>
          {meta && (
            <StatusBadge status="info" label={`Brief v${meta.brief_version}`} />
          )}
        </div>
      </Card>

      {error && (
        <div className="tc-banner tc-banner--error" role="alert">
          <span>{error}</span>
          <Button variant="secondary" onClick={() => setError("")}>
            Dismiss
          </Button>
        </div>
      )}

      {feedback && (
        <div className="tc-banner tc-banner--success" role="status">
          <span>{feedback}</span>
          <Button variant="secondary" onClick={() => setFeedback("")}>
            Dismiss
          </Button>
        </div>
      )}

      {partialFailures.length > 0 && (
        <div className="tc-banner tc-banner--error">
          <div>
            <strong>Some generated items were rejected:</strong>
            <ul>
              {partialFailures.map((msg, idx) => (
                <li key={idx}>{msg}</li>
              ))}
            </ul>
          </div>
        </div>
      )}

      {coverage && (
        <div className="tc-kpi-grid">
          <div className="tc-kpi">
            <div className="tc-kpi__value">{coverage.total_test_cases}</div>
            <div className="tc-kpi__label">Total Test Cases</div>
          </div>
          <div className="tc-kpi">
            <div className="tc-kpi__value">{coverage.coverage_percent}%</div>
            <div className="tc-kpi__label">
              Criteria Covered ({coverage.covered_criteria}/{coverage.total_criteria})
            </div>
          </div>
          <div className="tc-kpi">
            <div className="tc-kpi__value">{coverage.by_review_status?.Approved || 0}</div>
            <div className="tc-kpi__label">Approved</div>
          </div>
          <div className="tc-kpi">
            <div className="tc-kpi__value">{coverage.by_review_status?.["Needs Update"] || 0}</div>
            <div className="tc-kpi__label">Needs Update</div>
          </div>
          <div className="tc-kpi">
            <div className="tc-kpi__value">{pendingProposals.length}</div>
            <div className="tc-kpi__label">Pending Proposals</div>
          </div>
        </div>
      )}

      <div className="tc-tabs" role="tablist">
        <button
          type="button"
          className={`tc-tab ${activeTab === "cases" ? "tc-tab--active" : ""}`}
          onClick={() => setActiveTab("cases")}
        >
          Test Cases ({testCases.length})
        </button>
        <button
          type="button"
          className={`tc-tab ${activeTab === "generate" ? "tc-tab--active" : ""}`}
          onClick={() => setActiveTab("generate")}
        >
          Generate ({eligibleReqs.length} Eligible)
        </button>
        <button
          type="button"
          className={`tc-tab ${activeTab === "traceability" ? "tc-tab--active" : ""}`}
          onClick={() => setActiveTab("traceability")}
        >
          Traceability &amp; Coverage
        </button>
        <button
          type="button"
          className={`tc-tab ${activeTab === "proposals" ? "tc-tab--active" : ""}`}
          onClick={() => setActiveTab("proposals")}
        >
          Proposals &amp; Questions ({pendingProposals.length + openQuestions.length})
        </button>
      </div>

      {isLoadingData && <LoadingState label="Refreshing test case workspace..." />}

      {activeTab === "generate" && meta && (
        <Card title="Select Confirmed Requirements to Generate">
          <p className="tc-req-meta">
            Leave all unchecked to generate for all eligible confirmed requirements.
            Unconfirmed or out-of-scope items are skipped automatically.
          </p>

          <div className="tc-req-list">
            {eligibleReqs.map((req) => (
              <label key={req.id} className="tc-req-row">
                <div className="tc-req-main">
                  <input
                    type="checkbox"
                    checked={selectedReqIds.has(req.id)}
                    onChange={() => toggleReq(req.id)}
                  />
                  <div>
                    <div className="tc-req-title">{req.title}</div>
                    <div className="tc-req-meta">{req.description}</div>
                    <div className="tc-req-meta">
                      Matched criteria: {req.matching_criteria_count}
                    </div>
                  </div>
                </div>
                <StatusBadge status="success" label="Eligible" />
              </label>
            ))}

            {ineligibleReqs.map((req) => (
              <div key={req.id} className="tc-req-row tc-req-row--disabled">
                <div>
                  <div className="tc-req-title">{req.title}</div>
                  <div className="tc-req-meta">{req.skip_reason}</div>
                </div>
                <StatusBadge status="neutral" label="Skipped" />
              </div>
            ))}
          </div>

          <div className="tc-actions-row">
            <Button
              variant="primary"
              onClick={() => handleGenerate("ai", false)}
              disabled={isGenerating || eligibleReqs.length === 0}
            >
              {isGenerating ? "Generating..." : "Generate with AI"}
            </Button>
            <Button
              variant="secondary"
              onClick={() => handleGenerate("rule_based", false)}
              disabled={isGenerating || eligibleReqs.length === 0}
            >
              Generate (Rule-Based)
            </Button>
            <Button
              variant="secondary"
              onClick={() => handleGenerate("rule_based", true)}
              disabled={isGenerating || eligibleReqs.length === 0}
            >
              Regenerate (Propose Updates)
            </Button>
          </div>

          {skippedReport.length > 0 && (
            <div style={{ marginTop: "14px" }}>
              <div className="tc-label">Skipped Requirements Report</div>
              <ul>
                {skippedReport.map((s) => (
                  <li key={s.requirement_id} className="tc-req-meta">
                    <strong>{s.title}:</strong> {s.reason}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}

      {activeTab === "cases" && (
        <>
          <Card>
            <div className="tc-filters">
              <input
                type="search"
                className="tc-search-input"
                placeholder="Search ID, title, requirement, notes..."
                value={filters.search}
                onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
              />
              <select
                className="tc-select"
                value={filters.requirement_id}
                onChange={(e) => setFilters((f) => ({ ...f, requirement_id: e.target.value }))}
              >
                <option value="all">All Requirements</option>
                {(meta?.requirements || []).map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.title}
                  </option>
                ))}
              </select>
              <select
                className="tc-select"
                value={filters.case_type}
                onChange={(e) => setFilters((f) => ({ ...f, case_type: e.target.value }))}
              >
                <option value="all">All Types</option>
                <option value="positive">Positive</option>
                <option value="negative">Negative</option>
                <option value="boundary">Boundary</option>
                <option value="edge">Edge</option>
                <option value="permission">Permission</option>
              </select>
              <select
                className="tc-select"
                value={filters.priority}
                onChange={(e) => setFilters((f) => ({ ...f, priority: e.target.value }))}
              >
                <option value="all">All Priorities</option>
                <option value="high">High</option>
                <option value="medium">Medium</option>
                <option value="low">Low</option>
              </select>
              <select
                className="tc-select"
                value={filters.review_status}
                onChange={(e) => setFilters((f) => ({ ...f, review_status: e.target.value }))}
              >
                <option value="all">All Review Statuses</option>
                <option value="Draft">Draft</option>
                <option value="Reviewed">Reviewed</option>
                <option value="Approved">Approved</option>
                <option value="Needs Update">Needs Update</option>
              </select>
            </div>
          </Card>

          {selectedCaseIds.size > 0 && (
            <div className="tc-bulk-bar">
              <span>{selectedCaseIds.size} selected</span>
              <div className="tc-actions-row">
                <Button variant="secondary" onClick={() => handleBulkReview("Reviewed")}>
                  Mark Reviewed
                </Button>
                <Button variant="primary" onClick={() => handleBulkReview("Approved")}>
                  Bulk Approve
                </Button>
                <Button variant="secondary" onClick={() => setSelectedCaseIds(new Set())}>
                  Clear Selection
                </Button>
              </div>
            </div>
          )}

          {testCases.length === 0 ? (
            <EmptyState
              title="No Test Cases Found"
              description="Use the Generate tab to create traceable test cases from confirmed requirements, or click '+ New Test Case'."
              actionLabel="Go to Generate"
              onAction={() => setActiveTab("generate")}
            />
          ) : (
            <div className="tc-card-list">
              {testCases.map((tc) => (
                <div key={tc.id} className="tc-item">
                  <div className="tc-item__header">
                    <div className="tc-item__title-wrap">
                      <input
                        type="checkbox"
                        checked={selectedCaseIds.has(tc.id)}
                        onChange={() => toggleCase(tc.id)}
                        aria-label={`Select ${tc.test_case_code}`}
                      />
                      <div>
                        <div className="tc-badges" style={{ marginBottom: "4px" }}>
                          <span className="tc-code">{tc.test_case_code}</span>
                          <StatusBadge status="info" label={tc.case_type} />
                          <StatusBadge status={tc.priority === "high" ? "error" : tc.priority === "medium" ? "warning" : "neutral"} label={tc.priority} />
                          <StatusBadge status={REVIEW_BADGE[tc.review_status] || "neutral"} label={tc.review_status} />
                          <StatusBadge status={EXEC_BADGE[tc.execution_status] || "neutral"} label={tc.execution_status} />
                          {tc.is_manual_edit && <StatusBadge status="neutral" label="Manual Edit" />}
                        </div>
                        <div className="tc-item__title">{tc.title}</div>
                      </div>
                    </div>
                    <div className="tc-actions-row">
                      <Button variant="secondary" onClick={() => openEditModal(tc)}>
                        Edit
                      </Button>
                      <Button variant="secondary" onClick={() => handleDuplicate(tc)}>
                        Duplicate
                      </Button>
                      <Button variant="secondary" onClick={() => setDeleteTarget(tc)}>
                        Delete
                      </Button>
                    </div>
                  </div>

                  {tc.is_stale_reason && (
                    <div className="tc-banner tc-banner--error">
                      <span><strong>Needs Update:</strong> {tc.is_stale_reason}</span>
                    </div>
                  )}

                  <div className="tc-meta-grid">
                    <div><strong>Requirement:</strong> {tc.linked_requirement_title || tc.linked_requirement_id || "—"}</div>
                    <div><strong>Criterion:</strong> {tc.linked_criterion_text || tc.linked_criterion_id || "—"}</div>
                    <div><strong>Source Brief:</strong> v{tc.source_brief_version}</div>
                    <div><strong>Preconditions:</strong> {tc.preconditions || "—"}</div>
                  </div>

                  {tc.test_data && (
                    <div className="tc-req-meta"><strong>Test Data:</strong> {tc.test_data}</div>
                  )}

                  <ol className="tc-steps">
                    {tc.steps.map((s, idx) => (
                      <li key={idx}>{s}</li>
                    ))}
                  </ol>

                  <div className="tc-req-meta"><strong>Expected Result:</strong> {tc.expected_result}</div>

                  <div className="tc-actions-row">
                    <select
                      className="tc-select"
                      aria-label={`Review status for ${tc.test_case_code}`}
                      value={tc.review_status}
                      onChange={(e) => handleQuickStatus(tc, "review_status", e.target.value)}
                    >
                      <option value="Draft">Draft</option>
                      <option value="Reviewed">Reviewed</option>
                      <option value="Approved">Approved</option>
                      <option value="Needs Update">Needs Update</option>
                    </select>
                    <select
                      className="tc-select"
                      aria-label={`Execution status for ${tc.test_case_code}`}
                      value={tc.execution_status}
                      onChange={(e) => handleQuickStatus(tc, "execution_status", e.target.value)}
                    >
                      <option value="Not Run">Not Run</option>
                      <option value="Passed">Passed</option>
                      <option value="Failed">Failed</option>
                      <option value="Blocked">Blocked</option>
                    </select>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}

      {activeTab === "traceability" && (
        <div className="tc-card-list">
          {coverage && (
            <Card title="Criteria Coverage Breakdown">
              {coverage.criteria_breakdown.length === 0 ? (
                <p className="tc-req-meta">No acceptance criteria defined in this brief yet.</p>
              ) : (
                <div className="tc-req-list">
                  {coverage.criteria_breakdown.map((c) => (
                    <div key={c.criterion_id} className="tc-req-row">
                      <div>
                        <div className="tc-req-title">{c.criterion_title}</div>
                        <div className="tc-req-meta">{c.criterion_description}</div>
                      </div>
                      <StatusBadge
                        status={c.covered ? "success" : "warning"}
                        label={c.covered ? `Covered (${c.test_case_codes.join(", ")})` : "No Tests"}
                      />
                    </div>
                  ))}
                </div>
              )}
            </Card>
          )}

          {traceability.map((node) => (
            <div key={node.requirement_id} className="tc-trace-req">
              <div className="tc-item__header">
                <strong>{node.requirement_title}</strong>
                <StatusBadge
                  status={node.eligible ? "success" : "neutral"}
                  label={node.eligible ? "Confirmed" : node.skip_reason || node.status}
                />
              </div>
              {node.criteria.map((c) => (
                <div key={c.criterion_id} className="tc-trace-crit">
                  <div className="tc-req-title">{c.criterion_title}</div>
                  {c.test_cases.length === 0 ? (
                    <span className="tc-req-meta">No linked test cases.</span>
                  ) : (
                    <div className="tc-badges">
                      {c.test_cases.map((tc) => (
                        <span key={tc.id} className="tc-code">
                          {tc.test_case_code}: {tc.review_status}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}
              {node.direct_test_cases.length > 0 && (
                <div className="tc-trace-crit">
                  <div className="tc-req-meta">Direct (no linked criterion):</div>
                  <div className="tc-badges">
                    {node.direct_test_cases.map((tc) => (
                      <span key={tc.id} className="tc-code">
                        {tc.test_case_code}: {tc.title}
                      </span>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {activeTab === "proposals" && (
        <div className="tc-card-list">
          <Card title="Pending Regeneration Proposals">
            {pendingProposals.length === 0 ? (
              <p className="tc-req-meta">No pending update proposals.</p>
            ) : (
              pendingProposals.map((p) => (
                <div key={p.id} className="tc-item" style={{ marginBottom: "10px" }}>
                  <div className="tc-badges">
                    <span className="tc-code">{p.target_test_case_code}</span>
                    <StatusBadge status="warning" label="Pending Review" />
                  </div>
                  <div className="tc-req-meta">{p.reason}</div>
                  <div className="tc-req-title">Proposed: {p.proposed_payload.title}</div>
                  <div className="tc-req-meta">
                    Expected: {p.proposed_payload.expected_result}
                  </div>
                  <div className="tc-actions-row">
                    <Button variant="primary" onClick={() => handleProposalDecision(p.id, "accept")}>
                      Accept Proposal
                    </Button>
                    <Button variant="secondary" onClick={() => handleProposalDecision(p.id, "reject")}>
                      Reject (Keep Current)
                    </Button>
                  </div>
                </div>
              ))
            )}
          </Card>

          <Card title="Flagged Open Questions">
            {openQuestions.length === 0 ? (
              <p className="tc-req-meta">No open questions flagged.</p>
            ) : (
              openQuestions.map((q) => (
                <div key={q.id} className="tc-req-row" style={{ marginBottom: "8px" }}>
                  <div>
                    <div className="tc-req-title">{q.question}</div>
                    <div className="tc-req-meta">
                      {q.linked_requirement_title} — {q.reason}
                    </div>
                  </div>
                </div>
              ))
            )}
          </Card>
        </div>
      )}

      {modalMode && (
        <div className="tc-modal-backdrop" role="dialog" aria-modal="true">
          <form className="tc-modal" onSubmit={handleSaveForm}>
            <h3>{modalMode === "create" ? "Create Test Case" : `Edit ${editingCase?.test_case_code}`}</h3>
            {formError && <div className="tc-banner tc-banner--error">{formError}</div>}
            <InputField
              id="tc-title"
              label="Title"
              value={formState.title}
              onChange={(e) => setFormState((s) => ({ ...s, title: e.target.value }))}
              required
            />
            <div className="tc-form-grid">
              <div className="tc-brief-select">
                <label className="tc-label" htmlFor="tc-type">Type</label>
                <select
                  id="tc-type"
                  className="tc-select"
                  value={formState.case_type}
                  onChange={(e) => setFormState((s) => ({ ...s, case_type: e.target.value }))}
                >
                  <option value="positive">Positive</option>
                  <option value="negative">Negative</option>
                  <option value="boundary">Boundary</option>
                  <option value="edge">Edge</option>
                  <option value="permission">Permission</option>
                </select>
              </div>
              <div className="tc-brief-select">
                <label className="tc-label" htmlFor="tc-priority">Priority</label>
                <select
                  id="tc-priority"
                  className="tc-select"
                  value={formState.priority}
                  onChange={(e) => setFormState((s) => ({ ...s, priority: e.target.value }))}
                >
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>
            <InputField
              id="tc-pre"
              label="Preconditions"
              value={formState.preconditions}
              onChange={(e) => setFormState((s) => ({ ...s, preconditions: e.target.value }))}
            />
            <InputField
              id="tc-data"
              label="Test Data"
              value={formState.test_data}
              onChange={(e) => setFormState((s) => ({ ...s, test_data: e.target.value }))}
            />
            <TextArea
              id="tc-steps"
              label="Steps (one per line)"
              rows={4}
              value={formState.stepsText}
              onChange={(e) => setFormState((s) => ({ ...s, stepsText: e.target.value }))}
              required
            />
            <TextArea
              id="tc-expected"
              label="Expected Result"
              rows={2}
              value={formState.expected_result}
              onChange={(e) => setFormState((s) => ({ ...s, expected_result: e.target.value }))}
              required
            />
            <TextArea
              id="tc-notes"
              label="Notes"
              rows={2}
              value={formState.notes}
              onChange={(e) => setFormState((s) => ({ ...s, notes: e.target.value }))}
            />
            <div className="tc-actions-row">
              <Button type="submit" variant="primary">Save Test Case</Button>
              <Button type="button" variant="secondary" onClick={() => setModalMode(null)}>Cancel</Button>
            </div>
          </form>
        </div>
      )}

      {deleteTarget && (
        <div className="tc-modal-backdrop" role="dialog" aria-modal="true">
          <div className="tc-modal" style={{ maxWidth: "440px" }}>
            <h3>Delete {deleteTarget.test_case_code}?</h3>
            <p className="tc-req-meta">
              This will permanently remove &ldquo;{deleteTarget.title}&rdquo;. Its ID ({deleteTarget.test_case_code}) will never be reused.
            </p>
            <div className="tc-actions-row">
              <Button variant="primary" onClick={handleConfirmDelete}>Confirm Delete</Button>
              <Button variant="secondary" onClick={() => setDeleteTarget(null)}>Cancel</Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
