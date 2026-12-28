#!/bin/zsh
set -eu
task_workspace="$(cd "$(dirname "$0")" && pwd)"
while [[ ! -f "$task_workspace/pyproject.toml" || ! -d "$task_workspace/src/waxworks" ]]; do
  [[ "$task_workspace" != / ]] || { print -u2 "Waxworks checkout not found"; exit 1; }
  task_workspace="$(dirname "$task_workspace")"
done
cd "$task_workspace"
exec .venv/bin/python -m waxworks.cli production adaptive-study -- \
  --compare-existing build/renders/rain-cave-metal-256 \
  --baseline-log build/ci/metal/results/20261212-170128-2e8b5c77.log \
  --frames 85 \
  --output "build/benchmarks/rain-cave-adaptive-85-$(date +%Y%m%d-%H%M%S)"
