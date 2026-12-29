"""Benchmark the reader in the emulator. Started by bench.sh; see there for usage."""
import argparse, csv, datetime, io, os, re, shutil, statistics, subprocess, sys
from concurrent.futures import FIRST_COMPLETED, ProcessPoolExecutor, wait

from PIL import Image

from x3emu import Crash, Emulator

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BENCH = os.path.join(DEV, "bench")
WORK = os.path.join(BENCH, "work")      # these three get a folder per label, so two runs can share the Mac
LOGS = os.path.join(BENCH, "logs")
SHOTS = os.path.join(BENCH, "shots")
CSV = os.path.join(BENCH, "results.csv")
FIELDS = ["date", "commit", "label", "source", "book", "run", "part", "step", "operation", "visible_ms", "finished_ms",
          "idle_ms", "refreshes", "status", "min_free_heap", "detail"]
PAGE_TURNS = 5       # text pages measured per run
PICTURE_PAGES = 3    # new picture pages measured per run
# Key presses from the top of the contents list to a full-length chapter near the middle, with another before it.
JUMPS = {"count-of-monte-cristo": ["right:700"] * 3 + ["right"] * 2,
         "count-of-monte-cristo-images": ["right:700"] * 3 + ["right"] * 2}
# The same for a place where several picture pages follow each other. Only these books get the pictures part.
PICTURE_JUMPS = {"count-of-monte-cristo-images": ["right:700"] * 3}
POWER_HOLD = 600     # the reader wants at least 400 ms to sleep or wake

READER = r"Entering activity: EpubReader$"
PICTURE = r"\[JPG\] Decoded|\[PNG\] Decoded"


def use_label(label):
    global WORK, LOGS, SHOTS
    WORK, LOGS, SHOTS = (os.path.join(BENCH, kind, label) for kind in ("work", "logs", "shots"))


def picture(ppm):
    return Image.open(io.BytesIO(ppm)).convert("L")


def looks_like(ppm, final):
    """Same content? Compares 8x8 block averages, so text smoothing and dithering do not count as a difference."""
    def blocks(data):
        image = picture(data)
        w, h = image.width // 8, image.height // 8
        return list(image.crop((0, 0, w * 8, h * 8)).resize((w, h), Image.Resampling.BOX).tobytes())
    a, b = blocks(ppm), blocks(final)
    background = statistics.median(b)
    drawn = sum(abs(y - background) > 24 for y in b)
    return sum(abs(x - y) > 48 for x, y in zip(a, b)) <= 0.1 * max(drawn, 60)


