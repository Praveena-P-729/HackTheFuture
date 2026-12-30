import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { StatusBadge } from "../components/StatusBadge";
import { useHealthCheck } from "../hooks/useHealthCheck";
import { API_BASE_URL } from "../utils/constants";
import "./HomePage.css";

const CORE_CAPABILITIES = [
  "Identify confirmed project requirements from client input",
  "Detect vague or ambiguous statements that need scoping",
  "Highlight missing project information and constraints",
  "Generate targeted clarification questions for clients",
  "Produce an editable, structured project brief",
];

/**
 * Landing page verifying the Module 01 foundation and backend connectivity.
 */
export function HomePage() {
  const { health, loading, error, refresh } = useHealthCheck();

  const badgeStatus = loading ? "warning" : error ? "error" : "success";
  const badgeLabel = loading
    ? "Checking..."
    : error
      ? "Disconnected"
      : "Connected";

  return (
    <div className="home">
      <section className="home__intro">
        <span className="home__eyebrow">Module 01 &middot; Environment Setup</span>
        <h1 className="home__heading">
          Convert Unclear Client Requests into Structured Project Briefs
        </h1>
        <p className="home__subtitle">
          Provides a clean foundation for analyzing client project
          requests, surfacing ambiguities, and preparing actionable project
          specifications.
        </p>
      </section>

      <div className="home__grid">
        <Card
          title="Backend API Health"
          action={<StatusBadge status={badgeStatus} label={badgeLabel} />}
        >
          {error && <div className="health-error">{error}</div>}

          <div className="health-details">
            <div className="health-details__row">
              <span className="health-details__label">Endpoint</span>
              <span className="health-details__value">{API_BASE_URL}/health</span>
            </div>
            <div className="health-details__row">
              <span className="health-details__label">Service</span>
              <span className="health-details__value">
                {health?.service || "—"}
              </span>
            </div>
            <div className="health-details__row">
              <span className="health-details__label">Version</span>
              <span className="health-details__value">
                {health?.version || "—"}
              </span>
            </div>
            <div className="health-details__row">
              <span className="health-details__label">Environment</span>
              <span className="health-details__value">
                {health?.environment || "—"}
              </span>
            </div>
          </div>

          <Button variant="primary" onClick={refresh} disabled={loading}>
            {loading ? "Checking API..." : "Refresh Health Status"}
          </Button>
        </Card>

        <Card title="Planned System Capabilities">
          <ul className="capabilities-list">
            {CORE_CAPABILITIES.map((item) => (
              <li key={item} className="capabilities-list__item">
                <span className="capabilities-list__bullet" aria-hidden="true" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
