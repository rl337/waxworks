"""Run the meta-object docstring doctests.

The parameterization write-ups live on the objects. This test is how
those doctests run under pytest, whose test paths do not include src.
"""

from __future__ import annotations

import doctest

from waxworks.assets import container_look, meta_object, minimalist_office_look


def test_scene_object_doctests() -> None:
    flags = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE
    failures = 0
    for module in (meta_object, minimalist_office_look, container_look):
        failed, attempted = doctest.testmod(module, optionflags=flags)
        if attempted == 0:
            raise AssertionError(f"{module.__name__} has no doctests")
        failures += failed
    if failures:
        raise AssertionError(f"{failures} doctest(s) failed")
