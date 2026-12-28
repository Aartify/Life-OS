# LifeOS

> **Your life changes. Your system adapts.**

LifeOS is an adaptive personal operating system that connects your life areas, goals, projects, milestones, tasks, habits, and calendar—and adapts your plans intelligently when circumstances change.

## Architecture

- **Frontend:** React + TypeScript + Vite + Tailwind CSS (`frontend/`)
- **Backend:** Python + FastAPI + SQLAlchemy 2.0 + Alembic (`backend/`)
- **Database:** PostgreSQL 16 (via Docker Compose for local development)
- **Adaptive Planning Engine:** Standalone, testable Python package (`backend/app/adaptive_engine/`) — arrives in Phase 3
- **AI Copilot:** Configurable LLM provider abstraction (`backend/app/ai/`) — arrives in Phase 4

## Current Status

**Current status**
- [x] Repository layout, Docker Compose PostgreSQL, environment configuration
- [x] Backend auth, user profile, preferences, and Alembic migrations
- [x] Frontend app shell, login/register flow, and Settings page
- [x] Automated backend & frontend verification

## Local Setup (Windows PowerShell)

### 1. Copy environment variables
```powershell
Copy-Item .env.example .env
```

### 2. Start PostgreSQL
```powershell
docker compose up -d postgres
```

### 3. Backend setup
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs are available at `http://localhost:8000/docs`.

### 4. Frontend setup
*(Note: If PowerShell blocks `npm.ps1`, use `npm.cmd`.)*
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
Open `http://localhost:5173`.

### 5. Run tests
```powershell
# Backend
cd backend
.\.venv\Scripts\python.exe -m pytest

# Frontend
cd frontend
npm.cmd test
npm.cmd run build
```

## Deployed Authentication

There is no built-in demo account or default password. Create the first account
through the frontend's **Register** page; registration creates the database user,
preferences, and default life areas, and signs the user in. If an account already
exists but its password is unknown, this project currently has no password-reset
flow; do not rely on frontend code or a shared demo credential for recovery.

For deployment, provide `ENVIRONMENT=production`, a unique `JWT_SECRET_KEY` of
at least 32 characters, `COOKIE_SECURE=true`, and `CORS_ORIGINS` containing the
exact frontend origin. Apply the Alembic migrations to the deployed database
before registering users. The frontend defaults to `/api/v1` for a same-origin
reverse proxy; for separately hosted frontend/API origins, build with
`VITE_API_BASE_URL` set to the backend API base URL (including `/api/v1`). If
those origins are cross-site, configure `COOKIE_SAMESITE=none` as well as HTTPS
and `COOKIE_SECURE=true`. Never put the JWT signing secret or database credentials
in frontend build variables.

## Documentation
- [Architecture](docs/architecture.md)
- [Database Schema](docs/database.md)
- [API Reference](docs/api.md)
- [Authentication and Vercel deployment](docs/authentication-deployment.md)
