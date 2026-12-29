import { useState } from "react";
import { MainLayout } from "./layouts/MainLayout";
import { AnalysisResultsPage } from "./pages/AnalysisResultsPage";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { NewAnalysisPage } from "./pages/NewAnalysisPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecentBriefsPage } from "./pages/RecentBriefsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { NAV_ITEMS } from "./utils/constants";

/**
 * Root application component managing page navigation and Module 4 AI analysis flow.
 */
export default function App() {
  const [activePage, setActivePage] = useState("overview");
  const [analysisResult, setAnalysisResult] = useState(null);

  const currentNav =
    NAV_ITEMS.find((item) => item.id === activePage) ||
    (activePage === "analysis-results"
      ? { id: "analysis-results", title: "AI Requirement Analysis" }
      : NAV_ITEMS[0]);

  function handleRequestSubmit(payload) {
    setAnalysisResult(payload);
    setActivePage("analysis-results");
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
            initialData={analysisResult}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "analysis-results":
        return analysisResult ? (
          <AnalysisResultsPage
            analysisData={analysisResult}
            onEditRequest={() => setActivePage("new-analysis")}
          />
        ) : (
          <NewAnalysisPage
            initialData={analysisResult}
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
    activePage === "analysis-results" ? "new-analysis" : activePage;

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
