#!/bin/sh
# Check that the reader never writes its settings file (boot, read, Library, sleep, wake). Takes under a minute.
#   settings_check.sh [--no-build] [EXTRA.json]
# EXTRA.json: settings to add to the test file. Uses the benchmark build in .pio/build-bench.
set -eu
dev=$(cd "$(dirname "$0")/.." && pwd)
root=$(dirname "$dev")
case "${1:-}" in
  -h|--help) sed -n '2,4p' "$0"; exit 0 ;;
  --no-build) shift ;;
  *) mkdir -p "$dev/bench"
     PLATFORMIO_BUILD_DIR="$root/.pio/build-bench" PLATFORMIO_BUILD_FLAGS=-DLOG_LEVEL=2 \
       "$dev/scripts/build.sh" > "$dev/bench/build.log" 2>&1 || { tail -20 "$dev/bench/build.log"; exit 1; } ;;
esac
mkdir -p "$dev/shots"
PATH="$(brew --prefix dosfstools)/sbin:$PATH" exec "$dev/venv/bin/python" "$dev/scripts/settings_check.py" "$@"
