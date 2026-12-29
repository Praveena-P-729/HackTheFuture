import "./FormField.css";

/**
 * Reusable labeled single-line text input.
 */
export function InputField({
  id,
  label,
  hint,
  error,
  type = "text",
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
      <input
        id={id}
        type={type}
        className="field__input"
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
