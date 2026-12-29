import "./PageHeading.css";

/**
 * Consistent page heading with optional description and action slot.
 */
export function PageHeading({ title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        <h1 className="page-heading__title">{title}</h1>
        {description && (
          <p className="page-heading__description">{description}</p>
        )}
      </div>
      {action && <div className="page-heading__action">{action}</div>}
    </div>
  );
}
