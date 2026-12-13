"""Add user accounts and associate optimization history with users.

Revision ID: 20261213_0002
Revises: 20261212_0001
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op

revision = "20261213_0002"
down_revision = "20261212_0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create user accounts and add optional ownership to optimization runs."""
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    op.add_column("optimization_runs", sa.Column("user_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "fk_optimization_runs_user_id_users",
        "optimization_runs",
        "users",
        ["user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_optimization_runs_user_id", "optimization_runs", ["user_id"])


def downgrade() -> None:
    """Remove account ownership and user accounts."""
    op.drop_index("ix_optimization_runs_user_id", table_name="optimization_runs")
    op.drop_constraint(
        "fk_optimization_runs_user_id_users",
        "optimization_runs",
        type_="foreignkey",
    )
    op.drop_column("optimization_runs", "user_id")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")
