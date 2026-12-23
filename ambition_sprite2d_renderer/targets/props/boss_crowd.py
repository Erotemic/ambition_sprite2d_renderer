"""The front rows at the bossofthegame's last show (``docs/planning/game/final-boss.md``).

A strip of the audience on a balcony, seen under a lighting truss, with light
sticks: triangles on short handles. Each row is two beats of *Make No
Mistakes* (0.8 s), so a loop keeps the song's time.

* ``idle``: they sway for him, in pink.
* ``his_solo``: they jump for him, all lights up.
* ``hush``: he missed. The lights go down, and hands go to heads.
* ``yours``: they sway for you, in cyan and gold.
* ``yours_roar``: they jump for you.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from typing import List, Tuple

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ...authoring.sheet_build import build_sheet

TARGET_NAME = "boss_crowd"
FRAME_SIZE = (360, 132)
SCALE = 3
COUNT, MS = 8, 100
#: The published frame. A row of eight is under 4096 px wide, which each device draws.
DRAWN = (498, 183)
ROWS = [("idle", COUNT, MS), ("his_solo", COUNT, MS), ("hush", COUNT, MS), ("yours", COUNT, MS), ("yours_roar", COUNT, MS)]
SHEET_FILES = tuple(f"{TARGET_NAME}{s}" for s in ("_spritesheet.png", "_spritesheet.yaml", "_spritesheet.ron", "_actor.ron"))
ACTOR_METADATA = {
    "actor": {"character_id": "prop_boss_crowd", "display_name": "The Front Rows"},
    "body": {"body_plan": "Prop", "body_kind": "Standard", "mass_class": "Heavy", "locomotion_hint": "Stationary", "traits": ["prop", "crowd"]},
    "brain": {"default_preset": "stand_still"}, "actions": {"default_preset": "peaceful"},
    "animation_bindings": {"default": {"animation": "idle", "events": []}},
    "tags": ["prop", "crowd", "boss_stage"],
}

PINK = ((255, 74, 164), (255, 196, 226))
CYAN = ((52, 226, 255), (214, 252, 255))
GOLD = ((255, 188, 64), (255, 240, 196))
#: Back rows are lighter, as the haze of the show is between.
BODIES = ((44, 25, 68), (32, 18, 53), (20, 11, 36))
RIMS = ((86, 48, 112), (74, 40, 102), (60, 32, 88))
#: How bright the light sticks are, at rest and when they jump. The fight is
#: over their heads, and its notes must be the bright things.
STICKS, STICKS_UP = 0.42, 0.80


@dataclass(frozen=True)
class Fan:
    """One person of the audience."""

    x: float
    row: int
    height: float
    head: float
    hair: int
    lead: float
    stick: bool
    gold: bool
    both: bool


def _fans() -> List[Fan]:
    rng = random.Random(150)
    out = []
    for row, (n, base) in enumerate(((15, 72.0), (13, 59.0), (11, 45.0))):
        for i in range(n):
            step = FRAME_SIZE[0] / n
            out.append(Fan(x=(i + 0.5) * step + rng.uniform(-0.22, 0.22) * step, row=row, height=base + rng.uniform(-6, 7), head=rng.uniform(7.6, 9.4),
                           hair=rng.randrange(6), lead=rng.uniform(-0.05, 0.05), stick=rng.random() < 0.40, gold=rng.random() < 0.4, both=rng.random() < 0.3))
    return out


FANS = _fans()


def _tri(x: float, y: float, r: float, turn: float) -> List[Tuple[float, float]]:
    return [(x + r * math.sin(turn + i * math.tau / 3), y - r * math.cos(turn + i * math.tau / 3)) for i in range(3)]


def _hair(d: ImageDraw.ImageDraw, fan: Fan, x: float, y: float, color, s: float) -> None:
    h = fan.head
    box = lambda cx, cy, rx, ry: [((cx - rx) * s), ((cy - ry) * s), ((cx + rx) * s), ((cy + ry) * s)]
    if fan.hair == 1:
        d.ellipse(box(x, y - h * 1.15, h * 0.5, h * 0.46), fill=color)
    elif fan.hair == 2:
        d.ellipse(box(x, y - h * 0.15, h * 1.38, h * 1.3), fill=color)
    elif fan.hair == 3:
        d.polygon([((x + a * h) * s, (y - b * h) * s) for a, b in ((-0.9, 0.3), (-0.7, 1.4), (-0.25, 0.95), (0.05, 1.7), (0.35, 0.95), (0.8, 1.35), (0.9, 0.3))], fill=color)
    elif fan.hair == 4:
        d.rounded_rectangle(box(x, y + h * 0.5, h * 1.08, h * 1.45), radius=h * 0.9 * s, fill=color)
    elif fan.hair == 5:
        d.rectangle(box(x, y - h * 0.72, h * 1.02, h * 0.42), fill=color)
        d.rectangle(box(x + h * 0.9, y - h * 0.42, h * 0.7, h * 0.14), fill=color)


def _limb(d: ImageDraw.ImageDraw, pts, width: float, color, s: float) -> None:
    d.line([(px * s, py * s) for px, py in pts], fill=color, width=max(1, round(width * s)), joint="curve")
    for px, py in (pts[0], pts[-1]):
        r = width / 2
        d.ellipse([(px - r) * s, (py - r) * s, (px + r) * s, (py + r) * s], fill=color)


#: The top of the balcony's front, and the lamps along it.
RAIL = 104
LAMPS = 12


def _balcony(out: Image.Image, s: int, t: float, yours: bool, hush: bool) -> None:
    """The front of the balcony they stand on: panels under a rail, and a row
    of lamps that run on the beat. Its ends are flat, so strips join."""
    w, h = FRAME_SIZE
    d = ImageDraw.Draw(out)
    d.rectangle([0, RAIL * s, w * s, h * s], fill=(17, 10, 32, 255))
    for k in range(6):
        x0, x1 = k * w / 6 + 3, (k + 1) * w / 6 - 3
        d.rounded_rectangle([x0 * s, (RAIL + 8) * s, x1 * s, (h - 5) * s], radius=3 * s, fill=(30, 18, 52, 255), outline=(58, 34, 90, 255), width=s)
    d.rectangle([0, RAIL * s, w * s, (RAIL + 5) * s], fill=(74, 46, 104, 255))
    d.rectangle([0, RAIL * s, w * s, (RAIL + 1.4) * s], fill=(164, 108, 196, 255))
    d.rectangle([0, (h - 2) * s, w * s, h * s], fill=(74, 46, 104, 255))
    lit = Image.new("RGBA", out.size)
    ld = ImageDraw.Draw(lit)
    for k in range(LAMPS):
        on = 0.25 if hush else 0.15 + 0.35 * max(0.0, math.cos(math.tau * (2 * t - k / 4)))
        color = ((GOLD if k % 3 == 0 else CYAN) if yours else PINK)[0]
        x, y = (k + 0.5) * w / LAMPS, RAIL + 15
        ld.polygon([(px * s, py * s) for px, py in _tri(x, y, 4.2, math.pi)], fill=color + (int(255 * on),))
    glow = lit.convert("RGBa").filter(ImageFilter.GaussianBlur(3 * s)).convert("RGBA")
    out.alpha_composite(glow)
    out.alpha_composite(lit)


def render_frame(row: str, index: int, count: int) -> Image.Image:
    s = SCALE
    w, h = FRAME_SIZE
    t = index / count
    size = (w * s, h * s)
    out = Image.new("RGBA", size)
    lights = Image.new("RGBA", size)
    jump = row in ("his_solo", "yours_roar")
    hush = row == "hush"
    yours = row.startswith("yours")
    ld = ImageDraw.Draw(lights)
    for layer in range(3):
        body = Image.new("RGBA", size)
        d = ImageDraw.Draw(body)
        fill = BODIES[layer] + (255,)
        for fan in (f for f in FANS if f.row == layer):
            beat = math.tau * (t * 2.0 + fan.lead)
            sway = math.sin(math.tau * (t + fan.lead)) * (0.0 if hush else 5.0)
            hop = max(0.0, math.sin(beat)) * (9.0 if jump else 0.0 if hush else 2.0)
            x, y = fan.x + sway, h - fan.height - hop + (3.0 if hush else 0.0)
            shoulder = fan.head * 1.75
            d.rounded_rectangle([(x - shoulder) * s, (y + fan.head * 0.95) * s, (x + shoulder) * s, (h + 20) * s], radius=fan.head * 0.8 * s, fill=fill)
            d.ellipse([(x - fan.head) * s, (y - fan.head * 1.06) * s, (x + fan.head) * s, (y + fan.head * 1.06) * s], fill=fill)
            _hair(d, fan, x, y, fill, s)
            for side in ((-1, 1) if (fan.both or hush or jump) else (1,)):
                root = (x + side * shoulder * 0.82, y + fan.head * 1.5)
                if hush:
                    elbow = (x + side * shoulder * 1.35, y + fan.head * 0.2)
                    hand = (x + side * fan.head * 0.8, y - fan.head * 0.65)
                else:
                    lift = 27.0 + (7.0 if jump else 0.0)
                    lean = sway * 1.7 + side * (3.0 if jump else 5.0)
                    elbow = (root[0] + side * 3.0 + lean * 0.4, root[1] - lift * 0.5)
                    hand = (root[0] + lean, root[1] - lift - (4.0 * max(0.0, math.sin(beat)) if jump else 0.0))
                _limb(d, [root, elbow, hand], 4.2, fill, s)
                if fan.stick and side == 1 and not hush:
                    core_color, pale = (GOLD if fan.gold else CYAN) if yours else PINK
                    turn = (lean * 0.05) + 0.12 * math.sin(beat)
                    tip = (hand[0] + math.sin(turn) * 11, hand[1] - math.cos(turn) * 11)
                    dim = (0.62, 0.82, 1.0)[layer] * (STICKS_UP if jump else STICKS)
                    ld.line([(hand[0] * s, hand[1] * s), (tip[0] * s, tip[1] * s)], fill=core_color + (int(220 * dim),), width=round(1.8 * s))
                    ld.polygon([(px * s, py * s) for px, py in _tri(tip[0], tip[1], 6.4, turn)], fill=core_color + (int(255 * dim),))
                    ld.polygon([(px * s, py * s) for px, py in _tri(tip[0], tip[1], 3.4, turn)], fill=pale + (int(255 * dim),))
        # A thin rim of stage light on the top edge of each row.
        alpha = body.getchannel("A")
        rim = ImageChops.subtract(alpha, ImageChops.offset(alpha, 0, round(1.3 * s)))
        rim.paste(0, (0, 0, w * s, round(1.3 * s)))
        light = Image.new("RGBA", size, RIMS[layer] + (0,))
        light.putalpha(rim)
        body.alpha_composite(light)
        out.alpha_composite(body)
    glow = lights.convert("RGBa").filter(ImageFilter.GaussianBlur(5 * s)).convert("RGBA")
    glow.putalpha(glow.getchannel("A").point(lambda a: min(255, int(a * 1.1))))
    out.alpha_composite(glow)
    out.alpha_composite(lights)
    _balcony(out, s, t, yours, hush)
    return out.resize(DRAWN, Image.LANCZOS)


def render(out_dir, **opts):
    del opts
    out = build_sheet(target=TARGET_NAME, out_dir=Path(out_dir), rows=ROWS, render_fn=render_frame, frame_size=DRAWN,
                      auto_crop=False, trim=False, actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]
