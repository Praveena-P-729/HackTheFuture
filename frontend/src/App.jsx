import { useState } from "react";
import { MainLayout } from "./layouts/MainLayout";
import { AnalysisResultsPage } from "./pages/AnalysisResultsPage";
import { ClarificationQuestionsPage } from "./pages/ClarificationQuestionsPage";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { NewAnalysisPage } from "./pages/NewAnalysisPage";
import { OverviewPage } from "./pages/OverviewPage";
import { RecentBriefsPage } from "./pages/RecentBriefsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { NAV_ITEMS } from "./utils/constants";

/**
 * Root application component managing page navigation and Modules 1–5 workflow.
 */
export default function App() {
  const [activePage, setActivePage] = useState("overview");
  const [analysisResult, setAnalysisResult] = useState(null);
  const [questionsData, setQuestionsData] = useState(null);

  const currentNav =
    NAV_ITEMS.find((item) => item.id === activePage) ||
    (activePage === "analysis-results"
      ? { id: "analysis-results", title: "AI Requirement Analysis" }
      : activePage === "clarification-questions"
        ? { id: "clarification-questions", title: "Clarification Questions" }
        : NAV_ITEMS[0]);

  function handleRequestSubmit(payload) {
    setAnalysisResult(payload);
    setQuestionsData(null);
    setActivePage("analysis-results");
  }

  function handleQuestionsGenerated(payload) {
    setQuestionsData(payload);
    setActivePage("clarification-questions");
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
            hasExistingQuestions={Boolean(questionsData)}
            onViewExistingQuestions={() =>
              setActivePage("clarification-questions")
            }
            onEditRequest={() => setActivePage("new-analysis")}
            onQuestionsGenerated={handleQuestionsGenerated}
          />
        ) : (
          <NewAnalysisPage
            initialData={analysisResult}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "clarification-questions":
        return analysisResult && questionsData ? (
          <ClarificationQuestionsPage
            analysisData={analysisResult}
            questionsData={questionsData}
            onUpdateQuestionsData={setQuestionsData}
            onBackToAnalysis={() => setActivePage("analysis-results")}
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
    activePage === "analysis-results" ||
    activePage === "clarification-questions"
      ? "new-analysis"
      : activePage;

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
