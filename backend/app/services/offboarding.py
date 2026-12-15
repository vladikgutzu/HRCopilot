from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    Employee,
    EmployeeStatus,
    Offboarding,
    OffboardingStatus,
    TaskStatus,
    User,
    UserRole,
    WorkflowTask,
)
from app.models import (
    Session as UserSession,
)
from app.services.notification import notify

TASK_TEMPLATES = (
    ("Predarea responsabilităților", -5, True, False),
    ("Returnarea echipamentului", 0, True, False),
    ("Confirmarea documentelor", 0, True, False),
    ("Revizuirea și confirmarea revocării accesului", 0, True, True),
    ("Confirmarea decontării finale de către contabilitate", 0, True, False),
    ("Interviu de plecare", -2, False, False),
)


def initiate(
    db: Session, employee: Employee, actor: User, last_day: date, reason: str | None
) -> Offboarding:
    if employee.status != EmployeeStatus.ACTIVE:
        raise HTTPException(409, "Only active employees can start offboarding")
    if db.scalar(
        select(Offboarding.id).where(
            Offboarding.employee_id == employee.id, Offboarding.status == OffboardingStatus.OPEN
        )
    ):
        raise HTTPException(409, "Employee already has an active offboarding")
    if last_day < date.today():
        raise HTTPException(422, "Last working day cannot be in the past")
    admin = db.scalar(
        select(User)
        .where(User.role == UserRole.ADMIN, User.active.is_(True))
        .order_by(User.created_at)
    )
    if not admin:
        raise HTTPException(409, "An active administrator is required for offboarding tasks")
    item = Offboarding(
        employee_id=employee.id,
        initiated_by=actor.id,
        last_working_day=last_day,
        restricted_reason=reason,
        status=OffboardingStatus.OPEN,
    )
    db.add(item)
    db.flush()
    employee.status = EmployeeStatus.OFFBOARDING
    for title, offset, mandatory, security in TASK_TEMPLATES:
        assignee = admin if security or "decontării" in title or "documentelor" in title else actor
        task = WorkflowTask(
            workflow_type="offboarding",
            employee_id=employee.id,
            offboarding_id=item.id,
            assignee_id=assignee.id,
            title=title,
            due_date=last_day + timedelta(days=offset),
            mandatory=mandatory,
            security_task=security,
            status=TaskStatus.TODO,
        )
        db.add(task)
        db.flush()
        notify(
            db,
            assignee.id,
            "task_assigned",
            "offboarding.task_assigned",
            "workflow_task",
            task.id,
            f"task-assigned:{task.id}",
        )
    return item


def update_task(
    task: WorkflowTask,
    status: TaskStatus,
    actor: User,
    waiver_reason: str | None,
    notes: str | None,
) -> None:
    if status == TaskStatus.WAIVED:
        if actor.role != UserRole.ADMIN:
            raise HTTPException(403, "Only administrators can waive tasks")
        if task.security_task:
            raise HTTPException(409, "Security/access tasks cannot be waived")
        if not waiver_reason:
            raise HTTPException(422, "Waiver reason is required")
    task.status = status
    task.waiver_reason = waiver_reason if status == TaskStatus.WAIVED else None
    task.notes = notes


def close(db: Session, item: Offboarding, now: date) -> None:
    if item.status == OffboardingStatus.COMPLETED:
        return
    if item.status != OffboardingStatus.OPEN:
        raise HTTPException(409, "Offboarding is not open")
    if now < item.last_working_day:
        raise HTTPException(409, "Last working day has not been reached")
    tasks = db.scalars(select(WorkflowTask).where(WorkflowTask.offboarding_id == item.id)).all()
    incomplete = [task for task in tasks if task.mandatory and task.status != TaskStatus.DONE]
    if incomplete:
        raise HTTPException(409, "All mandatory tasks must be done before closure")
    employee = db.get(Employee, item.employee_id)
    employee.status = EmployeeStatus.INACTIVE
    employee.end_date = item.last_working_day
    item.status = OffboardingStatus.COMPLETED
    item.completed_at = datetime.now(UTC)
    user = db.scalar(select(User).where(User.employee_id == employee.id))
    if user:
        user.active = False
        for session in db.scalars(
            select(UserSession).where(
                UserSession.user_id == user.id, UserSession.revoked_at.is_(None)
            )
        ).all():
            session.revoked_at = datetime.now(UTC)


def cancel(item: Offboarding, employee: Employee) -> None:
    if item.status != OffboardingStatus.OPEN:
        raise HTTPException(409, "Only open offboarding can be cancelled")
    item.status = OffboardingStatus.CANCELLED
    item.cancelled_at = datetime.now(UTC)
    employee.status = EmployeeStatus.ACTIVE
