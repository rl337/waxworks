"""Check requirement/story traceability; this is not an acceptance verdict."""
from __future__ import annotations

import json
import re
from pathlib import Path

REQUIREMENT = re.compile(r"^(?:-\s+|###\s+)(?:\*\*)?([A-Z][A-Z0-9]*-\d+)(?=[:\s*])", re.M)


def check(root: Path) -> list[str]:
    """Return structural coverage errors without executing linked evidence."""
    directory = root / 'docs/requirements'
    catalog = json.loads((directory / 'story-coverage.json').read_text())
    personas = set(re.findall(r'^\| `([a-z_]+)` \|', (root / 'docs/personas.md').read_text(), re.M))
    errors = []
    covered = {}
    story_ids = set()
    for story in catalog['stories']:
        ident = story['id']
        if ident in story_ids:
            errors.append(f'Duplicate story: {ident}')
        story_ids.add(ident)
        file = root / story['path']
        if not file.is_file():
            errors.append(f'Missing story: {ident}')
            continue
        text = file.read_text()
        if not re.search(r'(?:\| id \||- ID:)\s*`' + re.escape(ident) + '`', text):
            errors.append(f'Story identity mismatch: {ident}')
        if story['persona'] not in personas or not re.search(
            r'(?:\| persona \||- Persona:)\s*`' + re.escape(story['persona']) + '`', text):
            errors.append(f'Unselected or mismatched persona: {ident}')
        if not re.search(r'(?im)^## Acceptance(?: criteria)?\s*$|^- [A-Z]+-STORY-\d+:', text):
            errors.append(f'Missing acceptance criteria: {ident}')
        if not story['evidence'] or not story['limits'].strip():
            errors.append(f'Missing evidence or limitations: {ident}')
        for evidence in story['evidence']:
            if not (root / evidence).exists():
                errors.append(f'Missing evidence path: {ident}: {evidence}')
    actual_story_files = {p.relative_to(root).as_posix() for p in (directory / 'stories').glob('*.md')}
    if actual_story_files != {s['path'] for s in catalog['stories']}:
        errors.append('Story inventory differs from coverage catalog')
    for entry in catalog['requirements']:
        file = entry['path']
        if file in covered:
            errors.append(f'Duplicate requirement document: {file}')
        covered[file] = entry
        if not entry['stories'] or set(entry['stories']) - story_ids:
            errors.append(f'Unknown or absent story mapping: {file}')
    excluded = catalog['excluded_documents']
    for file, reason in excluded.items():
        if not reason.strip() or file in covered or not (root / file).is_file():
            errors.append(f'Invalid document exclusion: {file}')
    actual_files = {p.relative_to(root).as_posix() for p in directory.glob('*.md')}
    if actual_files != set(covered) | set(excluded):
        errors.append('Requirement document inventory differs from coverage catalog')
    for file in actual_files:
        ids = REQUIREMENT.findall((root / file).read_text())
        if file in excluded:
            if ids:
                errors.append(f'Active requirement IDs cannot be excluded: {file}')
            continue
        recorded = covered.get(file, {}).get('ids', [])
        if not ids or len(ids) != len(set(ids)) or len(recorded) != len(set(recorded)) or set(ids) != set(recorded):
            errors.append(f'Unmapped, duplicate or stale requirement IDs: {file}')
    return errors


if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    problems = check(root)
    if problems:
        raise SystemExit('\n'.join(problems))
    print('Requirement/story coverage is structurally complete; acceptance remains separate.')
