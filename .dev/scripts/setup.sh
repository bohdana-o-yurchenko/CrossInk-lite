#!/bin/sh
# Prepare a fresh clone for X3 work on an Apple silicon Mac with Homebrew.
# Safe to rerun: it only adds what is missing.
set -eu
dev=$(cd "$(dirname "$0")/.." && pwd)
root=$(dirname "$dev")
emulator=eink-qemu-riscv32-softmmu-0.12.2-aarch64-apple-darwin.tar.xz
crosspoint=crosspoint-2.1.0-x3-x4.bin

[ "$(uname -sm)" = "Darwin arm64" ] || { echo "this script supports Apple silicon Macs only" >&2; exit 1; }

# fetch URL FILE SHA256
fetch() {
  if [ ! -f "$2" ]; then
    echo "downloading $(basename "$2")"
    curl -fsSL -o "$2.part" "$1"
    echo "$3  $2.part" | shasum -a 256 -c - >/dev/null || { rm -f "$2.part"; echo "bad checksum: $1" >&2; exit 1; }
    mv "$2.part" "$2"
  fi
}

for formula in glib pixman sdl2-compat libx11 libslirp libgcrypt libpng dosfstools mtools librsvg python@3.13; do
  brew list --versions "$formula" >/dev/null || brew install "$formula"
done
python=$(brew --prefix python@3.13)/bin/python3.13

[ -f "$root/freeink-sdk/library.json" ] || [ -d "$root/freeink-sdk/libs" ] ||
  git -C "$root" submodule update --init --recursive freeink-sdk

mkdir -p "$dev/downloads" "$dev/firmware" "$dev/flash" "$dev/sd" "$dev/shots"
fetch "https://github.com/serialx/eink-qemu/releases/download/0.12.2/$emulator" \
  "$dev/downloads/$emulator" 02d41481524f070b6f4bf916f9710441e8139c05c4cf5f110bade0902753abaf
fetch "https://github.com/crosspoint-reader/crosspoint-reader/releases/download/2.1.0/$crosspoint" \
  "$dev/firmware/$crosspoint" 84a98c7ec30b6577f15c9fa8dd83304b46952bff47e941ff794d428dc3021cb0
[ -x "$dev/qemu/bin/qemu-system-riscv32" ] || tar -xf "$dev/downloads/$emulator" -C "$dev"

# Python tools for font, icon and formatting scripts.
if [ ! -x "$dev/venv/bin/clang-format" ]; then
  "$python" -m venv "$dev/venv"
  (cd "$root" && "$dev/venv/bin/pip" install -q -r requirements.txt 'clang-format==21.*')
fi

# PlatformIO, pinned like CI. build.sh reports it if another version is installed.
penv=$HOME/.platformio/penv
if [ ! -x "$penv/bin/pio" ]; then
  "$python" -m venv "$penv"
  "$penv/bin/pip" install -q -r "$dev/scripts/pio-constraint.txt"
fi

for card in crossink crosspoint; do
  [ -f "$dev/sd/$card.img" ] || "$dev/scripts/emu.sh" sd "$card"
done
echo "ready: run .dev/scripts/build.sh, then .dev/scripts/emu.sh window"
