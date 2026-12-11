"""Reject identifiers that would pull the N14E / Untitled archive into a build."""

from __future__ import annotations

from waxworks.assets.compile_error import AssetCompileError


def assert_catalog_id_allowed(value: str) -> None:
    """Raise ``forbidden_archive`` when ``value`` names the N14E archive."""
    text = value.replace("\\", "/").lower()
    banned = (
        "untitled/" in text
        or text == "untitled"
        or text.startswith("untitled.")
        or "n14e" in text
        or "anchor_f" in text
        or "anchor_m" in text
    )
    if banned:
        raise AssetCompileError(
            "forbidden_archive",
            f"{value!r} is an Untitled/N14E archive id and cannot enter the foundry",
        )
