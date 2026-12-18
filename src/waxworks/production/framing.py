"""Shot-authored portrait framing evaluated on the original picture clock."""

from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite


def validate_shots(metadata, *, allow_empty=False):
    """Validate the subject of each authored shot independent of delivery format."""
    shots = metadata.get("shots") if isinstance(metadata, dict) else None
    if not isinstance(shots, list) or (not shots and not allow_empty):
        raise ValueError("Expected a shot list with a subject for every shot")
    previous = -1
    for i, shot in enumerate(shots):
        if not isinstance(shot, dict):
            raise ValueError(f"Invalid shot {i}")
        start = shot.get("start_frame")
        if type(start) is not int or start <= previous or (i == 0 and start != 0):
            raise ValueError("Shot starts must increase from frame zero")
        subject = shot.get("subject")
        if not isinstance(subject, str) or subject.strip().casefold() in {
            "",
            "tbd",
            "todo",
            "unknown",
        }:
            raise ValueError(f"Shot at frame {start} needs a subject")
        previous = start
    return shots


@dataclass(frozen=True)
class PortraitTrack:
    """Full-height 9:16 crop. Each key is an absolute frame and normalised centre X."""

    frames: int
    keys: tuple[tuple[int, float], ...]

    @classmethod
    def from_shots(cls, metadata, sections):
        """Require an explicit composition for every section of a continuous take."""
        shots = validate_shots(metadata)
        if metadata.get("aspect") != [9, 16] or not sections:
            raise ValueError("Expected a 9:16 shot list")
        keys = []
        end = 0
        for shot, section in zip(shots, sections, strict=True):
            start = section["start_frame"]
            if start != end or shot["start_frame"] != start:
                raise ValueError("Shot timing mismatch")
            end = section["end_frame_exclusive"]
            points = shot.get("center_x")
            if (
                not isinstance(points, list)
                or not points
                or any(not isinstance(pair, list) or len(pair) != 2 for pair in points)
                or points[0][0] != start
            ):
                raise ValueError("Each shot needs a subject and opening key")
            for frame, x in points:
                if (
                    type(frame) is not int
                    or not start <= frame < end
                    or (keys and frame <= keys[-1][0])
                ):
                    raise ValueError("Crop keys must increase within each shot")
                # Half the 9:16 window in the 16:9 source.
                if (
                    type(x) not in (float, int)
                    or not isfinite(x)
                    or not 81 / 512 <= x <= 1 - 81 / 512
                ):
                    raise ValueError("Crop extends outside the source")
                keys.append((frame, x))
        return cls(end, tuple(keys))

    def center(self, frame: int) -> float:
        """Ease between anchors across section boundaries, holding the final pose."""
        if not 0 <= frame < self.frames:
            raise ValueError("Frame outside shot list")
        index = bisect_right(self.keys, (frame, 1.0))
        left, x = self.keys[index - 1]
        if index == len(self.keys):
            return x
        right, target = self.keys[index]
        t = (frame - left) / (right - left)
        return x + (target - x) * t * t * (3 - 2 * t)
