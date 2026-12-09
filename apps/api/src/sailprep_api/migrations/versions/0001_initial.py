"""Venues, saved briefs and forecast runs.

Revision ID: 0001
Revises: none
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "venues",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("latitude", sa.Double(), nullable=False),
        sa.Column("longitude", sa.Double(), nullable=False),
        sa.Column("timezone", sa.String(length=64), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("latitude", "longitude"),
    )
    op.create_table(
        "forecast_runs",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column("model", sa.String(length=16), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("first_day", sa.Date(), nullable=False),
        sa.Column("last_day", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(
            ["venue_id"],
            ["venues.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_forecast_runs_venue_fetched", "forecast_runs", ["venue_id", "fetched_at"], unique=False
    )
    op.create_table(
        "saved_briefs",
        sa.Column("id", sa.String(length=16), nullable=False),
        sa.Column("venue_id", sa.Integer(), nullable=False),
        sa.Column("boat_key", sa.String(length=32), nullable=False),
        sa.Column("race_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["venue_id"],
            ["venues.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_saved_briefs_race_date"), "saved_briefs", ["race_date"], unique=False)
    op.create_index(op.f("ix_saved_briefs_venue_id"), "saved_briefs", ["venue_id"], unique=False)
    op.create_table(
        "forecast_points",
        sa.Column("run_id", sa.Integer(), nullable=False),
        sa.Column("time", sa.DateTime(), nullable=False),
        sa.Column("wind_speed_kt", sa.Double(), nullable=False),
        sa.Column("wind_gust_kt", sa.Double(), nullable=False),
        sa.Column("wind_direction_deg", sa.Double(), nullable=False),
        sa.Column("temperature_c", sa.Double(), nullable=False),
        sa.Column("precipitation_mm", sa.Double(), nullable=False),
        sa.ForeignKeyConstraint(["run_id"], ["forecast_runs.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("run_id", "time"),
    )


def downgrade() -> None:
    op.drop_table("forecast_points")
    op.drop_index(op.f("ix_saved_briefs_venue_id"), table_name="saved_briefs")
    op.drop_index(op.f("ix_saved_briefs_race_date"), table_name="saved_briefs")
    op.drop_table("saved_briefs")
    op.drop_index("ix_forecast_runs_venue_fetched", table_name="forecast_runs")
    op.drop_table("forecast_runs")
    op.drop_table("venues")
