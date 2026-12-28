"""MESH-35: polygon normal domains through shared actions/CLI and real exports."""

import json
import math
from threading import Event

import numpy as np
import pytest

from tests.test_asset_pack import decode_glb, values
from waxworks.actions import AssetActions
from waxworks.asset_pack.glb_export import encode_glb
from waxworks.assets.meta_object import Shader, shader_parameters
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    CornerNormalMesh,
    MeshTopologyBudget,
    MeshTopologyStopped,
    MeshTransform,
    PolygonMesh,
    PolygonNormals,
    PythonPolygonNormalKernel,
    VertexIndices,
)
from waxworks.models.primitives import Box, Sphere


def actions(config=None):
    return build_injector(config or WaxworksConfig()).inject(AssetActions)


def wedge():
    return (
        PolygonMesh(
            "wedge",
            "primitive",
            [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0), (0, 0, 1), (1, 0, 1)],
            [(0, 1, 2, 3), (1, 0, 4, 5)],
        )
        .with_vertex_set("rim")
        .with_vertex_set("empty", VertexIndices(()))
    )


def by_corner(result):
    normals = result.materialize().corner_normals
    return {
        key: np.array(n) for key, n in zip(result.corner_sources, normals, strict=True)
    }


def test_unequal_areas_and_coplanar_subdivision_next_to_bend():
    a = PolygonMesh(
        "fan",
        "primitive",
        [(0, 0, 0), (10, 0, 0), (0, 10, 0), (0, 0, 0.1)],
        [(0, 1, 2), (0, 3, 1)],
    )
    b = PolygonMesh(
        "fan",
        "primitive",
        a.vertices + [(10 / 3, 10 / 3, 0)],
        [(0, 1, 4), (1, 2, 4), (2, 0, 4), (0, 3, 1)],
    )
    expected = np.array([0, 1, 1]) / math.sqrt(2)
    for mesh in (a, b):
        r = actions().evaluate_normals(mesh.normal_modifier())
        for (fi, ci), normal in by_corner(r).items():
            if mesh.faces[fi][ci] == 0:
                np.testing.assert_allclose(normal, expected, atol=1e-14, rtol=0)
    old = CornerNormalMesh.from_smooth_mesh(a.triangulated()).corner_normals[0]
    np.testing.assert_allclose(
        old, np.array([0, 1, 100]) / math.sqrt(10001), atol=1e-14, rtol=0
    )
    assert not np.allclose(old, expected)


def test_same_authored_quad_different_delivery_diagonals_keeps_corner_normal_field():
    a = wedge()
    b = PolygonMesh(
        a.name,
        a.role,
        list(a.vertices),
        [(1, 2, 3, 0), a.faces[1]],
        dict(a.vertex_sets),
    )
    results = [actions().evaluate_normals(m.normal_modifier()) for m in (a, b)]
    fields = []
    for m, r in zip((a, b), results, strict=True):
        fields.append(
            {(fi, m.faces[fi][ci]): n for (fi, ci), n in by_corner(r).items()}
        )
    assert fields[0].keys() == fields[1].keys()
    for key in fields[0]:
        np.testing.assert_allclose(fields[0][key], fields[1][key], atol=1e-14, rtol=0)
    # Both are planar quads: the boundary/surface is the same, delivery indices differ.
    assert (
        results[0].materialize().canonical_mesh().triangles
        != results[1].materialize().canonical_mesh().triangles
    )


@pytest.mark.parametrize(
    "smooth,sharp", [(False, ()), ((True, False), ()), (True, ((0, 1),))]
)
def test_flat_mixed_and_explicit_sharp_fans_preserve_canonical_geometry(smooth, sharp):
    m = wedge()
    before = m.to_dict()
    r = actions().evaluate_normals(
        m.normal_modifier(smooth_faces=smooth, sharp_edges=sharp)
    )
    d = by_corner(r)
    np.testing.assert_array_equal(d[0, 0], [0, 0, 1])
    np.testing.assert_array_equal(d[1, 1], [0, 1, 0])
    assert (
        r.corner_fans[0] != r.corner_fans[9]
    )  # different source corners sharing vertex0
    got = r.materialize().canonical_mesh()
    assert got.to_dict() == m.triangulated().to_dict()
    assert m.to_dict() == before and got.vertex_set("empty").indices == ()


