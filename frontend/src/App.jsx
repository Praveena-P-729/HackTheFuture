import { useState } from "react";
import { MainLayout } from "./layouts/MainLayout";
import { AnalysisHandoffPage } from "./pages/AnalysisHandoffPage";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { NewAnalysisPage } from "./pages/NewAnalysisPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecentBriefsPage } from "./pages/RecentBriefsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { NAV_ITEMS } from "./utils/constants";

/**
 * Root application component managing page navigation and Module 3 request intake handoff.
 */
export default function App() {
  const [activePage, setActivePage] = useState("overview");
  const [requestData, setRequestData] = useState(null);

  const currentNav =
    NAV_ITEMS.find((item) => item.id === activePage) ||
    (activePage === "analysis-handoff"
      ? { id: "analysis-handoff", title: "Project Request Received" }
      : NAV_ITEMS[0]);

  function handleRequestSubmit(payload) {
    setRequestData(payload);
    setActivePage("analysis-handoff");
  }

  function renderPage() {
    switch (activePage) {
      case "overview":
        return (
          <OverviewPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
            onOpenHowItWorks={() => setActivePage("how-it-works")}
          />
        );
      case "new-analysis":
        return (
          <NewAnalysisPage
            initialData={requestData}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "analysis-handoff":
        return requestData ? (
          <AnalysisHandoffPage
            requestData={requestData}
            onEditRequest={() => setActivePage("new-analysis")}
          />
        ) : (
          <NewAnalysisPage
            initialData={requestData}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "recent-briefs":
        return (
          <RecentBriefsPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
          />
        );
      case "how-it-works":
        return (
          <HowItWorksPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
          />
        );
      case "settings":
        return <SettingsPage />;
      default:
        return (
          <OverviewPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
            onOpenHowItWorks={() => setActivePage("how-it-works")}
          />
        );
    }
  }

  const sidebarActivePage =
    activePage === "analysis-handoff" ? "new-analysis" : activePage;

  return (
    <MainLayout
      activePage={sidebarActivePage}
      pageTitle={currentNav.title}
      onNavigate={setActivePage}
    >
      {renderPage()}
    </MainLayout>
  );
}
