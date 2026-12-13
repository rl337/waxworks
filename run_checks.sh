#!/usr/bin/env bash
# Same offline gate locally and in CI; never inject sibling checkout paths.
set -euo pipefail
root="$(cd "$(dirname "$0")" && pwd)"
cd "$root"
python="${PYTHON:-$root/.venv/bin/python}"
if [[ ! -x "$python" ]]; then python="${PYTHON:-python3}"; fi
mkdir -p build
export RUFF_CACHE_DIR="$root/build/ruff-cache"
export PYTHONDONTWRITEBYTECODE=1
"$python" -m ruff check src tests scripts scenes docs/sphinx
"$python" -m pytest -q -o cache_dir=build/pytest-cache
"$python" -m build --no-isolation --outdir build/dist
"$python" -m waxworks.cli check distribution
"$python" -m waxworks.cli check documentation