def test_open_boundary_vertex_only_bowtie_and_winding_seam():
    m = PolygonMesh(
        "bowtie",
        "primitive",
        [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0)],
        [(0, 1, 2), (0, 3, 4)],
    )
    r = actions().evaluate_normals(m.normal_modifier())
    d = by_corner(r)
    np.testing.assert_array_equal(d[0, 0], [0, 0, 1])
    np.testing.assert_array_equal(d[1, 0], [0, -1, 0])
    assert r.corner_fans[0] != r.corner_fans[3]
    m = wedge()
    m.faces[1] = tuple(reversed(m.faces[1]))
    r = actions().evaluate_normals(m.normal_modifier())
    assert r.winding_seams == ((0, 1),)
    assert r.materialize().canonical_mesh().triangles == m.triangulated().triangles


def test_single_sharp_dart_does_not_force_a_closed_fan_split():
    m = Box(size_m=(2, 2, 2)).control_mesh()
    a = actions().evaluate_normals(m.normal_modifier())
    b = actions().evaluate_normals(m.normal_modifier(sharp_edges=((0, 1),)))
    assert len(set(a.corner_fans)) == len(set(b.corner_fans)) == 8
    np.testing.assert_allclose(
        a.materialize().corner_normals,
        b.materialize().corner_normals,
        atol=1e-15,
        rtol=0,
    )


def test_nonplanar_newell_quad_and_scale_translation_without_world_area_cutoff():
    m = PolygonMesh(
        "warped",
        "primitive",
        [(0, 0, 0), (1, 0, 0), (1, 1, 0.2), (0, 1, 0)],
        [(0, 1, 2, 3)],
    )
    expected = np.array([-0.1, -0.1, 1])
    expected /= np.linalg.norm(expected)
    r = actions().evaluate_normals(m.normal_modifier(smooth_faces=False))
    for n in r.materialize().corner_normals:
        np.testing.assert_allclose(n, expected, atol=1e-14, rtol=0)
    a = wedge()
    reference = actions().evaluate_normals(a.normal_modifier())
    for scale, offset in [
        (1e-10, (0, 0, 0)),
        (1e6, (1e8, -1e8, 1e8)),
        (1, (100, -100, 100)),
    ]:
        changed = a.transformed(
            MeshTransform(scale=(scale, scale, scale), translation_m=offset)
        )
        actual = actions().evaluate_normals(changed.normal_modifier())
        np.testing.assert_allclose(
            actual.materialize().corner_normals,
            reference.materialize().corner_normals,
            atol=1e-10,
            rtol=0,
        )


@pytest.mark.parametrize(
    "kind", ["concave", "crossed-warped", "nonmanifold", "cancelling"]
)
def test_undefined_or_unsupported_geometry_fails_without_source_mutation(kind):
    if kind == "concave":
        m = PolygonMesh(
            "x",
            "primitive",
            [(0, 0, 0), (2, 0, 0), (0.2, 0.2, 0), (0, 2, 0)],
            [(0, 1, 2, 3)],
        )
    elif kind == "crossed-warped":
        m = PolygonMesh(
            "x",
            "primitive",
            [(0, 0, 0), (1, 1, 0.1), (0, 1, 0), (1, 0, 0)],
            [(0, 1, 2, 3)],
        )
    elif kind == "nonmanifold":
        m = PolygonMesh(
            "x",
            "primitive",
            [(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1), (0, -1, 0)],
            [(0, 1, 2), (1, 0, 3), (0, 1, 4)],
        )
    else:
        m = PolygonMesh(
            "x",
            "primitive",
            [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 0, 0)],
            [(0, 1, 2), (0, 2, 3)],
        )
    before = m.to_dict()
    with pytest.raises(ValueError):
        actions().evaluate_normals(m.normal_modifier())
    assert m.to_dict() == before


@pytest.mark.parametrize(
    "options",
    [
        {"smooth_faces": [True]},
        {"smooth_faces": [1, 0]},
        {"sharp_edges": ((0, 2),)},
        {"sharp_edges": ((0, 1), (1, 0))},
    ],
)
def test_invalid_policy_capture_rejects(options):
    m = wedge()
    before = m.to_dict()
    with pytest.raises(ValueError):
        m.normal_modifier(**options)
    assert m.to_dict() == before


