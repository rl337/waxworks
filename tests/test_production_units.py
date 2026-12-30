"""Action-level unit/edit/barrier acceptance with an explicit deterministic codec double.

The double records consumed frame bytes; it does not claim PNG/MP4 qualification.
Real codec and private mission footage require separate live integration evidence.
"""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from waxworks.actions import UnitActions
from waxworks.cli import main
from waxworks.di import WaxworksConfig, build_injector
from waxworks.production.checkpoints import atomic_bytes
from waxworks.production.handoff_model import ArtifactClock
from waxworks.production.unit_encoding import (
    EncoderProgram,
    MovieEncoder,
    PassCancelled,
    check_stop,
)
from waxworks.production.unit_preview import UnitPreview, UnitRenderer
from waxworks.production.units import (
    Layout,
    LayoutClip,
    PreviewLevel,
    ProductionUnit,
    UnitProduction,
)


class RecordedStream(MovieEncoder):
    def __init__(self):
        self.calls = 0
        self.on_frame = None
        self.settings = "default"

    def cache_identity(self):
        return dict(codec="recorded-stream-v1", settings=self.settings)

    def validate_frame(self, payload, width, height):
        if not payload.startswith(b"rgb:"):
            raise ValueError("Invalid fixture frame")

    def encode(self, program, frames, destination, level, rate, count, stop, deadline):
        self.calls += 1
        values = []
        for index, frame in enumerate(frames):
            self.validate_frame(frame, level.width, level.height)
            values.append(frame.decode())
            destination.write_text(json.dumps(values))
            if self.on_frame:
                self.on_frame(index)
            check_stop(stop, deadline)
        assert len(values) == count
        return dict(decoded_frames=count, dimensions=[level.width, level.height], rate=list(rate), audio_streams=0)


class UnitConfig(WaxworksConfig):
    def get_movie_encoder_class(self):
        return RecordedStream


class Stop:
    value = False

    def is_set(self):
        return self.value


class NumberedUnits(UnitRenderer):
    def __init__(self):
        self.rendered = []

    def render_batch(self, root, production, unit, level, actions, stop):
        self.rendered.append((unit.id, level.height))
        paths = []
        for frame in range(unit.clock.origin, unit.clock.origin + unit.clock.frames):
            name = f"source/{level.id}/{unit.id}/{frame}.png"
            atomic_bytes(Path(root) / name, f"rgb:{unit.id}:{frame}".encode())
            paths.append(name)
        actions.publish_unit(root, unit, level, paths, stop=stop.is_set)


@pytest.fixture
def plan():
    units = tuple(ProductionUnit(name, ArtifactClock(name, (24, 1), origin, 4, offset), str(i) * 64)
                  for i, (name, origin, offset) in enumerate([
                      ("a", 10, (3, 1)), ("b", 100, (500, 1)), ("c", -5, (0, 1)),
                  ], 1))
    return UnitProduction("survey", units, (
        PreviewLevel("low", 16, 480, "a" * 64),
        PreviewLevel("high", 32, 1080, "b" * 64),
    ), Layout((24, 1), (
        LayoutClip("c", -4, -2), LayoutClip("a", 11, 13),
        LayoutClip("b", 100, 101), LayoutClip("c", -4, -2),
    )))


@pytest.fixture
def actions(tmp_path):
    return build_injector(UnitConfig(workspace=tmp_path)).inject(UnitActions)


PROGRAM = EncoderProgram("/explicit/test/codec", "e" * 64)


def complete_units(actions, root, plan, level):
    renderer = NumberedUnits()
    for unit in plan.units:
        renderer.render_batch(root, plan, unit, level, actions, Stop())


@pytest.mark.acceptance
def test_units_render_layout_and_quality_barrier_via_real_actions(tmp_path, plan, actions):
    root = tmp_path / "run"
    renderer = NumberedUnits()
    preview = UnitPreview(root, plan, PROGRAM, actions, renderer)
    assert preview.next_height() == 480 and not root.exists()
    assert preview.next_height() == 480 and not root.exists()
    stages = []
    while preview.next_height() is not None:
        state = actions.status(root, plan, PROGRAM)
        stages.append((state["height"], state["stage"]))
        preview.render_batch(Stop())
    assert stages == [(height, stage) for height in (480, 1080) for stage in ("unit", "unit", "unit", "render", "layout")]
    assert renderer.rendered == [(u, h) for h in (480, 1080) for u in ("a", "b", "c")]
    result = actions.layout_pass(root, plan, PROGRAM, 480)
    assert result["reused"] and result["frames"] == 7
    assert json.loads((root / result["movie"]).read_text()) == [
        "rgb:c:-4", "rgb:c:-3", "rgb:a:11", "rgb:a:12", "rgb:b:100", "rgb:c:-4", "rgb:c:-3",
    ]
    assert result["clips"][0] == dict(unit="c", source_start=-4, source_end=-2, render_start=9, render_end=11, layout_start=0, layout_end=2)
    assert result["clips"][2]["render_start"] == 4
    assert UnitProduction.from_dict(plan.to_dict()) == plan


