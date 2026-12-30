import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { InputField } from "../components/InputField";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { useHealthCheck } from "../hooks/useHealthCheck";
import { API_BASE_URL, APP_NAME } from "../utils/constants";

/**
 * Workspace settings and live backend connectivity diagnostics.
 */
export function SettingsPage() {
  const { health, loading, error, refresh } = useHealthCheck();

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: "24px" }}>
      <PageHeading
        title="Settings"
        description="Configure workspace preferences and verify backend API connectivity."
        action={
          <StatusBadge
            status={loading ? "warning" : error ? "error" : "success"}
            label={
              loading
                ? "Checking API..."
                : error
                  ? "API Unreachable"
                  : "API Connected"
            }
          />
        }
      />

      <Card
        title="Backend Service Status"
        action={
          <Button variant="secondary" onClick={refresh} disabled={loading}>
            {loading ? "Checking..." : "Refresh Status"}
          </Button>
        }
      >
        <div style={{ display: "grid", gap: "12px", maxWidth: "560px" }}>
          <InputField
            id="api-base-url"
            label="Configured API Base URL"
            value={API_BASE_URL}
            disabled
          />
          {error ? (
            <p
              role="alert"
              style={{
                color: "var(--color-error)",
                fontSize: "var(--text-sm)",
                margin: 0,
              }}
            >
              {error}
            </p>
          ) : health ? (
            <div
              style={{
                display: "flex",
                flexWrap: "wrap",
                gap: "8px",
                alignItems: "center",
              }}
            >
              <StatusBadge status="success" label={`Status: ${health.status}`} />
              <StatusBadge status="info" label={`Version: ${health.version}`} />
              <StatusBadge
                status="neutral"
                label={`Environment: ${health.environment}`}
              />
              <StatusBadge
                status={health.ai_configured ? "success" : "warning"}
                label={
                  health.ai_configured
                    ? "AI Provider: Configured"
                    : "AI Provider: Not Configured (Rule-Based Mode Available)"
                }
              />
            </div>
          ) : null}
        </div>
      </Card>

      <Card title="Workspace Defaults">
        <div style={{ display: "grid", gap: "16px", maxWidth: "480px" }}>
          <InputField
            id="workspace-name"
            label="Workspace Name"
            value={APP_NAME}
            disabled
            hint="Workspace customization will be available in a future update."
          />
        </div>
      </Card>
    </div>
  );
}
