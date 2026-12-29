import "./FormField.css";

/**
 * Reusable labeled multi-line textarea.
 */
export function TextArea({
  id,
  label,
  hint,
  error,
  rows = 8,
  className = "",
  ...rest
}) {
  return (
    <div className={`field ${className}`.trim()}>
      {label && (
        <label htmlFor={id} className="field__label">
          {label}
        </label>
      )}
      <textarea
        id={id}
        rows={rows}
        className="field__textarea"
        aria-invalid={error ? "true" : undefined}
        {...rest}
      />
      {error ? (
        <span className="field__error">{error}</span>
      ) : (
        hint && <span className="field__hint">{hint}</span>
      )}
    </div>
  );
}
