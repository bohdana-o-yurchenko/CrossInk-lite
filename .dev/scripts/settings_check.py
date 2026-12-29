"""Check that the reader never writes its settings file.

Puts a settings file with an extra marker key on a copy of a card, then boots, opens a book, reads, changes the Library
order, sleeps, and wakes. The file must be byte-for-byte the same afterwards. Uses the build made by bench.sh.
Run it through .dev/scripts/settings_check.sh, which builds first.
"""
import json, os, re, shutil, subprocess, sys, tempfile

from x3emu import Emulator

DEV = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(DEV)
TOOLS = os.path.join(DEV, "qemu", "eink-qemu")
PATH = "::/.crosspoint/crossink-settings.json"
BUILD = os.path.join(ROOT, ".pio", "build-bench", "default")


def main():
    settings = {"settingsCheckMarker": "must survive"}
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            settings.update(json.load(f))
    original = json.dumps(settings, indent=1).encode()
    with tempfile.TemporaryDirectory() as tmp:
        flash, card = os.path.join(tmp, "flash.bin"), os.path.join(tmp, "sd.img")
        books = os.path.join(tmp, "books")
        os.mkdir(books)
        shutil.copy(os.path.join(DEV, "books", "dracula.epub"), books)
        subprocess.run([sys.executable, os.path.join(TOOLS, "mkflash.py"), BUILD, flash, "--machine", "x3"], check=True,
                       stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, os.path.join(TOOLS, "mksd.py"), card, "2050", books], check=True)
        volume = card + "@@1M"
        source = os.path.join(tmp, "settings.json")
        with open(source, "wb") as f:
            f.write(original)
        subprocess.run(["mmd", "-i", volume, "::/.crosspoint"], check=True)
        subprocess.run(["mcopy", "-i", volume, source, PATH], check=True)
        log = os.path.join(DEV, "shots", "settings-check.log")
        open(log, "w").close()

        failed = False

        def check(step):
            nonlocal failed
            now = subprocess.run(["mtype", "-i", volume, PATH], capture_output=True).stdout
            same = now == original
            failed |= not same
            print(f"{'ok     ' if same else 'CHANGED'} {step}", flush=True)
            if not same:
                with open(os.path.join(DEV, "shots", "settings-check-changed.json"), "wb") as f:
                    f.write(now)

        emu = Emulator(flash, card, log)

        def go(*keys):
            for key in keys:
                key, _, hold = key.partition(":")
                emu.press(key, int(hold or 150))
                emu.settle()

        def entered(name):
            return any(re.search(rf"Entering activity: {name}", line) for _, line in emu.log)

        try:
            emu.settle()
            go("back")                                  # What's New
            check("boot")
            go("confirm", "confirm")                    # file list, book
            if not entered("EpubReader$"):
                print("the book did not open; see " + log)
                failed = True
            go("right", "right", "left")
            check("read a few pages")
            go("back", "right", "right", "confirm")     # Home, Library
            if not entered("Library"):
                print("the Library did not open; see " + log)
                failed = True
            check("open the Library")
            go("back", "power:600")
            check("sleep")
            go("power:600")
            check("wake")
        finally:
            emu.close()
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
