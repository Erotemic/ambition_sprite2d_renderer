"""Report publication storage and collect unused bundles in an offline store."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import time

from .publication_store import Store, identity

DAY = 86400


def _roots(store, selected, history=True):
    if not selected["generation"] or not selected["bundles"]:
        raise ValueError("The store needs a nonempty publication before cleanup")
    keep = dict.fromkeys(selected["bundles"].values(), "selected")
    root = store.root
    snapshots = root / ".sync-selections"
    if history and snapshots.exists():
        for path in snapshots.iterdir():
            if path.suffix != ".json":
                continue
            snapshot = json.loads(path.read_text())
            if snapshot.pop("generation") != path.stem or identity(snapshot) != path.stem:
                raise ValueError(f"Invalid saved selection: {path}")
            for key in snapshot["bundles"].values():
                keep.setdefault(key, "rollback")
    pins = root / "pins.json"
    if pins.exists():
        for name, keys in json.loads(pins.read_text()).items():
            if not isinstance(keys, list) or not keys:
                raise ValueError(f"Expected a list of bundle IDs for pin {name}")
            for key in keys:
                keep.setdefault(key, f"pin {name}")
    return keep


def _allocated(path):
    # Count a shared object once, at its own path. Do not follow member links.
    size = path.lstat().st_blocks * 512
    with os.scandir(path) as entries:
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                size += _allocated(Path(entry.path))
            else:
                stat = entry.stat(follow_symlinks=False)
                if stat.st_nlink == 1:
                    size += stat.st_blocks * 512
    return size


def _plan(store, days, history=True):
    root = store.root
    bundles = root / "bundles"
    objects = root / "objects"
    if bundles.is_symlink() or objects.is_symlink():
        raise ValueError("Run cleanup at the store that owns the bundles and objects")
    selected = store.selected()
    keep = _roots(store, selected, history)
    now = time.time()
    cutoff = now - days * DAY
    previous = {}
    rows = {}
    dependencies = {}
    payloads = {}

    def inspect(key):
        path = bundles / key
        if path.is_symlink():
            raise ValueError(f"Cannot collect a linked bundle: {path}")
        manifest = store.bundle(key, cache=False)
        payload = {item["sha256"] for name, item in manifest["files"].items() if name.endswith(".png")}
        return (key, manifest["unit"], (path / "manifest.json").stat().st_mtime,
                list(manifest["parents"].values()), payload, _allocated(path))

    with ThreadPoolExecutor(6) as pool:
        for key, unit, modified, parents, pngs, size in pool.map(inspect, store.historical_keys()):
            dependencies[key] = parents
            payloads[key] = pngs
            rows[key] = dict(unit=unit, bytes=size, age_days=round((now - modified) / DAY, 2))
            if modified >= cutoff:
                keep.setdefault(key, "recent")
            current = selected["bundles"].get(unit)
            if current and key != current:
                previous[unit] = max(previous.get(unit, (0, "")), (modified, key))

    for _, key in previous.values() if history else ():
        keep.setdefault(key, "alternate")
    pending = list(keep)
    used = set()
    while pending:
        key = pending.pop()
        if key not in rows:
            raise ValueError(f"Missing {keep[key]} bundle: {key}")
        used.update(payloads[key])
        for parent in dependencies[key]:
            if parent not in keep:
                keep[parent] = "parent"
                pending.append(parent)

    for key, row in rows.items():
        row["reason"] = keep.get(key, "unused")
    files = {}
    if objects.is_dir():
        for path in objects.iterdir():
            if not re.fullmatch(r"[0-9a-f]{64}\.png", path.name) or path.is_symlink() or not path.is_file():
                continue
            stat = path.stat()
            reason = "referenced" if path.stem in used else "recent" if stat.st_mtime >= cutoff else "unused"
            files[path.name] = dict(bytes=stat.st_blocks * 512 if stat.st_nlink == 1 else 0,
                                    age_days=round((now - stat.st_mtime) / DAY, 2), reason=reason)
    return rows, files


def collect(store: Store, *, apply=False, days=7, history=True):
    """Stop readers and producers before deletion. Locks only cover sync and selection.

    Without ``history``, keep neither the previous bundle of each unit nor the
    selections that a sync saved: git and a build can make them again."""
    if days < 0:
        raise ValueError("The grace period cannot be negative")
    root = store.root
    with ExitStack() as stack:
        if apply:
            for name in (".sync.lock", ".publish.lock"):
                lock = stack.enter_context((root / name).open("a"))
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        rows, files = _plan(store, days, history)
        if apply and not history:
            # Their bundles go, so they can restore nothing.
            shutil.rmtree(root / ".sync-selections", ignore_errors=True)
        summary = {}
        for kind, items in (("bundles", rows), ("objects", files)):
            counts = Counter()
            sizes = Counter()
            for key, row in items.items():
                reason = row["reason"]
                counts[reason] += 1
                sizes[reason] += row["bytes"]
                if apply and reason == "unused":
                    path = root / kind / key
                    if kind == "bundles":
                        shutil.rmtree(path)
                    else:
                        path.unlink()
            summary[kind] = dict(counts=dict(counts), bytes=dict(sizes))
        return dict(store=str(root), applied=apply, grace_days=days, summary=summary, bundles=rows, objects=files)
