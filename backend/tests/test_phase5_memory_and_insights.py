import json
from collections.abc import Generator
from datetime import datetime, timedelta, timezone

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.copilot import CopilotService
from app.ai.providers import ChatTurn
from app.api.routes.copilot import get_copilot_service
from app.database.session import get_db
from app.main import app


class _CaptureStubProvider:
    def __init__(self) -> None:
        self.last_system_prompt = ""

    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str:
        self.last_system_prompt = system_prompt
        return json.dumps({"reply": "Noted.", "intent": "answer_question"})


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Arjun Mehta",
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


def test_structured_memory_crud_privacy_and_copilot_context(client: TestClient) -> None:
    tok_a = _register_and_token(client, "mema@example.com")
    tok_b = _register_and_token(client, "memb@example.com")

    created = client.post(
        "/api/v1/memory",
        json={
            "category": "preference",
            "key": "Evening study cap",
            "content": "Avoid scheduling DSA problems after 8 PM.",
        },
        headers=_headers(tok_a),
    )
    assert created.status_code == 201
    mem_id = created.json()["id"]

    # User B cannot see or delete User A's memory
    assert client.get("/api/v1/memory", headers=_headers(tok_b)).json() == []
    assert client.delete(f"/api/v1/memory/{mem_id}", headers=_headers(tok_b)).status_code == 404

    # Verify active memory reaches Copilot context, and disabled memory does not
    stub = _CaptureStubProvider()

    def override_copilot(db: Session = Depends(get_db)) -> Generator[CopilotService, None, None]:
        yield CopilotService(db, provider=stub)

    app.dependency_overrides[get_copilot_service] = override_copilot
    try:
        conv = client.post(
            "/api/v1/copilot/conversations",
            json={},
            headers=_headers(tok_a),
        ).json()
        client.post(
            f"/api/v1/copilot/conversations/{conv['id']}/messages",
            json={"content": "Plan my evening"},
            headers=_headers(tok_a),
        )
        assert "Avoid scheduling DSA problems after 8 PM." in stub.last_system_prompt

        # Disable memory -> excluded from Copilot context
        client.patch(
            f"/api/v1/memory/{mem_id}",
            json={"is_active": False},
            headers=_headers(tok_a),
        )
        client.post(
            f"/api/v1/copilot/conversations/{conv['id']}/messages",
            json={"content": "Plan again"},
            headers=_headers(tok_a),
        )
        assert "Avoid scheduling DSA problems after 8 PM." not in stub.last_system_prompt
    finally:
        app.dependency_overrides.pop(get_copilot_service, None)

    # Clear all memories
    cleared = client.delete("/api/v1/memory", headers=_headers(tok_a))
    assert cleared.status_code == 200
    assert cleared.json()["deleted_count"] == 1
    assert client.get("/api/v1/memory", headers=_headers(tok_a)).json() == []


def test_rejection_feedback_saved_as_memory_and_insights_and_weekly_review(
    client: TestClient,
) -> None:
    token = _register_and_token(client, "insights@example.com")
    areas = client.get("/api/v1/life-areas", headers=_headers(token)).json()
    career_id = next(a["id"] for a in areas if a["name"] == "Career")

    goal = client.post(
        "/api/v1/goals",
        json={"title": "Internship Ready", "life_area_id": career_id, "priority": "high"},
        headers=_headers(token),
    ).json()
    proj = client.post(
        "/api/v1/projects",
        json={"name": "Java Portfolio", "goal_id": goal["id"], "status": "in_progress"},
        headers=_headers(token),
    ).json()

    # Completed task with actual duration > estimated
    t_done = client.post(
        "/api/v1/tasks",
        json={
            "title": "Implement REST auth",
            "project_id": proj["id"],
            "estimated_duration_minutes": 30,
            "priority": "high",
        },
        headers=_headers(token),
    ).json()
    client.post(
        f"/api/v1/tasks/{t_done['id']}/complete",
        json={"actual_duration_minutes": 50},
        headers=_headers(token),
    )

    # Postponed & overdue task
    yesterday = (datetime.now(timezone.utc).date() - timedelta(days=1)).isoformat()
    tomorrow = (datetime.now(timezone.utc).date() + timedelta(days=1)).isoformat()
    t_late = client.post(
        "/api/v1/tasks",
        json={
            "title": "Finish algorithm sheet",
            "project_id": proj["id"],
            "due_date": yesterday,
            "estimated_duration_minutes": 60,
            "priority": "urgent",
        },
        headers=_headers(token),
    ).json()
    client.patch(
        f"/api/v1/tasks/{t_late['id']}",
        json={"status": "deferred"},
        headers=_headers(token),
    )

    # Trigger adaptation and reject with feedback -> stored in StructuredMemory
    ev_res = client.post(
        "/api/v1/adaptive/events",
        json={"event_type": "manual_replan", "horizon_days": 3},
        headers=_headers(token),
    ).json()
    prop_id = ev_res["proposal"]["id"]
    client.post(
        f"/api/v1/adaptive/proposals/{prop_id}/reject",
        json={"reason": "Keep afternoons open for lectures"},
        headers=_headers(token),
    )

    memories = client.get("/api/v1/memory", headers=_headers(token)).json()
    assert any("Keep afternoons open for lectures" in m["content"] for m in memories)

    # Verify Insights Overview
    ov = client.get("/api/v1/insights/overview", headers=_headers(token))
    assert ov.status_code == 200
    ov_data = ov.json()
    assert ov_data["completed_today"] == 1
    assert ov_data["overdue_tasks_count"] == 1
    assert ov_data["planned_vs_actual"]["total_estimated_minutes"] == 30
    assert ov_data["planned_vs_actual"]["total_actual_minutes"] == 50
    assert ov_data["frequently_postponed"][0]["title"] == "Finish algorithm sheet"

    # Verify Weekly Review answers all 6 sections
    wr = client.get("/api/v1/insights/weekly-review", headers=_headers(token))
    assert wr.status_code == 200
    wr_data = wr.json()
    assert any(c["title"] == "Implement REST auth" for c in wr_data["completed_items"])
    assert any(u["title"] == "Finish algorithm sheet" for u in wr_data["unfinished_items"])
    assert any(g["title"] == "Internship Ready" for g in wr_data["progressed_goals"])
    assert len(wr_data["approaching_deadlines"]) >= 1
    assert len(wr_data["scheduling_conflicts"]) >= 1
    assert len(wr_data["next_week_recommendations"]) >= 1
