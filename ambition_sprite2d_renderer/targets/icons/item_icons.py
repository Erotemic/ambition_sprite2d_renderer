"""Procedural ability and item icons for Ambition review builds.

The review icons and runtime inventory and prop art share one deterministic
Python pipeline. Icons use strong silhouettes and no text.
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable, Dict, Iterable, List, Tuple

import yaml
from PIL import Image, ImageColor, ImageDraw
from ambition_sprite2d_renderer.core.draw import (
    rgba, with_alpha, bbox, resize_transparent_sprite, rotate_transparent_sprite,
)

try:
    RESAMPLING = Image.Resampling
except AttributeError:  # pragma: no cover
    RESAMPLING = Image

Color = Tuple[int, int, int, int]
Point = Tuple[float, float]








def scaled(points: Iterable[Point], s: float) -> List[Point]:
    return [(x * s, y * s) for x, y in points]


@dataclass(frozen=True)
class IconSpec:
    key: str
    filename: str
    category: str
    gameplay_hint: str
    accent: str
    drawer: str


ICON_SPECS: List[IconSpec] = [
    IconSpec(
        "blink",
        "ability_blink.png",
        "movement",
        "short-range precision teleport",
        "#72E7FF",
        "blink",
    ),
    IconSpec(
        "dash",
        "ability_dash.png",
        "movement",
        "quick horizontal burst",
        "#FFB15E",
        "dash",
    ),
    IconSpec(
        "double_jump",
        "ability_double_jump.png",
        "movement",
        "extra mid-air jump",
        "#93FF72",
        "double_jump",
    ),
    IconSpec(
        "wall_jump",
        "ability_wall_jump.png",
        "movement",
        "kick off vertical surfaces",
        "#7EA7FF",
        "wall_jump",
    ),
    IconSpec(
        "ledge_grab",
        "ability_ledge_grab.png",
        "movement",
        "catch and climb ledges",
        "#9FE66A",
        "ledge_grab",
    ),
    IconSpec(
        "climb",
        "ability_climb.png",
        "movement",
        "climb ladders and climbable surfaces",
        "#D8B069",
        "climb",
    ),
    IconSpec(
        "swim", "ability_swim.png", "movement", "move underwater", "#58D6FF", "swim"
    ),
    IconSpec(
        "fastfall",
        "ability_fastfall.png",
        "movement",
        "drop quickly out of the air",
        "#B98CFF",
        "fastfall",
    ),
    IconSpec(
        "hover",
        "ability_hover.png",
        "movement",
        "short hover or jet assist",
        "#FFE36E",
        "hover",
    ),
    IconSpec(
        "slash", "ability_slash.png", "combat", "close melee strike", "#C58AFF", "slash"
    ),
    IconSpec(
        "block",
        "ability_block.png",
        "combat",
        "brace against incoming hits",
        "#C8D7FF",
        "block",
    ),
    IconSpec(
        "projectile",
        "ability_projectile.png",
        "combat",
        "fire an energy shot",
        "#6BE9FF",
        "projectile",
    ),
    IconSpec(
        "charge",
        "ability_charge.png",
        "combat",
        "charge a stronger action",
        "#FF86D7",
        "charge",
    ),
    IconSpec(
        "stomp",
        "ability_stomp.png",
        "combat",
        "downward impact attack",
        "#FF7059",
        "stomp",
    ),
    IconSpec(
        "interact",
        "ability_interact.png",
        "utility",
        "activate objects and talk",
        "#FFF18A",
        "interact",
    ),
    IconSpec(
        "map", "ability_map.png", "utility", "open or expand the map", "#83BDFF", "map"
    ),
    IconSpec(
        "radio",
        "ability_radio.png",
        "utility",
        "set the music radio",
        "#FF86D7",
        "radio",
    ),
    IconSpec(
        "health", "item_health.png", "item", "restore health", "#38E983", "health"
    ),
    IconSpec("key", "item_key.png", "item", "unlock a door or gate", "#FFD65A", "key"),
    IconSpec("coin", "item_coin.png", "item", "currency pickup", "#FFD65A", "coin"),
]


def _base(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(bbox(32 * s, 54 * s, 42 * s, 8 * s), fill=(0, 0, 0, 48))
    d.rounded_rectangle(
        (8 * s, 8 * s, 56 * s, 56 * s),
        radius=13 * s,
        fill=rgba("#121826"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.rounded_rectangle(
        (12 * s, 12 * s, 52 * s, 52 * s),
        radius=10 * s,
        fill=rgba("#1E2940"),
        outline=with_alpha(accent, 150),
        width=max(1, int(1.5 * s)),
    )
    d.ellipse(
        bbox(32 * s, 32 * s, 32 * s, 32 * s),
        outline=with_alpha(accent, 62),
        width=max(1, int(1 * s)),
    )


def icon_blink(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for r, a in [(28, 96), (20, 125), (11, 175)]:
        d.ellipse(
            bbox(32 * s, 32 * s, r * s, r * s),
            outline=with_alpha(accent, a),
            width=max(1, int(1.3 * s)),
        )
    d.polygon(
        scaled([(25, 20), (43, 32), (31, 35), (38, 47), (20, 34), (32, 31)], s),
        fill=rgba("#FFFFFF", 220),
        outline=rgba("#05070D"),
    )


def icon_dash(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for y in (23, 32, 41):
        d.line(
            [(13 * s, y * s), (30 * s, (y - 2) * s)],
            fill=with_alpha(accent, 105),
            width=max(1, int(2 * s)),
        )
    d.polygon(
        scaled(
            [(26, 17), (50, 32), (26, 47), (31, 36), (13, 36), (13, 28), (31, 28)], s
        ),
        fill=accent,
        outline=rgba("#05070D"),
    )


def icon_double_jump(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.arc(
        (13 * s, 31 * s, 33 * s, 53 * s),
        start=205,
        end=18,
        fill=with_alpha(accent, 180),
        width=max(1, int(3 * s)),
    )
    d.arc(
        (28 * s, 12 * s, 50 * s, 36 * s),
        start=205,
        end=18,
        fill=with_alpha(accent, 220),
        width=max(1, int(3 * s)),
    )
    d.polygon(
        scaled([(45, 12), (52, 17), (43, 22)], s), fill=accent, outline=rgba("#05070D")
    )
    d.polygon(
        scaled([(29, 31), (36, 36), (27, 41)], s), fill=accent, outline=rgba("#05070D")
    )


def icon_wall_jump(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rectangle(
        (13 * s, 13 * s, 23 * s, 52 * s),
        fill=rgba("#566173"),
        outline=rgba("#05070D"),
        width=max(1, int(1 * s)),
    )
    for y in (20, 31, 42):
        d.line(
            [(14 * s, y * s), (22 * s, y * s)],
            fill=rgba("#9AA6BA"),
            width=max(1, int(1 * s)),
        )
    d.line([(25 * s, 42 * s), (49 * s, 20 * s)], fill=accent, width=max(1, int(4 * s)))
    d.polygon(
        scaled([(49, 20), (44, 33), (36, 25)], s), fill=accent, outline=rgba("#05070D")
    )


def icon_ledge_grab(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (15 * s, 15 * s, 50 * s, 25 * s),
        radius=4 * s,
        fill=rgba("#69758D"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.line([(27 * s, 25 * s), (27 * s, 45 * s)], fill=accent, width=max(1, int(4 * s)))
    d.line([(37 * s, 25 * s), (37 * s, 45 * s)], fill=accent, width=max(1, int(4 * s)))
    d.arc(
        (23 * s, 39 * s, 41 * s, 55 * s),
        start=180,
        end=360,
        fill=accent,
        width=max(1, int(3 * s)),
    )


def icon_climb(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for x in (21, 43):
        d.line(
            [(x * s, 13 * s), (x * s, 52 * s)],
            fill=rgba("#D8B069"),
            width=max(1, int(3 * s)),
        )
    for y in (20, 31, 42):
        d.line(
            [(20 * s, y * s), (44 * s, y * s)], fill=accent, width=max(1, int(3 * s))
        )
    d.polygon(
        scaled([(32, 14), (39, 23), (25, 23)], s), fill=accent, outline=rgba("#05070D")
    )


def icon_swim(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for y in (38, 46):
        d.arc(
            (11 * s, (y - 10) * s, 32 * s, (y + 8) * s),
            start=180,
            end=360,
            fill=with_alpha(accent, 180),
            width=max(1, int(2 * s)),
        )
        d.arc(
            (30 * s, (y - 10) * s, 53 * s, (y + 8) * s),
            start=180,
            end=360,
            fill=with_alpha(accent, 180),
            width=max(1, int(2 * s)),
        )
    d.polygon(
        scaled([(20, 24), (38, 16), (49, 27), (34, 31)], s),
        fill=rgba("#E7FFFF"),
        outline=rgba("#05070D"),
    )


def icon_fastfall(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.polygon(
        scaled(
            [(32, 51), (18, 32), (27, 32), (27, 14), (37, 14), (37, 32), (46, 32)], s
        ),
        fill=accent,
        outline=rgba("#05070D"),
    )
    for x in (18, 46):
        d.line(
            [(x * s, 16 * s), (x * s, 40 * s)],
            fill=with_alpha(accent, 95),
            width=max(1, int(2 * s)),
        )


def icon_hover(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(32 * s, 25 * s, 25 * s, 16 * s),
        fill=rgba("#EFFFFF"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    for x in (25, 32, 39):
        d.polygon(
            scaled([(x, 34), (x - 4, 52), (x + 4, 52)], s),
            fill=with_alpha(accent, 190),
            outline=rgba("#05070D"),
        )


def icon_slash(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.arc(
        (11 * s, 10 * s, 57 * s, 58 * s),
        start=210,
        end=25,
        fill=with_alpha(accent, 225),
        width=max(1, int(6 * s)),
    )
    d.polygon(
        scaled([(43, 14), (53, 25), (39, 24)], s), fill=accent, outline=rgba("#05070D")
    )
    d.line(
        [(22 * s, 43 * s), (43 * s, 22 * s)],
        fill=rgba("#FFFFFF", 225),
        width=max(1, int(3 * s)),
    )


def icon_block(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.polygon(
        scaled([(32, 11), (50, 20), (46, 44), (32, 53), (18, 44), (14, 20)], s),
        fill=accent,
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(32, 17), (43, 23), (40, 40), (32, 46), (24, 40), (21, 23)], s),
        fill=rgba("#EFFFFF", 180),
    )


def icon_projectile(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(39 * s, 31 * s, 22 * s, 16 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.polygon(scaled([(12, 32), (30, 22), (30, 42)], s), fill=with_alpha(accent, 120))
    d.ellipse(bbox(45 * s, 27 * s, 5 * s, 4 * s), fill=rgba("#FFFFFF", 220))


def icon_charge(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for i, r in enumerate((33, 24, 14)):
        d.ellipse(
            bbox(32 * s, 32 * s, r * s, r * s),
            outline=with_alpha(accent, 85 + i * 50),
            width=max(1, int(2 * s)),
        )
    d.ellipse(bbox(32 * s, 32 * s, 7 * s, 7 * s), fill=rgba("#FFFFFF"))


def icon_stomp(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (24 * s, 14 * s, 42 * s, 41 * s),
        radius=5 * s,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.rounded_rectangle(
        (19 * s, 39 * s, 47 * s, 49 * s),
        radius=4 * s,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    for x in (18, 32, 46):
        d.line(
            [(x * s, 53 * s), ((x + 5) * s, 57 * s)],
            fill=with_alpha(accent, 130),
            width=max(1, int(2 * s)),
        )


def icon_interact(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(30 * s, 32 * s, 21 * s, 21 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.line([(41 * s, 23 * s), (52 * s, 16 * s)], fill=accent, width=max(1, int(3 * s)))
    d.line([(43 * s, 33 * s), (56 * s, 33 * s)], fill=accent, width=max(1, int(3 * s)))
    d.line([(40 * s, 43 * s), (51 * s, 51 * s)], fill=accent, width=max(1, int(3 * s)))


def icon_map(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.polygon(
        scaled([(15, 18), (29, 13), (29, 47), (15, 52)], s),
        fill=rgba("#EFFFFF"),
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(29, 13), (43, 18), (43, 52), (29, 47)], s),
        fill=with_alpha(accent, 190),
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(43, 18), (53, 13), (53, 47), (43, 52)], s),
        fill=rgba("#EFFFFF"),
        outline=rgba("#05070D"),
    )
    d.line(
        [
            (20 * s, 27 * s),
            (25 * s, 25 * s),
            (30 * s, 32 * s),
            (37 * s, 29 * s),
            (49 * s, 35 * s),
        ],
        fill=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )


def icon_radio(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (16 * s, 25 * s, 50 * s, 49 * s),
        radius=6 * s,
        fill=rgba("#27364E"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.line([(21 * s, 25 * s), (38 * s, 13 * s)], fill=accent, width=max(1, int(2 * s)))
    d.ellipse(
        bbox(29 * s, 38 * s, 12 * s, 12 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(1 * s)),
    )
    for x in (39, 45):
        d.line(
            [(x * s, 32 * s), (x * s, 44 * s)],
            fill=rgba("#EFFFFF", 190),
            width=max(1, int(1.3 * s)),
        )


def icon_health(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (27 * s, 17 * s, 37 * s, 47 * s),
        radius=3 * s,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.rounded_rectangle(
        (17 * s, 27 * s, 47 * s, 37 * s),
        radius=3 * s,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )


def icon_key(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(25 * s, 30 * s, 18 * s, 18 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(bbox(25 * s, 30 * s, 7 * s, 7 * s), fill=rgba("#1E2940"))
    d.line([(34 * s, 31 * s), (53 * s, 31 * s)], fill=accent, width=max(1, int(5 * s)))
    for x in (44, 51):
        d.line(
            [(x * s, 31 * s), (x * s, 40 * s)], fill=accent, width=max(1, int(4 * s))
        )


def icon_coin(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(32 * s, 32 * s, 34 * s, 34 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(
        bbox(32 * s, 32 * s, 22 * s, 22 * s),
        outline=rgba("#FFF3A4"),
        width=max(1, int(2 * s)),
    )
    d.rectangle((30 * s, 21 * s, 34 * s, 43 * s), fill=rgba("#6E4A12"))


# ---- Wielded-gauntlet icons (sandbox ground / held items) -------------------
# Distinct from the review-only ability icons above: these ARE consumed by the
# runtime (`item_pickup::item_sprite` / `ItemArt`), rendered into `sprites/props/`
# by `write_gauntlet_props`. Each is one strong geometric silhouette so the
# gauntlets read apart on the ground instead of sharing a brown quad.


def icon_shockwave(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # heavy slam-core: a metal orb whose glowing equator throws the ring.
    d.ellipse(
        bbox(32 * s, 34 * s, 30 * s, 30 * s),
        fill=rgba("#3A3F4C"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(bbox(26 * s, 28 * s, 10 * s, 8 * s), fill=rgba("#5A6072", 200))
    d.ellipse(
        bbox(32 * s, 37 * s, 36 * s, 13 * s),
        outline=with_alpha(accent, 235),
        width=max(1, int(2.4 * s)),
    )
    d.ellipse(
        bbox(32 * s, 37 * s, 23 * s, 8 * s),
        outline=with_alpha(accent, 150),
        width=max(1, int(1.6 * s)),
    )
    d.ellipse(
        bbox(32 * s, 34 * s, 7 * s, 7 * s),
        fill=with_alpha(accent, 240),
        outline=rgba("#05070D"),
    )


def icon_volley(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(19 * s, 32 * s, 9 * s, 9 * s),
        fill=with_alpha(accent, 130),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    for dy in (-11, 0, 11):
        ty = 32 + dy
        d.polygon(
            scaled([(25, ty - 4), (44, ty - dy * 0.22), (25, ty + 4)], s),
            fill=accent,
            outline=rgba("#05070D"),
        )


def icon_beam(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (15 * s, 29 * s, 50 * s, 35 * s),
        radius=3 * s,
        fill=with_alpha(accent, 165),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.rounded_rectangle(
        (16 * s, 31 * s, 49 * s, 33 * s), radius=1 * s, fill=rgba("#FFFFFF", 235)
    )
    d.polygon(
        scaled([(12, 26), (21, 32), (12, 38)], s), fill=accent, outline=rgba("#05070D")
    )


def icon_vortex(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # a singularity gem: dark sphere with the swirl etched on it + a glow halo.
    d.ellipse(
        bbox(32 * s, 32 * s, 40 * s, 40 * s),
        outline=with_alpha(accent, 70),
        width=max(1, int(1.4 * s)),
    )
    d.ellipse(
        bbox(32 * s, 33 * s, 30 * s, 30 * s),
        fill=rgba("#1C1830"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    for diam, a0, a1, a in [(24, 20, 250, 165), (15, 140, 360, 205)]:
        d.arc(
            bbox(32 * s, 33 * s, diam * s, diam * s),
            a0,
            a1,
            fill=with_alpha(accent, a),
            width=max(1, int(2.2 * s)),
        )
    d.ellipse(bbox(32 * s, 33 * s, 5 * s, 5 * s), fill=rgba("#FFFFFF", 235))


def icon_sentry(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.rounded_rectangle(
        (19 * s, 39 * s, 45 * s, 50 * s),
        radius=3 * s,
        fill=rgba("#1E2940"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.pieslice(
        bbox(32 * s, 40 * s, 24 * s, 24 * s),
        180,
        360,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.rounded_rectangle(
        (31 * s, 31 * s, 52 * s, 36 * s),
        radius=1.5 * s,
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.ellipse(bbox(32 * s, 40 * s, 6 * s, 6 * s), fill=rgba("#FFFFFF", 220))


def icon_dive(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # a winged dive-dart pointing down (the lunging strike as a thrown blade).
    d.polygon(
        scaled([(26, 24), (16, 19), (26, 33)], s),
        fill=with_alpha(accent, 205),
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(38, 24), (48, 19), (38, 33)], s),
        fill=with_alpha(accent, 205),
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(32, 13), (38, 22), (35, 47), (32, 53), (29, 47), (26, 22)], s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.line(
        [(32 * s, 18 * s), (32 * s, 45 * s)],
        fill=rgba("#FFFFFF", 150),
        width=max(1, int(1.4 * s)),
    )


def icon_meteor(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for i in range(3):
        x0 = 46 - i * 6
        d.line(
            [(x0 * s, (13 + i * 3) * s), ((x0 - 12) * s, (25 + i * 3) * s)],
            fill=with_alpha(accent, 130),
            width=max(1, int(2.2 * s)),
        )
    d.ellipse(
        bbox(28 * s, 41 * s, 15 * s, 15 * s),
        fill=accent,
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(bbox(25 * s, 38 * s, 5 * s, 5 * s), fill=rgba("#FFFFFF", 215))


# ---- Item-shaped held-item props (physical objects, not icon tiles) ----------
# These render WITHOUT the `_base` panel (see `render_item_object`) so each reads
# as a thing lying on the ground -- a bomb, a hook, a crystal -- rather than a
# symbol on a square. Wired into the runtime exactly like the gauntlet icons
# (one `gauntlet_<id>.png` per held-item id). `accent` is the object's hero hue.


def icon_bomb(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(30 * s, 39 * s, 34 * s, 34 * s),
        fill=rgba("#23262E"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(bbox(23 * s, 32 * s, 10 * s, 7 * s), fill=rgba("#5A6072", 200))
    d.rounded_rectangle(
        (26 * s, 18 * s, 35 * s, 25 * s),
        radius=2 * s,
        fill=rgba("#6B5536"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.arc(
        (30 * s, 7 * s, 49 * s, 25 * s),
        start=120,
        end=300,
        fill=rgba("#9A7B4F"),
        width=max(1, int(2.4 * s)),
    )
    d.ellipse(bbox(45 * s, 11 * s, 8 * s, 8 * s), fill=with_alpha(accent, 235))
    d.ellipse(bbox(45 * s, 11 * s, 3 * s, 3 * s), fill=rgba("#FFFFFF", 240))


def icon_grapple(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    """A steel hook with three curved flukes and a rope eye. Forward is +X."""
    from ..props import _held_prop_common as hp

    ink = hp.OUTLINE
    dark = hp.IRON_DARK
    steel = hp.IRON
    light = hp.IRON_HI
    edge = hp.STEEL_EDGE
    brass = accent
    brass_hi = hp.BRASS_HI

    def poly(points, fill, outline=None, width=1.35):
        d.polygon(scaled(points, s), fill=fill)
        if outline is not None:
            d.line(scaled([*points, points[0]], s), fill=outline,
                   width=max(1, round(width * s)), joint="curve")

    def line(points, fill, width=1.0):
        d.line(scaled(points, s), fill=fill,
               width=max(1, round(width * s)), joint="curve")

    def oval(box, fill, outline=None, width=1.0):
        d.ellipse(tuple(v * s for v in box), fill=fill, outline=outline,
                  width=max(1, round(width * s)))

    def collar(x0, x1):
        poly([(x0, 26.8), (x1, 26.8), (x1 + .7, 29),
              (x1 + .7, 35), (x1, 37.2), (x0, 37.2),
              (x0 - .7, 35), (x0 - .7, 29)], brass, ink)
        poly([(x0, 33.6), (x1 + .2, 33.6), (x1, 36.5),
              (x0, 36.5)], hp.BRASS_DARK)
        line([(x0 + .5, 28.1), (x1 - .5, 28.1)], brass_hi, 1.2)

    # The eye is open. Its inner edge is dark, not a filled hole.
    oval((3.3, 25.2, 16.3, 38.8), hp.BRASS_DARK, ink, 1.5)
    oval((4.5, 25.7, 15.5, 37.5), brass, ink, .7)
    oval((7.0, 28.4, 12.9, 35.5), (0, 0, 0, 0), ink, 1.05)
    line([(5.8, 29.2), (6.7, 27.7), (8.8, 27.0), (11.2, 27.2)], brass_hi, 1.0)

    # The shaft and the leather wrap share the same axis as the hand grip.
    poly([(14.0, 28.8), (50.0, 28.8), (55.5, 27.8), (59.7, 32),
          (55.5, 36.2), (50.0, 35.2), (14.0, 35.2)], steel, ink)
    poly([(30.0, 29.4), (50.5, 29.4), (55.3, 28.6), (57.7, 31),
          (31.0, 31)], light)
    poly([(30.0, 33.4), (57.7, 33.4), (55.1, 35.4), (30.0, 34.6)], dark)
    poly([(14.2, 27.9), (29.7, 27.9), (30.5, 29.3), (30.5, 34.7),
          (29.7, 36.1), (14.2, 36.1), (13.4, 34.7), (13.4, 29.3)], hp.LEATHER, ink)
    for x in (15.7, 19.4, 23.1, 26.8):
        line([(x, 28.8), (x + 2.1, 35.2)], hp.LEATHER_DARK, 1.25)
        line([(x + 1.0, 29.0), (x + 2.7, 33.9)], hp.WOOD_HI, .65)
    collar(29.8, 34.5)

    # The far fluke is foreshortened. It curves back towards the rope eye.
    poly([(53.6, 31.8), (56.0, 29.2), (55.0, 25.7), (51.6, 23.2),
          (47.2, 22.2), (42.4, 22.6), (36.5, 24.4), (34.5, 26.7),
          (41.8, 25.9), (46.7, 26.9), (48.7, 28.7), (48.3, 31.6)], dark, ink)
    line([(36.7, 25.5), (43.1, 24.0), (49.5, 24.6), (53.2, 26.4)], light, 1.1)

    # The upper fluke has a curved outer edge and a sharpened inner edge.
    upper = [(49.1, 32.0), (54.8, 30.1), (57.2, 26.0), (56.8, 21.0),
             (54.0, 16.4), (49.5, 12.8), (44.0, 10.8), (38.5, 10.6),
             (33.8, 12.5), (30.9, 16.2), (30.0, 19.7), (35.6, 16.6),
             (39.5, 16.0), (43.0, 17.5),
             (46.1, 20.7), (47.0, 24.2), (45.8, 27.2), (42.6, 29.8)]
    poly(upper, steel, ink, 1.55)
    poly([(31.4, 18.2), (35.6, 15.6), (39.6, 15.1), (43.4, 16.6), (47.0, 20.0),
          (48.1, 24.1), (46.9, 27.9), (44.1, 29.8), (48.5, 29.8),
          (51.2, 25.3), (50.0, 20.4), (46.1, 16.1), (40.0, 13.1),
          (35.5, 13.1)], light)
    line([(31.7, 17.9), (35.8, 15.8), (39.5, 15.4), (43.0, 17.1), (46.3, 20.5)], edge, 1.0)
    line([(49.7, 14.2), (53.2, 17.4), (55.6, 21.5), (55.8, 25.4)], dark, 1.0)

    # The near fluke is wider. The bevel catches light along its inner edge.
    lower = [(43.0, 33.8), (46.4, 36.7), (47.2, 40.0), (45.9, 43.5),
             (42.3, 46.4), (38.4, 47.6), (34.8, 46.9), (30.0, 44.3),
             (31.0, 48.4), (34.8, 51.5),
             (39.8, 53.4), (45.6, 53.1), (51.1, 50.5), (55.3, 46.1),
             (57.5, 41.0), (57.1, 36.7), (54.4, 33.1), (49.7, 31.8)]
    poly(lower, steel, ink, 1.55)
    poly([(31.4, 46.1), (35.0, 48.0), (38.4, 48.6), (42.8, 47.2), (46.9, 44.0),
          (48.3, 40.0), (47.5, 36.4), (44.7, 34.0), (49.4, 34.0),
          (51.3, 38.8), (50.6, 43.6), (47.0, 48.0), (41.3, 50.8),
          (36.6, 50.4)], light)
    line([(31.7, 46.0), (35.0, 47.7), (38.4, 48.1), (42.5, 46.7), (46.0, 43.8)], edge, 1.1)
    line([(46.0, 51.7), (50.8, 49.3), (54.1, 45.3), (56.1, 40.7)], dark, 1.0)

    # The forged hub joins the three flukes to the shaft.
    poly([(48.6, 28.7), (54.5, 28.2), (59.8, 32.0), (54.5, 35.8),
          (48.6, 35.3), (47.2, 32.0)], dark, ink, 1.35)
    poly([(48.7, 29.6), (54.4, 29.2), (58.0, 31.7), (49.1, 31.7)], light)
    oval((50.5, 30.0, 54.5, 34.0), brass, ink, .85)
    line([(51.5, 31.1), (53.2, 31.1)], brass_hi, .8)


def icon_gravity_grenade(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.ellipse(
        bbox(32 * s, 38 * s, 26 * s, 26 * s),
        outline=with_alpha(accent, 90),
        width=max(1, int(1.5 * s)),
    )
    d.rounded_rectangle(
        (23 * s, 26 * s, 41 * s, 50 * s),
        radius=9 * s,
        fill=rgba("#2A2740"),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.rounded_rectangle(
        (27 * s, 17 * s, 37 * s, 27 * s),
        radius=2 * s,
        fill=rgba("#4A4668"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    for diam, a0, a1 in [(16, 20, 250), (9, 140, 360)]:
        d.arc(
            bbox(32 * s, 38 * s, diam * s, diam * s),
            a0,
            a1,
            fill=with_alpha(accent, 225),
            width=max(1, int(2 * s)),
        )
    d.ellipse(bbox(32 * s, 38 * s, 4 * s, 4 * s), fill=rgba("#FFFFFF", 235))


def icon_mark_recall(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    for r, a in [(30, 60), (22, 95)]:
        d.ellipse(
            bbox(32 * s, 34 * s, r * s, r * s),
            outline=with_alpha(accent, a),
            width=max(1, int(1.3 * s)),
        )
    d.polygon(
        scaled([(26, 20), (38, 20), (40, 50), (24, 50)], s),
        fill=rgba("#2E3A40"),
        outline=rgba("#05070D"),
    )
    d.polygon(
        scaled([(32, 27), (37, 34), (32, 41), (27, 34)], s),
        fill=with_alpha(accent, 235),
        outline=rgba("#05070D"),
    )
    d.line(
        [(32 * s, 41 * s), (32 * s, 47 * s)],
        fill=with_alpha(accent, 205),
        width=max(1, int(2 * s)),
    )


def icon_blink_crystal(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    d.polygon(
        scaled([(32, 13), (45, 32), (32, 55), (19, 32)], s),
        fill=with_alpha(accent, 150),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.polygon(
        scaled([(32, 20), (40, 33), (32, 46), (24, 33)], s),
        fill=with_alpha(accent, 210),
    )
    d.line(
        [(32 * s, 13 * s), (32 * s, 55 * s)],
        fill=rgba("#FFFFFF", 200),
        width=max(1, int(1.5 * s)),
    )
    d.polygon(scaled([(32, 22), (36, 32), (32, 30)], s), fill=rgba("#FFFFFF", 230))
    for gx, gy in [(47, 19), (17, 45)]:
        d.line(
            [((gx - 3) * s, gy * s), ((gx + 3) * s, gy * s)],
            fill=with_alpha(accent, 185),
            width=max(1, int(1.4 * s)),
        )
        d.line(
            [(gx * s, (gy - 3) * s), (gx * s, (gy + 3) * s)],
            fill=with_alpha(accent, 185),
            width=max(1, int(1.4 * s)),
        )


def icon_fireball(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # A flaming sphere: soft glow, flame tongues licking up, a hot orange body,
    # a white-hot core. Reads as fire whether held in hand or streaking in flight
    # (no orientation needed -- it's radial), so it doubles as the in-flight shot.
    d.ellipse(bbox(32 * s, 36 * s, 44 * s, 48 * s), fill=with_alpha(accent, 45))
    # Flame tongues crowning the top -- tips well above the body so they read as
    # fire licking up, not a planet. Outer tongues lean outward, paler.
    for fx, fy, fw, fh, a in [
        (32, 5, 14, 30, 220),
        (24, 11, 10, 26, 195),
        (40, 12, 10, 25, 195),
        (17, 19, 9, 20, 160),
        (47, 20, 8, 18, 160),
    ]:
        d.polygon(
            scaled([(fx, fy), (fx + fw / 2, fy + fh), (fx - fw / 2, fy + fh)], s),
            fill=with_alpha(accent, a),
        )
    d.ellipse(
        bbox(32 * s, 39 * s, 34 * s, 38 * s),
        fill=with_alpha(accent, 238),
        outline=rgba("#05070D"),
        width=max(1, int(2 * s)),
    )
    d.ellipse(bbox(32 * s, 41 * s, 23 * s, 25 * s), fill=rgba("#FFB347", 242))
    d.ellipse(bbox(31 * s, 42 * s, 12 * s, 13 * s), fill=rgba("#FFF3D0", 246))
    d.ellipse(bbox(30 * s, 43 * s, 5 * s, 5 * s), fill=rgba("#FFFFFF", 250))


GAUNTLET_ICON_SPECS: List[IconSpec] = [
    IconSpec(
        "shockwave",
        "gauntlet_shockwave.png",
        "gauntlet",
        "ground-slam ring",
        "#FFD166",
        "shockwave",
    ),
    IconSpec(
        "volley",
        "gauntlet_volley.png",
        "gauntlet",
        "ranged spread shots",
        "#8AE66A",
        "volley",
    ),
    IconSpec(
        "beam", "gauntlet_beam.png", "gauntlet", "aimed line lance", "#FF5E5E", "beam"
    ),
    IconSpec(
        "vortex",
        "gauntlet_vortex.png",
        "gauntlet",
        "crowd-control singularity",
        "#B083FF",
        "vortex",
    ),
    IconSpec(
        "sentry",
        "gauntlet_sentry.png",
        "gauntlet",
        "deployable turret",
        "#5E9BFF",
        "sentry",
    ),
    IconSpec(
        "dive",
        "gauntlet_dive.png",
        "gauntlet",
        "lunging dash strike",
        "#FF9F45",
        "dive",
    ),
    IconSpec(
        "meteor",
        "gauntlet_meteor.png",
        "gauntlet",
        "overhead area rain",
        "#FFC857",
        "meteor",
    ),
    IconSpec(
        "bomb", "gauntlet_bomb.png", "held_item", "lobbed timed bomb", "#FFD166", "bomb"
    ),
    IconSpec(
        "grapple",
        "gauntlet_grapple.png",
        "held_item",
        "grappling hook",
        "#C9A24B",
        "grapple",
    ),
    IconSpec(
        "gravity_grenade",
        "gauntlet_gravity_grenade.png",
        "held_item",
        "localized gravity well",
        "#8E7BFF",
        "gravity_grenade",
    ),
    IconSpec(
        "mark_recall",
        "gauntlet_mark_recall.png",
        "held_item",
        "recall beacon",
        "#5ED6C0",
        "mark_recall",
    ),
    IconSpec(
        "blink",
        "gauntlet_blink.png",
        "held_item",
        "short-range teleport shard",
        "#72E7FF",
        "blink_crystal",
    ),
    IconSpec(
        "puppy_slug_gun",
        "gauntlet_puppy_slug_gun.png",
        "held_item",
        "puppy-slug blaster",
        "#FF8FB0",
        "puppy_slug_gun",
    ),
    IconSpec(
        "fireball",
        "gauntlet_fireball.png",
        "held_item",
        "lobbed fire shot",
        "#FF6A2A",
        "fireball",
    ),
]


def icon_polygon_bomb(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    """The Projectile Polygon's thrown charge: the same fused bomb as `bomb`,
    but hex-faceted, so her three ground items read as one silhouette family."""
    body = scaled([(32, 20), (46, 28), (46, 45), (32, 53), (18, 45), (18, 28)], s)
    d.polygon(body, fill=rgba("#23262E"))
    d.line(body + [body[0]], fill=rgba("#05070D"), width=max(1, int(2 * s)))
    d.polygon(
        scaled([(32, 20), (46, 28), (32, 36), (18, 28)], s), fill=rgba("#5A6072", 150)
    )
    d.rounded_rectangle(
        (27 * s, 15 * s, 36 * s, 23 * s),
        radius=2 * s,
        fill=rgba("#6B5536"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )
    d.arc(
        (31 * s, 4 * s, 50 * s, 22 * s),
        start=120,
        end=300,
        fill=rgba("#9A7B4F"),
        width=max(1, int(2.4 * s)),
    )
    d.ellipse(bbox(46 * s, 8 * s, 8 * s, 8 * s), fill=with_alpha(accent, 235))
    d.ellipse(bbox(46 * s, 8 * s, 3 * s, 3 * s), fill=rgba("#FFFFFF", 240))


def icon_polygon_mine(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    """Her remote mine as it sits on the stage: a squat faceted puck on three
    anchor prongs with one live eye. Wide and low, read from the side, so it can
    never be mistaken at a glance for the round thrown bomb."""
    for px, py in ((17, 47), (32, 50), (47, 47)):
        d.line(
            [(32 * s, 40 * s), (px * s, py * s)],
            fill=rgba("#3A3F4D"),
            width=max(1, int(3 * s)),
        )
    body = scaled([(14, 38), (21, 25), (43, 25), (50, 38), (43, 44), (21, 44)], s)
    d.polygon(body, fill=rgba("#23262E"))
    d.line(body + [body[0]], fill=rgba("#05070D"), width=max(1, int(2 * s)))
    d.polygon(
        scaled([(21, 25), (43, 25), (46, 31), (18, 31)], s), fill=rgba("#5A6072", 170)
    )
    d.ellipse(bbox(32 * s, 34 * s, 13 * s, 13 * s), fill=with_alpha(accent, 235))
    d.ellipse(bbox(32 * s, 34 * s, 5 * s, 5 * s), fill=rgba("#FFFFFF", 240))


def _cubic(p0: Point, p1: Point, p2: Point, p3: Point, n: int = 26) -> List[Point]:
    """Sample a cubic Bezier. Used to give a drawn strand a real curve instead of
    a polyline's corners."""
    out: List[Point] = []
    for i in range(n + 1):
        t = i / n
        u = 1.0 - t
        out.append(
            (
                u * u * u * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t * t * t * p3[0],
                u * u * u * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t * t * t * p3[1],
            )
        )
    return out


