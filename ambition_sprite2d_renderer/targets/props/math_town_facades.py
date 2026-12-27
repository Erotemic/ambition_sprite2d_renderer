"""House fronts of the Math town: scenery that stands behind the play.

Each is an LDtk `Prop` (decoration, no collision) whose picture is the front
of one house: limestone and whitewash, shutters, arched windows, rose windows
drawn with a compass, hexagonal tiles, a dome, chalk proofs on the walls. A
balcony or a flat roof a body can stand on is a one-way platform the room
places where the art draws it; the light top edge of a thing is where a body
can stand. A door drawn here is the picture of a door; the room puts the
door that is walked through over it.

Drawn with `_town_kit` in world units at `PX` pixels to the unit; the bottom
of the frame is the street. Each house is its own target (its own sheet), so
a room names the house it wants by its `kind`.

The look-dev these come from is `untracked/art-candidates/town/town_vertical.py`.

Animations:

- ``idle``: 1 frame.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import numpy as np
from PIL import Image

from ...authoring.sheet_build import build_sheet
from ._town_kit import Canvas, Kit, box, mix, scale

#: Pixels of the frame to one world unit.
PX = 2
#: Room round the house in the frame, for eaves, signs and lamps.
MARGIN = 24

PAL = {
    "stone": (214, 206, 190), "stone_light": (246, 240, 226), "trim": (246, 242, 232), "dark": (40, 52, 70),
    "glass_top": (110, 170, 214), "glass_low": (50, 90, 130), "lamp": (255, 210, 140), "wood": (96, 70, 52),
    "leaf": (70, 128, 80), "iron": (36, 48, 64), "brass": (200, 150, 70), "glaze": (226, 180, 70),
}
LIMESTONE = (228, 216, 192)
WHITE = (246, 244, 238)
BLUE = (60, 110, 180)
TERRACOTTA = (184, 100, 70)
CHALK = (252, 252, 246)
OCHRE = (232, 206, 160)


def rose(c: Canvas, k: Kit, cx: float, cy: float, r: float, tag) -> None:
    """A rose window drawn with a compass: six circles through the centre."""
    k.glass(c.mask(lambda p: p.ellipse(cx, cy, r)), 0.0, cy - r, cy + r, tag)
    clip = c.mask(lambda p: p.ellipse(cx, cy, r))
    c.put(c.mask(lambda p: ([p.ring(cx + r * 0.5 * math.cos(a), cy + r * 0.5 * math.sin(a), r * 0.5, 0.8) for a in np.linspace(0, math.tau, 7)[:-1]], p.ring(cx, cy, r * 0.5, 0.8))) * clip, PAL["trim"])
    c.put(c.mask(lambda p: p.ring(cx, cy, r + 1.2, 2.6)), PAL["trim"])


def chalk_proof(c: Canvas, x: float, y: float, s: float = 1.0) -> None:
    """Pythagoras in chalk: a right triangle with a square on each side."""
    a, b = 18 * s, 24 * s
    pts = [(x, y), (x + b, y), (x, y - a)]
    c.put(c.mask(lambda p: (
        p.line(pts + [pts[0]], 0.6),
        p.line([(x, y), (x, y + b), (x + b, y + b), (x + b, y)], 0.5),
        p.line([(x, y), (x - a, y), (x - a, y - a), (x, y - a)], 0.5),
        p.line([(x, y - a), (x + a, y - a - b), (x + a + b, y - b), (x + b, y)], 0.5),
        p.line([(x + 3, y), (x + 3, y - 3), (x, y - 3)], 0.4),
    )), CHALK, 0.6)


def spiral_rail(c: Canvas, x0: float, x1: float, y: float) -> None:
    """A railing whose panels are golden spirals in iron."""
    c.put(c.mask(lambda p: (p.rect(x0, y - 14, x1, y - 12.8), p.rect(x0, y - 1.2, x1, y))), PAL["iron"])
    phi = (1 + 5 ** 0.5) / 2

    def spirals(p):
        for x in np.arange(x0 + 7, x1 - 4, 14):
            pts = []
            for i in range(60):
                th = i / 59 * 3.2 * math.pi
                r = 6.0 * phi ** (-th / (math.pi / 2))
                pts.append((x + r * math.cos(th), y - 7 + r * math.sin(th)))
            p.line(pts, 0.6)
            p.rect(x + 6.6, y - 13, x + 7.3, y)

    c.put(c.mask(spirals), PAL["iron"])


def dome(c: Canvas, x0: float, x1: float, eave: float, colour, wall) -> None:
    cx = (x0 + x1) / 2
    r = (x1 - x0) * 0.38
    m = c.mask(lambda p: p.ellipse(cx, eave, r, r * 0.9)) * (c.y < eave)
    c.put(m, colour)
    c.tone(c.mask(lambda p: p.ellipse(cx - r * 0.3, eave - r * 0.5, r * 0.5, r * 0.35), blur=r * 0.15) * m, 0.25)
    c.tone(m * np.clip((c.x - cx) / r, 0, 1), -0.2)
    c.put(c.mask(box(x0 - 4, eave - 3, x1 + 4, eave + 2)), mix(wall, (255, 255, 250), 0.3))
    c.put(c.mask(box(cx - 2, eave - r * 0.9 - 10, cx + 2, eave - r * 0.9 + 1)), PAL["brass"])


def flat_roof(c: Canvas, x0: float, x1: float, eave: float, wall) -> None:
    """A flat roof a body can stand on: a parapet whose top is the walk line."""
    c.put(c.mask(box(x0 - 3, eave - 8, x1 + 3, eave)), mix(wall, (255, 255, 250), 0.2))
    c.put(c.mask(box(x0 - 3, eave - 8, x1 + 3, eave - 6.8)), (255, 255, 252))


#: Each house: its wall's width and height (units), and how to draw it on a
#: kit whose `ground` is the street. `x0`, `x1` are the wall's sides.
House = Tuple[float, float, float, Callable[[Canvas, Kit, float, float, float], None]]


def _rose_house(c, k, x0, x1, g):
    eave = g - 330
    k.wall(x0, eave, x1, g, LIMESTONE, "limestone", tag="rose")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    for cx in (x0 + 30, x1 - 30):
        k.window(cx, eave + 40, 14, 28, "arch", tag=("rose", cx))
    # A large compass construction is the main window of this house.
    rose(c, k, x0 + w / 2, eave + 88, 39, "rosewin")
    cx, cy = x0 + w / 2, eave + 88
    c.put(c.mask(lambda p: (p.ring(cx, cy, 47, 3), p.ring(cx, cy, 51, 1.5))), PAL["trim"])
    for a in np.linspace(0, math.tau, 13)[:-1]:
        c.put(c.mask(lambda p: p.line([(cx+43*math.cos(a),cy+43*math.sin(a)),(cx+50*math.cos(a),cy+50*math.sin(a))],1.7)), PAL["brass"])

    for cx in (x0 + 50, x1 - 40):
        k.window(cx, eave + 140, 16, 30, "arch", shutters=BLUE, tag=("rose2", cx))
    k.window(x0 + 40, eave + 220, 22, 40, "arch", tag="rose3")
    k.window(x1 - 44, g - 66, 30, 36, "arch", shutters=BLUE, tag="rose_low")
    chalk_proof(c, x0 + 76, g - 22, 0.9)
    flat_roof(c, x0, x1, eave, LIMESTONE)


def _dome_house(c, k, x0, x1, g):
    eave = g - 210
    k.wall(x0, eave, x1, g, WHITE, "plaster", tag="dome")
    k.eave_shade(x0, x1, eave, 5, 0.18)
    dome(c, x0, x1, eave, BLUE, WHITE)
    cx=(x0+x1)/2; r=(x1-x0)*.38
    for f in (-.75,-.42,0,.42,.75):
        pts=[(cx+f*r*math.cos(a),eave-r*.9*math.sin(a)) for a in np.linspace(0,math.pi/2,40)]
        c.put(c.mask(lambda p: p.line(pts,1.8)), (208,221,224))
    for f in (.28,.55,.78):
        yy=eave-r*.9*f; dx=r*math.sqrt(1-f*f)
        c.put(c.mask(lambda p: p.line([(cx-dx,yy),(cx+dx,yy)],1.4)), (196,212,223))
    k.window(x0 + 36, eave + 24, 16, 28, "arch", shutters=BLUE, tag="d1")
    k.window(x1 - 36, eave + 24, 16, 28, "arch", shutters=BLUE, tag="d2")
    k.window(x0 + 52, eave + 122, 44, 34, "rect", lit=0.2, tag="d3")
    k.window(x1 - 40, g - 66, 30, 36, "arch", shutters=BLUE, tag="d4")
    # The door that the balcony is for.
    k.window(x0 + 93, eave + 38, 24, 44, "arch", shutters=BLUE, sill=False, tag="d5")
    k.balcony(x0 + 66, x0 + 120, eave + 82, (232, 226, 214))
    k.awning(x0 + 16, x0 + 90, eave + 110, 12, ((246, 242, 232), BLUE))


def _tower_house(c, k, x0, x1, g):
    eave = g - 420
    k.wall(x0, eave, x1, g, (236, 226, 204), "limestone", tag="tower")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    k.window(x0 + w * 0.33, eave + 30, 14, 26, "rect", shutters=TERRACOTTA, tag="t1")
    k.window(x1 - w * 0.33, eave + 30, 14, 26, "rect", shutters=TERRACOTTA, tag="t2")
    k.window(x0 + w / 2, eave + 110, 16, 30, "arch", tag="t3")
    k.window(x0 + w / 2, eave + 200, 16, 30, "arch", flowers=(230, 80, 90), tag="t4")
    k.window(x0 + w * 0.33, eave + 290, 14, 26, "rect", tag="t5")
    k.window(x1 - w * 0.3, g - 62, 28, 32, "rect", shutters=TERRACOTTA, tag="t6")
    k.balcony(x0 + 16, x1 - 16, eave + 160, (232, 226, 214))
    k.hipped(x0, x1, eave, 34, (70, 120, 170), "hex", tag="troof")
    cx = (x0 + x1) / 2
    def half(t):
        return w / 2 * math.sqrt(1 + 4 * (t - .5)**2) / math.sqrt(2)
    left = [(cx-half(i/100),eave+420*i/100) for i in range(101)]
    right = [(cx+half(i/100),eave+420*i/100) for i in range(101)]
    silhouette = c.mask(lambda p: p.poly(left+right[::-1]))
    # Preserve the authored balcony and roof contacts, and the original
    # maximum width and height of the prop. Only the wall sides change.
    wall_region = (c.y >= eave+2) & (c.y < g) & ((c.y < eave+144) | (c.y > eave+165))
    c.alpha *= np.where(wall_region, silhouette, 1)
    for pts in (left,right):
        c.put(c.mask(lambda p: p.line(pts, 3.0)) * silhouette, PAL["trim"])
    # The diagonal stone ribs describe the ruled geometry of the tower.
    for dx in (-32,0,32):
        for sign in (-1,1):
            m = c.mask(lambda p: p.line([(cx+dx-sign*48,eave+6),(cx+dx+sign*48,g-8)],2.0))
            c.put(m * silhouette * (c.y<eave+144), (183,170,143), .72)



def function_roof(c, k, x0, x1, eave, peak, colour, tag, double=False):
    """Frontal analytic roof with the same extrema as the old gable."""
    left, right = x0-8, x1+8
    # The single roof is a parabola. The double roof is a sine-squared wave.
    # Both reach the original peak and eave. The room's bounds do not change.
    def height(t):
        return math.sin(2*math.pi*t)**2 if double else 4*t*(1-t)
    crest=[(left+(right-left)*i/64,eave-peak*height(i/64)) for i in range(65)]
    m=c.mask(lambda p:p.poly(crest+[(right,eave),(left,eave)]))
    c.put(m,colour)
    k._tiles(m,left,right,eave-peak,eave,colour,"clay",tag)
    c.put(c.mask(lambda p:p.line(crest,2.6)),mix(colour,(255,236,200),.42))
    c.put(c.mask(box(left,eave-1.2,right,eave+1.6)),scale(colour,.55))


def _shop_house(c, k, x0, x1, g):
    eave = g - 240
    k.wall(x0, eave, x1, g, OCHRE, "plaster", tag="shop")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    for cx in (x0 + w * 0.22, x0 + w * 0.5, x0 + w * 0.78):
        k.window(cx, eave + 24, 16, 28, "rect", shutters=(230, 214, 180), tag=("s", cx))
    k.window(x0 + 56, eave + 150, 60, 44, "rect", lit=0.3, tag="sw")
    k.window(x1 - 44, g - 66, 32, 36, "rect", lit=0.4, tag="s_low")
    k.awning(x0 + 18, x0 + 100, eave + 136, 14, ((240, 232, 210), (70, 120, 150)))
    k.ground = g
    k.sign(x1 + 2, eave + 120, 20, 15, (60, 80, 70), "cup")
    function_roof(c, k, x0, x1, eave, w * 0.3, TERRACOTTA, "sroof", double=True)
    k.chimney(x0 + w * 0.7, eave - w * 0.12, 10, 30, (196, 150, 110))


def _arcade_house(c, k, x0, x1, g):
    eave = g - 230
    k.wall(x0, eave, x1, g, (226, 210, 180), "stone", tag="arc")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    n = 4
    for i in range(n):
        cx = x0 + (i + 0.5) * w / n
        k.window(cx, eave + 24, 14, 26, "rect", shutters=TERRACOTTA, tag=("a", i))
    span = w / n
    for i in range(n):
        cx = x0 + (i + 0.5) * span
        if i != 2:
            k.window(cx, g - 76, span - 20, 44, "arch", lit=0.15, tag=("a_low", i))
    k.ground = g
    k.sign(x0 - 22, eave + 86, 22, 16, (40, 60, 90), "circle")
    function_roof(c, k, x0, x1, eave, w * 0.24, TERRACOTTA, "aroof")
    k.window(x0 + w / 2, eave - w * 0.13, 16, 16, "round", sill=False, tag="aoc")


def _gable_house(c, k, x0, x1, g):
    """A plastered house of the first terrace, green shutters and a cafe sign."""
    eave = g - 170
    wall = (238, 222, 196)
    k.wall(x0, eave, x1, g, wall, "plaster", tag="gable")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    green = (90, 130, 90)
    k.window(x0 + 40, eave + 30, 16, 28, "arch", shutters=green, tag="g1")
    k.window(x1 - 40, eave + 30, 16, 28, "arch", shutters=green, tag="g2")
    k.window(x0 + 40, eave + 102, 18, 30, "rect", flowers=(240, 200, 80), tag="g3")
    k.ground = g
    k.sign(x1 + 4, eave + 70, 22, 16, (60, 80, 70), "cup")
    function_roof(c, k, x0, x1, eave, w * 0.32, TERRACOTTA, "groof")
    chalk_proof(c, x0 + 70, g - 16, 0.7)


def _flat_house(c, k, x0, x1, g):
    """A narrow limestone house with a flat roof behind a spiral railing."""
    eave = g - 220
    k.wall(x0, eave, x1, g, LIMESTONE, "limestone", tag="flat")
    k.eave_shade(x0, x1, eave, 5, 0.22)
    w = x1 - x0
    k.window(x0 + w * 0.3, eave + 30, 12, 24, "rect", tag="f1")
    k.window(x1 - w * 0.3, eave + 30, 12, 24, "rect", tag="f2")
    k.window(x0 + w / 2, eave + 100, 14, 28, "arch", tag="f3")
    k.window(x0 + w / 2, g - 62, 28, 32, "arch", shutters=TERRACOTTA, tag="f4")
    flat_roof(c, x0, x1, eave, LIMESTONE)
    spiral_rail(c, x0, x1, eave - 8)


def _observatory(c, k, x0, x1, g):
    """The observatory on the summit: a white drum, a silver dome, its slit."""
    eave = g - 120
    k.wall(x0, eave, x1, g, WHITE, "plaster", tag="obs")
    k.eave_shade(x0, x1, eave, 5, 0.18)
    k.window(x0 + 40, eave + 22, 12, 24, "arch", tag="o1")
    k.window(x1 - 40, eave + 22, 12, 24, "arch", tag="o2")
    dome(c, x0, x1, eave, (200, 206, 214), WHITE)
    cx = (x0 + x1) / 2
    r = (x1 - x0) * 0.38
    c.put(c.mask(box(cx - 5, eave - r * 0.9 + 4, cx + 5, eave)) * (c.y < eave), PAL["dark"])
    for f in (.35,.68):
        pts=[(cx+r*f*math.cos(a),eave-r*.9*f*math.sin(a)) for a in np.linspace(0,math.pi,65)]
        c.put(c.mask(lambda p: p.line(pts,2.1)), (161,177,194))
    # A brass telescope through the slit, to the sky.
    c.put(c.mask(lambda p: p.line([(cx, eave - r * 0.55), (cx + 22, eave - r * 0.9 - 14)], 4.0)), PAL["brass"])


HOUSES: Dict[str, Tuple[float, float, Callable]] = {
    # name: (wall width, height of the frame over the street, draw)
    "math_house_rose": (170, 360, _rose_house),
    "math_house_dome": (180, 300, _dome_house),
    "math_house_tower": (120, 480, _tower_house),
    "math_house_shop": (200, 320, _shop_house),
    "math_house_arcade": (210, 300, _arcade_house),
    "math_house_gable": (170, 240, _gable_house),
    "math_house_flat": (100, 252, _flat_house),
    "math_observatory": (190, 220, _observatory),
}


def _frame_size(name: str) -> Tuple[int, int]:
    w, h, _ = HOUSES[name]
    return (int((w + 2 * MARGIN) * PX), int(h * PX))


def _draw(name: str) -> Image.Image:
    w, h, draw = HOUSES[name]
    fw, fh = w + 2 * MARGIN, h
    c = Canvas(name, fw, fh, origin=(0.0, 0.0), ppu=PX)
    k = Kit(c, PAL, sun=-1)
    k.ground = fh
    draw(c, k, MARGIN, MARGIN + w, fh)
    return c.image()


def _renderer(name: str):
    def render_frame(anim: str, frame_idx: int, nframes: int) -> Image.Image:
        del frame_idx, nframes
        if anim != "idle":
            raise ValueError(f"unknown animation: {anim}")
        return _draw(name)

    def frame_meta(anim: str, frame_idx: int, nframes: int) -> dict:
        del anim, frame_idx, nframes
        fw, fh = _frame_size(name)
        return {"anchors": {"foot": {"x": fw / 2, "y": float(fh)}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0}

    def render(out_dir: str | Path, **opts) -> List[Path]:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        outputs = build_sheet(
            target=name,
            rows=[("idle", 1, 400)],
            render_fn=render_frame,
            out_dir=out_dir,
            frame_size=_frame_size(name),
            frame_meta_fn=frame_meta,
            auto_crop=False,
            actor_metadata=_actor(name),
        )
        return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]

    return render


def _actor(name: str) -> dict:
    return {
        "actor": {"character_id": f"prop_{name}", "display_name": name.replace("_", " ").title()},
        "body": {"body_plan": "Prop", "body_kind": "Scenery", "mass_class": "Heavy", "locomotion_hint": "Static", "traits": ["prop", "house", "scenery"]},
        "brain": {"default_preset": "stand_still"},
        "actions": {"default_preset": "peaceful"},
        "animation_bindings": {"default": {"animation": "idle", "events": []}},
        "tags": ["prop", "house", "scenery"],
    }


TARGETS = {name: {"render": _renderer(name), "actor_metadata": _actor(name)} for name in HOUSES}

__all__ = ["HOUSES", "PX", "MARGIN", "TARGETS"]

# Scene Composer reads the original 2 px/world-unit logical frame.
SCENE_ASSETS = {name: {'size': _frame_size(name)} for name in HOUSES}


def source_frame(target, row, index, density=1):
    if row != 'idle' or index != 0 or density not in (1, 2, 3):
        raise ValueError('Math Town facade has one idle frame')
    image = _draw(target)
    if density != 1:
        image = image.resize(tuple(v*density for v in image.size), Image.Resampling.LANCZOS)
    return image, SCENE_ASSETS[target]['size']
