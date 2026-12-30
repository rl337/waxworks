"""Internal pre-guard delivery boundary, observed through injected actions."""

import dataclasses
import json
from pathlib import Path
from threading import Event

import numpy as np
import pytest

from tests.test_mesh_surface import actions, triangles
from waxworks.di import WaxworksConfig
from waxworks.mesh import (
    DrawStroke,
    HookStroke,
    MeshTopologyBudget,
    MeshTopologyStopped,
    PolygonMesh,
    SmoothStroke,
    SurfaceDistance,
    SurfaceStroke,
    VertexIndices,
)
from waxworks.models.mesh_surface import PythonSurfaceKernel, _SculptDelivery


def configured(kernel):
    class Config(WaxworksConfig):
        def get_surface_kernel_class(self):
            return kernel

    return actions(Config())


@pytest.mark.parametrize("index", range(4))
def test_default_geometry_groups_and_entire_receipt_match_preboundary_capture(index):
    raw = json.loads(
        (
            Path(__file__).parent / "fixtures/sculpt-delivery/legacy-proposals.json"
        ).read_text()
    )
    case = raw["cases"][index]
    result = actions().sculpt_mesh(
        PolygonMesh(**raw["source"]),
        SurfaceStroke.from_dict(case["stroke"]),
        vertex_set_name="authored",
    )
    assert result.to_dict() == case["result"]


