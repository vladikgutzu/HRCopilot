from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request
from sqlalchemy import func, select

from app.ai.provider import get_provider
from app.api.dependencies import AppSettings, CsrfAuth, CurrentAuth, Db
from app.api.routes.foundation import dashboard
from app.api.routes.recruitment import candidate_query, vacancy_query
from app.core.rate_limit import check_rate
from app.models import (
    AIConversation,
    AIMessage,
    Candidate,
    Offboarding,
    UserRole,
    Vacancy,
    WorkflowTask,
)
from app.schemas.ai import (
    AIOutput,
    AIStatus,
    ChatInput,
    ChatOutput,
    CVExtractInput,
    CVFacts,
    DraftInput,
)

router = APIRouter(tags=["ai"])


@router.get("/ai/status", response_model=AIStatus)
def status(auth: CurrentAuth, settings: AppSettings):
    return AIStatus(mode=settings.ai_mode, live_configured=bool(settings.openai_api_key))


@router.post("/ai/drafts", response_model=AIOutput)
def draft(payload: DraftInput, request: Request, auth: CsrfAuth, settings: AppSettings):
    check_rate(request, "ai", 20)
    if auth.user.role == UserRole.EMPLOYEE:
        raise HTTPException(403, "AI drafting is restricted to recruiters/managers")
    provider = get_provider(settings)
    return AIOutput(
        mode=provider.mode, content=provider.draft(payload.kind, payload.context, payload.locale)
    )


@router.post("/ai/candidates/{candidate_id}/extract", response_model=CVFacts)
def extract_candidate(
    candidate_id: UUID, payload: CVExtractInput, auth: CsrfAuth, db: Db, settings: AppSettings
):
    if not payload.confirmed_notice:
        raise HTTPException(422, "Explicit provider processing confirmation is required")
    candidate = db.scalar(
        candidate_query(auth).where(Candidate.id == candidate_id).with_for_update()
    )
    vacancy = db.scalar(vacancy_query(auth).where(Vacancy.id == payload.vacancy_id))
    if not candidate or not vacancy:
        raise HTTPException(404, "Candidate or vacancy not found")
    if not candidate.cv_text:
        raise HTTPException(409, "A text PDF CV is required before extraction")
    facts = get_provider(settings).extract(candidate.cv_text, vacancy.required_skills)
    candidate.professional_facts = facts.model_dump()
    db.commit()
    return facts


def tool_context(auth: CurrentAuth, db: Db, message: str) -> tuple[dict, list[str]]:
    context = {}
    calls = []
    lower = message.lower()
    if any(word in lower for word in ("dashboard", "rezumat", "summary", "angaja")):
        summary = dashboard(auth, db)
        context["dashboard"] = summary.model_dump(mode="json")
        calls.append("get_dashboard_summary")
    if any(word in lower for word in ("vacan", "vacanc")) and auth.user.role != UserRole.EMPLOYEE:
        query = vacancy_query(auth)
        context["vacancies"] = {
            "count": db.scalar(select(func.count()).select_from(query.subquery())) or 0
        }
        calls.append("get_vacancies")
    if (
        any(word in lower for word in ("plecare", "offboard", "sarcin"))
        and auth.user.role != UserRole.EMPLOYEE
    ):
        query = select(WorkflowTask).join(Offboarding)
        if auth.user.role == UserRole.MANAGER:
            query = query.where(
                Offboarding.employee.has(department_id=auth.user.employee.department_id)
            )
        context["offboarding_tasks"] = {
            "open": len(
                db.scalars(query.where(WorkflowTask.status.in_(["todo", "in_progress"]))).all()
            )
        }
        calls.append("get_offboarding_tasks")
    return context, calls[:5]


@router.post("/ai/chat", response_model=ChatOutput)
def chat(payload: ChatInput, request: Request, auth: CsrfAuth, db: Db, settings: AppSettings):
    check_rate(request, "ai", 20)
    conversation = None
    if payload.conversation_id:
        conversation = db.scalar(
            select(AIConversation).where(
                AIConversation.id == payload.conversation_id,
                AIConversation.owner_id == auth.user.id,
            )
        )
        if not conversation:
            raise HTTPException(404, "Conversation not found")
    if not conversation:
        conversation = AIConversation(owner_id=auth.user.id, locale=payload.locale)
        db.add(conversation)
        db.flush()
    context, calls = tool_context(auth, db, payload.message)
    provider = get_provider(settings)
    answer = provider.answer(payload.message, context, payload.locale)
    now = datetime.now(UTC)
    db.add_all(
        [
            AIMessage(
                conversation_id=conversation.id,
                role="user",
                content=payload.message,
                safe_tool_metadata={},
                created_at=now,
            ),
            AIMessage(
                conversation_id=conversation.id,
                role="assistant",
                content=answer,
                safe_tool_metadata={"tools": calls},
                created_at=now,
            ),
        ]
    )
    db.commit()
    return ChatOutput(
        conversation_id=conversation.id, mode=provider.mode, content=answer, tool_calls=calls
    )
