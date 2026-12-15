from __future__ import annotations

import enum
from datetime import date, datetime
from uuid import UUID

from sqlalchemy import Boolean, Date, DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.models.foundation import Employee, User, enum_values


class OffboardingStatus(str, enum.Enum):
    OPEN = "open"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TaskStatus(str, enum.Enum):
    TODO = "todo"
    IN_PROGRESS = "in_progress"
    DONE = "done"
    WAIVED = "waived"


class Offboarding(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "offboardings"
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    initiated_by: Mapped[UUID] = mapped_column(ForeignKey("users.id"))
    last_working_day: Mapped[date] = mapped_column(Date)
    restricted_reason: Mapped[str | None] = mapped_column(Text)
    status: Mapped[OffboardingStatus] = mapped_column(
        Enum(OffboardingStatus, name="offboarding_status", values_callable=enum_values), index=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    employee: Mapped[Employee] = relationship()
    tasks: Mapped[list[WorkflowTask]] = relationship(
        back_populates="offboarding", order_by="WorkflowTask.due_date"
    )

    @property
    def employee_name(self) -> str:
        return self.employee.name

    @property
    def employee_title(self) -> str:
        return self.employee.title

    @property
    def department_name(self) -> str:
        return self.employee.department.name


class WorkflowTask(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "workflow_tasks"
    workflow_type: Mapped[str] = mapped_column(String(40))
    employee_id: Mapped[UUID] = mapped_column(ForeignKey("employees.id"), index=True)
    offboarding_id: Mapped[UUID] = mapped_column(ForeignKey("offboardings.id"), index=True)
    assignee_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    due_date: Mapped[date] = mapped_column(Date)
    mandatory: Mapped[bool] = mapped_column(Boolean)
    security_task: Mapped[bool] = mapped_column(Boolean, default=False)
    status: Mapped[TaskStatus] = mapped_column(
        Enum(TaskStatus, name="task_status", values_callable=enum_values), index=True
    )
    waiver_reason: Mapped[str | None] = mapped_column(Text)
    notes: Mapped[str | None] = mapped_column(Text)
    assignee: Mapped[User] = relationship()
    offboarding: Mapped[Offboarding] = relationship(back_populates="tasks")
    __table_args__ = (
        UniqueConstraint("offboarding_id", "title", name="uq_offboarding_task_title"),
    )

    @property
    def assignee_email(self) -> str:
        return self.assignee.email
