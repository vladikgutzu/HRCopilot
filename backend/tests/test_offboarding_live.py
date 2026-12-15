import os
from datetime import date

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
def test_complete_offboarding_flow():
    manager = login("mihai.ionescu@example.com", os.environ["DEMO_MANAGER_PASSWORD"])
    admin = login("ana.popescu@example.com", os.environ["DEMO_ADMIN_PASSWORD"])
    employee_user = login("victor.munteanu@example.com", os.environ["DEMO_EMPLOYEE_PASSWORD"])
    employees = manager.get("/api/v1/employees?page_size=100").json()["items"]
    employee = next(
        item
        for item in reversed(employees)
        if item["status"] == "active" and item["work_email"].startswith("candidate-")
    )
    created = manager.post(
        "/api/v1/offboardings",
        headers=csrf(manager),
        json={
            "employee_id": employee["id"],
            "last_working_day": date.today().isoformat(),
            "restricted_reason": "Fictional restricted test reason",
        },
    )
    created.raise_for_status()
    item = created.json()
    assert len(item["tasks"]) == 6
    duplicate = manager.post(
        "/api/v1/offboardings",
        headers=csrf(manager),
        json={"employee_id": employee["id"], "last_working_day": date.today().isoformat()},
    )
    assert duplicate.status_code == 409
    premature = admin.post(
        f"/api/v1/offboardings/{item['id']}/complete", headers=csrf(admin), json={"confirmed": True}
    )
    assert premature.status_code == 409
    for task in item["tasks"]:
        if task["mandatory"]:
            admin.patch(
                f"/api/v1/tasks/{task['id']}", headers=csrf(admin), json={"status": "done"}
            ).raise_for_status()
    closed = admin.post(
        f"/api/v1/offboardings/{item['id']}/complete", headers=csrf(admin), json={"confirmed": True}
    )
    closed.raise_for_status()
    assert closed.json()["status"] == "completed"
    assert employee_user.get("/api/v1/offboardings").status_code == 403
