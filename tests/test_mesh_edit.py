"""MESH-37: UI-like selection workflows remain functional and source-isolated."""

import copy
import json
from dataclasses import FrozenInstanceError
from threading import Event

import numpy as np
import pytest

from waxworks.actions import AssetActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.mesh import (
    LoopCutBudget,
    LoopCutStopped,
    MeshEdit,
    PolygonMesh,
    VertexBox,
    VertexIndices,
    VertexSet,
)
from waxworks.models import Cylinder


def cylinder():
    return (
        Cylinder(1, 2)
        .control_mesh(12)
        .with_vertex_set("lower", VertexIndices(tuple(range(13))))
        .with_vertex_set("empty", VertexIndices(()))
    )


def test_initial_selection_capture_and_materialization_own_their_data():
    source = cylinder()
    before = copy.deepcopy(source.to_dict())
    edit = source.edit()
    assert isinstance(edit, MeshEdit)
    assert edit.selected_vertices().indices == tuple(range(26))
    source.vertices[0] = (999, 999, 999)
    source.faces.clear()
    source.vertex_sets.clear()
    assert edit.materialize().to_dict() == before
    materialized = edit.materialize()
    materialized.vertices[0] = (999, 999, 999)
    materialized.faces.clear()
    materialized.vertex_sets.clear()
    assert edit.materialize().to_dict() == before
    with pytest.raises(FrozenInstanceError):
        edit._selected = VertexIndices(())


def test_harlan_tapers_named_lower_rim_through_shared_action(tmp_path):
    action = build_injector(WaxworksConfig(workspace=tmp_path)).inject(AssetActions)
    source = cylinder()
    before = source.to_dict()
    pivot = (0, 0, -1)
    edit = action.edit_mesh(source).select(VertexSet("lower"))
    result = (
        edit.scaled((0.784,) * 3, pivot_m=pivot)
        .scaled((0.963,) * 3, pivot_m=pivot)
        .store_selection("shaped")
        .materialize()
    )
    p = np.asarray(source.vertices)
    expected = p.copy()
    expected[:13] = np.asarray(pivot) + (p[:13] - pivot) * (0.784 * 0.963)
    np.testing.assert_allclose(result.vertices, expected, atol=2e-15, rtol=0)
    assert result.vertex_set("shaped").indices == tuple(range(13))
    assert result.vertex_set("empty").indices == ()
    assert source.to_dict() == before
    assert edit.materialize().to_dict() == before


def test_transforms_match_direct_api_and_keep_selection_and_branches():
    source = cylinder()
    ids = VertexIndices((0, 1, 2, 3))
    base = source.edit().select(ids)
    edit = (
        base.translated((0, 0, -0.1))
        .rotated((2, 3, 4), pivot_m=(0.1, 0, -1))
        .scaled((0.9, 0.95, 1.1), pivot_m=(0, 0, -1))
    )
    direct = (
        source.translated((0, 0, -0.1), vertices=ids)
        .rotated((2, 3, 4), vertices=ids, pivot_m=(0.1, 0, -1))
        .scaled((0.9, 0.95, 1.1), vertices=ids, pivot_m=(0, 0, -1))
    )
    assert edit.materialize().to_dict() == direct.to_dict()
    assert edit.selected_vertices() == ids
    assert base.materialize().to_dict() == source.to_dict()
    opposite = base.translated((0, 0, 0.1))
    assert opposite.materialize().vertices[0][2] == pytest.approx(-0.9)
    assert edit.materialize().vertices != opposite.materialize().vertices


def test_names_resolve_when_selected_while_active_ids_stay_fixed():
    base = cylinder().edit().select(VertexIndices((1,)))
    one = base.store_selection("saved")
    two = one.select(VertexIndices((2,))).store_selection("saved")
    assert two.selected_vertices().indices == (2,)
    assert two.materialize().vertex_set("saved").indices == (1, 2)
    selected = two.select(VertexSet("saved")).store_selection(
        "saved", membership="remove"
    )
    assert selected.selected_vertices().indices == (1, 2)
    assert selected.materialize().vertex_set("saved").indices == ()
    assert selected.select(VertexSet("saved")).selected_vertices().indices == ()
    assert one.materialize().vertex_set("saved").indices == (1,)


def test_box_resolves_current_coordinates_and_existing_set_algebra():
    source = cylinder()
    none = (
        source.edit().translated((0, 0, 5)).select(VertexBox((-2, -2, -2), (2, 2, 2)))
    )
    assert none.selected_vertices().indices == ()
    lower = source.edit().select(VertexSet("lower"))
    combined = lower.select(lower.selected_vertices() | VertexIndices((13,)))
    assert combined.selected_vertices().indices == tuple(range(14))
    assert combined.select().selected_vertices().indices == tuple(range(26))