def test_capture_codec_independent_results_budget_stops_and_legacy_default():
    m = wedge()
    recipe = m.normal_modifier()
    saved = recipe.to_dict()
    m.vertices[0] = (10, 10, 10)
    assert recipe.to_dict() == saved
    restored = PolygonNormals.from_dict(json.loads(json.dumps(saved)))
    a = actions().evaluate_normals(recipe)
    b = actions().evaluate_normals(restored)
    assert a.to_dict() == b.to_dict()
    exposed = a.materialize().canonical_mesh()
    exposed.vertices[0] = (7, 7, 7)
    assert b.materialize().canonical_mesh().vertices[0] == (0, 0, 0)
    assert (
        a.geometry_sha256
        == actions()
        .evaluate_normals(
            PolygonNormals.from_dict({**saved, "smooth_faces": [False, False]})
        )
        .geometry_sha256
    )
    assert (
        a.source_sha256
        != actions()
        .evaluate_normals(
            PolygonNormals.from_dict({**saved, "smooth_faces": [False, False]})
        )
        .source_sha256
    )
    stop = Event()
    stop.set()
    with pytest.raises(MeshTopologyStopped):
        actions().evaluate_normals(recipe, budget=MeshTopologyBudget(cancellation=stop))
    with pytest.raises(ValueError):
        actions().evaluate_normals(recipe, budget=MeshTopologyBudget(max_triangles=1))
    with pytest.raises(ValueError, match="Expanded"):
        actions().evaluate_normals(
            recipe, budget=MeshTopologyBudget(max_vertex_set_memberships=6)
        )
    with pytest.raises(ValueError):
        PolygonNormals.from_dict({**saved, "policy": "future"})


@pytest.mark.parametrize(
    "change", ["coordinates", "sets", "corner-lineage", "fan", "normal"]
)
def test_injected_kernel_cannot_change_geometry_or_return_malformed_result(change):
    class Broken(PythonPolygonNormalKernel):
        def evaluate(self, recipe, *, budget, checkpoint):
            r = super().evaluate(recipe, budget=budget, checkpoint=checkpoint)
            if change in ("coordinates", "sets"):
                m = r._shaded.canonical_mesh()
                if change == "coordinates":
                    m.vertices[0] = (3, 3, 3)
                else:
                    m = m.with_vertex_set("unrequested")
                object.__setattr__(
                    r, "_shaded", CornerNormalMesh(m, r._shaded.corner_normals)
                )
            elif change == "corner-lineage":
                object.__setattr__(
                    r, "corner_sources", ((99, 0),) + r.corner_sources[1:]
                )
            elif change == "fan":
                object.__setattr__(r, "corner_fans", (-1,) + r.corner_fans[1:])
            else:
                object.__setattr__(
                    r._shaded,
                    "corner_normals",
                    ((0.0, 0.0, 0.0),) + r._shaded.corner_normals[1:],
                )
            return r

    class Config(WaxworksConfig):
        def get_polygon_normal_kernel_class(self):
            return Broken

    m = wedge()
    before = m.to_dict()
    with pytest.raises(ValueError):
        actions(Config()).evaluate_normals(m.normal_modifier())
    assert m.to_dict() == before


def test_finite_subdivision_polygons_then_normals_preserve_cage_and_evaluated_sets():
    a = actions()
    for primitive in (Box(size_m=(2, 2, 2)), Sphere(radius_m=1)):
        cage = (
            primitive.control_mesh()
            .with_vertex_set("control")
            .with_vertex_set("empty", VertexIndices(()))
        )
        saved = cage.to_dict()
        for level in (0, 1, 2):
            surface = cage.subdivision_modifier(levels=level)
            evaluated = a.evaluate_subdivision(surface).materialize()
            before = evaluated.to_dict()
            assert all(len(f) == 4 for f in evaluated.faces)
            result = a.evaluate_normals(evaluated.normal_modifier())
            m = result.materialize().canonical_mesh()
            assert m.to_dict() == evaluated.triangulated().to_dict()
            assert evaluated.to_dict() == before and cage.to_dict() == saved
            assert len(cage.vertices) in (8, 26)
            assert len(m.vertices) == surface.logical_vertex_count
            assert m.vertex_set("empty").indices == ()
            n = np.array(result.materialize().corner_normals)
            ids = np.array(m.triangles).ravel()
            v = np.array(m.vertices)[ids]
            assert np.all(np.einsum("ij,ij->i", n, v) > 0)


def test_actual_glb_buffers_and_shared_cli(tmp_path, capsys):
    m = wedge()
    r = actions().evaluate_normals(m.normal_modifier(sharp_edges=((0, 1),)))
    shaded = r.materialize()
    shader = Shader(
        "waxworks.shader.primitive",
        "primitive",
        "test",
        "test",
        parameters=shader_parameters(color=(0.4, 0.4, 0.4)),
    ).to_dict()
    doc, binary = decode_glb(
        encode_glb([shaded], [shader], dict(copyright="Richard Lee"))
    )
    part = doc["meshes"][0]
    prim = part["primitives"][0]
    xyz = np.array(m.vertices)[np.array(m.triangulated().triangles).ravel()][
        :, [0, 2, 1]
    ] * np.array([1, 1, -1])
    expected = np.array(shaded.corner_normals)[:, [0, 2, 1]] * np.array([1, 1, -1])
    np.testing.assert_allclose(
        values(doc, binary, prim["attributes"]["POSITION"]), xyz, atol=1e-7, rtol=0
    )
    np.testing.assert_allclose(
        values(doc, binary, prim["attributes"]["NORMAL"]), expected, atol=1e-7, rtol=0
    )
    assert len(set(part["extras"]["waxworks_canonical_vertex_ids"])) == len(m.vertices)
    path = tmp_path / "normals.json"
    path.write_text(json.dumps(m.normal_modifier(sharp_edges=((0, 1),)).to_dict()))
    assert main(["assets", "mesh-normals", "--input", str(path)]) == 0
    assert json.loads(capsys.readouterr().out) == json.loads(json.dumps(r.to_dict()))


