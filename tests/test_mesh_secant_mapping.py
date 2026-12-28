"""MESH-29/criterion55: a valid smooth map can reverse a sampled triangle.

Original synthetic example. This tests a representation failure, not a defect in
an independently verified differential or permission to accept inverted faces.
"""

import numpy as np
import pytest

from tests.test_mesh_surface import actions
from waxworks.mesh import PolygonMesh, VertexIndices


@pytest.mark.parametrize("curvature", [0.2, 0.5])
def test_positive_smooth_jacobian_does_not_certify_secant_triangle_orientation(
    curvature,
):
    p = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.5, 0.01, 0.0]])
    source = PolygonMesh(
        "thin-triangle", "primitive", p.tolist(), [(0, 1, 2)]
    ).with_vertex_set("landmarks", VertexIndices([0, 1, 2]))
    saved = source.to_dict()
    delta = np.zeros_like(p)
    delta[:, 1] = curvature * p[:, 0] ** 2
    out = actions().displace_mesh(source, delta.tolist())
    q = np.asarray(out.vertices)
    before = np.cross(p[1] - p[0], p[2] - p[0])
    after = np.cross(q[1] - q[0], q[2] - q[0])
    assert before[2] > 0 and after[2] < 0
    assert source.to_dict() == saved and out.vertex_set("landmarks").indices == (
        0,
        1,
        2,
    )
    for x in np.linspace(0, 1, 17):
        J = np.array([[1.0, 0.0, 0.0], [2 * curvature * x, 1.0, 0.0], [0.0, 0.0, 1.0]])
        assert np.linalg.det(J) == pytest.approx(1)
        np.testing.assert_array_equal(np.cross(J[:, 0], J[:, 1]), [0, 0, 1])
    # Positional correspondence includes an in-plane component; projecting onto
    # the normal cannot establish distance to a BOUNDED target surface patch.
    linear = (q[0] + q[1]) / 2
    exact = (p[0] + p[1]) / 2
    exact[1] += curvature * exact[0] ** 2
    assert np.linalg.norm(linear - exact) == pytest.approx(curvature / 4)
    assert np.dot(linear - exact, [0, 0, 1]) == 0
    inverse_y = linear[1] - curvature * linear[0] ** 2
    assert inverse_y > 0.01  # Witness lies outside the original bounded triangle.


def test_linear_shear_control_preserves_the_same_sampled_triangle_orientation():
    p = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.5, 0.01, 0.0]])
    J = np.array([[1.0, 0.0, 0.0], [0.5, 1.0, 0.0], [0.0, 0.0, 1.0]])
    q = p @ J.T
    assert np.cross(q[1] - q[0], q[2] - q[0])[2] == pytest.approx(0.01)
