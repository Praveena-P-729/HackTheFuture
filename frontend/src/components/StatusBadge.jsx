import "./StatusBadge.css";

/**
 * Reusable status indicator pill.
 */
export function StatusBadge({ status = "warning", label }) {
  return (
    <span className={`badge badge--${status}`}>
      <span className="badge__dot" aria-hidden="true" />
      <span>{label}</span>
    </span>
  );
}
