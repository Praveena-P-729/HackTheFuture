import "./FeatureCard.css";

/**
 * Compact feature card displaying an icon, title, and concise description.
 */
export function FeatureCard({ icon, title, description }) {
  return (
    <article className="feature-card">
      {icon && <div className="feature-card__icon">{icon}</div>}
      <h3 className="feature-card__title">{title}</h3>
      <p className="feature-card__description">{description}</p>
    </article>
  );
}
