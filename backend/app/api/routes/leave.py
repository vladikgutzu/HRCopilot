from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import func, select

from app.api.dependencies import CsrfAuth, CurrentAuth, Db
from app.models import (
    Department,
    Employee,
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    User,
    UserRole,
)
from app.schemas.leave import (
    Decision,
    LeaveInput,
    LeavePage,
    LeavePreview,
    LeaveRead,
    LeaveTypeRead,
)
from app.services.leave import approve, cancel, preview, used_days
from app.services.notification import notify

router = APIRouter(tags=["leave"])


def scoped(auth: CurrentAuth):
    q = select(LeaveRequest)
    if auth.user.role == UserRole.ADMIN:
        return q
    if not auth.user.employee:
        return q.where(False)
    if auth.user.role == UserRole.MANAGER:
        from app.models import Employee

        return q.join(Employee, Employee.id == LeaveRequest.employee_id).where(
            Employee.department_id == auth.user.employee.department_id
        )
    return q.where(LeaveRequest.employee_id == auth.user.employee_id)


@router.get("/leave-types", response_model=list[LeaveTypeRead])
def types(_auth: CurrentAuth, db: Db):
    return list(db.scalars(select(LeaveType).where(LeaveType.active.is_(True))).all())


@router.get("/leave-balances")
def balances(auth: CurrentAuth, db: Db):
    query = select(LeaveBalance)
    if auth.user.role != UserRole.ADMIN:
        if not auth.user.employee:
            return []
        if auth.user.role == UserRole.MANAGER:
            from app.models import Employee

            query = query.join(Employee).where(
                Employee.department_id == auth.user.employee.department_id
            )
        else:
            query = query.where(LeaveBalance.employee_id == auth.user.employee_id)
    return [
        {
            "employee_id": str(x.employee_id),
            "year": x.year,
            "initial_days": x.initial_days,
            "remaining_days": x.initial_days - used_days(db, x.id),
        }
        for x in db.scalars(query).all()
    ]


@router.get("/leave-calendar", response_model=LeavePage)
def calendar(auth: CurrentAuth, db: Db):
    q = scoped(auth).where(LeaveRequest.status == LeaveStatus.APPROVED)
    items = list(db.scalars(q.order_by(LeaveRequest.start_date)).all())
    return LeavePage(items=items, total=len(items))


@router.post("/leave-requests/preview", response_model=LeavePreview)
def preview_route(payload: LeaveInput, auth: CurrentAuth, db: Db):
    if not auth.user.employee_id:
        raise HTTPException(422, "Employee profile required")
    return preview(db, auth.user.employee_id, payload.type_id, payload.start_date, payload.end_date)


@router.get("/leave-requests", response_model=LeavePage)
def list_requests(auth: CurrentAuth, db: Db):
    q = scoped(auth)
    return LeavePage(
        items=list(db.scalars(q.order_by(LeaveRequest.created_at.desc())).all()),
        total=db.scalar(select(func.count()).select_from(q.subquery())) or 0,
    )


@router.post("/leave-requests", response_model=LeaveRead)
def create_request(payload: LeaveInput, auth: CsrfAuth, db: Db):
    if not auth.user.employee_id:
        raise HTTPException(422, "Employee profile required")
    p = preview(db, auth.user.employee_id, payload.type_id, payload.start_date, payload.end_date)
    if p["overlap"]:
        raise HTTPException(409, "Overlapping active leave request")
    if p["projected_balance"] < 0:
        raise HTTPException(409, "Insufficient leave balance")
    item = LeaveRequest(
        employee_id=auth.user.employee_id,
        type_id=payload.type_id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        chargeable_days=p["chargeable_days"],
        status=LeaveStatus.PENDING,
        note=payload.note,
    )
    db.add(item)
    db.flush()
    employee = db.get(Employee, auth.user.employee_id)
    department = db.get(Department, employee.department_id)
    if department.manager_id:
        notify(
            db,
            department.manager_id,
            "leave_requested",
            "leave.requested",
            "leave_request",
            item.id,
            f"leave-requested:{item.id}",
        )
    db.commit()
    db.refresh(item)
    return item


@router.post("/leave-requests/{request_id}/approve", response_model=LeaveRead)
def approve_route(request_id: UUID, payload: Decision, auth: CsrfAuth, db: Db):
    item = db.scalar(scoped(auth).where(LeaveRequest.id == request_id).with_for_update())
    if not item or auth.user.role == UserRole.EMPLOYEE:
        raise HTTPException(404, "Leave request not found")
    if item.status != LeaveStatus.PENDING:
        raise HTTPException(409, "Request is not pending")
    check = preview(db, item.employee_id, item.type_id, item.start_date, item.end_date)
    if check["coverage_warning"] and not payload.coverage_override_reason:
        raise HTTPException(409, "Coverage warning requires override reason")
    approve(db, item, auth.user.id, payload.coverage_override_reason)
    employee_user = db.scalar(select(User).where(User.employee_id == item.employee_id))
    if employee_user:
        notify(
            db,
            employee_user.id,
            "leave_decided",
            "leave.approved",
            "leave_request",
            item.id,
            f"leave-approved:{item.id}",
        )
    db.commit()
    db.refresh(item)
    return item


@router.post("/leave-requests/{request_id}/reject", response_model=LeaveRead)
def reject(request_id: UUID, payload: Decision, auth: CsrfAuth, db: Db):
    if not payload.reason:
        raise HTTPException(422, "Rejection reason required")
    item = db.scalar(scoped(auth).where(LeaveRequest.id == request_id).with_for_update())
    if not item or auth.user.role == UserRole.EMPLOYEE:
        raise HTTPException(404, "Leave request not found")
    item.status = LeaveStatus.REJECTED
    item.decision_reason = payload.reason
    item.approver_id = auth.user.id
    employee_user = db.scalar(select(User).where(User.employee_id == item.employee_id))
    if employee_user:
        notify(
            db,
            employee_user.id,
            "leave_decided",
            "leave.rejected",
            "leave_request",
            item.id,
            f"leave-rejected:{item.id}",
        )
    db.commit()
    db.refresh(item)
    return item


@router.post("/leave-requests/{request_id}/cancel", response_model=LeaveRead)
def cancel_route(request_id: UUID, auth: CsrfAuth, db: Db):
    item = db.scalar(scoped(auth).where(LeaveRequest.id == request_id).with_for_update())
    if not item:
        raise HTTPException(404, "Leave request not found")
    if item.status == LeaveStatus.APPROVED and auth.user.role == UserRole.EMPLOYEE:
        item.cancellation_requested = True
        db.commit()
        db.refresh(item)
        return item
    cancel(db, item)
    item.cancellation_requested = False
    db.commit()
    db.refresh(item)
    return item
