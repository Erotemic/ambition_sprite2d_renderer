"""Reserve room for large pages before allocation.

A packed sheet page can be very large (a boss that packs one page per layer
reaches 15040 x 11968 RGBA, 720 MB), and a publish holds several of them at
once on top of every rendered frame. When memory runs out the kernel kills
the largest process on the machine, which need not be the renderer. So an
allocation of a page checks ``MemAvailable`` in ``/proc/meminfo``. A lock
covers the check and page initialization for the same Linux user. The next
allocation sees the memory used by the preceding allocations. The check raises
:class:`OutOfImageMemory` when the image would leave less than
:data:`RESERVE_BYTES` free. Where ``/proc/meminfo`` is absent (not Linux),
nothing is checked.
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


def image_bytes(size: Tuple[int, int], mode: str = "RGBA") -> int:
    """The bytes of a ``mode`` image of ``size`` (four a pixel for RGBA)."""
    per = {"RGBA": 4, "RGB": 3, "L": 1, "LA": 2, "1": 1}.get(mode, 4)
    return max(0, int(size[0])) * max(0, int(size[1])) * per


def require(nbytes: int, what: str) -> None:
    """Raise :class:`OutOfImageMemory` when ``nbytes`` more would leave less
    than :data:`RESERVE_BYTES` available. ``what`` says what wanted it."""
    if nbytes < SMALL_BYTES:
        return
    free = available_bytes()
    if free is None or nbytes + RESERVE_BYTES <= free:
        return
    gib = 1 << 30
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
