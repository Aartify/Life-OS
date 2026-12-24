# LifeOS Architecture

## Modular Monolith Overview

LifeOS uses a modular monolith architecture:

1. **Frontend (`frontend/`)**: React + TypeScript + Vite + Tailwind CSS. Communicates with the backend via `/api/v1` REST endpoints (proxied in development via Vite).
2. **Backend (`backend/`)**: Python + FastAPI with clear internal boundaries:
   - `api/routes/`: HTTP controllers and dependency wiring
   - `schemas/`: Pydantic v2 request/response contracts
   - `services/`: Business logic and orchestration
   - `repositories/`: Data access helpers always scoped to `user_id`
   - `models/`: SQLAlchemy 2.0 ORM definitions
   - `core/`: Settings (`config.py`) and security (`security.py`)
   - `database/`: Engine, session management, declarative base
   - `adaptive_engine/`: Pure Python scheduling & replanning engine (Phase 3 — independent of AI)
   - `ai/`: Configurable LLM provider abstraction and Copilot orchestrator (Phase 4)
3. **Database**: PostgreSQL 16 managed with Alembic versioned migrations.

## Core Design Principles

- **Separation of AI and Scheduling**: The AI Copilot understands natural language and explains decisions; the Adaptive Engine performs deterministic constraint checks, scoring, and schedule proposals.
- **Approval Gate**: Nothing silently modifies user commitments or calendars. Proposals require explicit user approval.
- **Strict User Isolation**: Every user-owned row includes an indexed `user_id` foreign key and queries always filter by the authenticated user.
- **Environment-Driven Secrets**: API keys and JWT secrets live strictly in environment variables (`.env`, gitignored).
