"""Exercise the traceability gate; a mapped story is not an acceptance verdict."""
import json
import runpy
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CHECK = runpy.run_path(str(ROOT / 'scripts/check_story_coverage.py'))['check']


def test_repository_story_coverage():
    assert CHECK(ROOT) == []


@pytest.mark.parametrize('defect', [
    'new-requirement', 'new-document', 'missing-story', 'wrong-persona',
    'missing-evidence', 'unknown-story', 'duplicate-id', 'missing-acceptance',
])
def test_coverage_refuses_unmapped_or_invalid_contracts(tmp_path, defect):
    shutil.copytree(ROOT / 'docs', tmp_path / 'docs')
    path = tmp_path / 'docs/requirements/story-coverage.json'
    data = json.loads(path.read_text())
    for story in data['stories']:
        for evidence in story['evidence']:
            target = tmp_path / evidence
            if not target.exists():
                target.parent.mkdir(parents=True, exist_ok=True)
                target.touch()
    if defect == 'new-requirement':
        file = tmp_path / data['requirements'][0]['path']
        file.write_text(file.read_text() + '\n- **NEW-01:** New behaviour MUST have a story.\n')
    elif defect == 'new-document':
        (tmp_path / 'docs/requirements/new.md').write_text('- **NEW-01:** New feature.\n')
    elif defect == 'missing-story':
        (tmp_path / data['stories'][0]['path']).unlink()
    elif defect == 'wrong-persona':
        data['stories'][0]['persona'] = 'unselected_person'
    elif defect == 'missing-evidence':
        data['stories'][0]['evidence'] = ['tests/not-a-real-test.py']
    elif defect == 'unknown-story':
        data['requirements'][0]['stories'] = ['not_a_story']
    elif defect == 'duplicate-id':
        data['requirements'][0]['ids'].append(data['requirements'][0]['ids'][0])
    else:
        story = data['stories'][0]
        (tmp_path / story['path']).write_text(
            f"- ID: `{story['id']}`\n- Persona: `{story['persona']}`\nNo criteria yet.\n")
    path.write_text(json.dumps(data))
    assert CHECK(tmp_path)
