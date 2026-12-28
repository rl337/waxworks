"""Original small closed-wedge regressions for MESH32 proposal clipping.

The concave notch deliberately gives selected and excluded normal-support
vertices a short connecting edge. No private character geometry is used.
"""

import math

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import DrawStroke, PolygonMesh


def notched_wedge(gap):
    ring = [
        (-1, -1),
        (1, -1),
        (1, 0.1),
        (0.001, 0.1),
        (0.01 * gap, gap),
        (0, 0),
        (-0.01 * gap, gap),
        (-0.001, 0.1),
        (-1, 0.1),
    ]
    count = len(ring)
    points = [(x, y, z) for x in (-0.25, 0.25) for y, z in ring]
    faces = []
    # Four triangles per side quad avoid a diagonal-dependent area bias.
    for i in range(count):
        j = (i + 1) % count
        quad = (i, j, count + j, count + i)
        centre = len(points)
        points.append(tuple(np.asarray(points)[list(quad)].mean(0)))
        faces.extend((centre, a, b) for a, b in zip(quad, quad[1:] + quad[:1]))
    for x, base, reverse in ((-0.25, 0, True), (0.25, count, False)):
        centre = len(points)
        points.append((x, 0, -0.5))
        for i in range(count):
            j = (i + 1) % count
            faces.append(
                (centre, base + j, base + i)
                if reverse
                else (centre, base + i, base + j)
            )
    return PolygonMesh("original notched wedge", "clay", points, faces).with_vertex_set(
        "original"
    )


@pytest.mark.parametrize(
    "gap,height,expected",
    [(0.02, 0.1, 1 / 8), (0.005, 0.1, 1 / 32), (0.0026, 0.1, 1 / 64), (0.02, 0.01, 1)],
    ids=["wide-notch", "narrow-notch", "sliver-scale", "small-safe-proposal"],
)
def test_hard_angular_support_clips_discontinuous_proposal_without_relaxing_guard(
    tmp_path, gap, height, expected
):
    mesh = notched_wedge(gap)
    saved = mesh.to_dict()
    actions = build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)
    result = actions.sculpt_mesh(
        mesh,
        DrawStroke(
            seed_vertex=14,
            radius_m=0.3,
            strength=1,
            iterations=1,
            normal_m=(0, 0, 1),
            normal_min_dot=0.2,
            height_m=height,
            max_displacement_m=0.1,
        ),
        vertex_set_name="worked",
    )
    after = result.materialize()
    report = result.to_dict()["diagnostics"]
    assert len(mesh.vertices) == 29 and len(mesh.faces) == 54
    assert after.vertex_set("worked").indices == (12, 14, 16)
    assert report["accepted_step_fractions"] == [expected]
    # The first collapse is at notch_depth/proposal_height, up to the tiny
    # transverse slope. The documented dyadic schedule chooses the lower step.
    analytic_limit = gap / height
    if analytic_limit < 1:
        assert expected < analytic_limit < 2 * expected
        assert expected == 2 ** math.floor(math.log2(analytic_limit))
    assert after.vertices[14][2] == pytest.approx(expected * height, abs=1e-14)
    np.testing.assert_array_equal(after.vertices[13], mesh.vertices[13])
    np.testing.assert_array_equal(after.vertices[15], mesh.vertices[15])
    p = np.asarray(mesh.vertices)[np.asarray(mesh.faces)]
    q = np.asarray(after.vertices)[np.asarray(after.faces)]
    n0 = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    n1 = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    assert np.all(np.einsum("ij,ij->i", n0, n1) > 0)
    assert after.vertex_set("original") == mesh.vertex_set("original")
    assert mesh.to_dict() == saved
