"""Which review files a bundle keeps, and in what form.

The art inspector is the place to review art. It draws the animations from the
published parts, and it also shows two review files of a target: the still
image (`*_canonical.webp`) and the vector design (`*.svgz`). A rig, a mirrored
copy, a labeled sheet and a debug sheet stay in the render directory. To get a
full sheet to look at, use `sprites.sh --reference`.
"""
from __future__ import annotations

import gzip
import os
from pathlib import Path
import shutil
import tempfile

#: A copy of data that the renderer's own sources hold, or a picture for no reader.
DROPPED = ("_preview_labeled.png", "_debug.png", ".rig.json", ".chargen.json",
           ".mirrored.svg", ".projected.svg", ".transform.svg", ".rig.svg")
STILLS = ("_canonical_transparent.png", "_canonical.png")
STILL_QUALITY = 90


def kept_name(name: str, names) -> str | None:
    """The name that review file ``name`` has in a bundle, or None when the
    bundle does not keep it. ``names`` are all the review files beside it."""
    if name.endswith(DROPPED):
        return None
    if name.endswith("_canonical_transparent.png"):
        return name.removesuffix("_transparent.png") + ".webp"
    if name.endswith("_canonical.png"):
        # The same still on a plain ground.
        clear = name.removesuffix(".png") + "_transparent.png"
        return None if clear in names else name.removesuffix(".png") + ".webp"
    if name.endswith(".svg"):
        # A drawing in a subdirectory is a layer of the one beside the sheet.
        return None if "/" in name else name + "z"
    return name


def write(source: Path, target: Path) -> None:
    """Write ``source`` to ``target`` in the form that the target's name asks for."""
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.suffix == ".webp" and source.suffix != ".webp":
        from PIL import Image
        with Image.open(source) as image:
            image.convert("RGBA").save(target, "WEBP", quality=STILL_QUALITY, method=4)
    elif target.suffix == ".svgz" and source.suffix != ".svgz":
        # No time and no name in the header: the same drawing gives the same bytes.
        target.write_bytes(gzip.compress(source.read_bytes(), 9, mtime=0))
    elif source != target:
        shutil.copyfile(source, target)


def compact(rendered: Path, out: Path, keep: set[Path]) -> dict[Path, tuple[str, Path]]:
    """The review files of a render directory in their published form: each
    source that a bundle keeps, its name there, and the file to publish. A file
    in a new form goes to ``out``. The render directory does not change: the
    other forms of a character read its rigs and its still. ``keep`` are the
    resolved paths of the runtime files."""
    files = {path.relative_to(rendered).as_posix(): path for path in sorted(rendered.rglob("*"))
             if path.is_file() and path.resolve() not in keep}
    found = {}
    for name, path in files.items():
        kept = kept_name(name, files)
        if kept is None:
            continue
        if kept != name:
            write(path, out / kept)
        found[path] = (kept, path if kept == name else out / kept)
    return found


def _rows(manifest: dict) -> dict[str, str | None]:
    """Each review file of a bundle whose name changes, and its new name."""
    names = {logical.removeprefix("review/") for logical, row in manifest["files"].items() if row["role"] == "review"}
    return {f"review/{name}": kept and f"review/{kept}" for name in names if (kept := kept_name(name, names)) != name}


def compact_bundle(store, key: str, parents: dict[str, str]) -> str:
    """Make the compact form of a bundle and return its key. The runtime files
    are linked, and not read or changed. ``parents`` maps the keys of bundles
    that are compact now."""
    from .publication_store import digest, identity, relative, write_json

    manifest = store.bundle(key, cache=False)
    changes = _rows(manifest)
    linked = {unit: parents.get(parent, parent) for unit, parent in manifest["parents"].items()}
    if not changes and linked == manifest["parents"]:
        return key
    bundles = store.root / "bundles"
    old = bundles / key
    with tempfile.TemporaryDirectory(dir=bundles, prefix=".bundle-") as temporary:
        staging = Path(temporary)
        files = {}
        for logical, row in manifest["files"].items():
            name = changes.get(logical, logical)
            if name is None:
                continue
            source, row = old / row["path"], dict(row)
            if name != logical:
                row["path"] = relative(f"review/{row['tier']}/{name.removeprefix('review/')}")
            target = staging / row["path"]
            if name != logical:
                write(source, target)
                row.update(sha256=digest(target), bytes=target.stat().st_size)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                if source.is_symlink():
                    target.symlink_to(os.readlink(source))
                else:
                    os.link(source, target)
            files[name] = row
        manifest.update(files=dict(sorted(files.items())), parents=linked)
        recipe = manifest["recipe"] or {}
        if "forms" in recipe:
            recipe["forms"] = {form: sorted(name for old_name in names if (name := changes.get(old_name, old_name)))
                               for form, names in recipe["forms"].items()}
        if "sheet" in recipe:
            sheet = recipe["sheet"]["members"]
            recipe["sheet"]["members"] = {
                (local if name == logical else name.removeprefix("review/")): name
                for local, logical in sheet.items() if (name := changes.get(logical, logical))}
        new = identity(manifest)
        if not (bundles / new).exists():
            write_json(staging / "manifest.json", manifest)
            staging.rename(bundles / new)
            staging.mkdir()  # for the cleanup of the temporary directory
    return new


def compact_selected(store) -> dict[str, int]:
    """Select the compact form of each selected bundle. A bundle comes after its parents."""
    selected = store.selected()
    new: dict[str, str] = {}
    by_key = {key: unit for unit, key in selected["bundles"].items()}

    def visit(key):
        if key not in new:
            for parent in store.bundle(key)["parents"].values():
                if parent in by_key:
                    visit(parent)
            new[key] = compact_bundle(store, key, new)

    for n, key in enumerate(selected["bundles"].values()):
        visit(key)
        if n % 1000 == 999:
            print(f"art: {n + 1} of {len(by_key)} bundles are compact", flush=True)
    changed = {unit: new[key] for unit, key in selected["bundles"].items() if new[key] != key}
    store.publish(changed, selected)
    return {"bundles": len(by_key), "changed": len(changed)}