# Inventory art for the equipped projectile abilities. These icons are not
# projectile sprites. Keep the gauntlet sprites independent of these icons.
ABILITY_ITEM_ICON_SPECS: List[IconSpec] = [
    IconSpec(
        "fireball", "ability_fireball.png", "ability",
        "charged fire shot", "#FF6A2A", "ability_fireball",
    ),
    IconSpec(
        "eye_laser", "ability_eye_laser.png", "ability",
        "continuous visor beam", "#FF5E5E", "ability_eye_laser",
    ),
    IconSpec(
        "lightning", "ability_lightning.png", "ability",
        "branching cone of electricity", "#72CFFF", "ability_lightning",
    ),
]


def _ability_points(points: Iterable[Point], s: float) -> List[Point]:
    """Turn the local +X direction up by 22 degrees in the icon."""
    a = math.radians(-22)
    c, sn = math.cos(a), math.sin(a)
    return [((32 + 0.90 * (c * (x - 32) - sn * (y - 32))) * s,
             (32 + 0.90 * (sn * (x - 32) + c * (y - 32))) * s) for x, y in points]


def _ability_curve(d: ImageDraw.ImageDraw, s: float, start: Point,
                   segments: Iterable[Tuple[Point, Point, Point]], color: Color) -> None:
    """Fill a closed shape from connected cubic curves."""
    points = [start]
    for a, b, end in segments:
        points.extend(_cubic(points[-1], a, b, end, n=16)[1:])
    d.polygon(_ability_points(points, s), fill=color)


