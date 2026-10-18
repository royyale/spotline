"""journeys: things a family started that we check back on

Revision ID: a1b2c3d4e5f6
Revises: 37ce01135f42
Create Date: 2026-10-18
"""

import sqlalchemy as sa

from alembic import op

revision = "a1b2c3d4e5f6"
down_revision = "37ce01135f42"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "journeys",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column(
            "program",
            sa.Enum("SNAP", "MEDICAID", "WIC", "TANF", "CCAP", name="program"),
            nullable=True,
        ),
        sa.Column("opportunity_id", sa.String(length=36), nullable=True),
        sa.Column("how", sa.Text(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("started", "done", "stuck", "quiet", name="journeystatus"),
            nullable=False,
        ),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("next_check_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("checks_sent", sa.Integer(), nullable=False),
        sa.Column("done_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["opportunity_id"], ["opportunities.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_journeys_user_id", "journeys", ["user_id"])
    op.create_index("ix_journeys_next_check_at", "journeys", ["next_check_at"])


def downgrade() -> None:
    op.drop_index("ix_journeys_next_check_at", table_name="journeys")
    op.drop_index("ix_journeys_user_id", table_name="journeys")
    op.drop_table("journeys")
