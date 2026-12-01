"""Reserve room for large pages before allocation.

A packed sheet page can be very large (a boss that packs one page per layer
reaches 15040 x 11968 RGBA, 720 MB), and a publish holds several of them at
once on top of every rendered frame. When memory runs out the kernel kills
the largest process on the machine, which need not be the renderer. A page
allocation checks the host reserve and the limits of its Linux cgroup.
A lock covers the checks and page initialization for the same Linux user.
The next allocation sees the memory used by the preceding allocations.
The check raises :class:`OutOfImageMemory` if there is insufficient memory.
"""

from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path
import sys
from typing import Optional, Tuple

#: What an allocation must leave free for everything else on the machine.
RESERVE_BYTES = int(float(os.environ.get("AMBITION_ART_MEMORY_RESERVE_GB", "1.5")) * (1 << 30))
#: Below this an image is not worth a check.
SMALL_BYTES = 64 << 20

_MEMINFO = "/proc/meminfo"
_CGROUP_MEMBERSHIP = Path("/proc/self/cgroup")
_CGROUP_ROOT = Path("/sys/fs/cgroup")
_ALLOCATION_LOCK = Path(f"/tmp/ambition-sprite-pages-{os.getuid()}.lock") if sys.platform == "linux" else None


class OutOfImageMemory(MemoryError):
    """An image would leave the machine short of memory."""


def available_bytes() -> Optional[int]:
    """``MemAvailable`` in bytes, or None where it cannot be read."""
    try:
        with open(_MEMINFO, encoding="ascii") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    return int(line.split()[1]) * 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def _cgroup_headroom() -> int | None:
    """Get the smallest available capacity on the cgroup v2 path."""
    try:
        lines = _CGROUP_MEMBERSHIP.read_text(encoding="utf8", errors="surrogateescape").splitlines()
    except OSError:
        return None
    member = next((Path(line[3:].lstrip("/")) for line in lines if line.startswith("0::")), None)
    if member is None or ".." in member.parts:
        return None
    headroom = None
    for relative in (member, *member.parents):
        group = _CGROUP_ROOT / relative
        try:
            maximum = (group / "memory.max").read_text(encoding="ascii").strip()
            if maximum == "max":
                continue
            remaining = max(0, int(maximum) - int((group / "memory.current").read_text(encoding="ascii")))
        except (OSError, ValueError):
            continue
        headroom = remaining if headroom is None else min(headroom, remaining)
    return headroom


def image_bytes(size: Tuple[int, int], mode: str = "RGBA") -> int:
    """The bytes of a ``mode`` image of ``size`` (four a pixel for RGBA)."""
    per = {"RGBA": 4, "RGB": 3, "L": 1, "LA": 2, "1": 1}.get(mode, 4)
    return max(0, int(size[0])) * max(0, int(size[1])) * per


def require(nbytes: int, what: str) -> None:
    """Check that ``nbytes`` fit within the host reserve and cgroup limits."""
    if nbytes < SMALL_BYTES:
        return
    gib = 1 << 30
    headroom = _cgroup_headroom()
    if headroom is not None and nbytes > headroom:
        raise OutOfImageMemory(
            f"{what} needs {nbytes / gib:.2f} GiB, but only {headroom / gib:.2f} GiB is available "
            "within the Linux memory group"
        )
    free = available_bytes()
    if free is None or nbytes + RESERVE_BYTES <= free:
        return
    raise OutOfImageMemory(
        f"{what} needs {nbytes / gib:.2f} GiB, but only {free / gib:.2f} GiB is available and "
        f"{RESERVE_BYTES / gib:.2f} GiB must stay free (AMBITION_ART_MEMORY_RESERVE_GB); "
        "run one publish at a time, or make the pages smaller"
    )


@contextmanager
def reserve_images(sizes, what: str, mode: str = "RGBA"):
    """Check and allocate large pages under one lock per Linux user.

    Initialize each page inside the context. The next process then sees the
    new page memory in MemAvailable. Release the lock before painting or
    encoding the pages.
    """
    sizes = list(sizes)
    total = sum(image_bytes(s, mode) for s in sizes)
    if total < SMALL_BYTES:
        yield
        return
    shape = ", ".join(f"{int(w)}x{int(h)}" for w, h in sizes[:4]) + (" ..." if len(sizes) > 4 else "")
    request = f"{shape} {mode}" if len(sizes) == 1 else f"{len(sizes)} {mode} page(s): {shape}"
    label = f"{what} ({request})"
    if _ALLOCATION_LOCK is None:
        require(total, label)
        yield
        return
    import fcntl

    with _ALLOCATION_LOCK.open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        require(total, label)
        yield


__all__ = ["OutOfImageMemory", "RESERVE_BYTES", "available_bytes", "image_bytes", "require", "reserve_images"]
