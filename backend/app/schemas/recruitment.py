from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import ApplicationStage, InterviewStatus, OnboardingTaskStatus, VacancyStatus


class VacancyInput(BaseModel):
    department_id: UUID
    title: str = Field(min_length=2, max_length=160)
    responsibilities: list[str] = Field(min_length=1)
    required_skills: list[str] = Field(default_factory=list)
    optional_skills: list[str] = Field(default_factory=list)
    employment_type: str = Field(min_length=2, max_length=80)
    work_format: str = Field(min_length=2, max_length=80)
    location: str = Field(min_length=2, max_length=160)
    description: str = Field(min_length=2, max_length=10000)
    status: VacancyStatus = VacancyStatus.DRAFT


class VacancyPatch(BaseModel):
    title: str | None = Field(default=None, min_length=2, max_length=160)
    status: VacancyStatus | None = None
    description: str | None = Field(default=None, min_length=2, max_length=10000)


class VacancyRead(VacancyInput):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    owner_id: UUID
    department_name: str
    created_at: datetime


class CandidateInput(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    contact_email: EmailStr
    professional_facts: dict = Field(default_factory=dict)
    processing_notice_accepted: bool


class CandidateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    contact_email: EmailStr
    cv_filename: str | None
    professional_facts: dict
    created_at: datetime


class ApplicationInput(BaseModel):
    candidate_id: UUID
    vacancy_id: UUID
    notes: str | None = Field(default=None, max_length=5000)


class ApplicationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    candidate_id: UUID
    candidate_name: str
    vacancy_id: UUID
    vacancy_title: str
    stage: ApplicationStage
    notes: str | None
    hired_employee_id: UUID | None
    created_at: datetime


class StageInput(BaseModel):
    stage: ApplicationStage
    note: str | None = Field(default=None, max_length=2000)


class InterviewInput(BaseModel):
    scheduled_at: datetime
    notes: str | None = Field(default=None, max_length=5000)


class InterviewRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    application_id: UUID
    scheduled_at: datetime
    notes: str | None
    status: InterviewStatus


class HireInput(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    start_date: datetime


class HireResult(BaseModel):
    employee_id: UUID
    onboarding_task_count: int


class ApplicationEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    application_id: UUID
    from_stage: ApplicationStage | None
    to_stage: ApplicationStage
    note: str | None
    created_at: datetime


class OnboardingTaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    employee_id: UUID
    application_id: UUID
    title: str
    status: OnboardingTaskStatus
