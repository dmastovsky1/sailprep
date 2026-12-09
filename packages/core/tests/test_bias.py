import random
from datetime import datetime, timedelta

import pytest

from sailprep.bias import MIN_SAMPLES, Pair, apply, fit, mean_abs_error, sector, time_bucket
from sailprep.models import HourlyForecast


def pair(error: float, day: int = 0, hour: int = 14, direction: float = 200, turn: float = 0):
    return Pair(
        "gfs",
        datetime(2026, 7, 1, hour) + timedelta(days=day),
        forecast_speed_kt=12,
        forecast_direction_deg=direction,
        observed_speed_kt=12 + error,
        observed_direction_deg=direction + turn,
        age_days=0,
    )


def test_sectors_and_buckets():
    assert [sector(d) for d in (0, 22, 23, 90, 200, 350)] == [0, 0, 1, 2, 4, 0]
    assert [time_bucket(datetime(2026, 7, 1, h)) for h in (9, 12, 18)] == [
        "morning",
        "afternoon",
        "evening",
    ]


def test_no_correction_until_enough_samples():
    assert fit([pair(3)] * (MIN_SAMPLES - 1)) == {}
    table = fit([pair(3, turn=10)] * MIN_SAMPLES)
    c = table[("gfs", 4, "afternoon")]
    # 5 samples of +3 kt shrunk by 2 pseudo-samples: 15 / 7.
    assert c.speed_kt == 2.1 and c.direction_deg == 7 and c.samples == MIN_SAMPLES


def test_old_observations_count_for_less():
    fresh = [pair(4)] * 5
    old = [Pair(**{**pair(-4).__dict__, "age_days": 90})] * 5
    assert fit(fresh + old)[("gfs", 4, "afternoon")].speed_kt > 2


def test_apply_only_touches_matching_groups():
    table = fit([pair(3)] * 10)
    hours = [
        HourlyForecast(datetime(2026, 8, 1, 14), 12, 16, 200, 20, 0),
        HourlyForecast(datetime(2026, 8, 1, 9), 12, 16, 200, 20, 0),  # morning: no data
    ]
    out = apply({"gfs": hours, "icon": hours}, table)
    assert out["gfs"][0].wind_speed_kt == 14.5 and out["gfs"][0].wind_gust_kt == 18.5
    assert out["gfs"][1] == hours[1]
    assert out["icon"] == hours


def test_corrections_reduce_error_at_a_venue_with_a_sea_breeze():
    """The phase 3 gate: a model that misses an afternoon sea breeze by about 4 kt."""
    rng = random.Random(7)

    def day(d: int) -> list[Pair]:
        return [
            Pair(
                "gfs",
                datetime(2026, 6, 1, h) + timedelta(days=d),
                forecast_speed_kt=10,
                forecast_direction_deg=210,
                observed_speed_kt=10 + (4 if 13 <= h <= 16 else 0) + rng.gauss(0, 1.5),
                observed_direction_deg=210 + rng.gauss(0, 8),
                age_days=40 - d,
            )
            for h in range(9, 18)
        ]

    train = [p for d in range(30) for p in day(d)]
    test = [p for d in range(30, 40) for p in day(d)]
    table = fit(train)
    assert mean_abs_error(test, table) < 0.75 * mean_abs_error(test)


def test_the_more_accurate_model_earns_more_weight():
    from sailprep.bias import model_skill

    good = [Pair(**{**pair(0.5).__dict__, "model": "ecmwf"})] * 12
    bad = [Pair(**{**pair(4).__dict__, "model": "gfs"})] * 12
    few = [Pair(**{**pair(0).__dict__, "model": "icon"})] * 3
    skill = model_skill(good + bad + few)
    assert set(skill) == {"ecmwf", "gfs"}
    assert skill["ecmwf"].weight > 1 > skill["gfs"].weight
    assert skill["ecmwf"].weight + skill["gfs"].weight == pytest.approx(2, abs=0.02)
    assert skill["gfs"].error_kt == 4
    assert model_skill(good) == {}
