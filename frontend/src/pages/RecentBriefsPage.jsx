import { Button } from "../components/Button";
import { EmptyState } from "../components/EmptyState";
import { BriefsIcon } from "../components/Icons";
import { PageHeading } from "../components/PageHeading";
import { StatusBadge } from "../components/StatusBadge";

/**
 * Visual placeholder for Recent Briefs navigation.
 */
export function RecentBriefsPage({ onCreateNewBrief }) {
  return (
    <div>
      <PageHeading
        title="Recent Briefs"
        description="Access previously analysed client requests and editable project briefs."
        action={<StatusBadge status="neutral" label="Visual Preview" />}
      />

      <EmptyState
        icon={<BriefsIcon />}
        title="No project briefs yet"
        description="Generated and saved project briefs will appear here once requirement analysis is enabled in upcoming modules."
        action={
          <Button variant="primary" onClick={onCreateNewBrief}>
            Go to New Analysis
          </Button>
        }
      />
    </div>
  );
}
