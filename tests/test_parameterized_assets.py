"""Compile cases for parameterized assets, scenes, and game manifests."""

from __future__ import annotations

import pytest

from tests.support.parameterized_asset_cases import assert_case, iter_cases

_CASES = list(iter_cases())


@pytest.mark.parametrize("case", _CASES, ids=[case["id"] for case in _CASES])
def test_parameterized_asset_case(case: dict) -> None:
    assert_case(case)