class Session:
    """One part of the benchmark, on its own copy of a prepared card."""

    def __init__(self, book, part, run, flash, card):
        self.book, self.part, self.run, self.save_shots = book, part, run, run == 1
        name = f"{book}-{part}-{run}"
        self.dir = os.path.join(WORK, name)
        os.makedirs(self.dir, exist_ok=True)
        self.flash, self.card = os.path.join(self.dir, "flash.bin"), os.path.join(self.dir, "sd.img")
        for source, target in ((flash, self.flash), (card, self.card)):
            subprocess.run(["cp", "-c", source, target], check=True)
        self.log_path = os.path.join(LOGS, name + ".log")
        open(self.log_path, "w").close()
        self.rows, self.emu = [], None

    def boot(self):
        if self.emu:
            self.emu.close()
        self.emu = Emulator(self.flash, self.card, self.log_path)

    def logged(self, pattern, since):
        rx = re.compile(pattern)
        return [m for _, line in self.emu.log[since:] if (m := rx.search(line))]

    def measure(self, operation, action, expect=None):
        """Do action, wait until the reader is idle again, and add a row. Returns the log index it began at."""
        emu = self.emu
        emu.run(1 + 7 * self.run)   # press at a slightly different moment in every run
        log, frames = len(emu.log), len(emu.frames)
        row = dict(book=self.book, part=self.part, run=self.run, step=len(self.rows) + 1, operation=operation, status="ok")
        self.rows.append(row)
        try:
            start = action()
            if not emu.settle():
                row["status"] = "timeout"
        except Crash as crash:
            row.update(status="crash", detail=str(crash)[:200])
            raise
        shown = emu.frames[frames:]
        row["refreshes"] = len(shown)
        if shown:
            final = shown[-1][1]
            visible = next(f for f in shown if looks_like(f[1], final))
            row["visible_ms"] = round(visible[0] - start)
            row["finished_ms"] = round((emu.t if emu.asleep else shown[-1][0]) - start)
            row["idle_ms"] = max(round(emu.last_busy - start), row["finished_ms"])
            if self.save_shots:
                for name, ppm in (("visible", visible[1]), ("finished", final)):
                    picture(ppm).save(
                        os.path.join(SHOTS, f"{self.book}-{self.part}-{row['step']:02}-{operation}-{name}.png"))
        elif row["status"] == "ok":
            row["status"] = "no_refresh"
        if expect and not self.logged(expect, log):
            row["status"] = "wrong_screen"
        heap = self.logged(r"\[MEM\].* min=(\d+)", 0)
        row["min_free_heap"] = heap[-1][1] if heap else ""
        details = []
        for name, pattern in (("spine", r"Loading file: .*, index: (\d+)"), ("pages", r"Cache build complete: pages=(\d+)"),
                              ("metadata_ms", r"opener work: (\d+) ms"), ("layout_ms", r"parse and build pages: (\d+) ms"),
                              ("picture_ms", r"Decoded .* time=(\d+)ms"), ("error", r"(\[ERR\].*)")):
            found = self.logged(pattern, log)
            if found:
                details.append(f"{name}={found[0][1]}")
        row["detail"] = " ".join(details)
        return log

    def press(self, operation, key, hold=150, expect=None):
        return self.measure(operation, lambda: self.emu.press(key, hold), expect)

    def go(self, *keys):
        """Unmeasured key presses."""
        for key in keys:
            key, _, hold = key.partition(":")
            self.emu.press(key, int(hold or 150))
            self.emu.settle()

    def contents(self, moves):
        """From a page: reader menu > Select Chapter, then move the selection."""
        self.go("confirm", "right", "confirm", *moves)

    def prepare(self, flash, card):
        """Unmeasured, once per book. Saves the card as new (What's New dismissed) and with the book opened once."""
        self.boot()
        self.emu.settle()
        self.go("back")
        self.save("new", flash, card)
        self.boot()
        self.emu.settle()
        self.go("confirm", "confirm")
        if not self.logged(READER, 0):
            raise RuntimeError("the book did not open; see " + self.log_path)
        self.save("opened", flash, card)

    def save(self, state, flash, card):
        self.emu.close()
        self.emu = None
        for source, target in ((self.flash, flash), (self.card, card)):
            subprocess.run(["cp", "-c", source, f"{target}.{state}"], check=True)

    def reading(self):
        self.boot()
        self.measure("boot_home_no_book", lambda: 0.0, r"Entering activity: Home")
        self.press("open_file_list", "confirm", expect=r"Entering activity: FileBrowser")
        self.press("open_book_first_time", "confirm", expect=READER)
        self.press("open_reader_menu", "confirm", expect=r"Entering activity: EpubReaderDrawer")
        self.go("right")
        self.press("open_contents", "confirm", expect=r"Entering activity: EpubReaderChapterSelection")
        self.go(*JUMPS.get(self.book, ["right:700"]))
        self.press("jump_to_unprepared_chapter", "confirm", expect=r"Cache build complete")
        self.press("page_back_into_unprepared_chapter", "left", expect=r"Cache build complete")
        self.press("next_chapter_prepared", "right", expect=r"Loading file")
        for _ in range(PAGE_TURNS):
            self.turn_page()
        self.press("previous_page", "left")
        self.press("close_book_first_time", "back", expect=r"Entering activity: Home")   # Home also makes its cover
        self.go(*["right"] * 3)
        self.press("open_stats", "confirm", expect=r"Entering activity: BookStats")

    def turn_page(self):
        after_picture = self.rows[-1:] and "_picture" in self.rows[-1]["operation"]
        log = self.press("next_page", "right")
        if after_picture and not self.logged(PICTURE, log):
            self.rows[-1]["operation"] = "next_page_after_picture"
        elif self.logged(r"Loading file", log):
            self.rows[-1]["operation"] = "next_chapter_prepared"
        elif self.logged(PICTURE, log):
            self.rows[-1]["operation"] = "next_page_with_new_picture"

    def resume(self):
        """Boot into the open book. After a power cut the reader may stop at Home, with the book selected."""
        self.boot()
        self.emu.settle()
        if not self.logged(READER, 0):
            self.go("confirm")
        if not self.logged(READER, 0):
            raise RuntimeError("could not return to the book; see " + self.log_path)

    def pictures(self):
        self.resume()
        self.contents(PICTURE_JUMPS[self.book])
        self.go("confirm")
        found = 0
        for _ in range(12):
            self.turn_page()
            if self.rows[-1]["operation"] == "next_page_with_new_picture":
                found += 1
                if found == 1:
                    self.go("left")
                    self.press("next_page_with_seen_picture", "right")
            if found == PICTURE_PAGES:
                return
        self.rows[-1]["status"] = "too_few_pictures"

    def power(self):
        self.resume()
        # Reader menu > Go to %. Each press of up is -10 %, so from 0 % this wraps around to 70 %.
        self.go("confirm", "right", "right", "confirm", *["up"] * 3)
        self.press("jump_by_percent", "confirm", expect=r"Cache build complete")
        self.press("sleep_from_book", "power", POWER_HOLD)
        if not self.emu.asleep:
            self.rows[-1]["status"] = "did_not_sleep"
        self.press("wake_to_page", "power", POWER_HOLD, expect=READER)
        self.press("next_page_after_wake", "right")
        self.press("close_book", "back", expect=r"Entering activity: Home")
        self.press("open_book_prepared", "confirm", expect=READER)
        self.press("close_book", "back", expect=r"Entering activity: Home")
        self.go("right", "right")
        self.press("open_library", "confirm", expect=r"Entering activity: (?!Home)")
        self.boot()
        self.measure("boot_to_page", lambda: 0.0, READER)   # with a book in progress it skips Home

    def finish(self):
        if self.emu:
            self.emu.close()
        shutil.rmtree(self.dir)


