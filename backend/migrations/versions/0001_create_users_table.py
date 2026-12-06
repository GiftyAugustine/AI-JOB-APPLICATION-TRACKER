"""create users table

Revision ID: 0001
Revises:
Create Date: 2026-12-04

Each migration has two directions:
- upgrade():   apply the change    (alembic upgrade head)
- downgrade(): undo the change     (alembic downgrade -1)
Alembic records which revision the database is at in a small table called
"alembic_version", so it knows which migrations still need to run.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0001"
down_revision: Union[str, None] = None  # None = this is the first migration
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Must match the User class in app/models.py
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    # Unique index: fast email lookups + no duplicate emails
    op.create_index("ix_users_email", "users", ["email"], unique=True)


def downgrade() -> None:
    # Undo in reverse order
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