def test_rotation_covariance_and_shared_evaluation_deadline():
    m = wedge()
    rotated = m.transformed(MeshTransform(rotation_degrees=(0, 0, 90)))
    r = actions().evaluate_normals(rotated.normal_modifier())
    expected = np.array([-1, 0, 1]) / math.sqrt(2)
    np.testing.assert_allclose(by_corner(r)[0, 0], expected, atol=1e-14, rtol=0)
    recipe = m.normal_modifier()
    with pytest.raises(MeshTopologyStopped):
        actions().evaluate_normals(recipe, budget=MeshTopologyBudget(max_seconds=1e-12))
    stop = Event()

    class Cancelling(PythonPolygonNormalKernel):
        def evaluate(self, recipe, *, budget, checkpoint):
            r = super().evaluate(recipe, budget=budget, checkpoint=checkpoint)
            stop.set()
            return r

    class Config(WaxworksConfig):
        def get_polygon_normal_kernel_class(self):
            return Cancelling

    with pytest.raises(MeshTopologyStopped):
        actions(Config()).evaluate_normals(
            recipe, budget=MeshTopologyBudget(cancellation=stop)
        )


def test_backend_cannot_merge_a_forbidden_sharp_partition_or_return_coherent_wrong_normals():
    class InvalidPartition(PythonPolygonNormalKernel):
        def evaluate(self, recipe, *, budget, checkpoint):
            valid = super().evaluate(recipe, budget=budget, checkpoint=checkpoint)
            source = recipe.to_dict()["source"]
            alternate = PolygonMesh(**source).normal_modifier(smooth_faces=True)
            wrong = super().evaluate(alternate, budget=budget, checkpoint=checkpoint)
            object.__setattr__(valid, "_shaded", wrong._shaded)
            object.__setattr__(valid, "corner_fans", wrong.corner_fans)
            return valid

    class WrongNormal(PythonPolygonNormalKernel):
        def evaluate(self, recipe, *, budget, checkpoint):
            valid = super().evaluate(recipe, budget=budget, checkpoint=checkpoint)
            mesh = valid._shaded.canonical_mesh()
            object.__setattr__(
                valid,
                "_shaded",
                CornerNormalMesh(mesh, [(0, 0, 1)] * (3 * len(mesh.triangles))),
            )
            return valid

    for kernel, recipe in (
        (InvalidPartition, wedge().normal_modifier(sharp_edges=((0, 1),))),
        (WrongNormal, wedge().normal_modifier()),
    ):

        class Config(WaxworksConfig):
            def get_polygon_normal_kernel_class(self):
                return kernel

        with pytest.raises(ValueError, match="policy"):
            actions(Config()).evaluate_normals(recipe)


def test_subdivision_creases_and_normal_fan_edges_are_explicit_independent_policies():
    m = Box(size_m=(2, 2, 2)).control_mesh().with_vertex_set("control")
    edges = sorted(
        {
            tuple(sorted((a, b)))
            for face in m.faces
            for a, b in zip(face, face[1:] + face[:1])
        }
    )
    ev = actions().evaluate_subdivision(
        m.subdivision_modifier(levels=1, sharp_edges=edges)
    )
    polygons = ev.materialize()
    smooth = actions().evaluate_normals(polygons.normal_modifier())
    sharp = actions().evaluate_normals(
        polygons.normal_modifier(sharp_edges=ev.sharp_edges)
    )
    assert (
        smooth.materialize().canonical_mesh().to_dict()
        == sharp.materialize().canonical_mesh().to_dict()
    )
    assert len(set(sharp.corner_fans)) > len(set(smooth.corner_fans))
    assert (
        smooth.geometry_sha256 == sharp.geometry_sha256
        and smooth.policy_sha256 != sharp.policy_sha256
    )
    assert m.vertex_set("control").indices == tuple(range(8))
