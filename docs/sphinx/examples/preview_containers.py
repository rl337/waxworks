"""Generate local container artifacts; no graphics application or server needed."""
from pathlib import Path

from waxworks.assets import builtin_catalog
from waxworks.mesh_preview.container_preview import write_container_preview


def main(output: Path = Path("build/python-api/containers")) -> Path:
    """Write the container study and return its portable HTML entry point."""
    return write_container_preview(builtin_catalog(), output, segments=24)


if __name__ == "__main__":
    print(main())
