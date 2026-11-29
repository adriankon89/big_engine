"""add auction rejection history

Revision ID: 4f8e7c2d1a90
Revises: d3f2a1c4e5b6
Create Date: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "4f8e7c2d1a90"
down_revision: str | Sequence[str] | None = "d3f2a1c4e5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


rejection_source_enum = sa.Enum("USER", "AI", "MODERATOR", name="rejectionsource")


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("ALTER TYPE rejectionsource ADD VALUE IF NOT EXISTS 'MODERATOR'")

    op.create_table(
        "auction_rejections",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("seller_id", sa.Integer(), nullable=False),
        sa.Column("source", rejection_source_enum, nullable=False),
        sa.Column("rejected_by_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["auction_id"], ["auctions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["rejected_by_id"], ["users.id"]),
    )
    op.create_index(
        "ix_auction_rejections_seller_rejected_at",
        "auction_rejections",
        ["seller_id", "rejected_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_auction_rejections_seller_rejected_at",
        table_name="auction_rejections",
    )
    op.drop_table("auction_rejections")
