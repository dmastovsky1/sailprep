from datetime import UTC, datetime

import pytest
from conftest import FIXTURES

from sailprep.buoys import hourly, nearest_station, parse_realtime, parse_stations


def test_parse_realtime_converts_to_knots_and_skips_missing():
    readings = parse_realtime((FIXTURES / "ndbc_nwpr1.txt").read_text())
    assert len(readings) == 5
    assert readings[0].time == datetime(2026, 7, 18, 15, tzinfo=UTC)
    assert readings[0].wind_speed_kt == pytest.approx(9.9, abs=0.05)
    assert readings[1].wind_gust_kt is None


def test_hourly_keeps_the_reading_closest_to_each_hour():
    hours = hourly(parse_realtime((FIXTURES / "ndbc_nwpr1.txt").read_text()))
    # 16:00 is missing, and 16:30 and 16:54 round to 17:00, where the 17:00 reading is closest.
    assert [h.time.hour for h in hours] == [15, 17]
    assert hours[1].wind_direction_deg == 210 and hours[1].wind_speed_kt == pytest.approx(13.6)


def test_nearest_station_only_counts_wind_stations_within_range():
    stations = parse_stations((FIXTURES / "ndbc_stations.xml").read_text())
    assert [s.id for s in stations] == ["NWPR1", "BUZM3"]
    assert nearest_station(stations, 41.49, -71.31).id == "NWPR1"
    assert nearest_station(stations, 40.0, -70.0) is None
