"""Normalize legacy anonymized candidate email domains.

Revision ID: 20261214_0009
Revises: 20261214_0008
"""

from alembic import op

revision = "20261214_0009"
down_revision = "20261214_0008"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "UPDATE candidates SET contact_email = "
        "replace(contact_email, '@invalid.local', '@example.com') "
        "WHERE contact_email LIKE 'anonymized-%@invalid.local'"
    )


def downgrade() -> None:
    # Data normalization is intentionally irreversible: invalid.local is rejected by EmailStr.
    pass
