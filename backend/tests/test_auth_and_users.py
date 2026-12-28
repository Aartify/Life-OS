from fastapi.testclient import TestClient
from sqlalchemy import select

from app.models.user import User


def _register_user(
    client: TestClient,
    *,
    full_name: str = "Asha Patel",
    email: str = "asha@example.com",
    password: str = "StrongPass123!",
    timezone: str = "Asia/Kolkata",
):
    return client.post(
        "/api/v1/auth/register",
        json={
            "full_name": full_name,
            "email": email,
            "password": password,
            "timezone": timezone,
        },
    )


def test_deployed_frontend_cors_preflight(client: TestClient) -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://life-os-new-one.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "https://life-os-new-one.vercel.app"
    assert response.headers["access-control-allow-credentials"] == "true"


def test_register_and_read_me(client: TestClient, db_session) -> None:
    response = _register_user(client)
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "asha@example.com"
    assert data["full_name"] == "Asha Patel"
    assert "hashed_password" not in data
    assert "httponly" in response.headers["set-cookie"].lower()

    stored_user = db_session.scalar(select(User).where(User.email == "asha@example.com"))
    assert stored_user is not None
    assert stored_user.hashed_password.startswith("$argon2id$")
    assert stored_user.hashed_password != "StrongPass123!"

    me = client.get("/api/v1/users/me")
    assert me.status_code == 200
    assert me.json()["id"] == data["id"]

    prefs = client.get("/api/v1/users/me/preferences")
    assert prefs.status_code == 200
    prefs_data = prefs.json()
    assert prefs_data["timezone"] == "Asia/Kolkata"
    assert prefs_data["daily_focus_minutes"] == 240


def test_duplicate_email_rejected(client: TestClient) -> None:
    assert _register_user(client, email="dup@example.com").status_code == 201
    second = _register_user(client, email="DUP@example.com")
    assert second.status_code == 409


def test_registration_rejects_unknown_timezone(client: TestClient) -> None:
    response = _register_user(client, email="bad-zone@example.com", timezone="Not/A_Timezone")
    assert response.status_code == 422


def test_login_logout_and_invalid_credentials(client: TestClient) -> None:
    assert _register_user(client, email="login@example.com").status_code == 201
    assert client.post("/api/v1/auth/logout").status_code == 204
    assert client.get("/api/v1/users/me").status_code == 401

    wrong = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "WrongPassword!"},
    )
    assert wrong.status_code == 401

    ok = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "StrongPass123!"},
    )
    assert ok.status_code == 200
    assert client.get("/api/v1/users/me").status_code == 200


def test_bearer_token_flow(client: TestClient) -> None:
    assert _register_user(client, email="bearer@example.com").status_code == 201
    client.post("/api/v1/auth/logout")

    tok = client.post(
        "/api/v1/auth/token",
        json={"email": "bearer@example.com", "password": "StrongPass123!"},
    )
    assert tok.status_code == 200
    token = tok.json()["access_token"]

    me = client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert me.status_code == 200
    assert me.json()["email"] == "bearer@example.com"


def test_update_profile_and_preferences(client: TestClient) -> None:
    assert _register_user(client, email="prefs@example.com").status_code == 201

    profile = client.patch("/api/v1/users/me", json={"full_name": "Asha K. Patel"})
    assert profile.status_code == 200
    assert profile.json()["full_name"] == "Asha K. Patel"

    updated = client.patch(
        "/api/v1/users/me/preferences",
        json={
            "work_start_time": "08:30",
            "work_end_time": "16:30",
            "daily_focus_minutes": 300,
            "rest_buffer_minutes": 20,
            "planning_style": "focused",
            "unavailable_windows": [
                {
                    "day_of_week": "monday",
                    "start_time": "07:00",
                    "end_time": "08:00",
                    "label": "Exercise",
                }
            ],
        },
    )
    assert updated.status_code == 200
    body = updated.json()
    assert body["work_start_time"] == "08:30"
    assert body["daily_focus_minutes"] == 300
    assert body["planning_style"] == "focused"
    assert len(body["unavailable_windows"]) == 1
    assert body["unavailable_windows"][0]["label"] == "Exercise"


def test_invalid_preference_time_rejected(client: TestClient) -> None:
    assert _register_user(client, email="badtime@example.com").status_code == 201
    res = client.patch(
        "/api/v1/users/me/preferences",
        json={"work_start_time": "25:99"},
    )
    assert res.status_code == 422


def test_user_data_isolation_and_deletion(client: TestClient) -> None:
    res_a = _register_user(client, full_name="User A", email="usera@example.com")
    assert res_a.status_code == 201
    tok_a = client.post(
        "/api/v1/auth/token",
        json={"email": "usera@example.com", "password": "StrongPass123!"},
    ).json()["access_token"]
    client.patch(
        "/api/v1/users/me/preferences",
        json={"daily_focus_minutes": 180},
        headers={"Authorization": f"Bearer {tok_a}"},
    )
    client.post("/api/v1/auth/logout")

    res_b = _register_user(client, full_name="User B", email="userb@example.com")
    assert res_b.status_code == 201
    tok_b = client.post(
        "/api/v1/auth/token",
        json={"email": "userb@example.com", "password": "StrongPass123!"},
    ).json()["access_token"]
    client.patch(
        "/api/v1/users/me/preferences",
        json={"daily_focus_minutes": 420},
        headers={"Authorization": f"Bearer {tok_b}"},
    )

    prefs_a = client.get(
        "/api/v1/users/me/preferences",
        headers={"Authorization": f"Bearer {tok_a}"},
    ).json()
    prefs_b = client.get(
        "/api/v1/users/me/preferences",
        headers={"Authorization": f"Bearer {tok_b}"},
    ).json()
    assert prefs_a["daily_focus_minutes"] == 180
    assert prefs_b["daily_focus_minutes"] == 420
    assert prefs_a["user_id"] != prefs_b["user_id"]

    # Delete user B and verify their token no longer works, while user A remains intact
    del_b = client.delete(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {tok_b}"},
    )
    assert del_b.status_code == 204
    assert (
        client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {tok_b}"},
        ).status_code
        == 401
    )
    assert (
        client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {tok_a}"},
        ).status_code
        == 200
    )


def test_copilot_status_without_api_key(client: TestClient) -> None:
    res = client.get("/api/v1/copilot/status")
    assert res.status_code == 200
    body = res.json()
    assert body["configured"] is False
    assert "LLM_API_KEY" in body["message"]
