# Plan

Goal: a reader for one Xteink X3 with four screens (Home, Library, Reader, Stats) that feels fast. The [README](README.md)
describes the end result. This file covers the order of work, what has been measured, and what still needs a decision.

**Now:** phase 0 is done. The speed changes of 1.3 are built and measured in the emulator. Next: judge them on the real X3
(1.2 and the open items in 1.3), then start the strip-down with step 2 of the settings.

## What the first measurements say

Measured on 2026-12-29 with `.dev/scripts/bench.sh`: unmodified v2.1.0 plus debug logging, in the X3 emulator, median of
3 runs. Every single measurement is in [.dev/bench/results.csv](.dev/bench/results.csv). Real screen and SD card timing
can differ, so the device still has to confirm these.

Each cell is seconds until **visible / finished**, counted from the moment the button goes down (boot: from power-on).
"Visible" is when the new screen can be read. "Finished" is when the display stops working on it.

| Operation | Dracula | Monte Cristo | Monte Cristo, 450 pictures | Where most of it goes |
| --- | --- | --- | --- | --- |
| Boot to Home, no book yet | 4.1 / 5.0 | 4.1 / 5.0 | 4.1 / 5.0 | Splash screen (1.8 s), then a full-screen clean |
| Boot with a book in progress | 4.4 / 6.5 | 4.4 / 6.5 | 6.6 / 8.7 | The same; it opens the page, not Home |
| Sleep from a book | 2.0 / 3.4 | 2.0 / 3.4 | 2.0 / 3.4 | "Entering sleep" popup, then the sleep picture |
| Wake up to the page | 2.1 / 4.3 | 2.1 / 4.3 | 3.0 / 5.1 | 0.4 s power-button check, then a full-screen clean |
| Open a book, first time | 7.3 / 7.3 | 7.7 / 7.7 | 9.9 / 9.9 | Reading the book's structure (1.0 / 2.4 / 3.6 s), drawing the cover |
| Open a book, already prepared | 1.4 / 3.5 | 1.4 / 3.5 | 2.0 / 4.2 | Full-screen clean |
| Close a book, first time | 0.8 / 3.5 | 0.7 / 2.8 | 0.8 / 3.6 | Making the small cover for Home |
| Close a book | 0.8 / 0.8 | 0.8 / 0.8 | 0.8 / 0.8 | Screen refresh |
| Next page | 0.7 / 1.1 | 0.7 / 1.2 | 0.7 / 1.2 | Screen refresh, then a second pass that smooths the text |
| Next page with a new picture | | | 3.4 / 3.4 | Decoding the picture (0.7 to 0.9 s), extra screen passes |
| Next page with a picture seen before | | | 1.3 / 2.0 | Extra screen passes |
| Next page after a picture | | | 0.9 / 2.3 | Extra screen passes |
| Next chapter, already prepared | 0.7 / 1.1 | 0.7 / 1.2 | 0.7 / 1.2 | Same as next page |
| Jump to an unprepared chapter | 4.5 / 6.6 | 3.0 / 5.1 | 3.1 / 5.2 | Preparing the whole chapter (48 / 18 / 18 pages) |
| Page back into an unprepared chapter | 4.5 / 6.5 | 3.8 / 5.9 | 4.0 / 6.0 | The same (53 / 41 / 43 pages) |
| Jump to 70% | 4.5 / 6.7 | 5.7 / 7.8 | 6.1 / 8.2 | The same (50 / 72 / 75 pages) |
| Contents list | 0.7 / 0.7 | 0.8 / 0.8 | 0.8 / 0.8 | Screen refresh |
| Library, one book | 0.6 / 0.6 | 0.6 / 0.6 | 0.6 / 0.6 | Screen refresh |
| Stats | 0.7 / 0.7 | 0.7 / 0.7 | 0.7 / 0.7 | Screen refresh |