def test_uncapped_capped_and_delivered_requests_are_distinct_and_immutable():
    class Inspect(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            with pytest.raises(dataclasses.FrozenInstanceError):
                step.index = 99
            assert isinstance(step.before, tuple) and isinstance(step.faces[0], tuple)
            assert (
                np.max(np.linalg.norm(np.array(step.uncapped) - step.origin, axis=1))
                > 0.01
            )
            assert (
                np.max(np.linalg.norm(np.array(step.proposed) - step.origin, axis=1))
                <= 0.01 + 1e-14
            )
            return _SculptDelivery(
                step.proposed, receipt={"method": "explicit-cap-preserving-direct"}
            )

    stroke = HookStroke(
        seed_vertex=0,
        centre_m=(0, 0, 0),
        radius_m=3,
        strength=0.7,
        translation_m=(0.5, 0, 0),
        max_displacement_m=0.01,
        distance_mode=SurfaceDistance.EUCLIDEAN,
    )
    r = configured(Inspect).sculpt_mesh(triangles(), stroke).to_dict()["diagnostics"]
    assert r["accepted_step_fractions"] == [None]
    assert r["delivery_steps"][0]["author_cap_vertices"] > 0
    assert not r["delivery_steps"][0]["correction_changed_proposal"]
    assert r["response_modified_by_safeguards"]


def test_zero_requested_neighbor_inside_explicit_footprint_can_share_delivery():
    class Neighbor(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            # Deliberately strict front-face filter requests no motion here.
            eligible = set(step.eligible) - set(step.participants)
            assert eligible and not step.nonzero_requested
            index = min(eligible)
            q = list(step.proposed)
            p = q[index]
            q[index] = (p[0] + 0.001, p[1], p[2])
            return _SculptDelivery(
                tuple(q),
                receipt={"method": "fixture-neighbor-correction", "neighbor": index},
            )

    source = triangles()
    old = source.to_dict()
    stroke = DrawStroke(
        seed_vertex=0,
        centre_m=(0, 0, 0),
        radius_m=3,
        strength=0.1,
        height_m=0.001,
        normal_m=(0, 0, 1),
        normal_min_dot=0.99,
        max_displacement_m=0.01,
        distance_mode=SurfaceDistance.EUCLIDEAN,
    )
    result = configured(Neighbor).sculpt_mesh(source, stroke, vertex_set_name="edited")
    row = result.to_dict()["diagnostics"]["delivery_steps"][0]
    i = row["neighbor"]
    after = result.materialize()
    assert row["requested_nonzero_vertices"] == 0 and row["correction_changed_proposal"]
    assert (
        after.vertices[i] != source.vertices[i]
        and i in after.vertex_set("edited").indices
    )
    assert (
        after.vertex_set("original") == source.vertex_set("original")
        and source.to_dict() == old
    )


@pytest.mark.parametrize(
    "fault", ["protected", "outside", "cap", "nonfinite", "inverted", "count"]
)
def test_independent_core_guards_reject_an_invalid_override_atomically(fault):
    class Invalid(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            q = list(step.before)
            if fault == "count":
                return _SculptDelivery(tuple(q[:-1]))
            if fault == "protected":
                index = step.protected[0]
            elif fault == "outside":
                index = next(
                    i
                    for i in range(len(q))
                    if i not in step.eligible and i not in step.protected
                )
            else:
                index = min(step.eligible)
            p = q[index]
            if fault == "nonfinite":
                q[index] = (float("nan"), p[1], p[2])
            elif fault == "cap":
                q[index] = (p[0] + 2, p[1], p[2])
            elif fault == "inverted":
                face = next(f for f in step.faces if index in f)
                q[index] = q[next(j for j in face if j != index)]
            else:
                q[index] = (p[0] + 0.001, p[1], p[2])
            return _SculptDelivery(tuple(q))

    source = triangles()
    before = source.to_dict()
    stroke = SmoothStroke(
        seed_vertex=0,
        radius_m=3,
        strength=0,
        max_displacement_m=10 if fault == "inverted" else 0.01,
        protected_vertices=VertexIndices((1,)),
    )
    with pytest.raises(ValueError):
        configured(Invalid).sculpt_mesh(source, stroke)
    assert source.to_dict() == before


def test_cancellation_after_the_delivery_callback_cannot_commit_geometry():
    stop = Event()

    class Cancel(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            stop.set()
            return _SculptDelivery(step.proposed)

    source = triangles()
    before = source.to_dict()
    with pytest.raises(MeshTopologyStopped):
        configured(Cancel).sculpt_mesh(
            source,
            SmoothStroke(seed_vertex=0, radius_m=4, strength=0.1),
            budget=MeshTopologyBudget(cancellation=stop),
        )
    assert source.to_dict() == before


def test_later_substep_rejection_does_not_commit_an_earlier_delivery():
    class Later(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            if step.index == 1:
                raise ValueError("fixture late delivery failure")
            return _SculptDelivery(
                step.proposed, receipt={"method": "fixture-first-substep"}
            )

    source = triangles()
    before = source.to_dict()
    with pytest.raises(ValueError, match="fixture late delivery"):
        configured(Later).sculpt_mesh(
            source, SmoothStroke(seed_vertex=0, radius_m=4, strength=0.1, iterations=2)
        )
    assert source.to_dict() == before


def test_callback_cannot_change_the_separate_validation_packet_or_alias_stroke():
    class Rewrite(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            assert not hasattr(step, "stroke")
            object.__setattr__(step, "eligible", tuple(range(len(step.before))))
            object.__setattr__(step, "maximum_motion_m", 100.0)
            q = list(step.before)
            q[1] = (q[1][0] + 2, q[1][1], q[1][2])
            return _SculptDelivery(tuple(q))

    source = triangles()
    stroke = SmoothStroke(
        seed_vertex=0,
        radius_m=3,
        strength=0,
        protected_vertices=VertexIndices((1,)),
        max_displacement_m=0.01,
    )
    with pytest.raises(ValueError, match="protected/outside"):
        configured(Rewrite).sculpt_mesh(source, stroke)


def test_motion_beyond_the_numerical_envelope_cannot_pass_by_preserving_shape():
    class Translate(PythonSurfaceKernel):
        def _deliver_sculpt_proposal(self, step, checkpoint):
            return _SculptDelivery(
                tuple((p[0] + 0.04 + 1e-10, p[1], p[2]) for p in step.before)
            )

    source = triangles()
    before = source.to_dict()
    stroke = SmoothStroke(
        seed_vertex=0,
        centre_m=(0, 0, 0),
        radius_m=5,
        strength=0,
        max_displacement_m=0.04,
        distance_mode=SurfaceDistance.EUCLIDEAN,
    )
    with pytest.raises(ValueError, match="cumulative motion cap"):
        configured(Translate).sculpt_mesh(source, stroke)
    assert source.to_dict() == before
