"""Size source rasters from the visible extent of the art.

The reference camera shows 320 world units on a 1080-pixel display.
The full tier supplies these samples. Each smaller tier uses a fraction
of the full raster. Keep the simulation in world units.
"""

from __future__ import annotations

import math
from contextvars import ContextVar
from functools import lru_cache
from pathlib import Path
from typing import Tuple

from . import recolour

#: Sheet pixels per world unit at the full tier.
TEXELS_PER_WORLD_UNIT = 3.4
REFERENCE_WIDTH = 1920
CLOSE_ZOOM = 1.5
#: The most samples a body has from its head to its feet. A close view cannot
#: hold a giant: the camera opens to show it, so more samples are not seen.
BODY_TEXELS = 1360


def published_frame(frame: Tuple[int, int], body_px: float, world_height: float, density: float = TEXELS_PER_WORLD_UNIT) -> Tuple[int, int]:
    """The frame a character drawn on ``frame`` (its own pixels, the body
    ``body_px`` of them tall) is published at, so its body of ``world_height``
    units has ``density`` pixels per unit. Never smaller than ``frame``, and
    even, so a frame centre stays on a pixel edge."""
    f = max(1.0, density * world_height / body_px)
    return tuple(2 * int(math.ceil(v * f / 2.0)) for v in frame)  # type: ignore[return-value]


#: A recipe records the one height that a sheet took from the catalogs.
HEIGHT_FACT = "catalog-height:"


def catalog_height(target: str) -> float | None:
    """Use the tallest standing body that draws this sheet."""
    from .. import read_record

    return read_record.fact(HEIGHT_FACT + target, lambda: catalog_heights().get(target))


def catalog_heights() -> dict[str, float | None]:
    """Include sheets with placement-dependent size in the audit."""
    from .. import content_library
    from ..publication_store import relative

    if not content_library.manifest_path().is_file():
        return {}
    sprites = content_library.read()["producers"]["sprites"]
    # A name can be a folder with a file for each character.
    named = (content_library.repo_root() / relative(name)
             for name in sprites.get("character_catalogs", ()))
    paths = (path for name in named for path in (sorted(name.glob("*.ron")) if name.is_dir() else [name]))
    versions = tuple((path, path.stat().st_mtime_ns) for path in paths)
    return _standing_heights(versions, tuple(sprites.get("encounter_heights", {}).items()))


@lru_cache(maxsize=1)
def _standing_heights(versions: tuple[tuple[Path, int], ...], encounters) -> dict[str, float | None]:
    """Read each version of the catalogs once per worker."""
    from ..core.equivalence import parse_ron

    heights = dict(encounters)
    # A cast is one file, or that file with a folder `characters` beside it.
    # One of its files states the scale of the game for each `height_cm`.
    cast = lambda path: path.parent.parent if path.parent.name == "characters" else path.parent
    tables = [(cast(path), parse_ron(path.read_text())) for path, _ in versions]
    scales = {root: table["world_units_per_metre"] for root, table in tables if table.get("world_units_per_metre")}
    for root, table in tables:
        for row in table.get("characters", {}).values():
            name = Path(row.get("manifest", "")).name
            if not name.endswith("_spritesheet.ron"):
                continue
            target = name.removesuffix("_spritesheet.ron")
            height = row.get("standing_height")
            if height is None and row.get("height_cm") is not None:
                height = row["height_cm"] * scales[root] / 100
            # CharacterBodyKind::default_standing_height in the runtime.
            if height is None and row.get("body_kind", "Standard") == "Standard":
                height = 48.0
            heights[target] = max(height or 0, heights.get(target) or 0) or None
    return heights


#: ``(pixels, height)`` of the body that a character shares, or None. The
#: characters on one body have different heights in the game and different hats,
#: but they can share a texture only if it has one size.
shared_body: ContextVar[tuple[float, float] | None] = ContextVar("shared_body", default=None)


def body_height(metrics: dict) -> float:
    """Use the body extent that the runtime uses for the idle pose."""
    if parts := metrics.get("body_pixel_parts"):
        return max(p["y"] + p["h"] for p in parts) - min(p["y"] for p in parts)
    idle = metrics.get("animations", {}).get("idle", {})
    box = (idle.get("hurtbox") or {}).get("bbox") or metrics.get("body_pixel_bbox")
    return box["h"] if box else 0


def part_ratio(body_px: float, world_height: float) -> float:
    """Samples per sheet pixel for a close view of the body."""
    return min(TEXELS_PER_WORLD_UNIT * CLOSE_ZOOM * world_height, BODY_TEXELS) / body_px


def part_density(body_px: float, world_height: float) -> int:
    """Retain source samples for a close view of the body."""
    return max(1, math.ceil(part_ratio(body_px, world_height)))


def prop_density(frame: tuple[float, float, float, float]) -> int:
    """Use whole samples per unit. Limit the extra cost for large scenery."""
    x0, y0, x1, y1 = frame
    extent = max(x1 - x0, y1 - y0)
    return max(2, min(math.ceil(TEXELS_PER_WORLD_UNIT), int(1536 / extent)))


# A painted prop can use one 4096-wide page. Leave space for atlas padding.
PROP_PAGE_SPAN = 4092
PROP_SAMPLES = math.ceil(TEXELS_PER_WORLD_UNIT)