**Chapter length matters, not book length.** Preparing a chapter takes about 0.05 s per page on top of a fixed 2 s, in all
three books. Both Monte Cristos open, and neither froze nor ran out of memory in these tests. Many files do cost
something: the picture book takes 0.6 to 2.2 s longer to open, wake and boot.

**The screen is the slow part, not the settings.** After waking, the first page takes four screen passes plus a fixed
pause before the text is clean, and a fifth to smooth it. That is over 3 of the 4.3 seconds.

### What this means for the original assumptions

| Assumption | Verdict |
| --- | --- |
| Removing the settings screens makes boot faster | **No.** They are only loaded when opened, and firmware size does not slow the boot, because the image check is skipped (`sdkconfig.default:691`). Still worth doing: it looks cleaner and leaves less code to change. |
| Removing per-book settings makes everything faster | **Not directly.** It saves one small file lookup, about 2 ms per book opened. The real gain comes later: if every book uses the same layout, the laptop can prepare the pages in advance. |
| Building the settings into the firmware makes it faster | **Barely.** Reading the file takes at most 40 ms per boot. But the firmware also *rewrites* it on every boot, which takes about 115 ms. That is a bug to fix, not a reason to drop the file. |
| Preparing books on the laptop makes it faster | **Yes, for first opens and jumps** into chapters that are not prepared yet. It does not help page turns or reopening a book. |

### Where the time can be won

| Change | Expected gain | Cost |
| --- | --- | --- |
| Keep the page on screen during sleep (existing Quick Resume option) | Measured: sleep 3.4 → 1.2 s, wake 4.4 → 2.4 s | No sleep picture; possibly more ghosting |
| No splash screen | about 1.8 s per cold boot | None |
| Wake on a short press (existing option) | about 0.4 s per wake | Can wake in a bag |
| Lighter screen clean when opening a book | up to 1.5 s until finished | Possibly more ghosting |
| No text-smoothing pass | about 0.5 s per page turn until finished | Rougher letter edges |
| Load and save reading statistics faster (they stay) | part of 0.25 s per close and about 0.15 s per open | None |
| No loading popup for prepared books | about 0.4 s per open | None. It only appears after 300 ms, so faster statistics may be enough |
| Fix the settings rewrite | about 0.1 s per boot and wake | None |
| Turn the page on press, not release | however long the button is held, about 0.1 s | No long-press actions on those buttons |

Only the first row was measured as a change. The others are read from the timeline and must be confirmed one by one.

## Phase 0: development environment (done)

Repo cloned, emulator running, unmodified firmware built and started, code map written in [AGENTS.md](AGENTS.md).

## Phase 1: proof of concept

Question to answer: can this firmware feel fast on the X3, and what does it take?

### 1.1 Choose the test books

- [x] An average book: Dracula. All three stay in `.dev/books/`, which Git ignores.
- [x] A long book: The Count of Monte Cristo (124 files, 3 MB of text).
- [x] A stress case: the same book with 450 pictures (85 MB).
- [ ] A page with a footnote. None of the measurements covers footnotes or bookmarks yet.

### 1.2 Record the baseline

- [x] Write `.dev/scripts/bench.sh`: runs every operation in the table above in the emulator, on copies of the SD card, and
      appends each measurement to `.dev/bench/results.csv`. Repeats differ by less than 0.1 s, so one run is enough for a
      quick check and three for a baseline.
- [x] Add the missing operations: jump to an unprepared chapter, and jump to a position by percent.
- [ ] Back up the SD card, then check on the real X3 that recovery works (hold Up while powering on) *before*
      depending on it.
- [ ] Look up which display controller my X3 has. There are two variants with different timing, and the emulator
      assumes the older one (UC8253). The boot log names it on the `EPD controller` line.
- [ ] Time the same operations on the real X3, unmodified. Use the USB log for page turns and opening books, and
      slow-motion phone video for boot, sleep, and wake.
- [ ] Add the device numbers to `.dev/bench/results.csv` with `source` set to `device`. If emulator and device disagree, the device wins.

