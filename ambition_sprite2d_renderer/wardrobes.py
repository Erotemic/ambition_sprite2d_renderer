"""Publish the part tables that characters on one body share.

A resident file names its body in ``game.wardrobe`` (``data/wardrobes.yaml``).
The bundle of such a character holds its full part table as a ``member``: it
is kept, and not published. This stage reads those tables and publishes, for
each wardrobe, the shared table ``wardrobe_<name>`` and the small table of each
character (``authoring/part_wardrobe.py``), in every quality tier.

Characters that are one body and are not residents are in ``SHARED_BODIES``.
Those in ``PAINTED_BODIES`` have it in other paint: their finished pictures are
first split into neutral art, a mask and the colours of each
(``authoring/part_paint.py``).
"""

from __future__ import annotations

import re
import shutil
import sys
import tempfile
from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from .publication_store import TIERS, digest

RESIDENTS = Path(__file__).with_name("data") / "townsfolk"
#: The characters that are one body, each in its own paint.
PAINTED_BODIES = {
    "frontier_loco": ["frontier_loco_anthony_thracite", "frontier_loco_contrary_mary",
                      "frontier_loco_georgie_porter", "frontier_loco_humpty_dumper", "frontier_loco_jack_nimble",
                      "frontier_loco_miss_muffler", "frontier_loco_tomas", "frontier_loco_wee_willie_clinker"],
}
#: The characters that are one body, in the same paint, with other clothes.
SHARED_BODIES = {
    "bob": ["bob_01_puppet", "bob_02_tailored", "bob_03_satchel", "bob_04_wrench"],
    "mara": ["mara_elara", "mara_vance", "mara_voss", "mara_warden"],
}
#: The role of a bundle member that only this stage reads.
MEMBER_ROLE = "member"
#: The code that decides what a wardrobe holds.
CODE = ("/wardrobes.py", "/authoring/part_wardrobe.py", "/authoring/part_paint.py", "/authoring/part_flipbook.py", "/authoring/packer.py",
        "/authoring/rectangle_layout.py", "/quality.py")


def target_name(wardrobe: str) -> str:
    return f"wardrobe_{wardrobe}"


def members(residents: Path = RESIDENTS) -> dict[str, list[str]]:
    """The targets of each wardrobe."""
    found = defaultdict(list)
    if residents == RESIDENTS:
        found.update({name: list(targets) for name, targets in (SHARED_BODIES | PAINTED_BODIES).items()})
    for path in sorted(residents.glob("*.chargen.yaml")):
        text = path.read_text(encoding="utf8")
        _spec, _, game = text.partition("\ngame:\n")
        if match := re.search(r"^  wardrobe: *([a-z0-9_]+) *$", game, re.MULTILINE):
            found[match[1]].append(path.name.removesuffix(".chargen.yaml"))
    return dict(found)


def is_member_table(logical: str, target: str) -> bool:
    """Whether ``logical`` is the part table of ``target``, or one of its pages."""
    return re.fullmatch(rf"{re.escape(target)}_parts(_\d+)?\.(ron|png)", Path(logical).name) is not None


def build(store, bundles: dict, sources: dict, chain: dict, *, mode, state_of, hashes=None, requested=None) -> tuple[dict, dict]:
    """``(bundles, failed)``: the bundle of each wardrobe, new or kept, and the
    error of each wardrobe that could not be made. ``state_of`` is
    ``publication.recipe_state``.

    ``requested``: the targets that a build named. A wardrobe that has none of
    them, and the same members as before, is kept: a build of one character
    does not make the wardrobes of the others again."""

    inputs = {name: digest(path) for name, path in sources.items() if name.endswith(CODE)}
    recipe = {"inputs": inputs, "listings": {}, "toolchain": chain, "quality": True}
    result, failed = {}, {}
    for wardrobe, targets in members().items():
        unit = "wardrobe:" + wardrobe
        parents = {}
        for target in targets:
            key = bundles.get("target:" + target)
            # A bundle from before the resident had this body publishes its own table.
            if key and any(row["role"] == MEMBER_ROLE for row in store.bundle(key)["files"].values()):
                parents["target:" + target] = key
        if not parents:
            continue
        key = bundles.get(unit)
        if key and store.bundle(key)["parents"] == parents and not store.integrity(key, hashes=hashes):
            state, _reasons = state_of(store.bundle(key)["recipe"], sources, chain)
            # ``CODE`` belongs to no wardrobe: a change of it is shared.
            if (requested and not set(targets) & set(requested)) or not mode.includes(state, "shared" if state == "stale" else "direct"):
                result[unit] = key
                continue
        with tempfile.TemporaryDirectory(prefix="ambition-art-wardrobe-") as temporary:
            try:
                files = _products(store, target_name(wardrobe), parents, Path(temporary))
            except (ValueError, OSError) as error:
                failed[wardrobe] = str(error)
                continue
            result[unit] = store.accept(unit, files, recipe, parents=parents)
    return result, failed


