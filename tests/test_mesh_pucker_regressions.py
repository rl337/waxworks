"""MESH-34/criterion53: a tiny folded fan with fixed bank/corner landmarks.

Original synthetic data. Raw numerical proposals are NOT guarded FairingStroke
results; explicit authoring and complete-surface validation remain separate.
"""

import numpy as np
import pytest

from tests.test_mesh_surface import actions
from waxworks.mesh import PolygonMesh, VertexIndices
from waxworks.models.mesh_fairing import fairing_displacement

FACES = np.array(
    [[6, 4, 3], [6, 5, 4], [0, 1, 5], [1, 2, 5], [0, 5, 6], [2, 3, 4], [2, 4, 5]]
)
POINTS = np.array(
    [
        [-0.05, -0.05, 0],
        [0, -0.055, 0],
        [0.05, -0.05, 0],
        [0.05, 0.05, 0],
        [0.015, 0.050001, 0.00001],
        [-0.01, 0.049999, 0.000005],
        [-0.05, 0.05, 0],
    ]
)
FREE = [4, 5]
FIXED = [0, 1, 2, 3, 6]


def independent_fem_reference(points, faces, free, time_step):
    """Dense linear-element gradient assembly, independent of cotangent backend."""
    stiffness = np.zeros((len(points), len(points)))
    mass = np.zeros(len(points))
    for face in faces:
        tri = points[face]
        cross = np.cross(tri[1] - tri[0], tri[2] - tri[0])
        double_area = np.linalg.norm(cross)
        normal = cross / double_area
        gradients = np.array(
            [
                np.cross(normal, tri[(i + 2) % 3] - tri[(i + 1) % 3]) / double_area
                for i in range(3)
            ]
        )
        local = double_area / 2 * (gradients @ gradients.T)
        stiffness[np.ix_(face, face)] += local
        mass[face] += double_area / 6
    matrix = np.diag(mass[free]) + time_step * stiffness[np.ix_(free, free)]
    rhs = -time_step * (stiffness @ points)[free]
    delta = np.zeros_like(points)
    delta[free] = np.linalg.solve(matrix, rhs)
    return delta, matrix, rhs


def normals(points):
    t = points[FACES]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    length = np.linalg.norm(n, axis=1)
    assert length.min() > 0
    return n / length[:, None]


@pytest.mark.parametrize("scale", [0.1, 1, 10])
def test_frozen_metric_pucker_proposal_matches_independent_solve(scale):
    points = POINTS * scale
    dt = 1e-4 * scale**2
    raw, receipt = fairing_displacement(
        points,
        FACES,
        FREE,
        time_step_m2=dt,
        relative_tolerance=1e-10,
        max_iterations=2000,
        checkpoint=lambda: None,
    )
    delta = np.array(raw)
    reference, matrix, rhs = independent_fem_reference(points, FACES, FREE, dt)
    np.testing.assert_allclose(delta, reference, atol=1e-10 * scale, rtol=0)
    np.testing.assert_array_equal(delta[FIXED], 0)
    assert np.linalg.norm(matrix @ delta[FREE] - rhs) < 1e-14 * scale**3
    assert receipt["independently_recomputed"] and receipt["raw_proposal_only"]
    mesh = PolygonMesh("folded-fan", "primitive", points.tolist(), FACES.tolist())
    mesh = mesh.with_vertex_set("banks", VertexIndices(FIXED))
    saved = mesh.to_dict()
    displaced = actions().displace_mesh(
        mesh, delta.tolist(), vertices=VertexIndices(FREE)
    )
    assert displaced.vertex_set("banks").indices == tuple(FIXED)
    assert displaced.faces == mesh.faces and mesh.to_dict() == saved
    result = np.asarray(displaced.vertices)
    assert normals(points)[:, 2].min() < 0
    assert normals(result)[:, 2].min() > 0.9999
    assert max(abs(result[:, 2])) < 4e-8 * scale
    assert np.linalg.norm(delta, axis=1).max() < 2e-5 * scale
    # Banks and the two corner endpoints remain exact, including coordinates.
    np.testing.assert_array_equal(result[FIXED], points[FIXED])


def test_normal_only_flattening_cannot_fix_a_folded_parameter_triangle():
    flat = POINTS.copy()
    flat[FREE, 2] = 0
    assert normals(flat)[:, 2].min() < 0
    # A representative unqualified averaging step moves much farther than the
    # qualified local repair. This is not a universal rejection of Mesh Smooth.
    neighbours = set(FACES[np.any(FACES == 4, axis=1)].ravel()) - {4}
    average = POINTS[list(neighbours)].mean(0)
    assert np.linalg.norm(0.5 * (average - POINTS[4])) > 1e-3
