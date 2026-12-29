"""Constant-cost local disk admission for new directed work."""

import shutil
import time

from .state import hold


GIB = 1024 ** 3


def observe_disk(checkout, journal):
    """Sample available bytes, not directory sizes; never add volume capacities.

    On small volumes scale the reserve down rather than demanding more space
    than the volume can provide. These are operational headroom heuristics,
    not estimates of recipe size or guarantees against ENOSPC.
    """
    locations = {}
    for name, path in (("checkout", checkout), ("journal", journal)):
        try:
            usage = shutil.disk_usage(path)
            if usage.total <= 0:
                raise OSError("filesystem capacity unavailable")
            reserve = min(25 * GIB, usage.total // 10)
            warning = min(40 * GIB, usage.total // 5)
            state = ("low" if usage.free < reserve else
                     "warning" if usage.free < warning else "ok")
            locations[name] = dict(state=state, available_bytes=usage.free,
                                   total_bytes=usage.total, reserve_bytes=reserve,
                                   warning_bytes=warning)
        except OSError:
            locations[name] = dict(state="unknown", available_bytes=None,
                                   total_bytes=None, reserve_bytes=None, warning_bytes=None)
    states = {value["state"] for value in locations.values()}
    state = next(s for s in ("low", "unknown", "warning", "ok") if s in states)
    return dict(state=state, observed_at=time.time(), locations=locations)


def describe_disk(observation):
    parts = []
    for name, value in observation["locations"].items():
        available = value["available_bytes"]
        text = ("unknown" if available is None else
                f"{available / GIB:.1f} GiB free (reserve {value['reserve_bytes'] / GIB:.1f} GiB)")
        parts.append(f"{name}: {text}")
    return f"disk {observation['state']} | " + "; ".join(parts)


def require_disk(checkout, journal):
    observation = observe_disk(checkout, journal)
    if observation["state"] in {"low", "unknown"}:
        code = "DIRECTED_DISK_LOW" if observation["state"] == "low" else "DIRECTED_DISK_UNKNOWN"
        hold(code, describe_disk(observation) + "; new work not admitted",
             "check free space on the checkout and journal filesystems; free only confirmed unused caches, then retry")
    return observation
