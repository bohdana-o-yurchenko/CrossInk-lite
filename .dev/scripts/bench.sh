#!/bin/sh
# Time every operation of the reader in the emulator and append the results to .dev/bench/results.csv.
#   bench.sh [--runs N] [--label NAME] [--no-build] [BOOK...]   run (default: 1 run, label "baseline")
#            [--settings FILE.json] [--parts reading,pictures,power]   test other settings, or only some operations
#   bench.sh --report [--label NAME]                            print the latest results again
# One run takes about a minute and repeats within 0.06 s; use --runs 3 for numbers worth keeping.
# BOOK is a file name in .dev/books without .epub (default: Dracula and both Monte Cristos).
# The firmware is a separate build with debug logging in .pio/build-bench; the normal build is not touched.
set -eu
dev=$(cd "$(dirname "$0")/.." && pwd)
root=$(dirname "$dev")
build=1; report=0; books=0
for arg; do
  shift
  case "$arg" in
    -h|--help) sed -n '2,8p' "$0"; exit 0 ;;
    --no-build) build=0; continue ;;
    --report) build=0; report=1 ;;
    -*) skip=1 ;;
    *) if [ "${skip:-0}" = 1 ]; then skip=0; else books=1; fi ;;
  esac
  set -- "$@" "$arg"
done
[ $books = 1 ] || [ $report = 1 ] || set -- "$@" dracula count-of-monte-cristo count-of-monte-cristo-images
if [ $build = 1 ]; then
  mkdir -p "$dev/bench"
  echo "building the benchmark firmware (log: .dev/bench/build.log)"
  PLATFORMIO_BUILD_DIR="$root/.pio/build-bench" PLATFORMIO_BUILD_FLAGS=-DLOG_LEVEL=2 \
    "$dev/scripts/build.sh" > "$dev/bench/build.log" 2>&1 || { tail -20 "$dev/bench/build.log"; exit 1; }
fi
PATH="$(brew --prefix dosfstools)/sbin:$PATH" exec "$dev/venv/bin/python" "$dev/scripts/bench.py" "$@"
