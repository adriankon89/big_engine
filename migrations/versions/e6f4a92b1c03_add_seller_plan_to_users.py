"""add seller plan to users

Revision ID: e6f4a92b1c03
Revises: d82a6f1c9b30
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e6f4a92b1c03"
down_revision: str | Sequence[str] | None = "d82a6f1c9b30"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column(
            "seller_plan",
            sa.String(length=20),
            server_default="brown",
            nullable=False,
        ),
    )


def downgrade() -> None:
    op.drop_column("users", "seller_plan")