**Done when** one command gives repeatable numbers and I know how far the emulator is from the real device.

### 1.3 Make it fast

One change at a time, measured before and after, in its own commit. Changes that affect how the screen looks are judged
on the real device, because the emulator cannot show whether ghosting is acceptable.

- [x] Measure the two existing options: Quick Resume and short-press wake. Both work. **Decided for now:** keep the sleep
      picture and the long press to wake.
- [x] Fix the settings rewrite on every boot. `.dev/scripts/settings_check.sh` proves it.
- [x] Remove the splash screen, and custom boot pictures with it.
- [x] Look for old statistics files once instead of eight times. The loading popup is still there for the picture book,
      which takes longer than 300 ms to open for other reasons.
- [x] Lighter screen clean when opening a book. **Check ghosting on the real X3.** Waking without Quick Resume still does the
      full clean, because the sleep picture has to be removed.
- [x] Measure reading without text smoothing. The choice needs the real screen.
- [x] Turn pages on button press: tried for the side buttons and **reverted**. Holding a side button skips a chapter, so a
      short press has to wait for the release. The front buttons have no long press and already turn on press.

Measured in the emulator with Dracula, median of 3, seconds until visible / finished:

| Change | Operation | Before | After |
| --- | --- | --- | --- |
| No splash screen | Boot to Home | 4.09 / 5.03 | 2.42 / 3.56 |
| | Boot with a book in progress | 4.40 / 6.52 | 2.72 / 4.85 |
| Statistics lookup | Open a book, first time | 7.26 / 7.26 | 7.17 / 7.17 |
| Lighter clean | Open a book, already prepared | 1.42 / 3.54 | 0.93 / 1.42 |
| Quick Resume (`sleepScreen` 9) | Sleep | 2.02 / 3.40 | 0.93 / 1.24 |
| | Wake up to the page | 2.07 / 4.21 | 1.68 / 2.18 |
| Quick Resume and short-press wake (`shortPwrBtn` 1) | Wake up to the page | 2.07 / 4.21 | 1.30 / 1.79 |
| No text smoothing (`textAntiAliasing` 0) | Next page | 0.66 / 1.15 | 0.58 / 0.58 |

Proposed targets, to be corrected once the real baseline exists:

| Operation | Visible now (emulator) | Target |
| --- | --- | --- |
| Cold boot to Home | 4.1 s | 2.0 s |
| Sleep, until fully asleep | 3.4 s | open: 1.2 s needs Quick Resume |
| Wake up to the page | 2.1 s | open: 1.5 s needs Quick Resume and short-press wake |
| Open a prepared book | 1.4 s | 1.0 s |
| Close a book | 0.8 s | 0.8 s |
| Next page or chapter | 0.7 s | 0.6 s |

A single fast screen refresh takes 0.4 to 0.5 s, so a page turn cannot get much below that.

### 1.4 Strip it down

Each step is a separate commit that builds, passes the tests, and still opens the test book. Rerun the benchmark after
each one.

