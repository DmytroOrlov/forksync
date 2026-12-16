"""Foreground display only. The controller owns every observation and effect."""

import os
import sys
import threading
import time


class Progress:
    def __init__(self, root, batch, interrupted):
        self.batch = batch["batch_id"]
        self.path = root / (self.batch + ".progress.log")
        self.interrupted = interrupted
        self.started = time.monotonic()
        self.last_notice = self.started
        self.tty = sys.stderr.isatty()
        self.interval = 2 if self.tty else 15
        self.operation = batch["next_operation"].upper()
        self.latest = self.operation + " | observation unknown"
        self.acknowledged = False
        self.lock = threading.Lock()
        self.done = threading.Event()
        self.thread = threading.Thread(target=self.refresh, daemon=True)

    def __enter__(self):
        self.write(f"{self.operation} | Ctrl+C to stop | {self.batch}", permanent=True)
        self.thread.start()
        return self

    def __exit__(self, *exc):
        self.done.set()
        self.thread.join()
        if self.tty:
            try:
                print(file=sys.stderr, flush=True)
            except (OSError, ValueError):
                pass

    def refresh(self):
        # A slow HTTP read must not delay acknowledgement. Never touch the
        # repository, client or SQLite connection from the display thread.
        while not self.done.wait(0.1):
            with self.lock:
                self.acknowledge()
                if time.monotonic() - self.last_notice >= self.interval:
                    self.write("waiting | last " + self.latest)

    def acknowledge(self):
        if self.interrupted() and not self.acknowledged:
            self.acknowledged = True
            self.latest = "checking release"
            self.write("Stopping | checking release", permanent=True)

    def __call__(self, message, *, periodic=False, permanent=False):
        with self.lock:
            self.acknowledge()
            self.latest = message
            if not periodic or time.monotonic() - self.last_notice >= self.interval:
                self.write(message, permanent=permanent)

    def write(self, message, *, permanent=False):
        self.last_notice = time.monotonic()
        line = f"+{self.last_notice - self.started:.1f}s {message}"
        stamped = f"{time.time():.3f} {line}\n"
        try:
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
            with os.fdopen(os.open(self.path, flags, 0o600), "a") as log:
                log.write(stamped)
        except OSError:
            pass
        try:
            if self.tty:
                try:
                    width = os.get_terminal_size(sys.stderr.fileno()).columns or 80
                except (AttributeError, OSError):
                    width = 80
                line = "\r\033[K" + line[:max(1, width - 1)] + ("\n" if permanent else "")
            else:
                line = stamped
            print(line, file=sys.stderr, end="", flush=True)
        except (OSError, ValueError):
            pass
