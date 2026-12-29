# BriefReady – AI-Powered Project Requirement Clarification System

**HACKTHE FUTURE Hackathon Project (Module 01: Project Setup & Architecture)**

BriefReady converts unclear client project requests into clear, structured, and editable project briefs by identifying confirmed requirements, detecting vague statements, highlighting missing information, and generating clarification questions.

---

## Project Structure

```text
HackTheFuture/
├── backend/
│   ├── app/
│   │   ├── ai/               # AI analysis modules (upcoming modules)
│   │   ├── api/              # FastAPI route handlers
│   │   ├── schemas/          # Pydantic request/response schemas
│   │   ├── services/         # Business logic layer
│   │   ├── utils/            # Shared utilities
│   │   ├── config.py         # Environment settings (Pydantic Settings)
│   │   └── main.py           # FastAPI entry point & CORS setup
│   ├── tests/                # Pytest test suite
│   ├── .env.example          # Backend environment template
│   └── requirements.txt      # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── assets/           # Static assets
│   │   ├── components/       # Reusable UI components
│   │   ├── hooks/            # Custom React hooks
│   │   ├── layouts/          # Page layout wrappers
│   │   ├── pages/            # Route/page components
│   │   ├── services/         # API client & service modules
│   │   ├── styles/           # CSS variables and global styles
│   │   ├── utils/            # Frontend constants and helpers
│   │   ├── App.jsx           # Root React component
│   │   └── main.jsx          # Vite entry point
│   ├── .env.example          # Frontend environment template
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

---

## Prerequisites

- **Node.js** (v18+ recommended) and **npm**
- **Python** (3.11+ recommended) and **pip**

---

## Installation & Setup

### 1. Backend Setup (FastAPI)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

### 2. Frontend Setup (React + Vite)

```powershell
cd frontend
npm install
copy .env.example .env
```

---

## Running the Application

Start both servers in separate terminals.

### Start the Backend

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

- API Root: `http://127.0.0.1:8000/`
- Health Check: `http://127.0.0.1:8000/api/v1/health`
- Interactive Docs (Swagger): `http://127.0.0.1:8000/docs`

### Start the Frontend

```powershell
cd frontend
npm run dev
```

- Web Application: `http://127.0.0.1:5173`

---

## Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest
```
