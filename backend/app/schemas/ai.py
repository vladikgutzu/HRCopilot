from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class EvidenceItem(BaseModel):
    name: str
    evidence: str


class ExperienceItem(BaseModel):
    title: str
    employer: str
    period: str
    evidence: str


class EducationItem(BaseModel):
    qualification: str
    evidence: str


class RequirementEvidence(BaseModel):
    requirement_id: str
    status: Literal["documented", "not_documented", "unclear"]
    evidence: str | None = None


class CVFacts(BaseModel):
    skills: list[EvidenceItem] = []
    experience: list[ExperienceItem] = []
    education: list[EducationItem] = []
    requirements: list[RequirementEvidence] = []
    uncertainties: list[str] = []


class CVExtractInput(BaseModel):
    vacancy_id: UUID
    confirmed_notice: bool


class DraftInput(BaseModel):
    kind: Literal["job_description", "interview_questions", "email", "offboarding_tasks"]
    context: dict = Field(default_factory=dict)
    locale: Literal["ro", "en"] = "ro"


class AIOutput(BaseModel):
    mode: Literal["mock", "live"]
    content: str
    editable: bool = True


class ChatInput(BaseModel):
    conversation_id: UUID | None = None
    message: str = Field(min_length=1, max_length=4000)
    locale: Literal["ro", "en"] = "ro"


class ChatOutput(BaseModel):
    conversation_id: UUID
    mode: Literal["mock", "live"]
    content: str
    tool_calls: list[str]


class AIStatus(BaseModel):
    mode: Literal["mock", "live"]
    live_configured: bool
