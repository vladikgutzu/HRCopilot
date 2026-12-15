from datetime import date

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.models import (
    Holiday,
    LeaveBalance,
    LeaveLedger,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
    LedgerOperation,
)
from app.models.base import Base
from app.schemas.leave import LeaveRead
from app.services.leave import cancel, preview, working_days


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session


def test_working_days_excludes_weekend_and_holiday(db: Session) -> None:
    db.add(Holiday(date=date(2027, 1, 6), name="Fictional holiday"))
    db.commit()
    assert working_days(db, date(2027, 1, 4), date(2027, 1, 10)) == 4


def test_preview_overlap_and_balance(db: Session) -> None:
    from app.models import Department, Employee

    dep = Department(name="Leave Test", min_available=1)
    db.add(dep)
    db.flush()
    emp = Employee(
        name="Leave Person",
        work_email="leave@example.com",
        department=dep,
        title="Tester",
        start_date=date(2025, 1, 1),
    )
    typ = LeaveType(name="Annual Test", consumes_balance=True, active=True)
    db.add_all([emp, typ])
    db.flush()
    bal = LeaveBalance(employee_id=emp.id, year=2027, initial_days=20)
    db.add(bal)
    db.flush()
    req = LeaveRequest(
        employee_id=emp.id,
        type_id=typ.id,
        start_date=date(2027, 2, 1),
        end_date=date(2027, 2, 5),
        chargeable_days=5,
        status=LeaveStatus.APPROVED,
    )
    db.add(req)
    db.flush()
    db.add(
        LeaveLedger(
            balance_id=bal.id,
            request_id=req.id,
            operation=LedgerOperation.CHARGE,
            delta=-5,
            created_at=__import__("datetime").datetime.now(__import__("datetime").UTC),
        )
    )
    db.commit()
    serialized = LeaveRead.model_validate(req)
    assert serialized.employee_name == "Leave Person"
    assert serialized.employee_title == "Tester"
    assert serialized.department_name == "Leave Test"
    assert serialized.leave_type_name == "Annual Test"
    result = preview(db, emp.id, typ.id, date(2027, 2, 3), date(2027, 2, 9))
    assert result["overlap"] is True
    assert result["blocking_reasons"] == ["overlapping_leave"]
    assert result["remaining_balance"] == 15
    cancel(db, req)
    db.commit()
    cancel(db, req)
    db.commit()
    assert len(db.query(LeaveLedger).all()) == 2
