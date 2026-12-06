"""reorder user columns

Revision ID: d82a6f1c9b30
Revises: 7c9e2f4a1b6d
Create Date: 2026-12-06
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d82a6f1c9b30"
down_revision: str | Sequence[str] | None = "7c9e2f4a1b6d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _reorder_columns(column_order: tuple[str, ...]) -> None:
    bind = op.get_bind()
    foreign_keys = []

    if bind.dialect.name == "postgresql":
        inspector = sa.inspect(bind)
        for table_name in inspector.get_table_names():
            if table_name == "users":
                continue
            for foreign_key in inspector.get_foreign_keys(table_name):
                if foreign_key["referred_table"] != "users":
                    continue
                name = foreign_key["name"]
                if name is None:
                    raise RuntimeError(
                        f"Cannot reorder users while {table_name} has an unnamed "
                        "foreign key to users"
                    )
                op.drop_constraint(name, table_name, type_="foreignkey")
                foreign_keys.append((table_name, foreign_key))

    with op.batch_alter_table(
        "users",
        recreate="always",
        partial_reordering=[column_order],
    ):
        pass

    if bind.dialect.name == "postgresql":
        op.execute(
            "SELECT setval("
            "pg_get_serial_sequence('users', 'id'), "
            "COALESCE((SELECT MAX(id) FROM users), 1), "
            "EXISTS (SELECT 1 FROM users)"
            ")"
        )

    for table_name, foreign_key in foreign_keys:
        options = foreign_key.get("options", {})
        op.create_foreign_key(
            foreign_key["name"],
            table_name,
            foreign_key["referred_table"],
            foreign_key["constrained_columns"],
            foreign_key["referred_columns"],
            source_schema=foreign_key.get("schema"),
            referent_schema=foreign_key.get("referred_schema"),
            onupdate=options.get("onupdate"),
            ondelete=options.get("ondelete"),
            deferrable=options.get("deferrable"),
            initially=options.get("initially"),
            match=options.get("match"),
        )


def upgrade() -> None:
    _reorder_columns(
        (
            "id",
            "email",
            "status",
            "role",
            "token_version",
            "hashed_password",
            "created_at",
            "updated_at",
        )
    )


def downgrade() -> None:
    _reorder_columns(
        (
            "id",
            "email",
            "role",
            "hashed_password",
            "token_version",
            "created_at",
            "updated_at",
            "status",
        )
    )
