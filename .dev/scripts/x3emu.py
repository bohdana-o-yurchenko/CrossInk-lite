"""Drive the X3 emulator and record what its panel shows, in the reader's own time.

The guest runs in short slices and is stopped between them, so nothing the
Mac does (reading the log, taking screenshots, being busy) changes a timing.
All times are guest milliseconds since power-on; idle time is skipped, not waited for.
"""
import json, os, re, socket, subprocess, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
QEMU_DIR = os.path.join(HERE, "..", "qemu")
SLICE_MS = 10
IDLE_SLICE_MS = 50   # while the firmware is in low-power mode, waiting for a key
REFRESH = re.compile(r"^\[(\d+)\]\s+Wait complete:\s+X3_DRF")
STAMP = re.compile(r"^\[(\d+)\] ")
CRASH = re.compile(r"Guru Meditation|abort\(\) was called|A stack overflow|Stack smashing|CORRUPT HEAP|assert failed:")
RESET = re.compile(r"^rst:0x")
# Housekeeping lines that say nothing about whether the reader is still working.
IDLE_LINE = re.compile(r"\] \[(PWR|INPUT|MEM|LOOP)\] ")


class Crash(Exception):
    pass


class Emulator:
    def __init__(self, flash, card, log_path):
        self.sock_path = tempfile.mktemp(prefix="x3b-", suffix=".sock", dir="/tmp")
        self.shot_path = self.sock_path[:-5] + ".ppm"
        self.console = open(log_path, "ab")
        self.errors = tempfile.TemporaryFile()
        self.log = []      # (guest_ms, text)
        self.frames = []   # (guest_ms the refresh finished, ppm bytes)
        self.offset = None  # guest_ms minus the firmware's own clock, for this boot
        self.asleep = False
        self.low_power = False
        self.stopped = True
        self.partial = b""
        self.t = self.busy = 0.0
        self.last_activity = 0.0  # last log line, refresh or CPU work
        self.last_busy = 0.0
        self.p = subprocess.Popen(
            [os.path.join(QEMU_DIR, "bin", "qemu-system-riscv32"), "-L", os.path.join(QEMU_DIR, "share", "qemu"),
             "-machine", "x3", "-icount", "shift=0,sleep=off", "-display", "none", "-S",
             "-drive", f"file={flash},if=mtd,format=raw", "-drive", f"file={card},if=sd,format=raw",
             "-chardev", "stdio,id=cdc,mux=off", "-serial", "null",
             "-global", "driver=misc.esp32s3.usb_serial_jtag,property=chardev,value=cdc",
             "-object", "guest-clock,id=eink-clock",
             "-nic", "hubport,hubid=0,model=esp32_wifi", "-global", "esp32_wifi.access-points=off",
             "-qmp", f"unix:{self.sock_path},server=on,wait=off"],
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=self.errors)
        try:
            os.set_blocking(self.p.stdout.fileno(), False)
            self.s = socket.socket(socket.AF_UNIX)
            for _ in range(400):
                try:
                    self.s.connect(self.sock_path)
                    break
                except OSError:
                    if self.p.poll() is not None:
                        break
                    subprocess.run(["sleep", "0.05"])
            self.s.settimeout(60)
            self.f = self.s.makefile("rwb")
            self.f.readline()
            self._qmp("qmp_capabilities")
        except Exception:
            self.close()
            self.errors.seek(0)
            raise RuntimeError("the emulator did not start: " + self.errors.read().decode(errors="replace"))

    def close(self):
        self.p.kill()
        self.p.wait()
        self.console.close()
        for path in (self.sock_path, self.shot_path):
            if os.path.exists(path):
                os.unlink(path)

    # --- QEMU monitor ---------------------------------------------------------
    def _read(self):
        line = self.f.readline()
        if not line:
            raise Crash("the emulator exited")
        message = json.loads(line)
        if message.get("event") == "STOP":
            self.stopped = True
        if message.get("event") == "SUSPEND":
            self.asleep = True
        elif message.get("event") == "WAKEUP":
            self.asleep = False
        return message

    def _qmp(self, command, **arguments):
        self.f.write(json.dumps({"execute": command, "arguments": arguments}).encode() + b"\n")
        self.f.flush()
        while True:
            message = self._read()
            if "return" in message:
                return message["return"]
            if "error" in message:
                raise RuntimeError(f"{command}: {message['error']['desc']}")

    def _clock(self, name, value=None):
        path = "/objects/eink-clock"
        if value is None:
            return self._qmp("qom-get", path=path, property=name)
        return self._qmp("qom-set", path=path, property=name, value=value)

    def _key(self, key, down):
        self._qmp("qom-set", path="/machine/x3-keys", property=key, value=down)

    # --- time -------------------------------------------------------------------
    def _slice(self, limit_ms=1e9, wake_key=None):
        """Run the guest for one slice, or until it goes into deep sleep."""
        ms = min(IDLE_SLICE_MS if self.low_power else SLICE_MS, limit_ms)
        self._clock("pause-at-ns", int((self.t + ms) * 1e6))
        self.stopped = False
        if wake_key:       # the clock stands still until the key wakes the board
            self._key(wake_key, True)
        else:
            self._qmp("cont")
        while not self.stopped and (wake_key or not self.asleep):
            self._read()
        self.t = self._clock("ns") / 1e6
        busy = self._clock("busy-ns") / 1e6
        # At the slow clock even the idle loop fills the time, so low-power mode counts as idle.
        if busy - self.busy > ms / 2 and not self.low_power:
            self.last_busy = self.last_activity = self.t
        self.busy = busy
        self._read_console()

    def _read_console(self):
        try:
            data = os.read(self.p.stdout.fileno(), 1 << 20)
        except BlockingIOError:
            return
        self.console.write(data)
        *lines, self.partial = (self.partial + data).split(b"\n")
        crash = None
        for line in lines:
            line = line.decode(errors="replace").rstrip("\r")
            if RESET.search(line):
                self.offset = None
                self.low_power = False
            if "] [PWR] " in line:
                self.low_power = "Going to low-power" in line
            stamp = STAMP.search(line)
            if stamp:
                delta = self.t - int(stamp[1])
                self.offset = delta if self.offset is None else min(self.offset, delta)
            self.log.append((self.t, line))
            if not IDLE_LINE.search(line):
                self.last_activity = self.t
            refresh = REFRESH.search(line)
            if refresh:
                self.frames.append((int(refresh[1]) + self.offset, self.screenshot()))
            if CRASH.search(line):
                crash = line
        if crash:
            raise Crash(crash)

    def screenshot(self):
        self._qmp("human-monitor-command", **{"command-line": f"screendump {self.shot_path} panel"})
        with open(self.shot_path, "rb") as f:
            return f.read()

    def run(self, ms):
        end = self.t + ms
        while end - self.t > 0.001 and not self.asleep:
            self._slice(end - self.t)

    def press(self, key, hold_ms=150):
        """Hold a key for hold_ms. Returns the time it went down."""
        start = self.t
        if self.asleep:
            self._slice(wake_key=key)
        else:
            self._key(key, True)
        self.run(start + hold_ms - self.t)
        self._key(key, False)
        return start

    def settle(self, quiet_ms=2000, limit_ms=180000):
        """Run until the log, the panel and the CPU were quiet for quiet_ms. False if they never were.

        Drawing a picture can be silent for 1.5 s, but the firmware only enters low-power mode once it is done.
        """
        start = self.t
        while not self.asleep:
            if self.t - max(start, self.last_activity) > (quiet_ms if self.low_power else 2 * quiet_ms):
                return True
            if self.t - start > limit_ms:
                return False
            self._slice()
        return True