def foreground_density(frame: tuple[float, float, float, float], enlarged: float = 1.0) -> float:
    """Use the camera budget on both axes. Keep whole raster dimensions.

    A room can draw the frame ``enlarged`` times. The result is in samples
    per unit of the frame, so the samples per unit of the room stay the same."""
    x0, y0, x1, y1 = frame
    width, height = x1 - x0, y1 - y0
    for half_steps in range(math.ceil(2 * PROP_SAMPLES * enlarged), 4, -1):
        px = half_steps / 2
        if (max(width, height) * px <= PROP_PAGE_SPAN
                and width * height * px**2 <= 4096 * 2048
                and (width * px).is_integer() and (height * px).is_integer()):
            return px
    return 2


def prop_tier_scale(source_density: float, fraction: float) -> float:
    """Keep the samples a tier needs when the full canvas has a size limit."""
    return min(1.0, max(fraction, PROP_SAMPLES * fraction / source_density))


def panel_side(coverage: float, detail: float, source_side: int) -> int:
    """Use the visible fraction of the panel and the detail of its layer."""
    return min(source_side, math.ceil(REFERENCE_WIDTH * coverage * detail))


def size_parts(logical, pixels, height, render, again=False, frame_texels=0):
    """Size the textures after measurement. Keep the original track geometry.

    With ``again``, ``logical`` was only measured: draw it also at detail 1.

    ``frame_texels`` is the size of the painted sheet. A sheet whose parts hold
    more than that is painted, at the logical size. So a body that is drawn anew
    in most frames keeps parts of the logical size, where the larger ones would
    not fit. People on one body have one density, and do not get this choice."""
    from . import rigdoc
    from .part_flipbook import PLACEMENT_CONTINUOUS, changed_tracks, track_geometry

    pixels, height = shared_body.get() or (pixels, height)
    detail = part_density(pixels, height)
    book = logical
    ratio = part_ratio(pixels, height)
    if (detail > 1 and frame_texels and shared_body.get() is None and logical.placement == PLACEMENT_CONTINUOUS
            and logical.tight_texels() * ratio ** 2 > frame_texels):
        # The measured parts are not shared yet, and sharing can make them fit.
        if again:
            book, again = render(1), False
        if book.tight_texels() * ratio ** 2 > frame_texels:
            print(f"[part flipbook] {book.target}: parts of the logical size: at {ratio:.2f} times it they hold more texels than the frames", flush=True)
            detail = 1
    if (detail > 1 or again) and logical.placement == PLACEMENT_CONTINUOUS:
        # Limit the extra working canvas to the standard rig supersampling.
        token = rigdoc.part_supersample.set(min(detail, 4))
        try:
            book = render(detail)
        finally:
            rigdoc.part_supersample.reset(token)
        original = track_geometry(logical)
        changed = changed_tracks(original, track_geometry(book), tolerance=0)
        for row, tracks in changed.items():
            book.track_geometry.setdefault(row, {}).update({t: original[row][t] for t in sorted(tracks)})
        for row, tracks in logical.track_geometry.items():
            book.track_geometry.setdefault(row, {}).update(tracks)
    _limit_rasters(book, ratio)
    return book


#: On a shared body, a texture is reduced by a multiple of 1/STEPS, and its
#: sides are first made a multiple of STEPS. The draw scale is then exact, and
#: does not depend on the size of the picture: two garments can share a movement.
STEPS = 8


def _whole_steps(part):
    """``part`` with clear pixels at its right and lower edges, to whole steps."""
    from PIL import Image

    size = tuple(-(-side // STEPS) * STEPS for side in part.image.size)
    if size != part.image.size:
        image = Image.new("RGBA", size, (0, 0, 0, 0))
        image.paste(part.image, (0, 0))
        part.image = image


def _limit_rasters(book, ratio):
    """Use the largest draw of each part. Keep a common scale on both axes."""
    from dataclasses import replace
    from PIL import Image

    largest = [0.0] * len(book.parts)
    for _, frames in book.clips.values():
        for frame in frames:
            for draw in frame:
                largest[draw.part] = max(largest[draw.part], *map(abs, draw.scale))
    factors = {}
    for index, (part, scale) in enumerate(zip(book.parts, largest)):
        factor = ratio * scale
        if not 0 < factor < 1:
            continue
        if shared_body.get() is not None:
            factor = math.ceil(factor * STEPS) / STEPS
            if factor == 1:
                continue
            _whole_steps(part)
        size = tuple(math.ceil(side * factor) for side in part.image.size)
        if size == part.image.size:
            continue
        factors[index] = tuple(new / old for new, old in zip(size, part.image.size))
        part.image = part.image.resize(size, Image.Resampling.LANCZOS)
        if part.paint is not None:
            part.paint = recolour.resized(part.paint, size)
        part.pivot = tuple(p * f for p, f in zip(part.pivot, factors[index]))
    if factors:
        for _, frames in book.clips.values():
            for frame in frames:
                for i, draw in enumerate(frame):
                    if draw.part in factors:
                        scale = tuple(s / f for s, f in zip(draw.scale, factors[draw.part]))
                        frame[i] = replace(draw, scale=scale)