@pytest.mark.acceptance
def test_edit_only_change_preserves_units_and_render_reel(tmp_path, plan, actions):
    root = tmp_path / "run"
    complete_units(actions, root, plan, plan.levels[0])
    reel = actions.render_pass(root, plan, PROGRAM, 480)
    original = actions.layout_pass(root, plan, PROGRAM, 480)
    stamps = {str(p): p.stat().st_mtime_ns for p in (root / "units").rglob("footage.json")}
    edited = replace(plan, layout=Layout((24, 1), tuple(reversed(plan.layout.clips))))
    assert actions.status(root, edited, PROGRAM)["stage"] == "layout"
    changed = actions.layout_pass(root, edited, PROGRAM, 480)
    assert original["key"] != changed["key"]
    assert actions.render_pass(root, edited, PROGRAM, 480)["key"] == reel["key"]
    assert stamps == {str(p): p.stat().st_mtime_ns for p in (root / "units").rglob("footage.json")}


@pytest.mark.acceptance
def test_corrupt_unused_unit_blocks_cut_until_repaired(tmp_path, plan, actions):
    plan = replace(plan, layout=Layout((24, 1), (LayoutClip("a", 10, 12),)))
    root = tmp_path / "run"
    complete_units(actions, root, plan, plan.levels[0])
    actions.render_pass(root, plan, PROGRAM, 480)
    bad = root / "source/low/c/-5.png"
    good = bad.read_bytes()
    bad.write_bytes(b"truncated")
    assert actions.status(root, plan, PROGRAM)["unit"] == "c"
    calls = actions.encoder.calls
    with pytest.raises(ValueError, match="digest"):
        actions.layout_pass(root, plan, PROGRAM, 480)
    assert actions.encoder.calls == calls
    bad.write_bytes(good)
    assert actions.status(root, plan, PROGRAM)["stage"] == "layout"
    actions.layout_pass(root, plan, PROGRAM, 480)


@pytest.mark.acceptance
def test_cancelled_layout_restarts_from_sources_without_partial_completion(tmp_path, plan, actions):
    root = tmp_path / "run"
    complete_units(actions, root, plan, plan.levels[0])
    actions.render_pass(root, plan, PROGRAM, 480)
    stop = Stop()
    actions.encoder.on_frame = lambda index: setattr(stop, "value", True)
    with pytest.raises(PassCancelled):
        actions.layout_pass(root, plan, PROGRAM, 480, stop=stop.is_set)
    assert not list((root / "passes/low/layout").rglob("complete.json"))
    assert not list((root / "passes/low/layout").rglob("*.mp4"))
    actions.encoder.on_frame = None
    assert actions.status(root, plan, PROGRAM)["stage"] == "layout"
    assert actions.layout_pass(root, plan, PROGRAM, 480)["frames"] == 7


def test_source_change_during_consumption_blocks_publication(tmp_path, plan, actions):
    root = tmp_path / "run"
    complete_units(actions, root, plan, plan.levels[0])
    path = root / "source/low/a/11.png"
    actions.encoder.on_frame = lambda index: path.write_bytes(b"changed") if index == 0 else None
    with pytest.raises(ValueError, match="changed during"):
        actions.render_pass(root, plan, PROGRAM, 480)
    assert not list((root / "passes").rglob("complete.json"))


def test_wrong_level_changed_source_and_unfinished_render_are_rejected(tmp_path, plan, actions):
    root = tmp_path / "run"
    complete_units(actions, root, plan, plan.levels[0])
    with pytest.raises(ValueError, match="Render pass"):
        actions.layout_pass(root, plan, PROGRAM, 480)
    with pytest.raises(OSError):
        actions.render_pass(root, plan, PROGRAM, 1080)
    modified = replace(plan, units=(replace(plan.units[0], source_sha256="f" * 64), *plan.units[1:]))
    assert actions.status(root, modified, PROGRAM)["unit"] == "a"
    assert actions.status(root, plan, EncoderProgram(PROGRAM.path, "f" * 64))["stage"] == "render"
    receipt = actions.unit_directory(root, plan.units[0], plan.levels[0]) / "footage.json"
    data = json.loads(receipt.read_text())
    data["level"]["width"] = 32
    receipt.write_text(json.dumps(data))
    assert actions.status(root, plan, PROGRAM)["unit"] == "a"


def test_source_paths_are_bounded_and_unsupported_edits_fail(tmp_path, plan, actions):
    root = tmp_path / "run"
    unit = replace(plan.units[0], clock=replace(plan.units[0].clock, frames=1))
    outside = tmp_path / "outside.png"
    outside.write_bytes(b"rgb:outside")
    root.mkdir()
    (root / "link.png").symlink_to(outside)
    for name in ("../outside.png", "link.png"):
        with pytest.raises(ValueError):
            actions.publish_unit(root, unit, plan.levels[0], [name])
    with pytest.raises(ValueError, match="unavailable"):
        replace(plan, layout=Layout((24, 1), (LayoutClip("a", 9, 11),)))
    with pytest.raises(ValueError, match="Mixed"):
        replace(plan, layout=Layout((25, 1), plan.layout.clips))
    data = plan.to_dict()
    data["layout"]["audio"] = "future.wav"
    with pytest.raises(ValueError):
        UnitProduction.from_dict(data)


