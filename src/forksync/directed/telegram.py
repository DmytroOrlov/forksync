"""Optional, best-effort notification of a foreground directed command's outcome."""

import json
import re
import socket
import sys
from threading import Thread
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DELIVERY_SECONDS = 7.0


def _field(value, pattern):
    return value if isinstance(value, str) and re.fullmatch(pattern, value) else None


def _message(command, payload, run_id, elapsed):
    result = payload or {}
    blocker = result.get("blocker") or {}
    release = blocker.get("release") or {}
    status, exit_code = result.get("status"), result.get("exit_code")
    accepted = status == "accepted" and result.get("operation") == "done" and exit_code == 0 and not blocker
    if accepted:
        heading = "✅ ForkSync: accepted"
    elif status == "hold" or exit_code == 3:
        heading = "⏸️ ForkSync: HOLD"
    elif status == "partial":
        heading = "⏸️ ForkSync: partial"
    elif payload is None:
        heading = "❌ ForkSync: command ended without a result"
    else:
        heading = "❌ ForkSync: failed"

    # Only short operational identifiers, never free-form report/error text.
    host = _field(socket.gethostname().split(".")[0], r"[A-Za-z0-9_-]{1,64}")
    lines = [heading, f"Command: directed {command}"]
    if host:
        lines.append(f"Host: {host}")
    if batch := _field(result.get("batch_id") or run_id, r"b-[0-9a-f]{32}"):
        lines.append(f"Batch: {batch}")
    if operation := _field(result.get("operation"), r"[a-z_]{1,32}"):
        lines.append(f"Phase: {operation}")
    seconds = max(0, int(elapsed))
    lines.append(f"Elapsed: {seconds // 3600}h {seconds // 60 % 60:02d}m {seconds % 60:02d}s")
    if isinstance(exit_code, int):
        lines.append(f"Exit: {exit_code}")
    if code := _field(blocker.get("code"), r"[A-Z0-9_]{1,80}"):
        lines.append(f"Blocker: {code}")
    checkpoint = result.get("final_candidate") or result.get("current_checkpoint") or {}
    if commit := _field(checkpoint.get("commit"), r"[0-9a-f]{40,64}"):
        lines.append(f"Candidate/checkpoint: {commit[:12]}")
    validation = result.get("last_validation") or {}
    if isinstance(validation.get("exit_code"), int):
        lines.append(f"Last validation exit: {validation['exit_code']}")
    if release.get("work") in {"stopped", "still running", "unknown"}:
        lines.append(f"Work: {release['work']}")
    if release.get("runtime") in {"idle", "stopped", "active", "unknown"}:
        lines.append(f"Private runtime: {release['runtime']}")
    if not accepted:
        lines.append("Inspect forksync directed status before resuming.")
    return "\n".join(lines)


def _post(token, chat_id, message):
    request = Request(f"https://api.telegram.org/bot{token}/sendMessage",
                      data=urlencode({"chat_id": chat_id, "text": message}).encode(),
                      method="POST")
    with urlopen(request, timeout=DELIVERY_SECONDS) as response:
        return response.status == 200 and json.loads(response.read(8192)).get("ok") is True


def _warn():
    # An exception/URL or response body can contain the bot token.
    try:
        print("ForkSync: Telegram notification not delivered", file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


def notify_completion(settings, command, payload, *, run_id=None, elapsed):
    token, chat_id = settings.get("TELEGRAM"), settings.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return
    try:
        if not _field(token, r"[0-9]+:[A-Za-z0-9_-]+"):
            _warn()
            return
        message = _message(command, payload, run_id, elapsed)
        delivered = []

        def send():
            try:
                delivered.append(_post(token, chat_id, message))
            except Exception:
                delivered.append(False)

        # Socket timeouts alone do not bound DNS/system stalls. An abandoned
        # notification must not keep the controller or CLI alive indefinitely.
        worker = Thread(target=send, daemon=True)
        worker.start()
        worker.join(DELIVERY_SECONDS)
        if not delivered or not delivered[0]:
            _warn()
    except (Exception, KeyboardInterrupt):
        _warn()
