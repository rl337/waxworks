"""MESH-09. Inspect the delivered solids independently of sampling."""

from collections import Counter
from math import pi, sin, tau

import pytest

from waxworks.models import MeshObject, Rod, Shell


def volume(model: MeshObject):
    (part,) = model.mesh(32)
    edges = Counter()
    total = 0
    for i, j, k in part.triangles:
        edges.update([(i, j), (j, k), (k, i)])
        (x, y, z), (a, b, c), (u, v, w) = [part.vertices[h] for h in (i, j, k)]
        total += x * (b * w - c * v) + y * (c * u - a * w) + z * (a * v - b * u)
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())
    return total / 6


def test_rod_sections_and_caps():
    points = [(0, 0, 0), (0, 0, 2)]
    model = Rod(points, 0.2, 0.1)
    points.clear()
    assert volume(model) == pytest.approx(32 * sin(tau / 32) * 0.2 * 0.1)
    bent = Rod(
        [(0, 0, 0), (0, 0, 1), (1, 0, 1)], [0.1, 0.2, 0.3], 0.05, twist=[0, 0, pi / 2]
    )
    assert bent.sections(12)[-1][0] == pytest.approx((1, 0.3, 1))
    assert volume(bent) > 0


def test_shell_scale_and_boundary():
    model = Shell(
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0)],
        [(0, 1, 2), (1, 3, 2)],
        [(0, 0, 2)] * 4,
        [0.1, 0.1, 0.2, 0.2],
    )
    assert volume(model) == pytest.approx(0.15)
    assert model.surface([1, 1, 1, 0.5])[-1] == (1, 1, 0.1)
    assert model.mesh()[0].vertices[-1] == (1, 1, 0.2)
    with pytest.raises(ValueError):
        model.surface(0)


@pytest.mark.parametrize(
    "bad",
    [
        lambda: Rod([(0, 0, 0)] * 2, 1),
        lambda: Rod([(0, 0, 0), (0, 0, 2), (0, 0, 1)], 1),
        lambda: Rod([(0, 0, 0), (0, 1, 0)], -1),
        lambda: Rod([(0, 0, 0), (0, 1, 0)], 1, axis=(0, 1, 0)).mesh(),
        lambda: Shell(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 2, 1)], [(0, 0, 1)] * 3, 1
        ),
        lambda: Shell(
            [(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 1, 2)] * 2, [(0, 0, 1)] * 3, 1
        ),
    ],
)
def test_invalid_inputs(bad):
    with pytest.raises(ValueError):
        bad()