def without_members(store, bundles: dict) -> set[str]:
    """The wardrobes in ``bundles`` that no character uses now. Each character
    that such a wardrobe was made of has a part table of its own, or is not
    published. While the wardrobe is selected, that table has two owners."""
    used = members()
    result = set()
    for unit, key in bundles.items():
        if not unit.startswith("wardrobe:") or unit.removeprefix("wardrobe:") in used:
            continue
        waits = [parent for parent in store.bundle(key)["parents"] if parent in bundles
                 and any(row["role"] == MEMBER_ROLE for row in store.bundle(bundles[parent])["files"].values())]
        if not waits:
            result.add(unit)
    return result


def _products(store, name: str, parents: dict, work: Path) -> dict:
    from .authoring.part_flipbook import REALIZE_PARTS, PartFlipbook
    from .authoring.part_wardrobe import share
    from .quality import VARIANTS, build_parts_variant

    full = TIERS["full"]
    tables, folder, sheets = {}, {}, {}
    for unit, key in parents.items():
        target = unit.removeprefix("target:")
        given = work / "given" / target
        given.mkdir(parents=True)
        for logical, row in store.bundle(key)["files"].items():
            source = store.root / "bundles" / key / row["path"]
            if row["role"] == MEMBER_ROLE:
                shutil.copyfile(source, given / Path(logical).name)
                if logical.endswith("_parts.ron"):
                    folder[target] = Path(logical).parent
            elif logical.startswith(full + "/") and Path(logical).name == f"{target}_spritesheet.ron":
                sheets[target] = source
        tables[target] = PartFlipbook.from_published(given / f"{target}_parts.ron")
        # Only a table drawn from parts can share them. A person a few draws
        # over the budget for one body is still cheaper shared than painted.
        tables[target].realize = REALIZE_PARTS
    if len(set(folder.values())) != 1:
        raise ValueError(f"{name}: its characters are published in different directories: {sorted(map(str, set(folder.values())))}")
    below = next(iter(folder.values())).relative_to(full)

    if len(tables) > 1:
        whole = tables
        if name.removeprefix("wardrobe_") in PAINTED_BODIES:
            from .authoring.part_paint import painted
            tables, paints = painted(tables)
            tables = {who: replace(table, paints=paints[who]) for who, table in tables.items()}
        shared, people = share(name, tables)
        kept = [shared, *people.values()]
        texels, draws = (100 * sum(map(of, kept)) / sum(map(of, whole.values())) for of in (PartFlipbook.tight_texels, PartFlipbook.draw_count))
        print(f"art: {name}: {len(people)} characters keep {texels:.0f}% of their texels and {draws:.0f}% of their draws",
              file=sys.stderr, flush=True)
        sheets[name] = next(iter(sheets.values()))
        published = {name: shared, **people}
    else:
        published = tables
    files = {}
    for target, table in published.items():
        out = work / "full" / target
        for path in table.write(out).values():
            files[(Path(full) / below / path.name).as_posix()] = (path, "runtime", "full")
        for variant in VARIANTS:
            tier = {"0_5x": "half", "0_25x": "quarter", "potato": "potato"}[variant.suffix]
            dest = work / tier / target
            build_parts_variant(out / f"{target}_parts.ron", dest / f"{target}_parts.ron", variant, sheet_ron=sheets[target])
            for path in dest.iterdir():
                files[(Path(TIERS[tier]) / below / path.name).as_posix()] = (path, "runtime", tier)
    return files


__all__ = ["MEMBER_ROLE", "build", "is_member_table", "members", "target_name"]
