#!/usr/bin/env bash
set -euo pipefail
tmp="$(mktemp -d "${RUNNER_TEMP:?}/dasta-excel.XXXXXXXX")"
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
python3 -I -m pip --isolated --disable-pip-version-check install \
  --no-input --no-deps --only-binary=:all: --require-hashes --no-compile \
  --target "$tmp/packages" -r "$GITHUB_ACTION_PATH/requirements.txt"
python3 -I "$GITHUB_ACTION_PATH/inspect_exports.py" "$tmp/packages"
