import { Button } from "../components/Button";
import { PageHeading } from "../components/PageHeading";
import "./HowItWorksPage.css";

const WORKFLOW_STEPS = [
  {
    number: "1",
    title: "Enter the client request",
    description:
      "Start with the client's original email, chat message, or discovery call notes without needing to pre-format them.",
  },
  {
    number: "2",
    title: "Analyse the requirements",
    description:
      "Break down the request into clear, confirmed requirements and separate concrete deliverables from assumptions.",
  },
  {
    number: "3",
    title: "Identify unclear and missing information",
    description:
      "Highlight ambiguous wording, undefined constraints, and missing project details such as timelines, integrations, or user roles.",
  },
  {
    number: "4",
    title: "Generate clarification questions",
    description:
      "Create targeted, client-ready questions that resolve open gaps quickly before engineering work starts.",
  },
  {
    number: "5",
    title: "Prepare the final project brief",
    description:
      "Review and edit the structured brief so stakeholders and delivery teams share a single, unambiguous scope.",
  },
];

/**
 * Step-by-step guide explaining the requirement clarification workflow.
 */
export function HowItWorksPage({ onStartAnalysis }) {
  return (
    <div className="how-it-works">
      <PageHeading
        title="How It Works"
        description="A five-step process designed to turn ambiguous client requests into clear, actionable project briefs."
        action={
          <Button variant="primary" onClick={onStartAnalysis}>
            Create New Brief
          </Button>
        }
      />

      <ol className="steps-list">
        {WORKFLOW_STEPS.map((step) => (
          <li key={step.number} className="step-item">
            <span className="step-item__number" aria-hidden="true">
              {step.number}
            </span>
            <div>
              <h2 className="step-item__title">{step.title}</h2>
              <p className="step-item__description">{step.description}</p>
            </div>
          </li>
        ))}
      </ol>
    </div>
  );
}
