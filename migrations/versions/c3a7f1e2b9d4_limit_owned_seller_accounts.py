"""limit each user to one owned seller account

Revision ID: c3a7f1e2b9d4
Revises: 2b7c9e6d4a10
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c3a7f1e2b9d4"
down_revision: str | Sequence[str] | None = "2b7c9e6d4a10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "uq_seller_memberships_owner_user_id",
        "seller_memberships",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("role = 'owner'"),
        sqlite_where=sa.text("role = 'owner'"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_seller_memberships_owner_user_id",
        table_name="seller_memberships",
    )
