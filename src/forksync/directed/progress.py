"""Foreground display only. The controller owns every observation and effect."""

import os
import re
import sys
import threading
import time


# The native OpenCode recipe announces command boundaries on stderr. Do not
# echo arbitrary recipe output (which can be private or contain terminal codes).
_RECIPE_NOTICE = re.compile(
    rb"\[[A-Za-z0-9][A-Za-z0-9_.:-]{0,119}\] "
    rb"(?:starting|exit=(?:None|-?[0-9]{1,10}) test_ok=(?:True|False) ok=(?:True|False))"
)


def terminal_text(value):
    """Keep terminal and progress records on one line, including untrusted explanations."""
    return "".join(c if c.isprintable() else ascii(c)[1:-1] for c in str(value))


def recipe_notice(path, size):
    """Latest complete recognized recipe announcement in a bounded stderr tail."""
    try:
        with path.open("rb") as stream:
            offset = max(0, size - 8192)
            stream.seek(offset)
            tail = stream.read(size - offset)
    except OSError:
        return None
    if offset:
        # The tail may begin partway through an unrelated line.
        tail = tail.partition(b"\n")[2]
    for line in reversed(tail.split(b"\n")[:-1]):
        if _RECIPE_NOTICE.fullmatch(line):
            return line.decode("ascii")
    return None


def turn_label(invocation):
    if attempt := (invocation.get("recovery") or {}).get("clarification"):
        return f"IMPLEMENT report clarification {attempt}"
    findings = invocation["manifest"].get("findings")
    if invocation["role"] == "implement":
        return "IMPLEMENT repair" if findings else "IMPLEMENT"
    purpose = "final follow-up" if invocation["purpose"] == "final_followup" else invocation["purpose"]
    reconsider = invocation["manifest"].get("objections") or (findings and purpose == "readiness")
    return f"ACCEPT {purpose}" + (" reconsideration" if reconsider else "")


def turn_outcome(turn):
    label = turn_label(turn)
    if turn["status"] != "succeeded":
        rejection = turn["rejection"]
        if rejection["eligibility"] == "clarify":
            return f"{label} | automatic clarification needed | {rejection['message']}"
        outcome = "reported HOLD" if rejection["classification"] == "veto" else "incomplete"
        return f"{label} {outcome} | {rejection['code']}"
    result = turn["result"]
    if turn["role"] == "implement":
        status = result["status"].replace("_", " ")
        addressed = len(result["findings_addressed"])
        return f"IMPLEMENT reports {status}" + (f" | {addressed} addressed, pending review" if addressed else "")
    if result["verdict"] == "findings":
        findings = result["findings"]
        blocking = sum(item["blocking"] for item in findings)
        return f"{label} | findings: {len(findings)} ({blocking} blocking) | repair requested"
    return f"{label} | PASS recorded"


