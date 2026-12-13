"""Explicit dependency keys for derived render resources."""
from dataclasses import dataclass

from waxworks.production.checkpoints import digest


@dataclass(frozen=True)
class CacheDomain:
    """A named algorithm revision and the exact input revisions it depends on.

    Static surface properties should omit camera/time; lighting and wet-surface
    caches must include their light/weather state. Missing dependencies fail
    explicitly. This defines identity, not a persistent GPU cache implementation.
    """

    name: str
    revision: str
    dependencies: tuple[str, ...]

    def key(self, revisions: dict[str, str]) -> str:
        """Hash declared dependencies only; unrelated changes preserve reuse."""
        if not self.name or not self.revision or not self.dependencies or len(set(self.dependencies)) != len(self.dependencies):
            raise ValueError('Cache domain needs a name, revision and unique dependencies')
        missing = set(self.dependencies) - revisions.keys()
        if missing or any(not revisions[k] for k in self.dependencies):
            raise ValueError(f'Missing cache dependencies: {sorted(missing)}')
        return digest({'domain': self.name, 'revision': self.revision,
                       'inputs': {k: revisions[k] for k in self.dependencies}})
