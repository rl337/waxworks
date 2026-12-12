"""Regression and behavioral acceptance for the polymorphic mesh hierarchy."""

import hashlib
import json
from dataclasses import replace
from pathlib import Path

import pytest

from waxworks.assets.compile_error import AssetCompileError
from waxworks.assets.container_catalog import container_shapes
from waxworks.mesh_preview.container_mesh import build_container
from waxworks.models.base import MeshObject
from waxworks.models.containers import Bottle, Can, Container, OpenTin, SwingTopBottle
from waxworks.models.containers.components import CanLid, PullTab

BASELINE = json.loads(
    (Path(__file__).parent / "fixtures/container_mesh_baseline.json").read_text()
)


@pytest.mark.parametrize(
    "case",
    BASELINE,
    ids=lambda c: f"{c['asset_id']}-{c['segments']}-{c['parameters']['height_m']}",
)
def test_pre_refactor_geometry_is_preserved(case):
    shape = next(s for s in container_shapes() if s.asset_id == case["asset_id"])
    meshes = shape.model(case["parameters"]).mesh(case["segments"])
    records = [m.to_dict() for m in meshes]
    # Nanometre quantization avoids platform libm last-bit differences.
    for record in records:
        record['vertices'] = [[round(v, 9) for v in point] for point in record['vertices']]
    payload = json.dumps(records, sort_keys=True, separators=(",", ":")).encode()
    assert hashlib.sha256(payload).hexdigest() == case["sha256"]
    assert [
        m.to_dict()
        for m in build_container(shape, case["parameters"], case["segments"])
    ] == [m.to_dict() for m in meshes]


def test_families_and_parts_are_typed():
    models = [s.model() for s in container_shapes()]
    assert [type(m) for m in models] == [
        Can,
        Can,
        Bottle,
        SwingTopBottle,
        Bottle,
        OpenTin,
    ]
    assert all(isinstance(m, (MeshObject, Container)) for m in models)
    assert [type(c) for c in models[0].components()] == [CanLid, PullTab]
    assert isinstance(models[3], Bottle)
    with pytest.raises(TypeError):
        MeshObject()


def test_dispatch_does_not_depend_on_catalog_identifier():
    shape = container_shapes()[0]
    renamed = replace(shape, key="unrelated_object_name")
    assert [m.to_dict() for m in shape.model().mesh(12)] == [
        m.to_dict() for m in renamed.model().mesh(12)
    ]


def test_new_subtype_changes_geometry_without_dispatcher_edit():
    class LidlessCan(Can):
        def components(self):
            return ()

    shape = replace(container_shapes()[0], model_class=LidlessCan)
    assert [m.name for m in build_container(shape, segments=12)] == ["hollow_body"]
    assert len(container_shapes()[0].model().mesh(12)) == 3


@pytest.mark.parametrize(
    "field,value",
    [
        ("height_m", 0),
        ("diameter_m", float("nan")),
        ("wall_m", -1),
        ("height_m", True),
        ("wall_m", 0.005),
    ],
)
def test_direct_constructor_rejects_invalid_dimensions(field, value):
    m = container_shapes()[0].model()
    with pytest.raises((AssetCompileError, ValueError)):
        replace(m, **{field: value})


@pytest.mark.parametrize(
    "profile",
    [
        (),
        ((0, 1),),
        ((0, 1), (0.5, 1)),
        ((0, 1), (1, float("nan"))),
        ((0, 1), (0.7, 1), (0.5, 1), (1, 1)),
    ],
)
def test_invalid_profile_rejected_before_meshing(profile):
    with pytest.raises(ValueError):
        replace(container_shapes()[0].model(), profile=profile)


def test_nondefault_dimensions_and_fresh_geometry():
    model = container_shapes()[0].model({"height_m": 0.2, "diameter_m": 0.08})
    first = model.mesh(24)
    assert max(v[2] for v in first[0].vertices) == pytest.approx(0.2)
    assert max(v[0] for v in first[0].vertices) == pytest.approx(0.04)
    assert model.components()[0].height_m == 0.2
    expected = model.mesh(24)[0].vertices[0]
    first[0].vertices[0] = (99, 99, 99)
    assert model.mesh(24)[0].vertices[0] == expected
