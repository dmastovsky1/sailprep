"""Phase 4: waves, currents, tides, model weighting and sailor notes."""

from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from sailprep_api.deps import get_fetcher
from sailprep_api.tables import ForecastRun, Observation, Venue

from .conftest import FakeFetch
from .test_logging import ME, NEWPORT, OTHER

BRIEF = "/api/v1/brief?venue=Newport&boat=ilca7&date=2026-07-18&start=11:00&end=16:00"


def test_brief_has_sea_state_tides_and_sea_heads_ups(client: TestClient) -> None:
    body = client.get(BRIEF).json()
    assert len(body["sea"]) == 6 and body["sea"][3]["wave_height_m"] == 0.9
    assert body["tide_station"] == "8452660"
    assert [t["high"] for t in body["tides"]] == [False, True, False]
    assert "During racing: high water at 1:42 pm." in body["heads_ups"]
    assert any("waves are forecast at 1.1 m" in n for n in body["heads_ups"])


def test_tide_station_is_looked_up_once(
    client: TestClient, fake_fetch: FakeFetch, db: Session
) -> None:
    client.get(BRIEF)
    client.get(BRIEF.replace("ilca7", "j70"))
    assert sum("mdapi" in u for u in fake_fetch.calls) == 1
    assert db.scalars(select(Venue.tide_station)).one() == "8452660"


def test_brief_survives_marine_and_tide_outages(client: TestClient, fake_fetch: FakeFetch) -> None:
    def flaky(url: str) -> dict[str, Any]:
        if "marine-api" in url or "noaa" in url:
            raise TimeoutError
        return fake_fetch(url)

    client.app.dependency_overrides[get_fetcher] = lambda: flaky  # type: ignore[attr-defined]
    body = client.get(BRIEF).json()
    assert body["sea"] == [] and body["tides"] == [] and body["conditions"]["wind_max_kt"] == 15


def test_accurate_models_get_more_weight(client: TestClient, db: Session) -> None:
    client.get(BRIEF)
    for run in db.scalars(select(ForecastRun)):
        run.fetched_at = datetime(2026, 7, 17, tzinfo=UTC)
    venue = db.scalars(select(Venue)).one()
    # ECMWF runs 1 kt above GFS in the fixture; observations match ECMWF exactly.
    ecmwf = {h: s + 1 for h, s in zip(range(11, 17), [11, 12, 13, 14, 15, 15], strict=True)}
    for day in range(2):
        for h, speed in ecmwf.items():
            local = datetime(2026, 7, 18, h)
            db.add(
                Observation(
                    venue_id=venue.id,
                    station="TEST" if day else "TEST2",
                    observed_at=datetime(2026, 7, 18, h + 4, tzinfo=UTC) + timedelta(seconds=day),
                    local_time=local,
                    wind_speed_kt=speed,
                    wind_direction_deg=225 if h >= 15 else 220,
                    shared=True,
                )
            )
    db.commit()
    models = {m["key"]: m for m in client.get(BRIEF).json()["models"]}
    assert models["ecmwf"]["error_kt"] == 0
    assert models["ecmwf"]["weight"] > 1 > models["icon"]["weight"]
    assert models["hrrr"]["weight"] == 1.0  # no observations inside its 12 hours


def test_private_notes_show_only_to_their_author(client: TestClient) -> None:
    note = {"venue": NEWPORT, "body": "Sea breeze fills from the SW after noon.", "shared": False}
    resp = client.post("/api/v1/notes", headers=ME, json=note)
    assert resp.status_code == 201
    mine = client.get(BRIEF, headers=ME).json()["notes"]
    assert [n["body"] for n in mine] == [note["body"]] and mine[0]["mine"]
    assert client.get(BRIEF, headers=OTHER).json()["notes"] == []
    assert client.get(BRIEF).json()["notes"] == []


def test_shared_notes_show_to_everyone_with_an_optional_name(client: TestClient) -> None:
    client.post(
        "/api/v1/notes",
        headers=ME,
        json={
            "venue": NEWPORT,
            "body": "Current runs hard off Fort Adams.",
            "shared": True,
            "author_name": "Drew",
        },
    )
    client.post(
        "/api/v1/notes",
        headers=ME,
        json={"venue": NEWPORT, "body": "Fog is common on July mornings.", "shared": True},
    )
    notes = client.get(BRIEF, headers=OTHER).json()["notes"]
    assert {n["author"] for n in notes} == {"Drew", None}
    assert not any(n["mine"] for n in notes)


def test_only_the_author_deletes_a_note(client: TestClient) -> None:
    note = {"venue": NEWPORT, "body": "Watch the ferry wakes.", "shared": True}
    note_id = client.post("/api/v1/notes", headers=ME, json=note).json()["id"]
    assert client.delete(f"/api/v1/notes/{note_id}", headers=OTHER).status_code == 404
    assert client.delete(f"/api/v1/notes/{note_id}", headers=ME).status_code == 204
