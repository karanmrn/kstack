#!/bin/sh
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
scratch=$(mktemp -d "${TMPDIR:-/tmp}/kstack-tests.XXXXXXXX")
scratch=$(CDPATH='' cd -- "$scratch" && pwd -P)
trap 'rm -rf "$scratch"' EXIT HUP INT TERM
mkdir "$scratch/tmp"
export TMPDIR="$scratch/tmp"

python3 -m unittest discover -s "$root/tests"

cp -R "$root/skills/statechart" "$scratch/statechart"
cp -R "$root/skills/poteto-mode/scripts" "$scratch/watcher"
export npm_config_ignore_scripts=true
export npm_config_cache="$scratch/npm-cache"
export BUN_INSTALL_CACHE_DIR="$scratch/bun-cache"

(
  cd "$scratch/statechart/scripts"
  npm install --ignore-scripts --no-audit --no-fund --no-package-lock
  npm test
)
(
  cd "$scratch/watcher"
  bun install --frozen-lockfile --ignore-scripts
  bun test watch-pr
  bun run typecheck
)
