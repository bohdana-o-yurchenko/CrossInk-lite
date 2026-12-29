# How to run the speed test

The script builds the firmware, opens each test book in the X3 emulator, presses the buttons, and times every action.
No window opens, and your own emulated SD cards are not touched.

## Run it

From the project folder:

```sh
.dev/scripts/bench.sh --label my-change
```

It takes about a minute, plus the build. Always give a label that says what you are testing. Without one, the results are
saved as `baseline` and `--report` shows them instead of the original baseline.

| I want to | Command |
| --- | --- |
| Get numbers worth keeping (about 2 minutes) | `.dev/scripts/bench.sh --runs 3 --label my-change` |
| Test one book only | `.dev/scripts/bench.sh --label my-change dracula` |
| Skip the build, if the code has not changed | `.dev/scripts/bench.sh --no-build --label my-change` |
| Test other settings | `.dev/scripts/bench.sh --no-build --label my-change --settings FILE.json` |
| Test two builds at once | Copy the first `.pio/build-bench/default` and add `--no-build --firmware COPY --jobs 4` |
| Measure only sleep, wake, boot, and reopening | `.dev/scripts/bench.sh --label my-change --parts power` |
| See the latest results for a label again | `.dev/scripts/bench.sh --report --label my-change` |
| See the original numbers | `.dev/scripts/bench.sh --report` |

A book is named by its file in `.dev/books/`, without `.epub`. By default the script tests `dracula`,
`count-of-monte-cristo`, and `count-of-monte-cristo-images`.

## Check whether a change made it faster

1. Make the change.
2. Run `.dev/scripts/bench.sh --runs 3 --label my-change`.
3. Compare it with `.dev/scripts/bench.sh --report`.

Repeats differ by up to 0.06 s, so ignore smaller differences.

## Check that the settings file is never written

`.dev/scripts/settings_check.sh` puts a marked settings file on a card, then boots, reads, opens the Library, sleeps, and
wakes, and compares the file after each step. It takes under a minute; `--no-build` skips the build.

## Read the results

`4.49 / 6.57 [3]` means: readable after 4.49 s, screen finished after 6.57 s, median of 3 measurements.

- `.dev/bench/results.csv`: every measurement ever made, one per row. New runs are added at the end.
- `.dev/bench/shots/LABEL/`: what the screen showed at each step of the last run with that label.
- `.dev/bench/logs/LABEL/`: the firmware logs of that run.

## If something goes wrong

- **A `*` or a word like `wrong_screen` instead of a time:** a step did not reach the expected screen. Look at its picture
  in `.dev/bench/shots/LABEL/`. After a change to menus or buttons, update the key presses in `.dev/scripts/bench.py`.
- **The emulator or a tool is missing:** run `.dev/scripts/setup.sh`.
- **The build fails:** the script prints the end of the log; all of it is in `.dev/bench/build.log`.