def prepare_book(book, flash, settings=None):
    """One card per book, so every book is the only one in the file list."""
    folder = os.path.join(WORK, book)
    os.makedirs(folder)
    shutil.copy(os.path.join(DEV, "books", book + ".epub"), folder)
    card = os.path.join(WORK, book + ".img")
    subprocess.run([sys.executable, os.path.join(DEV, "qemu", "eink-qemu", "mksd.py"), card, "2050", folder], check=True)
    if settings:
        subprocess.run(["mmd", "-i", card + "@@1M", "::/.crosspoint"], check=True)
        subprocess.run(["mcopy", "-i", card + "@@1M", settings, "::/.crosspoint/crossink-settings.json"], check=True)
    session = Session(book, "prepare", 0, flash, card)
    try:
        session.prepare(os.path.join(WORK, book + ".flash"), card)
    finally:
        session.finish()


def run_part(book, part, run):
    state = "new" if part == "reading" else "opened"
    session = Session(book, part, run, os.path.join(WORK, f"{book}.flash.{state}"),
                      os.path.join(WORK, f"{book}.img.{state}"))
    error = None
    try:
        getattr(session, part)()
    except Crash as crash:
        error = f"crash: {crash}"    # also in the last row
    except Exception as e:
        error = f"{type(e).__name__}: {e}"
    finally:
        session.finish()
    return session.rows, error


