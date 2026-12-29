import { useState } from "react";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { InputField } from "../components/InputField";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { TextArea } from "../components/TextArea";
import "./NewAnalysisPage.css";

const EXAMPLE_REQUEST =
  "We need a modern web portal for our clinic where patients can book appointments online and doctors can view their daily schedule. It should be fast, easy to use on mobile, and send reminders. We want to launch sometime next month.";

/**
 * Foundation layout for Module 03: New Project Analysis.
 */
export function NewAnalysisPage() {
  const [projectTitle, setProjectTitle] = useState("");
  const [requestText, setRequestText] = useState("");

  function handleUseExample() {
    setProjectTitle("Clinic Appointment & Schedule Portal");
    setRequestText(EXAMPLE_REQUEST);
  }

  return (
    <div className="new-analysis">
      <PageHeading
        title="New Project Analysis"
        description="Paste an unstructured client email, meeting note, or project request below to prepare it for requirement clarification."
        action={<StatusBadge status="warning" label="UI Foundation Ready" />}
      />

      <div className="new-analysis__layout">
        <Card title="Client Project Request">
          <form
            className="new-analysis__form"
            onSubmit={(e) => e.preventDefault()}
          >
            <InputField
              id="project-title"
              label="Project Name (Optional)"
              placeholder="e.g., Customer Onboarding Portal"
              value={projectTitle}
              onChange={(e) => setProjectTitle(e.target.value)}
            />

            <TextArea
              id="client-request"
              label="Client Request Details"
              placeholder="Paste the client's raw request, goals, constraints, or meeting notes here..."
              rows={9}
              value={requestText}
              onChange={(e) => setRequestText(e.target.value)}
              hint="Include as much original wording as possible so ambiguities and missing details can be surfaced accurately."
            />

            <div className="new-analysis__actions">
              <Button variant="primary" type="button" disabled>
                Analyse Request
              </Button>
              <span className="new-analysis__note">
                Request processing will be enabled in Module 03.
              </span>
            </div>
          </form>
        </Card>

        <Card
          title="Example Request"
          action={
            <Button variant="secondary" onClick={handleUseExample}>
              Load Example
            </Button>
          }
        >
          <div className="example-box">{EXAMPLE_REQUEST}</div>
          <ul className="example-tips">
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Contains confirmed features like appointment booking.</span>
            </li>
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Uses vague terms like &ldquo;modern&rdquo; and &ldquo;fast&rdquo;.</span>
            </li>
            <li>
              <span className="example-tips__dot" aria-hidden="true" />
              <span>Omits reminder channels, user roles, and exact launch date.</span>
            </li>
          </ul>
        </Card>
      </div>
    </div>
  );
}