def test_empty_selection_and_identity_edits_do_not_create_names_implicitly():
    source = cylinder()
    edit = source.edit().select(VertexIndices(()))
    result = (
        edit.translated((1, 2, 3))
        .scaled((2, 3, 4))
        .rotated((20, 30, 40))
        .store_selection("empty-capture")
    )
    assert result.materialize().vertices == source.vertices
    assert result.selected_vertices().indices == ()
    assert result.materialize().vertex_set("empty-capture").indices == ()
    assert result.materialize() is not result.materialize()


@pytest.mark.parametrize(
    "operation",
    [
        lambda e: e.select(VertexSet("missing")),
        lambda e: e.select(VertexIndices((26,))),
        lambda e: e.scaled((0, 1, 1)),
        lambda e: e.translated((float("nan"), 0, 0)),
        lambda e: e.store_selection(" "),
        lambda e: e.store_selection("x", membership="toggle"),
        lambda e: e.scaled((-1, 1, 1)),
    ],
)
def test_invalid_operation_leaves_existing_context_unchanged(operation):
    base = cylinder().edit().select(VertexIndices((1,)))
    before = base.materialize().to_dict()
    with pytest.raises(ValueError):
        operation(base)
    assert base.materialize().to_dict() == before
    assert base.selected_vertices().indices == (1,)


def test_loop_cut_selects_only_new_ids_then_shapes_only_that_loop():
    source = cylinder()
    base = source.edit().select(VertexSet("lower"))
    cut = base.loop_cut((1, 13), fraction=0.4)
    assert cut.selected_vertices().indices == tuple(range(26, 38))
    assert cut.materialize().vertex_set_names() == source.vertex_set_names()
    shaped = cut.scaled((0.8, 0.8, 1), pivot_m=(0, 0, -0.2)).translated((0, 0, 0.05))
    expected = (
        source.loop_cut((1, 13), fraction=0.4)
        .scaled(
            (0.8, 0.8, 1),
            vertices=VertexIndices(tuple(range(26, 38))),
            pivot_m=(0, 0, -0.2),
        )
        .translated((0, 0, 0.05), vertices=VertexIndices(tuple(range(26, 38))))
    )
    assert shaped.materialize().to_dict() == expected.to_dict()
    assert shaped.materialize().vertices[:26] == source.vertices
    assert shaped.materialize().vertex_sets == source.vertex_sets
    assert base.selected_vertices().indices == tuple(range(13))
    assert base.materialize().to_dict() == source.to_dict()


@pytest.mark.parametrize(
    "membership,expected",
    [
        ("add", (1,) + tuple(range(26, 38))),
        ("remove", (1,)),
    ],
)
def test_loop_capture_name_updates_do_not_expand_active_selection(membership, expected):
    source = cylinder().with_vertex_set("loop", VertexIndices((1,)))
    result = source.edit().loop_cut(
        (1, 13), vertex_set_name="loop", membership=membership
    )
    assert result.materialize().vertex_set("loop").indices == expected
    assert result.selected_vertices().indices == tuple(range(26, 38))


def test_second_cut_uses_current_ids_and_preserves_prior_context():
    first = cylinder().edit().loop_cut((1, 13), fraction=0.5)
    snapshot = first.materialize()
    edges = {
        (min(a, b), max(a, b)) for f in snapshot.faces for a, b in zip(f, f[1:] + f[:1])
    }
    seed = next(edge for edge in sorted(edges) if edge[0] == 1 and edge[1] >= 26)
    second = first.loop_cut(seed)
    assert second.selected_vertices().indices == tuple(range(38, 50))
    assert second.materialize().vertices[:38] == snapshot.vertices
    assert first.materialize().to_dict() == snapshot.to_dict()


@pytest.mark.parametrize("stop", ["budget", "cancel", "unsupported"])
def test_loop_failure_or_stop_is_atomic(stop):
    source = cylinder()
    base = source.edit()
    before = source.to_dict()
    if stop == "unsupported":
        source = PolygonMesh.from_mesh(source.triangulated())
        base = source.edit()
        before = source.to_dict()
        with pytest.raises(ValueError):
            base.loop_cut((1, 13))
    elif stop == "budget":
        with pytest.raises(ValueError):
            base.loop_cut((1, 13), budget=LoopCutBudget(max_vertices=26))
    else:
        event = Event()
        event.set()
        with pytest.raises(LoopCutStopped):
            base.loop_cut((1, 13), budget=LoopCutBudget(cancellation=event))
    assert base.materialize().to_dict() == before


def test_shared_cli_loop_cut_matches_context_without_new_command_language(
    tmp_path, capsys
):
    source = cylinder()
    request = tmp_path / "loop.json"
    request.write_text(
        json.dumps(
            dict(
                source=source.to_dict(),
                seed_edge=[1, 13],
                fraction=0.4,
                vertex_set_name="support",
            )
        )
    )
    assert (
        main(
            ["assets", "loop-cut", "--input", str(request)],
            config=WaxworksConfig(workspace=tmp_path),
        )
        == 0
    )
    expected = (
        source.edit()
        .loop_cut((1, 13), fraction=0.4, vertex_set_name="support")
        .materialize()
    )
    assert json.loads(capsys.readouterr().out) == expected.to_dict()
