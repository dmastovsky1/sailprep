"""The current sailor's saved boat and venues. No account: the X-Sailor-Key header is enough."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from sailprep.boats import get_boat
from sailprep.models import Venue as Place
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from ..db import get_session
from ..forecasts import venue_row
from ..sailors import CurrentSailor, OptionalSailor
from ..schemas import BoatChoice, MeOut, VenueIn, VenueOut
from ..tables import SailorVenue, Venue

router = APIRouter(prefix="/api/v1/me", tags=["me"])
DB = Annotated[Session, Depends(get_session)]

RECENT_VENUES = 5


def venue_out(v: Venue) -> VenueOut:
    return VenueOut(name=v.name, latitude=v.latitude, longitude=v.longitude, timezone=v.timezone)


@router.get("")
def get_me(session: DB, sailor: OptionalSailor) -> MeOut:
    """Your boat and most recently used venues (empty until you save something)."""
    if sailor is None:
        return MeOut(boat=None, venues=[])
    venues = session.scalars(
        select(Venue)
        .join(SailorVenue, SailorVenue.venue_id == Venue.id)
        .where(SailorVenue.sailor_id == sailor.id)
        .order_by(SailorVenue.last_used_at.desc())
        .limit(RECENT_VENUES)
    ).all()
    return MeOut(boat=sailor.boat_key, venues=[venue_out(v) for v in venues])


@router.put("/boat", responses={404: {}})
def set_boat(choice: BoatChoice, session: DB, sailor: CurrentSailor) -> MeOut:
    try:
        get_boat(choice.boat)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e
    sailor.boat_key = choice.boat
    session.commit()
    return get_me(session, sailor)


@router.post("/venues")
def save_venue(venue: VenueIn, session: DB, sailor: CurrentSailor) -> MeOut:
    """Remember a venue (or move it to the top of your list)."""
    remember_venue(session, sailor.id, venue)
    session.commit()
    return get_me(session, sailor)


def remember_venue(session: Session, sailor_id: int, venue: VenueIn) -> Venue:
    row = venue_row(session, Place(venue.name, venue.latitude, venue.longitude, venue.timezone))
    now = datetime.now(UTC)
    session.execute(
        insert(SailorVenue)
        .values(sailor_id=sailor_id, venue_id=row.id, last_used_at=now)
        .on_conflict_do_update(index_elements=["sailor_id", "venue_id"], set_={"last_used_at": now})
    )
    return row
