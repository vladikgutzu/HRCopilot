"""Add deterministic leave management tables.

Revision ID: 20261213_0003
Revises: 20261213_0002
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "20261213_0003"
down_revision: str | None = "20261213_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    leave_status = postgresql.ENUM(
        "pending", "approved", "rejected", "cancelled", name="leave_status", create_type=False
    )
    ledger_operation = postgresql.ENUM(
        "charge", "restore", name="ledger_operation", create_type=False
    )
    leave_status.create(op.get_bind(), checkfirst=True)
    ledger_operation.create(op.get_bind(), checkfirst=True)
    op.create_table(
        "leave_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(100), unique=True, nullable=False),
        sa.Column("consumes_balance", sa.Boolean(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "holidays",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("date", sa.Date(), unique=True, nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
    )
    op.create_table(
        "leave_balances",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "employee_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("employees.id"),
            nullable=False,
        ),
        sa.Column("year", sa.Integer(), nullable=False),
        sa.Column("initial_days", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_leave_balance_employee_year", "leave_balances", ["employee_id", "year"], unique=True
    )
    op.create_table(
        "leave_requests",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "employee_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("employees.id"),
            nullable=False,
        ),
        sa.Column(
            "type_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("leave_types.id"),
            nullable=False,
        ),
        sa.Column("start_date", sa.Date(), nullable=False),
        sa.Column("end_date", sa.Date(), nullable=False),
        sa.Column("chargeable_days", sa.Integer(), nullable=False),
        sa.Column("status", leave_status, nullable=False),
        sa.Column("note", sa.Text()),
        sa.Column("approver_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id")),
        sa.Column("decision_reason", sa.Text()),
        sa.Column("coverage_override_reason", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_leave_requests_employee_id", "leave_requests", ["employee_id"])
    op.create_index("ix_leave_requests_status", "leave_requests", ["status"])
    op.create_table(
        "leave_ledger",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "balance_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("leave_balances.id"),
            nullable=False,
        ),
        sa.Column(
            "request_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("leave_requests.id"),
            nullable=False,
        ),
        sa.Column("operation", ledger_operation, nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "uq_leave_ledger_request_operation",
        "leave_ledger",
        ["request_id", "operation"],
        unique=True,
    )


def downgrade() -> None:
    op.drop_table("leave_ledger")
    op.drop_table("leave_requests")
    op.drop_table("leave_balances")
    op.drop_table("holidays")
    op.drop_table("leave_types")
    postgresql.ENUM(name="ledger_operation").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="leave_status").drop(op.get_bind(), checkfirst=True)
