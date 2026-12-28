"""ANAT-05 component checks for the offline solid solver."""

import pytest

from waxworks.models._soft_body import contact, preserve, stretch


def test_fixed_end_and_slack_sheet():
    p = [[0.0, 0.0, 0.0], [2.0, 0.0, 0.0]]
    stretch(p, [0, 1], [(0, 1)], [1], [0], [0.0], 0.1, False)
    stretch(p, [0, 1], [(0, 1)], [2], [0], [0.0], 0.1, True)
    assert p == [[0, 0, 0], [1, 0, 0]]


def test_signed_volume_and_pins():
    p = [[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 0.3]]
    preserve(p, [0, 0, 0, 1], [(0, 1, 2, 3)], [1 / 6], [0], [0.0], 0.1)
    assert p[-1][2] == pytest.approx(1)


def test_reaction_and_release():
    p = [[0.0, 0.0, z] for z in (-1.0, 0.0, 0.0, 0.0)]
    args = (
        [1.0] * 4,
        [(0, 1, 2, 3)],
        [(1.0, -0.5, -0.25, -0.25)],
        [(0.0, 0.0, 1.0)],
        [0.0],
        [0.0],
    )
    contact(p, *args, [0.0], 0.1)
    assert sum(x[2] for x in p) == pytest.approx(-1)
    assert p[0][2] == pytest.approx(0.5 * p[1][2] + 0.25 * (p[2][2] + p[3][2]))
    p[0][2] = 2.0
    before = [q[:] for q in p]
    contact(p, *args, [0.0], 0.1)
    assert p == before
