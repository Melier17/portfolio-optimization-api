"""Create optimization run and allocation tables.

Revision ID: 20261212_0001
Revises:
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from alembic import op

revision = "20261212_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create normalized optimization history tables."""
    op.create_table(
        "optimization_runs",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("risk_level", sa.Float(), nullable=False),
        sa.Column("max_weight", sa.Float(), nullable=False),
        sa.Column("expected_annual_return", sa.Float(), nullable=False),
        sa.Column("annualized_volatility", sa.Float(), nullable=False),
        sa.Column("observations", sa.Integer(), nullable=False),
        sa.Column("asset_count", sa.Integer(), nullable=False),
        sa.Column("model_version", sa.String(length=32), nullable=False),
        sa.Column("annualization_days", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_optimization_runs_created_at", "optimization_runs", ["created_at"])
    op.create_table(
        "optimization_allocations",
        sa.Column("run_id", sa.Uuid(), nullable=False),
        sa.Column("ticker", sa.String(length=128), nullable=False),
        sa.Column("weight", sa.Float(), nullable=False),
        sa.CheckConstraint("weight >= 0", name="ck_allocation_weight_nonnegative"),
        sa.ForeignKeyConstraint(["run_id"], ["optimization_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "ticker"),
    )


def downgrade() -> None:
    """Drop optimization history tables."""
    op.drop_table("optimization_allocations")
    op.drop_index("ix_optimization_runs_created_at", table_name="optimization_runs")
    op.drop_table("optimization_runs")
