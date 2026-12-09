"""Venue corrections: pair each observation with the forecast issued before it, then fit."""

from datetime import UTC, datetime

from sailprep.bias import Pair
from sqlalchemy import text
from sqlalchemy.orm import Session

# For each observation and model, the latest forecast issued before the wind was seen.
PAIRS = text("""
    SELECT DISTINCT ON (o.id, r.model)
        r.model, o.local_time, o.observed_at,
        p.wind_speed_kt AS forecast_speed, p.wind_direction_deg AS forecast_direction,
        o.wind_speed_kt AS observed_speed, o.wind_direction_deg AS observed_direction
    FROM observations o
    JOIN forecast_runs r ON r.venue_id = o.venue_id AND r.fetched_at <= o.observed_at
    JOIN forecast_points p ON p.run_id = r.id AND p.time = o.local_time
    WHERE o.venue_id = :venue_id
      AND (o.shared OR o.sailor_id = :sailor_id)
      AND o.observed_at >= now() - interval '365 days'
    ORDER BY o.id, r.model, r.fetched_at DESC
""")


def pairs_for(session: Session, venue_id: int, sailor_id: int | None) -> list[Pair]:
    """Shared logs and station readings for this venue, plus this sailor's private logs."""
    now = datetime.now(UTC)
    rows = session.execute(PAIRS, {"venue_id": venue_id, "sailor_id": sailor_id or -1})
    return [
        Pair(
            model=r.model,
            time=r.local_time,
            forecast_speed_kt=r.forecast_speed,
            forecast_direction_deg=r.forecast_direction,
            observed_speed_kt=r.observed_speed,
            observed_direction_deg=r.observed_direction,
            age_days=(now - r.observed_at).total_seconds() / 86400,
        )
        for r in rows
    ]
