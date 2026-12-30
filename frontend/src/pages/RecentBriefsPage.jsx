import { useCallback, useEffect, useState } from "react";
import { Button } from "../components/Button";
import { EmptyState } from "../components/EmptyState";
import { BriefsIcon, SearchIcon } from "../components/Icons";
import { LoadingState } from "../components/LoadingState";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import {
  deleteSavedBrief,
  getSavedBrief,
  listSavedBriefs,
} from "../services/briefHistoryService";
import { exportProjectBrief } from "../services/requestService";
import "./RecentBriefsPage.css";

function formatDate(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  return Number.isNaN(date.getTime())
    ? isoString
    : date.toLocaleString(undefined, {
        year: "numeric",
        month: "short",
        day: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
}

/**
 * Module 09: Project Brief History, Search, Filter, Sort, Pagination & Management.
 */
export function RecentBriefsPage({ onCreateNewBrief, onOpenBrief }) {
  const [items, setItems] = useState([]);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [sort, setSort] = useState("newest");
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [isDeleting, setIsDeleting] = useState(false);
  const [busyId, setBusyId] = useState(null);

  const loadBriefs = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await listSavedBriefs({
        search,
        status: statusFilter,
        sort,
        page,
        pageSize: 6,
      });
      const data = response.data;
      setItems(data.items || []);
      setTotal(data.total || 0);
      setTotalPages(data.total_pages || 1);
    } catch (err) {
      setError(
        err instanceof Error && err.message
          ? err.message
          : "Unable to load saved project briefs."
      );
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, sort, page]);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      loadBriefs();
    }, 250);
    return () => window.clearTimeout(timer);
  }, [loadBriefs]);

  function handleSearchChange(event) {
    setSearch(event.target.value);
    setPage(1);
  }

  function handleStatusChange(event) {
    setStatusFilter(event.target.value);
    setPage(1);
  }

  function handleSortChange(event) {
    setSort(event.target.value);
    setPage(1);
  }

  async function handleOpen(briefId, editMode = false) {
    setBusyId(briefId);
    setFeedback(null);
    try {
      const response = await getSavedBrief(briefId);
      if (onOpenBrief) {
        onOpenBrief(response.data, editMode);
      }
    } catch (err) {
      setFeedback({
        type: "error",
        message:
          err instanceof Error && err.message
            ? err.message
            : "Unable to open the selected project brief.",
      });
    } finally {
      setBusyId(null);
    }
  }

  async function handleExportFromHistory(briefSummary, format) {
    setBusyId(briefSummary.id);
    setFeedback({
      type: "warning",
      message:
        format === "pdf"
          ? "Your PDF is being prepared..."
          : "Your Word document is being prepared...",
    });
    try {
      const detailRes = await getSavedBrief(briefSummary.id);
      const briefPayload = detailRes.data.structured_brief;
      const filename = await exportProjectBrief(
        briefSummary.request_id,
        briefPayload,
        format
      );
      setFeedback({
        type: "success",
        message: `Downloaded ${filename} successfully.`,
      });
    } catch (err) {
      setFeedback({
        type: "error",
        message:
          err instanceof Error && err.message
            ? err.message
            : "Unable to export the selected brief.",
      });
    } finally {
      setBusyId(null);
    }
  }

  async function handleConfirmDelete() {
    if (!deleteTarget || isDeleting) return;
    setIsDeleting(true);
    setFeedback(null);
    try {
      await deleteSavedBrief(deleteTarget.id);
      setFeedback({
        type: "success",
        message: `Deleted "${deleteTarget.project_title}" successfully.`,
      });
      setDeleteTarget(null);
      if (items.length === 1 && page > 1) {
        setPage((p) => p - 1);
      } else {
        await loadBriefs();
      }
    } catch (err) {
      setFeedback({
        type: "error",
        message:
          err instanceof Error && err.message
            ? err.message
            : "Unable to delete the project brief.",
      });
    } finally {
      setIsDeleting(false);
    }
  }

  const hasFilters = Boolean(search.trim()) || statusFilter !== "all";

  return (
    <div className="history-page">
      <PageHeading
        title="Project Brief History"
        description="Manage, review, and access all your previously created project briefs."
        action={
          <Button variant="primary" onClick={onCreateNewBrief}>
            Create New Brief
          </Button>
        }
      />

      <div className="history-controls" role="search" aria-label="Search and filter project briefs">
        <input
          type="search"
          className="history-input"
          placeholder="Search by project title, description, or original request..."
          value={search}
          onChange={handleSearchChange}
          aria-label="Search project briefs"
        />

        <select
          className="history-select"
          value={statusFilter}
          onChange={handleStatusChange}
          aria-label="Filter briefs"
        >
          <option value="all">All Briefs</option>
          <option value="completed">Completed</option>
          <option value="draft">Drafts</option>
          <option value="recently_created">Recently Created (7 days)</option>
          <option value="recently_updated">Recently Updated (7 days)</option>
        </select>

        <select
          className="history-select"
          value={sort}
          onChange={handleSortChange}
          aria-label="Sort briefs"
        >
          <option value="newest">Newest First</option>
          <option value="oldest">Oldest First</option>
          <option value="recently_updated">Recently Updated</option>
          <option value="alphabetical">Alphabetical (A–Z)</option>
        </select>
      </div>

      {feedback && (
        <div
          className={`history-banner history-banner--${feedback.type}`}
          role={feedback.type === "error" ? "alert" : "status"}
        >
          <span>{feedback.message}</span>
        </div>
      )}

      {error && (
        <div className="history-banner history-banner--error" role="alert">
          <span>{error}</span>
          <Button variant="secondary" onClick={loadBriefs}>
            Retry
          </Button>
        </div>
      )}

      {loading ? (
        <LoadingState label="Loading saved project briefs..." />
      ) : items.length === 0 ? (
        hasFilters ? (
          <EmptyState
            icon={<SearchIcon />}
            title="No project briefs match your search."
            description="Try adjusting your search keywords or clearing your filter."
            action={
              <Button
                variant="secondary"
                onClick={() => {
                  setSearch("");
                  setStatusFilter("all");
                  setPage(1);
                }}
              >
                Clear Filters
              </Button>
            }
          />
        ) : (
          <EmptyState
            icon={<BriefsIcon />}
            title="No project briefs found. Create your first project brief to get started."
            description="Once you generate and save a project brief, it will appear here for viewing, editing, and exporting."
            action={
              <Button variant="primary" onClick={onCreateNewBrief}>
                Create New Brief
              </Button>
            }
          />
        )
      ) : (
        <>
          <div className="history-grid">
            {items.map((item) => {
              const isBusy = busyId === item.id;
              return (
                <article key={item.id} className="history-card">
                  <div className="history-card__top">
                    <h2 className="history-card__title">{item.project_title}</h2>
                    <div className="history-card__badges">
                      {item.project_type && (
                        <StatusBadge status="info" label={item.project_type} />
                      )}
                      {item.user_modified && (
                        <StatusBadge status="warning" label="User Modified" />
                      )}
                      <StatusBadge
                        status={
                          item.generation_status === "completed"
                            ? "success"
                            : "neutral"
                        }
                        label={item.generation_status}
                      />
                    </div>
                  </div>

                  <p className="history-card__overview">{item.project_overview}</p>

                  <div className="history-card__dates">
                    <span>Created: {formatDate(item.created_at)}</span>
                    <span>Updated: {formatDate(item.updated_at)}</span>
                  </div>

                  <div className="history-card__actions">
                    <Button
                      variant="primary"
                      onClick={() => handleOpen(item.id, false)}
                      disabled={isBusy}
                    >
                      View
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={() => handleOpen(item.id, true)}
                      disabled={isBusy}
                    >
                      Edit
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={() => handleExportFromHistory(item, "pdf")}
                      disabled={isBusy}
                    >
                      Export PDF
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={() => handleExportFromHistory(item, "docx")}
                      disabled={isBusy}
                    >
                      Export Word
                    </Button>
                    <Button
                      variant="secondary"
                      onClick={() => setDeleteTarget(item)}
                      disabled={isBusy}
                    >
                      Delete
                    </Button>
                  </div>
                </article>
              );
            })}
          </div>

          <div className="history-pagination">
            <span>
              Showing {items.length} of {total} brief{total === 1 ? "" : "s"}
            </span>
            <div className="history-pagination__controls">
              <Button
                variant="secondary"
                disabled={page <= 1}
                onClick={() => setPage((p) => Math.max(1, p - 1))}
              >
                Previous
              </Button>
              <span>
                Page {page} of {totalPages}
              </span>
              <Button
                variant="secondary"
                disabled={page >= totalPages}
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}

      {deleteTarget && (
        <div
          className="delete-dialog-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="delete-dialog-title"
        >
          <div className="delete-dialog">
            <h2 id="delete-dialog-title" className="delete-dialog__title">
              Delete Project Brief
            </h2>
            <p className="delete-dialog__text">
              Are you sure you want to permanently delete{" "}
              <strong>&ldquo;{deleteTarget.project_title}&rdquo;</strong>? This
              action cannot be undone.
            </p>
            <div className="delete-dialog__actions">
              <Button
                variant="secondary"
                onClick={() => setDeleteTarget(null)}
                disabled={isDeleting}
              >
                Cancel
              </Button>
              <Button
                variant="primary"
                onClick={handleConfirmDelete}
                disabled={isDeleting}
              >
                {isDeleting ? "Deleting..." : "Confirm Delete"}
              </Button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
