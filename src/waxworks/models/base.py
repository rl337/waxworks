"""Mesh-only domain contract; backends and dependency injection stay outside."""

from abc import ABC, abstractmethod

from waxworks.mesh_preview.container_mesh import Mesh


def validate_segments(segments: int) -> None:
    """Reject noninteger or unsupported radial resolution before building geometry."""
    if type(segments) is not int or not 12 <= segments <= 256:
        raise ValueError("segments must be an integer from 12 to 256")


class MeshObject(ABC):
    """Base for modelled objects producing explicit vertices and triangles."""

    @abstractmethod
    def mesh(self, segments: int = 64) -> list[Mesh]:
        """Build fresh explicit mesh parts in metres, right-handed Z up.

        Return evaluated geometry, never an unevaluated CSG recipe. Future CSG
        evaluation must satisfy the clean-mesh contract before supplying parts.
        """
        raise NotImplementedError
