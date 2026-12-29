export const APP_NAME = import.meta.env.VITE_APP_NAME || "BriefReady";
export const APP_TAGLINE = "AI-Powered Project Requirement Clarification System";
export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

export const NAV_ITEMS = [
  {
    id: "overview",
    label: "Overview",
    title: "Overview",
    subtitle: "Workspace summary and requirement clarification workflow",
  },
  {
    id: "new-analysis",
    label: "New Analysis",
    title: "New Project Analysis",
    subtitle: "Submit a client request to identify requirements and gaps",
  },
  {
    id: "recent-briefs",
    label: "Recent Briefs",
    title: "Recent Briefs",
    subtitle: "Saved and generated project briefs",
  },
  {
    id: "how-it-works",
    label: "How It Works",
    title: "How It Works",
    subtitle: "Step-by-step guide to turning vague requests into clear briefs",
  },
  {
    id: "settings",
    label: "Settings",
    title: "Settings",
    subtitle: "Workspace preferences and brief defaults",
  },
];
