"""Settle the edge colours of art that is already published, without a redraw.

    python -m ambition_sprite2d_renderer.devtools.settle_published_edges [--dry-run] [--jobs N]

Art published before the packer settled faint pixels (`image_io.FAINT`) has
light dots along its outlines. This applies the same step to the published
pages, one frame at a time, and publishes the result. It draws nothing.

A full-size page becomes what a new render makes. A reduced page was made from
the unsettled one, so its softest pixels can differ from a new render by a few
levels of 255.

A bundle that was current stays current: its recipe names the new versions of
the files in `CHANGED`, and only where it named the old ones. A bundle that is
stale for another reason stays stale. A second run changes nothing. The atlases
are not touched: the next `sprites.sh` packs them again from their new parents.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
import json
from pathlib import Path
import tempfile

from PIL import Image

from ..authoring.packer import prepare_frame_for_linear_sampling
from ..image_io import configure_generated_image_reads, settle_edge_colours
from ..publication import source_files, store_root
from ..publication_store import Store, digest
from ..quality import (List_, RonParser, Struct, _iter_frame_rects, _page_for_rect, _rect_value, drawn_from_parts,
                       page_filenames)

#: Each shared file that this change touched: its digest before and after.
CHANGED: dict[str, tuple[str, str]] = {
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/authoring/packer.py": (
        "e27460abfecaa8673b67ae8addcaf4f332f157b0bb7cd4190e7c95539afc5816",
        "4f4d9a2c2421ccace9f83edd58a7431041e167e5ec242e24918927c048a43396"),
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/image_io.py": (
        "f89f9389d211f49b5cd11abbea8c562a9122a11a78f7548d1c1d182988cdb8f3",
        "a029becbe1ec92d1d66b980594b82f1bc4ba9b2d56541463e2a6b9dd32262780"),
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/publication_worker.py": (
        "9a095ee49d42615ca019272fbf1630e05affbac0edd51633e718436f37ef8082",
        "b8bff32fc39cfd74c9643f97c36c2db63af95b928570e7fb584ab64eda72a0f9"),
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/quality.py": (
        "ed028f9abb459f5b3194f969d356f4f58c212ade4d650f203fd6910577cecfe8",
        "03f0be120b13702023767d50802c7a0a81e7034c53e5ef990a115edccfd104d8"),
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/scenery_publication.py": (
        "9de60c8cd31c25c5a3ca9a15d9b9469d4ef8e1e22fe2cdf85497455c97e7e8fd",
        "7115c24858092c0492c524d94551f6150ec86c0fca6933ac32c2539a67fb23c2"),
    "tools/ambition_sprite2d_renderer/ambition_sprite2d_renderer/terrain/__main__.py": (
        "b2959f16e452f7784445f4c83e700e2f995b4f5279f6027fb8ebb34a56e01cb3",
        "ba787a15f351fba23665c7ad4ea8c9e6eff5fc5486654ed7e874362a62225201"),
}


def frames(table: Path) -> dict[str, set[tuple[int, int, int, int]]]:
    """The rectangles that a sheet or part table draws, by page name."""
    out = defaultdict(set)
    root = RonParser(table.read_text()).parse()
    if table.name.endswith("_parts.ron"):
        names = [item.value for item in root.get("pages").items]
        for part in root.get("parts").items:
            out[names[int(part.get("page").raw)]].add(tuple(int(n.raw) for n in part.get("rect").items))
        return out
    for record in root.items if isinstance(root, List_) else [root]:
        if not isinstance(record, Struct) or drawn_from_parts(record):
            continue
        names = page_filenames(record)
        for _row, _index, _record, rect in _iter_frame_rects(record):
            out[names[_page_for_rect(rect)]].add(tuple(_rect_value(rect, key) for key in "xywh"))
    return out


def settle_page(image: Image.Image, rects) -> Image.Image:
    """A copy of a page with each of its frames settled, or the whole picture
    when no table names a frame in it."""
    if not rects:
        return settle_edge_colours(image)
    page = image.copy()
    for rect in sorted(rects):
        prepare_frame_for_linear_sampling(page, rect, 1)
    return page


def settled_recipe(recipe: dict | None, now: dict[str, str]) -> dict | None:
    if not recipe or "inputs" not in recipe:
        return recipe
    inputs = {path: CHANGED[path][1] if path in CHANGED and (sha, now.get(path)) == CHANGED[path] else sha
              for path, sha in recipe["inputs"].items()}
    return {**recipe, "inputs": inputs}


def settle_bundle(store: Store, key: str, now: dict[str, str], work: Path):
    """The members of a bundle to accept, how many pages changed, and the new recipe."""
    manifest = store.bundle(key)
    root = store.root / "bundles" / key
    rows = manifest["files"]
    rects = defaultdict(set)
    for logical, row in rows.items():
        if logical.endswith(("_spritesheet.ron", "_parts.ron")) and row["role"] != "review":
            for page, found in frames(root / row["path"]).items():
                rects[(Path(logical).parent / page).as_posix()] |= found
    files, changed = {}, 0
    for index, (logical, row) in enumerate(rows.items()):
        source = root / row["path"]
        files[logical] = (source, row["role"], row["tier"])
        if not logical.endswith(".png") or row["role"] == "review":
            continue
        with Image.open(source) as opened:
            if opened.mode != "RGBA":
                continue
            image = opened.copy()
        settled = settle_page(image, rects.get(logical))
        if settled.tobytes() == image.tobytes():
            continue
        if settled.getchannel("A").tobytes() != image.getchannel("A").tobytes():
            raise ValueError(f"{logical}: the repair changed its alpha")
        path = work / f"{index}.png"
        settled.save(path)
        files[logical] = (path, row["role"], row["tier"])
        changed += 1
    return manifest, files, changed, settled_recipe(manifest["recipe"], now)


def settle_unit(root: Path, unit: str, key: str, now: dict[str, str], new: dict, digests: dict, dry_run: bool):
    """The bundle that replaces `key`, the new digest of each of its members,
    and how many pages changed. `new` and `digests` name what it draws from."""
    configure_generated_image_reads()
    store = Store(root)
    with tempfile.TemporaryDirectory(prefix="ambition-art-edges-") as temporary:
        manifest, files, changed, recipe = settle_bundle(store, key, now, Path(temporary))
        if dry_run:
            return key, {}, changed
        given = manifest.get("member_parents", {})
        # A wardrobe draws from its members, and a look from its base.
        parents = {name: new.get(name, old) for name, old in manifest["parents"].items()}
        borrowed = {logical: digests.get((logical, sha), sha) for logical, sha in given.items()}
        if not changed and (recipe, parents, borrowed) == (manifest["recipe"], manifest["parents"], given):
            return key, {}, 0
        after_key = store.accept(unit, files, recipe, parents=parents, member_parents=borrowed or None,
                                 roots=manifest.get("roots"))
        after = store.bundle(after_key)["files"]
        return after_key, {(logical, row["sha256"]): after[logical]["sha256"]
                           for logical, row in manifest["files"].items()}, changed


def settle(store: Store, *, jobs: int = 2, dry_run: bool = False) -> dict:
    selected = store.selected()
    sources = source_files()
    now = {path: digest(sources[path]) for path in CHANGED if path in sources}
    units = {unit: key for unit, key in selected["bundles"].items() if not unit.startswith("atlas:")}
    new, digests, pages = {}, {}, 0

    def depends(unit):
        manifest = store.bundle(units[unit])
        return bool(manifest["parents"] or manifest.get("member_parents"))

    later = {unit for unit in units if depends(unit)}
    with ProcessPoolExecutor(max_workers=max(1, jobs)) as pool:
        for group in (sorted(units.keys() - later), sorted(later)):
            tasks = {unit: pool.submit(settle_unit, store.root, unit, units[unit], now, new, digests, dry_run)
                     for unit in group}
            done = {unit: task.result() for unit, task in tasks.items()}
            for unit, (key, renamed, changed) in done.items():
                new[unit] = key
                digests.update(renamed)
                pages += changed
    replacements = {unit: key for unit, key in new.items() if key != units[unit]}
    if replacements and not dry_run:
        store.publish(replacements, selected, require_base=True)
    return {"bundles": len(units), "replaced": len(replacements), "pages_changed": pages}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--dry-run", action="store_true", help="count the pages that would change")
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args(argv)
    print(json.dumps(settle(Store(store_root()), jobs=args.jobs, dry_run=args.dry_run)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
