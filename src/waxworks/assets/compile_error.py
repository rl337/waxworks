"""Compile failures for parameterized assets, scenes, and game manifests."""

from __future__ import annotations


class AssetCompileError(ValueError):
    """A definition, binding, scene, or manifest request cannot be compiled.

    ``code`` is a stable token tests and the CLI can match. The message is
    the human-readable detail.
    """

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
