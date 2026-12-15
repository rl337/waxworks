"""Regression checks for animated ray bounds and ray identity."""

from dataclasses import replace
from struct import pack, unpack

import pytest

from tests.metal_trace_simulation import SimulationConfig
from waxworks.di import build_injector
from waxworks.mesh_preview.container_mesh import Mesh
from waxworks.rendering.metal_motion import MetalMotionProbe, MetalUnavailable
from waxworks.rendering.moving_geometry import RayGeometry


def grain(i, x):
    return Mesh(str(i), "soil", [(x, 0, 0), (x + 1, 0, 0), (x, 0, 1)], [(0, 1, 2)])


def test_refit_seek_and_rebuild():
    objects = [grain(i, 2 * i) for i in reversed(range(25))]
    a = RayGeometry.sample(objects)
    b = RayGeometry.sample([grain(i, -2 * i) for i in reversed(range(25))], a)
    assert b.update == "refit" and b.order == a.order
    assert sorted(b.order) == list(range(25))
    assert len(b.packed_nodes()) == 36 * len(b.nodes)
    assert b.nodes[0][:6] == (-48, 0, 0, 1, 0, 1)
    for i, node in enumerate(b.nodes):
        escape, start, count = node[6:]
        if count:
            xs = [2 * (j - 24) for j in b.order[start : start + count]]
            assert node[:6] == (min(xs), 0, 0, max(xs) + 1, 0, 1)
        else:
            left = b.nodes[i + 1]
            right = b.nodes[left[6]]
            assert escape == right[6]
            assert node[0] == min(left[0], right[0])
            assert node[3] == max(left[3], right[3])
    assert RayGeometry.sample(objects, b).nodes == a.nodes
    assert RayGeometry.sample(objects, a).update == "reuse"
    assert RayGeometry.sample(objects[::-1], a).update == "build"
    objects[0].triangles[0] = (0, 2, 1)
    assert RayGeometry.sample(objects, a).update == "build"


def test_bad_pose_leaves_snapshot_intact():
    obj = grain(0, 0)
    a = RayGeometry.sample([obj])
    for invalid in (
        [],
        [obj, obj],
        [grain(0, float("nan"))],
        [replace(obj, triangles=[(0, 1, 3)])],
        [replace(obj, triangles=[(0, 1, 1)])],
    ):
        with pytest.raises(ValueError):
            RayGeometry.sample(invalid, a)
    with pytest.raises(ValueError):
        RayGeometry.sample([obj], a, max_triangles=0)
    assert RayGeometry.sample([obj], a).update == "reuse"


def test_native_motion_releases_old_path():
    try:
        probe = MetalMotionProbe()
    except MetalUnavailable as exc:
        pytest.skip(str(exc))
    _check_motion(probe)


def test_simulated_metal_motion_releases_old_path():
    _check_motion(build_injector(SimulationConfig()).inject(MetalMotionProbe))


def _check_motion(probe):
    paths = b"".join(pack("<6f", x, -0.25, 0.25, 0, 1, 0) for x in (0.25, 2.25))
    for index, (x, expected) in enumerate(
        [
            (0, (0, 0.25, -1, 1)),
            (2, (-1, 1, 0, 0.25)),
            (0, (0, 0.25, -1, 1)),
        ]
    ):
        pose = RayGeometry.sample([grain(0, x)])
        assert unpack("<4f", probe.trace(pose, paths)) == pytest.approx(expected)
        assert probe.last_update == ("build" if index == 0 else "refit")

    previous = probe.structure
    same = RayGeometry.sample([grain(0, 0)])
    assert unpack("<2f", probe.trace(same, paths[24:])) == (-1, 1)
    assert probe.last_update == "reuse"
    assert probe.structure is previous

    pose = RayGeometry.sample([grain(1, 2), grain(0, 0)])
    assert unpack("<4f", probe.trace(pose, paths)) == pytest.approx((1, 0.25, 0, 0.25))
    assert probe.last_update == "build"


def test_simulated_failed_refit_preserves_previous_structure():
    probe = build_injector(SimulationConfig()).inject(MetalMotionProbe)
    path = pack("<6f", 0.25, -0.25, 0.25, 0, 1, 0)
    probe.trace(RayGeometry.sample([grain(0, 0)]), path)
    old = probe.structure
    moved = RayGeometry.sample([grain(0, 2)])
    probe.M.fail_next = True
    with pytest.raises(RuntimeError, match="submission failed"):
        probe.trace(moved, path)
    assert probe.structure is old
    assert unpack("<2f", probe.trace(RayGeometry.sample([grain(0, 0)]), path)) == (0, 0.25)
    assert probe.last_update == "reuse"
    assert unpack("<2f", probe.trace(moved, path)) == (-1, 1)
    assert probe.last_update == "refit"


def test_pending_metal_submission_yields_and_times_out(monkeypatch):
    probe = build_injector(SimulationConfig()).inject(MetalMotionProbe)
    command = probe.queue.commandBuffer()
    command.status.side_effect = lambda: "pending"
    probe.queue.commandBuffer.side_effect = lambda: command
    delays = []
    monkeypatch.setattr("waxworks.rendering.metal_motion.sleep", delays.append)
    clock = iter([0] + list(range(1, 22)))
    monkeypatch.setattr("waxworks.rendering.metal_motion.monotonic", lambda: next(clock))
    with pytest.raises(TimeoutError, match="Metal ray probe timed out"):
        probe.trace(RayGeometry.sample([grain(0, 0)]), pack("<6f", 0, 0, 0, 0, 1, 0))
    assert 0 < delays[0] < delays[-1] <= 0.001
    assert probe.structure is None
