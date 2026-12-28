from datetime import date, datetime, timedelta, timezone

from fastapi.testclient import TestClient


def _register_and_token(
    client: TestClient,
    *,
    email: str = "phase2@example.com",
    full_name: str = "Rohan Sharma",
    timezone_name: str = "UTC",
) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPass123!",
            "timezone": timezone_name,
        },
    )
    assert res.status_code == 201
    tok = client.post(
        "/api/v1/auth/token",
        json={"email": email, "password": "StrongPass123!"},
    )
    assert tok.status_code == 200
    return tok.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_default_life_areas_seeded_and_custom_notes(client: TestClient) -> None:
    token = _register_and_token(client, email="areas@example.com")
    areas_res = client.get("/api/v1/life-areas", headers=_headers(token))
    assert areas_res.status_code == 200
    areas = areas_res.json()
    names = {a["name"] for a in areas}
    assert {"Career", "Education", "Health", "Fitness", "Finance"}.issubset(names)

    custom = client.post(
        "/api/v1/life-areas",
        json={"name": "Music", "description": "Piano practice", "color": "#4E5D94"},
        headers=_headers(token),
    )
    assert custom.status_code == 201
    area_id = custom.json()["id"]

    note = client.post(
        f"/api/v1/life-areas/{area_id}/notes",
        json={
            "title": "Recital date",
            "content": "Evening performance",
            "note_date": "2027-02-14",
            "is_important_date": True,
        },
        headers=_headers(token),
    )
    assert note.status_code == 201
    assert note.json()["is_important_date"] is True

    notes = client.get(f"/api/v1/life-areas/{area_id}/notes", headers=_headers(token))
    assert notes.status_code == 200
    assert len(notes.json()) == 1


