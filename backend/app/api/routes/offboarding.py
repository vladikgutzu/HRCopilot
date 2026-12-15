from datetime import date
from uuid import UUID

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.dependencies import CsrfAuth, CurrentAuth, Db
from app.models import Employee, Offboarding, UserRole, WorkflowTask
from app.schemas.offboarding import (
    Confirmation,
    OffboardingInput,
    OffboardingRead,
    TaskPatch,
    TaskRead,
)
from app.services.audit import record_audit
from app.services.offboarding import cancel, close, initiate, update_task

router = APIRouter(tags=["offboarding"])


def ensure_manager(auth: CurrentAuth) -> None:
    if auth.user.role not in {UserRole.ADMIN, UserRole.MANAGER}:
        raise HTTPException(403, "Offboarding access denied")


def scoped(auth: CurrentAuth):
    ensure_manager(auth)
    query = select(Offboarding)
    if auth.user.role == UserRole.ADMIN:
        return query
    if not auth.user.employee:
        return query.where(False)
    return query.join(Employee).where(Employee.department_id == auth.user.employee.department_id)


@router.get("/offboardings", response_model=list[OffboardingRead])
def list_offboardings(auth: CurrentAuth, db: Db):
    return list(db.scalars(scoped(auth).order_by(Offboarding.created_at.desc())).unique().all())


@router.get("/offboardings/{offboarding_id}", response_model=OffboardingRead)
def get_offboarding(offboarding_id: UUID, auth: CurrentAuth, db: Db):
    item = db.scalar(scoped(auth).where(Offboarding.id == offboarding_id))
    if not item:
        raise HTTPException(404, "Offboarding not found")
    return item


@router.post("/offboardings", response_model=OffboardingRead)
def create_offboarding(payload: OffboardingInput, auth: CsrfAuth, db: Db):
    ensure_manager(auth)
    employee_query = select(Employee).where(Employee.id == payload.employee_id)
    if auth.user.role == UserRole.MANAGER:
        employee_query = employee_query.where(
            Employee.department_id == auth.user.employee.department_id
        )
    employee = db.scalar(employee_query.with_for_update())
    if not employee:
        raise HTTPException(404, "Employee not found")
    item = initiate(db, employee, auth.user, payload.last_working_day, payload.restricted_reason)
    record_audit(
        db,
        action="offboarding.started",
        entity_type="offboarding",
        actor_id=auth.user.id,
        entity_id=item.id,
    )
    db.commit()
    db.refresh(item)
    return item


@router.patch("/tasks/{task_id}", response_model=TaskRead)
def patch_task(task_id: UUID, payload: TaskPatch, auth: CsrfAuth, db: Db):
    ensure_manager(auth)
    allowed_ids = scoped(auth).with_only_columns(Offboarding.id)
    task = db.scalar(
        select(WorkflowTask)
        .where(WorkflowTask.id == task_id, WorkflowTask.offboarding_id.in_(allowed_ids))
        .with_for_update()
    )
    if not task:
        raise HTTPException(404, "Task not found")
    if auth.user.role == UserRole.MANAGER and task.assignee_id != auth.user.id:
        raise HTTPException(403, "Task is assigned to another user")
    update_task(task, payload.status, auth.user, payload.waiver_reason, payload.notes)
    db.commit()
    db.refresh(task)
    return task


@router.post("/offboardings/{offboarding_id}/complete", response_model=OffboardingRead)
def complete_offboarding(offboarding_id: UUID, payload: Confirmation, auth: CsrfAuth, db: Db):
    if auth.user.role != UserRole.ADMIN:
        raise HTTPException(403, "Administrator confirmation required")
    if not payload.confirmed:
        raise HTTPException(422, "Explicit confirmation is required")
    item = db.scalar(scoped(auth).where(Offboarding.id == offboarding_id).with_for_update())
    if not item:
        raise HTTPException(404, "Offboarding not found")
    close(db, item, date.today())
    record_audit(
        db,
        action="offboarding.completed",
        entity_type="offboarding",
        actor_id=auth.user.id,
        entity_id=item.id,
    )
    db.commit()
    db.refresh(item)
    return item


@router.post("/offboardings/{offboarding_id}/cancel", response_model=OffboardingRead)
def cancel_offboarding(offboarding_id: UUID, payload: Confirmation, auth: CsrfAuth, db: Db):
    if not payload.confirmed:
        raise HTTPException(422, "Explicit confirmation is required")
    item = db.scalar(scoped(auth).where(Offboarding.id == offboarding_id).with_for_update())
    if not item:
        raise HTTPException(404, "Offboarding not found")
    employee = db.get(Employee, item.employee_id)
    cancel(item, employee)
    record_audit(
        db,
        action="offboarding.cancelled",
        entity_type="offboarding",
        actor_id=auth.user.id,
        entity_id=item.id,
    )
    db.commit()
    db.refresh(item)
    return item
