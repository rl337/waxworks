"""Compatibility import and launcher for ``waxworks render-study``."""
import sys

from waxworks.cli import main
from waxworks.rendering.material_study import ReferenceConfig, study_request

__all__ = ["ReferenceConfig", "study_request"]

if __name__ == "__main__":
    raise SystemExit(main(["render-study", *sys.argv[1:]]))
