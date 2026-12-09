"""Anonymous sailors: a random key in the browser instead of an account."""

import hashlib
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from .db import get_session
from .tables import Sailor

KeyHeader = Annotated[
    str | None,
    Header(
        alias="X-Sailor-Key",
        min_length=20,
        max_length=100,
        description="Random key the app keeps on this device; stands in for an account.",
    ),
]
DB = Annotated[Session, Depends(get_session)]


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def optional_sailor(session: DB, key: KeyHeader = None) -> Sailor | None:
    """The sailor this key belongs to, if they have saved anything yet."""
    if not key:
        return None
    try:
        query = select(Sailor).where(Sailor.key_hash == key_hash(key))
        return session.scalars(query).one_or_none()
    except SQLAlchemyError:
        # Reading a brief must not depend on the database; personal corrections just drop out.
        session.rollback()
        return None


def require_sailor(session: DB, key: KeyHeader = None) -> Sailor:
    """The sailor for this key, created on first use. Needed for anything that saves."""
    if not key:
        raise HTTPException(401, "Send an X-Sailor-Key header (any random 20+ character string)")
    session.execute(insert(Sailor).values(key_hash=key_hash(key)).on_conflict_do_nothing())
    return session.scalars(select(Sailor).where(Sailor.key_hash == key_hash(key))).one()


OptionalSailor = Annotated[Sailor | None, Depends(optional_sailor)]
CurrentSailor = Annotated[Sailor, Depends(require_sailor)]