def icon_ability_fireball(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # The dark red edge belongs to the flame. No black outline or drop shadow.
    _ability_curve(d, s, (58, 32), [
        ((58, 19), (46, 12), (35, 17)),
        ((26, 20), (22, 26), (11, 17)),
        ((13, 24), (19, 28), (24, 29)),
        ((16, 31), (11, 28), (3, 30)),
        ((9, 37), (15, 40), (24, 40)),
        ((21, 43), (16, 45), (11, 43)),
        ((20, 52), (30, 47), (39, 48)),
        ((50, 49), (58, 43), (58, 32)),
    ], rgba("#962B23"))
    _ability_curve(d, s, (56, 32), [
        ((56, 21), (46, 15), (36, 19)),
        ((27, 22), (22, 28), (15, 22)),
        ((18, 28), (24, 31), (30, 31)),
        ((20, 34), (13, 31), (8, 32)),
        ((15, 38), (21, 39), (31, 38)),
        ((25, 43), (20, 45), (17, 46)),
        ((27, 48), (32, 44), (40, 46)),
        ((49, 46), (56, 41), (56, 32)),
    ], accent)
    _ability_curve(d, s, (53, 32), [
        ((53, 24), (46, 19), (39, 21)),
        ((31, 23), (29, 29), (22, 29)),
        ((26, 32), (32, 32), (35, 32)),
        ((28, 35), (23, 36), (18, 35)),
        ((26, 40), (31, 38), (35, 39)),
        ((33, 42), (30, 43), (28, 44)),
        ((35, 44), (37, 42), (43, 43)),
        ((49, 42), (53, 38), (53, 32)),
    ], rgba("#FFB63F"))
    _ability_curve(d, s, (51, 32), [
        ((51, 25), (46, 23), (41, 25)),
        ((35, 27), (34, 31), (28, 34)),
        ((34, 34), (36, 35), (37, 37)),
        ((40, 40), (47, 40), (50, 35)),
        ((51, 34), (51, 33), (51, 32)),
    ], rgba("#FFF0AC"))
    _ability_curve(d, s, (48, 27), [
        ((51, 31), (49, 36), (44, 37)),
        ((47, 33), (45, 29), (42, 27)),
        ((44, 26), (46, 26), (48, 27)),
    ], rgba("#FFFFF4"))
    for points in (
        [(5, 23), (10, 24), (8, 26), (4, 25)],
        [(7, 40), (12, 39), (10, 42), (6, 43)],
        [(20, 15), (23, 14), (24, 17), (21, 18)],
    ):
        d.polygon(_ability_points(points, s), fill=rgba("#FFAD45"))


def icon_ability_eye_laser(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # The visor, not an individual eye, emits the beam. The straight edges
    # distinguish it from the flame and the branching discharge.
    def poly(points, color):
        d.polygon(_ability_points(points, s), fill=color)

    for y0, y1, color in (
        (22, 42, with_alpha(accent, 54)),
        (24, 40, rgba("#A72A43")),
        (27, 37, accent),
        (29, 35, rgba("#FFAAA4")),
        (31, 33, rgba("#FFF8EF")),
    ):
        poly([(25, y0), (53, y0), (53, y1), (25, y1)], color)
        for x, opacity in ((53, 0.85), (55, 0.56), (57, 0.26)):
            poly([(x, y0), (x + 2, y0), (x + 2, y1), (x, y1)],
                 with_alpha(color, round(color[3] * opacity)))
    # A compact white robot helmet with a dark visor bezel.
    _ability_curve(d, s, (8, 17), [
        ((13, 13), (23, 13), (29, 18)),
        ((35, 22), (35, 37), (30, 44)),
        ((25, 50), (13, 50), (8, 45)),
        ((2, 39), (2, 24), (8, 17)),
    ], rgba("#1C202B"))
    _ability_curve(d, s, (9, 19), [
        ((14, 15), (23, 15), (28, 20)),
        ((33, 24), (33, 37), (28, 43)),
        ((24, 47), (14, 48), (9, 43)),
        ((4, 38), (4, 25), (9, 19)),
    ], rgba("#DCE5EB"))
    _ability_curve(d, s, (8, 34), [
        ((10, 40), (19, 44), (28, 40)),
        ((26, 46), (15, 48), (10, 43)),
        ((7, 40), (7, 37), (8, 34)),
    ], rgba("#A1AFBF"))
    _ability_curve(d, s, (10, 21), [
        ((15, 17), (23, 17), (27, 21)),
        ((23, 20), (16, 20), (11, 24)),
        ((10, 23), (10, 22), (10, 21)),
    ], rgba("#FFFFFF"))
    _ability_curve(d, s, (16, 24), [
        ((20, 21), (29, 22), (33, 25)),
        ((36, 28), (36, 36), (33, 39)),
        ((29, 42), (20, 42), (16, 39)),
        ((12, 36), (12, 27), (16, 24)),
    ], rgba("#202332"))
    _ability_curve(d, s, (17, 26), [
        ((21, 24), (29, 24), (33, 27)),
        ((35, 30), (35, 35), (33, 37)),
        ((29, 40), (21, 40), (17, 37)),
        ((14, 34), (14, 29), (17, 26)),
    ], rgba("#D33C51"))
    _ability_curve(d, s, (17, 29), [
        ((22, 27), (29, 27), (34, 29)),
        ((35, 31), (35, 33), (34, 35)),
        ((29, 37), (22, 37), (17, 35)),
        ((16, 33), (16, 31), (17, 29)),
    ], rgba("#FF8D89"))
    poly([(19, 30), (34, 30), (34, 34), (19, 34), (17, 32)], rgba("#FFF4E8"))
    # Keep the beam continuous across the front edge of the visor.
    poly([(33, 27), (37, 27), (37, 37), (33, 37)], accent)
    poly([(33, 29), (38, 29), (38, 35), (33, 35)], rgba("#FFAAA4"))
    poly([(33, 31), (38, 31), (38, 33), (33, 33)], rgba("#FFF8EF"))
    # Ear cup and antenna, with a small cool accent on the hardware.
    d.line(_ability_points([(10, 27), (11, 17), (11, 12)], s), fill=rgba("#202332"), width=max(1, round(3.1*s)))
    d.line(_ability_points([(10, 25), (11, 17), (11, 12)], s), fill=rgba("#A8B8C9"), width=max(1, round(1.3*s)))
    for x, y, r, color in ((11, 12, 2.2, rgba("#202332")), (11, 12, 1.1, rgba("#7FE6F2")),
                           (9, 31, 4.3, rgba("#202332")), (9, 31, 2.9, rgba("#75899E")),
                           (9, 31, 1.4, rgba("#C8E6EF"))):
        cx, cy = _ability_points([(x, y)], s)[0]
        d.ellipse(bbox(cx, cy, 2*r*s, 2*r*s), fill=color)


def icon_ability_lightning(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    # A broad central bolt and narrow forks that share the same junctions.
    # Draw the dark rim of every strand before the bright interiors.
    strands = [
        ([(5, 34), (18, 26), (24, 34), (37, 20), (40, 28), (59, 20)],
         [8.8, 8.8, 8.4, 7.5, 6.8, 0.4]),
        ([(18, 26), (22, 15), (30, 18), (37, 9)], [5.0, 4.3, 3.4, 0.3]),
        ([(24, 34), (32, 44), (41, 38), (54, 49)], [5.0, 4.2, 3.4, 0.3]),
    ]

    def ribbon(points: List[Point], widths: List[float], scale: float) -> List[Point]:
        left, right = [], []
        for i, ((x, y), w) in enumerate(zip(points, widths)):
            ax, ay = points[max(0, i - 1)]
            bx, by = points[min(len(points) - 1, i + 1)]
            length = math.hypot(bx - ax, by - ay)
            nx, ny = -(by - ay) / length, (bx - ax) / length
            r = w * scale / 2
            left.append((x + nx * r, y + ny * r))
            right.append((x - nx * r, y - ny * r))
        return left + right[::-1]

    for scale, color in ((1.0, rgba("#1D438A")), (0.68, accent), (0.28, rgba("#F2FCFF"))):
        for points, widths in strands:
            d.polygon(_ability_points(ribbon(points, widths, scale), s), fill=color)
    for points in (
        [(9, 22), (14, 18), (13, 23), (10, 25)],
        [(23, 47), (26, 45), (27, 49), (24, 51)],
        [(49, 34), (54, 32), (53, 35), (49, 36)],
    ):
        d.polygon(_ability_points(points, s), fill=rgba("#A6E6FF"))


def _tress_radius(t: float) -> float:
    """Half-width of a gathered tress at fraction ``t`` along its length.

    Not a plain taper: a ponytail is NARROW where the band grips it, FLARES just
    below, then runs to a point. A monotonic taper draws a balloon instead."""
    if t < 0.12:  # the gathered root above the band
        return 3.4 - 1.2 * (t / 0.12)
    if t < 0.40:  # the flare the band lets out
        return 2.2 + 5.6 * (((t - 0.12) / 0.28) ** 0.7)
    return 7.8 * (1.0 - (t - 0.40) / 0.60) ** 1.25 + 0.7


def icon_polygon_ponytail(d: ImageDraw.ImageDraw, s: float, accent: Color) -> None:
    """The tress she throws as a tether: gathered root, band, flare, and a long
    S tapering to a point. Built as a run of discs along a Bezier with the width
    profile above, because the two obvious constructions both read as something
    else -- a constant-width stroke with a ball on one end is a WAND, and a
    monotonic taper is a BALLOON. The ponytail is a grab, not a weapon."""
    curve = _cubic((24, 9), (41, 23), (17, 41), (43, 56))
    n = len(curve) - 1
    for pass_colour, pad in ((rgba("#05070D"), 1.6), (with_alpha(accent, 245), 0.0)):
        for i, (x, y) in enumerate(curve):
            r = _tress_radius(i / n) + pad
            d.ellipse(bbox(x * s, y * s, r * 2 * s, r * 2 * s), fill=pass_colour)
    # a lighter inner strand along the upper edge, so the mass reads as hair
    for i, (x, y) in enumerate(curve):
        t = i / n
        if not 0.18 < t < 0.86:
            continue
        r = _tress_radius(t) * 0.34
        d.ellipse(
            bbox((x - 1.7) * s, (y - 2.0) * s, r * 2 * s, r * 2 * s),
            fill=with_alpha(accent, 130),
        )
    # the cut root above the band: three short hairs, fanned
    for tip in ((19, 5), (25, 4), (30, 7)):
        d.line(
            [(24 * s, 11 * s), (tip[0] * s, tip[1] * s)],
            fill=with_alpha(accent, 225),
            width=max(1, int(2.4 * s)),
        )
    # the band, gripping at the pinch the profile leaves for it
    bx, by = curve[int(n * 0.12)]
    d.rounded_rectangle(
        ((bx - 5.5) * s, (by - 3.0) * s, (bx + 5.5) * s, (by + 3.0) * s),
        radius=1.5 * s,
        fill=rgba("#6B5536"),
        outline=rgba("#05070D"),
        width=max(1, int(1.5 * s)),
    )


# ---- Held-item ground props ---------------------------------------------------
#
# Rendered into the same `sprites/props/` directory as the gauntlet props, by the
# same `write_gauntlet_props`, and consumed at runtime through `HeldItemArt` in
# `game/ambition_content/src/items/held_visuals.rs` -- each `key` here is the
# held-item id the Rust side registers, and each `filename` is the path that
# entry points at.
#
# They are deliberately NOT in `GAUNTLET_ICON_SPECS`: that list is the population
# `scripts/check_gauntlet_props_are_rendered.py` compares against the game's
# `GAUNTLET_PROP_IDS`, so an entry here would be reported there as a drawing the
# game declares no gauntlet prop for.
HELD_ITEM_ICON_SPECS: List[IconSpec] = [
    IconSpec(
        "polygon_bomb",
        "polygon_bomb.png",
        "held_item",
        "Projectile Polygon's thrown charge",
        "#FFB03A",
        "polygon_bomb",
    ),
    IconSpec(
        "polygon_mine",
        "polygon_mine.png",
        "held_item",
        "the remote mine her down-smash leaves",
        "#FF5E5E",
        "polygon_mine",
    ),
    IconSpec(
        "polygon_ponytail",
        "polygon_ponytail.png",
        "held_item",
        "the tress she throws as a tether",
        "#E86AC8",
        "polygon_ponytail",
    ),
]

DRAWERS: Dict[str, Callable[[ImageDraw.ImageDraw, float, Color], None]] = {
    "blink": icon_blink,
    "dash": icon_dash,
    "double_jump": icon_double_jump,
    "wall_jump": icon_wall_jump,
    "ledge_grab": icon_ledge_grab,
    "climb": icon_climb,
    "swim": icon_swim,
    "fastfall": icon_fastfall,
    "hover": icon_hover,
    "slash": icon_slash,
    "block": icon_block,
    "projectile": icon_projectile,
    "charge": icon_charge,
    "stomp": icon_stomp,
    "interact": icon_interact,
    "map": icon_map,
    "radio": icon_radio,
    "health": icon_health,
    "key": icon_key,
    "coin": icon_coin,
    "shockwave": icon_shockwave,
    "volley": icon_volley,
    "beam": icon_beam,
    "vortex": icon_vortex,
    "sentry": icon_sentry,
    "dive": icon_dive,
    "meteor": icon_meteor,
    "bomb": icon_bomb,
    "polygon_bomb": icon_polygon_bomb,
    "polygon_mine": icon_polygon_mine,
    "polygon_ponytail": icon_polygon_ponytail,
    "grapple": icon_grapple,
    "gravity_grenade": icon_gravity_grenade,
    "mark_recall": icon_mark_recall,
    "blink_crystal": icon_blink_crystal,
    "fireball": icon_fireball,
    "ability_fireball": icon_ability_fireball,
    "ability_eye_laser": icon_ability_eye_laser,
    "ability_lightning": icon_ability_lightning,
}


def render_icon(
    spec: IconSpec, size: Tuple[int, int] = (64, 64), supersample: int = 4
) -> Image.Image:
    s = max(1, int(supersample))
    img = Image.new("RGBA", (size[0] * s, size[1] * s), (0, 0, 0, 0))
    d = blending_draw(img)
    accent = rgba(spec.accent)
    _base(d, float(s), accent)
    DRAWERS[spec.drawer](d, float(s), accent)
    return img.resize(size, RESAMPLING.LANCZOS)


def render_item_object(
    spec: IconSpec, size: Tuple[int, int] = (64, 64), supersample: int = 4
) -> Image.Image:
    """Like `render_icon` but WITHOUT the `_base` panel -- the drawer's shape is
    the whole sprite, so it reads as a physical item on the ground rather than a
    symbol on a tile. Used for the wielded held-item ground props. No baked drop
    shadow (the ECS visual layer owns cast shadows; a baked one would shift the
    alpha bbox and float the item)."""
    if spec.drawer in PICTURES:
        return PICTURES[spec.drawer]()
    s = max(1, int(supersample))
    img = Image.new("RGBA", (size[0] * s, size[1] * s), (0, 0, 0, 0))
    d = blending_draw(img)
    DRAWERS[spec.drawer](d, float(s), rgba(spec.accent))
    return img.resize(size, RESAMPLING.LANCZOS)


def _grapple_picture() -> Image.Image:
    # Keep the grip on the horizontal centerline. Publish at 4 texels per
    # world pixel (32 x 24 in held_item_art.ron).
    s = 8
    img = Image.new("RGBA", (64 * s, 64 * s))
    icon_grapple(blending_draw(img), s, rgba("#C9A24B"))
    img = img.crop((0, 8 * s, 64 * s, 56 * s))
    return resize_transparent_sprite(img, (128, 96))


def _grapple_inventory_icon(picture: Image.Image) -> Image.Image:
    # Turn the same physical object diagonally. Keep a clear margin in the
    # square UI slot. Do not add a panel or a shadow.
    turned = rotate_transparent_sprite(picture, 38, expand=True)
    turned = turned.crop(turned.getbbox())
    scale = 58 / max(turned.size)
    turned = resize_transparent_sprite(
        turned, tuple(round(v * scale) for v in turned.size)
    )
    icon = Image.new("RGBA", (64, 64))
    icon.alpha_composite(turned, ((64 - turned.width) // 2, (64 - turned.height) // 2))
    return icon


def _puppy_slug_gun_picture() -> Image.Image:
    from ..props._puppy_slug_gun_art import picture

    return picture()


#: Items drawn as props of their own, at their own size and aspect, not as a
#: 64x64 drawer: the picture is the whole sprite (``held_item_art.ron`` sizes
#: it in the world).
PICTURES: Dict[str, Callable[[], Image.Image]] = {
    "puppy_slug_gun": _puppy_slug_gun_picture,
    "grapple": _grapple_picture,
}


def write_icon_contact_sheet(
    out_dir: Path, icon_paths: List[Path], columns: int = 5
) -> Path:
    thumbs = [Image.open(path).convert("RGBA") for path in icon_paths]
    cell = 80
    rows = max(1, math.ceil(len(thumbs) / columns))
    sheet = Image.new("RGBA", (columns * cell, rows * cell), (18, 20, 28, 255))
    for i, img in enumerate(thumbs):
        x = (i % columns) * cell + 8
        y = (i // columns) * cell + 8
        sheet.alpha_composite(img, (x, y))
    path = out_dir / "ability_icon_contact_sheet.png"
    sheet.save(path)
    return path


def write_item_icons(
    out_dir: str | Path, *, size: Tuple[int, int] = (64, 64)
) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: List[Path] = []
    icon_paths: List[Path] = []
    manifest = []
    for spec in ICON_SPECS:
        path = out_dir / spec.filename
        render_icon(spec, size).save(path)
        icon_paths.append(path)
        outputs.append(path)
        manifest.append(asdict(spec) | {"width": size[0], "height": size[1]})
    manifest_path = out_dir / "ability_icon_manifest.yaml"
    manifest_path.write_text(
        yaml.safe_dump({"icons": manifest}, sort_keys=False), encoding="utf8"
    )
    outputs.append(manifest_path)
    outputs.append(write_icon_contact_sheet(out_dir, icon_paths))
    return outputs


ITEM_PROP_SPECS = (*GAUNTLET_ICON_SPECS, *HELD_ITEM_ICON_SPECS, *ABILITY_ITEM_ICON_SPECS)


def write_gauntlet_props(
    out_dir: str | Path, *, size: Tuple[int, int] = (64, 64)
) -> List[Path]:
    """Render ground-item and inventory icons into ``out_dir`` (the sandbox
    ``sprites/props/`` dir). Unlike ``write_item_icons`` (the review-only ability
    set), these icons ARE consumed by the runtime via ``item_pickup::item_sprite``
    / ``ItemArt`` — one ``gauntlet_<id>.png`` per wielded gauntlet, plus the
    ``HELD_ITEM_ICON_SPECS`` ground props (``polygon_*.png``), which land in the
    same directory and are resolved by ``HeldItemArt`` rather than ``ItemArt``.
    The equipped projectile abilities use separate panel-free inventory icons.
    """
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: List[Path] = []
    for spec in ITEM_PROP_SPECS:
        path = out_dir / spec.filename
        # Panel-free render: the gauntlets/held-items read as items lying on the
        # ground, not symbols on a square tile (the `_base` panel).
        picture = render_item_object(spec, size)
        picture.save(path)
        outputs.append(path)
        if spec.key == "grapple":
            icon_path = out_dir / "grapple_icon.png"
            _grapple_inventory_icon(picture).save(icon_path)
            outputs.append(icon_path)
    return outputs


# ---- World props (taller than icons) ------------------------------------------
#
# Not 64x64 symbols: free-standing world prop sprites with their own aspect.
# TODO(compat-remove): migrate the old shrine import path to `targets.props.shrine`, then
# remove this compatibility export.

from ..props.shrine import write_shrine_prop
from ambition_sprite2d_renderer.core.draw import blending_draw


def draw_mark_beacon(d: ImageDraw.ImageDraw, s: float) -> None:
    """A glowing recall beacon: a teal crystal pillar rising in a column of light,
    with the Mark/Recall diamond glyph + concentric rings at its heart. Stands at
    the dropped mark so the player can see where Blink will recall them to."""
    teal = rgba("#5ED6C0")
    outline = rgba("#05070D")
    w = max(1, int(2 * s))
    # Column of light rising to the sky (two nested translucent wedges).
    d.polygon(scaled([(24, 3), (34, 98), (14, 98)], s), fill=with_alpha(teal, 36))
    d.polygon(scaled([(24, 14), (29, 94), (19, 94)], s), fill=with_alpha(teal, 58))
    # Outer glow around the crystal.
    d.ellipse(bbox(24 * s, 66 * s, 42 * s, 86 * s), fill=with_alpha(teal, 30))
    # Base plinth at the mark.
    d.polygon(
        scaled([(12, 105), (36, 105), (32, 96), (16, 96)], s),
        fill=rgba("#22303A"),
        outline=outline,
        width=w,
    )
    # Crystal pillar (tall diamond section) with a brighter inner core.
    d.polygon(
        scaled([(24, 26), (37, 64), (24, 100), (11, 64)], s),
        fill=with_alpha(teal, 150),
        outline=outline,
        width=w,
    )
    d.polygon(
        scaled([(24, 40), (31, 64), (24, 88), (17, 64)], s), fill=with_alpha(teal, 215)
    )
    d.line(
        scaled([(24, 26), (24, 100)], s),
        fill=rgba("#FFFFFF", 170),
        width=max(1, int(1.5 * s)),
    )
    # Concentric recall rings + the bright diamond glyph at the heart.
    for r, a in [(28, 70), (19, 115)]:
        d.ellipse(
            bbox(24 * s, 66 * s, r * s, r * s),
            outline=with_alpha(teal, a),
            width=max(1, int(1.3 * s)),
        )
    d.polygon(
        scaled([(24, 57), (31, 66), (24, 75), (17, 66)], s),
        fill=rgba("#EAFFFB", 240),
        outline=outline,
    )
    # Apex spark crowning the column.
    for r, a in [(8, 95), (4, 185)]:
        d.ellipse(bbox(24 * s, 8 * s, r * s, r * s), fill=with_alpha(teal, a))
    d.ellipse(bbox(24 * s, 8 * s, 3 * s, 3 * s), fill=rgba("#FFFFFF", 235))


def render_mark_beacon(
    size: Tuple[int, int] = (48, 112), supersample: int = 4
) -> Image.Image:
    s = max(1, int(supersample))
    img = Image.new("RGBA", (size[0] * s, size[1] * s), (0, 0, 0, 0))
    draw_mark_beacon(blending_draw(img), float(s))
    return img.resize(size, RESAMPLING.LANCZOS)


def write_mark_beacon_prop(
    out_dir: str | Path, *, size: Tuple[int, int] = (48, 112)
) -> Path:
    """Render the Mark/Recall world beacon into ``out_dir`` (the sandbox
    ``sprites/props/`` dir) as ``mark_beacon.png``. Consumed at runtime by
    ``mark_recall::sync_mark_beacon_visual`` -- the persistent marker at the
    dropped recall point. 3:7 aspect; the runtime ``custom_size`` scales it."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "mark_beacon.png"
    render_mark_beacon(size).save(path)
    return path


# ---- Tack-on target API -------------------------------------------------------
#
# One module, one target ("item_icons") that batches every ability/item
# icon in `ICON_SPECS` into a single output dir.

TARGET_NAME = "item_icons"
SHEET_FILES = (
    *[spec.filename for spec in ICON_SPECS],
    "ability_icon_manifest.yaml",
    "ability_icon_contact_sheet.png",
)


def render(out_dir: str | Path, **opts) -> List[Path]:
    """Render every ability/item icon in ``ICON_SPECS`` into ``out_dir``."""
    size = opts.get("size", (64, 64))
    return write_item_icons(out_dir, size=size)


def render_props(out_dir: str | Path, **opts) -> List[Path]:
    return write_gauntlet_props(out_dir) + [write_mark_beacon_prop(out_dir)]


TARGETS = {
    "item_icons": {"render": render, "sheet_files": SHEET_FILES},
    "item_props": {"render": render_props, "install_subdir": "props",
                   "sheet_files": [spec.filename for spec in ITEM_PROP_SPECS] + ["grapple_icon.png", "mark_beacon.png"]},
}
