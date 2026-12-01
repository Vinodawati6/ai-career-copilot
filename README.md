# AI Career Copilot — Personal AI-Powered Career Intelligence Platform

A full-stack, production-quality AI Career Intelligence SaaS built with **React + TypeScript + Tailwind CSS + Framer Motion + Recharts** and **Python + FastAPI + SQLAlchemy + Alembic + Scikit-learn / SentenceTransformers + Gemini / OpenAI-Compatible LLMs**.

---

## Core Capabilities

1. **AI Resume Analyzer (`PDF` / `DOCX` / Text)**
   - Extracts contact info, summary, education, technical skills, experience, projects, and certifications.
   - Calculates an **estimated ATS compatibility score** (explicitly labeled as an estimate, not a vendor ATS score) plus section-wise scores, missing keywords, rewritten summary, and fact-grounded bullet suggestions.
2. **AI Job Description Matcher & Intelligent Job Discovery**
   - Compares resumes against pasted job descriptions using **semantic similarity** (`SentenceTransformers` when cached, with `scikit-learn` TF-IDF cosine similarity fallback) and keyword/skill analysis.
   - Ranks job opportunities from the benchmark dataset (explicitly labeled as sample data; live postings are never fabricated) or optional external job feed.
3. **AI Career Mentor (Streaming SSE Chatbot)**
   - Context-aware career guidance grounded strictly in your verified profile, resume, skills, roadmap, and applications.
   - Multi-conversation history, clickable suggested questions, and real-time Server-Sent Events (SSE) streaming.
4. **AI Skill Gap Analyzer & 30-Day Learning Roadmap**
   - Identifies existing vs missing vs high-priority skills for your target role.
   - Generates a 4-week, 30-day interactive study checklist with practice assignments, project recommendations, and weekly completion charts.
5. **AI Resume & Cover Letter Builder**
   - 3 ATS-friendly templates (`Modern ATS`, `Executive Classic`, `Technical Minimal`) with live paper preview.
   - Fact-preserving AI tailoring (never invents experience or credentials) and real **PDF** & **DOCX** export.
6. **AI Mock Interview Studio**
   - 7 interview tracks (`Technical`, `HR`, `Behavioral`, `SQL`, `Python`, `Data Analytics`, `Machine Learning`) with 3 difficulty levels.
   - Text + Web Speech API voice input, 5-dimension evaluation (`Technical Accuracy`, `Communication`, `Relevance`, `Confidence`, `Completeness`), improved model answers, and full performance reports.
7. **Application Tracker & Career Intelligence Dashboard**
   - Full pipeline tracking (`Wishlist`, `Applied`, `Assessment`, `Interview`, `Offer`, `Rejected`), conversion rates, weekly trends, and real calculated Career Readiness Index.

---

## Architecture

```text
ai-career-copilot/
├── backend/
│   ├── alembic/                 # Database migrations
│   ├── app/
│   │   ├── ai/                  # LLMProviderManager (Gemini/OpenAI/Demo), Embeddings, Prompt Templates
│   │   ├── api/                 # FastAPI REST & SSE routers
│   │   ├── core/                # Config, JWT + bcrypt security, RBAC, sliding-window rate limiter
│   │   ├── database/            # SQLAlchemy engine, session, schema init & sample demo seeder
│   │   ├── models/              # Normalized ORM models (16 tables)
│   │   ├── schemas/             # Pydantic v2 validation schemas
│   │   ├── services/            # Resume parser/analyzer, job matcher, mentor, skill gap, interview, PDF/DOCX builder
│   │   └── main.py              # FastAPI app entrypoint
│   ├── tests/                   # Pytest unit & integration tests
│   ├── Dockerfile
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── components/          # AppShell sidebar, GlassCard, ScoreRing, Skeletons, EmptyState
│   │   ├── context/             # AuthContext, ToastContext
│   │   ├── lib/                 # Axios JWT client & file download helpers
│   │   ├── pages/               # Landing, Auth, Dashboard, ResumeAnalyzer, JobMatcher, Chat, SkillGap, Builder, Interview, Applications, Settings
│   │   └── __tests__/           # Vitest + React Testing Library tests
│   ├── Dockerfile
│   └── package.json
├── .env.example
└── docker-compose.yml
```

---

## Quick Start (Windows PowerShell)

### 1. Configure Environment
```powershell
Copy-Item .env.example .env
```
Edit `.env` to optionally add `GEMINI_API_KEY` or `OPENAI_API_KEY` (or leave blank to explore in deterministic NLP **Demo Mode**, and configure keys anytime in the **Profile & AI Setup** UI).

### 2. Backend Setup & Run
```powershell
cd backend
python -m venv --system-site-packages .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

> **Note:** On first startup with `SEED_DEMO_DATA=true`, a sample demo account (`demo@careercopilot.ai` / `DemoPass123!`) and clearly labeled sample benchmark jobs are automatically created.

### 3. Frontend Setup & Run (New PowerShell Terminal)
```powershell
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173** in your browser. Backend API docs are at **http://localhost:8000/docs**.

---

## Docker Deployment (PostgreSQL + FastAPI + React/Nginx)

```powershell
docker compose up --build
```
- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

## Running Automated Tests

**Backend (Pytest):**
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

**Frontend (Vitest):**
```powershell
cd frontend
npm test
```
