from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import (
    Department,
    Employee,
    EmployeeStatus,
    OffboardingStatus,
    TaskStatus,
    User,
    UserRole,
    WorkflowTask,
)
from app.models.base import Base
from app.services.offboarding import close, initiate, update_task


@pytest.fixture
def offboarding_db():
    engine = create_engine(
        "sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        dep = Department(name="Offboarding Test", min_available=1)
        admin = User(
            email="offboarding-admin@example.com",
            password_hash="test",
            role=UserRole.ADMIN,
            active=True,
        )
        employee = Employee(
            name="Leaving Person",
            work_email="leaving@example.com",
            department=dep,
            title="Tester",
            start_date=date(2025, 1, 1),
        )
        db.add_all([dep, admin, employee])
        db.commit()
        yield db, admin, employee


def test_defaults_duplicate_and_closure_safeguards(offboarding_db):
    db, admin, employee = offboarding_db
    item = initiate(db, employee, admin, date.today(), "restricted")
    db.commit()
    assert employee.status == EmployeeStatus.OFFBOARDING
    tasks = db.scalars(select(WorkflowTask).where(WorkflowTask.offboarding_id == item.id)).all()
    assert len(tasks) == 6 and sum(task.mandatory for task in tasks) == 5
    with pytest.raises(HTTPException):
        initiate(db, employee, admin, date.today(), None)
    with pytest.raises(HTTPException):
        close(db, item, date.today())
    for task in tasks:
        if task.mandatory:
            update_task(task, TaskStatus.DONE, admin, None, None)
    close(db, item, date.today())
    db.commit()
    assert item.status == OffboardingStatus.COMPLETED
    assert employee.status == EmployeeStatus.INACTIVE


def test_security_task_cannot_be_waived(offboarding_db):
    db, admin, employee = offboarding_db
    item = initiate(db, employee, admin, date.today() + timedelta(days=1), None)
    db.flush()
    task = db.scalar(
        select(WorkflowTask).where(
            WorkflowTask.offboarding_id == item.id, WorkflowTask.security_task.is_(True)
        )
    )
    with pytest.raises(HTTPException) as error:
        update_task(task, TaskStatus.WAIVED, admin, "not needed", None)
    assert error.value.status_code == 409
