"""MESH-39: direction-driven shell construction through the shared action."""

import copy
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    MeshPlane,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
)
from waxworks.models import UVSphere


def actions():
    return build_injector(WaxworksConfig()).inject(AssetActions)


def panel():
    return PolygonMesh(
        "panel",
        "test",
        [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)],
        [(0, 1, 2, 3)],
        {"corner": [0], "empty": []},
    )


def hemisphere():
    return (
        UVSphere(1).control_mesh(16).bisected(MeshPlane(normal=(0, 0, 1)), fill=False)
    )


def radial(mesh):
    return [tuple(np.array(p) / np.linalg.norm(p)) for p in mesh.vertices]


def test_planar_shell_keeps_outer_ids_and_only_explicitly_names_inner():
    source = panel()
    saved = copy.deepcopy(source.to_dict())
    recipe = source.inward_shell_modifier(
        thickness_m=0.2, directions=[(0, 0, 1)] * 4, vertex_set_name="corner"
    )
    assert recipe.stored_vertex_count == 4 and recipe.logical_vertex_count == 8
    source.vertices[0] = (99, 99, 99)
    out = actions().evaluate_shell(recipe)
    np.testing.assert_array_equal(out.vertices[:4], saved["vertices"])
    np.testing.assert_allclose(np.array(out.vertices)[4:, 2], -0.2)
    assert out.vertex_set("corner").indices == (0, 4, 5, 6, 7)
    assert out.vertex_set("empty").indices == ()
    out.vertices[0] = (4, 4, 4)
    assert actions().evaluate_shell(recipe).vertices[0] == (0, 0, 0)


def test_spherical_shell_is_radial_and_has_correct_closed_rim():
    source = hemisphere()
    out = actions().evaluate_shell(
        source.inward_shell_modifier(thickness_m=0.1, directions=radial(source))
    )
    n = len(source.vertices)
    np.testing.assert_allclose(
        np.linalg.norm(np.array(out.vertices)[n:], axis=1), 0.9, atol=1e-14
    )
    np.testing.assert_array_equal(out.vertices[:n], source.vertices)
    from waxworks.models.mesh_union_validation import validate_solid

    receipt, *_ = validate_solid(out, single_shell=True)
    assert receipt["embedded_intersections"] == 0
    assert len(out.faces) == 2 * len(source.faces) + 16
    assert out.vertex_set_names() == source.vertex_set_names()


def test_rotated_shell_mirrors_and_exports_without_automatic_membership():

    source = hemisphere()
    base = actions().evaluate_shell(
        source.inward_shell_modifier(
            thickness_m=0.1, directions=radial(source), vertex_set_name="inner"
        )
    )
    rotated = base.rotated((23, 0, 31)).translated((2, 0, 0))
    mirrored = actions().materialize_mesh(
        rotated.symmetry_modifier(MeshPlane(), vertex_set_name="reflected")
    )
    assert len(mirrored.vertices) == 2 * len(base.vertices)
    assert len(mirrored.vertex_set("inner").indices) == len(source.vertices)
    from waxworks.asset_pack.glb_export import encode_glb
    from waxworks.assets.meta_object import Shader, shader_parameters

    shader = Shader(
        "waxworks.shader.shell",
        "primitive",
        "test",
        "test",
        parameters=shader_parameters(color=(0.4, 0.4, 0.4)),
    ).to_dict()
    assert (
        len(
            encode_glb(
                [mirrored.triangulated()],
                [shader],
                dict(copyright="Original test geometry"),
            )
        )
        > 100
    )


@pytest.mark.parametrize(
    "directions",
    [
        [(0, 0, 1)] * 3,
        [(0, 0, 2)] * 4,
        [(0, 0, 0)] * 4,
        [(0, 0, -1)] * 4,
        [(0, 0, float("nan"))] * 4,
    ],
)
def test_bad_direction_fields_are_rejected(directions):
    with pytest.raises(ValueError):
        panel().inward_shell_modifier(thickness_m=0.1, directions=directions)


@pytest.mark.parametrize("thickness", [0, -1, True, float("inf")])
def test_invalid_thickness_is_rejected(thickness):
    with pytest.raises(ValueError):
        panel().inward_shell_modifier(thickness_m=thickness, directions=[(0, 0, 1)] * 4)


def test_overthick_radial_shell_is_rejected_without_mutating_input():
    source = hemisphere()
    before = copy.deepcopy(source.to_dict())
    recipe = source.inward_shell_modifier(thickness_m=1.1, directions=radial(source))
    with pytest.raises(ValueError):
        actions().evaluate_shell(recipe)
    assert source.to_dict() == before


def test_closed_and_disconnected_inputs_are_rejected():
    sphere = UVSphere(1).control_mesh(16)
    with pytest.raises(ValueError):
        sphere.inward_shell_modifier(thickness_m=0.1, directions=radial(sphere))
    q = panel()
    q.vertices += [(x + 2, y, z) for x, y, z in q.vertices]
    q.faces += [(4, 5, 6, 7)]
    with pytest.raises(ValueError):
        q.inward_shell_modifier(thickness_m=0.1, directions=[(0, 0, 1)] * 8)


def test_budgets_and_cancellation_are_atomic():
    source = panel()
    with pytest.raises(ValueError):
        source.inward_shell_modifier(
            thickness_m=0.1,
            directions=[(0, 0, 1)] * 4,
            budget=MeshTopologyBudget(max_vertices=7),
        )
    recipe = source.inward_shell_modifier(thickness_m=0.1, directions=[(0, 0, 1)] * 4)
    event = Event()
    event.set()
    with pytest.raises(MeshTopologyStopped):
        actions().evaluate_shell(recipe, budget=MeshTopologyBudget(cancellation=event))


def test_inward_crossing_direction_field_is_rejected():
    source = panel()
    d = np.array([[-1, -1, 0.1], [1, -1, 0.1], [1, 1, 0.1], [-1, 1, 0.1]])
    d /= np.linalg.norm(d, axis=1)[:, None]
    recipe = source.inward_shell_modifier(thickness_m=2, directions=d.tolist())
    with pytest.raises(ValueError):
        actions().evaluate_shell(recipe)


def test_remove_capture_does_not_erase_existing_outer_membership():
    recipe = panel().inward_shell_modifier(
        thickness_m=0.1,
        directions=[(0, 0, 1)] * 4,
        vertex_set_name="corner",
        membership="remove",
    )
    assert actions().evaluate_shell(recipe).vertex_set("corner").indices == (0,)
