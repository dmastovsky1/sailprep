import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session, sessionmaker

from sailprep_api.config import get_settings
from sailprep_api.db import get_engine
from sailprep_api.deps import get_fetcher
from sailprep_api.main import create_app
from sailprep_api.migrate import upgrade
from sailprep_api.tables import Base

FIXTURES = Path(__file__).parent / "fixtures"


ROUTES = {
    "geocoding": "newport_geocode.json",
    "marine-api": "newport_marine.json",
    "mdapi": "tide_stations.json",
    "datagetter": "newport_tides.json",
}


class FakeFetch:
    """Serves recorded Open-Meteo responses and records the URLs asked for."""

    def __init__(self) -> None:
        self.calls: list[str] = []

    def forecast_calls(self) -> list[str]:
        return [u for u in self.calls if "api.open-meteo.com/v1/forecast" in u]

    def __call__(self, url: str) -> dict[str, Any]:
        self.calls.append(url)
        name = next((f for key, f in ROUTES.items() if key in url), "newport_models.json")
        data: dict[str, Any] = json.loads((FIXTURES / name).read_text())
        return data


@pytest.fixture
def fake_fetch() -> FakeFetch:
    return FakeFetch()


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """The test database (SAILPREP_DATABASE_URL), brought to the latest schema once per run."""
    get_settings.cache_clear()
    url = get_settings().database_url
    upgrade(url)
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(test_engine: Engine) -> Iterator[Session]:
    """A session on an empty database; every table is cleared before each test."""
    with test_engine.begin() as conn:
        names = ", ".join(t.name for t in Base.metadata.sorted_tables)
        conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    with sessionmaker(bind=test_engine)() as session:
        yield session


@pytest.fixture
def client(fake_fetch: FakeFetch, db: Session) -> Iterator[TestClient]:
    get_settings.cache_clear()
    get_engine.cache_clear()
    app = create_app()
    app.dependency_overrides[get_fetcher] = lambda: fake_fetch
    with TestClient(app) as c:
        yield c
    get_engine.cache_clear()
    get_settings.cache_clear()
