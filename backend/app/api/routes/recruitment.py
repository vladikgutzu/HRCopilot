from contextlib import suppress
from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import FileResponse
from sqlalchemy import or_, select

from app.api.dependencies import AdminCsrfAuth, AppSettings, CsrfAuth, CurrentAuth, Db
from app.models import (
    Application,
    ApplicationEvent,
    ApplicationStage,
    Candidate,
    Department,
    Interview,
    OnboardingTask,
    UserRole,
    Vacancy,
    VacancyStatus,
)
from app.schemas.governance import ConfirmAction
from app.schemas.recruitment import (
    ApplicationEventRead,
    ApplicationInput,
    ApplicationRead,
    CandidateInput,
    CandidateRead,
    HireInput,
    HireResult,
    InterviewInput,
    InterviewRead,
    OnboardingTaskRead,
    StageInput,
    VacancyInput,
    VacancyPatch,
    VacancyRead,
)
from app.services.audit import record_audit
from app.services.notification import notify
from app.services.recruitment import (
    confirm_hire,
    cv_path,
    extract_pdf_text,
    schedule_interview,
    store_cv,
    transition_application,
)

router = APIRouter(tags=["recruitment"])


def ensure_recruiter(auth: CurrentAuth) -> None:
    if auth.user.role not in {UserRole.ADMIN, UserRole.MANAGER}:
        raise HTTPException(403, "Recruitment access denied")


def vacancy_query(auth: CurrentAuth):
    ensure_recruiter(auth)
    query = select(Vacancy)
    if auth.user.role == UserRole.ADMIN:
        return query
    if not auth.user.employee:
        return query.where(False)
    return query.where(
        or_(
            Vacancy.owner_id == auth.user.id,
            Vacancy.department_id == auth.user.employee.department_id,
        )
    )


def candidate_query(auth: CurrentAuth):
    ensure_recruiter(auth)
    query = select(Candidate)
    if auth.user.role == UserRole.ADMIN:
        return query
    accessible_vacancies = vacancy_query(auth).with_only_columns(Vacancy.id)
    linked_candidates = select(Application.candidate_id).where(
        Application.vacancy_id.in_(accessible_vacancies)
    )
    return query.where(
        or_(Candidate.created_by_id == auth.user.id, Candidate.id.in_(linked_candidates))
    )


def application_query(auth: CurrentAuth):
    ensure_recruiter(auth)
    return select(Application).where(
        Application.vacancy_id.in_(vacancy_query(auth).with_only_columns(Vacancy.id))
    )


@router.get("/vacancies", response_model=list[VacancyRead])
def list_vacancies(auth: CurrentAuth, db: Db):
    return list(db.scalars(vacancy_query(auth).order_by(Vacancy.created_at.desc())).all())


@router.post("/vacancies", response_model=VacancyRead)
def create_vacancy(payload: VacancyInput, auth: CsrfAuth, db: Db):
    ensure_recruiter(auth)
    if not db.get(Department, payload.department_id):
        raise HTTPException(422, "Department not found")
    if auth.user.role == UserRole.MANAGER and (
        not auth.user.employee or payload.department_id != auth.user.employee.department_id
    ):
        raise HTTPException(403, "Managers can create vacancies only for their department")
    vacancy = Vacancy(owner_id=auth.user.id, **payload.model_dump())
    db.add(vacancy)
    db.flush()
    record_audit(
        db,
        action="vacancy.created",
        entity_type="vacancy",
        actor_id=auth.user.id,
        entity_id=vacancy.id,
    )
    db.commit()
    db.refresh(vacancy)
    return vacancy


@router.patch("/vacancies/{vacancy_id}", response_model=VacancyRead)
def update_vacancy(vacancy_id: UUID, payload: VacancyPatch, auth: CsrfAuth, db: Db):
    vacancy = db.scalar(vacancy_query(auth).where(Vacancy.id == vacancy_id).with_for_update())
    if not vacancy:
        raise HTTPException(404, "Vacancy not found")
    for key, value in payload.model_dump(exclude_none=True).items():
        setattr(vacancy, key, value)
    db.commit()
    db.refresh(vacancy)
    return vacancy


@router.get("/candidates", response_model=list[CandidateRead])
def list_candidates(auth: CurrentAuth, db: Db):
    return list(db.scalars(candidate_query(auth).order_by(Candidate.created_at.desc())).all())


