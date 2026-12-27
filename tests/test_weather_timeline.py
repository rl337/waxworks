"""Environment state is identical when sampled sequentially, backward or resumed."""
from dataclasses import replace

import pytest

from waxworks.environment.weather import WeatherKey, WeatherTimeline


def timeline():
    return WeatherTimeline((WeatherKey(0, (4, 0, 0), 0, .2),
                            WeatherKey(1800, (4, 2, 0), 12, 1),
                            WeatherKey(3600, (4, 2, 0), 0, .2)), seed=42)


def test_seekable_weather_and_analytic_rain():
    weather = timeline()
    sequential = {t: weather.sample(t, (1, 2, 3)) for t in (0, 900, 1800, 2700, 3600)}
    assert {t: weather.sample(t, (1, 2, 3)) for t in reversed(sequential)} == sequential
    assert weather.sample(1800).accumulated_rain_mm == 3
    assert weather.sample(3600).accumulated_rain_mm == 6
    assert weather.sample(7200).accumulated_rain_mm == 6
    assert weather.sample(900).rain_mm_hour == 6
    assert weather.sample(1800).cloud == 1
    assert weather.sample(900).wind[0] > 0
    assert weather.sample(2700).wind[1] > 0


def test_spatial_gusts_do_not_reverse_authored_wind():
    weather = timeline()
    winds = [weather.sample(t, (t/7, 2, 0)).wind for t in range(50)]
    assert all(w[0] > 0 for w in winds)
    assert len(set(winds)) == 50
    assert weather.sample(10) != weather.sample(10, (10, 2, 1))
    assert replace(weather, seed=43).fingerprint != weather.fingerprint


@pytest.mark.parametrize('keys', [(), (WeatherKey(1, (1, 0, 0), 0, 0),),
                                 (WeatherKey(0, (1, 0, 0), 0, 0), WeatherKey(0, (1, 0, 0), 0, 0))])
def test_invalid_timeline(keys):
    with pytest.raises(ValueError):
        WeatherTimeline(keys)


@pytest.mark.parametrize('t', [-1, float('nan'), float('inf')])
def test_invalid_sample(t):
    with pytest.raises(ValueError):
        timeline().sample(t)
