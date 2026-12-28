# LifeOS API Reference

Base URL: `/api/v1` · Swagger UI: `http://localhost:8000/docs`

## Phase 1 Endpoints
- `GET /health`
- `POST /auth/register`, `POST /auth/login`, `POST /auth/token`, `POST /auth/logout`
- `GET/PATCH/DELETE /users/me`, `GET/PATCH /users/me/preferences`

## Phase 2 Endpoints *(Auth required)*
- `GET /dashboard/summary`
- `GET/POST /life-areas`, `PATCH/DELETE /life-areas/{id}`, `GET/POST /life-areas/{id}/notes`, `PATCH/DELETE /life-areas/{id}/notes/{note_id}`
- `GET/POST /goals`, `PATCH/DELETE /goals/{id}`
- `GET/POST /projects`, `PATCH/DELETE /projects/{id}`, `POST /projects/{id}/milestones`, `PATCH/DELETE /projects/{id}/milestones/{milestone_id}`
- `GET/POST /tasks`, `PATCH/DELETE /tasks/{id}`, `POST /tasks/{id}/complete`, `POST/DELETE /tasks/{id}/dependencies`
- `GET/POST /calendar/events`, `PATCH/DELETE /calendar/events/{id}`, `POST /calendar/conflicts/check`
- `GET/POST /habits`, `PATCH/DELETE /habits/{id}`, `POST /habits/{id}/logs`

## Phase 3 Endpoints — Adaptive Engine *(Auth required)*
- `POST /adaptive/events`, `GET /adaptive/events`
- `GET /adaptive/proposals`, `POST /adaptive/proposals/{id}/approve`, `POST /adaptive/proposals/{id}/reject`

## Phase 4 Endpoints — AI Copilot
- `GET /copilot/status`
- `GET/POST /copilot/conversations`, `GET/DELETE /copilot/conversations/{id}`
- `POST /copilot/conversations/{id}/messages`
- `POST /copilot/action-proposals/{id}/approve`, `POST /copilot/action-proposals/{id}/reject`

## Phase 5 Endpoints — Memory & Insights *(Auth required)*
- `GET/POST /memory`, `PATCH/DELETE /memory/{id}`, `DELETE /memory` (clear all)
- `GET /insights/overview` — Completion cadence, planned vs. actual calibration, habit consistency, workload by life area, frequently postponed tasks, upcoming deadlines.
- `GET /insights/weekly-review` — 6-section weekly review (completed, unfinished, goals progressed, approaching deadlines, conflicts, next-week recommendations).
