"""HUD icons — the tiny symbols a match's own readouts are drawn from.

Distinct from ``item_icons`` next door, which is ability/item art for review
builds and is not consumed by the game.  Everything here IS consumed, by the
declared-HUD renderer, so its filenames are a contract:
``ambition_demo_smash::STOCK_ICON_ASSET`` names ``hud_stock_icon.png``, its
``RANDOM_FIGHTER_ASSET`` names ``random_fighter.png``, and both are loaded by
path.

⚠ **drawn white with a dark rim on purpose.**  One icon has to read against a
bright stage and a dark one, and the panel around it is tinted by seat rather
than by this — a coloured icon would fight the colour that says whose panel it
is.  The rim is what keeps it visible on white.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from PIL import Image

from ambition_sprite2d_renderer.core.draw import blending_draw

TARGET_NAME = "hud_icons"
SHEET_FILES = ("hud_stock_icon.png", "random_fighter.png")

#: Rendered big and drawn small — the HUD asks for ~14px, and a 14px source
#: would alias the moment anything scaled it.
ICON_SIZE = (64, 64)


def render_stock_icon(size: Tuple[int, int] = ICON_SIZE) -> Image.Image:
    """One remaining life, as a faceted pip.

    A diamond rather than a circle or a head: the roster's own reference
    fighters are polygons, and a shape with corners survives being drawn at
    fourteen pixels far better than a smooth one, which turns to porridge.
    """
    w, h = size
    image = Image.new("RGBA", size, (0, 0, 0, 0))
    #  `blending_draw`, never a raw `ImageDraw.Draw`: a raw draw ASSIGNS alpha
    # rather than compositing it, so the translucent rim below would punch a hole
    # in whatever it overlapped instead of darkening it. `test_no_raw_imagedraw`
    # guards this on every content path, and it caught this file.
    draw = blending_draw(image)

    cx, cy = w / 2.0, h / 2.0
    # Slightly taller than wide, so a row of them reads as a row of tokens
    # rather than as a dotted line.
    rx, ry = w * 0.34, h * 0.42
    diamond = [(cx, cy - ry), (cx + rx, cy), (cx, cy + ry), (cx - rx, cy)]

    # The rim first, as a fatter diamond underneath — an outline drawn ON the
    # shape eats half the fill at this size.
    rim = 0.14
    outer = [
        (cx, cy - ry * (1.0 + rim)),
        (cx + rx * (1.0 + rim), cy),
        (cx, cy + ry * (1.0 + rim)),
        (cx - rx * (1.0 + rim), cy),
    ]
    draw.polygon(outer, fill=(18, 20, 28, 235))
    draw.polygon(diamond, fill=(245, 247, 252, 255))

    # One facet, top-left, so the pip has a direction and does not read as a
    # flat lozenge. Kept subtle: at 14px this is two or three pixels.
    facet = [(cx, cy - ry), (cx, cy), (cx - rx, cy)]
    draw.polygon(facet, fill=(198, 208, 226, 255))
    return image


#: The size of a portrait's `face` clip, which it stands beside.
RANDOM_FIGHTER_SIZE = 256


def render_random_fighter() -> Image.Image:
    """The random pick: a gold die in the air, a question mark on each side.

    An object, and gold: no fighter is either, so it cannot be taken for one."""
    from ambition_sprite2d_renderer.authoring.common_draw import Canvas
    from ambition_sprite2d_renderer.core.curves import catmull_rom_path

    ink = (58, 30, 14, 255)
    c = Canvas((RANDOM_FIGHTER_SIZE,) * 2, 3)

    # The near corner, and the three edges that leave it. A little turned, so
    # the die tumbles, and high, clear of the name under it.
    near, up, left, right = (128.0, 112.0), (11.0, -96.0), (-88.0, -36.0), (92.0, -50.0)
    down = (-up[0], -up[1])

    def at(u, v, eu, ev):
        return near[0] + eu[0] * u + ev[0] * v, near[1] + eu[1] * u + ev[1] * v

    # Each side: across, down it, its colour, its lit edge.
    sides = (
        (left, down, (226, 150, 42, 255), (246, 186, 84, 255)),
        (right, down, (186, 108, 30, 255), (216, 142, 56, 255)),
        (left, right, (255, 212, 98, 255), (255, 236, 164, 255)),
    )
    corners = [near, at(1, 0, left, down), at(1, 1, left, down), at(0, 1, left, down), at(1, 1, right, down),
               at(1, 0, right, down), at(1, 1, left, right)]
    outline = [corners[k] for k in (1, 2, 3, 4, 5, 6)]
    c.poly(outline, ink, ink, 16)
    for corner in outline:
        c.disk(corner, 8, ink, None)
    for across, along, fill, lit in sides:
        c.poly([at(u, v, across, along) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))], fill, ink, 5)
        c.line([at(u, v, across, along) for u, v in ((0.9, 0.09), (0.09, 0.09), (0.09, 0.9))], lit, 4)

    # The mark lies on its side of the die: drawn in the side's own two axes.
    hook = list(catmull_rom_path([(0.29, 0.36), (0.33, 0.22), (0.5, 0.16), (0.68, 0.24), (0.7, 0.40), (0.56, 0.52), (0.5, 0.66)], closed=False))
    dense = [(p[0] + (q[0] - p[0]) * k / 6, p[1] + (q[1] - p[1]) * k / 6) for p, q in zip(hook, hook[1:]) for k in range(6)]
    # `left` and the top run away from the reader's left to right, so those
    # marks are read from the far edge.
    for across, along, flip in ((left, down, True), (right, down, False), (left, right, True)):
        for u, v in (*dense, (0.5, 0.84)):
            c.disk(at(1 - u if flip else u, v, across, along), 7.5, ink, None)
    return c.finish()


def write_hud_icons(out_dir: str | Path, *, size: Tuple[int, int] = ICON_SIZE) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "hud_stock_icon.png"
    render_stock_icon(size).save(path)
    random = out_dir / "random_fighter.png"
    render_random_fighter().save(random)
    return [path, random]


def render(out_dir: str | Path, **opts) -> List[Path]:
    """Render every HUD icon into ``out_dir``."""
    return write_hud_icons(out_dir, size=opts.get("size", ICON_SIZE))
