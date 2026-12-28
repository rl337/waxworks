"""MESH-25/32, story criterion51: measured selected-point smoothing response.

Numeric reference is locally measured Blender Mesh Smooth on original fixtures.
This is not a Blender runtime dependency or sculpt/fairing compatibility claim.
"""
import json
from pathlib import Path

import numpy as np
import pytest

from tests.test_mesh_surface import actions
from waxworks.mesh import PolygonMesh, SmoothStroke, VertexIndices

REFERENCE = json.loads(
    (Path(__file__).parent / "fixtures/mesh_smoothing/blender-5.2.2-selected-point.json").read_text()
)
CASES = REFERENCE["cases"]


@pytest.mark.parametrize("case", CASES, ids=[case["id"] for case in CASES])
def test_selected_point_response_matches_measured_reference(case):
    mesh = PolygonMesh(case["id"], "primitive", case["vertices"], case["faces"])
    mesh = mesh.with_vertex_set("pinned", VertexIndices(case["protected_vertices"]))
    before = mesh.to_dict()
    result = actions().sculpt_mesh(
        mesh,
        SmoothStroke(
            seed_vertex=case["seed"],
            radius_m=.05,
            strength=case["factor"],
            iterations=case["iterations"],
            max_displacement_m=2,
            protected_vertices=VertexIndices(case["protected_vertices"]),
        ),
        vertex_set_name="edited",
    )
    report = result.to_dict()["diagnostics"]
    assert report["participants"] == 1
    assert report["line_search_halvings"] == [0] * case["iterations"]
    assert report["accepted_step_fractions"] == [1.] * case["iterations"]
    assert report["max_displacement_m"] < 2
    out = result.materialize()
    assert out.vertex_set("edited").indices == (case["seed"],)
    np.testing.assert_allclose(out.vertices, case["expected_vertices"], atol=REFERENCE["tolerance_m"], rtol=0)
    assert out.faces == mesh.faces and mesh.to_dict() == before
    assert out.vertex_set("pinned").indices == tuple(case["protected_vertices"])
    for i in case["protected_vertices"]:
        assert out.vertices[i] == mesh.vertices[i]


def test_reference_cases_and_measured_sampling_drift_are_explicit():
    ids = [case["id"] for case in CASES]
    assert len(ids) == len(set(ids)) == 24
    assert REFERENCE["operator"] == "bpy.ops.mesh.vertices_smooth"
    assert REFERENCE["blender_version"] == "5.2.2 LTS"
    measured = {c["shape"]: c for c in CASES if c["factor"] == .5 and c["iterations"] == 4}
    # Same nominal circular support but uneven sampling drifts tangentially.
    # The reference establishes why matching this operator is not automatically
    # suitable for preserving a character's sharp rounded corner.
    assert measured["regular-pucker"]["expected_vertices"][0][0] == 0
    assert measured["uneven-sampling"]["expected_vertices"][0][0] > .3
    assert measured["sliver-wedge"]["expected_vertices"][0][0] > .18


@pytest.mark.parametrize("factor,iterations", [(0, 1), (.25, 1), (.5, 1), (.5, 4)])
def test_regular_pinned_bump_has_analytic_height_response(factor, iterations):
    case = next(c for c in CASES if c["shape"] == "regular-pucker"
                and c["factor"] == factor and c["iterations"] == iterations)
    mesh = PolygonMesh("regular", "primitive", case["vertices"], case["faces"])
    out = actions().sculpt_mesh(mesh, SmoothStroke(
        seed_vertex=0, radius_m=.05, strength=factor, iterations=iterations,
        max_displacement_m=2, protected_vertices=VertexIndices(case["protected_vertices"]),
    )).materialize()
    expected_height = case["vertices"][0][2] * (1-factor)**iterations
    assert out.vertices[0][2] == pytest.approx(expected_height, abs=1e-12)