@pytest.mark.cli_adapter
def test_cli_uses_the_configured_actions_without_private_pipeline(tmp_path, plan, capsys):
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan.to_dict()))
    result = main(["units", "status", str(path), "--root", str(tmp_path / "run"),
                   "--encoder", PROGRAM.path, "--encoder-sha256", PROGRAM.sha256], config=UnitConfig(workspace=tmp_path))
    assert result == 0 and json.loads(capsys.readouterr().out)["stage"] == "unit"


def test_receipt_identity_hashes_the_bytes_that_were_parsed(tmp_path, plan, actions, monkeypatch):
    import hashlib
    import time

    from waxworks.actions import units as module

    root = tmp_path / 'run'
    complete_units(actions, root, plan, plan.levels[0])
    path = actions.unit_directory(root, plan.units[0], plan.levels[0]) / 'footage.json'
    original = path.read_bytes()
    loads = json.loads

    def replace_after_parse(payload):
        row = loads(payload)
        changed = dict(row, source_sha256='f' * 64)
        path.write_text(json.dumps(changed))
        return row

    monkeypatch.setattr(module.json, 'loads', replace_after_parse)
    row, digest = actions._footage(root, plan.units[0], plan.levels[0], None, time.monotonic() + 10)
    assert row['source_sha256'] == plan.units[0].source_sha256
    assert digest == hashlib.sha256(original).hexdigest()
    assert digest != hashlib.sha256(path.read_bytes()).hexdigest()


def test_codec_configuration_and_movie_damage_invalidate_reuse(tmp_path, plan, actions):
    root = tmp_path / 'run'
    complete_units(actions, root, plan, plan.levels[0])
    render = actions.render_pass(root, plan, PROGRAM, 480)
    actions.layout_pass(root, plan, PROGRAM, 480)
    actions.encoder.settings = 'different-output'
    assert actions.status(root, plan, PROGRAM)['stage'] == 'render'
    actions.encoder.settings = 'default'
    (root / render['movie']).write_bytes(b'damaged')
    assert actions.status(root, plan, PROGRAM)['stage'] == 'render'
    assert actions.render_pass(root, plan, PROGRAM, 480)['reused'] is False


def test_status_propagates_resource_failures(tmp_path, plan, actions, monkeypatch):
    root = tmp_path / 'run'
    complete_units(actions, root, plan, plan.levels[0])
    for error in (TimeoutError('deadline'), PermissionError('denied'), PassCancelled('stop')):
        def fail(*args):
            raise error
        monkeypatch.setattr(actions.encoder, 'validate_frame', fail)
        with pytest.raises(type(error)):
            actions.status(root, plan, PROGRAM)


def test_failed_receipt_publication_never_finishes_a_movie(tmp_path, plan, actions, monkeypatch):
    from waxworks.actions import units as module

    root = tmp_path / 'run'
    complete_units(actions, root, plan, plan.levels[0])
    original = module.atomic_json

    def failed_publication(path, row):
        if path.name == 'complete.json':
            raise OSError('receipt publication failed')
        original(path, row)

    monkeypatch.setattr(module, 'atomic_json', failed_publication)
    with pytest.raises(OSError, match='publication failed'):
        actions.render_pass(root, plan, PROGRAM, 480)
    assert not list((root / 'passes').rglob('*.mp4'))
    assert not list((root / 'passes').rglob('complete.json'))
    assert actions.status(root, plan, PROGRAM)['stage'] == 'render'


def test_bounds_apply_to_whole_render_reel_and_source_bytes(tmp_path, plan, actions):
    from waxworks.actions.units import _payload

    units = tuple(replace(u, clock=replace(u.clock, frames=500001)) for u in plan.units)
    with pytest.raises(ValueError):
        replace(plan, units=units)
    path = tmp_path / 'oversized'
    path.write_bytes(b'12345')
    with pytest.raises(ValueError, match='byte limit'):
        _payload(path, 4)


def test_exported_plan_is_detached_from_immutable_inputs(plan):
    exported = plan.to_dict()
    exported['levels'][0]['height'] = 2160
    exported['layout']['clips'][0]['start'] = 900
    assert plan.levels[0].height == 480
    assert plan.layout.clips[0].start == -4


@pytest.mark.parametrize('malformed', [None, [], 'not-an-object'])
def test_malformed_receipt_requests_unit_repair(tmp_path, plan, actions, malformed):
    root = tmp_path / 'run'
    complete_units(actions, root, plan, plan.levels[0])
    path = actions.unit_directory(root, plan.units[0], plan.levels[0]) / 'footage.json'
    path.write_text(json.dumps(malformed))
    assert actions.status(root, plan, PROGRAM)['unit'] == 'a'
