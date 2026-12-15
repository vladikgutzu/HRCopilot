import os

import httpx
import pytest

BASE_URL = os.getenv("LIVE_API_URL")


def login(email, password):
    client = httpx.Client(base_url=BASE_URL, timeout=20)
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    response.raise_for_status()
    return client


def csrf(client):
    return {"X-CSRF-Token": client.cookies["hr_csrf_token"]}


@pytest.mark.skipif(not BASE_URL, reason="requires running stack")
@pytest.mark.live
def test_mock_ai_is_labeled_persistent_and_scoped():
    manager = login("mihai.ionescu@example.com", os.environ["DEMO_MANAGER_PASSWORD"])
    employee = login("victor.munteanu@example.com", os.environ["DEMO_EMPLOYEE_PASSWORD"])
    assert manager.get("/api/v1/ai/status").json()["mode"] == "mock"
    draft = manager.post(
        "/api/v1/ai/drafts",
        headers=csrf(manager),
        json={"kind": "interview_questions", "context": {}, "locale": "ro"},
    )
    draft.raise_for_status()
    assert "MOCK" in draft.json()["content"]
    chat = manager.post(
        "/api/v1/ai/chat",
        headers=csrf(manager),
        json={"message": "rezumat dashboard și vacanțe", "locale": "ro"},
    )
    chat.raise_for_status()
    body = chat.json()
    assert "get_dashboard_summary" in body["tool_calls"] and "get_vacancies" in body["tool_calls"]
    follow = manager.post(
        "/api/v1/ai/chat",
        headers=csrf(manager),
        json={"conversation_id": body["conversation_id"], "message": "rezumat", "locale": "ro"},
    )
    follow.raise_for_status()
    assert follow.json()["conversation_id"] == body["conversation_id"]
    assert (
        employee.post(
            "/api/v1/ai/drafts", headers=csrf(employee), json={"kind": "email", "context": {}}
        ).status_code
        == 403
    )
    scoped = employee.post(
        "/api/v1/ai/chat", headers=csrf(employee), json={"message": "vacanțe", "locale": "ro"}
    )
    scoped.raise_for_status()
    assert "get_vacancies" not in scoped.json()["tool_calls"]
