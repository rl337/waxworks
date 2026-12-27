"""Ring-profile control topology and strict transverse cuts after axis rotation."""

import json
import math
from collections import Counter

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import AffineMesh, MeshPlane, MeshTransform
from waxworks.models import UVSphere


@pytest.mark.parametrize("segments", [12, 24, 64, 128])
def test_ring_sphere_control_delivery_matches_legacy_and_closes_welded_poles(segments):
    model = UVSphere(0.7)
    control = model.control_mesh(segments)
    assert control.triangulated().to_dict() == model.mesh(segments)[0].to_dict()
    assert len(control.vertices) == 2 + segments * (segments // 2 - 1)
    assert sum(len(f) == 3 for f in control.faces) == 2 * segments
    assert sum(len(f) == 4 for f in control.faces) == segments * (segments // 2 - 2)
    assert (
        sum(p[2] == -0.7 for p in control.vertices)
        == sum(p[2] == 0.7 for p in control.vertices)
        == 1
    )
    assert all(
        math.isclose(math.hypot(*p), 0.7, abs_tol=2e-15) for p in control.vertices
    )
    edges = Counter(
        (a, b) for f in control.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())
    assert len(control.vertices) - len(edges) // 2 + len(control.faces) == 2
    for f in control.faces:
        if len(f) == 4:
            a, b, c, d = (np.array(control.vertices[i]) for i in f)
            assert abs(np.dot(np.cross(b - a, c - a), d - a)) < 1e-14


@pytest.mark.parametrize("cut_x", [0.5, 0.42, 0.79])
def test_rotated_quad_bands_cut_on_or_between_rings_with_default_guards(cut_x):
    source = UVSphere(1).control_mesh(12, vertex_set_name="original")
    recipe = source.transform_modifier(MeshTransform(rotation_degrees=(0, 90, 0)))
    restored = AffineMesh.from_dict(json.loads(json.dumps(recipe.to_dict())))
    rotated = restored.materialize()
    assert rotated.to_dict() == recipe.materialize().to_dict()
    result = rotated.bisected(
        MeshPlane((cut_x, 0, 0)), keep="negative", vertex_set_name="cut"
    )
    assert all(p[0] <= cut_x + 1e-12 for p in result.vertices)
    assert all(
        abs(result.vertices[i][0] - cut_x) < 1e-12
        for i in result.vertex_set("cut").indices
    )
    edges = Counter(
        (a, b) for f in result.faces for a, b in zip(f, f[1:] + f[:1], strict=True)
    )
    assert all(n == 1 and edges[b, a] == 1 for (a, b), n in edges.items())
    old = [p for p in rotated.vertices if p[0] < cut_x - 1e-9]
    assert result.vertices[: len(old)] == old
    assert set(range(len(old))) <= set(result.vertex_set("original").indices)
    assert not (set(range(len(old))) & set(result.vertex_set("cut").indices))
    assert source.vertex_set("original").indices == tuple(range(len(source.vertices)))


def test_ring_creation_naming_is_opt_in_and_inversion_is_empty():
    model = UVSphere(1)
    assert model.control_mesh(12).vertex_set_names() == ()
    assert (
        len(
            model.control_mesh(12, vertex_set_name="sphere")
            .vertex_set("sphere")
            .indices
        )
        == 62
    )
    assert (
        model.control_mesh(12, vertex_set_name="empty", membership="remove")
        .vertex_set("empty")
        .indices
        == ()
    )
    for kw in (dict(vertex_set_name=" "), dict(membership="toggle")):
        with pytest.raises(ValueError):
            model.control_mesh(12, **kw)


@pytest.mark.acceptance
def test_harlan_uses_ring_sphere_through_the_shared_strict_bisect_action_cli(
    tmp_path, capsys
):
    config = WaxworksConfig(workspace=tmp_path)
    actions = build_injector(config).inject(AssetActions)
    source = (
        UVSphere(1)
        .control_mesh(24, vertex_set_name="sphere")
        .transform_modifier(MeshTransform(rotation_degrees=(0, 90, 0)))
        .materialize()
    )
    plane = MeshPlane((0.79, 0, 0))
    expected = actions.bisect_mesh(
        source, plane, keep="negative", vertex_set_name="temple"
    )
    request = dict(
        source=source.to_dict(),
        plane=plane.to_dict(),
        keep="negative",
        vertex_set_name="temple",
    )
    path = tmp_path / "ring-cut.json"
    path.write_text(json.dumps(request))
    assert main(["assets", "bisect-mesh", "--input", str(path)], config=config) == 0
    assert json.loads(capsys.readouterr().out) == expected.to_dict()
