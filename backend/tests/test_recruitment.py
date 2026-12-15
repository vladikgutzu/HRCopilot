from datetime import UTC, date, datetime

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import (
    Application,
    ApplicationEvent,
    ApplicationStage,
    Candidate,
    Department,
    OnboardingTask,
    User,
    UserRole,
    Vacancy,
    VacancyStatus,
)
from app.models.base import Base
from app.services.recruitment import confirm_hire, extract_pdf_text, transition_application


@pytest.fixture
def recruitment_db():
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        department = Department(name="Recruitment Test", min_available=1)
        actor = User(
            email="recruiter@example.com",
            password_hash="not-a-real-password",
            role=UserRole.ADMIN,
            active=True,
        )
        db.add_all([department, actor])
        db.flush()
        vacancy = Vacancy(
            department_id=department.id,
            owner_id=actor.id,
            title="QA Engineer",
            responsibilities=["Test product"],
            required_skills=["Testing"],
            optional_skills=[],
            employment_type="Full-time",
            work_format="Hybrid",
            location="Fictional City",
            description="Fictional vacancy",
            status=VacancyStatus.OPEN,
        )
        candidate = Candidate(
            name="Fictional Candidate",
            contact_email="candidate@example.com",
            created_by_id=actor.id,
            professional_facts={},
            processing_notice_accepted_at=datetime.now(UTC),
        )
        db.add_all([vacancy, candidate])
        db.flush()
        application = Application(
            candidate_id=candidate.id,
            vacancy_id=vacancy.id,
            stage=ApplicationStage.APPLIED,
        )
        db.add(application)
        db.commit()
        yield db, actor, application


def test_stage_history_and_transactional_idempotent_hire(recruitment_db) -> None:
    db, actor, application = recruitment_db
    for stage in (
        ApplicationStage.SCREENING,
        ApplicationStage.INTERVIEW,
        ApplicationStage.OFFER,
    ):
        transition_application(db, application, stage, actor.id, None)
    employee, count = confirm_hire(db, application, actor.id, "QA Engineer", date(2027, 2, 1))
    db.commit()
    same_employee, repeated_count = confirm_hire(
        db, application, actor.id, "QA Engineer", date(2027, 2, 1)
    )
    assert same_employee.id == employee.id
    assert count == 3
    assert repeated_count == 0
    assert len(db.scalars(select(OnboardingTask)).all()) == 3
    assert len(db.scalars(select(ApplicationEvent)).all()) == 4


def test_invalid_stage_and_non_pdf_are_rejected(recruitment_db) -> None:
    db, actor, application = recruitment_db
    with pytest.raises(HTTPException) as transition_error:
        transition_application(db, application, ApplicationStage.OFFER, actor.id, None)
    assert transition_error.value.status_code == 409
    with pytest.raises(HTTPException) as pdf_error:
        extract_pdf_text(b"not a pdf")
    assert pdf_error.value.status_code == 422
