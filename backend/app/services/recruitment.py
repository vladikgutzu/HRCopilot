from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Application,
    ApplicationEvent,
    ApplicationStage,
    Employee,
    Interview,
    InterviewStatus,
    OnboardingTask,
    OnboardingTaskStatus,
)

ALLOWED_TRANSITIONS = {
    ApplicationStage.APPLIED: {
        ApplicationStage.SCREENING,
        ApplicationStage.REJECTED,
        ApplicationStage.WITHDRAWN,
    },
    ApplicationStage.SCREENING: {
        ApplicationStage.INTERVIEW,
        ApplicationStage.REJECTED,
        ApplicationStage.WITHDRAWN,
    },
    ApplicationStage.INTERVIEW: {
        ApplicationStage.OFFER,
        ApplicationStage.REJECTED,
        ApplicationStage.WITHDRAWN,
    },
    ApplicationStage.OFFER: {ApplicationStage.REJECTED, ApplicationStage.WITHDRAWN},
}
ONBOARDING_TITLES = (
    "Pregătire documente de angajare",
    "Pregătire echipament și acces",
    "Planificare introducere în echipă",
)


def extract_pdf_text(content: bytes) -> str:
    if not content.startswith(b"%PDF-"):
        raise HTTPException(422, "File signature is not a PDF")
    try:
        import pymupdf

        document = pymupdf.open(stream=content, filetype="pdf")
    except Exception as error:
        raise HTTPException(422, "PDF is damaged or unsupported") from error
    if document.needs_pass:
        document.close()
        raise HTTPException(422, "Encrypted PDFs are not supported; upload an unlocked PDF")
    text = "\n".join(page.get_text("text") for page in document).strip()
    document.close()
    if not text:
        raise HTTPException(
            422,
            "Scanned or empty PDFs are not supported; enter facts manually or upload a text PDF",
        )
    return text


def store_cv(content: bytes, upload_dir: str) -> str:
    directory = Path(upload_dir).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    key = f"{uuid4().hex}.pdf"
    target = (directory / key).resolve()
    if directory not in target.parents:
        raise HTTPException(500, "Invalid upload path")
    target.write_bytes(content)
    return key


def cv_path(key: str, upload_dir: str) -> Path:
    directory = Path(upload_dir).resolve()
    target = (directory / key).resolve()
    if directory not in target.parents or not target.is_file():
        raise HTTPException(404, "CV file not found")
    return target


def transition_application(
    db: Session, application: Application, stage: ApplicationStage, actor_id: UUID, note: str | None
) -> None:
    allowed = ALLOWED_TRANSITIONS.get(application.stage, set())
    if stage not in allowed:
        raise HTTPException(
            409, f"Cannot move application from {application.stage.value} to {stage.value}"
        )
    previous = application.stage
    application.stage = stage
    db.add(
        ApplicationEvent(
            application_id=application.id,
            actor_id=actor_id,
            from_stage=previous,
            to_stage=stage,
            note=note,
            created_at=datetime.now(UTC),
        )
    )


def confirm_hire(
    db: Session, application: Application, actor_id: UUID, title: str, start_date
) -> tuple[Employee, int]:
    if application.hired_employee_id:
        return db.get(Employee, application.hired_employee_id), 0
    if application.stage != ApplicationStage.OFFER:
        raise HTTPException(409, "Application must be in offer stage before hire confirmation")
    candidate = application.candidate
    if db.scalar(select(Employee.id).where(Employee.work_email == candidate.contact_email)):
        raise HTTPException(409, "An employee with this work email already exists")
    employee = Employee(
        name=candidate.name,
        work_email=candidate.contact_email,
        department_id=application.vacancy.department_id,
        title=title,
        start_date=start_date,
    )
    db.add(employee)
    db.flush()
    previous = application.stage
    application.stage = ApplicationStage.HIRED
    application.hired_employee_id = employee.id
    application.hired_at = datetime.now(UTC)
    db.add(
        ApplicationEvent(
            application_id=application.id,
            actor_id=actor_id,
            from_stage=previous,
            to_stage=ApplicationStage.HIRED,
            note="Explicit hire confirmation",
            created_at=datetime.now(UTC),
        )
    )
    for task_title in ONBOARDING_TITLES:
        db.add(
            OnboardingTask(
                employee_id=employee.id,
                application_id=application.id,
                title=task_title,
                status=OnboardingTaskStatus.OPEN,
            )
        )
    return employee, len(ONBOARDING_TITLES)


def schedule_interview(
    db: Session, application_id: UUID, scheduled_at, notes: str | None
) -> Interview:
    interview = Interview(
        application_id=application_id,
        scheduled_at=scheduled_at,
        notes=notes,
        status=InterviewStatus.SCHEDULED,
    )
    db.add(interview)
    return interview
