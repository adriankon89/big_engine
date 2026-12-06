"""create seller accounts and move seller ownership from users

Revision ID: 2b7c9e6d4a10
Revises: e6f4a92b1c03
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "2b7c9e6d4a10"
down_revision: str | Sequence[str] | None = "e6f4a92b1c03"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "seller_accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column(
            "plan",
            sa.String(length=20),
            server_default="brown",
            nullable=False,
        ),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default="active",
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=True,
        ),
    )
    op.create_table(
        "seller_memberships",
        sa.Column("seller_account_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(length=20), server_default="owner", nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["seller_account_id"],
            ["seller_accounts.id"],
            name="fk_seller_memberships_seller_account_id_seller_accounts",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_seller_memberships_user_id_users",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("seller_account_id", "user_id"),
    )

    op.execute(
        sa.text(
            """
            INSERT INTO seller_accounts (id, name, plan, status)
            SELECT id, email, seller_plan, 'active'
            FROM users
            """
        )
    )
    op.execute(
        sa.text(
            """
            INSERT INTO seller_memberships (seller_account_id, user_id, role)
            SELECT id, id, 'owner'
            FROM users
            """
        )
    )
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(
            sa.text(
                """
                SELECT setval(
                    pg_get_serial_sequence('seller_accounts', 'id'),
                    COALESCE(MAX(id), 1),
                    COUNT(*) > 0
                )
                FROM seller_accounts
                """
            )
        )

    op.add_column(
        "auctions",
        sa.Column("seller_account_id", sa.Integer(), nullable=True),
    )
    op.execute(
        sa.text(
            """
            UPDATE auctions
            SET seller_account_id = seller_id
            """
        )
    )
    with op.batch_alter_table("auctions") as batch_op:
        batch_op.drop_index("ix_auctions_seller_id")
        batch_op.alter_column(
            "seller_account_id",
            existing_type=sa.Integer(),
            nullable=False,
        )
        batch_op.alter_column("seller_id", new_column_name="created_by_user_id")
        batch_op.create_foreign_key(
            "fk_auctions_seller_account_id_seller_accounts",
            "seller_accounts",
            ["seller_account_id"],
            ["id"],
        )
        batch_op.create_index(
            "ix_auctions_seller_account_id",
            ["seller_account_id"],
            unique=False,
        )

    op.create_table(
        "_auction_rejections_new",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("seller_account_id", sa.Integer(), nullable=False),
        sa.Column(
            "source",
            sa.Enum("USER", "AI", "MODERATOR", name="rejectionsource"),
            nullable=False,
        ),
        sa.Column("rejected_by_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
            name="fk_auction_rejections_auction_id_auctions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["seller_account_id"],
            ["seller_accounts.id"],
            name="fk_auction_rejections_seller_account_id_seller_accounts",
        ),
        sa.ForeignKeyConstraint(
            ["rejected_by_id"],
            ["users.id"],
            name="fk_auction_rejections_rejected_by_id_users",
        ),
    )
    op.execute(
        sa.text(
            """
            INSERT INTO _auction_rejections_new
                (id, auction_id, seller_account_id, source, rejected_by_id, reason, rejected_at)
            SELECT id, auction_id, seller_id, source, rejected_by_id, reason, rejected_at
            FROM auction_rejections
            """
        )
    )
    op.drop_index(
        "ix_auction_rejections_seller_rejected_at",
        table_name="auction_rejections",
    )
    op.drop_table("auction_rejections")
    op.rename_table("_auction_rejections_new", "auction_rejections")
    op.create_index(
        "ix_auction_rejections_seller_account_rejected_at",
        "auction_rejections",
        ["seller_account_id", "rejected_at"],
    )
    if bind.dialect.name == "postgresql":
        op.execute(
            sa.text(
                """
                ALTER SEQUENCE _auction_rejections_new_id_seq
                RENAME TO auction_rejections_id_seq
                """
            )
        )

    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("seller_plan")


def downgrade() -> None:
    bind = op.get_bind()
    op.add_column(
        "users",
        sa.Column("seller_plan", sa.String(length=20), server_default="brown", nullable=False),
    )
    op.execute(
        sa.text(
            """
            UPDATE users
            SET seller_plan = COALESCE(
                (
                    SELECT seller_accounts.plan
                    FROM seller_accounts
                    JOIN seller_memberships
                      ON seller_memberships.seller_account_id = seller_accounts.id
                    WHERE seller_memberships.user_id = users.id
                      AND seller_memberships.role = 'owner'
                    ORDER BY seller_memberships.created_at, seller_accounts.id
                    LIMIT 1
                ),
                'brown'
            )
            """
        )
    )

    op.create_table(
        "_auction_rejections_old",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("auction_id", sa.BigInteger(), nullable=False),
        sa.Column("seller_id", sa.Integer(), nullable=False),
        sa.Column(
            "source",
            sa.Enum("USER", "AI", "MODERATOR", name="rejectionsource"),
            nullable=False,
        ),
        sa.Column("rejected_by_id", sa.Integer(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "rejected_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
            name="fk_auction_rejections_auction_id_auctions",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["seller_id"],
            ["users.id"],
            name="fk_auction_rejections_seller_id_users",
        ),
        sa.ForeignKeyConstraint(
            ["rejected_by_id"],
            ["users.id"],
            name="fk_auction_rejections_rejected_by_id_users",
        ),
    )
    op.execute(
        sa.text(
            """
            INSERT INTO _auction_rejections_old
                (id, auction_id, seller_id, source, rejected_by_id, reason, rejected_at)
            SELECT auction_rejections.id, auction_rejections.auction_id,
                   seller_memberships.user_id, auction_rejections.source,
                   auction_rejections.rejected_by_id, auction_rejections.reason,
                   auction_rejections.rejected_at
            FROM auction_rejections
            JOIN seller_memberships
              ON seller_memberships.seller_account_id = auction_rejections.seller_account_id
             AND seller_memberships.role = 'owner'
            """
        )
    )
    op.drop_index(
        "ix_auction_rejections_seller_account_rejected_at",
        table_name="auction_rejections",
    )
    op.drop_table("auction_rejections")
    op.rename_table("_auction_rejections_old", "auction_rejections")
    op.create_index(
        "ix_auction_rejections_seller_rejected_at",
        "auction_rejections",
        ["seller_id", "rejected_at"],
    )
    if bind.dialect.name == "postgresql":
        op.execute(
            sa.text(
                """
                ALTER SEQUENCE _auction_rejections_old_id_seq
                RENAME TO auction_rejections_id_seq
                """
            )
        )

    op.execute(
        sa.text(
            """
            UPDATE auctions
            SET created_by_user_id = (
                SELECT user_id
                FROM seller_memberships
                WHERE seller_memberships.seller_account_id = auctions.seller_account_id
                  AND seller_memberships.role = 'owner'
                ORDER BY seller_memberships.created_at, seller_memberships.user_id
                LIMIT 1
            )
            """
        )
    )
    with op.batch_alter_table("auctions") as batch_op:
        batch_op.drop_index("ix_auctions_seller_account_id")
        batch_op.drop_constraint(
            "fk_auctions_seller_account_id_seller_accounts",
            type_="foreignkey",
        )
        batch_op.drop_column("seller_account_id")
        batch_op.alter_column("created_by_user_id", new_column_name="seller_id")

    op.drop_table("seller_memberships")
    op.drop_table("seller_accounts")
