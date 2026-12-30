# AI-Powered Project Requirement Clarification System

**HACKTHE FUTURE Hackathon Project (Modules 1–12 + Phase 13 QA Complete)**

This is a full-stack web application that converts unclear, unstructured client project requests into clear, evidence-backed, editable, and exportable project briefs.

---

## 1. Problem Statement

Freelancers, developers, and small software teams frequently receive vague or incomplete client requests (e.g., *"I need a modern website fast"*). Unclear expectations, missing constraints, and undocumented assumptions cause scope creep, delayed schedules, and costly rework.

## 2. Proposed Solution

The platform guides teams through a structured requirement-clarification workflow:

1. Capture and validate the original client request without losing wording.
2. Run AI-powered requirement extraction with **evidence verification** (confirmed items must quote exact text from the original request).
3. Surface vague statements and missing project details.
4. Generate prioritised, jargon-free clarification questions for the client.
5. Produce a structured, editable project brief preserving client facts, AI suggestions, and user edits separately.
6. Export the latest saved brief as a selectable-text **PDF** or editable **Word (`.docx`)** document.
7. Store, search, filter, sort, update, and manage saved briefs in SQLite.

## 3. Main Features

- **Project Request Intake**: Validation, live character counter (`5,000`-char limit), sample request loader, clear/reset.
- **Evidence-Based AI Analysis**: Extracts requirements across 12 categories (`confirmed`, `unclear`, `missing`), flags vague statements, and identifies missing details (`to_be_confirmed`). Programmatic post-AI check downgrades unsupported `confirmed` claims to `unclear`.
- **Client Clarification Questions**: Prioritised (`high`, `medium`, `low`), deduplicated questions (`Q001`–`Q015`) with priority filtering, selection, **inline editing & removal**, clipboard copy, and regeneration.
- **Explicit Rule-Based Fallback Mode**: When `AI_API_KEY` is not configured, default AI endpoints honestly return HTTP `503`, while users can explicitly opt into `?mode=rule_based` (via the **Rule-Based Demo** button) to run the full evidence-verified workflow including contradiction detection without fabricating facts.
- **Editable Structured Project Brief**: 13 organized sections with provenance badges (`Client Provided`, `AI Suggested`, `User Edited`), inline edit/add/remove, overwrite confirmation on regenerate, and one-click **Copy Brief**.
- **Confirmed-Only Deliverables Checklist**: Interactive, deduplicated checklist derived strictly from `confirmed` deliverables (with supporting verbatim evidence) and one-click **Copy Checklist**. Unconfirmed/unclear items are listed separately as pending clarification.
- **PDF & Word Export**: In-memory generation via ReportLab (`.pdf`) and `python-docx` (`.docx`) with sanitized filenames, wrapped tables, headers/footers, and page numbers.
- **Brief History & Management**: SQLite-backed CRUD with duplicate prevention on `request_id`, case-insensitive search, status/date filters, sorting, pagination, and delete confirmation.
- **Live Backend Diagnostics & Security Hardening**: Settings page displays live backend API status and `ai_configured` state via `/api/v1/health` (without exposing secrets); prompt-injection delimiters (`<client_request>`) across AI prompts; Gemini API key sent via `x-goog-api-key` header; strict CORS, sliding-window API rate limiting (`120 req/min/IP`), and baseline HTTP security headers.

## 4. Technology Stack

- **Frontend**: React 19, JavaScript, Vite 6, CSS (custom design tokens)
- **Backend**: Python 3.11+, FastAPI, Uvicorn, Pydantic v2, `pydantic-settings`, `httpx`
- **AI Integration**: OpenAI-compatible Chat Completions JSON API or Google Gemini REST API
- **Document Export**: ReportLab (PDF), `python-docx` (Word)
- **Database**: Built-in SQLite (`sqlite3`) with automatic schema creation & indexes
- **Testing**: `pytest`, FastAPI `TestClient`

## 5. Project Folder Structure

```text
HackTheFuture/
├── backend/
│   ├── app/
│   │   ├── ai/               # analyzer.py, question_generator.py, brief_generator.py
│   │   ├── api/              # router.py, health.py, requests.py, briefs.py
│   │   ├── schemas/          # health.py, request.py, analysis.py, questions.py, brief.py, brief_history.py
│   │   ├── services/         # health_service.py, request_service.py, analysis_service.py, question_service.py, brief_service.py, export_service.py, brief_repository.py
│   │   ├── utils/            # filename.py
│   │   ├── config.py         # Pydantic Settings
│   │   ├── db.py             # SQLite initialization & connection
│   │   └── main.py           # FastAPI entry point, CORS, lifespan
│   ├── tests/                # Unit, integration, export, history, and E2E tests
│   ├── .env.example
│   ├── render.yaml           # Render deployment blueprint
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI components
│   │   ├── hooks/            # useHealthCheck.js
│   │   ├── layouts/          # MainLayout.jsx
│   │   ├── pages/            # OverviewPage, NewAnalysisPage, AnalysisResultsPage, ClarificationQuestionsPage, ProjectBriefPage, RecentBriefsPage, HowItWorksPage, SettingsPage
│   │   ├── services/         # apiClient.js, healthService.js, requestService.js, briefHistoryService.js
│   │   ├── styles/           # variables.css, global.css
│   │   └── utils/            # constants.js
│   ├── .env.example
│   ├── index.html
│   ├── package.json
│   ├── vercel.json           # Vercel SPA rewrite configuration
│   └── vite.config.js
└── README.md
```

