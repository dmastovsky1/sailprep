import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from sailprep_api.tables import ForecastPoint, ForecastRun, SavedBrief, Venue

from .conftest import FakeFetch

PLAN = {
    "venue": "Narragansett Bay",
    "lat": 41.49,
    "lon": -71.33,
    "boat": "j70",
    "date": "2026-07-18",
    "start": "11:00",
    "end": "16:00",
}
BRIEF = "/api/v1/brief?venue=Newport&boat=j70&date=2026-07-18&start=11:00&end=16:00"


def test_saved_brief_gets_a_short_id_and_reopens(client: TestClient, db: Session) -> None:
    resp = client.post("/api/v1/briefs", json=PLAN)
    assert resp.status_code == 201
    brief_id = resp.json()["id"]
    assert 6 <= len(brief_id) <= 12

    body = client.get(f"/api/v1/briefs/{brief_id}").json()
    assert body["id"] == brief_id
    assert body["venue"]["name"] == "Narragansett Bay"
    assert body["boat"]["key"] == "j70"
    assert body["conditions"]["wind_max_kt"] == 15
    assert db.scalar(select(func.count()).select_from(SavedBrief)) == 1


def test_saving_checks_the_plan(client: TestClient) -> None:
    assert client.post("/api/v1/briefs", json={**PLAN, "boat": "bathtub"}).status_code == 404
    assert client.post("/api/v1/briefs", json={**PLAN, "end": "10:00"}).status_code == 422


def test_unknown_brief_id_is_404(client: TestClient) -> None:
    assert client.get("/api/v1/briefs/nope").status_code == 404


def test_forecasts_are_stored_and_reused_while_fresh(
    client: TestClient, fake_fetch: FakeFetch, db: Session
) -> None:
    client.get(BRIEF)
    client.get(BRIEF)
    cached = client.get(BRIEF).json()
    assert cached["source"]["models"] == ["GFS", "ECMWF", "ICON", "HRRR"]
    forecast_calls = [u for u in fake_fetch.calls if "geocoding" not in u]
    assert len(forecast_calls) == 1
    assert db.scalar(select(func.count()).select_from(Venue)) == 1
    assert db.scalars(select(ForecastRun.model).order_by(ForecastRun.id)).all() == [
        "gfs",
        "ecmwf",
        "icon",
        "hrrr",
    ]
    assert db.scalar(select(func.count()).select_from(ForecastPoint)) == 24 * 3 + 12


@pytest.fixture
def db_down(test_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "SAILPREP_DATABASE_URL", "postgresql+psycopg://sailprep:x@127.0.0.1:1/sailprep"
    )


def test_briefs_still_work_when_the_database_is_down(db_down: None, client: TestClient) -> None:
    resp = client.get(BRIEF)
    assert resp.status_code == 200
    assert resp.json()["conditions"]["wind_max_kt"] == 15
