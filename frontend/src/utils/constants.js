export const APP_NAME = import.meta.env.VITE_APP_NAME || "Requirement Clarity";
export const APP_TAGLINE = "AI-Powered Project Requirement Clarification System";
export const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

export const MAX_REQUEST_LENGTH = 5000;

export const SAMPLE_CLIENT_REQUEST =
  "We need a modern web portal for our clinic where patients can book appointments online and doctors can view their daily schedule. It should be fast, easy to use on mobile, and send reminders. We want to launch sometime next month.";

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
    id: "test-cases",
    label: "Test Cases",
    title: "Test Cases",
    subtitle: "Requirement-to-test case generation, traceability & coverage",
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
