"""Coverage gate unit checks; actual workflows are exercised by action acceptance."""
import json
import shutil
from pathlib import Path

import pytest

from scripts.check_action_coverage import check

ROOT = Path(__file__).resolve().parents[1]


def test_public_actions_have_story_and_evidence_coverage():
    assert check(ROOT) == []


@pytest.mark.parametrize('defect',['missing-action','unknown-story','missing-evidence','missing-planned'])
def test_action_coverage_rejects_contract_gaps(tmp_path, defect):
    directory = tmp_path/'docs/requirements'
    directory.mkdir(parents=True)
    for name in ('story-coverage.json','action-coverage.json'):
        shutil.copy2(ROOT/'docs/requirements'/name,directory/name)
    path = directory/'action-coverage.json'
    data = json.loads(path.read_text())
    for row in data['operations']:
        for evidence in row['evidence']:
            file = tmp_path/evidence
            file.parent.mkdir(parents=True,exist_ok=True)
            file.touch()
    if defect == 'missing-action':
        data['operations'].pop()
    elif defect == 'unknown-story':
        data['operations'][0]['stories'] = ['not_a_story']
    elif defect == 'missing-evidence':
        data['operations'][0]['evidence'] = ['missing.py']
    else:
        data['unimplemented'].pop()
    path.write_text(json.dumps(data))
    assert check(tmp_path)
