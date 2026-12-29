import { useState } from "react";
import { MainLayout } from "./layouts/MainLayout";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { NewAnalysisPage } from "./pages/NewAnalysisPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecentBriefsPage } from "./pages/RecentBriefsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { NAV_ITEMS } from "./utils/constants";

/**
 * Root application component managing page navigation within the shell.
 */
export default function App() {
  const [activePage, setActivePage] = useState("overview");

  const currentNav =
    NAV_ITEMS.find((item) => item.id === activePage) || NAV_ITEMS[0];

  function renderPage() {
    switch (activePage) {
      case "new-analysis":
        return <NewAnalysisPage />;
      case "recent-briefs":
        return (
          <RecentBriefsPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
          />
        );
      case "how-it-works":
        return (
          <HowItWorksPage
            onStartAnalysis={() => setActivePage("new-analysis")}
          />
        );
      case "settings":
        return <SettingsPage />;
      case "overview":
      default:
        return (
          <OverviewPage
            onCreateNewBrief={() => setActivePage("new-analysis")}
            onViewHowItWorks={() => setActivePage("how-it-works")}
          />
        );
    }
  }

  return (
    <MainLayout
      activePage={activePage}
      pageTitle={currentNav.title}
      onNavigate={setActivePage}
    >
      {renderPage()}
    </MainLayout>
  );
}
