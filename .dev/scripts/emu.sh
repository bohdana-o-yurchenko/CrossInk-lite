#!/bin/sh
# Run X3 firmware in the local emulator.
#   emu.sh window [crossink|crosspoint]          interactive window
#   emu.sh snap [crossink|crosspoint] STEP...    headless, on throwaway copies
#   emu.sh sd NAME [BOOKS_DIR]                   create .dev/sd/NAME.img (default .dev/books)
# CrossInk always uses the latest .pio/build/default.
# Steps: wait:SECONDS  press:KEY[:MS]  shot:NAME.png (saved in .dev/shots)
# Keys: back confirm left right up down power
set -eu
dev=$(cd "$(dirname "$0")/.." && pwd)
root=$(dirname "$dev")
tools=$dev/qemu/eink-qemu
usage() { sed -n '2,8p' "$0" >&2; exit 2; }

pick_firmware() {
  case "$1" in
    crossink) source=$root/.pio/build/default ;;
    crosspoint) source=$dev/firmware/crosspoint-2.1.0-x3-x4.bin ;;
  esac
  flash=$dev/flash/$1.bin
  card=$dev/sd/$1.img
  [ -e "$source" ] || { echo "missing $source (run .dev/scripts/build.sh?)" >&2; exit 1; }
  [ -f "$card" ] || { echo "missing $card (run: emu.sh sd $1)" >&2; exit 1; }
}

[ $# -gt 0 ] || usage
command=$1; shift
name=crossink
case "$command" in window|snap)
  case "${1:-}" in crossink|crosspoint) name=$1; shift ;; esac ;;
esac

case "$command" in
  window)
    [ $# -eq 0 ] || usage
    pick_firmware "$name"
    # Two emulators writing one card or flash copy would corrupt it.
    if lsof -t "$card" >/dev/null 2>&1; then
      echo "$name is already open; close that window first" >&2; exit 1
    fi
    python3 "$tools/mkflash.py" "$source" "$flash" --machine x3
    exec "$tools/run.sh" "$flash" "$card"
    ;;
  snap)
    [ $# -gt 0 ] || usage
    pick_firmware "$name"
    tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; trap 'exit 1' INT TERM
    python3 "$tools/mkflash.py" "$source" "$tmp/flash.bin" --machine x3
    cp -c "$card" "$tmp/sd.img" 2>/dev/null || cp "$card" "$tmp/sd.img"
    cd "$dev/shots"
    python3 "$tools/drive.py" "$tmp/flash.bin" "$tmp/sd.img" "$dev/shots/$name.log" "$@"
    echo "log and screenshots: $dev/shots"
    ;;
  sd)
    [ $# -ge 1 ] && [ $# -le 2 ] || usage
    card=$dev/sd/$1.img
    [ ! -e "$card" ] || { echo "$card exists; remove it first to start over" >&2; exit 1; }
    PATH="$(brew --prefix dosfstools)/sbin:$PATH" python3 "$tools/mksd.py" "$card" 2050 "${2:-$dev/books}"
    echo "created $card"
    ;;
  *) usage ;;
esac
