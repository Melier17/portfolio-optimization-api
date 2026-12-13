"""Add shared authentication rate-limit buckets.

Revision ID: 20261213_0003
Revises: 20261213_0002
Create Date: 2026-12-13
"""

import sqlalchemy as sa
from alembic import op

revision = "20261213_0003"
down_revision = "20261213_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "auth_rate_limit_buckets",
        sa.Column("key_hash", sa.String(length=64), primary_key=True),
        sa.Column("window_started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("auth_rate_limit_buckets")
