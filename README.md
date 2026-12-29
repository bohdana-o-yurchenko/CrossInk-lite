# CrossInk Lite

A small, fast reading firmware for one device: my own Xteink X3.

It is a fork of [CrossInk](https://github.com/uxjulia/CrossInk), which is itself a fork of
[CrossPoint Reader](https://github.com/crosspoint-reader/crosspoint-reader). CrossInk displays text really well, and it
comes with a lot of settings and connection features. For my taste it is also sluggish. I want to take the reading core
out of it, make that core fast, and remove everything else.

> **Status: phase 1, nothing removed yet.** The firmware in this repo is still the full CrossInk v2.1.0. This page
> describes where it is going; [PLAN.md](PLAN.md) describes how.

## The reader I want

Four screens:

1. **Home**: continue the current book, or go to the Library.
2. **Library**: the books on the SD card.
3. **Reader**: the book.
4. **Stats**: my reading statistics.

Inside a book I can:

- go to the next or previous page
- jump to a chapter from the table of contents
- view a footnote and come back
- create a bookmark, and return to it

Pictures work. The reader remembers my page. That's it.

## How it gets there

- **Speed comes first.** Boot, sleep, wake, opening and closing a book, page turns, and jumps are all timed. A change
  that is meant to make something faster has to show it in those numbers.
- **The laptop does the heavy work.** A desktop app will prepare books in advance, so the reader only has to show them.
- **No settings on the device.** I change settings once in a lifetime. The desktop app will write one global settings
  file. If reading that file turns out to cost noticeable time, the values get compiled into the firmware instead.
- **No per-book settings.** Every book looks the same.
- **One user, one device.** Only the X3 is built for and tested.

## What goes away

Settings screens, themes, dictionary, clippings, plugins, Wi-Fi and everything that uses it
(wireless file transfer, OPDS, Calibre and KOReader sync, online updates), and support for other devices and book formats.

## Build and run

You need an Apple silicon Mac with Homebrew.

```sh
.dev/scripts/setup.sh           # once: emulator, tools, test SD cards
.dev/scripts/build.sh           # build the firmware
.dev/scripts/emu.sh window      # run it in the X3 emulator
```

In the emulator, the arrow keys navigate, Enter selects, Backspace goes back, and P is the power button.

To measure its speed in the emulator, see [.dev/BENCHMARK.md](.dev/BENCHMARK.md).

To install it on a real X3 over USB:

```sh
.dev/scripts/build.sh -t upload
```

Use these scripts instead of calling `pio` directly: PlatformIO versions other than 6.1.19 break the build.

## Where things are

| Path | What it is |
| --- | --- |
| [PLAN.md](PLAN.md) | The plan, the measurements so far, and open decisions |
| [AGENTS.md](AGENTS.md) | Code map, hardware limits, and build details, for me and for coding agents |
| `src/`, `lib/` | The firmware |
| `freeink-sdk/` | Display, storage, and button drivers (submodule) |
| `docs/` | Inherited CrossInk documentation; it describes the full firmware, not this fork's goal |

## Credits and license

The hard parts were built by the [CrossPoint Reader](https://github.com/crosspoint-reader/crosspoint-reader) and
[CrossInk](https://github.com/uxjulia/CrossInk) authors. Released under the [MIT License](LICENSE); fonts and borrowed
code are listed in [licenses/](licenses/).
