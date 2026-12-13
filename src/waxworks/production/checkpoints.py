"""Content-verified frame checkpoints, independent of renderer and image codec."""
from __future__ import annotations

import hashlib
import json
import os
import tempfile
from pathlib import Path
from typing import Callable


def digest(value: object) -> str:
    """Hash canonical JSON; reject nonfinite values instead of ambiguous identities."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    allow_nan=False).encode()).hexdigest()


def file_digest(path: Path) -> str:
    """Stream a local file into SHA-256 without loading a film into memory."""
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def atomic_bytes(path: Path, payload: bytes) -> None:
    """Flush and atomically replace a file using a sibling temporary file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix='.' + path.name, suffix='.partial', dir=path.parent)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def atomic_json(path: Path, value: object) -> None:
    """Atomically persist finite JSON data."""
    atomic_bytes(path, (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + '\n').encode())


class FrameCheckpoints:
    """Verify a run identity and its completed frames before reusing any work.

    The caller owns an exclusive writer lock and injects image validation. Identity
    includes source, shader, scene, seeds and quality; operational deadlines do not
    belong in it. A frame without its matching receipt is never reusable. Existing
    directories without a manifest are rejected, including legacy frame-only runs.
    """

    def __init__(self, root: Path, identity: dict, validate: Callable[[Path], None], *, resume: bool = False):
        identity = json.loads(json.dumps(identity, sort_keys=True, allow_nan=False))
        self.root = root
        self.validate = validate
        self.identity = digest(identity)
        manifest = root / 'checkpoint.json'
        if resume:
            if not manifest.is_file():
                raise ValueError('No verified checkpoint manifest; cannot adopt legacy frames')
            saved = json.loads(manifest.read_text())
            if saved != {'schema': 1, 'identity': identity, 'sha256': self.identity}:
                raise ValueError('Checkpoint identity differs: sources, scene or settings changed')
        else:
            if root.exists():
                raise ValueError('Checkpoint directory exists; explicit resume required')
            root.mkdir(parents=True)
            atomic_json(manifest, {'schema': 1, 'identity': identity, 'sha256': self.identity})
        (root / 'frames').mkdir(exist_ok=True)
        (root / 'receipts').mkdir(exist_ok=True)

    def path(self, frame: int) -> Path:
        """Return a numbered PNG path, rejecting negative/noninteger frame IDs."""
        if type(frame) is not int or frame < 0:
            raise ValueError('Frame must be a nonnegative integer')
        return self.root / 'frames' / f'{frame:06d}.png'

    def reusable(self, frame: int) -> bool:
        """Return false for missing, corrupt, mismatched or undecodable frames."""
        path = self.path(frame)
        receipt = self.root / 'receipts' / f'{frame:06d}.json'
        try:
            saved = json.loads(receipt.read_text())
            if saved != {'identity': self.identity, 'frame': frame, 'sha256': file_digest(path)}:
                return False
            self.validate(path)
            return True
        except (OSError, ValueError, KeyError):
            return False

    def record(self, frame: int) -> None:
        """Record an already atomically written frame only after decoding validation."""
        path = self.path(frame)
        self.validate(path)
        atomic_json(self.root / 'receipts' / f'{frame:06d}.json',
                    {'identity': self.identity, 'frame': frame, 'sha256': file_digest(path)})

    def require(self, frames: range) -> None:
        """Reject incomplete/corrupt sequences before encoding."""
        bad = [frame for frame in frames if not self.reusable(frame)]
        if bad:
            raise ValueError(f'Missing or invalid frames: {bad[:16]} (total {len(bad)})')
