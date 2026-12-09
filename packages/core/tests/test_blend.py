from datetime import date, datetime

import pytest

from sailprep.blend import consensus, spread
from sailprep.forecast import build_models_url, get_models
from sailprep.models import HourlyForecast, Venue

VENUE = Venue("X", 41.49, -71.33, "America/New_York")


def hour(speed: float, direction: float, h: int = 12) -> HourlyForecast:
    return HourlyForecast(datetime(2026, 7, 18, h), speed, speed + 4, direction, 20, 0)


def test_models_url_asks_for_every_model_over_the_range():
    url = build_models_url(VENUE, date(2026, 7, 18), date(2026, 7, 20))
    assert "models=gfs_seamless%2Cecmwf_ifs025%2Cicon_seamless%2Cgfs_hrrr" in url
    assert "start_date=2026-07-18" in url and "end_date=2026-07-20" in url


def test_get_models_parses_each_model_and_drops_missing_hours(models_fetch):
    runs = get_models(VENUE, date(2026, 7, 18), date(2026, 7, 18), models_fetch)
    assert set(runs) == {"gfs", "ecmwf", "icon", "hrrr"}
    assert len(runs["gfs"]) == 24 and len(runs["hrrr"]) == 12
    assert runs["ecmwf"][12].wind_speed_kt == runs["gfs"][12].wind_speed_kt + 1


def test_models_without_data_are_left_out():
    payload = {"hourly": {"time": ["2026-07-18T12:00"], "wind_speed_10m_gfs_hrrr": [None]}}
    assert get_models(VENUE, date(2026, 7, 18), date(2026, 7, 18), lambda url: payload) == {}


def test_consensus_is_the_mean_of_the_models(models_fetch):
    runs = get_models(VENUE, date(2026, 7, 18), date(2026, 7, 18), models_fetch)
    blended = consensus(runs)
    assert len(blended) == 24
    assert [h.wind_speed_kt for h in blended] == [h.wind_speed_kt for h in runs["gfs"]]
    assert blended[15].wind_direction_deg == runs["gfs"][15].wind_direction_deg


def test_consensus_averages_direction_across_north():
    blended = consensus({"a": [hour(10, 350)], "b": [hour(14, 10)]})
    assert blended[0].wind_direction_deg % 360 == 0
    assert blended[0].wind_speed_kt == 12


def test_weights_pull_the_consensus_toward_the_better_model():
    blended = consensus({"a": [hour(10, 180)], "b": [hour(20, 180)]}, {"a": 3, "b": 1})
    assert blended[0].wind_speed_kt == pytest.approx(12.5)


def test_spread_reports_range_and_model_count(models_fetch):
    runs = get_models(VENUE, date(2026, 7, 18), date(2026, 7, 18), models_fetch)
    s = spread(runs)
    assert s[0].models == 4 and s[20].models == 3
    assert s[12].wind_max_kt - s[12].wind_min_kt == pytest.approx(2)
    assert s[12].direction_range_deg == 10
