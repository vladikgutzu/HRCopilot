from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.foundation import Department, Employee, User, enum_values


class VacancyStatus(str, enum.Enum):
    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"


class ApplicationStage(str, enum.Enum):
    APPLIED = "applied"
    SCREENING = "screening"
    INTERVIEW = "interview"
    OFFER = "offer"
    HIRED = "hired"
    REJECTED = "rejected"
    WITHDRAWN = "withdrawn"


class InterviewStatus(str, enum.Enum):
    SCHEDULED = "scheduled"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class OnboardingTaskStatus(str, enum.Enum):
    OPEN = "open"
    DONE = "done"


class Vacancy(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "vacancies"
    department_id: Mapped[UUID] = mapped_column(ForeignKey("departments.id"), index=True)
    owner_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(160))
    responsibilities: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    required_skills: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    optional_skills: Mapped[list[str]] = mapped_column(JSON().with_variant(JSONB(), "postgresql"))
    employment_type: Mapped[str] = mapped_column(String(80))
    work_format: Mapped[str] = mapped_column(String(80))
    location: Mapped[str] = mapped_column(String(160))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[VacancyStatus] = mapped_column(
        Enum(VacancyStatus, name="vacancy_status", values_callable=enum_values), index=True
    )
    department: Mapped[Department] = relationship()
    owner: Mapped[User] = relationship()

    @property
    def department_name(self) -> str:
        return self.department.name


class Candidate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "candidates"
    name: Mapped[str] = mapped_column(String(160))
    contact_email: Mapped[str] = mapped_column(String(320), index=True)
    created_by_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    protected_cv_key: Mapped[str | None] = mapped_column(String(200), unique=True)
    cv_filename: Mapped[str | None] = mapped_column(String(255))
    cv_text: Mapped[str | None] = mapped_column(Text)
    professional_facts: Mapped[dict] = mapped_column(
        JSON().with_variant(JSONB(), "postgresql"), default=dict
    )
    processing_notice_accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Application(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "applications"
    candidate_id: Mapped[UUID] = mapped_column(ForeignKey("candidates.id"), index=True)
    vacancy_id: Mapped[UUID] = mapped_column(ForeignKey("vacancies.id"), index=True)
    stage: Mapped[ApplicationStage] = mapped_column(
        Enum(ApplicationStage, name="application_stage", values_callable=enum_values), index=True
    )
    notes: Mapped[str | None] = mapped_column(Text)
    hired_employee_id: Mapped[UUID | None] = mapped_column(ForeignKey("employees.id"), unique=True)
    hired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    candidate: Mapped[Candidate] = relationship()
    vacancy: Mapped[Vacancy] = relationship()
    hired_employee: Mapped[Employee | None] = relationship()
    __table_args__ = (
        UniqueConstraint("candidate_id", "vacancy_id", name="uq_application_candidate_vacancy"),
    )

    @property
    def candidate_name(self) -> str:
        return self.candidate.name

    @property
    def vacancy_title(self) -> str:
        return self.vacancy.title


class ApplicationEvent(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "application_events"
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    actor_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    from_stage: Mapped[ApplicationStage | None] = mapped_column(
        Enum(ApplicationStage, name="application_stage", values_callable=enum_values), nullable=True
    )
    to_stage: Mapped[ApplicationStage] = mapped_column(
        Enum(ApplicationStage, name="application_stage", values_callable=enum_values)
    )
    note: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Interview(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "interviews"
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[InterviewStatus] = mapped_column(
        Enum(InterviewStatus, name="interview_status", values_callable=enum_values)
    )


class OnboardingTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "onboarding_tasks"
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    application_id: Mapped[UUID] = mapped_column(ForeignKey("applications.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    status: Mapped[OnboardingTaskStatus] = mapped_column(
        Enum(OnboardingTaskStatus, name="onboarding_task_status", values_callable=enum_values)
    )
