from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.core.rate_limit import check_rate
from app.models import Department, Notification, User, UserRole
from app.models.base import Base
from app.services.notification import notify


def test_notification_deduplication():
    engine = create_engine(
        "sqlite+pysqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        dep = Department(name="Notification Test", min_available=1)
        user = User(email="notify@example.com", password_hash="x", role=UserRole.ADMIN, active=True)
        db.add_all([dep, user])
        db.flush()
        entity = uuid4()
        notify(db, user.id, "test", "test.message", "test", entity, "same-key")
        notify(db, user.id, "test", "test.message", "test", entity, "same-key")
        db.commit()
        assert len(db.scalars(select(Notification)).all()) == 1


def test_rate_limit_is_controlled():
    request = Request({"type": "http", "client": ("127.0.0.1", 1234), "headers": []})
    scope = f"test-{uuid4()}"
    check_rate(request, scope, 2)
    check_rate(request, scope, 2)
    with pytest.raises(HTTPException) as error:
        check_rate(request, scope, 2)
    assert error.value.status_code == 429
