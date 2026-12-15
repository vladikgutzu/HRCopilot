import argparse
import os
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Application,
    ApplicationStage,
    Candidate,
    Department,
    Employee,
    LeaveBalance,
    LeaveType,
    User,
    UserRole,
    Vacancy,
    VacancyStatus,
)


def required_password(name: str) -> str:
    value = os.getenv(name)
    if value is None or len(value) < 12:
        raise RuntimeError(f"{name} must be configured with at least 12 characters")
    return value


DEMO_ACCOUNTS = [
    ("ana.popescu@example.com", UserRole.ADMIN),
    ("mihai.ionescu@example.com", UserRole.MANAGER),
    ("elena.rusu@example.com", UserRole.MANAGER),
    ("victor.munteanu@example.com", UserRole.EMPLOYEE),
    ("daniel.lupu@example.com", UserRole.EMPLOYEE),
]


def seed_recruitment(db) -> None:
    if db.scalar(select(Vacancy.id).limit(1)) is not None:
        return
    engineering = db.scalar(select(Department).where(Department.name == "Engineering"))
    operations = db.scalar(select(Department).where(Department.name == "Operations"))
    eng_manager = db.scalar(select(User).where(User.email == "mihai.ionescu@example.com"))
    ops_manager = db.scalar(select(User).where(User.email == "elena.rusu@example.com"))
    if not all((engineering, operations, eng_manager, ops_manager)):
        return
    vacancies = [
        Vacancy(
            department_id=engineering.id,
            owner_id=eng_manager.id,
            title="Backend Engineer",
            responsibilities=["Develop and maintain internal services"],
            required_skills=["Python", "SQL"],
            optional_skills=["FastAPI"],
            employment_type="Full-time",
            work_format="Hybrid",
            location="Chișinău",
            description="Fictional demonstration vacancy.",
            status=VacancyStatus.OPEN,
        ),
        Vacancy(
            department_id=operations.id,
            owner_id=ops_manager.id,
            title="Operations Analyst",
            responsibilities=["Document and improve operational processes"],
            required_skills=["Process analysis"],
            optional_skills=["Reporting"],
            employment_type="Full-time",
            work_format="On-site",
            location="Chișinău",
            description="Fictional demonstration vacancy.",
            status=VacancyStatus.DRAFT,
        ),
    ]
    db.add_all(vacancies)
    db.flush()
    candidates = [
        Candidate(
            name="Alexandru Demo",
            contact_email="alexandru.demo@example.com",
            created_by_id=eng_manager.id,
            professional_facts={"summary": "Fictional backend experience entered manually."},
            processing_notice_accepted_at=datetime.now(UTC),
        ),
        Candidate(
            name="Natalia Demo",
            contact_email="natalia.demo@example.com",
            created_by_id=ops_manager.id,
            professional_facts={"summary": "Fictional operations experience entered manually."},
            processing_notice_accepted_at=datetime.now(UTC),
        ),
    ]
    db.add_all(candidates)
    db.flush()
    db.add(
        Application(
            candidate_id=candidates[0].id,
            vacancy_id=vacancies[0].id,
            stage=ApplicationStage.APPLIED,
            notes="Fictional demo application",
        )
    )
    print("Added 2 fictional vacancies, 2 candidates, and 1 application")


def seed(*, reset_passwords: bool = False) -> None:
    settings = get_settings()
    if settings.app_env == "production":
        raise RuntimeError("Demo seed is disabled in production")

    passwords = {
        UserRole.ADMIN: required_password("DEMO_ADMIN_PASSWORD"),
        UserRole.MANAGER: required_password("DEMO_MANAGER_PASSWORD"),
        UserRole.EMPLOYEE: required_password("DEMO_EMPLOYEE_PASSWORD"),
    }
    with SessionLocal.begin() as db:
        if db.scalar(select(User.id).limit(1)) is not None and reset_passwords:
            for email, role in DEMO_ACCOUNTS:
                user = db.scalar(select(User).where(User.email == email))
                if user is not None:
                    user.password_hash = hash_password(passwords[role])
            print("Updated passwords for existing fictional demo accounts")
            return
        if db.scalar(select(User.id).limit(1)) is not None:
            if db.scalar(select(LeaveType.id).limit(1)) is None:
                db.add_all(
                    [
                        LeaveType(name="Annual", consumes_balance=True, active=True),
                        LeaveType(name="Unpaid", consumes_balance=False, active=True),
                        LeaveType(name="Other", consumes_balance=False, active=True),
                    ]
                )
                for employee_id in db.scalars(select(Employee.id)).all():
                    db.add(
                        LeaveBalance(
                            employee_id=employee_id, year=date.today().year, initial_days=20
                        )
                    )
                print("Added fictional leave types and 20-day demo balances")
            seed_recruitment(db)
            print("Seed skipped: users already exist")
            return

        departments = {
            name: Department(name=name, min_available=minimum)
            for name, minimum in (("Engineering", 2), ("Operations", 2), ("Administration", 1))
        }
        db.add_all(departments.values())
        db.flush()

        start = date.today() - timedelta(days=365)
        people = [
            ("Ana Popescu", "ana.popescu@example.com", "Administration", "HR Administrator"),
            ("Mihai Ionescu", "mihai.ionescu@example.com", "Engineering", "Engineering Manager"),
            ("Elena Rusu", "elena.rusu@example.com", "Operations", "Operations Manager"),
            ("Victor Munteanu", "victor.munteanu@example.com", "Engineering", "Software Engineer"),
            ("Irina Ceban", "irina.ceban@example.com", "Engineering", "QA Engineer"),
            ("Daniel Lupu", "daniel.lupu@example.com", "Operations", "Coordinator"),
            ("Maria Cojocaru", "maria.cojocaru@example.com", "Operations", "Specialist"),
            ("Sofia Moraru", "sofia.moraru@example.com", "Administration", "Office Specialist"),
        ]
        employees: dict[str, Employee] = {}
        for name, email, department, title in people:
            employee = Employee(
                name=name,
                work_email=email,
                department=departments[department],
                title=title,
                start_date=start,
            )
            employees[email] = employee
            db.add(employee)
        db.flush()

        users: dict[str, User] = {}
        for email, role in DEMO_ACCOUNTS:
            user = User(
                email=email,
                password_hash=hash_password(passwords[role]),
                role=role,
                employee=employees[email],
                active=True,
            )
            users[email] = user
            db.add(user)
        db.flush()
        departments["Engineering"].manager_id = users["mihai.ionescu@example.com"].id
        departments["Operations"].manager_id = users["elena.rusu@example.com"].id
        db.add_all(
            [
                LeaveType(name="Annual", consumes_balance=True, active=True),
                LeaveType(name="Unpaid", consumes_balance=False, active=True),
                LeaveType(name="Other", consumes_balance=False, active=True),
            ]
        )
        for employee in employees.values():
            db.add(LeaveBalance(employee_id=employee.id, year=date.today().year, initial_days=20))
        db.flush()
        seed_recruitment(db)
        print("Created 3 fictional departments, 8 employees, and 5 demo accounts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed fictional HR Copilot demo data")
    parser.add_argument(
        "--reset-passwords",
        action="store_true",
        help="Explicitly replace passwords for existing fictional demo accounts",
    )
    seed(reset_passwords=parser.parse_args().reset_passwords)
