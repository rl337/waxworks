"""Fangore's local renderer selection and verification walk, PERF-13/14."""

import json

import pytest

from waxworks.actions import RenderActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.environment.mesh_motion import MeshInterval
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.devices import Backend, Device, Discovery, Selection
from waxworks.rendering.material_study import study_request
from waxworks.rendering.ray_query import Candidate, Hit, Ray, Traversal, Verification
from waxworks.rendering.render_contract import RenderStopped, RenderUnavailable


class CpuOnly(Discovery):
    def probe(self, backend):
        return Device(backend, backend == Backend.CPU, "offline")


class Offline(WaxworksConfig):
    def get_discovery_class(self):
        return CpuOnly


@pytest.fixture
def actions():
    return build_injector(Offline()).inject(RenderActions)


@pytest.mark.acceptance
def test_inventory_and_delivery(actions):
    assert {d.backend for d in actions.devices() if d.detected} == {Backend.CPU}
    request = study_request(size=12)
    with pytest.raises(RenderUnavailable):
        actions.render(request)
    explicit = actions.render(request, Selection(Backend.CPU))
    assert explicit.fallback is None and explicit.image.backend == "python"
    assert explicit.image.png_bytes().startswith(b"\x89PNG")
    auto = actions.render(request, Selection(allow_cpu=True))
    assert auto.image.rgba == explicit.image.rgba and auto.executor == "local"
    assert "metal" in auto.fallback
    with pytest.raises(RenderUnavailable):
        actions.render(request, Selection(allow_cpu=True, requires=("refraction",)))
    request.cancellation.set()
    with pytest.raises(RenderStopped):
        actions.render(request, Selection(allow_cpu=True))


@pytest.mark.parametrize(
    "backend", [Backend.CUDA, Backend.OPTIX, Backend.METAL, Backend.WEBGL]
)
def test_explicit_never_substitutes(actions, backend):
    with pytest.raises(RenderUnavailable):
        actions.render(study_request(size=8), Selection(backend))
    with pytest.raises(ValueError):
        Selection(backend, allow_cpu=True)


@pytest.mark.cli_adapter
def test_inventory_cli(capsys):
    assert main(["render-devices"], config=Offline()) == 0
    assert [
        d["backend"] for d in json.loads(capsys.readouterr().out) if d["detected"]
    ] == ["python"]


def motion(count=1):
    def pose(x):
        return [
            Mesh(str(i), "soil", [(x, i, 0), (x + 1, i, 0), (x, i, 1)], [(0, 1, 2)])
            for i in range(count)
        ]

    return MeshInterval.between(0, pose(0), 1, pose(2))


@pytest.mark.acceptance
def test_shutter_replay(actions):
    track = motion(12)
    first = actions.pose(track, 0)
    shifted = actions.pose(track, 0.5, first)
    assert (first.update, shifted.update) == ("build", "refit")
    ray = Ray((0.25, -0.25, 0.25), (0, 1, 0))
    assert actions.trace(first, ray).hit == Hit(0, 0.25)
    assert actions.trace(first, ray).exact_tests == 0
    assert actions.trace(shifted, ray).hit is None
    edge = Ray((1, -0.25, 0.25), (0, 1, 0))
    decision = actions.trace(shifted, edge)
    assert "edge" in decision.reasons and decision.exact_tests == 12
    assert decision.hit == Hit(0, 0.25)
    with pytest.raises(RenderStopped):
        actions.trace(shifted, edge, Verification(max_triangles=1))
    assert actions.trace(first, ray, Verification(audit_all=True)).exact_tests == 12


@pytest.mark.parametrize(
    "candidate",
    [
        Candidate(None),
        Candidate(Hit(0, 0.8), ("edge",)),
        Candidate(Hit(4, float("nan"))),
    ],
)
def test_repair_before_shading(candidate):
    class Fault(Traversal):
        def trace(self, pose, ray):
            return candidate

    class FaultConfig(Offline):
        def get_traversal_class(self):
            return Fault

    action = build_injector(FaultConfig()).inject(RenderActions)
    decision = action.trace(
        action.pose(motion(), 0),
        Ray((0.25, -0.25, 0.25), (0, 1, 0)),
        Verification(audit_misses=True),
    )
    assert decision.hit == Hit(0, 0.25)
    assert decision.candidate is candidate and decision.exact_tests == 1