def report(rows):
    """Medians per operation, one column pair per book."""
    books = list(dict.fromkeys(r["book"] for r in rows))
    operations = list(dict.fromkeys(r["operation"] for r in rows))
    print("Median seconds until visible / finished; [n] = samples; * = not every sample was ok\n")
    print(f"{'operation':36}" + "".join(f"{(b if len(b) < 27 else '..' + b[-24:]):>28}" for b in books))
    for operation in operations:
        line = f"{operation:36}"
        for book in books:
            mine = [r for r in rows if r["book"] == book and r["operation"] == operation]
            good = [r for r in mine if r["status"] == "ok"]
            if good:
                v, f = (statistics.median(int(r[k]) for r in good) / 1000 for k in ("visible_ms", "finished_ms"))
                cell = f"{v:.2f} / {f:.2f} [{len(good)}]" + ("*" if len(good) < len(mine) else "")
            else:
                cell = mine[0]["status"] if mine else "-"
            line += f"{cell:>28}"
        print(line)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("books", nargs="*")
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--label", default="baseline")
    parser.add_argument("--report", action="store_true")
    parser.add_argument("--settings", help="crossink-settings.json to test with")
    parser.add_argument("--parts", default="reading,pictures,power", help="comma-separated, to measure only some operations")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) - 4), help="emulators at the same time")
    parser.add_argument("--firmware", help="build folder to test instead of .pio/build-bench/default")
    args = parser.parse_args()
    if args.report:
        with open(CSV, newline="") as f:
            rows = [r for r in csv.DictReader(f) if r["label"] == args.label]
        last = max((r["date"] for r in rows), default=None)
        return report([r for r in rows if r["date"] == last and (not args.books or r["book"] in args.books)])

    root = os.path.dirname(DEV)
    commit = subprocess.check_output(["git", "-C", root, "rev-parse", "--short", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", root, "status", "--porcelain", "--", "src", "lib", "platformio.ini",
                                "freeink-sdk"], text=True).strip():
        commit += "+changes"
    date = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    use_label(args.label)
    shutil.rmtree(WORK, ignore_errors=True)
    for folder in (WORK, LOGS, SHOTS):
        os.makedirs(folder, exist_ok=True)
    flash = os.path.join(WORK, "flash.bin")
    tools = os.path.join(DEV, "qemu", "eink-qemu")
    subprocess.run([sys.executable, os.path.join(tools, "mkflash.py"),
                    args.firmware or os.path.join(root, ".pio", "build-bench", "default"), flash, "--machine", "x3"],
                   check=True, stdout=subprocess.DEVNULL)
    rows, failed = [], False
    parts = args.parts.split(",")
    os.nice(10)    # keep the Mac usable meanwhile; the measurements run on the reader's clock and do not notice
    with ProcessPoolExecutor(args.jobs, initializer=use_label, initargs=(args.label,)) as pool:
        jobs = {pool.submit(prepare_book, book, flash, args.settings): (book, "prepare", 0) for book in args.books}
        while jobs:
            for job in wait(jobs, return_when=FIRST_COMPLETED).done:
                book, part, run = jobs.pop(job)
                if part == "prepare":
                    if job.exception():
                        print(f"{book}: could not prepare: {job.exception()}")
                        failed = True
                        continue
                    jobs.update({pool.submit(run_part, book, p, n): (book, p, n) for n in range(1, args.runs + 1)
                                 for p in parts if p != "pictures" or book in PICTURE_JUMPS})
                    continue
                done, error = job.result()
                rows += done
                if error:
                    print(f"{book}, {part}, run {run} stopped after {len(done)} measurements: {error}")
                    failed = True
    shutil.rmtree(WORK)
    rows.sort(key=lambda r: (args.books.index(r["book"]), r["run"], parts.index(r["part"]), r["step"]))
    for row in rows:
        row.update(date=date, commit=commit, label=args.label, source="emulator")
    new = not os.path.exists(CSV)
    with open(CSV, "a", newline="") as f:
        writer = csv.DictWriter(f, FIELDS, lineterminator="\n")
        if new:
            writer.writeheader()
        writer.writerows(rows)
    bad = [r for r in rows if r["status"] != "ok"]
    for row in bad:
        print(f"{row['book']}, {row['part']}, run {row['run']}: {row['operation']}: {row['status']} {row.get('detail', '')}")
    print(f"added {len(rows)} rows to {CSV}\n")
    report(rows)
    sys.exit(1 if failed or bad else 0)


if __name__ == "__main__":
    main()
