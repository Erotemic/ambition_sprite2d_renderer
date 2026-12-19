"""The Gram Reaper's *anchored* basis crystal: unbreakable, it slides on a rail.

Same family as `gram_reaper_basis_node` (cold diamond, bright centre, fixed
centre pivot) but read as heavy: a deep indigo body, a closed riveted ring in
place of the node's three prongs, and left/right rail fins that say "it moves
sideways when struck". Its hurt row shudders and streaks horizontally; it never
cracks. All frames share the (32, 32) pivot so runtime tethers do not swim.
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
from ...authoring.sheet_build import build_sheet

TARGET_NAME = "gram_reaper_basis_anchor"
FRAME_SIZE = (64, 64)
SUPER = 4
ROWS = [("idle", 8, 100), ("walk", 8, 100), ("hurt", 4, 75), ("death", 8, 75)]
ACTOR_METADATA = {
    "actor": {"character_id": TARGET_NAME, "display_name": "Basis Anchor"},
    "body": {"body_plan": "Amorphous", "body_kind": "Floating", "mass_class": "Heavy",
             "traits": ["spectral", "math", "anchored"], "locomotion_hint": "Float"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0}},
    "tags": ["math", "spectral", "boss_part"],
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
}

RING_R = 20.6
OUTLINE = (10, 12, 34, 255)


def _render_frame(animation: str, index: int, count: int) -> Image.Image:
    t = index / max(1, count-1)
    pulse = .5+.5*math.sin(index*math.tau/max(1, count))
    image = Image.new("RGBA", (64*SUPER, 64*SUPER))
    glow = Image.new("RGBA", image.size)
    g = ImageDraw.Draw(glow)
    d = ImageDraw.Draw(image)
    def pt(x, y): return (round(x*SUPER), round(y*SUPER))
    def poly(points, color): d.polygon([pt(*p) for p in points], fill=color)
    def line(points, color, width): d.line([pt(*p) for p in points], fill=color, width=round(width*SUPER), joint="curve")
    def ring(r, color, width, *, cx=32.0): d.ellipse([pt(cx-r, 32-r), pt(cx+r, 32+r)], outline=color, width=round(width*SUPER))
    def polar(angle, r, cx=32.0): return (cx+r*math.cos(angle), 32+r*math.sin(angle))
    def diamond(cx, cy, rx, ry, color): poly([(cx, cy-ry), (cx+rx, cy), (cx, cy+ry), (cx-rx, cy)], color)

    if animation == "death":
        # Heavier than the node's scatter: the ring sheds eight thick arcs that
        # drift out slowly, the body splits into four dark facets, and the
        # centre light collapses last.
        fade = (1-t)**1.3
        alpha = round(255*fade)
        for i in range(8):
            a = i*math.tau/8+.2*t
            r = RING_R+5*t
            seg = [polar(a+k*.09, r) for k in range(-3, 4)]
            line(seg, (24, 30, 78, alpha), 4.5*(1-.5*t))
            line(seg, (96, 132, 228, alpha), 1.6)
        for i, color in enumerate([(70, 96, 205), (40, 54, 150), (28, 36, 108), (52, 74, 178)]):
            a = -math.pi/4+i*math.pi/2
            cx, cy = polar(a, 3+9*t)
            s = 9*(1-.6*t)
            diamond(cx, cy, s*.75, s, color+(alpha,))
        core = 5*(1-t)
        if core > .3:
            diamond(32, 32, core, core*1.4, (226, 250, 255, alpha))
        return image.resize(FRAME_SIZE, Image.Resampling.LANCZOS)

    hurt = animation == "hurt"
    hit = 1-t if hurt else 0.0  # strike energy, strongest on the first hurt frame
    # A shove: the cage lags a little behind the body, alternating sides.
    shake = (1.2*hit if index % 2 == 0 else -0.8*hit) if hurt else 0.0

    g.ellipse([pt(6, 10), pt(58, 54)], fill=(58, 104, 236, round(52+18*pulse+70*hit)))
    image.alpha_composite(glow.filter(ImageFilter.GaussianBlur(4*SUPER)))

    if hurt:
        # Shove smear: faint afterimages of the cage either side.
        for side in (-1, 1):
            ring(RING_R+.8, (150, 206, 255, round(150*hit)), 1.4, cx=32+side*(2.5+3.5*hit))

    # Closed, unbroken ring: thick dark band, a steel line, four studs.
    ring_hi = (240, 252, 255, 255) if hurt and index == 0 else (108, 150, 236, 255)
    ring(RING_R+1.8, OUTLINE, 5.6, cx=32+shake)
    ring(RING_R+.6, (46, 62, 140, 255), 2.6, cx=32+shake)
    ring(RING_R+.2, ring_hi, 1.3, cx=32+shake)
    for i in range(4):
        a = math.pi/4+i*math.pi/2
        x, y = polar(a, RING_R+.4, 32+shake)
        diamond(x, y, 2.7, 2.7, OUTLINE)
        diamond(x, y, 1.6, 1.6, (196, 236, 255, 255))

    # Rail fins: bold arrowheads clamped over the ring's sides, pointing left
    # and right only (sideways travel; nothing on the vertical axis).
    for side in (-1, 1):
        x = 32+side*18.2+shake
        poly([(x, 22.8), (x+side*11.4, 32), (x, 41.2), (x+side*3.2, 32)], OUTLINE)
        poly([(x+side*1.5, 25.2), (x+side*9.6, 32), (x+side*1.5, 38.8), (x+side*4.4, 32)], (104, 168, 244, 255))
        poly([(x+side*1.5, 25.2), (x+side*9.6, 32), (x+side*4.4, 32)], (200, 238, 255, 255))

    if hurt:
        # Horizontal speed lines over the cage: sideways only, no crack.
        for dy, length in ((-9, 8), (-3.5, 11), (3.5, 11), (9, 8)):
            for side in (-1, 1):
                x0 = 32+side*(15+abs(dy)*.2)
                x1 = x0+side*length*(.5+.5*hit)
                line([(x0, 32+dy), (x1, 32+dy)], (222, 244, 255, round(70+185*hit)), 1.2)

    # Deep indigo diamond body, a touch broader than the node's.
    w = 14.2; h = 18.4
    top = (32, 32-h); right = (32+w, 32); bottom = (32, 32+h); left = (32-w, 32)
    poly([top, right, bottom, left], OUTLINE)
    iw, ih = w-2.3, h-2.9
    itop = (32, 32-ih); iright = (32+iw, 32); ibottom = (32, 32+ih); ileft = (32-iw, 32)
    poly([itop, (32, 32), ileft], (104, 132, 232, 255))
    poly([itop, iright, (32, 32)], (52, 70, 176, 255))
    poly([ileft, (32, 32), ibottom], (40, 52, 146, 255))
    poly([(32, 32), iright, ibottom], (24, 30, 96, 255))
    line([top, right, bottom, left, top], (150, 196, 255, 255) if not hurt else (236, 250, 255, 255), 1.2)

    # Solid bright centre: a square-set core inside a cyan halo diamond.
    r = 6.0+.5*pulse+1.5*hit
    diamond(32, 32, r, r*1.35, (120, 214, 255, 255))
    diamond(32, 32, r*.68, r*.92, (255, 255, 255, 255) if hurt else (228, 252, 255, 255))
    return image.resize(FRAME_SIZE, Image.Resampling.LANCZOS)


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame,
        out_dir=out_dir, frame_size=opts.get("frame_size", FRAME_SIZE), auto_crop=False,
        actor_metadata=ACTOR_METADATA, animation_key_map={name: name for name, _, _ in ROWS})
    return [outputs[k] for k in ("spritesheet", "yaml", "ron", "actor", "preview", "canonical", "canonical_transparent")]


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
