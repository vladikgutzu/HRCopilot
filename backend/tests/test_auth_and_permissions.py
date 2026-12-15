from datetime import UTC, date, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi import HTTPException, Request
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.dependencies import AuthContext, require_admin, require_csrf
from app.api.routes.foundation import dashboard, scoped_employee_query
from app.api.routes.recruitment import vacancy_query
from app.core.config import Settings
from app.core.security import decode_access_token, hash_password, hash_secret
from app.models import Department, Employee, User, UserRole
from app.models import Session as UserSession
from app.models.base import Base
from app.services.auth import authenticate, revoke_session, start_session


@pytest.fixture
def db() -> Session:
    engine = create_engine(
        "sqlite+pysqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session


def add_user(db: Session, role: UserRole, department: Department, suffix: str) -> User:
    employee = Employee(
        name=f"Fictional {suffix}",
        work_email=f"{suffix}@example.com",
        department=department,
        title="Test role",
        start_date=date(2025, 1, 1),
    )
    user = User(
        email=employee.work_email,
        password_hash=hash_password("safe-test-password"),
        role=role,
        employee=employee,
        active=True,
    )
    db.add(user)
    db.commit()
    return user


def auth_context(user: User) -> AuthContext:
    return AuthContext(
        user=user,
        session=UserSession(
            user_id=user.id,
            token_hash=hash_secret("token"),
            csrf_hash=hash_secret("csrf"),
            expires_at=datetime.now(UTC) + timedelta(minutes=15),
            created_at=datetime.now(UTC),
        ),
    )


def test_login_session_logout_and_failed_login_audit(db: Session) -> None:
    department = Department(name="Fictional Engineering", min_available=1)
    db.add(department)
    user = add_user(db, UserRole.EMPLOYEE, department, "employee")
    settings = Settings(jwt_secret="a-secure-test-secret-with-more-than-32-characters")

    assert authenticate(db, user.email, "wrong-password") is None
    assert authenticate(db, user.email, "safe-test-password") == user

    token, csrf = start_session(db, user, settings)
    claims = decode_access_token(token, settings)
    stored_session = db.query(UserSession).one()
    assert claims["sub"] == str(user.id)
    assert stored_session.csrf_hash == hash_secret(csrf)
    assert stored_session.token_hash == hash_secret(claims["jti"])

    revoke_session(db, stored_session, user)
    assert stored_session.revoked_at is not None


def test_role_and_department_scope_isolation(db: Session) -> None:
    engineering = Department(name="Fictional Engineering", min_available=1)
    operations = Department(name="Fictional Operations", min_available=1)
    db.add_all([engineering, operations])
    db.flush()
    admin = add_user(db, UserRole.ADMIN, operations, "admin")
    manager = add_user(db, UserRole.MANAGER, engineering, "manager")
    own_employee = add_user(db, UserRole.EMPLOYEE, engineering, "employee")
    other_employee = add_user(db, UserRole.EMPLOYEE, operations, "other")

    admin_ids = set(db.scalars(scoped_employee_query(auth_context(admin))).all())
    manager_rows = db.scalars(scoped_employee_query(auth_context(manager))).all()
    employee_rows = db.scalars(scoped_employee_query(auth_context(own_employee))).all()

    assert len(admin_ids) == 4
    assert {row.department_id for row in manager_rows} == {engineering.id}
    assert [row.id for row in employee_rows] == [own_employee.employee_id]
    assert other_employee.employee_id not in {row.id for row in manager_rows}
    manager_dashboard = dashboard(auth_context(manager), db)
    employee_dashboard = dashboard(auth_context(own_employee), db)
    assert manager_dashboard.active_staff == 2
    assert manager_dashboard.department_count == 1
    assert employee_dashboard.active_staff == 1

    with pytest.raises(HTTPException) as forbidden:
        require_admin(auth_context(manager))
    assert forbidden.value.status_code == 403


def test_csrf_requires_matching_cookie_header_and_session_hash(db: Session) -> None:
    department = Department(name="Fictional Administration", min_available=1)
    db.add(department)
    user = add_user(db, UserRole.ADMIN, department, "csrf-admin")
    auth = auth_context(user)
    settings = Settings(jwt_secret="a-secure-test-secret-with-more-than-32-characters")
    request = Request({"type": "http", "headers": [(b"cookie", b"hr_csrf_token=csrf")]})

    assert require_csrf(request, auth, settings, "csrf") == auth
    with pytest.raises(HTTPException) as forbidden:
        require_csrf(request, auth, settings, str(uuid4()))
    assert forbidden.value.status_code == 403


def test_recruitment_scope_is_department_bound_and_employee_forbidden(db: Session) -> None:
    from app.models import Vacancy, VacancyStatus

    engineering = Department(name="Recruitment Engineering", min_available=1)
    operations = Department(name="Recruitment Operations", min_available=1)
    db.add_all([engineering, operations])
    db.flush()
    manager = add_user(db, UserRole.MANAGER, engineering, "recruitment-manager")
    employee = add_user(db, UserRole.EMPLOYEE, engineering, "recruitment-employee")
    other_manager = add_user(db, UserRole.MANAGER, operations, "other-recruitment-manager")
    for department, owner, title in (
        (engineering, manager, "Visible vacancy"),
        (operations, other_manager, "Hidden vacancy"),
    ):
        db.add(
            Vacancy(
                department_id=department.id,
                owner_id=owner.id,
                title=title,
                responsibilities=["Fictional responsibility"],
                required_skills=[],
                optional_skills=[],
                employment_type="Full-time",
                work_format="Hybrid",
                location="Fictional City",
                description="Fictional vacancy",
                status=VacancyStatus.OPEN,
            )
        )
    db.commit()
    visible = db.scalars(vacancy_query(auth_context(manager))).all()
    assert [item.title for item in visible] == ["Visible vacancy"]
    with pytest.raises(HTTPException) as forbidden:
        vacancy_query(auth_context(employee))
    assert forbidden.value.status_code == 403
