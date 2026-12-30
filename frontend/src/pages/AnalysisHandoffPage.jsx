import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import "./AnalysisHandoffPage.css";

/**
 * Success state displaying the backend-confirmed request ID, status,
 * and preserved original request ready for Module 05.
 */
export function AnalysisHandoffPage({ requestData, onEditRequest }) {
  return (
    <div className="handoff">
      <PageHeading
        title="Project Request Received"
        description={
          requestData.message ||
          "Your original client project request has been validated by the backend and is ready for requirement analysis."
        }
        action={<StatusBadge status="success" label={requestData.status || "received"} />}
      />

      <Card
        title={requestData.projectTitle || "Submitted Project Request"}
        action={<StatusBadge status="info" label="Validated" />}
      >
        <div className="handoff__request-box">{requestData.originalRequest}</div>

        <div className="handoff__meta">
          <span>
            <strong>Request ID:</strong> {requestData.requestId}
          </span>
          <span>
            <strong>Status:</strong> {requestData.status}
          </span>
          <span>
            <strong>Characters:</strong> {requestData.characterCount.toLocaleString()}
          </span>
        </div>

        <div className="handoff__actions">
          <Button variant="secondary" onClick={onEditRequest}>
            Edit &amp; Resubmit Request
          </Button>
        </div>
      </Card>
    </div>
  );
}
