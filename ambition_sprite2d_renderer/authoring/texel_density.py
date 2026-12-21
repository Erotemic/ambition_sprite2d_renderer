"""Size source rasters from the visible extent of the art.

The reference camera shows 320 world units on a 1080-pixel display.
The full tier supplies these samples. Each smaller tier uses a fraction
of the full raster. Keep the simulation in world units.
"""

from __future__ import annotations

import math
from typing import Tuple

#: Sheet pixels per world unit at the full tier.
TEXELS_PER_WORLD_UNIT = 3.4
REFERENCE_WIDTH = 1920
CLOSE_ZOOM = 1.5


def published_frame(frame: Tuple[int, int], body_px: float, world_height: float, density: float = TEXELS_PER_WORLD_UNIT) -> Tuple[int, int]:
    """The frame a character drawn on ``frame`` (its own pixels, the body
    ``body_px`` of them tall) is published at, so its body of ``world_height``
    units has ``density`` pixels per unit. Never smaller than ``frame``, and
    even, so a frame centre stays on a pixel edge."""
    f = max(1.0, density * world_height / body_px)
    return tuple(2 * int(math.ceil(v * f / 2.0)) for v in frame)  # type: ignore[return-value]


def catalog_height(target: str) -> float | None:
    """Use the tallest standing body that draws this sheet."""
    from .. import content_library
    from ..core.equivalence import parse_ron
    from ..publication_store import relative

    if not content_library.manifest_path().is_file():
        return None
    catalog = content_library.read()["producers"]["sprites"].get("character_catalog")
    if not catalog:
        return None
    rows = parse_ron((content_library.repo_root() / relative(catalog)).read_text())["characters"]
    return max((row["standing_height"] for row in rows.values()
                if row.get("standing_height") and row.get("manifest", "").endswith(f"/{target}_spritesheet.ron")),
               default=None)


def part_density(body_px: float, world_height: float) -> int:
    """Retain source samples for a close view of the body."""
    return max(1, math.ceil(TEXELS_PER_WORLD_UNIT * CLOSE_ZOOM * world_height / body_px))


def prop_density(frame: tuple[float, float, float, float]) -> int:
    """Use whole samples per unit. Limit the extra cost for large scenery."""
    x0, y0, x1, y1 = frame
    extent = max(x1 - x0, y1 - y0)
    return max(2, min(math.ceil(TEXELS_PER_WORLD_UNIT), int(1536 / extent)))


def panel_side(coverage: float, detail: float, source_side: int) -> int:
    """Use the visible fraction of the panel and the detail of its layer."""
    return min(source_side, math.ceil(REFERENCE_WIDTH * coverage * detail))
