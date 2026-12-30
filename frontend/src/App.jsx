import { useEffect, useState } from "react";
import { MainLayout } from "./layouts/MainLayout";
import { AnalysisResultsPage } from "./pages/AnalysisResultsPage";
import { ClarificationQuestionsPage } from "./pages/ClarificationQuestionsPage";
import { HowItWorksPage } from "./pages/HowItWorksPage";
import { LoginPage } from "./pages/LoginPage";
import { NewAnalysisPage } from "./pages/NewAnalysisPage";
import { OverviewPage } from "./pages/OverviewPage";
import { ProjectBriefPage } from "./pages/ProjectBriefPage";
import { RecentBriefsPage } from "./pages/RecentBriefsPage";
import { SettingsPage } from "./pages/SettingsPage";
import { TestCasesPage } from "./pages/TestCasesPage";
import {
  clearSession,
  fetchCurrentUser,
  getStoredToken,
  getStoredUser,
  saveSession,
} from "./services/authService";
import { signOutFirebase } from "./services/firebase";
import { NAV_ITEMS } from "./utils/constants";

/**
 * Root application component managing authentication, unified navigation, and
 * preserved workflow state across all workflow stages.
 */
export default function App() {
  const [authUser, setAuthUser] = useState(() =>
    getStoredToken() ? getStoredUser() : null
  );
  const [authChecked, setAuthChecked] = useState(() => !getStoredToken());
  const [activePage, setActivePage] = useState("overview");
  const [analysisResult, setAnalysisResult] = useState(null);
  const [questionsData, setQuestionsData] = useState(null);
  const [selectedQuestionIds, setSelectedQuestionIds] = useState(() => new Set());
  const [projectBrief, setProjectBrief] = useState(null);
  const [savedBriefId, setSavedBriefId] = useState(null);
  const [openedFromHistory, setOpenedFromHistory] = useState(false);
  const [briefInitialEditMode, setBriefInitialEditMode] = useState(false);

  const currentNav =
    NAV_ITEMS.find((item) => item.id === activePage) ||
    (activePage === "analysis-results"
      ? { title: "Analysis Results" }
      : activePage === "clarification-questions"
        ? { title: "Clarification Questions" }
        : activePage === "project-brief"
          ? { title: "Project Brief" }
          : NAV_ITEMS[0]);

  function handleRequestSubmit(resultPayload) {
    setAnalysisResult(resultPayload);
    setQuestionsData(null);
    setSelectedQuestionIds(new Set());
    setProjectBrief(null);
    setSavedBriefId(null);
    setOpenedFromHistory(false);
    setBriefInitialEditMode(false);
    setActivePage("analysis-results");
  }

  function handleQuestionsGenerated(payload) {
    setQuestionsData(payload);
    setSelectedQuestionIds(new Set());
    setActivePage("clarification-questions");
  }

  function handleBriefGenerated(payload) {
    setProjectBrief(payload);
    setSavedBriefId(null);
    setOpenedFromHistory(false);
    setBriefInitialEditMode(false);
    setActivePage("project-brief");
  }

  function handleOpenSavedBrief(savedRecord, editMode = false) {
    const loadedBrief = {
      ...savedRecord.structured_brief,
      userModified: savedRecord.user_modified,
    };
    setProjectBrief(loadedBrief);
    setSavedBriefId(savedRecord.id);
    setOpenedFromHistory(true);
    setBriefInitialEditMode(Boolean(editMode));
    setActivePage("project-brief");
  }

  function renderPage() {
    switch (activePage) {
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
            onViewExistingQuestions={() => setActivePage("clarification-questions")}
            onEditRequest={() => setActivePage("new-analysis")}
            onQuestionsGenerated={handleQuestionsGenerated}
          />
        ) : (
          <NewAnalysisPage
            initialData={null}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "clarification-questions":
        return analysisResult && questionsData ? (
          <ClarificationQuestionsPage
            analysisData={analysisResult}
            questionsData={questionsData}
            selectedQuestionIds={selectedQuestionIds}
            onSelectedQuestionIdsChange={setSelectedQuestionIds}
            hasExistingBrief={Boolean(projectBrief) && !openedFromHistory}
            onViewExistingBrief={() => setActivePage("project-brief")}
            onQuestionsUpdated={setQuestionsData}
            onBackToAnalysis={() => setActivePage("analysis-results")}
            onBriefGenerated={handleBriefGenerated}
          />
        ) : (
          <NewAnalysisPage
            initialData={analysisResult}
            onSubmitRequest={handleRequestSubmit}
          />
        );
      case "project-brief":
        return projectBrief ? (
          <ProjectBriefPage
            key={`${savedBriefId || projectBrief.request_id}-${briefInitialEditMode ? "edit" : "view"}`}
            briefData={projectBrief}
            savedBriefId={savedBriefId}
            initialEditMode={briefInitialEditMode}
            analysisData={openedFromHistory ? null : analysisResult}
            clarificationQuestions={
              projectBrief.sections?.clarification_questions ||
              questionsData?.questions ||
              []
            }
            onSaveBrief={setProjectBrief}
            onBriefPersisted={setSavedBriefId}
            onBackToQuestions={() => setActivePage("clarification-questions")}
            onBackToHistory={
              openedFromHistory
                ? () => setActivePage("recent-briefs")
                : undefined
            }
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
            onOpenBrief={handleOpenSavedBrief}
          />
        );
      case "test-cases":
        return (
          <TestCasesPage
            initialBriefId={savedBriefId || ""}
            onOpenNewBrief={() => setActivePage("new-analysis")}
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

  const sidebarActivePage =
    activePage === "analysis-results" ||
    activePage === "clarification-questions"
      ? "new-analysis"
      : activePage === "project-brief"
        ? openedFromHistory
          ? "recent-briefs"
          : "new-analysis"
        : activePage;

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      setAuthChecked(true);
      return;
    }
    let active = true;
    fetchCurrentUser()
      .then((res) => {
        if (!active) return;
        setAuthUser(res.data);
      })
      .catch(() => {
        if (!active) return;
        clearSession();
        setAuthUser(null);
      })
      .finally(() => {
        if (active) setAuthChecked(true);
      });
    return () => {
      active = false;
    };
  }, []);

  function handleAuthenticated(accessToken, user) {
    saveSession(accessToken, user);
    setAuthUser(user);
    setAuthChecked(true);
  }

  function handleLogout() {
    clearSession();
    signOutFirebase();
    setAuthUser(null);
    setActivePage("overview");
  }

  if (!authChecked) {
    return null;
  }

  if (!authUser) {
    return <LoginPage onAuthenticated={handleAuthenticated} />;
  }

  return (
    <MainLayout
      activePage={sidebarActivePage}
      pageTitle={currentNav.title}
      onNavigate={setActivePage}
      user={authUser}
      onLogout={handleLogout}
    >
      {renderPage()}
    </MainLayout>
  );
}
