"""A publishable build must reject broken third-party documentation targets."""
import json

import pytest

from scripts import check_documentation


@pytest.mark.parametrize(
    ('body', 'error'),
    [
        ('<h1 id="api">API</h1><a href="#api">API</a>', None),
        ('<h1>API</h1>', 'Missing/duplicate anchor'),
        ('<h1 id="api">API</h1><p id="api">Duplicate</p>', 'Missing/duplicate anchor'),
        ('<h1 id="api">API</h1><a href="missing.html">Missing</a>', 'Broken link'),
        ('<h1 id="api">API</h1><a href="#removed">Missing</a>', 'Broken fragment'),
    ],
)
def test_public_documentation_targets(tmp_path, monkeypatch, body, error):
    fixtures = tmp_path / 'tests/fixtures'
    fixtures.mkdir(parents=True)
    (fixtures / 'documentation-urls.json').write_text(json.dumps({'index.html': ['api']}))
    html = tmp_path / 'html'
    html.mkdir()
    (html / 'index.html').write_text(body)
    monkeypatch.setattr(check_documentation, 'ROOT', tmp_path)
    if error:
        with pytest.raises(AssertionError, match=error):
            check_documentation.check_html(html)
    else:
        check_documentation.check_html(html)


def test_reed_card_matches_picture_clock_and_frame_provenance():
    import hashlib
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    project = root / "productions/reed_bed"
    manifest = json.loads((project / "production.json").read_text())
    timing = json.loads((project / "timing.json").read_text())
    extent = manifest["frame_rate"] * manifest["duration_seconds"]
    assert timing["clock"]["frames"] == extent == 5472
    assert timing["sections"][-1]["end_frame_exclusive"] == extent
    site = root / "docs/sphinx"
    card = (site / manifest["card"]).with_suffix(".rst").read_text()
    folder = site / "_static/productions/002-reed-bed"
    stills = json.loads((folder / "stills.json").read_text())
    assert stills["fps"] == manifest["frame_rate"] == 24
    for row in stills["frames"]:
        assert 0 <= row["frame"] < extent
        second, offset = divmod(row["frame"], stills["fps"])
        assert offset == 0
        assert f"{second // 60:02}:{second % 60:02}" in card
        assert row["image"] in card
        assert hashlib.sha256((folder / row["image"]).read_bytes()).hexdigest() == row["sha256"]
