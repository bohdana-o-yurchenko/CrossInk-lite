# CrossInk Lite

My own version of [CrossInk](https://github.com/uxjulia/CrossInk), the e-reader firmware, for one device: my Xteink X3.

I installed the latest CrossInk on my X3 and it is good. So this is no longer a strip-down. The firmware keeps all of
CrossInk's features, and I change only the parts that bother me.

> **Status:** based on CrossInk v2.1.0. A few speed fixes are done and tested in the emulator only. No build from this
> repo has been installed on my X3 yet. [PLAN.md](PLAN.md) has the order of work and what is done.

## What I am changing

1. **Cleaner screens.** A visual redesign of some screens. They keep doing what they do now.
2. **Buttons.** Different buttons on some screens, to make moving around easier for me.
3. **Speed.** Falling asleep with my own picture is very slow, so that comes first. Indexing a new book matters less.
4. **My reading settings.** I pick one font and one set of reader settings. Once I can comfortably change them from
   outside the reader, they disappear from its reading screens. The web settings page may already be enough for that.
5. **Prepared books.** My Mac does the slow work on a book before it goes to the reader.

## What stays

Everything else: Wi-Fi, the web pages, themes, the dictionary, statistics, and the other book formats. The Wi-Fi parts are
essential, because **USB data is blocked on my X3**. Books, settings, and new firmware all have to arrive over Wi-Fi or on
the SD card.

## Build and try it

You need an Apple silicon Mac with Homebrew.

```sh
.dev/scripts/setup.sh           # once: emulator, tools, test SD cards
.dev/scripts/build.sh           # build the firmware
.dev/scripts/emu.sh window      # run it in the X3 emulator
```

In the emulator, the arrow keys navigate, Enter selects, Backspace goes back, and P is the power button.

Use these scripts instead of calling `pio` directly: PlatformIO versions other than 6.1.19 break the build. To measure
speed, see [.dev/BENCHMARK.md](.dev/BENCHMARK.md).

## Install it on the X3

Before the first install, do the [recovery check](PLAN.md#1-install-without-usb). There is no cable to fall back on.

1. Build the firmware. The file is `.pio/build/default/firmware-x3-x4.bin`.
2. On the reader, open **File Transfer** and connect to Wi-Fi. Open the address it shows, usually
   `http://crosspoint.local/`, and upload the file. Copying it to the SD card works too.
3. On the reader, open **Settings > System > SD Card Firmware Update**, choose the file, and confirm.
4. Leave the reader on until it restarts.

Do not use **Check for Updates** on the reader: it installs the official CrossInk over this version.

## Where things are

| Path | What it is |
| --- | --- |
| [PLAN.md](PLAN.md) | Order of work, measurements, and open questions |
| [AGENTS.md](AGENTS.md) | Code map, hardware limits, and build details, for me and for coding agents |
| `src/`, `lib/` | The firmware |
| `web/` | The web pages the reader serves over Wi-Fi |
| `freeink-sdk/` | Display, storage, and button drivers (submodule) |
| `docs/` | CrossInk's documentation; it still applies, except where [CHANGELOG.md](CHANGELOG.md) lists a change |

## Credits and license

The hard parts were built by the [CrossPoint Reader](https://github.com/crosspoint-reader/crosspoint-reader) and
[CrossInk](https://github.com/uxjulia/CrossInk) authors. Released under the [MIT License](LICENSE); fonts and borrowed
code are listed in [licenses/](licenses/).
