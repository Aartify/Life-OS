from datetime import datetime

from fastapi.testclient import TestClient


def _register_and_token(
    client: TestClient,
    *,
    email: str,
    full_name: str = "Kavya Nair",
) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": "StrongPass123!",
            "timezone": "UTC",
        },
    )
    assert res.status_code == 201
    tok = client.post(
        "/api/v1/auth/token",
        json={"email": email, "password": "StrongPass123!"},
    )
    return tok.json()["access_token"]


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_monday_rest_scenario_proposal_and_approval(client: TestClient) -> None:
    token = _register_and_token(client, email="monday@example.com")
    client.patch(
        "/api/v1/users/me/preferences",
        json={
            "work_start_time": "09:00",
            "work_end_time": "17:00",
            "daily_focus_minutes": 240,
            "rest_buffer_minutes": 15,
            "protected_rest_start": "22:00",
            "protected_rest_end": "07:00",
        },
        headers=_headers(token),
    )

    # Monday 2026-12-28 schedule from spec
    events_seed = [
        ("Exercise", "2026-12-28T07:00:00Z", "2026-12-28T08:00:00Z", "fixed"),
        ("College / Work", "2026-12-28T09:00:00Z", "2026-12-28T17:00:00Z", "fixed"),
        ("Java practice", "2026-12-28T17:30:00Z", "2026-12-28T18:30:00Z", "flexible"),
        ("Project development", "2026-12-28T19:00:00Z", "2026-12-28T20:00:00Z", "flexible"),
        ("Reading", "2026-12-28T20:30:00Z", "2026-12-28T21:00:00Z", "flexible"),
    ]
    created_events = []
    for title, start, end, ctype in events_seed:
        ev = client.post(
            "/api/v1/calendar/events",
            json={
                "title": title,
                "start_time": start,
                "end_time": end,
                "commitment_type": ctype,
            },
            headers=_headers(token),
        )
        assert ev.status_code == 201
        created_events.append(ev.json())

    # At 5 PM user needs 2 hours of rest (17:00 - 19:00)
    trigger = client.post(
        "/api/v1/adaptive/events",
        json={
            "event_type": "user_unavailable",
            "title": "Rest & recovery",
            "start_time": "2026-12-28T17:00:00Z",
            "end_time": "2026-12-28T19:00:00Z",
            "reference_time": "2026-12-28T17:00:00Z",
            "horizon_days": 3,
        },
        headers=_headers(token),
    )
    assert trigger.status_code == 201
    body = trigger.json()
    assert body["adaptation_needed"] is True
    proposal = body["proposal"]
    assert proposal["status"] == "pending"
    assert len(proposal["changes"]) >= 2

    # Calendar must NOT have changed before approval!
    before = client.get(
        "/api/v1/calendar/events",
        params={"start": "2026-12-28T00:00:00Z", "end": "2026-12-30T00:00:00Z"},
        headers=_headers(token),
    ).json()
    java_before = next(e for e in before if e["title"] == "Java practice")
    assert java_before["start_time"].startswith("2026-12-28T17:30")

    # Approve proposal -> rest block created, Java practice moved out of 17:00-19:00, fixed events untouched
    approved = client.post(
        f"/api/v1/adaptive/proposals/{proposal['id']}/approve",
        json={},
        headers=_headers(token),
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    after = client.get(
        "/api/v1/calendar/events",
        params={"start": "2026-12-28T00:00:00Z", "end": "2026-12-30T00:00:00Z"},
        headers=_headers(token),
    ).json()
    titles_after = {e["title"] for e in after}
    assert "Rest & recovery" in titles_after
    java_after = next(e for e in after if e["title"] == "Java practice")
    assert datetime.fromisoformat(java_after["start_time"]) >= datetime.fromisoformat(
        "2026-12-28T19:00:00+00:00"
    )
    exercise_after = next(e for e in after if e["title"] == "Exercise")
    assert exercise_after["start_time"].startswith("2026-12-28T07:00")


def test_proposal_rejection_preserves_schedule_and_logs_history(client: TestClient) -> None:
    token = _register_and_token(client, email="reject@example.com")
    ev = client.post(
        "/api/v1/calendar/events",
        json={
            "title": "Study DSA",
            "start_time": "2026-12-28T10:00:00Z",
            "end_time": "2026-12-28T11:00:00Z",
            "commitment_type": "flexible",
        },
        headers=_headers(token),
    ).json()

    trigger = client.post(
        "/api/v1/adaptive/events",
        json={
            "event_type": "new_commitment",
            "title": "Unexpected Lab",
            "start_time": "2026-12-28T10:00:00Z",
            "end_time": "2026-12-28T11:00:00Z",
            "reference_time": "2026-12-28T08:00:00Z",
        },
        headers=_headers(token),
    ).json()
    proposal_id = trigger["proposal"]["id"]

    rejected = client.post(
        f"/api/v1/adaptive/proposals/{proposal_id}/reject",
        json={"reason": "I will skip the lab instead."},
        headers=_headers(token),
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert rejected.json()["rejection_reason"] == "I will skip the lab instead."

    # Original event stays at 10:00 and Unexpected Lab was not created
    events = client.get(
        "/api/v1/calendar/events",
        params={"start": "2026-12-28T00:00:00Z", "end": "2026-12-29T00:00:00Z"},
        headers=_headers(token),
    ).json()
    assert len(events) == 1
    assert events[0]["id"] == ev["id"]
    assert events[0]["start_time"].startswith("2026-12-28T10:00")

    history = client.get("/api/v1/adaptive/events", headers=_headers(token)).json()
    assert len(history) == 1
    assert history[0]["status"] == "resolved"


def test_minor_overrun_ignored_and_dependencies_and_overload_respected(client: TestClient) -> None:
    token = _register_and_token(client, email="deps@example.com")
    client.patch(
        "/api/v1/users/me/preferences",
        json={
            "work_start_time": "09:00",
            "work_end_time": "17:00",
            "daily_focus_minutes": 90,
            "rest_buffer_minutes": 15,
            "protected_rest_start": "22:00",
            "protected_rest_end": "07:00",
        },
        headers=_headers(token),
    )

    t1 = client.post(
        "/api/v1/tasks",
        json={
            "title": "Step 1: Learn Java basics",
            "priority": "high",
            "estimated_duration_minutes": 60,
            "due_date": "2026-12-30",
        },
        headers=_headers(token),
    ).json()
    t2 = client.post(
        "/api/v1/tasks",
        json={
            "title": "Step 2: Build Java CLI",
            "priority": "urgent",
            "estimated_duration_minutes": 60,
            "due_date": "2026-12-30",
            "dependency_ids": [t1["id"]],
        },
        headers=_headers(token),
    ).json()

    # Minor 5m overrun -> ignored
    minor = client.post(
        "/api/v1/adaptive/events",
        json={
            "event_type": "duration_overrun",
            "task_id": t1["id"],
            "extra_minutes": 5,
            "reference_time": "2026-12-28T09:00:00Z",
        },
        headers=_headers(token),
    )
    assert minor.status_code == 201
    assert minor.json()["adaptation_needed"] is False
    assert minor.json()["event"]["status"] == "ignored"

    # Manual replan -> t1 scheduled before t2 despite t2 having higher raw priority, and spread across days
    replan = client.post(
        "/api/v1/adaptive/events",
        json={
            "event_type": "manual_replan",
            "reference_time": "2026-12-28T09:00:00Z",
            "horizon_days": 4,
        },
        headers=_headers(token),
    ).json()
    assert replan["adaptation_needed"] is True
    changes = replan["proposal"]["changes"]
    c1 = next(c for c in changes if c["target_id"] == t1["id"])
    c2 = next(c for c in changes if c["target_id"] == t2["id"])
    assert datetime.fromisoformat(c1["proposed_end"]) <= datetime.fromisoformat(
        c2["proposed_start"]
    )
    # Because daily_focus_minutes=90 and each task is 60m, they should be spread across separate days
    assert c1["proposed_start"][:10] != c2["proposed_start"][:10]


def test_adaptive_cross_user_isolation(client: TestClient) -> None:
    tok_a = _register_and_token(client, email="adapa@example.com")
    tok_b = _register_and_token(client, email="adapb@example.com")

    res = client.post(
        "/api/v1/adaptive/events",
        json={
            "event_type": "user_unavailable",
            "title": "Rest",
            "start_time": "2026-12-28T14:00:00Z",
            "end_time": "2026-12-28T15:00:00Z",
        },
        headers=_headers(tok_a),
    ).json()
    pid = res["proposal"]["id"]

    assert (
        client.post(
            f"/api/v1/adaptive/proposals/{pid}/approve",
            json={},
            headers=_headers(tok_b),
        ).status_code
        == 404
    )
    assert client.get("/api/v1/adaptive/proposals", headers=_headers(tok_b)).json() == []
