import urllib.parse
from datetime import date, datetime, timedelta

import pytest
from test_analysis import TACTICAL_WORDS

from sailprep.boats import get_boat
from sailprep.offshore import (
    Waypoint,
    forecast_route,
    interpolate,
    leg_nm,
    passage_heads_ups,
    plan_samples,
    watches,
)

NEWPORT = Waypoint("Newport", 41.49, -71.32)
BERMUDA = Waypoint("St David's", 32.38, -64.68)
MID = Waypoint("Gulf Stream entry", 38.5, -69.0)


def fake_route_fetch(url: str):
    """Every location: wind building 1 kt per 6 hours from 8 kt, SW, waves 1 m (3 m later)."""
    q = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
    first = date.fromisoformat(q["start_date"][0])
    last = date.fromisoformat(q["end_date"][0])
    times = []
    t = datetime.combine(first, datetime.min.time())
    while t.date() <= last:
        times.append(t)
        t += timedelta(hours=1)
    iso = [t.strftime("%Y-%m-%dT%H:%M") for t in times]
    n = len(q["latitude"][0].split(","))
    if "marine" in url:
        one = {
            "hourly": {
                "time": iso,
                "wave_height": [1.0 if i < 60 else 3.0 for i in range(len(iso))],
            }
        }
    else:
        h: dict = {"time": iso}
        for name, off in (("gfs_seamless", 0), ("ecmwf_ifs025", 1), ("icon_seamless", -1)):
            speed = [8 + i / 6 + off for i in range(len(iso))]
            h[f"wind_speed_10m_{name}"] = speed
            h[f"wind_gusts_10m_{name}"] = [s * 1.3 for s in speed]
            h[f"wind_direction_10m_{name}"] = [225] * len(iso)
            h[f"temperature_2m_{name}"] = [20] * len(iso)
            h[f"precipitation_{name}"] = [0] * len(iso)
        one = {"hourly": h}
    return [one] * n if n > 1 else one


def test_newport_bermuda_is_about_635_nm():
    assert leg_nm(NEWPORT, BERMUDA) == pytest.approx(635, abs=10)


def test_interpolate_ends_and_middle():
    assert interpolate(NEWPORT, BERMUDA, 0) == pytest.approx((41.49, -71.32), abs=0.01)
    assert interpolate(NEWPORT, BERMUDA, 1) == pytest.approx((32.38, -64.68), abs=0.01)
    lat, _ = interpolate(NEWPORT, BERMUDA, 0.5)
    assert 36 < lat < 37.5


def test_samples_every_three_hours_and_at_each_waypoint():
    dep = datetime(2026, 6, 19, 13)
    samples = plan_samples([NEWPORT, MID, BERMUDA], dep, 7)
    assert samples[0].time == dep and samples[0].distance_nm == 0
    assert samples[-1].distance_nm == pytest.approx(
        leg_nm(NEWPORT, MID) + leg_nm(MID, BERMUDA), abs=0.2
    )
    gaps = {
        (b.time - a.time).total_seconds() / 3600 for a, b in zip(samples, samples[1:], strict=False)
    }
    assert max(gaps) <= 3
    assert {s.leg for s in samples} == {0, 1}


def test_long_passages_are_capped():
    far = Waypoint("Lisbon", 38.7, -9.1)
    assert len(plan_samples([NEWPORT, far], datetime(2026, 6, 1), 5)) <= 62


def test_bad_plans_are_rejected():
    with pytest.raises(ValueError):
        plan_samples([NEWPORT], datetime(2026, 6, 1), 7)
    with pytest.raises(ValueError):
        plan_samples([NEWPORT, BERMUDA], datetime(2026, 6, 1), 0)


def test_route_forecast_watches_and_heads_ups():
    samples = forecast_route(
        plan_samples([NEWPORT, BERMUDA], datetime(2026, 6, 19, 13), 7),
        "America/New_York",
        fake_route_fetch,
    )
    assert samples[0].wind_speed_kt == pytest.approx(8 + 13 / 6, abs=0.1)
    assert samples[0].wind_max_kt - samples[0].wind_min_kt == pytest.approx(2)
    ws = watches(samples)
    assert ws[0].start == datetime(2026, 6, 19, 12) and ws[0].direction_label == "SW"
    notes = passage_heads_ups(get_boat("j70"), samples)
    assert any(n.startswith("Around ") and "reefing" in n for n in notes)
    assert any("waves are forecast at 3.0 m" in n for n in notes)
    for n in notes:
        assert not any(w in n.lower() for w in TACTICAL_WORDS), n
