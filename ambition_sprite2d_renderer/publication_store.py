"""Immutable art bundles and one atomic publication selection."""
from __future__ import annotations

from collections import OrderedDict
import fcntl
import sys
import errno
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from threading import Lock

SCHEMA = "ambition.art_publication.v1"
BUNDLE_SCHEMA = "ambition.art_bundle.v1"
TIERS = {tier: f"sprites/{tier}" for tier in ("full", "half", "quarter", "potato")}
MANAGED_ROOTS = ("sprites", "sprite_packs")


def sprite_dir(tier: str = "full") -> str:
    return TIERS[tier]


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        value = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(block)
        return value.hexdigest()


def copy_digest(source: Path, target: Path) -> tuple[str, int]:
    """Copy `source` to `target` and return the digest and size of the bytes
    copied: one read of the source, and the digest is of exactly what was
    written."""
    value, size = hashlib.sha256(), 0
    with source.open("rb") as reader, target.open("wb") as writer:
        for block in iter(lambda: reader.read(1024 * 1024), b""):
            value.update(block)
            writer.write(block)
            size += len(block)
    return value.hexdigest(), size


def identity(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def changed_members(expected: dict[str, str], files: dict) -> list[str]:
    """Find inputs whose logical paths no longer select the recorded bytes."""
    return [logical for logical, sha256 in expected.items() if files.get(logical, {}).get("sha256") != sha256]


def relative(value: str) -> str:
    """Validate a canonical relative POSIX path."""
    if isinstance(value, str) and "\\" not in value:
        parts = value.split("/")
        if "" not in parts and ".." not in parts and ("." not in parts or value == "."):
            return value
    raise ValueError(f"Invalid artifact path: {value!r}")


def write_json(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(dir=path.parent, prefix=".write-")
    try:
        with os.fdopen(fd, "w") as stream:
            json.dump(value, stream, sort_keys=True, indent=1)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


# Keep only a small working set of verified manifest text. A history scan must
# not fill this cache. A manifest larger than the limit is not cached.
MANIFEST_CACHE_BYTES = 16 * 1024 * 1024
MANIFEST_CACHE_ENTRIES = 128


class Store:
    def __init__(self, root: Path, *, manifest_cache_bytes: int = MANIFEST_CACHE_BYTES):
        self.root = Path(root)
        self._cache_limit = max(0, manifest_cache_bytes)
        self._cache_bytes = 0
        self._bundles: OrderedDict[str, str] = OrderedDict()
        self._cache_lock = Lock()

    def selected(self, *, verify_identity: bool = True) -> dict:
        """The selection. A reader that only resolves files passes
        `verify_identity=False`: a stale recorded identity is a freshness
        question, while unsafe member paths refuse either way."""
        path = self.root / "published.json"
        if not path.exists():
            return {"schema": SCHEMA, "generation": None, "bundles": {}, "files": {}}
        value = json.loads(path.read_text())
        if value.get("schema") != SCHEMA:
            raise ValueError(f"Unsupported publication: {path}")
        if verify_identity and value.get("generation") != identity({name: item for name, item in value.items() if name != "generation"}):
            raise ValueError(f"Invalid publication identity: {path}")
        for logical, item in value["files"].items():
            relative(logical)
            relative(item["path"])
        return value

    def bundle(self, key: str, *, cache: bool = True) -> dict:
        """Read and verify a manifest. Return a fresh dictionary to each caller."""
        if cache:
            with self._cache_lock:
                text = self._bundles.get(key)
                if text is not None:
                    self._bundles.move_to_end(key)
            if text is not None:
                return json.loads(text)
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("Invalid bundle identity")
        text = (self.root / "bundles" / key / "manifest.json").read_text()
        value = json.loads(text)
        if value.get("schema") != BUNDLE_SCHEMA or identity(value) != key:
            raise ValueError(f"Invalid bundle manifest: {key}")
        size = sys.getsizeof(text)
        if cache and size <= self._cache_limit:
            with self._cache_lock:
                # Another worker can have read this bundle during the file read.
                previous = self._bundles.pop(key, None)
                if previous is not None:
                    self._cache_bytes -= sys.getsizeof(previous)
                while self._bundles and (self._cache_bytes + size > self._cache_limit
                                         or len(self._bundles) >= MANIFEST_CACHE_ENTRIES):
                    _, old = self._bundles.popitem(last=False)
                    self._cache_bytes -= sys.getsizeof(old)
                self._bundles[key] = text
                self._cache_bytes += size
        return value

    def historical_keys(self):
        """List immutable bundle IDs in the historical selection order.

        Keep only names, not manifests. Temporary accept directories are not
        bundles. An incomplete or invalid manifest is rejected at read time.
        """
        directory = self.root / "bundles"
        if directory.is_dir():
            yield from sorted(path.name for path in directory.iterdir()
                              if len(path.name) == 64 and all(c in "0123456789abcdef" for c in path.name))

    def history_unit_hint(self, key: str) -> str | None:
        """Read the unit at the end of a manifest written by `write_json`.

        Use keys from `historical_keys`. Return no hint for a different
        layout. Call `bundle` to verify a candidate before use.
        """
        with (self.root / "bundles" / key / "manifest.json").open("rb") as stream:
            end = stream.seek(0, os.SEEK_END)
            stream.seek(max(0, end - 1024))
            tail = stream.read()
        prefix = b' "unit": '
        lines = tail.split(b"\n")
        if len(lines) < 4 or lines[-2:] != [b"}", b""] or not lines[-3].startswith(prefix):
            return None
        try:
            unit = json.loads(lines[-3][len(prefix):])
        except (ValueError, UnicodeError):
            return None
        return unit if isinstance(unit, str) else None

    def accept(self, unit: str, files: dict[str, tuple[Path, str, str]], recipe: dict | None,
               *, parents: dict[str, str] | None = None, member_parents: dict[str, str] | None = None,
               roots: list[str] | None = None) -> str:
        """Accept only the exact members supplied by a completed producer."""
        if not files:
            raise ValueError(f"Empty bundle: {unit}")
        destinations = {}
        for logical, (source, role, tier) in sorted(files.items()):
            relative(logical)
            if not source.is_file():
                raise ValueError(f"Missing bundle member: {unit}: {source}")
            destinations[logical] = relative(f"{role}/{tier}/{logical.removeprefix('review/') if role == 'review' else logical}")
        bundles = self.root / "bundles"
        bundles.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=bundles, prefix=".bundle-") as temporary:
            staging = Path(temporary)
            # One pass: each member is read once, and its recorded digest is of
            # the bytes this bundle holds.
            rows = {}
            for logical, (source, role, tier) in sorted(files.items()):
                target = staging / destinations[logical]
                target.parent.mkdir(parents=True, exist_ok=True)
                sha256, size = copy_digest(source, target)
                if role == "runtime" and logical.endswith(".png"):
                    self._link_png(target, sha256, target)
                rows[logical] = {"path": destinations[logical], "sha256": sha256, "bytes": size, "role": role, "tier": tier}
            manifest = {"schema": BUNDLE_SCHEMA, "unit": unit, "recipe": recipe, "parents": parents or {}, "files": rows}
            if member_parents:
                manifest["member_parents"] = {relative(logical): sha256 for logical, sha256 in member_parents.items()}
            if roots is not None:
                manifest["roots"] = sorted({relative(root) for root in roots})
            key = identity(manifest)
            destination = bundles / key
            if destination.is_symlink():
                if self.integrity(key):
                    raise ValueError(f"Incomplete linked bundle: {unit}")
                return key
            write_json(staging / "manifest.json", manifest)
            try:
                staging.rename(destination)
            except OSError as error:
                if error.errno not in (errno.EEXIST, errno.ENOTEMPTY):
                    raise
                # The staged bytes match this bundle's recorded digests.
                # Replace each damaged member atomically at its existing path.
                defects = {defect["path"] for defect in self.integrity(key, deep=True)}
                for logical, row in rows.items():
                    member = row["path"]
                    target = destination / member
                    staged = staging / member
                    if logical in defects or (staged.is_symlink() and not target.is_symlink()):
                        target.parent.mkdir(parents=True, exist_ok=True)
                        staged.replace(target)
        return key

    def _png_payload(self, sha256: str) -> Path:
        if len(sha256) != 64 or any(char not in "0123456789abcdef" for char in sha256):
            raise ValueError(f"Invalid PNG digest: {sha256!r}")
        return self.root / "objects" / f"{sha256}.png"

    def _link_png(self, staged: Path, sha256: str, member: Path) -> None:
        payload = self._png_payload(sha256)
        payload.parent.mkdir(exist_ok=True)
        # The new file has the specified digest. One replacement also repairs
        # all existing links to that digest.
        staged.replace(payload)
        staged.symlink_to(os.path.relpath(payload, member.parent))

    def share_selected_pngs(self) -> dict[str, int]:
        """Move repeated PNGs to shared storage. Keep bundle and selection IDs."""
        root = self.root.resolve()
        groups: dict[str, set[Path]] = {}
        for logical, row in self.selected()["files"].items():
            if logical.endswith(".png"):
                groups.setdefault(row["sha256"], set()).add(self.root / row["path"])
        linked = 0
        for sha256, members in groups.items():
            if len(members) < 2:
                continue
            payload = self._png_payload(sha256)
            for member in sorted(members):
                if not member.parent.resolve().is_relative_to(root):
                    continue
                link = Path(os.path.relpath(payload, member.parent))
                if member.is_symlink() and member.readlink() == link and payload.is_file():
                    continue
                with tempfile.TemporaryDirectory(dir=member.parent, prefix=".share-png-") as temporary:
                    staged = Path(temporary) / "member"
                    actual, _ = copy_digest(member, staged)
                    if actual != sha256:
                        raise ValueError(f"Selected PNG differs from its published digest: {member}")
                    self._link_png(staged, sha256, member)
                    staged.replace(member)
                    linked += 1
        return {"linked": linked}

    def integrity(self, key: str, *, deep: bool = False, hashes=None) -> list[dict]:
        """The members of a bundle that are absent.

        Only ``deep`` reads each picture again to compare its digest. Do not use
        it to select work: for the whole cast it read 8 GB before the first
        sprite was drawn. It is for `audit`, and for a bundle under repair."""
        return self._integrity(key, self.bundle(key), deep=deep, hashes=hashes)

    def _integrity(self, key: str, manifest: dict, *, deep: bool = False, hashes=None) -> list[dict]:
        """Check members of a manifest that the caller has already verified."""
        defects = []
        for logical, item in manifest["files"].items():
            path = self.root / "bundles" / key / relative(item["path"])
            if deep and hashes is not None:
                # The digest cache stats the file once; None means it is not a readable file.
                found = hashes.file(path)
                if found is None:
                    defects.append({"code": "missing", "path": logical})
                elif found != item["sha256"]:
                    defects.append({"code": "changed-output", "path": logical})
            elif not path.is_file():
                defects.append({"code": "missing", "path": logical})
            elif deep and digest(path) != item["sha256"]:
                defects.append({"code": "changed-output", "path": logical})
        return defects

    def audit(self, *, hashes=None) -> dict[str, list[dict]]:
        """Read every member of every selected bundle against its recorded
        digest: the deep check that selection does not make. For a release or
        a doubt, not for each publication."""
        return {unit: defects for unit, key in sorted(self.selected()["bundles"].items())
                if (defects := self.integrity(key, deep=True, hashes=hashes))}

    def publish(self, replacements: dict[str, str], base, *, replace: bool = False, only_missing=False,
                refresh_units=(), observe=None, require_base=False) -> dict:
        """Select ``replacements`` and return the new selection.

        ``base`` is the selection the caller planned against: the selection
        itself, or only its generation. Builds and publications do not wait on
        each other. When another publication moved the selection after the
        caller planned, the caller's CHANGES are merged onto the newer
        selection: each unit the caller added, replaced or removed relative to
        its base. A unit that both changed is the caller's (the last writer
        wins per unit). With only a generation, the changes are
        ``replacements``.

        ``only_missing`` keeps accepted units and paths under the publication
        lock. A concurrent publisher's products are kept too.
        ``refresh_units`` can replace derived indexes when new units are added.
        Use ``require_base`` for a cut that changes the complete path layout.
        ``observe`` receives the selections before and after a successful cut,
        while the publication lock still holds.

        Selection reads accepted manifests: a bundle that this publication
        newly selects must have its members present, and one already selected
        is not looked at again. Payload digests are `audit`'s.

        A bundle whose recorded parent is not the selected one is still
        selected. It is listed in ``stale`` with its reason, so a status query
        reports it and the next build of that unit replaces it.
        A member dependency follows a logical path and digest across bundles.
        New selections must satisfy member dependencies at this cut.
        """
        self.root.mkdir(parents=True, exist_ok=True)
        with (self.root / ".publish.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            previous = self.selected()
            if only_missing:
                replacements = {unit: key for unit, key in replacements.items()
                                if unit in refresh_units or (unit not in previous['bundles'] and not any(
                                    item['role'] == 'runtime' and logical in previous['files']
                                    for logical, item in self.bundle(key)['files'].items()))}
                replace = False
            planned = base.get("generation") if isinstance(base, dict) else base
            if previous["generation"] != planned:
                if require_base:
                    raise ValueError("Publication changed during the layout migration")
                before = base.get("bundles", {}) if isinstance(base, dict) else {}
                changed = {unit: key for unit, key in replacements.items() if before.get(unit) != key}
                removed = set(before) - set(replacements) if replace and isinstance(base, dict) else set()
                bundles = {unit: key for unit, key in previous["bundles"].items() if unit not in removed} | changed
                print(f"publication: another publication moved the selection; merged {len(changed)} changed and "
                      f"{len(removed)} removed unit(s) onto it", file=sys.stderr)
            else:
                bundles = dict(replacements) if replace else previous["bundles"] | replacements
            if previous["generation"] is not None and "roots" in previous and bundles == previous["bundles"]:
                if observe is not None:
                    observe(previous, previous)
                return previous
            files = {}
            stale: dict[str, list[str]] = {}
            member_parents = {}
            managed_roots = set(MANAGED_ROOTS)
            for unit, key in sorted(bundles.items()):
                manifest = self.bundle(key)
                if manifest["unit"] != unit:
                    raise ValueError(f"Bundle owner mismatch: {unit}")
                if previous["bundles"].get(unit) != key and self.integrity(key, deep=False):
                    raise ValueError(f"Incomplete bundle: {unit}")
                for parent, expected in manifest["parents"].items():
                    if bundles.get(parent) != expected:
                        stale.setdefault(unit, []).append(f"parent {parent} is not the one it was built from")
                if parents := manifest.get("member_parents"):
                    member_parents[unit] = parents
                managed_roots.update(manifest.get("roots", [logical.split("/", 1)[0] for logical, item in manifest["files"].items() if item["role"] == "runtime"]))
                for logical, item in manifest["files"].items():
                    if item["role"] != "runtime":
                        continue
                    if logical in files:
                        raise ValueError(f"Two producers own {logical}")
                    files[logical] = dict(item, unit=unit, bundle=key, path=f"bundles/{key}/{item['path']}")
            for unit, parents in member_parents.items():
                changed = changed_members(parents, files)
                if changed:
                    reasons = [f"source member {logical} changed" for logical in changed]
                    if bundles[unit] != previous["bundles"].get(unit):
                        raise ValueError(f"Cannot select {unit}: {'; '.join(reasons)}")
                    stale.setdefault(unit, []).extend(reasons)
            roots = sorted(managed_roots)
            selection = {"schema": SCHEMA, "bundles": bundles, "files": files, "roots": roots}
            if stale:
                selection["stale"] = stale
                for unit, reasons in sorted(stale.items()):
                    print(f"publication: {unit} is stale: {'; '.join(reasons)}", file=sys.stderr)
            selection["generation"] = identity(selection)
            write_json(self.root / "published.json", selection)
            if observe is not None:
                observe(previous, selection)
            return selection

    def paths(self) -> dict[str, Path]:
        return {name: self.root / item["path"] for name, item in self.selected()["files"].items()}