class Progress:
    def __init__(self, root, batch, interrupted):
        self.batch = batch["batch_id"]
        self.path = root / (self.batch + ".progress.log")
        self.interrupted = interrupted
        self.started = time.monotonic()
        self.last_notice = self.started
        self.tty = sys.stderr.isatty()
        self.live = False
        self.interval = 2 if self.tty else 15
        self.operation = batch["next_operation"].upper()
        self.latest = self.operation + " | observation unknown"
        self.last_event = None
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
        if self.live:
            try:
                print("\r\033[K", end="", file=sys.stderr, flush=True)
            except (OSError, ValueError):
                pass

    def milestone(self, message):
        self(message, permanent=True)

    def plan(self, batch):
        config, details = batch["authority"]["config"], batch["details"]
        series = config.get("reference_series")
        delivery = f"series of {len(series)}" if series else "single commit"
        self.milestone(f"Upstream {config['accepted_upstream'][:10]}..{config['endpoint'][:10]} | delivery: {delivery}")
        self.milestone(f"Evidence (Git common dir) | forksync-directed/receipts/{self.batch}")
        if draft := details.get("draft"):
            self.draft(draft)
            checkpoint = details["current_checkpoint"]
            if checkpoint == details.get("final_candidate"):
                self.milestone(f"Retained delivery tip {checkpoint['commit'][:10]}")
            elif checkpoint["commit"] != draft["commit"]:
                self.milestone(f"Retained checkpoint {checkpoint['commit'][:10]}")

    def draft(self, draft):
        self.milestone(f"Draft checkpoint {draft['commit'][:10]} | conflict paths: {len(draft['conflicted_paths'])}")

    def waiting(self, role, activity, extra):
        event = activity.get("last_event_at")
        poll = activity["polled_at"]
        reason = activity.get("unavailable_reason")
        label = activity["event"] + (f" [{reason}]" if reason else "")
        # A missing sample does not erase a previously correlated event.
        # A session tail without the prompt is never a turn observation.
        age = f"{poll - event:.0f}s old at poll" if event is not None else "time unknown"
        sample = f"last {label} ({age})"
        if activity["source"] == "native messages" and activity["event"] != "unknown":
            self.last_event = label + (f" at {event:.3f}" if event is not None else "")
        elif self.tty:
            prior = f" | last {self.last_event}" if self.last_event else ""
            sample = f"activity unknown{prior} | {reason or label}"
        self(f"{role.upper()} waiting | {sample} | {extra} | "
             f"{activity['source']}, last event={event}, poll={poll:.3f}")

    def acknowledged_request(self, invocation, details):
        self.milestone(f"{turn_label(invocation)} | request acknowledged")
        # A follow-up can cite the same receipt. This says only what went
        # into review. The promotion gate still verifies all its evidence.
        manifest = invocation["manifest"]
        receipt = details.get("last_validation")
        if (invocation["purpose"] not in {"final", "final_followup"} or not manifest.get("validation")
                or not receipt or not receipt["execution_complete"] or not receipt.get("writers_reconciled")
                or receipt["candidate_commit"] != invocation["candidate"]["commit"]
                or manifest["validation"] != details["validation_ref"]):
            return
        if manifest.get("inherited_red_review") or any(
                t["manifest"].get("validation") == manifest["validation"] for t in details["turns"]):
            self.milestone(f"Validation receipt reused for review | exit {receipt['exit_code']} | "
                           f"candidate {receipt['candidate_commit'][:10]}")

    def completed(self, effect, observed, details):
        """Only describe committed effects. A failed shape also completes its effect."""
        kind = effect["kind"]
        if kind == "draft":
            self.draft(details["draft"])
        elif kind == "checkpoint":
            self.milestone(f"Checkpoint saved {observed['checkpoint']['commit'][:10]}")
        elif kind == "shape":
            if candidate := observed.get("candidate"):
                size = len(candidate.get("series", (candidate["commit"],)))
                self.milestone(f"Delivery history reconstructed | commits: {size} | tip {candidate['commit'][:10]}")
            else:
                self.milestone("Delivery history unresolved | ownership needs repair")
        elif kind == "prompt":
            self.milestone(turn_outcome(details["turns"][-1]))
        elif kind == "promotion":
            closed = len(effect["intent"]["gate"]["closed"])
            self.milestone(f"Promoted locally {observed['tip'][:10]} | findings closed: {closed}")

    def validation(self, receipt):
        code = receipt["exit_code"]
        status = "complete" if code == 0 else "failed"
        if not receipt["execution_complete"]:
            status = "incomplete"
        self.milestone(f"Validation {status} | exit {code if code is not None else 'unknown'} | "
                       f"candidate {receipt['candidate_commit'][:10]}")

    def finish(self, result, pending):
        usage = result["consumption"]
        self.milestone(f"Batch | turns charged: {usage['turns']} | turns recorded: {len(result['decisions'])} | "
                       f"validation runs charged: {usage['validation_runs']}")
        blocker = result["blocker"]
        if not blocker:
            self.milestone("Accepted | work stopped | private runtime stopped" if result["operation"] == "done"
                           else "Bounded recovery finished | check directed status")
            return
        release = blocker["release"]
        self.milestone(f"HOLD | work {release['work']} | private runtime {release['runtime']} | {blocker['code']}")
        checkpoint = (result.get("current_checkpoint") or {}).get("commit")
        self.milestone(f"Retained checkpoint {checkpoint[:10] if checkpoint else 'none'} | "
                       f"open findings: {result['open_findings']} | pending: {pending['kind'] if pending else 'none'}")
        if result["status"] == "accepted":
            self.milestone("Local promotion recorded | checkout return pending")
        elif pending and pending["kind"] == "prompt":
            intent = pending["intent"]
            if not intent["sent"]:
                self.milestone("Request unsent | after release, resume may send it and incur costs")
            else:
                state = "acknowledged" if intent.get("acknowledgement") else "possibly sent"
                self.milestone(f"Request {state} | resume checks original without resending")
        elif pending and pending["kind"] == "validation":
            receipt = result.get("last_validation") or {}
            code = receipt.get("exit_code") if receipt.get("receipt_id") == pending["effect_id"] else None
            self.milestone(f"Validation unresolved | exit {code if code is not None else 'unknown'} | check cleanup")
        if release["work"] != "stopped":
            self.milestone("Keep checkout exclusive. Inspect directed status and private logs.")
        self.milestone("Next in the maintained checkout: forksync directed status --json")

    def refresh(self):
        # A slow HTTP read must not delay acknowledgement. Never touch the
        # repository, client or SQLite connection from the display thread.
        while not self.done.wait(0.1):
            with self.lock:
                self.acknowledge()
                if time.monotonic() - self.last_notice >= self.interval:
                    self.write(("Last sample | " if " waiting | " in self.latest else "waiting | last ") + self.latest)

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
        line = f"+{self.last_notice - self.started:.1f}s {terminal_text(message)}"
        stamped = f"{time.time():.3f} {line}\n"
        try:
            flags = os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW
            with os.fdopen(os.open(self.path, flags, 0o600), "a") as log:
                log.write(stamped)
        except OSError:
            pass
        try:
            if self.tty:
                # A milestone may wrap naturally. Only the live row can be
                # erased, so keep it below the right margin even for wide text.
                if not permanent:
                    try:
                        width = os.get_terminal_size(sys.stderr.fileno()).columns or 80
                    except (AttributeError, OSError):
                        width = 80
                    line = line.encode("ascii", "backslashreplace").decode()[:max(0, width - 1)]
                line = "\r\033[K" + line + ("\n" if permanent else "")
                self.live = not permanent
            else:
                line = stamped
            print(line, file=sys.stderr, end="", flush=True)
        except (OSError, ValueError):
            pass
