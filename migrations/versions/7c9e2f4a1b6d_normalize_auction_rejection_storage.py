"""normalize auction rejection storage

Revision ID: 7c9e2f4a1b6d
Revises: 4f8e7c2d1a90
Create Date: 2026-11-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "7c9e2f4a1b6d"
down_revision: str | Sequence[str] | None = "4f8e7c2d1a90"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("auctions") as batch_op:
        batch_op.add_column(sa.Column("review_reason", sa.Text(), nullable=True))

    op.execute(sa.text("""
            UPDATE auctions
            SET review_reason = rejection_reason
            WHERE rejection_reason IS NOT NULL
              AND rejection_source IS NULL
              AND verification_status IN ('MANUAL_REVIEW', 'APPROVED')
            """))
    op.execute(sa.text("""
            INSERT INTO auction_rejections
                (auction_id, seller_id, source, rejected_by_id, reason, rejected_at)
            SELECT auctions.id, auctions.seller_id, auctions.rejection_source,
                   auctions.rejected_by_id, auctions.rejection_reason,
                   COALESCE(auctions.updated_at, CURRENT_TIMESTAMP)
            FROM auctions
            WHERE auctions.rejection_source IS NOT NULL
              AND auctions.rejection_reason IS NOT NULL
              AND NOT EXISTS (
                  SELECT 1
                  FROM auction_rejections
                  WHERE auction_rejections.auction_id = auctions.id
                    AND auction_rejections.source = auctions.rejection_source
                    AND auction_rejections.reason = auctions.rejection_reason
                    AND (
                        auction_rejections.rejected_by_id = auctions.rejected_by_id
                        OR (auction_rejections.rejected_by_id IS NULL
                            AND auctions.rejected_by_id IS NULL)
                    )
              )
            """))

    with op.batch_alter_table("auctions") as batch_op:
        batch_op.drop_constraint("fk_auctions_rejected_by_id_users", type_="foreignkey")
        batch_op.drop_column("rejected_by_id")
        batch_op.drop_column("rejection_source")
        batch_op.drop_column("rejection_reason")


def downgrade() -> None:
    rejection_source = sa.Enum("USER", "AI", "MODERATOR", name="rejectionsource")
    bind = op.get_bind()
    rejection_source.create(bind, checkfirst=True)

    with op.batch_alter_table("auctions") as batch_op:
        batch_op.add_column(sa.Column("rejection_reason", sa.Text(), nullable=True))
        batch_op.add_column(
            sa.Column("rejection_source", rejection_source, nullable=True)
        )
        batch_op.add_column(sa.Column("rejected_by_id", sa.Integer(), nullable=True))
        batch_op.create_foreign_key(
            "fk_auctions_rejected_by_id_users", "users", ["rejected_by_id"], ["id"]
        )

    op.execute(sa.text("""
            UPDATE auctions
                SET rejection_reason = review_reason
            WHERE review_reason IS NOT NULL
            """))
    op.execute(sa.text("""
            UPDATE auctions
            SET rejection_source = (
                    SELECT source FROM auction_rejections
                    WHERE auction_rejections.auction_id = auctions.id
                    ORDER BY rejected_at DESC, id DESC LIMIT 1
                ),
                rejected_by_id = (
                    SELECT rejected_by_id FROM auction_rejections
                    WHERE auction_rejections.auction_id = auctions.id
                    ORDER BY rejected_at DESC, id DESC LIMIT 1
                ),
                    rejection_reason = COALESCE(review_reason, (
                    SELECT reason FROM auction_rejections
                    WHERE auction_rejections.auction_id = auctions.id
                    ORDER BY rejected_at DESC, id DESC LIMIT 1
                    ))
            WHERE EXISTS (
                SELECT 1 FROM auction_rejections
                WHERE auction_rejections.auction_id = auctions.id
            )
            """))

    with op.batch_alter_table("auctions") as batch_op:
        batch_op.drop_column("review_reason")
