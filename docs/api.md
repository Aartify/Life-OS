# LifeOS API Reference

Base URL: `/api/v1` · Swagger UI: `http://localhost:8000/docs`

## Phase 1 Endpoints
- `GET /health`
- `POST /auth/register`, `POST /auth/login`, `POST /auth/token`, `POST /auth/logout`
- `GET/PATCH/DELETE /users/me`, `GET/PATCH /users/me/preferences`
- `GET /copilot/status`

## Phase 2 Endpoints *(Auth required)*
- **Dashboard:** `GET /dashboard/summary`
- **Life Areas:** `GET/POST /life-areas`, `PATCH/DELETE /life-areas/{id}`, `GET/POST /life-areas/{id}/notes`, `PATCH/DELETE /life-areas/{id}/notes/{note_id}`
- **Goals:** `GET/POST /goals`, `PATCH/DELETE /goals/{id}`
- **Projects & Milestones:** `GET/POST /projects`, `PATCH/DELETE /projects/{id}`, `POST /projects/{id}/milestones`, `PATCH/DELETE /projects/{id}/milestones/{milestone_id}`
- **Tasks & Dependencies:** `GET/POST /tasks`, `PATCH/DELETE /tasks/{id}`, `POST /tasks/{id}/complete`, `POST /tasks/{id}/dependencies`, `DELETE /tasks/{id}/dependencies/{depends_on_task_id}`
- **Calendar:** `GET/POST /calendar/events`, `PATCH/DELETE /calendar/events/{id}`, `POST /calendar/conflicts/check`
- **Habits:** `GET/POST /habits`, `PATCH/DELETE /habits/{id}`, `POST /habits/{id}/logs`
