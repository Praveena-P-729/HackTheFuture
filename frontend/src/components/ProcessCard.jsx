import "./ProcessCard.css";

/**
 * Numbered workflow step card.
 */
export function ProcessCard({ step, title, description }) {
  return (
    <article className="process-card">
      <span className="process-card__step">{step}</span>
      <h3 className="process-card__title">{title}</h3>
      <p className="process-card__description">{description}</p>
    </article>
  );
}