- [ ] Settings become read-only, in the five steps [below](#settings-read-only).
- [ ] Wi-Fi and everything that needs it: file transfer, OPDS, Calibre, KOReader sync, Nearby, online updates, plugins.
- [ ] Dictionary, clippings, auto page turn, focus reading, and other reader extras.
- [ ] TXT, Markdown, and XTC books.
- [ ] Extra themes, fonts, sizes, and languages.
- [ ] Code for other devices.
- [ ] `SCOPE.md` and the inherited `docs/`: they still describe CrossInk's goals. Coding agents read `SCOPE.md` to
      decide what belongs, so update it before the first removal.

**Keep:** the recovery screen that installs firmware from the SD card. It lives in the settings folder
(`SdFirmwareUpdateActivity`), so it is easy to delete by accident, and it is the way back if a build does not start.

**Done when** only Home, Library, Reader, Stats, and recovery are left.

#### Settings: read-only

The rule: at boot the reader loads `/.crosspoint/crossink-settings.json`. Those values apply to every book. Nothing else is
read, and nothing on the reader ever writes them. Settings are changed by editing the file on the card, until the desktop
app exists. All keys, defaults, and effects are in [docs/settings-spec.md](docs/settings-spec.md).

Each step is one commit. The order matters: the screens go before the code they call.

- [x] **1. Stop the rewrite on every boot.** Cause: the empty default `deviceName` counts as too short and requests a save
      (`src/CrossPointSettings.cpp:624`). Accept an empty name, and give `homeButtonDoubleTapAction` a default that is valid
      without a light. This is the same item as in 1.3.
- [ ] **2. Remove settings from inside a book.**
  - Reader menu: drop the Font, Layout, and Settings tabs. Keep More (contents, go to %, footnotes) and Bookmarks. Move
    "mark finished" to More. Deleting a book's cache or statistics stays in the Library's book menu.
  - Delete `ControlsOptionsActivity`, and the matching options in the TXT and XTC readers.
  - Remove the button actions that change a setting: font, text size, guide dots, focus reading, tilt, dark mode, rotate.
    A file that still names one of them gets "nothing".
- [ ] **3. Remove per-book settings.** In `EpubReaderActivity`: the snapshot, override mask, suspend, restore, and
      "set as default" code, plus reading and writing `reader_settings.bin`. Also the per-book dictionary and "no statistics"
      files, "Reset Book Reader Settings" and "EPUB Render Mode" in the book menu, and the copies in `BookCacheUtils`,
      `SupportInfoExport`, and the sleep-screen and charging code. Old files on the card are ignored, not deleted.
  - The render mode moves out of `SETTINGS` into the reader, see the decision below.
- [ ] **4. Delete the settings screens.** First move `SettingInfo` out of `SettingsActivity.h`: loading the file uses it. Then
      delete `SettingsActivity`, its sub-screens, `LibrarySettingsActivity`, "show hidden files" and "set as sleep picture" in
      the file browser, the web settings page and its API, and Settings in every Home theme.
  - Lost with it: clear the whole cache, back up or reset statistics, About, screen calibration, setting the clock, and
    managing Wi-Fi, fonts, and languages. Existing calibration and Wi-Fi data keep working.
  - Firmware installation from the card then exists only as recovery (hold Up while powering on). **Check that on the real
    X3 before this step.**
  - Flashing over the USB cable does not use the settings screens, so it stays available, unless my X3 is one of the readers
    sold with USB data turned off (see [installation](docs/installation.md#usb-locked-devices)). **Check that too:** flash
    once over the cable before this step.
- [ ] **5. Make writing impossible.** Delete `saveToFile` and `toJson` from `CrossPointSettings` and give the rest of the code
      read-only access, so a forgotten writer does not compile. Delete the import of old formats and the keys that have no
      effect on the X3.
  - Values the firmware writes itself: take "clock is set" from the clock chip, keep the Library order only until the
    Library closes, and drop the dark mode schedule.

**Check after each step:** build, `emu.sh snap` of Home, Library, a page, and the reader menu, the tests in `test/`, and the
benchmark. `ReaderDrawerModelTest` and `scripts/test_reader_*.py` cover code that goes away and change with it. The
upstream simulator tests cannot run on this MacBook.

**Done when** a settings file with an extra marker key is byte-for-byte the same after booting, reading, changing the
Library order, and sleeping; and a book with an old `reader_settings.bin` looks like every other book.

### 1.5 Measure again and decide

- [ ] Fill in the final numbers, emulator and device, next to the baseline.
- [ ] Decide between a settings file and built-in settings. Proposed rule: keep the file unless building the values in
      saves more than 100 ms per wake on the real device.
- [ ] Use it as my only reader for a week and note what still feels slow.

### 1.6 Define the target book format

Proposal: do not invent a format. The reader already saves prepared pages in a cache folder next to its other data. The
laptop can create a cleaned EPUB **and** that same cache, so the reader never has to prepare anything.

- [ ] Test the idea by hand: copy a complete cache from one emulated card to a fresh one and check that the book opens
      without indexing.
- [ ] Write down the rules for a cleaned EPUB:
  - chapters split at a sensible size, with a complete table of contents
  - pictures resized to the X3 screen (528×792) and converted to grayscale
  - footnotes as plain links that the reader recognizes
  - only the CSS the reader supports, no embedded fonts
- [ ] Clean the test book by hand to these rules and measure the difference.

**Done when** the measurements show whether cleaned EPUBs are enough or the prepared cache is needed too.

## Phase 2: desktop app

Everything the reader no longer does. Build in this order, because each part is useful without the next.

### 2.1 Book converter

- [ ] A command-line tool first: EPUB in, cleaned EPUB out, following the rules from 1.6.
- [ ] If 1.6 shows it is needed, add the prepared cache. Reuse the firmware's own layout code, compiled for the Mac,
      so page breaks match exactly. Parts of it already compile on a computer for the tests in `test/`.
- [ ] The cache depends on the book's path, the layout settings, and the cache version in the firmware. The tool has to
      know all three and rebuild when one changes.

### 2.2 Safe sync

- [ ] Send books, settings, and prepared caches to the reader.
- [ ] Safety rules: write to a temporary name, verify, then rename. Never delete or overwrite reading progress or
      bookmarks. Show what will change before changing it. Back up progress and bookmarks first.
- [ ] Progress is stored in the same folder as the prepared cache, so replace individual files, never the folder.

### 2.3 Library

- [ ] Show the books on the laptop and on the reader, and what differs.
- [ ] Add, remove, and correct title, author, and cover.

### 2.4 Settings with preview

- [ ] Edit the global settings and see a real page before sending them. The preview uses the same layout code as 2.1.
- [ ] Changing the font or margins means preparing every book again. The app says so and does it.

**Done when** I can add a book and change the font without touching anything but the app.

## Phase 3: reader interface

- [ ] **Home:** current book with progress, and the way to the Library. Nothing else.
- [ ] **Library:** one simple list, fast with my real number of books.
- [ ] **Reader:** design the button map first. It has to cover next, previous, table of contents, footnote, bookmark,
      and back to Home, ideally without long presses.
- [ ] **Stats:** one screen with the numbers I care about. Drop the rest: syncing, other devices, editing dates.
- [ ] **Footnotes:** open and return in as few presses as possible.
- [ ] **Bookmarks:** create with one action; list them next to the table of contents.
- [ ] Measure again. Nothing here may be slower than at the end of phase 1.

## Open decisions

| Decision | Needed by | Suggestion |
| --- | --- | --- |
| During sleep: keep the page, or show a picture? | Decided for now | Keep the picture. Revisit if sleep and wake still feel slow |
| Wake on a short or a long press? | Decided for now | Long press |
| Smooth text, or faster page turns? | Deferred | Compare on the real screen. Smoothing stays on until then |
| Which numbers belong on the Stats screen? | 1.4 | Start with this book and all books: time read, pages, days |
| Which font and size? | 1.4 | Choose one and remove the rest |
| How do books reach the reader without Wi-Fi? | 1.4 | USB cable: the firmware already has a USB file transfer that works without Wi-Fi. Measure its speed first; the fallback is moving the SD card to the laptop |
| Where to remember that a heavy book needs a simpler layout? Today this is in the per-book settings file. | 1.4 | Nowhere new: before preparing a chapter, look for one already prepared in a simpler mode and use that mode. Without this, a heavy chapter would fail again on every open |
| Keep taking CrossInk updates? | 1.4 | No merges after the strip-down; copy over single fixes when needed |
| What is the desktop app built with? | 2.1 | Decide after the command-line converter works |

## Rules

- No speed claim without a before and after number.
- One change per commit, so anything can be undone alone.
- Emulator first, then the real X3. Only flash when recovery is known to work.
- New ideas go into this file, not straight into the firmware.