def test_hierarchy_progress_and_task_dependencies(client: TestClient) -> None:
    token = _register_and_token(client, email="hierarchy@example.com")
    areas = client.get("/api/v1/life-areas", headers=_headers(token)).json()
    career_id = next(a["id"] for a in areas if a["name"] == "Career")

    goal = client.post(
        "/api/v1/goals",
        json={
            "title": "Land SE Internship",
            "life_area_id": career_id,
            "priority": "high",
        },
        headers=_headers(token),
    ).json()

    project = client.post(
        "/api/v1/projects",
        json={
            "name": "Portfolio Platform",
            "goal_id": goal["id"],
            "status": "in_progress",
        },
        headers=_headers(token),
    ).json()
    assert project["life_area_id"] == career_id

    milestone = client.post(
        f"/api/v1/projects/{project['id']}/milestones",
        json={"title": "Ship backend API"},
        headers=_headers(token),
    ).json()

    t1 = client.post(
        "/api/v1/tasks",
        json={
            "title": "Design schema",
            "project_id": project["id"],
            "milestone_id": milestone["id"],
            "priority": "high",
            "estimated_duration_minutes": 60,
        },
        headers=_headers(token),
    ).json()

    t2 = client.post(
        "/api/v1/tasks",
        json={
            "title": "Write API routes",
            "project_id": project["id"],
            "milestone_id": milestone["id"],
            "priority": "high",
            "dependency_ids": [t1["id"]],
        },
        headers=_headers(token),
    ).json()
    assert t2["blocked_by_count"] == 1
    assert t1["id"] in t2["dependency_ids"]

    # Reject self-dependency and circular dependency
    self_dep = client.post(
        f"/api/v1/tasks/{t1['id']}/dependencies",
        json={"depends_on_task_id": t1["id"]},
        headers=_headers(token),
    )
    assert self_dep.status_code == 422

    cycle_dep = client.post(
        f"/api/v1/tasks/{t1['id']}/dependencies",
        json={"depends_on_task_id": t2["id"]},
        headers=_headers(token),
    )
    assert cycle_dep.status_code == 409

    # Complete t1 -> t2 becomes unblocked, progress updates
    comp = client.post(
        f"/api/v1/tasks/{t1['id']}/complete",
        json={"actual_duration_minutes": 55},
        headers=_headers(token),
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == "completed"
    assert comp.json()["actual_duration_minutes"] == 55

    tasks_after = client.get("/api/v1/tasks", headers=_headers(token)).json()
    t2_after = next(t for t in tasks_after if t["id"] == t2["id"])
    assert t2_after["blocked_by_count"] == 0

    goals_after = client.get("/api/v1/goals", headers=_headers(token)).json()
    assert goals_after[0]["progress_percent"] == 50

    # Deferring increments postpone_count
    deferred = client.patch(
        f"/api/v1/tasks/{t2['id']}",
        json={"status": "deferred"},
        headers=_headers(token),
    )
    assert deferred.status_code == 200
    assert deferred.json()["postpone_count"] == 1


def test_calendar_fixed_protection_recurrence_and_conflicts(client: TestClient) -> None:
    token = _register_and_token(client, email="cal@example.com")

    # Configure protected rest and an unavailable window
    client.patch(
        "/api/v1/users/me/preferences",
        json={
            "protected_rest_start": "22:00",
            "protected_rest_end": "07:00",
            "unavailable_windows": [
                {
                    "day_of_week": "monday",
                    "start_time": "12:00",
                    "end_time": "13:00",
                    "label": "Lunch",
                }
            ],
        },
        headers=_headers(token),
    )

    # Monday 2026-12-28 09:00-10:00 UTC fixed recurring daily standup
    fixed = client.post(
        "/api/v1/calendar/events",
        json={
            "title": "Morning Standup",
            "start_time": "2026-12-28T09:00:00Z",
            "end_time": "2026-12-28T10:00:00Z",
            "commitment_type": "fixed",
            "recurrence_rule": "daily",
        },
        headers=_headers(token),
    )
    assert fixed.status_code == 201
    fixed_id = fixed.json()["id"]

    # Attempting to move fixed event without confirmation fails
    blocked_move = client.patch(
        f"/api/v1/calendar/events/{fixed_id}",
        json={"start_time": "2026-12-28T10:00:00Z", "end_time": "2026-12-28T11:00:00Z"},
        headers=_headers(token),
    )
    assert blocked_move.status_code == 409

    # With confirm_fixed_move=True it succeeds
    confirmed_move = client.patch(
        f"/api/v1/calendar/events/{fixed_id}",
        json={
            "start_time": "2026-12-28T10:00:00Z",
            "end_time": "2026-12-28T11:00:00Z",
            "confirm_fixed_move": True,
        },
        headers=_headers(token),
    )
    assert confirmed_move.status_code == 200

    # Recurrence expands across 3 days
    events_list = client.get(
        "/api/v1/calendar/events",
        params={"start": "2026-12-28T00:00:00Z", "end": "2026-12-31T00:00:00Z"},
        headers=_headers(token),
    )
    assert events_list.status_code == 200
    assert len(events_list.json()) == 3

    # Conflict detection catches overlap with recurring event, unavailable window, and rest hours
    conflict_res = client.post(
        "/api/v1/calendar/conflicts/check",
        json={
            "start_time": "2026-12-29T10:15:00Z",
            "end_time": "2026-12-29T10:45:00Z",
        },
        headers=_headers(token),
    )
    assert conflict_res.status_code == 200
    assert conflict_res.json()["has_conflicts"] is True
    assert any(c["kind"] == "event_overlap" for c in conflict_res.json()["conflicts"])

    lunch_conflict = client.post(
        "/api/v1/calendar/conflicts/check",
        json={
            "start_time": "2026-12-28T12:15:00Z",
            "end_time": "2026-12-28T12:45:00Z",
        },
        headers=_headers(token),
    )
    assert any(c["kind"] == "unavailable_window" for c in lunch_conflict.json()["conflicts"])

    rest_conflict = client.post(
        "/api/v1/calendar/conflicts/check",
        json={
            "start_time": "2026-12-28T23:00:00Z",
            "end_time": "2026-12-28T23:30:00Z",
        },
        headers=_headers(token),
    )
    assert any(c["kind"] == "protected_rest" for c in rest_conflict.json()["conflicts"])


def test_habits_dashboard_and_user_isolation(client: TestClient) -> None:
    tok_a = _register_and_token(client, email="dasha@example.com")
    tok_b = _register_and_token(client, email="dashb@example.com")

    habit = client.post(
        "/api/v1/habits",
        json={"name": "Read 20 pages", "preferred_time_of_day": "evening"},
        headers=_headers(tok_a),
    ).json()

    today = datetime.now(timezone.utc).date()
    yesterday = today - timedelta(days=1)
    client.post(
        f"/api/v1/habits/{habit['id']}/logs",
        json={"log_date": yesterday.isoformat(), "completed": True},
        headers=_headers(tok_a),
    )
    logged = client.post(
        f"/api/v1/habits/{habit['id']}/logs",
        json={"log_date": today.isoformat(), "completed": True},
        headers=_headers(tok_a),
    )
    assert logged.status_code == 200
    assert logged.json()["completed_today"] is True
    assert logged.json()["streak_days"] == 2

    # Create urgent task + today's event for User A
    task = client.post(
        "/api/v1/tasks",
        json={"title": "Submit internship application", "priority": "urgent"},
        headers=_headers(tok_a),
    ).json()

    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    client.post(
        "/api/v1/calendar/events",
        json={
            "title": "Deep work block",
            "start_time": now.isoformat(),
            "end_time": (now + timedelta(hours=1)).isoformat(),
            "task_id": task["id"],
        },
        headers=_headers(tok_a),
    )

    dash_a = client.get("/api/v1/dashboard/summary", headers=_headers(tok_a))
    assert dash_a.status_code == 200
    summary = dash_a.json()
    assert summary["top_priorities"][0]["title"] == "Submit internship application"
    assert summary["daily_progress"]["habits_completed_today"] == 1

    # User B cannot access or mutate User A's habit or task
    assert client.delete(f"/api/v1/tasks/{task['id']}", headers=_headers(tok_b)).status_code == 404
    assert client.delete(f"/api/v1/habits/{habit['id']}", headers=_headers(tok_b)).status_code == 404
    dash_b = client.get("/api/v1/dashboard/summary", headers=_headers(tok_b)).json()
    assert dash_b["top_priorities"] == []
