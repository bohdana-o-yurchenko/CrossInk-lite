# Plan

Goal: CrossInk on my Xteink X3, with cleaner screens, buttons that suit me, faster sleep, and books prepared on my Mac.
The [README](README.md) says what changes and what stays. This file covers the order of work, the measurements, and the
open questions.

**Now:** faster sleep (step 2) works in the emulator. Next is step 1, on the real X3, and my list of screens and buttons
for step 3.

The first plan (2026-12-29) was to strip the firmware down to four screens. It was dropped on 2026-12-30 before anything
was removed. To read it: `git show da35d71c:PLAN.md`.

## Limits that shape everything

- **USB data is blocked on my X3.** Firmware, books, and settings arrive over Wi-Fi or on the SD card. The reader cannot
  send logs to the Mac over a cable either, so timing on the device means a phone video.
- **Wi-Fi, the web pages, and SD Card Firmware Update must keep working** in every build. They are the way in.
- **Emulator and device can differ.** The emulator is good for comparing before and after. The device decides.

## 1. Install without USB

- [ ] Back up the SD card.
- [ ] Check recovery mode: hold the side Up button while powering on. A firmware file picker should appear. Leave it
      without installing anything.
- [ ] Put the official v2.1.0 `.bin` on the card and keep it there, as the way back.
- [ ] Install a build from this repo, following the [README](README.md#install-it-on-the-x3).
- [ ] Reinstall the official version through recovery mode once, to prove the way back works.
- [ ] Decide what **Check for Updates** should do. Today it would install the official CrossInk over this version.

**Done when** I can go from my build to the official one and back without a cable.

## 2. Speed

### Falling asleep with my own picture (first)

Measured on 2026-12-30 in the emulator, in crop mode. Seconds from pressing power until the picture is on the screen
(before: until the reader is asleep, about 0.1 s later):

| Picture (BMP) | New picture, before | Seen before, before | Prepared or seen before, now |
| --- | --- | --- | --- |
| 528×792 (screen size), 1.25 MB | 8.1 | 4.8 | 1.8 |
| 1056×1584, 5 MB | 13.5 | 7.9 | 1.8 |
| 2000×3000, 18 MB | 31.3 | 18.7 | 1.8 |

From inside a book it is 1.9 s. A black-and-white picture takes 3.4 s, because it uses a slower screen refresh.

- [x] Stop reading the whole original picture on every sleep. It was only done to notice that the file had changed.
- [x] Save the finished screen image, so a picture seen before is loaded instead of decoded again.
- [x] Prepare the next picture right after the current one is on the screen. This keeps the reader awake for another 5 s
      (screen-size pictures) to 15 s (18 MB) per new picture, once. Holding power stops it and wakes the reader.
- [ ] Time it on the real X3.

Still slow, 7 s or more: the very first sleep after installing, and the next sleep after the preparation was interrupted.
Pictures of 528×792 keep that short.

### Indexing a new book (lower priority)

Opening a book for the first time takes 7 to 10 s in the emulator. Preparing a chapter takes about 2 s plus 0.05 s per
page, so long chapters are the slow ones, not long books.

- [ ] Try **Settings > System > Prepare Books While Charging**. It already exists and may be enough.
- [ ] Decide after step 5 whether the firmware itself still needs work here.

### Already done

In the emulator with Dracula, seconds until visible / finished:

| Change | Operation | Before | After |
| --- | --- | --- | --- |
| No splash screen | Boot to Home | 4.09 / 5.03 | 2.42 / 3.56 |
| | Boot with a book in progress | 4.40 / 6.52 | 2.72 / 4.85 |
| Statistics lookup | Open a book, first time | 7.26 / 7.26 | 7.17 / 7.17 |
| Lighter screen clean | Open a book, already prepared | 1.42 / 3.54 | 0.93 / 1.42 |

- [ ] Check on the real X3 that the lighter screen clean does not leave too much of the previous screen behind.

For the full baseline, run `.dev/scripts/bench.sh --report`.

## 3. Buttons and screens

Only the screens I choose. One screen at a time: buttons first, then the look.

- [ ] List the screens to change, with what bothers me about each.
- [ ] Write the button map for those screens: what each button does now, and what it should do.
- [ ] Change the buttons.
- [ ] Redesign the look. I approve emulator screenshots before the next screen starts.

The redesign changes only how a screen looks. It must not make the screen slower.

**Done when** I have used the changed screens on the X3 for a few days and want nothing back.

## 4. My font and reader settings

- [ ] Try fonts on the X3, uploaded on the web **Fonts** page. Pick one.
- [ ] Choose the size, margins, spacing, status bars, and the rest. [docs/settings-spec.md](docs/settings-spec.md) lists
      every setting.
- [ ] Record the chosen values in this repo.
- [ ] Check that the web **Settings** page can change every reader setting I care about, and add what is missing.
- [ ] When I say the outside editor is good enough, hide the reader settings on the device. Hide them, do not delete them.
- [ ] Decide what happens to settings saved for a single book. Once hidden, they could no longer be changed.

**Done when** every book looks the way I like, and I can change that without touching the reader's menus.

## 5. Prepare books on the Mac

After step 4, because prepared pages only fit the exact font and layout they were made for.

- [ ] A command-line tool: EPUB in, cleaned EPUB out.
  - very long chapters split
  - pictures resized to the screen (528×792) and made gray
  - embedded fonts and unused styles removed
- [ ] Clean the test books and measure the difference. If they open fast enough, stop here.
- [ ] If not, test ready-made pages: copy a finished book cache from one emulated card to another and check that the book
      opens without indexing.
- [ ] If that works, let the tool create those pages with the firmware's own layout code. They depend on the book's path on
      the card, the settings, and the firmware version, so the tool has to know all three.
- [ ] Send the result over Wi-Fi with the reader's existing web upload. The cache folder is hidden: the web pages can only
      write there while **Show Hidden Files** is on.
- [ ] Never overwrite reading progress or bookmarks. They are in the same folder as the prepared pages, so replace single
      files, never the folder.

**Done when** I can add a book from the Mac over Wi-Fi and it opens without a long wait.

## Open questions

| Question | Needed for | Status |
| --- | --- | --- |
| Which screens should look cleaner, and what is wrong with them now? | Step 3 | Open |
| Which buttons should change, on which screens? | Step 3 | Open |
| Which font and reader settings? | Step 4 | Open |
| Is the web settings page enough, or do I want a separate editor? | Step 4 | Try the web page first |
| Take updates from CrossInk? | When the next version comes out | Suggestion: yes. Small changes keep that possible |
| Smooth text, or page turns that finish 0.6 s sooner? | Any time | Compare on the real screen |

## Rules

- Change only what is on this list. CrossInk's other features keep working.
- One change per commit, so anything can be undone alone.
- No speed claim without a before and after number.
- Emulator first, then the real X3.
- New ideas go into this file, not straight into the firmware.
