"""Measure how far each published character is from the bold cartoon look.

    .venv/bin/python scripts/rank_style.py OUT_DIR

This reads the published art and the maps, and changes neither. It writes
``measures.json`` (one record for each catalog character) and the idle stills
that it measured (``stills/<character id>.png``). The numbers put characters
in an order for a person to look at. They do not decide that a drawing is
wrong: a dark costume reads as thick ink, and a ghost has no line on purpose.

``ink``    width of the dark line at the edge of the figure, as a share of the
           figure's height
``soft``   share of the inside that is a gradient, not a flat tone or an edge
``colour`` mean saturation of the inside
``placed`` how many times the maps place the character (galleries and test
           rooms do not count)
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from ambition_sprite2d_renderer.authoring.part_flipbook import PartFlipbook
from ambition_sprite2d_renderer.authoring.part_wardrobe import joined
from ambition_sprite2d_renderer.core.equivalence import parse_ron
from ambition_sprite2d_renderer.published_frames import PublishedFrames

REPO = Path(__file__).resolve().parents[3]
STORE = REPO / "game/ambition_content_library/generated/art_publication"
CAST = REPO / "game/ambition_content/assets/data/characters"
WORLDS = REPO / "game/ambition_map_assets/ambition_content/worlds"
#: Worlds that show characters, but that are not part of the adventure.
GALLERIES = {"hall_of_characters", "hall_of_bosses", "legacy_rooms", "sandbox", "museum"}
HEIGHT = 320


@lru_cache(maxsize=1)
def files():
    return json.loads((STORE / "published.json").read_text())["files"]


def published(logical: str) -> Path:
    return STORE / files()[logical]["path"]


def _page(name: str) -> Path:
    return published(f"sprites/full/{Path(name).name}")


def _idle_only(text: str) -> str:
    """A part table with one clip and no pose data. The other clips are most
    of its text, and to parse them takes most of the time."""
    start = text.find("\n    clips: {")
    clip = re.search(r'\n        "idle": \(', text[start:]) if start > 0 else None
    if clip is None:
        return text
    at = start + clip.start()
    end = at + 5 + re.search(r'\n        "[^"\n]+": \(|\n    \}', text[at + 5:]).start()
    close = text.index("\n    }", end)
    text = text[:start] + "\n    clips: {" + text[at:end] + text[close:]
    return re.sub(r"\n    (track_parents|pose_tracks): (\{[^\n]*\}|\[[^\n]*\]),(?=\n)", "", text)


@lru_cache(maxsize=4)
def table(target: str) -> PartFlipbook:
    whole = published(f"sprites/full/{target}_parts.ron")
    with tempfile.NamedTemporaryFile("w", suffix="_parts.ron") as short:
        short.write(_idle_only(whole.read_text()))
        short.flush()
        try:
            return PartFlipbook.from_published(Path(short.name), resolve_page=_page)
        except (ValueError, KeyError, IndexError):
            return PartFlipbook.from_published(whole, resolve_page=_page)


def still(target: str) -> Image.Image:
    """The first frame that the character stands in."""
    if f"sprites/full/{target}_parts.ron" not in files():
        return _baked(target)
    book = table(target)
    row = "idle" if "idle" in book.clips else next(iter(book.clips))
    if book.worn is not None:
        book = joined(replace(book, clips={row: book.clips[row]}), table(book.worn.base))
    return book.recompose(row, 0).convert("RGBA")


def _baked(target: str) -> Image.Image:
    sheet = parse_ron(published(f"sprites/full/{target}_spritesheet.ron").read_text())
    if isinstance(sheet, list):
        sheet = next(s for s in sheet if s.get("target") == target)
    frames = PublishedFrames(Path(f"{target}_spritesheet.ron"), target, sheet, {}, read_parts=False, resolve_page=_page)
    return frames.baked_frame_at("idle" if "idle" in frames.rows else next(iter(frames.rows)), 0).convert("RGBA")


def measure(image: Image.Image) -> dict:
    a = np.asarray(image).astype(float)
    solid = a[..., 3] > 128
    rgb = a[..., :3]
    light = rgb @ (.299, .587, .114)
    dark = (light < 80) & solid
    # Peel the figure one pixel at a time from its edge. A line is dark at the
    # edge and lighter behind it, so the dark share of the deep part (black
    # clothes) does not count as line.
    left = ImageOps.expand(Image.fromarray((solid * 255).astype(np.uint8)), 1)
    shells, inside = [], solid
    for depth in range(1, 15):
        smaller = left.filter(ImageFilter.MinFilter(3))
        shell = (np.asarray(left) > np.asarray(smaller))[1:-1, 1:-1]
        if not shell.any():
            break
        shells.append(float(dark[shell].mean()))
        left = smaller
        if depth == 3:
            inside = np.asarray(left)[1:-1, 1:-1] > 0
    deep = min(shells[5:] or shells[-1:])
    ink, held = 0.0, 1.0
    for share in shells:
        held = min(held, max(0.0, (share - deep) / max(1 - deep, .05)))
        ink += held
    if not inside.any():
        inside = solid
    step = np.maximum(np.abs(np.diff(light, axis=0, prepend=light[:1])), np.abs(np.diff(light, axis=1, prepend=light[:, :1])))
    top, low = rgb.max(-1), rgb.min(-1)
    return {"ink": round(ink / image.height, 4), "soft": round(float(((step > .6) & (step < 7))[inside].mean()), 3),
            "colour": round(float(((top - low) / np.maximum(top, 1))[inside & ~dark].mean()) if (inside & ~dark).any() else 0.0, 3)}


def one(job) -> dict:
    who, target, height, importance, out = job
    record = {"id": who, "target": target, "height_cm": height, "importance": importance}
    try:
        image = still(target)
        box = image.getchannel("A").point(lambda v: 255 * (v > 40)).getbbox()
        if box is None:
            return {**record, "error": "the idle still is empty"}
        image = image.crop(box)
        scale = HEIGHT / max(image.size)
        image = image.resize((max(1, round(image.width * scale)), max(1, round(image.height * scale))), Image.LANCZOS)
        image.save(Path(out) / "stills" / f"{who}.png")
        return {**record, "sheet_scale": round(scale, 2), **measure(image)}
    except Exception as error:  # A report names what it could not read.
        return {**record, "error": f"{type(error).__name__}: {error}"[:140]}


def cast() -> list[tuple]:
    found = []
    for path in sorted(CAST.glob("*.ron")):
        text = path.read_text()
        starts = [(m.start(), m.group(1)) for m in re.finditer(r'^        "(\w+)": \(', text, re.M)]
        for (at, who), (end, _) in zip(starts, starts[1:] + [(len(text), "")]):
            body = text[at:end]
            sheet = re.search(r'^            manifest: "sprites/full/(\w+)_spritesheet\.ron"', body, re.M)
            if sheet:
                tall = re.search(r"height_cm: Some\(([\d.]+)\)", body)
                rank = re.search(r"importance: (\w+)", body)
                found.append((who, sheet.group(1), float(tall.group(1)) if tall else None, rank.group(1) if rank else None))
    return found


def placements() -> Counter:
    count: Counter = Counter()
    for path in WORLDS.glob("*.ldtk"):
        if path.stem in GALLERIES:
            continue
        for level in json.loads(path.read_text())["levels"]:
            for layer in level.get("layerInstances") or []:
                for entity in layer["entityInstances"]:
                    count.update(f["__value"] for f in entity["fieldInstances"] if f["__identifier"] == "character_id" and f["__value"])
    return count


def main() -> None:
    out = Path(sys.argv[1])
    (out / "stills").mkdir(parents=True, exist_ok=True)
    people = sorted(cast(), key=lambda row: row[1])
    placed = placements()
    with ProcessPoolExecutor(6) as pool:
        records = list(pool.map(one, [(*row, str(out)) for row in people], chunksize=6))
    for record in records:
        record["placed"] = placed.get(record["id"], 0)
    (out / "measures.json").write_text(json.dumps(records, indent=1))
    errors = Counter(r["error"][:60] for r in records if "error" in r)
    print(len(records), "characters,", sum(errors.values()), "not read", errors.most_common(6))


if __name__ == "__main__":
    main()
