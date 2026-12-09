"""Phase 3: anonymous sailors, the sailing log, station readings and venue corrections."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sailprep_api.tables import ForecastRun, Observation, Venue
from sailprep_api.worker import ingest_buoys

from .conftest import FakeFetch

FIXTURES = Path(__file__).parent / "fixtures"
ME = {"X-Sailor-Key": "test-sailor-key-0123456789"}
OTHER = {"X-Sailor-Key": "another-sailor-key-9876543210"}
NEWPORT = {
    "name": "Newport, Rhode Island, United States",
    "latitude": 41.4901,
    "longitude": -71.31283,
    "timezone": "America/New_York",
}
BRIEF = "/api/v1/brief?venue=Newport&boat=j70&date=2026-07-18&start=11:00&end=16:00"


def log(client: TestClient, headers: dict[str, str], speed_offset: float, shared: bool) -> None:
    """Log the afternoon 3 kt windier than the fixture forecast, on its direction."""
    readings = [
        {"time": f"{h}:00", "wind_speed_kt": s + speed_offset, "wind_direction_deg": d}
        for h, s, d in [(13, 14, 220), (14, 15, 220), (15, 16, 225), (16, 16, 225), (12, 13, 215)]
    ]
    resp = client.post(
        "/api/v1/observations",
        headers=headers,
        json={"venue": NEWPORT, "date": "2026-07-18", "readings": readings, "shared": shared},
    )
    assert resp.status_code == 201, resp.text


def age_forecasts(db: Session) -> None:
    """Pretend the stored forecast was issued the day before the race, as the worker would."""
    for run in db.scalars(select(ForecastRun)):
        run.fetched_at = datetime(2026, 7, 17, tzinfo=UTC)
    db.commit()


def test_me_is_empty_without_a_key_and_saving_needs_one(client: TestClient) -> None:
    assert client.get("/api/v1/me").json() == {"boat": None, "venues": []}
    assert client.put("/api/v1/me/boat", json={"boat": "j70"}).status_code == 401


def test_saved_boat_and_recent_venues(client: TestClient) -> None:
    assert client.put("/api/v1/me/boat", headers=ME, json={"boat": "j70"}).json()["boat"] == "j70"
    assert client.put("/api/v1/me/boat", headers=ME, json={"boat": "nope"}).status_code == 404
    client.post("/api/v1/me/venues", headers=ME, json=NEWPORT)
    other = {**NEWPORT, "name": "Bristol", "latitude": 41.67, "longitude": -71.28}
    me = client.post("/api/v1/me/venues", headers=ME, json=other).json()
    assert [v["name"] for v in me["venues"]] == ["Bristol", NEWPORT["name"]]
    assert client.get("/api/v1/me", headers=OTHER).json()["venues"] == []


def test_log_stores_local_and_utc_times(client: TestClient, db: Session) -> None:
    log(client, ME, 3, shared=False)
    mine = client.get("/api/v1/me/observations", headers=ME).json()
    assert len(mine) == 5 and mine[0]["time"] == "2026-07-18T16:00:00"
    o = db.scalars(select(Observation).where(Observation.local_time.is_not(None))).first()
    assert o is not None and o.observed_at.utcoffset() is not None
    first = db.scalars(select(Observation).order_by(Observation.local_time)).first()
    assert first is not None
    assert first.observed_at == datetime(2026, 7, 18, 16, tzinfo=UTC)  # noon EDT
    assert client.get("/api/v1/me/observations", headers=OTHER).json() == []


def test_only_the_owner_can_delete_a_log_entry(client: TestClient) -> None:
    log(client, ME, 3, shared=False)
    entry = client.get("/api/v1/me/observations", headers=ME).json()[0]["id"]
    assert client.delete(f"/api/v1/observations/{entry}", headers=OTHER).status_code == 404
    assert client.delete(f"/api/v1/observations/{entry}", headers=ME).status_code == 204


def test_private_logs_correct_only_their_owners_brief(client: TestClient, db: Session) -> None:
    raw = client.get(BRIEF).json()
    age_forecasts(db)
    log(client, ME, 3, shared=False)

    mine = client.get(BRIEF, headers=ME).json()
    assert mine["correction"]["speed_kt"] > 1.5
    noon = mine["hours"][14]
    assert noon["wind_speed_kt"] > noon["raw_wind_speed_kt"]
    assert noon["raw_wind_speed_kt"] == raw["hours"][14]["wind_speed_kt"]

    assert client.get(BRIEF, headers=OTHER).json()["correction"] is None
    assert client.get(BRIEF).json()["correction"] is None


def test_shared_logs_correct_everyone(client: TestClient, db: Session) -> None:
    client.get(BRIEF)
    age_forecasts(db)
    log(client, ME, 3, shared=True)
    assert client.get(BRIEF, headers=OTHER).json()["correction"]["speed_kt"] > 1.5


def test_buoy_readings_are_stored_hourly_and_once(db: Session) -> None:
    db.add(Venue(name="Newport", latitude=41.49, longitude=-71.313, timezone="America/New_York"))
    db.add(Venue(name="Mid-Atlantic", latitude=38.0, longitude=-60.0, timezone="UTC"))
    db.commit()
    urls: list[str] = []

    def fetch(url: str) -> str:
        urls.append(url)
        name = "ndbc_stations.xml" if "activestations" in url else "ndbc_nwpr1.txt"
        return (FIXTURES / name).read_text()

    now = datetime(2026, 7, 18, 18, tzinfo=UTC)
    assert ingest_buoys(db, fetch, now) == 2
    assert ingest_buoys(db, fetch, now) == 0
    venues = {v.name: v.ndbc_station for v in db.scalars(select(Venue))}
    assert venues == {"Newport": "NWPR1", "Mid-Atlantic": ""}
    assert sum("activestations" in u for u in urls) == 1
    first = db.scalars(select(Observation).order_by(Observation.observed_at)).first()
    assert first is not None and first.local_time == datetime(2026, 7, 18, 11)  # 15:00 UTC
    assert first.shared and first.station == "NWPR1"
    assert db.scalar(select(func.count()).select_from(Observation)) == 2
    assert ingest_buoys(db, fetch, now + timedelta(days=5)) == 0  # too old to store


def test_old_forecasts_alone_do_not_correct(client: TestClient, fake_fetch: FakeFetch) -> None:
    # A log with no forecast issued before it has nothing to compare against.
    log(client, ME, 3, shared=True)
    assert client.get(BRIEF, headers=ME).json()["correction"] is None
