import { Button } from "../components/Button";
import { FeatureCard } from "../components/FeatureCard";
import {
  AlertTriangleIcon,
  CheckCircleIcon,
  MessageQuestionIcon,
  SearchIcon,
} from "../components/Icons";
import { ProcessCard } from "../components/ProcessCard";
import { StatusBadge } from "../components/StatusBadge";
import "./OverviewPage.css";

const PROCESS_STEPS = [
  {
    step: "01",
    title: "Analyse",
    description: "Understand the client's original request.",
  },
  {
    step: "02",
    title: "Clarify",
    description: "Identify confirmed, unclear and missing details.",
  },
  {
    step: "03",
    title: "Prepare",
    description: "Generate an organised project brief.",
  },
];

const CAPABILITIES = [
  {
    icon: <CheckCircleIcon />,
    title: "Requirement Identification",
    description:
      "Extract explicit goals, deliverables, and confirmed scope items from unstructured client notes.",
  },
  {
    icon: <AlertTriangleIcon />,
    title: "Ambiguity Detection",
    description:
      "Flag vague phrases, subjective expectations, and unquantified requirements early.",
  },
  {
    icon: <SearchIcon />,
    title: "Missing Information Detection",
    description:
      "Spot omitted constraints such as target users, timelines, integrations, and success criteria.",
  },
  {
    icon: <MessageQuestionIcon />,
    title: "Client Question Generation",
    description:
      "Produce concise, structured follow-up questions to resolve open scope gaps with clients.",
  },
];

/**
 * Landing dashboard overview page.
 */
export function OverviewPage({ onCreateNewBrief, onViewHowItWorks }) {
  return (
    <div className="overview">
      <section className="overview-hero">
        <StatusBadge status="info" label="Requirement Clarification Workspace" />
        <h1 className="overview-hero__title">
          Turn Unclear Requests Into Clear Project Briefs
        </h1>
        <p className="overview-hero__description">
          Understand client expectations, identify missing details, and prepare
          better project requirements before development begins.
        </p>
        <div className="overview-hero__actions">
          <Button variant="primary" onClick={onCreateNewBrief}>
            Create New Brief
          </Button>
          <Button variant="secondary" onClick={onViewHowItWorks}>
            How It Works
          </Button>
        </div>
      </section>

      <section aria-labelledby="how-it-works">
        <div className="overview-section__header">
          <h2 id="how-it-works" className="overview-section__title">
            How It Works
          </h2>
          <p className="overview-section__subtitle">
            A structured three-stage workflow from raw client request to
            confirmed project brief.
          </p>
        </div>

        <div className="overview-grid--3">
          {PROCESS_STEPS.map((item) => (
            <ProcessCard
              key={item.step}
              step={item.step}
              title={item.title}
              description={item.description}
            />
          ))}
        </div>
      </section>

      <section aria-labelledby="key-capabilities">
        <div className="overview-section__header">
          <h2 id="key-capabilities" className="overview-section__title">
            Key Capabilities
          </h2>
          <p className="overview-section__subtitle">
            Designed to reduce back-and-forth and eliminate costly scope
            surprises.
          </p>
        </div>

        <div className="overview-grid--4">
          {CAPABILITIES.map((cap) => (
            <FeatureCard
              key={cap.title}
              icon={cap.icon}
              title={cap.title}
              description={cap.description}
            />
          ))}
        </div>
      </section>
    </div>
  );
}
