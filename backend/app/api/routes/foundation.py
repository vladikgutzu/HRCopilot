from datetime import date
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import func, select

from app.api.dependencies import AdminAuth, AdminCsrfAuth, CurrentAuth, Db
from app.core.security import hash_password
from app.models import (
    Application,
    Department,
    Employee,
    LeaveRequest,
    Offboarding,
    User,
    UserRole,
    Vacancy,
    WorkflowTask,
)
from app.schemas.foundation import (
    DashboardSummary,
    DepartmentCreate,
    DepartmentPage,
    DepartmentRead,
    EmployeePage,
    EmployeeRead,
    UserCreate,
    UserPage,
    UserSummary,
)
from app.services.audit import record_audit

router = APIRouter(tags=["foundation"])
Page = Annotated[int, Query(ge=1)]
PageSize = Annotated[int, Query(ge=1, le=100)]


def scoped_employee_query(auth: CurrentAuth):
    user = auth.user
    if user.role == UserRole.ADMIN:
        return select(Employee)
    if user.employee is None:
        return select(Employee).where(False)
    if user.role == UserRole.MANAGER:
        return select(Employee).where(Employee.department_id == user.employee.department_id)
    return select(Employee).where(Employee.id == user.employee_id)


@router.get("/dashboard", response_model=DashboardSummary)
def dashboard(auth: CurrentAuth, db: Db) -> DashboardSummary:
    employee_query = scoped_employee_query(auth).where(Employee.status == "active")
    active_staff = db.scalar(select(func.count()).select_from(employee_query.subquery())) or 0
    department_query = select(Department.id)
    if auth.user.role != UserRole.ADMIN:
        if auth.user.employee is None:
            department_query = department_query.where(False)
        else:
            department_query = department_query.where(
                Department.id == auth.user.employee.department_id
            )
    department_count = db.scalar(select(func.count()).select_from(department_query.subquery())) or 0
    employee_ids = scoped_employee_query(auth).with_only_columns(Employee.id)
    vacancy_query = select(Vacancy.id)
    offboarding_query = select(Offboarding.id).join(Employee)
    if auth.user.role == UserRole.MANAGER:
        vacancy_query = vacancy_query.where(
            Vacancy.department_id == auth.user.employee.department_id
        )
        offboarding_query = offboarding_query.where(
            Employee.department_id == auth.user.employee.department_id
        )
    elif auth.user.role == UserRole.EMPLOYEE:
        vacancy_query = vacancy_query.where(False)
        offboarding_query = offboarding_query.where(False)
    active_vacancies = (
        db.scalar(
            select(func.count()).select_from(
                vacancy_query.where(Vacancy.status == "open").subquery()
            )
        )
        or 0
    )
    application_query = select(Application.id).where(Application.vacancy_id.in_(vacancy_query))
    applications = db.scalar(select(func.count()).select_from(application_query.subquery())) or 0
    pending_leave = (
        db.scalar(
            select(func.count())
            .select_from(LeaveRequest)
            .where(LeaveRequest.employee_id.in_(employee_ids), LeaveRequest.status == "pending")
        )
        or 0
    )
    upcoming_absences = (
        db.scalar(
            select(func.count())
            .select_from(LeaveRequest)
            .where(
                LeaveRequest.employee_id.in_(employee_ids),
                LeaveRequest.status == "approved",
                LeaveRequest.end_date >= date.today(),
            )
        )
        or 0
    )
    open_offboardings = (
        db.scalar(
            select(func.count()).select_from(
                offboarding_query.where(Offboarding.status == "open").subquery()
            )
        )
        or 0
    )
    overdue_query = select(WorkflowTask.id).where(
        WorkflowTask.offboarding_id.in_(offboarding_query),
        WorkflowTask.due_date < date.today(),
        WorkflowTask.status.in_(["todo", "in_progress"]),
    )
    overdue_tasks = db.scalar(select(func.count()).select_from(overdue_query.subquery())) or 0
    return DashboardSummary(
        role=auth.user.role,
        active_staff=active_staff,
        department_count=department_count,
        employee_name=auth.user.employee.name if auth.user.employee else None,
        own_title=auth.user.employee.title if auth.user.employee else None,
        active_vacancies=active_vacancies,
        applications=applications,
        pending_leave=pending_leave,
        upcoming_absences=upcoming_absences,
        open_offboardings=open_offboardings,
        overdue_tasks=overdue_tasks,
    )


@router.get("/employees", response_model=EmployeePage)
def list_employees(
    auth: CurrentAuth, db: Db, page: Page = 1, page_size: PageSize = 20
) -> EmployeePage:
    scoped = scoped_employee_query(auth)
    total = db.scalar(select(func.count()).select_from(scoped.subquery())) or 0
    items = db.scalars(
        scoped.order_by(Employee.name).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return EmployeePage(items=list(items), total=total, page=page, page_size=page_size)


@router.get("/employees/{employee_id}", response_model=EmployeeRead)
def get_employee(employee_id: UUID, auth: CurrentAuth, db: Db) -> Employee:
    employee = db.scalar(scoped_employee_query(auth).where(Employee.id == employee_id))
    if employee is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Employee not found")
    return employee


@router.get("/departments", response_model=DepartmentPage)
def list_departments(
    auth: CurrentAuth, db: Db, page: Page = 1, page_size: PageSize = 20
) -> DepartmentPage:
    query = select(Department)
    if auth.user.role != UserRole.ADMIN:
        if auth.user.employee is None:
            query = query.where(False)
        else:
            query = query.where(Department.id == auth.user.employee.department_id)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    items = db.scalars(
        query.order_by(Department.name).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return DepartmentPage(items=list(items), total=total, page=page, page_size=page_size)


@router.post("/departments", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate,
    admin: AdminCsrfAuth,
    db: Db,
) -> Department:
    department = Department(name=payload.name.strip(), min_available=payload.min_available)
    db.add(department)
    db.flush()
    record_audit(
        db,
        actor_id=admin.user.id,
        action="department.created",
        entity_type="department",
        entity_id=department.id,
    )
    db.commit()
    db.refresh(department)
    return department


@router.get("/users", response_model=UserPage)
def list_users(_admin: AdminAuth, db: Db, page: Page = 1, page_size: PageSize = 20) -> UserPage:
    total = db.scalar(select(func.count()).select_from(User)) or 0
    items = db.scalars(
        select(User).order_by(User.email).offset((page - 1) * page_size).limit(page_size)
    ).all()
    return UserPage(items=list(items), total=total, page=page, page_size=page_size)


@router.post("/users", response_model=UserSummary, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    admin: AdminCsrfAuth,
    db: Db,
) -> User:
    if payload.role != UserRole.ADMIN and payload.employee_id is None:
        raise HTTPException(status_code=422, detail="Non-admin users require an employee")
    if db.scalar(select(User.id).where(User.email == str(payload.email).lower())):
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        email=str(payload.email).lower(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        employee_id=payload.employee_id,
        active=True,
    )
    db.add(user)
    db.flush()
    record_audit(
        db,
        actor_id=admin.user.id,
        action="user.created",
        entity_type="user",
        entity_id=user.id,
        metadata={"role": user.role.value},
    )
    db.commit()
    db.refresh(user)
    return user
