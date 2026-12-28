"""Component evidence for LIVE-01. Full shot acceptance is separate."""

import pytest

from waxworks.environment.retiming import RateCurve


def test_growth_holds_during_contact_while_flight_advances():
    growth = RateCurve(((0, 86400), (2, 0), (4, 0), (6, 86400)))
    flight = RateCurve(((0, 1),))
    for t in (4, 2, 3.125, 2.5):
        assert growth.sample(t) == 86400
        assert flight.sample(t) == t
    assert growth.sample(7) == 3 * 86400
    for t, speed in growth.keys[1:]:
        for h in (-0.0001, 0.0001):
            assert (growth.sample(t + h) - growth.sample(t)) / h == pytest.approx(
                speed, abs=0.001
            )


@pytest.mark.parametrize(
    "keys",
    [
        (),
        ((1, 1),),
        ((0, -1),),
        ((0, 1), (0, 2)),
        ((0, float("nan")),),
        ((0, 1), (2, 1), (1, 2)),
    ],
)
def test_bad_curves(keys):
    with pytest.raises(ValueError):
        RateCurve(keys)


def test_seek_and_shutter_samples():
    curve = RateCurve(((0, 1), (1, 1 / 12), (3, 1 / 12)))
    samples = [curve.sample(i / 48) for i in range(145)]
    assert samples[::-1] == [curve.sample(i / 48) for i in reversed(range(145))]
    assert samples[49] - samples[48] == pytest.approx(1 / 576)
    for t in (-1, float("inf")):
        with pytest.raises(ValueError):
            curve.sample(t)
