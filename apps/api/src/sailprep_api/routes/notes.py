"""Sailor notes: local knowledge about a venue, private by default with a switch to share."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from ..db import get_session
from ..sailors import CurrentSailor
from ..schemas import NoteOut, VenueIn
from ..tables import Venue, VenueNote
from .me import remember_venue

router = APIRouter(prefix="/api/v1", tags=["notes"])
DB = Annotated[Session, Depends(get_session)]


class NoteIn(BaseModel):
    venue: VenueIn
    body: str = Field(min_length=3, max_length=2000)
    shared: bool = False
    author_name: str | None = Field(default=None, max_length=60)


def note_out(n: VenueNote, venue: str, sailor_id: int | None) -> NoteOut:
    return NoteOut(
        id=n.id,
        venue=venue,
        body=n.body,
        shared=n.shared,
        author=n.author_name if n.shared else None,
        mine=n.sailor_id == sailor_id,
        created_at=n.created_at,
    )


def notes_for(session: Session, venue_id: int, sailor_id: int | None) -> list[NoteOut]:
    """Shared notes for a venue plus this sailor's private ones, newest first."""
    rows = session.execute(
        select(VenueNote, Venue.name)
        .join(Venue, Venue.id == VenueNote.venue_id)
        .where(
            VenueNote.venue_id == venue_id,
            or_(VenueNote.shared, VenueNote.sailor_id == (sailor_id or -1)),
        )
        .order_by(VenueNote.created_at.desc())
        .limit(20)
    ).all()
    return [note_out(n, name, sailor_id) for n, name in rows]


@router.post("/notes", status_code=status.HTTP_201_CREATED)
def add_note(note: NoteIn, session: DB, sailor: CurrentSailor) -> NoteOut:
    """Add a note. Shared notes appear in everyone's briefs for that venue, with your name if
    you give one; private notes only appear in yours (and never in PDFs)."""
    venue = remember_venue(session, sailor.id, note.venue)
    row = VenueNote(
        venue_id=venue.id,
        sailor_id=sailor.id,
        body=note.body.strip(),
        shared=note.shared,
        author_name=(note.author_name or "").strip() or None,
    )
    session.add(row)
    session.commit()
    return note_out(row, venue.name, sailor.id)


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT, responses={404: {}})
def delete_note(note_id: int, session: DB, sailor: CurrentSailor) -> None:
    n = session.get(VenueNote, note_id)
    if n is None or n.sailor_id != sailor.id:
        raise HTTPException(404, "No such note of yours")
    session.delete(n)
    session.commit()
