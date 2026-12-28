"""Corner-normal representation and actual glTF buffers preserve welded creases."""

import numpy as np
import pytest

from tests.test_asset_pack import decode_glb, values
from tests.test_mesh_bisect import cube
from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.meta_object import Shader, shader_parameters
from waxworks.mesh import CornerNormalMesh, VertexIndices


def test_capture_and_glb_expansion_preserve_corner_normals_sets_and_canonical_ids():
    source = cube().triangulated().with_vertex_set("tip", VertexIndices((0,)))
    normals = []
    for f in source.triangles:
        a, b, c = np.asarray(source.vertices)[list(f)]
        n = np.cross(b - a, c - a)
        normals.extend([n.tolist()] * 3)
    shaded = CornerNormalMesh(source, normals)
    saved = shaded.to_dict()
    source.vertices[0] = (55, 55, 55)
    normals[0] = [1, 0, 0]
    assert shaded.to_dict() == saved
    shader = Shader(
        "waxworks.shader.primitive",
        "clay",
        "Clay",
        "test",
        parameters=shader_parameters(color=(0.4, 0.4, 0.4), roughness=0.7),
    ).to_dict()
    doc, binary = decode_glb(
        encode_glb([shaded], [shader], dict(copyright="Richard Lee"))
    )
    primitive = doc["meshes"][0]["primitives"][0]
    got = np.asarray(values(doc, binary, primitive["attributes"]["NORMAL"]))
    expected = np.asarray(shaded.corner_normals)[:, [0, 2, 1]] * np.array([1, 1, -1])
    np.testing.assert_allclose(got, expected, atol=1e-7, rtol=0)
    extra = doc["meshes"][0]["extras"]
    ids = extra["waxworks_canonical_vertex_ids"]
    assert len(ids) == 36
    assert extra["waxworks_vertex_sets"]["tip"] == [
        i for i, v in enumerate(ids) if v == 0
    ]
    assert len({tuple(n) for n, i in zip(got, ids) if i == 0}) == 3


def test_invalid_and_oversized_corner_data_rejected():
    mesh = cube().triangulated()
    for normals in [[], [(0, 0, 0)] * 36, [(0, 0, float("nan"))] * 36, [(0, 1)] * 36]:
        with pytest.raises(ValueError):
            CornerNormalMesh(mesh, normals)
    shaded = CornerNormalMesh.from_smooth_mesh(mesh)
    with pytest.raises(ValueError):
        # Ordinary geometry operations must not silently discard supplied shading.
        from waxworks.models.mesh_transform import MeshSnapshot

        MeshSnapshot.capture(shaded)
