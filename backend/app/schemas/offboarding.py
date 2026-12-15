from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import OffboardingStatus, TaskStatus


class OffboardingInput(BaseModel):
    employee_id: UUID
    last_working_day: date
    restricted_reason: str | None = Field(default=None, max_length=2000)


class TaskRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    assignee_id: UUID
    assignee_email: str
    title: str
    due_date: date
    mandatory: bool
    security_task: bool
    status: TaskStatus
    waiver_reason: str | None
    notes: str | None


class OffboardingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    employee_id: UUID
    employee_name: str
    employee_title: str
    department_name: str
    last_working_day: date
    restricted_reason: str | None
    status: OffboardingStatus
    created_at: datetime
    tasks: list[TaskRead] = []


class TaskPatch(BaseModel):
    status: TaskStatus
    waiver_reason: str | None = Field(default=None, max_length=1000)
    notes: str | None = Field(default=None, max_length=2000)


class Confirmation(BaseModel):
    confirmed: bool
