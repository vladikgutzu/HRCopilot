from datetime import UTC, date, datetime, timedelta
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import (
    Department,
    Employee,
    EmployeeStatus,
    Holiday,
    LeaveBalance,
    LeaveLedger,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    LedgerOperation,
)

ACTIVE = (LeaveStatus.PENDING, LeaveStatus.APPROVED)


def working_days(db: Session, start: date, end: date) -> int:
    if end < start or start.year != end.year:
        raise HTTPException(422, "Leave dates must be ordered and within one calendar year")
    holidays = set(db.scalars(select(Holiday.date).where(Holiday.date.between(start, end))).all())
    return sum(
        1
        for i in range((end - start).days + 1)
        if (day := start + timedelta(days=i)).weekday() < 5 and day not in holidays
    )


def used_days(db: Session, balance_id: UUID) -> int:
    return -(
        db.scalar(
            select(func.coalesce(func.sum(LeaveLedger.delta), 0)).where(
                LeaveLedger.balance_id == balance_id
            )
        )
        or 0
    )


def preview(db: Session, employee_id: UUID, type_id: UUID, start: date, end: date) -> dict:
    days = working_days(db, start, end)
    leave_type = db.get(LeaveType, type_id)
    if not leave_type or not leave_type.active:
        raise HTTPException(422, "Invalid leave type")
    if start < date.today():
        raise HTTPException(422, "Past leave dates are not allowed")
    if leave_type.consumes_balance and days == 0:
        raise HTTPException(422, "Annual leave must include a working day")
    overlap = (
        db.scalar(
            select(LeaveRequest.id).where(
                LeaveRequest.employee_id == employee_id,
                LeaveRequest.status.in_(ACTIVE),
                LeaveRequest.start_date <= end,
                LeaveRequest.end_date >= start,
            )
        )
        is not None
    )
    balance = db.scalar(
        select(LeaveBalance).where(
            LeaveBalance.employee_id == employee_id, LeaveBalance.year == start.year
        )
    )
    remaining = (balance.initial_days - used_days(db, balance.id)) if balance else 0
    employee = db.get(Employee, employee_id)
    department = db.get(Department, employee.department_id)
    staff = (
        db.scalar(
            select(func.count())
            .select_from(Employee)
            .where(
                Employee.department_id == employee.department_id,
                Employee.status == EmployeeStatus.ACTIVE,
            )
        )
        or 0
    )
    absent = (
        db.scalar(
            select(func.count(func.distinct(LeaveRequest.employee_id)))
            .select_from(LeaveRequest)
            .join(Employee, Employee.id == LeaveRequest.employee_id)
            .where(
                Employee.department_id == employee.department_id,
                LeaveRequest.status == LeaveStatus.APPROVED,
                LeaveRequest.start_date <= end,
                LeaveRequest.end_date >= start,
            )
        )
        or 0
    )
    projected = remaining - days if leave_type.consumes_balance else remaining
    blocking_reasons: list[str] = []
    if overlap:
        blocking_reasons.append("overlapping_leave")
    if projected < 0:
        blocking_reasons.append("insufficient_balance")
    return {
        "chargeable_days": days,
        "overlap": overlap,
        "remaining_balance": remaining,
        "projected_balance": projected,
        "coverage_warning": staff - (absent + 1) < department.min_available,
        "blocking_reasons": blocking_reasons,
    }


def approve(db: Session, request: LeaveRequest, actor_id: UUID, override: str | None) -> None:
    if request.employee_id == db.scalar(
        select(__import__("app.models", fromlist=["User"]).User.employee_id).where(
            __import__("app.models", fromlist=["User"]).User.id == actor_id
        )
    ):
        raise HTTPException(403, "Cannot approve own request")
    balance = db.scalar(
        select(LeaveBalance)
        .where(
            LeaveBalance.employee_id == request.employee_id,
            LeaveBalance.year == request.start_date.year,
        )
        .with_for_update()
    )
    leave_type = db.get(LeaveType, request.type_id)
    if leave_type.consumes_balance:
        if (
            not balance
            or balance.initial_days - used_days(db, balance.id) < request.chargeable_days
        ):
            raise HTTPException(409, "Insufficient leave balance")
        db.add(
            LeaveLedger(
                balance_id=balance.id,
                request_id=request.id,
                operation=LedgerOperation.CHARGE,
                delta=-request.chargeable_days,
                created_at=datetime.now(UTC),
            )
        )
    request.status = LeaveStatus.APPROVED
    request.approver_id = actor_id
    request.coverage_override_reason = override


def cancel(db: Session, request: LeaveRequest) -> None:
    if request.status == LeaveStatus.APPROVED:
        charge = db.scalar(
            select(LeaveLedger).where(
                LeaveLedger.request_id == request.id,
                LeaveLedger.operation == LedgerOperation.CHARGE,
            )
        )
        if charge and not db.scalar(
            select(LeaveLedger.id).where(
                LeaveLedger.request_id == request.id,
                LeaveLedger.operation == LedgerOperation.RESTORE,
            )
        ):
            db.add(
                LeaveLedger(
                    balance_id=charge.balance_id,
                    request_id=request.id,
                    operation=LedgerOperation.RESTORE,
                    delta=-charge.delta,
                    created_at=datetime.now(UTC),
                )
            )
    request.status = LeaveStatus.CANCELLED