@router.post("/candidates", response_model=CandidateRead)
def create_candidate(payload: CandidateInput, auth: CsrfAuth, db: Db):
    ensure_recruiter(auth)
    if not payload.processing_notice_accepted:
        raise HTTPException(422, "Candidate processing notice confirmation is required")
    candidate = Candidate(
        name=payload.name,
        contact_email=str(payload.contact_email),
        created_by_id=auth.user.id,
        professional_facts=payload.professional_facts,
        processing_notice_accepted_at=datetime.now(UTC),
    )
    db.add(candidate)
    db.commit()
    db.refresh(candidate)
    return candidate


@router.post("/candidates/{candidate_id}/cv", response_model=CandidateRead)
async def upload_cv(
    candidate_id: UUID, request: Request, auth: CsrfAuth, db: Db, settings: AppSettings
):
    candidate = db.scalar(
        candidate_query(auth).where(Candidate.id == candidate_id).with_for_update()
    )
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    form = await request.form()
    upload = form.get("file")
    if upload is None or not hasattr(upload, "read"):
        raise HTTPException(422, "PDF file field is required")
    if getattr(upload, "content_type", None) != "application/pdf":
        raise HTTPException(422, "Only application/pdf uploads are accepted")
    content = await upload.read(settings.max_cv_bytes + 1)
    if len(content) > settings.max_cv_bytes:
        raise HTTPException(413, "CV exceeds the configured 10 MB limit")
    text = extract_pdf_text(content)
    candidate.protected_cv_key = store_cv(content, settings.upload_dir)
    candidate.cv_filename = getattr(upload, "filename", None) or "cv.pdf"
    candidate.cv_text = text
    record_audit(
        db,
        action="candidate.cv_uploaded",
        entity_type="candidate",
        actor_id=auth.user.id,
        entity_id=candidate.id,
    )
    db.commit()
    db.refresh(candidate)
    return candidate


@router.get("/candidates/{candidate_id}/cv")
def download_cv(candidate_id: UUID, auth: CurrentAuth, db: Db, settings: AppSettings):
    candidate = db.scalar(candidate_query(auth).where(Candidate.id == candidate_id))
    if not candidate or not candidate.protected_cv_key:
        raise HTTPException(404, "CV not found")
    record_audit(
        db,
        action="candidate.cv_accessed",
        entity_type="candidate",
        actor_id=auth.user.id,
        entity_id=candidate.id,
    )
    db.commit()
    return FileResponse(
        cv_path(candidate.protected_cv_key, settings.upload_dir),
        media_type="application/pdf",
        filename=candidate.cv_filename or "cv.pdf",
    )


@router.post("/candidates/{candidate_id}/anonymize", response_model=CandidateRead)
def anonymize_candidate(
    candidate_id: UUID, payload: ConfirmAction, admin: AdminCsrfAuth, db: Db, settings: AppSettings
):
    if not payload.confirmed:
        raise HTTPException(422, "Explicit confirmation is required")
    candidate = db.get(Candidate, candidate_id)
    if not candidate:
        raise HTTPException(404, "Candidate not found")
    if candidate.protected_cv_key:
        with suppress(HTTPException):
            cv_path(candidate.protected_cv_key, settings.upload_dir).unlink()
    token = str(candidate.id)
    candidate.name = "Anonymized candidate"
    candidate.contact_email = f"anonymized-{token}@example.com"
    candidate.protected_cv_key = None
    candidate.cv_filename = None
    candidate.cv_text = None
    candidate.professional_facts = {}
    record_audit(
        db,
        action="candidate.anonymized",
        entity_type="candidate",
        actor_id=admin.user.id,
        entity_id=candidate.id,
    )
    db.commit()
    db.refresh(candidate)
    return candidate


@router.get("/applications", response_model=list[ApplicationRead])
def list_applications(auth: CurrentAuth, db: Db):
    return list(db.scalars(application_query(auth).order_by(Application.created_at.desc())).all())


@router.get("/applications/{application_id}/history", response_model=list[ApplicationEventRead])
def application_history(application_id: UUID, auth: CurrentAuth, db: Db):
    if not db.scalar(application_query(auth).where(Application.id == application_id)):
        raise HTTPException(404, "Application not found")
    return list(
        db.scalars(
            select(ApplicationEvent)
            .where(ApplicationEvent.application_id == application_id)
            .order_by(ApplicationEvent.created_at)
        ).all()
    )


