"""Structural action/story coverage; never treat this as a visual/GPU verdict."""
import inspect
import json
from pathlib import Path

import waxworks.actions as actions


def check(root: Path) -> list[str]:
    """Return unknown/missing actions, stories and evidence links without running them."""
    data = json.loads((root/'docs/requirements/action-coverage.json').read_text())
    stories = {s['id'] for s in json.loads((root/'docs/requirements/story-coverage.json').read_text())['stories']}
    actual = {f'{name}.{method}' for name in actions.__all__
              for method, _ in inspect.getmembers(getattr(actions,name),inspect.isfunction)
              if not method.startswith('_')}
    recorded = [row['action'] for row in data['operations']]
    errors = []
    if set(recorded) != actual or len(recorded) != len(set(recorded)):
        errors.append('Public action inventory differs from story coverage')
    mapped = set()
    for row in data['operations']:
        if not row['stories'] or set(row['stories']) - stories:
            errors.append(f"Unknown/missing story for {row['action']}")
        mapped.update(row['stories'])
        if not row['limits'].strip() or not row['evidence']:
            errors.append(f"Missing evidence/limits for {row['action']}")
        for path in row['evidence']:
            if not (root/path).exists():
                errors.append(f'Missing action evidence: {path}')
    pending = [row['story'] for row in data['unimplemented']]
    if (mapped | set(pending) != stories or mapped & set(pending)
            or len(pending) != len(set(pending))):
        errors.append('Story must map to actions or an explicit unimplemented capability')
    if any(not row['reason'].strip() for row in data['unimplemented']):
        errors.append('Missing unimplemented capability reason')
    return errors
