"""Recover interrupted work without reusing damaged or incompatible output."""
import json

import pytest

from waxworks.production.cache_keys import CacheDomain
from waxworks.production.checkpoints import FrameCheckpoints, atomic_bytes
from waxworks.production.measurements import summarize


def validate(path):
    if not path.read_bytes().startswith(b'complete:'):
        raise ValueError('Undecodable frame')


def test_resume_preserves_good_frames_replaces_corruption_and_rejects_partial(tmp_path):
    identity = {'scene': 'v1', 'shader': 'a', 'samples': 128, 'seed': 7}
    root = tmp_path / 'run'
    store = FrameCheckpoints(root, identity, validate)
    for i in range(3):
        atomic_bytes(store.path(i), b'complete:' + str(i).encode())
        store.record(i)
    original = store.path(0).stat().st_mtime_ns
    store.path(1).write_bytes(b'truncated')
    store.path(2).write_bytes(b'complete:modified')
    store.path(3).with_suffix('.tmp').write_bytes(b'complete:3')
    resumed = FrameCheckpoints(root, identity, validate, resume=True)
    rendered = []
    for i in range(4):
        if not resumed.reusable(i):
            rendered.append(i)
            atomic_bytes(resumed.path(i), b'complete:' + str(i).encode())
            resumed.record(i)
    assert rendered == [1, 2, 3]
    resumed.require(range(4))
    assert resumed.path(0).stat().st_mtime_ns == original
    assert [resumed.path(i).read_bytes() for i in range(4)] == [b'complete:0', b'complete:1', b'complete:2', b'complete:3']


@pytest.mark.parametrize('field,value', [('scene', 'v2'), ('shader', 'b'), ('samples', 256), ('seed', 8)])
def test_reject_changed_identity(tmp_path, field, value):
    identity = {'scene': 'v1', 'shader': 'a', 'samples': 128, 'seed': 7}
    FrameCheckpoints(tmp_path / 'run', identity, validate)
    with pytest.raises(ValueError, match='identity differs'):
        FrameCheckpoints(tmp_path / 'run', {**identity, field: value}, validate, resume=True)


def test_unknown_or_unrecorded_frames_are_not_adopted(tmp_path):
    with pytest.raises(ValueError, match='No verified'):
        FrameCheckpoints(tmp_path, {}, validate, resume=True)
    store = FrameCheckpoints(tmp_path / 'new', {}, validate)
    atomic_bytes(store.path(0), b'complete:0')
    assert not store.reusable(0)
    with pytest.raises(ValueError, match='Missing or invalid'):
        store.require(range(1))
    with pytest.raises(ValueError, match='explicit resume'):
        FrameCheckpoints(store.root, {}, validate)
    assert json.loads((store.root / 'checkpoint.json').read_text())['schema'] == 1


def test_dependencies_do_not_invalidate_unrelated_caches():
    domain = CacheDomain('dry-surface', '1', ('geometry', 'material'))
    inputs = {'geometry': 'a', 'material': 'b', 'camera': 'c'}
    assert domain.key(inputs) == domain.key({**inputs, 'camera': 'd'})
    for name in domain.dependencies:
        assert domain.key(inputs) != domain.key({**inputs, name: 'changed'})
    wet = CacheDomain('wet-surface', '1', ('geometry', 'material', 'weather'))
    with pytest.raises(ValueError, match='Missing'):
        wet.key(inputs)
    assert wet.key({**inputs, 'weather': 'dry'}) != wet.key({**inputs, 'weather': 'wet'})


def test_profile_reports_distributions_and_unavailable_metrics():
    report = summarize([{'frame': 0, 'seconds': 1}, {'frame': 1, 'seconds': 3}, {'frame': 600, 'seconds': 4}])
    assert report['sections']['0']['p50'] == 2
    assert report['sections']['0']['p95'] == pytest.approx(2.9)
    assert report['gpu_utilisation'] is None


def test_estimates_weight_sections_and_refuse_guessing():
    from waxworks.production.measurements import estimate_duration
    estimate = estimate_duration({'glass': 100, 'tins': 200}, {'glass': [4, 6], 'tins': [1, 1]})
    assert estimate['p50_seconds'] == 700
    assert estimate['p95_seconds'] == 790
    with pytest.raises(ValueError, match='Every scheduled section'):
        estimate_duration({'unseen': 10}, {})


def test_identity_is_canonical_json_and_rejects_nonfinite_values(tmp_path):
    identity = {'resolution': (960, 540)}
    FrameCheckpoints(tmp_path / 'run', identity, validate)
    FrameCheckpoints(tmp_path / 'run', identity, validate, resume=True)
    with pytest.raises(ValueError):
        FrameCheckpoints(tmp_path / 'bad', {'seed': float('nan')}, validate)
