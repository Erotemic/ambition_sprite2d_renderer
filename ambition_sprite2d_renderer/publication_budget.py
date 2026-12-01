"""Use one Linux memory scope for independent publication processes."""
from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import time

_LIMIT_ENV = "AMBITION_ART_MEMORY_LIMIT_MIB"
_SCOPE = "ambition-sprite-publication.scope"
_MANAGER = (
    "org.freedesktop.systemd1", "/org/freedesktop/systemd1", "org.freedesktop.systemd1.Manager",
)
_CGROUP_MEMBERSHIP = Path("/proc/self/cgroup")
_CGROUP_ROOT = Path("/sys/fs/cgroup")


def _current_group() -> Path:
    for line in _CGROUP_MEMBERSHIP.read_text(encoding="utf8").splitlines():
        if line.startswith("0::/"):
            relative = Path(line[4:])
            group = _CGROUP_ROOT / relative
            if ".." not in relative.parts and group.is_dir():
                return group
    raise ValueError(f"{_LIMIT_ENV} requires a visible cgroup v2 hierarchy")


def _limit(group: Path) -> int | None:
    path = group / "memory.max"
    try:
        value = path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        return None
    return None if value == "max" else int(value)


def _command(*args: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(args, capture_output=True, text=True, timeout=3)
    except (FileNotFoundError, subprocess.TimeoutExpired) as error:
        raise ValueError(f"{_LIMIT_ENV} needs a running Linux systemd user manager: {error}") from error


def _check_limit(actual: int | None, expected: int) -> None:
    if actual != expected:
        active = "unlimited" if actual is None else f"{actual >> 20} MiB"
        raise ValueError(f"The sprite publication scope is {active}; {_LIMIT_ENV} requests "
                         f"{expected >> 20} MiB. Use the active limit or let those runs finish.")


def enter_budget() -> None:
    """Join the user scope before discovery. Worker processes inherit it."""
    raw = os.environ.get(_LIMIT_ENV)
    if raw is None:
        return
    try:
        limit = int(raw) << 20
        if not 0 < limit < (1 << 64) - 1:
            raise ValueError(raw)
    except ValueError:
        raise ValueError(f"{_LIMIT_ENV} needs a positive number of MiB") from None
    if sys.platform != "linux":
        raise ValueError(f"{_LIMIT_ENV} requires Linux cgroup v2")

    current = _current_group()
    manager = _command("systemctl", "--user", "show", "-P", "ControlGroup")
    if manager.returncode or not manager.stdout.startswith("/"):
        raise ValueError(f"{_LIMIT_ENV} needs a running systemd user manager: {manager.stderr.strip()}")
    destination = _CGROUP_ROOT / manager.stdout.strip().lstrip("/") / "app.slice" / _SCOPE
    if current == destination:
        _check_limit(_limit(current), limit)
        return
    for group in (current, *current.parents):
        if group == _CGROUP_ROOT:
            break
        if group not in destination.parents and _limit(group) is not None:
            raise ValueError(f"{_LIMIT_ENV} cannot move this run out of its memory group {group.name}")

    def call(method: str, signature: str, *properties: str) -> subprocess.CompletedProcess[str]:
        return _command("busctl", "--user", "call", *_MANAGER, method, signature, *properties)

    pid = str(os.getpid())
    deadline = time.monotonic() + 3
    while True:
        existing = _limit(destination)
        if existing is None:
            joined = call("StartTransientUnit", "ssa(sv)a(sa(sv))", _SCOPE, "fail", "5",
                          "PIDs", "au", "1", pid, "MemoryMax", "t", str(limit), "Slice", "s", "app.slice",
                          "Delegate", "b", "true", "CollectMode", "s", "inactive-or-failed", "0")
        else:
            _check_limit(existing, limit)
            joined = call("AttachProcessesToUnit", "ssau", _SCOPE, "", "1", pid)
        if not joined.returncode:
            break
        # Another process can start or finish the scope during this call.
        if time.monotonic() >= deadline:
            raise ValueError(f"Cannot join the sprite publication memory scope: {joined.stderr.strip()}")
        time.sleep(0.02)

    # StartTransientUnit returns when its start job is queued.
    while _current_group() != destination:
        if time.monotonic() >= deadline:
            raise ValueError("The systemd user manager did not attach the sprite publication process")
        time.sleep(0.01)
    _check_limit(_limit(destination), limit)
