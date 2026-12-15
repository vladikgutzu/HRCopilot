import os
from uuid import uuid4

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
def test_notifications_audit_and_anonymization():
    suffix = uuid4().hex[:8]
    day = 1 + int(suffix[:2], 16) % 20
    employee = login("victor.munteanu@example.com", os.environ["DEMO_EMPLOYEE_PASSWORD"])
    manager = login("mihai.ionescu@example.com", os.environ["DEMO_MANAGER_PASSWORD"])
    admin = login("ana.popescu@example.com", os.environ["DEMO_ADMIN_PASSWORD"])
    leave_type = next(
        item for item in employee.get("/api/v1/leave-types").json() if not item["consumes_balance"]
    )
    created = employee.post(
        "/api/v1/leave-requests",
        headers=csrf(employee),
        json={
            "type_id": leave_type["id"],
            "start_date": f"2027-06-{day:02d}",
            "end_date": f"2027-06-{day:02d}",
            "note": "Fictional notification test",
        },
    )
    created.raise_for_status()
    request_id = created.json()["id"]
    manager_notifications = manager.get("/api/v1/notifications")
    manager_notifications.raise_for_status()
    notice = next(item for item in manager_notifications.json() if item["entity_id"] == request_id)
    manager.post(
        f"/api/v1/notifications/{notice['id']}/read", headers=csrf(manager)
    ).raise_for_status()
    manager.post(
        f"/api/v1/leave-requests/{request_id}/approve",
        headers=csrf(manager),
        json={"coverage_override_reason": "Fictional coverage confirmation"},
    ).raise_for_status()
    assert any(
        item["entity_id"] == request_id for item in employee.get("/api/v1/notifications").json()
    )
    candidate = manager.post(
        "/api/v1/candidates",
        headers=csrf(manager),
        json={
            "name": "Anonymize Test",
            "contact_email": f"anon-{suffix}@example.com",
            "professional_facts": {},
            "processing_notice_accepted": True,
        },
    )
    candidate.raise_for_status()
    anonymized = admin.post(
        f"/api/v1/candidates/{candidate.json()['id']}/anonymize",
        headers=csrf(admin),
        json={"confirmed": True},
    )
    anonymized.raise_for_status()
    assert anonymized.json()["name"] == "Anonymized candidate"
    assert admin.get("/api/v1/audit-logs").status_code == 200
    assert employee.get("/api/v1/audit-logs").status_code == 403
