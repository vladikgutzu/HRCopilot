from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import LeaveStatus


class LeaveInput(BaseModel):
    type_id: UUID
    start_date: date
    end_date: date
    note: str | None = Field(default=None, max_length=1000)


class LeavePreview(BaseModel):
    chargeable_days: int
    overlap: bool
    remaining_balance: int
    projected_balance: int
    coverage_warning: bool
    blocking_reasons: list[str]


class LeaveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    employee_id: UUID
    type_id: UUID
    start_date: date
    end_date: date
    chargeable_days: int
    status: LeaveStatus
    note: str | None
    cancellation_requested: bool
    employee_name: str
    employee_email: str
    employee_title: str
    department_name: str
    leave_type_name: str
    decision_reason: str | None
    coverage_override_reason: str | None
    created_at: datetime


class LeavePage(BaseModel):
    items: list[LeaveRead]
    total: int


class Decision(BaseModel):
    reason: str | None = Field(default=None, max_length=1000)
    coverage_override_reason: str | None = Field(default=None, max_length=1000)


class LeaveTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    name: str
    consumes_balance: bool
