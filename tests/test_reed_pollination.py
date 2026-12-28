from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest


@pytest.mark.parametrize("moving", [False, True])
def test_wing_exposure_preserves_receiver_and_opaque_veins(monkeypatch, moving):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from bee_motion import wing_exposure

    rgb = np.full((8, 8, 3), 0.25, "f")
    depth = np.full((8, 8), 4.0, "f")
    depth[4, 5] = 0.5
    original = depth.copy()

    def part(material, z, c):
        tri = np.array([[[-1, -1, z], [1, -1, z], [0, 1, z]]]) * 0.001
        return SimpleNamespace(
            material=material, triangles=tri, colors=np.full((1, 3), c)
        )

    def draw(tri, color, trans):
        z = tri[0, 0, 2]
        for i in [3] if z < 1.5 else [3, 4, 5]:
            if z < depth[4, i]:
                depth[4, i] = z
                rgb[4, i] = color[0]

    board = SimpleNamespace(
        view=SimpleNamespace(
            w=8, h=8, f=3, eye=(0, 0, 0), front=(0, 0, 1), right=(1, 0, 0), up=(0, 1, 0)
        ),
        bee=SimpleNamespace(
            wing_mesh=lambda pose: [
                part("wing", 2 + 3 * pose.stroke, 0.75),
                part("cuticle", 1, 0.1),
            ]
        ),
        draw=draw,
    )
    wing_exposure(
        board,
        rgb,
        depth,
        0,
        np.eye(3),
        np.zeros(3),
        SimpleNamespace(times=lambda t, fps: [0, 1]),
        24,
        sampler=lambda t: SimpleNamespace(stroke=t if moving else 0, spread=1),
    )
    original[4, 3:5] = [4, 4] if moving else [1, 2]
    np.testing.assert_array_equal(depth, original)
    np.testing.assert_allclose(rgb[4, 3], 0.1)
    np.testing.assert_allclose(rgb[4, 4], 0.33 if moving else 0.41)
    np.testing.assert_allclose(rgb[4, 5], 0.25)
