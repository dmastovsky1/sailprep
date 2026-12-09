from fastapi.testclient import TestClient

from sailprep_api.demo import demo_fetch
from sailprep_api.deps import get_fetcher

PLAN = {
    "waypoints": [
        {"name": "Newport", "latitude": 41.49, "longitude": -71.32},
        {"name": "St David's", "latitude": 32.38, "longitude": -64.68},
    ],
    "departure": "2026-06-19T13:00",
    "timezone": "America/New_York",
    "boat": "j70",
    "speed_kt": 7,
}


def test_passage_forecast_along_the_route(client: TestClient) -> None:
    client.app.dependency_overrides[get_fetcher] = lambda: demo_fetch  # type: ignore[attr-defined]
    resp = client.post("/api/v1/offshore", json=PLAN)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert 625 < body["distance_nm"] < 645
    assert body["legs"][0]["end"] == "St David's"
    assert body["arrival"].startswith("2026-06-23")
    assert len(body["samples"]) > 25
    assert all(s["wind_speed_kt"] is not None for s in body["samples"])
    assert body["watches"][0]["start"] == "2026-06-19T12:00:00"
    assert body["samples"][0]["wave_height_m"] is not None


def test_passage_limits(client: TestClient) -> None:
    assert client.post("/api/v1/offshore", json={**PLAN, "boat": "raft"}).status_code == 404
    slow = client.post("/api/v1/offshore", json={**PLAN, "speed_kt": 2})
    assert slow.status_code == 422 and "10 days" in slow.json()["detail"]
    one = client.post("/api/v1/offshore", json={**PLAN, "waypoints": PLAN["waypoints"][:1]})
    assert one.status_code == 422
