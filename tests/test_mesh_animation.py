"""Shutter timing and accumulation independent of Metal availability."""

from struct import unpack_from

import pytest

from waxworks.environment.mesh_motion import MeshInterval
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.production.mesh_animation import MeshAnimation


def test_motion_samples_and_seek():
    pytest.importorskip("numpy")
    calls = []

    class Renderer:
        def render_cutaway(self, pose, colors, width, height, **view):
            x = unpack_from("<f", pose.vertices)[0]
            calls.append((x, pose.update))
            assert unpack_from("<3f", colors) == (1, 0, 0)
            return bytes((255 if x > 0.5 else 0, 0, 0, 255))

    def pose(x):
        return [Mesh("grain", "soil", [(x, 0, 0), (x, 0, 1), (x, 1, 0)], [(0, 1, 2)])]

    interval = MeshInterval.between(2, pose(0), 3, pose(1))
    renderer = MeshAnimation(1, 1, {}, {"soil": (1, 0, 0)}, Renderer())
    assert renderer.frame(interval, 2) == bytes((180, 0, 0))
    assert calls == [(0.25, "build"), (0.75, "refit")]
    assert renderer.frame(interval, 2) == bytes((180, 0, 0))
    assert calls[-2:] == [(0.25, "refit"), (0.75, "refit")]


def test_invalid_motion_budget():
    with pytest.raises(ValueError):
        MeshAnimation(1, 1, {}, {"bad": (0, 1, 2)}, object())
    animation = MeshAnimation(1, 1, {}, {}, object())
    for n in [0, 33, 1.5, True]:
        with pytest.raises(ValueError):
            animation.frame(None, n)
