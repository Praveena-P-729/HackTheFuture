import { Card } from "../components/Card";
import { InputField } from "../components/InputField";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";
import { APP_NAME } from "../utils/constants";

/**
 * Visual placeholder for Settings navigation.
 */
export function SettingsPage() {
  return (
    <div>
      <PageHeading
        title="Settings"
        description="Configure workspace preferences and default brief formatting options."
        action={<StatusBadge status="neutral" label="Visual Preview" />}
      />

      <Card title="Workspace Defaults">
        <div style={{ display: "grid", gap: "16px", maxWidth: "480px" }}>
          <InputField
            id="workspace-name"
            label="Workspace Name"
            value={APP_NAME}
            disabled
            hint="Workspace customization will be available in a future module."
          />
        </div>
      </Card>
    </div>
  );
}
