"""Capture actual terminal output independently of the CLI's JSON stream."""

from contextlib import contextmanager, redirect_stderr
import errno
import os
import pty
import termios
import threading


@contextmanager
def terminal(columns=80):
    master, slave = pty.openpty()
    termios.tcsetwinsize(slave, (24, columns))
    data = bytearray()

    def drain():
        try:
            while block := os.read(master, 8192):
                data.extend(block)
        except OSError as exc:
            if exc.errno != errno.EIO:  # Linux reports slave closure as EIO.
                raise

    reader = threading.Thread(target=drain)
    reader.start()
    try:
        with os.fdopen(slave, "w", encoding="utf-8") as stream, redirect_stderr(stream):
            yield data
    finally:
        reader.join()
        os.close(master)


def scrollback(data):
    """Only the last repaint before each newline survives CR + erase-line."""
    return "\n".join(row.split("\r\033[K")[-1] for row in data.decode().split("\r\n"))
