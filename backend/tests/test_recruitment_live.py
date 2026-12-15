import os
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import httpx
import pytest

BASE_URL = os.getenv("LIVE_API_URL")


def login(email: str, password: str) -> httpx.Client:
    client = httpx.Client(base_url=BASE_URL, timeout=20)
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    response.raise_for_status()
    return client


def csrf(client: httpx.Client) -> dict[str, str]:
    return {"X-CSRF-Token": client.cookies["hr_csrf_token"]}


@pytest.mark.skipif(not BASE_URL, reason="requires LIVE_API_URL and running PostgreSQL stack")
@pytest.mark.live
def test_complete_non_ai_recruitment_flow() -> None:
    import pymupdf

    manager = login("mihai.ionescu@example.com", os.environ["DEMO_MANAGER_PASSWORD"])
    employee = login("victor.munteanu@example.com", os.environ["DEMO_EMPLOYEE_PASSWORD"])
    department = manager.get("/api/v1/departments?page_size=100").json()["items"][0]
    suffix = uuid4().hex[:8]
    vacancy_response = manager.post(
        "/api/v1/vacancies",
        headers=csrf(manager),
        json={
            "department_id": department["id"],
            "title": f"Live Test Engineer {suffix}",
            "responsibilities": ["Verify fictional workflows"],
            "required_skills": ["Testing"],
            "optional_skills": [],
            "employment_type": "Full-time",
            "work_format": "Hybrid",
            "location": "Chișinău",
            "description": "Fictional live acceptance vacancy",
            "status": "draft",
        },
    )
    vacancy_response.raise_for_status()
    vacancy = vacancy_response.json()
    manager.patch(
        f"/api/v1/vacancies/{vacancy['id']}",
        headers=csrf(manager),
        json={"status": "open"},
    ).raise_for_status()
    candidate_response = manager.post(
        "/api/v1/candidates",
        headers=csrf(manager),
        json={
            "name": f"Live Candidate {suffix}",
            "contact_email": f"candidate-{suffix}@example.com",
            "professional_facts": {"summary": "Manual fictional facts"},
            "processing_notice_accepted": True,
        },
    )
    candidate_response.raise_for_status()
    candidate = candidate_response.json()
    document = pymupdf.open()
    document.new_page().insert_text((72, 72), "Fictional professional CV text for testing")
    pdf = document.tobytes()
    document.close()
    uploaded = manager.post(
        f"/api/v1/candidates/{candidate['id']}/cv",
        headers=csrf(manager),
        files={"file": ("fictional-cv.pdf", pdf, "application/pdf")},
    )
    uploaded.raise_for_status()
    assert uploaded.json()["cv_filename"] == "fictional-cv.pdf"
    application_response = manager.post(
        "/api/v1/applications",
        headers=csrf(manager),
        json={"candidate_id": candidate["id"], "vacancy_id": vacancy["id"]},
    )
    application_response.raise_for_status()
    application = application_response.json()
    for stage in ("screening", "interview"):
        manager.patch(
            f"/api/v1/applications/{application['id']}/stage",
            headers=csrf(manager),
            json={"stage": stage},
        ).raise_for_status()
    manager.post(
        f"/api/v1/applications/{application['id']}/interviews",
        headers=csrf(manager),
        json={"scheduled_at": (datetime.now(UTC) + timedelta(days=2)).isoformat()},
    ).raise_for_status()
    manager.patch(
        f"/api/v1/applications/{application['id']}/stage",
        headers=csrf(manager),
        json={"stage": "offer"},
    ).raise_for_status()
    hired = manager.post(
        f"/api/v1/applications/{application['id']}/confirm-hire",
        headers=csrf(manager),
        json={
            "title": "Live Test Engineer",
            "start_date": (datetime.now(UTC) + timedelta(days=14)).isoformat(),
        },
    )
    hired.raise_for_status()
    assert hired.json()["onboarding_task_count"] == 3
    history = manager.get(f"/api/v1/applications/{application['id']}/history")
    history.raise_for_status()
    assert [event["to_stage"] for event in history.json()] == [
        "applied",
        "screening",
        "interview",
        "offer",
        "hired",
    ]
    tasks = manager.get("/api/v1/onboarding-tasks")
    tasks.raise_for_status()
    assert len([task for task in tasks.json() if task["application_id"] == application["id"]]) == 3
    assert employee.get("/api/v1/vacancies").status_code == 403
