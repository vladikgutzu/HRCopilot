from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import EmployeeStatus, UserRole


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=256)


class UserSummary(ORMModel):
    id: UUID
    email: EmailStr
    role: UserRole
    employee_id: UUID | None
    active: bool


class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    min_available: int = Field(default=1, ge=0, le=10000)


class DepartmentRead(ORMModel):
    id: UUID
    name: str
    manager_id: UUID | None
    min_available: int


class EmployeeRead(ORMModel):
    id: UUID
    name: str
    work_email: EmailStr
    department_id: UUID
    title: str
    status: EmployeeStatus
    start_date: date
    end_date: date | None


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=256)
    role: UserRole
    employee_id: UUID | None = None


class UserPage(BaseModel):
    items: list[UserSummary]
    total: int
    page: int
    page_size: int


class DepartmentPage(BaseModel):
    items: list[DepartmentRead]
    total: int
    page: int
    page_size: int


class EmployeePage(BaseModel):
    items: list[EmployeeRead]
    total: int
    page: int
    page_size: int


class DashboardSummary(BaseModel):
    role: UserRole
    active_staff: int
    department_count: int
    employee_name: str | None
    own_title: str | None
    active_vacancies: int
    applications: int
    pending_leave: int
    upcoming_absences: int
    open_offboardings: int
    overdue_tasks: int
