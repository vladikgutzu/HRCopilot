import os
from concurrent.futures import ThreadPoolExecutor

import httpx
import pytest

BASE_URL = os.getenv("LIVE_API_URL")


def login(email: str, password: str) -> httpx.Client:
    client = httpx.Client(base_url=BASE_URL, timeout=15)
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    response.raise_for_status()
    return client


def csrf(client: httpx.Client) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["hr_csrf_token"]}


@pytest.mark.skipif(not BASE_URL, reason="requires LIVE_API_URL and running PostgreSQL stack")
@pytest.mark.live
def test_concurrent_approvals_charge_once() -> None:
    employee = login("daniel.lupu@example.com", os.environ["DEMO_EMPLOYEE_PASSWORD"])
    manager = login("elena.rusu@example.com", os.environ["DEMO_MANAGER_PASSWORD"])
    admin = login("ana.popescu@example.com", os.environ["DEMO_ADMIN_PASSWORD"])
    annual = next(
        item for item in employee.get("/api/v1/leave-types").json() if item["consumes_balance"]
    )
    payload = {"type_id": annual["id"], "start_date": "2026-12-17", "end_date": "2026-12-18"}
    existing = employee.get("/api/v1/leave-requests").json()["items"]
    for item in existing:
        if item["start_date"] == payload["start_date"] and item["status"] in {
            "pending",
            "approved",
        }:
            admin.post(f"/api/v1/leave-requests/{item['id']}/cancel", headers=csrf(admin))
    request = employee.post("/api/v1/leave-requests", json=payload, headers=csrf(employee))
    request.raise_for_status()
    request_id = request.json()["id"]

    def approve(client: httpx.Client) -> int:
        return client.post(
            f"/api/v1/leave-requests/{request_id}/approve", json={}, headers=csrf(client)
        ).status_code

    with ThreadPoolExecutor(max_workers=2) as executor:
        statuses = sorted(executor.map(approve, (manager, admin)))
    assert statuses == [200, 409]
    rows = admin.get("/api/v1/leave-requests").json()["items"]
    assert next(item for item in rows if item["id"] == request_id)["status"] == "approved"
    admin.post(
        f"/api/v1/leave-requests/{request_id}/cancel", headers=csrf(admin)
    ).raise_for_status()
