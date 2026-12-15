"""Add deterministic recruitment workflow.

Revision ID: 20261214_0005
Revises: 20261213_0004
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261214_0005"
down_revision: str | None = "20261213_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

vacancy_status = postgresql.ENUM(
    "draft", "open", "closed", name="vacancy_status", create_type=False
)
application_stage = postgresql.ENUM(
    "applied",
    "screening",
    "interview",
    "offer",
    "hired",
    "rejected",
    "withdrawn",
    name="application_stage",
    create_type=False,
)
interview_status = postgresql.ENUM(
    "scheduled", "completed", "cancelled", name="interview_status", create_type=False
)
onboarding_status = postgresql.ENUM(
    "open", "done", name="onboarding_task_status", create_type=False
)


def upgrade() -> None:
    bind = op.get_bind()
    vacancy_status.create(bind, checkfirst=True)
    application_stage.create(bind, checkfirst=True)
    interview_status.create(bind, checkfirst=True)
    onboarding_status.create(bind, checkfirst=True)
    op.create_table(
        "vacancies",
        sa.Column("department_id", sa.Uuid(), sa.ForeignKey("departments.id"), nullable=False),
        sa.Column("owner_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("responsibilities", postgresql.JSONB(), nullable=False),
        sa.Column("required_skills", postgresql.JSONB(), nullable=False),
        sa.Column("optional_skills", postgresql.JSONB(), nullable=False),
        sa.Column("employment_type", sa.String(80), nullable=False),
        sa.Column("work_format", sa.String(80), nullable=False),
        sa.Column("location", sa.String(160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", vacancy_status, nullable=False),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_vacancies_department_id", "vacancies", ["department_id"])
    op.create_index("ix_vacancies_owner_id", "vacancies", ["owner_id"])
    op.create_index("ix_vacancies_status", "vacancies", ["status"])
    op.create_table(
        "candidates",
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("contact_email", sa.String(320), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("protected_cv_key", sa.String(200), unique=True),
        sa.Column("cv_filename", sa.String(255)),
        sa.Column("cv_text", sa.Text()),
        sa.Column("professional_facts", postgresql.JSONB(), nullable=False),
        sa.Column("processing_notice_accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_candidates_contact_email", "candidates", ["contact_email"])
    op.create_index("ix_candidates_created_by_id", "candidates", ["created_by_id"])
    op.create_table(
        "applications",
        sa.Column("candidate_id", sa.Uuid(), sa.ForeignKey("candidates.id"), nullable=False),
        sa.Column("vacancy_id", sa.Uuid(), sa.ForeignKey("vacancies.id"), nullable=False),
        sa.Column("stage", application_stage, nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("hired_employee_id", sa.Uuid(), sa.ForeignKey("employees.id"), unique=True),
        sa.Column("hired_at", sa.DateTime(timezone=True)),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("candidate_id", "vacancy_id", name="uq_application_candidate_vacancy"),
    )
    op.create_index("ix_applications_candidate_id", "applications", ["candidate_id"])
    op.create_index("ix_applications_vacancy_id", "applications", ["vacancy_id"])
    op.create_index("ix_applications_stage", "applications", ["stage"])
    op.create_table(
        "application_events",
        sa.Column("application_id", sa.Uuid(), sa.ForeignKey("applications.id"), nullable=False),
        sa.Column("actor_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("from_stage", application_stage),
        sa.Column("to_stage", application_stage, nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), primary_key=True),
    )
    op.create_index(
        "ix_application_events_application_id", "application_events", ["application_id"]
    )
    op.create_table(
        "interviews",
        sa.Column("application_id", sa.Uuid(), sa.ForeignKey("applications.id"), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("notes", sa.Text()),
        sa.Column("status", interview_status, nullable=False),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_interviews_application_id", "interviews", ["application_id"])
    op.create_table(
        "onboarding_tasks",
        sa.Column("employee_id", sa.Uuid(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("application_id", sa.Uuid(), sa.ForeignKey("applications.id"), nullable=False),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("status", onboarding_status, nullable=False),
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_onboarding_tasks_employee_id", "onboarding_tasks", ["employee_id"])
    op.create_index("ix_onboarding_tasks_application_id", "onboarding_tasks", ["application_id"])


def downgrade() -> None:
    for table in (
        "onboarding_tasks",
        "interviews",
        "application_events",
        "applications",
        "candidates",
        "vacancies",
    ):
        op.drop_table(table)
    bind = op.get_bind()
    onboarding_status.drop(bind, checkfirst=True)
    interview_status.drop(bind, checkfirst=True)
    application_stage.drop(bind, checkfirst=True)
    vacancy_status.drop(bind, checkfirst=True)
