#!/bin/sh
# Build CrossInk for the X3/X4 with the PlatformIO core pinned like CI
# (.github/actions/setup-platformio): a newer core breaks the build mid-way.
# usage: .dev/scripts/build.sh [pio run args...]   (default: -e default)
set -eu
root=$(cd "$(dirname "$0")/../.." && pwd)
penv=$HOME/.platformio/penv
export UV_CONSTRAINT="$root/.dev/scripts/pio-constraint.txt"
export PATH="$penv/bin:$PATH"
cd "$root"
case "$(pio --version)" in
  *" 6.1.19") ;;
  *) echo "expected PlatformIO 6.1.19, got: $(pio --version)" >&2; exit 1 ;;
esac
[ $# -gt 0 ] || set -- -e default
exec pio run -j "$(( $(sysctl -n hw.ncpu) - 2 ))" "$@"
