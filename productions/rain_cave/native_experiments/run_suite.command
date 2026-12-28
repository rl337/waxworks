#!/bin/zsh
set -eu
task_workspace="$(cd "$(dirname "$0")" && pwd)"
while [[ ! -f "$task_workspace/pyproject.toml" || ! -d "$task_workspace/src/waxworks" ]]; do
  [[ "$task_workspace" != / ]] || { print -u2 "Waxworks checkout not found"; exit 1; }
  task_workspace="$(dirname "$task_workspace")"
done
cd "$task_workspace"
exec .venv/bin/python -m waxworks.cli production benchmark "$@"
