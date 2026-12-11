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
