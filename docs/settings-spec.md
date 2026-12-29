---
title: Settings Specification
nav_order: 17
---

# Settings Specification

Every key in `/.crosspoint/crossink-settings.json` and what it changes on the Xteink X3. It describes the code as of
v2.1.0, before the simplification in `PLAN.md` step 1.4.

For what a feature is for, with examples, see the [User Guide](./user-guide.md#36-settings). For the status bar JSON, see
[File Formats](./file-formats.md#settings-status-bar-visibility-and-text-size). This page adds what those do not have: the
stored values, the defaults, and the effect of each key on the page.

Sources: defaults in `src/CrossPointSettings.h`, allowed values in `src/SettingsList.cpp`, loading rules in
`CrossPointSettings::fromJson`, layout inputs in `CrossPointSettings::readerRenderSpec`.

## File rules

- One JSON object. Values are numbers unless noted; switches are `0` or `1`.
- A missing key uses its default, so a file with only the changed keys is valid.
- A number outside its range is moved to the nearest limit. An unknown choice falls back to the default.
- An unknown key is ignored. v2.1.0 also deletes it, because it rewrites the file (see [Known problems](#known-problems)).
- The file is read once, at boot.

## Effect on the page

| Effect | Meaning | Cost of a change |
| --- | --- | --- |
| **Layout** | Line or page breaks move. The value is stored in every prepared chapter, and a chapter prepared with another value is thrown away. | Every chapter of every book is prepared again when it is next opened |
| **Drawing** | Same breaks, different pixels | None; the next page drawn uses it |
| **Status bar** | Contents of the bar. It becomes **Layout** when the height of the bar changes, because the text area shrinks or grows. | As above |

The text area is the screen (528×792 in portrait) minus the bezel, the margins, and the status bars. A prepared cache made on
the laptop must use exactly the same **Layout** values as the reader.

## Text

| Key | Values (default) | What it does | Effect |
| --- | --- | --- | --- |
| `fontFamily` | `0` Lexend Deca, `1` Bitter (`0`) | Built-in font. Ignored while `sdFontFamilyName` is set and found. | Layout |
| `sdFontFamilyName` | text, up to 63 characters (absent) | Font from the SD card. If it is missing, the built-in font is used. | Layout |
| `fontSize` | `10`, `12`, `14`, `16` pt (`14`) | Text size. SD fonts use the sizes they include. Values below 8 are read as an old format. | Layout |
| `lineHeightPercent` | `70`–`200` (`100`) | Line height as a percentage of the font's own height | Layout |
| `wordSpacing` | `0`–`8` (`0`) | `0`–`4`: adds 0, 10, 20, 30, 40 px to each gap. `5`–`8`: shrinks the gap by 20, 40, 60, 80 %. EPUB only. | Layout |
| `characterSpacing` | `0`–`10` (`5`) | `5` is normal. Each step is half a pixel between letters. | Layout |
| `focusReadingEnabled` | `0`, `1` (`0`) | Makes the first part of each word bold | Layout |
| `guideReadingEnabled` | `0`, `1` (`0`) | Puts a dot between words | Layout |
| `textAntiAliasing` | `0`, `1` (`1`) | Smooths letter edges with gray. Costs a second screen pass on every page. | Drawing |
| `textDarkness` | `0` normal, `1` dark, `2` darker (`0`) | Darkens the gray edge pixels. No effect without `textAntiAliasing`. | Drawing |
| `ruledLines` | `0` off, `1` light, `2` medium, `3` dark (`0`) | Dotted line under each text row. On or off changes the row position; the shade does not. | Layout / Drawing |

## Page

| Key | Values (default) | What it does | Effect |
| --- | --- | --- | --- |
| `orientation` | `0` portrait, `1` landscape clockwise, `2` upside down, `3` landscape counterclockwise (`0`) | Turns the page. Swaps the width and height of the text area. | Layout |
| `screenMarginVertical` | `5`–`150` px (`5`) | Top and bottom margin. On a side with a status bar, the larger of the two is used, not the sum. | Layout |
| `screenMarginHorizontal` | `5`–`150` px (`5`) | Left and right margin | Layout |
| `paragraphAlignment` | `0` justify, `1` left, `2` center, `3` right, `4` as in the book (`4`) | Aligns body text. With `embeddedStyle` on, headings and deliberately placed blocks keep the book's alignment. | Layout |
| `hyphenationEnabled` | `0`, `1` (`0`) | Splits long words at the end of a line | Layout |
| `extraParagraphSpacing` | `0`, `1` (`0`) | Adds half a line between paragraphs and removes the book's first-line indent | Layout |
| `forceParagraphIndents` | `0`, `1` (`0`) | Indents paragraphs, even with `extraParagraphSpacing` on | Layout |
| `embeddedStyle` | `0`, `1` (`1`) | Uses the book's own CSS | Layout |
| `publisherPageNumbers` | `0`, `1` (`0`) | Shows printed page numbers in the left margin. Widens that margin to 15 px if `screenMarginHorizontal` is smaller. | Layout / Drawing |
| `imageRendering` | `0` show, `1` placeholder text, `2` hide (`0`) | Pictures in the book | Layout |
| `imageGrayscale` | `0` black and white, `1` gray (`1`) | Gray pictures need extra screen passes. Always black and white while `screenInverted` is on. | Drawing |

## Reader status bars

`readerStatusBars` is an object with `"version": 1`, a `top` and a `bottom` bar, and `xtcMode`. Without `"version": 1`, the
firmware ignores the object and builds the bars from the old `statusBar…` keys.

| Key in `top` and `bottom` | Values (default) | What it does | Effect |
| --- | --- | --- | --- |
| `slots` | 7 item numbers: 3 left, 1 center, 3 right (top: all `0`; bottom: `2,0,0,9,5,7,0`) | What the bar shows | Status bar. Layout when the bar goes from empty to not empty, or back. |
| `hidden` | `true`, `false` (`false`) | Hides the bar and gives its space to the text | Layout |
| `progressBar` | `0` book, `1` chapter, `2` none (`2`) | Progress line | Layout between none and a line; otherwise Status bar |
| `thickness` | `0` 2 px, `1` 4 px, `2` 6 px (`1`) | Height of the progress line | Layout if the line is shown |
| `percentageFormat` | `0` 10%, `1` 10.1%, `2` 10.12% (`0`) | Format of the book percentage | Status bar |
| `battery` | `0` icon and %, `1` icon, `2` % (`0`) | Battery style | Status bar |
| `centered` | `true`, `false` (`false`) | Puts all items in one centered row | Status bar |
| `separator` | `0` •, `1` –, `2` \|, `3` · (`0`) | Sign between centered items | Status bar |

Item numbers: `0` empty, `1` clock, `2` battery, `3` time left in book, `4` time left in chapter, `5` page in chapter, `6` stable
page number, `7` book percentage, `8` book title, `9` chapter title, `10` date, `11` chapter percentage, `12` words per minute
this session, `13` words per minute in this book.

| Key | Values (default) | What it does | Effect |
| --- | --- | --- | --- |
| `statusBarTextSize` | `0` small, `1` medium, `2` large (`0`) | Text size of both reader bars | Layout |
| `readerStatusBars.xtcMode` | `0` none, `1` bottom, `2` top, `3` both (`0`) | Bars in XTC books. Also saved as `xtcStatusBarMode`. | Status bar |
| `readerStatusBars.legacyXtcTopUsesBottom` | `true`, `false` (`false`) | Carries an old XTC choice over | Status bar |

## Whole screen

These also apply to Home, Library, and Stats.

| Key | Values (default) | What it does |
| --- | --- | --- |
| `screenInverted` | `0`, `1` (`0`) | Dark mode: white on black. Turns off gray pictures. |
| `darkModeScheduleEnabled`, `darkModeOnSlot`, `darkModeOffSlot` | `0`, `1` (`0`); half hours since midnight, `0`–`47` (`44` = 22:00, `14` = 07:00) | Switches dark mode at set times. Writes to the settings file. |
| `refreshFrequency` | `0` every page, `1` 5, `2` 10, `3` 15, `4` 30 pages (`3`) | Pages between two thorough screen cleans. More often means less ghosting and more flashing. |
| `fadingFix` | `0`, `1` (`0`) | Workaround for white X4 screens that fade in sunlight |
| `uiTheme` | `0` Classic, `1` Lyra, `2` Lyra Extended, `3` RoundedRaff, `4` Lyra Carousel, `5` Minimal, `6` Dashboard (`1`) | Look of Home and menus |
| `uiScale` | `0` small, `1` large (`0`) | Text and row size in menus |
| `displayStatusBar` | 3 item numbers from `0`, `1`, `2`, `10` (`0,0,2`) | Left, center, and right of the bar above menus |
| `displayBatteryStyle` | as `battery` above (`0`) | Battery in that bar |
| `displayStatusBarTextSize` | `0`–`2` (`0`) | Text size of that bar |
| `swapLibraryFileBrowser` | `0`, `1` (`0`) | Swaps Library and Browse Files in Minimal and Dashboard |
| `language` | code (`"EN"`) | Menu language |
| `clockFormat` | `0` 24 h, `1` 12 h (`0`) | Clock |
| `clockUtcOffsetQ` | `0`–`104` (`48`) | Time zone in quarter hours; `48` is UTC, `56` is UTC+2 |
| `dateFormat` | `0` Jan 01, 2026; `1` 01 Jan 2026; `2` M/D/Y; `3` D/M/Y; `4` Y/M/D; `5` M/D; `6` D/M; `7` Jan 01; `8` 01 Jan (`0`) | Date |
| `dateSeparator` | `0` period, `1` hyphen, `2` slash (`2`) | Sign in the numeric dates |

## Sleep, wake, and boot

| Key | Values (default) | What it does |
| --- | --- | --- |
| `sleepScreen` | `0` dark logo, `1` light logo, `2` own picture, `3` cover, `4` blank, `5` cover or own picture, `6` picture over the page, `7` stats, `8` Minimal, `9` keep the page (Quick Resume), `10` Minimal with stats, `11` Dashboard, `12` picture over the cover (`0`) | Screen during sleep |
| `quickResumeSleepScreen` | `0`, `1` (`0`) | Keeps the page when the reader falls asleep by itself, whatever `sleepScreen` says |
| `sleepScreenCoverMode` | `0` fit, `1` crop (`0`) | Cover size |
| `sleepScreenCoverFilter` | `0` gray, `1` black and white, `2` inverted (`0`) | Cover colors |
| `sleepTimeoutMinutes` | `1`–`30`, `31` never (`10`) | Idle time before sleep |
| `customBootscreenEnabled` | `0`, `1` (`1`) | Shows an own boot picture, if there is one |

## Buttons

Behavior only; nothing here changes the page, except actions that change a setting (marked below).

| Key | Default | What it does |
| --- | --- | --- |
| `shortPwrBtn`, `longPwrBtn` | `0` nothing, `1` sleep/wake | Short press and 0.4 s press of Power. `shortPwrBtn` of `1` or `35` also makes a short press wake the reader. |
| `sideButtonUpShort`, `sideButtonUpLong` | `31` previous page, `64` previous chapter | Upper side button in a book |
| `sideButtonDownShort`, `sideButtonDownLong` | `2` next page, `65` next chapter | Lower side button in a book |
| `frontButtonLeftLong`, `frontButtonRightLong` | `0`, `0` | Holding the front page buttons. While `0`, those buttons turn the page on press; otherwise on release. The same is true of the side buttons. |
| `longPressBackAction`, `longPressMenuAction` | `16` file browser, `0` nothing | Holding Back and Confirm in a book. Own number list: `LONG_PRESS_MENU_ACTION`. |
| `powerChordAction`, `sideButtonChordAction` | `4`, `4` (off) | Power + Up, and Up + Down. Own number list: `POWER_CHORD_ACTION`. |
| `pwrBtnFootnoteBack` | `1` | Short Power press returns from a footnote, if a button opens footnotes |
| `quickActionSlots`, `quickActionsTrigger` | `[0,0,0,0,0]`, `0` | Pop-up menu with up to 5 actions, and the button that opens it |
| `frontButtonBack`, `frontButtonConfirm`, `frontButtonLeft`, `frontButtonRight` | `0`, `1`, `2`, `3` | Which physical button does what |
| `readerFrontButtonsEnabled`, `readerFrontButtonBack`, `readerFrontButtonConfirm`, `readerFrontButtonLeft`, `readerFrontButtonRight` | `0`, then `0`–`3` | A different order inside books |
| `frontButtonOrientationAware` | `0` | Front buttons follow the rotation: `0` no, `1` page buttons, `2` all |
| `sideButtonOrientationAware` | `0` | Side buttons follow the rotation |
| `menuNavigation` | `0` | `0`: Left/Right change tabs in menus. `1`: they move through the list. |
| `tiltPageTurn`, `tiltPageTurnDirection`, `tiltSensitivity`, `tiltNextPageOnly` | `0`, `0`, `1`, `0` | Turns pages by tilting the reader |

Action numbers for Power and side buttons (`SHORT_PWRBTN` and `SIDE_BUTTON_ACTION` in `src/CrossPointSettings.h`): `0` nothing,
`1` sleep/wake, `2` next page, `3` clean the screen, `7` bookmark, `8` sync, `9` mark finished, `10` stats, `11` screenshot,
`12` auto page turn, `13` file transfer, `16` footnotes, `17` file browser, `18`–`20` network, `21` clipping, `22` dictionary,
`27` quick actions, `30` lock, `31` previous page, `32` nearby sync, `33` library, `34` sleep only, `35` wake only, `36` Home/book,
`37` Home, `38` chapter list. Side and front page buttons only: `64` previous chapter, `65` next chapter.

**Actions that change a setting:** `4` font, `5` guide dots, `6` focus reading, `14` tilt, `15` dark mode, `39` rotate 180°, `66`
larger text, `67` smaller text, `68`–`70` rotate.

## Library and files

| Key | Values (default) | What it does |
| --- | --- | --- |
| `librarySortMethod` | `0` date added, `1` title, `2` author's last name, `3` author's first name, `4` recently read, `5` series, `6` genre (`4`) | Order. Written when the order is changed in the Library. |
| `librarySortDescending` | `0`, `1` (`1`) | Reverses the order |
| `libraryUseMetadata` | `0`, `1` (`1`) | Title and author from the book instead of the file name |
| `libraryListExpanded` | `0`, `1` (`1`) | Rows with more details |
| `recentBooksView` | `0` list, `1` covers (`0`) | Recently opened books |
| `libraryShowSeries`, `libraryShowGenre` | `0`, `1` (`1`) | Details in the rows |
| `libraryShowEpub`, `libraryShowXtc`, `libraryShowTxt`, `libraryShowMarkdown` | `0`, `1` (`1`) | File types to list |
| `libraryHideFinishedBooks` | `0`, `1` (`0`) | Hides finished books |
| `showHiddenFiles`, `hideFileExtension` | `0`, `1` (`0`) | File browser |
| `fileBrowserDisplay` | `0` one line, `1` two lines (`0`) | File browser rows |
| `removeReadBooksFromRecents`, `moveFinishedToReadFolder` | `0`, `1` (`0`) | What happens to a finished book. The second one moves the file to `/Read`. |

## Statistics and preparation

| Key | Values (default) | What it does |
| --- | --- | --- |
| `trackReadingStats` | `0`, `1` (`1`) | Records reading time |
| `readingIdleTimeThresholdUnits` | `3`–`60`, in 10 s (`30` = 5 min) | A longer pause on a page does not count as reading |
| `autoBackupStats` | `0`, `1` (`1`) | Dated backup of the totals before sleep |
| `indexingMethod` | `0` a few pages at a time, `1` whole chapter first (`1` on the X3) | How an unprepared chapter is prepared. Same pages in the end. |
| `batteryLogging` | `0`, `1` (`0`) | Writes battery readings to the card |

## Only for removed or planned-to-be-removed features

| Keys | Feature |
| --- | --- |
| `dictionaryFont`, `dictionaryFontSize` | Dictionary |
| `sdFontSizeRange` | Sizes to download in the font download |
| `filenameFallbackFont` | Extra font for menu text; needs scalable fonts, which the X3 does not have |
| `keyboardLayouts`, `deviceName` | Text entry, sync |
| `wifiTransmitPower`, `opdsDownloadFolder`, `nearbyReceiveFolder` | Wi-Fi |
| `pluginsEnabled`, `pluginHubPromptHidden` | Plugins |

## No effect on the X3

- **Touch:** `disableReaderTouchscreen`, `disablePageTurnGestures`, `pageTurnGesture`, `previousPageGesture`,
  `tapToHideStatusBar`, `pinchFontResizeEnabled`, `twoFingerRotationEnabled`, `twoFingerSwipeUp`, `twoFingerSwipeDown`,
  `twoFingerSwipeLeft`, `twoFingerSwipeRight`; other builds also have `wordHoldAction` and `leftEdgeUp`, `leftEdgeDown`,
  `rightEdgeUp`, `rightEdgeDown`
- **Home key:** `homeButtonInReaderEnabled`, `homeButtonTapAction`, `homeButtonDoubleTapAction`, `homeButtonLongPressAction`
- **Light:** `frontlightBrightness`, `frontlightWarmth`, `frontlightOn`, `frontlightRestoreOnWake`,
  `frontlightScheduleEnabled`, `frontlightScheduleStart`, `frontlightScheduleEnd`
- **Other builds only:** `publisherFonts`, `twoToneTextAA`, `slideSwitchAction`
- **Old formats:** `hideClock`, `statusBarChapterPageCount`, `stablePageNumbers`, `statusBarBookProgressPercentage`,
  `statusBarBookPercentageFormat`, `statusBarProgressBar`, `statusBarProgressBarThickness`, `statusBarTitle`,
  `statusBarTimeLeft`, `statusBarBattery`. Read only when `readerStatusBars` or `displayStatusBar` is missing.

## Not settings, but stored in the same file

The firmware writes these itself: `clockHasBeenSynced`, `clockDateHasBeenSynced`, `darkModeAppliedBoundary`,
`languageCacheGeneration`, `tiltPageTurnDirectionSchema`.

## Settings outside this file

| Where | What |
| --- | --- |
| `epub_<hash>/reader_settings.bin` | Per book: every key under **Text** and **Page**, `indexingMethod`, the auto page turn interval, the render mode, Safe Mode, the dictionary font, and the word-hold action. Overrides the global value. [Format](./file-formats.md#reader_settingsbin) |
| `<book cache>/dictionary.bin` | Per book: dictionary |
| `<book cache>/reading_stats_off` | Per book: no statistics |
| `/.crosspoint/dictionary.bin` | Global dictionary |
| `/.crosspoint/state.json` | Chosen sleep and boot pictures, folder to prepare while charging; the rest is state |
| `/.crosspoint/wifi.json`, `opds.json`, `koreader.json` | Accounts |
| Screen calibration (`lib/ScreenCalibration`) | Usable area behind the bezel. Changes the text area, so it is **Layout**. |

**Render mode** is not a preference. If a chapter does not fit into memory, the firmware tries Balanced, then Light, then Safe
Mode, and saves the one that worked. See [EPUB Render Modes](./epub-render-modes.md).

## Known problems

- **The file is rewritten on every boot.** An empty `deviceName`, which is the default, counts as too short, and that
  requests a save (`src/CrossPointSettings.cpp:624`). Checked in the X3 emulator: with a name of two letters or more and
  `homeButtonDoubleTapAction` set to `23`, the file stays untouched.
- **`homeButtonDoubleTapAction` defaults to `24`** (toggle the light), which is not allowed on a reader without a light. The
  first load changes it to `23` and saves.
