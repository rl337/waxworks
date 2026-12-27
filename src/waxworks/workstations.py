"""Operator-owned SSH destinations shared by rendering and storage."""

import json
import os
import re
from pathlib import Path


def hosts():
    """Read one local map. Explicit process settings override operator defaults."""
    raw = os.environ.get("WAXWORKS_STORAGE_HOSTS")
    if raw is None:
        root = Path(os.environ.get("MECHA_WORKSPACE") or Path(__file__).resolve().parents[2])
        try:
            raw = (root / ".env/workstations.json").read_text()
        except FileNotFoundError:
            raw = "{}"
    config = json.loads(raw)
    if not isinstance(config, dict):
        raise ValueError("Expected a JSON map of workstation names to SSH destinations")
    spark = os.environ.get("WAXWORKS_SPARK_HOST")
    if spark is not None:
        if spark:
            config["sparkstation"] = spark
        else:
            config.pop("sparkstation", None)
    for name, target in config.items():
        if (
            name in ("local", "all")
            or not re.fullmatch("[a-z][a-z0-9-]*", name)
            or not isinstance(target, str)
            or not re.fullmatch(r"(?:[\w.][\w.-]*@)?[\w][\w.-]*", target, re.ASCII)
        ):
            raise ValueError("Invalid workstation name or SSH destination")
    return config


if __name__ == "__main__":
    import sys

    print(hosts()[sys.argv[1]])