## 6. Setup & Installation

### Backend Setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

### Frontend Setup

```powershell
cd frontend
npm install
copy .env.example .env
```

## 7. Environment Variable Configuration

### Backend (`backend/.env`)

| Variable | Description | Example |
| --- | --- | --- |
| `ENVIRONMENT` | Runtime environment | `development` / `production` |
| `CORS_ORIGINS` | Comma-separated allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |
| `AI_PROVIDER` | `openai` (OpenAI-compatible) or `gemini` | `openai` |
| `AI_API_KEY` | Secret API key for the LLM provider (backend only) | `<your-api-key>` |
| `AI_MODEL` | Model name | `gpt-4o-mini` / `gemini-2.0-flash` |
| `AI_BASE_URL` | Base URL for OpenAI-compatible APIs | `https://api.openai.com/v1` |
| `AI_TIMEOUT_SECONDS` | Request timeout in seconds | `30` |
| `DATABASE_PATH` | SQLite file path relative to `backend/` | `data/app.db` |

### Frontend (`frontend/.env`)

| Variable | Description | Example |
| --- | --- | --- |
| `VITE_APP_NAME` | Application display name | `Requirement Clarity` |
| `VITE_API_BASE_URL` | Backend base URL (no trailing slash) | `http://127.0.0.1:8000` |

## 8. Database Setup

No external database server is required. On backend startup, FastAPI's `lifespan` hook runs `init_db()` automatically, creating the `project_briefs` table and indexes in `backend/data/app.db`.

## 9. Running Locally

**Terminal 1 — Backend:**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 — Frontend:**
```powershell
cd frontend
npm run dev
```

- Frontend: `http://127.0.0.1:5173`
- Backend Health Check: `http://127.0.0.1:8000/api/v1/health`
- Swagger API Docs: `http://127.0.0.1:8000/docs`

## 10. API Endpoints Overview

- `GET /api/v1/health` — Service health status
- `POST /api/requests/analyze` — Validate and receive project request
- `POST /api/requests/analyze-ai` — Evidence-based AI requirement analysis
- `POST /api/requests/{request_id}/generate-questions` — Generate clarification questions
- `POST /api/requests/{request_id}/generate-brief` — Generate structured project brief
- `POST /api/requests/{request_id}/export/pdf` — Download PDF brief
- `POST /api/requests/{request_id}/export/docx` — Download Word (`.docx`) brief
- `GET /api/briefs` — List saved briefs (search, filter, sort, paginate)
- `GET /api/briefs/{brief_id}` — Retrieve single saved brief
- `POST /api/briefs` — Save brief (upserts by `request_id` to prevent duplicates)
- `PUT /api/briefs/{brief_id}` — Update saved brief
- `DELETE /api/briefs/{brief_id}` — Delete saved brief

## 11. Testing

```powershell
cd backend
.\.venv\Scripts\pytest.exe -v
```

```powershell
cd frontend
npm run build
```

## 12. Deployment

- **Frontend (Vercel)**: Deploy `frontend/` with `vercel.json` included. Set `VITE_API_BASE_URL` to your deployed backend URL.
- **Backend (Render)**: Deploy using `backend/render.yaml`. Set `CORS_ORIGINS` (your Vercel URL) and `AI_API_KEY` in the Render dashboard.
- **Database**: Uses SQLite at `DATABASE_PATH`. On ephemeral hosting tiers, attach a persistent disk for `backend/data/`.

## 13. Project Demonstration Sequence

1. Start the backend (`uvicorn`) and frontend (`npm run dev`).
2. Open `http://127.0.0.1:5173` to show the **Overview** page and clean design system.
3. Click **Create New Brief** → click **Try an Example** on **Let's Understand Your Project** to load a realistic vague client request.
4. Click **Analyze My Request** (requires valid `AI_API_KEY` in `backend/.env`).
5. Review **Confirmed** requirements (with verbatim evidence), **Unclear** statements, and **Missing Information** (`To be confirmed`).
6. Click **Generate Clarification Questions**, filter by priority, select relevant questions, and demonstrate **Copy Selected**.
7. Click **Generate Project Brief** (passing selected questions), click **Edit Brief**, modify a title/item, and click **Save Changes** to persist to SQLite.
8. Download both **PDF** and **Word (`.docx`)** files from **Export Your Project Brief** and verify the edited content.
9. Navigate to **Recent Briefs**, search/filter/sort saved records, open a saved brief in view/edit mode, and demonstrate delete confirmation.

## 14. Known Limitations

- Authentication is not implemented; all saved briefs are shared within the workspace database.
- Live AI endpoints require a valid `AI_API_KEY` in `backend/.env` (when unset, endpoints return HTTP `503` with a clear configuration message instead of fabricating output).
- Automated headless browser UI tests (e.g., Playwright) are not configured in this repository.

## 15. Future Improvement Roadmap

- User authentication and per-user isolated brief workspaces.
- Client response loop: paste client answers to clarification questions to auto-update `unclear`/`to_be_confirmed` items into `confirmed` with evidence.
- Automated Playwright end-to-end UI tests running in CI.
- Optional PostgreSQL adapter for multi-instance production deployments.
