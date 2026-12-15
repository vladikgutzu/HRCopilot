"""Create the Phase 1 migration baseline.

Revision ID: 20261211_0001
Revises:
Create Date: 2026-12-11
"""

from collections.abc import Sequence

revision: str = "20261211_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Reserve an explicit baseline before Phase 2 domain tables."""


def downgrade() -> None:
    """The empty baseline has no database objects to remove."""
