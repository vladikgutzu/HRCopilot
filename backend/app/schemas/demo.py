from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel

from app.schemas.recruitment import ApplicationRead, CandidateRead


class IncomingCV(BaseModel):
    id: str
    source: Literal["email_demo", "rabota_md_demo", "linkedin_demo"]
    sender: str
    subject: str
    filename: str
    received_at: datetime
    status: Literal["unprocessed"]


class ProcessIncomingCV(BaseModel):
    vacancy_id: UUID
    confirmed_notice: bool


class ProcessIncomingResult(BaseModel):
    candidate: CandidateRead
    application: ApplicationRead
    ai_mode: Literal["mock", "live"]
    extracted_fact_count: int