@router.get("/onboarding-tasks", response_model=list[OnboardingTaskRead])
def list_onboarding_tasks(auth: CurrentAuth, db: Db):
    accessible = application_query(auth).with_only_columns(Application.id)
    return list(
        db.scalars(
            select(OnboardingTask)
            .where(OnboardingTask.application_id.in_(accessible))
            .order_by(OnboardingTask.created_at)
        ).all()
    )


@router.post("/applications", response_model=ApplicationRead)
def create_application(payload: ApplicationInput, auth: CsrfAuth, db: Db):
    vacancy = db.scalar(vacancy_query(auth).where(Vacancy.id == payload.vacancy_id))
    candidate = db.scalar(candidate_query(auth).where(Candidate.id == payload.candidate_id))
    if not vacancy or not candidate:
        raise HTTPException(404, "Vacancy or candidate not found")
    if vacancy.status != VacancyStatus.OPEN:
        raise HTTPException(409, "New applications require an open vacancy")
    if db.scalar(
        select(Application.id).where(
            Application.candidate_id == candidate.id, Application.vacancy_id == vacancy.id
        )
    ):
        raise HTTPException(409, "Candidate already applied to this vacancy")
    application = Application(
        candidate_id=candidate.id,
        vacancy_id=vacancy.id,
        stage=ApplicationStage.APPLIED,
        notes=payload.notes,
    )
    db.add(application)
    db.flush()
    db.add(
        ApplicationEvent(
            application_id=application.id,
            actor_id=auth.user.id,
            from_stage=None,
            to_stage=ApplicationStage.APPLIED,
            note="Application created",
            created_at=datetime.now(UTC),
        )
    )
    notify(
        db,
        vacancy.owner_id,
        "application_created",
        "application.created",
        "application",
        application.id,
        f"application-created:{application.id}",
    )
    db.commit()
    db.refresh(application)
    return application


@router.patch("/applications/{application_id}/stage", response_model=ApplicationRead)
def change_stage(application_id: UUID, payload: StageInput, auth: CsrfAuth, db: Db):
    application = db.scalar(
        application_query(auth).where(Application.id == application_id).with_for_update()
    )
    if not application:
        raise HTTPException(404, "Application not found")
    transition_application(db, application, payload.stage, auth.user.id, payload.note)
    record_audit(
        db,
        action="application.stage_changed",
        entity_type="application",
        actor_id=auth.user.id,
        entity_id=application.id,
        metadata={"stage": payload.stage.value},
    )
    db.commit()
    db.refresh(application)
    return application


@router.post("/applications/{application_id}/interviews", response_model=InterviewRead)
def create_interview(application_id: UUID, payload: InterviewInput, auth: CsrfAuth, db: Db):
    application = db.scalar(application_query(auth).where(Application.id == application_id))
    if not application:
        raise HTTPException(404, "Application not found")
    interview = schedule_interview(db, application.id, payload.scheduled_at, payload.notes)
    db.commit()
    db.refresh(interview)
    return interview


@router.get("/applications/{application_id}/interviews", response_model=list[InterviewRead])
def list_interviews(application_id: UUID, auth: CurrentAuth, db: Db):
    if not db.scalar(application_query(auth).where(Application.id == application_id)):
        raise HTTPException(404, "Application not found")
    return list(
        db.scalars(select(Interview).where(Interview.application_id == application_id)).all()
    )


@router.post("/applications/{application_id}/confirm-hire", response_model=HireResult)
def hire(application_id: UUID, payload: HireInput, auth: CsrfAuth, db: Db):
    application = db.scalar(
        application_query(auth).where(Application.id == application_id).with_for_update()
    )
    if not application:
        raise HTTPException(404, "Application not found")
    employee, task_count = confirm_hire(
        db, application, auth.user.id, payload.title, payload.start_date.date()
    )
    record_audit(
        db,
        action="application.hire_confirmed",
        entity_type="application",
        actor_id=auth.user.id,
        entity_id=application.id,
    )
    db.commit()
    return HireResult(employee_id=employee.id, onboarding_task_count=task_count)
