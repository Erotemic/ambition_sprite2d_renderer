"""Opt-in timing and process memory measurements for asset generation."""
from __future__ import annotations

import json
import os
import sys
import time


def enabled():
    return os.environ.get("AMBITION_ART_PERF") == "1"


def event(stage, started, **fields):
    """Write one record to stderr. RSS is for this process, not its children."""
    if not enabled():
        return
    peak_bytes = None
    try:
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        # Linux reports KiB; macOS reports bytes.
        peak_bytes = peak if sys.platform == "darwin" else peak * 1024
    except ImportError:
        pass
    current = None
    try:
        with open("/proc/self/status", encoding="ascii") as status:
            for line in status:
                if line.startswith("VmRSS:"):
                    current = int(line.split()[1]) * 1024
                    break
    except (OSError, ValueError, IndexError):
        pass
    print("art-perf: " + json.dumps({"stage": stage, "pid": os.getpid(),
          "seconds": round(time.monotonic() - started, 6),
          "peak_rss_bytes": peak_bytes, "rss_bytes": current, **fields}, sort_keys=True),
          file=sys.stderr, flush=True)


def relay(stderr):
    if enabled():
        for line in stderr.splitlines():
            if line.startswith("art-perf: "):
                print(line, file=sys.stderr, flush=True)
