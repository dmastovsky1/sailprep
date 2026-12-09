"""Sailors, saved venues, observations and buoy stations.

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "sailors",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("key_hash", sa.String(length=64), nullable=False),
        sa.Column("boat_key", sa.String(length=32), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("key_hash"),
    )
    op.create_table(
        "observations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column("sailor_id", sa.Integer(), nullable=True),
        sa.Column("station", sa.String(length=16), nullable=True),
        sa.Column("observed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("local_time", sa.DateTime(), nullable=False),
        sa.Column("wind_speed_kt", sa.Double(), nullable=False),
        sa.Column("wind_gust_kt", sa.Double(), nullable=True),
        sa.Column("wind_direction_deg", sa.Double(), nullable=False),
        sa.Column("notes", sa.String(length=1000), nullable=True),
        sa.Column("shared", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["sailor_id"], ["sailors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["venue_id"],
            ["venues.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("venue_id", "station", "observed_at"),
    )
    op.create_index(
        "ix_observations_venue_time", "observations", ["venue_id", "local_time"], unique=False
    )
    op.create_table(
        "sailor_venues",
        sa.Column("sailor_id", sa.Integer(), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column(
            "last_used_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["sailor_id"], ["sailors.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["venue_id"],
            ["venues.id"],
        ),
        sa.PrimaryKeyConstraint("sailor_id", "venue_id"),
    )
    op.add_column("venues", sa.Column("ndbc_station", sa.String(length=16), nullable=True))


def downgrade() -> None:
    op.drop_column("venues", "ndbc_station")
    op.drop_table("sailor_venues")
    op.drop_index("ix_observations_venue_time", table_name="observations")
    op.drop_table("observations")
    op.drop_table("sailors")
