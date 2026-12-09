import json
from datetime import date, datetime

import pytest
from conftest import FIXTURES

from sailprep.marine import (
    build_tides_url,
    clock,
    nearest_tide_station,
    parse_marine,
    parse_tide_stations,
    parse_tides,
    sea_heads_ups,
)
from sailprep.models import BoatType


def load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_marine_converts_current_to_knots():
    sea = parse_marine(load("newport_marine.json"))
    assert len(sea) == 6
    assert sea[3].wave_height_m == 0.9 and sea[3].current_kt == pytest.approx(1.6)


def test_inland_water_has_no_sea_state():
    payload = {"hourly": {"time": ["2026-07-18T12:00"], "wave_height": [None]}}
    assert parse_marine(payload) == []


def test_tides_parse_in_station_local_time():
    tides = parse_tides(load("newport_tides.json"))
    assert tides[1].time == datetime(2026, 7, 18, 13, 42) and tides[1].high
    assert "begin_date=20260718" in build_tides_url("8452660", date(2026, 7, 18), date(2026, 7, 18))


def test_nearest_tide_station_within_range():
    stations = parse_tide_stations(load("tide_stations.json"))
    assert nearest_tide_station(stations, 41.49, -71.31).id == "8452660"
    assert nearest_tide_station(stations, 45.4, 10.7) is None  # Lake Garda


def test_sea_heads_ups_name_the_time():
    sea = parse_marine(load("newport_marine.json"))
    tides = parse_tides(load("newport_tides.json"))
    start, end = datetime(2026, 7, 18, 11), datetime(2026, 7, 18, 16)
    notes = sea_heads_ups(BoatType.DINGHY, sea, tides, start, end)
    assert notes == [
        "From 3 pm waves are forecast at 1.1 m, so it could be a wet, bumpy day.",
        "Around 1 pm the current is forecast at 1.6 kt.",
        "During racing: high water at 1:42 pm.",
    ]
    keelboat = sea_heads_ups(BoatType.KEELBOAT, sea, [], start, end)
    assert not any("waves" in n for n in keelboat)


def test_clock_shows_minutes_only_when_needed():
    assert clock(datetime(2026, 1, 1, 13, 42)) == "1:42 pm"
    assert clock(datetime(2026, 1, 1, 0)) == "12 am"


def test_sea_heads_ups_never_give_tactics():
    from test_analysis import TACTICAL_WORDS

    sea = parse_marine(load("newport_marine.json"))
    tides = parse_tides(load("newport_tides.json"))
    for kind in BoatType:
        for note in sea_heads_ups(kind, sea, tides, datetime(2026, 7, 18), datetime(2026, 7, 19)):
            assert not any(w in note.lower() for w in TACTICAL_WORDS), note
