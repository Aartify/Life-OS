import json
from collections.abc import Generator

from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai.copilot import CopilotService
from app.ai.providers import ChatTurn
from app.api.routes.copilot import get_copilot_service
from app.database.session import get_db
from app.main import app


class _StubProvider:
    def __init__(self, response_payload: dict) -> None:
        self.payload = response_payload
        self.last_system_prompt = ""

    def generate_json(
        self,
        *,
        system_prompt: str,
        history: list[ChatTurn],
        user_message: str,
    ) -> str:
        self.last_system_prompt = system_prompt
        return json.dumps(self.payload)


def _register_and_token(client: TestClient, email: str) -> str:
    res = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Meera Rao",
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


def test_copilot_refuses_fake_replies_when_unconfigured(client: TestClient) -> None:
    token = _register_and_token(client, "unconf@example.com")
    conv = client.post(
        "/api/v1/copilot/conversations",
        json={"title": "Test"},
        headers=_headers(token),
    ).json()

    resp = client.post(
        f"/api/v1/copilot/conversations/{conv['id']}/messages",
        json={"content": "Plan my day"},
        headers=_headers(token),
    )
    assert resp.status_code == 503
    assert "LLM_API_KEY" in resp.json()["detail"]


def test_copilot_proposes_tasks_and_goal_breakdown_with_approval_gate(
    client: TestClient,
    db_session: Session,
) -> None:
    stub = _StubProvider(
        {
            "reply": "I prepared a structured breakdown for your internship goal. Approve to add them.",
            "intent": "break_down_goal",
            "proposed_tasks": [
                {
                    "title": "Update resume bullet points",
                    "priority": "high",
                    "estimated_duration_minutes": 45,
                    "life_area_name": "Career",
                }
            ],
            "goal_breakdown": {
                "goal_title": "Get Software Engineering Internship",
                "life_area_name": "Career",
                "project_name": "Internship Prep Sprint",
                "milestones": ["DSA Foundations", "Portfolio Live"],
                "tasks": [
                    {
                        "title": "Solve 5 array problems",
                        "priority": "high",
                        "estimated_duration_minutes": 60,
                    }
                ],
            },
        }
    )

    def override_copilot(db: Session = Depends(get_db)) -> Generator[CopilotService, None, None]:
        yield CopilotService(db, provider=stub)

    app.dependency_overrides[get_copilot_service] = override_copilot
    try:
        token = _register_and_token(client, "copilot1@example.com")
        conv = client.post(
            "/api/v1/copilot/conversations",
            json={},
            headers=_headers(token),
        ).json()

        msg_res = client.post(
            f"/api/v1/copilot/conversations/{conv['id']}/messages",
            json={"content": "Help me prepare for my internship applications"},
            headers=_headers(token),
        )
        assert msg_res.status_code == 200
        asst = msg_res.json()["assistant_message"]
        assert len(asst["action_proposals"]) == 2

        # Before approval: zero tasks or projects created silently!
        assert client.get("/api/v1/tasks", headers=_headers(token)).json() == []
        assert client.get("/api/v1/projects", headers=_headers(token)).json() == []

        task_prop = next(
            p for p in asst["action_proposals"] if p["action_type"] == "create_tasks"
        )
        goal_prop = next(
            p for p in asst["action_proposals"] if p["action_type"] == "break_down_goal"
        )

        # Reject task proposal -> nothing created
        rej = client.post(
            f"/api/v1/copilot/action-proposals/{task_prop['id']}/reject",
            json={"reason": "Already updated resume"},
            headers=_headers(token),
        )
        assert rej.status_code == 200
        assert rej.json()["status"] == "rejected"
        assert client.get("/api/v1/tasks", headers=_headers(token)).json() == []

        # Approve goal breakdown -> creates goal, project, milestones, and task
        app_res = client.post(
            f"/api/v1/copilot/action-proposals/{goal_prop['id']}/approve",
            headers=_headers(token),
        )
        assert app_res.status_code == 200
        assert app_res.json()["status"] == "approved"

        projects = client.get("/api/v1/projects", headers=_headers(token)).json()
        assert len(projects) == 1
        assert projects[0]["name"] == "Internship Prep Sprint"
        assert len(projects[0]["milestones"]) == 2

        tasks = client.get("/api/v1/tasks", headers=_headers(token)).json()
        assert len(tasks) == 1
        assert tasks[0]["title"] == "Solve 5 array problems"
    finally:
        app.dependency_overrides.pop(get_copilot_service, None)


def test_copilot_routes_replan_to_adaptive_engine_and_isolates_users(
    client: TestClient,
) -> None:
    stub = _StubProvider(
        {
            "reply": "You sound exhausted. I asked the Adaptive Engine to protect 5–7 PM for rest and move Java practice.",
            "intent": "replan_schedule",
            "replan_trigger": {
                "event_type": "user_unavailable",
                "title": "Evening rest",
                "start_time": "2026-12-28T17:00:00Z",
                "end_time": "2026-12-28T19:00:00Z",
            },
        }
    )

    def override_copilot(db: Session = Depends(get_db)) -> Generator[CopilotService, None, None]:
        yield CopilotService(db, provider=stub)

    app.dependency_overrides[get_copilot_service] = override_copilot
    try:
        tok_a = _register_and_token(client, "copilota@example.com")
        tok_b = _register_and_token(client, "copilotb@example.com")

        client.post(
            "/api/v1/tasks",
            json={"title": "Secret User A Task"},
            headers=_headers(tok_a),
        )
        client.post(
            "/api/v1/calendar/events",
            json={
                "title": "Java practice",
                "start_time": "2026-12-28T17:30:00Z",
                "end_time": "2026-12-28T18:30:00Z",
                "commitment_type": "flexible",
            },
            headers=_headers(tok_a),
        )

        conv_a = client.post(
            "/api/v1/copilot/conversations",
            json={},
            headers=_headers(tok_a),
        ).json()
        res = client.post(
            f"/api/v1/copilot/conversations/{conv_a['id']}/messages",
            json={"content": "I am exhausted today and need 2 hours of rest"},
            headers=_headers(tok_a),
        )
        assert res.status_code == 200
        asst = res.json()["assistant_message"]
        assert asst["schedule_proposal"] is not None
        assert asst["schedule_proposal"]["status"] == "pending"

        # Context sent for User B must NOT contain User A's task
        conv_b = client.post(
            "/api/v1/copilot/conversations",
            json={},
            headers=_headers(tok_b),
        ).json()
        client.post(
            f"/api/v1/copilot/conversations/{conv_b['id']}/messages",
            json={"content": "What are my tasks?"},
            headers=_headers(tok_b),
        )
        assert "Secret User A Task" not in stub.last_system_prompt
        assert (
            client.get(
                f"/api/v1/copilot/conversations/{conv_a['id']}",
                headers=_headers(tok_b),
            ).status_code
            == 404
        )
    finally:
        app.dependency_overrides.pop(get_copilot_service, None)
