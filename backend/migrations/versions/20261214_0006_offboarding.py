"""Add deterministic offboarding workflow.

Revision ID: 20261214_0006
Revises: 20261214_0005
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261214_0006"
down_revision: str | None = "20261214_0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    offboarding_status = postgresql.ENUM(
        "open", "completed", "cancelled", name="offboarding_status", create_type=False
    )
    task_status = postgresql.ENUM(
        "todo", "in_progress", "done", "waived", name="task_status", create_type=False
    )
    offboarding_status.create(op.get_bind(), checkfirst=True)
    task_status.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "offboardings",
        sa.Column(
            "employee_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("employees.id"),
            nullable=False,
        ),
        sa.Column(
            "initiated_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("last_working_day", sa.Date(), nullable=False),
        sa.Column("restricted_reason", sa.Text()),
        sa.Column("status", offboarding_status, nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_offboardings_employee_id", "offboardings", ["employee_id"])
    op.create_index("ix_offboardings_status", "offboardings", ["status"])
    op.create_table(
        "workflow_tasks",
        sa.Column("workflow_type", sa.String(40), nullable=False),
        sa.Column(
            "employee_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("employees.id"),
            nullable=False,
        ),
        sa.Column(
            "offboarding_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("offboardings.id"),
            nullable=False,
        ),
        sa.Column(
            "assignee_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("due_date", sa.Date(), nullable=False),
        sa.Column("mandatory", sa.Boolean(), nullable=False),
        sa.Column("security_task", sa.Boolean(), nullable=False),
        sa.Column("status", task_status, nullable=False),
        sa.Column("waiver_reason", sa.Text()),
        sa.Column("notes", sa.Text()),
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("offboarding_id", "title", name="uq_offboarding_task_title"),
    )
    for column in ("employee_id", "offboarding_id", "assignee_id", "status"):
        op.create_index(f"ix_workflow_tasks_{column}", "workflow_tasks", [column])


def downgrade() -> None:
    op.drop_table("workflow_tasks")
    op.drop_table("offboardings")
    postgresql.ENUM(name="task_status").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="offboarding_status").drop(op.get_bind(), checkfirst=True)
