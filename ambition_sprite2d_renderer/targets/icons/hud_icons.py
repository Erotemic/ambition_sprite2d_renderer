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
    """The random pick, as a face: a fighter in shadow under a lifted hood,
    with a gold question mark where the face would be."""
    from ambition_sprite2d_renderer.authoring.common_draw import Canvas
    from ambition_sprite2d_renderer.core.curves import catmull_rom_path

    ink, cloth, fold, rim = (24, 18, 42, 255), (62, 46, 104, 255), (88, 68, 142, 255), (150, 128, 214, 255)
    c = Canvas((RANDOM_FIGHTER_SIZE,) * 2, 3)

    def blob(points, fill, edge=ink, w=6.0):
        c.poly(list(catmull_rom_path(points)), fill, edge, w)

    # Shoulders, then the hood and its peak, then the dark inside it.
    blob([(8, 262), (22, 214), (72, 190), (128, 184), (184, 190), (234, 214), (248, 262), (128, 290)], cloth)
    blob([(128, 14), (176, 28), (212, 76), (220, 136), (200, 190), (128, 218), (56, 190), (36, 136), (44, 76), (80, 28)], cloth)
    c.line(list(catmull_rom_path([(54, 146), (58, 84), (90, 42), (128, 28)], closed=False)), rim, 6)
    c.line(list(catmull_rom_path([(202, 146), (198, 84), (170, 46)], closed=False)), fold, 5)
    blob([(128, 46), (172, 62), (192, 112), (186, 164), (128, 196), (70, 164), (64, 112), (84, 62)], (18, 13, 34, 255))
    for x, lean in ((62, -10), (194, 10)):
        c.line([(x, 208), (x + lean, 252)], fold, 5)

    # Dark under gold, so the mark holds its shape when the square is small.
    # Stamped, not stroked: a thick line shows a notch at each joint.
    path = list(catmull_rom_path([(88, 92), (102, 68), (130, 58), (160, 70), (168, 96), (154, 118), (134, 132), (128, 156)], closed=False))
    hook = [(a[0] + (b[0] - a[0]) * k / 8, a[1] + (b[1] - a[1]) * k / 8) for a, b in zip(path, path[1:]) for k in range(8)]
    for colour, grow in ((ink, 5), ((240, 182, 58, 255), 0)):
        for at in hook:
            c.disk(at, 9.5 + grow, colour, None)
        c.disk((128, 180), 11.5 + grow, colour, None)
    for at in hook[16 : len(hook) // 2]:
        c.disk((at[0], at[1] - 3), 3, (255, 226, 132, 255), None)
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
