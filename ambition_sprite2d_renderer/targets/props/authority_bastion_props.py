"""The foot of the Iron Bastion, the General's tower, at the east end of
Authority Plaza: the tower's concrete shaft rising out of the top of the
room, its navy banners, the Authority's gold triangle over a heavy
iron-bound door.

Drawn in the plaza's coordinates (`_district_props`) on the numbers of
`game/ambition_map_assets/ambition_content/generators/authority/make_specs.py`
(floor y 640; the tower's door, the room's own, x 2696..2744). The inside is
`military_tower_props.py`; its palette (the Gate Authority's: pale
stone, navy, gold) and its mark (the Authority's triangle) are the same.

Animations: ``idle``, 1 frame. No drop shadows: form shade on a thing's own
faces only.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import DoorLeaf, Piece, split_door, targets
from ._town_kit import box, mix, scale
from .military_tower_props import (BRASS, CONCRETE, CONCRETE_DARK, CREAM, OLIVE, OLIVE_DARK, OLIVE_LIGHT, PAL,
                                   STEEL, STEEL_DARK, STEEL_LIGHT, WOOD)

FLOOR = 640
X0, X1 = 2500, 2940
DOOR_X = 2720
DOOR_W, DOOR_H = 84, 132
CONCRETE_LIGHT = mix(CONCRETE, CREAM, 0.35)


def star(c, x, y, r, colour, inner=0.42):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * inner
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    c.put(c.mask(lambda p: p.poly(pts)), colour)


def roundel(c, x, y, r):
    """The Authority's mark: a gold triangle on a navy disc, gold-rimmed."""
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 4)), scale(BRASS, 0.75))
    c.put(c.mask(lambda p: p.ellipse(x, y, r + 2)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(x, y, r)), OLIVE)
    pts = [(x + r * 0.62 * math.cos(math.radians(a)), y - r * 0.62 * math.sin(math.radians(a))) for a in (90, 210, 330)]
    c.put(c.mask(lambda p: p.line(pts + [pts[0]], max(1.5, r * 0.18))), BRASS)


def banner(c, x, top, bottom, w=56):
    c.put(c.mask(box(x - w / 2 - 6, top - 6, x + w / 2 + 6, top)), scale(BRASS, 0.8))
    cloth = [(x - w / 2, top), (x + w / 2, top), (x + w / 2, bottom), (x, bottom - 22), (x - w / 2, bottom)]
    c.put(c.mask(lambda p: p.poly(cloth)), OLIVE_DARK)
    c.put(c.mask(lambda p: p.poly([(x - w / 2 + 4, top), (x + w / 2 - 4, top), (x + w / 2 - 4, bottom - 4),
                                    (x, bottom - 25), (x - w / 2 + 4, bottom - 4)])), OLIVE)
    c.put(c.mask(lambda p: [p.line([(x + s * (w / 2 - 9), top + 6), (x + s * (w / 2 - 9), bottom - 12)], 2) for s in (-1, 1)]), BRASS)
    roundel(c, x, top + 58, 18)


def bastion(c, _k):
    f = FLOOR
    # The shaft: concrete courses, a little lighter toward the middle.
    shaft = c.mask(box(X0, 0, X1, f))
    shade = (np.abs(c.x - (X0 + X1) / 2) / ((X1 - X0) / 2))[:, :, None]
    c.paint(shaft, np.asarray(CONCRETE_LIGHT, np.float32) * (1 - shade ** 2 * 0.45) + np.asarray(CONCRETE, np.float32) * (shade ** 2 * 0.45))
    c.put(shaft * c.mask(lambda p: [p.rect(X0, y, X1, y + 1.6) for y in range(24, f, 48)]), CONCRETE_DARK, 0.8)
    c.put(shaft * c.mask(lambda p: [p.rect(X0 + ((y // 48) % 2) * 60 + x, y, X0 + ((y // 48) % 2) * 60 + x + 1.6, y + 48)
                                    for y in range(24, f, 48) for x in range(0, X1 - X0, 120)]), CONCRETE_DARK, 0.6)
    rng = c.rand("pits")
    pits = [(rng.uniform(X0 + 8, X1 - 8), rng.uniform(10, f - 20), rng.uniform(1.0, 2.2)) for _ in range(120)]
    c.put(shaft * c.mask(lambda p: [p.ellipse(x, y, r) for x, y, r in pits]), CONCRETE_DARK, 0.5)
    # The corners: heavier quoins down each edge.
    for x in (X0, X1 - 22):
        c.put(c.mask(box(x, 0, x + 22, f)), CONCRETE)
        c.put(c.mask(lambda p: [p.rect(x, y + 2, x + 22, y + 22) for y in range(0, f, 48)]), CONCRETE_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x, y + 22, x + 22, y + 24) for y in range(0, f, 48)]), CONCRETE_DARK)
    # Arrow slits up the shaft.
    for x, y in ((2660, 70), (2780, 70), (2660, 230), (2780, 230)):
        c.put(c.mask(lambda p: p.arch(x - 7, y, x + 7, y + 64)), STEEL_DARK)
        c.put(c.mask(lambda p: p.arch(x - 4, y + 4, x + 4, y + 60)), (34, 38, 36))
    # A plinth along its foot.
    c.put(c.mask(box(X0 - 18, f - 44, X1 + 18, f)), CONCRETE_DARK)
    c.put(c.mask(box(X0 - 18, f - 44, X1 + 18, f - 38)), CONCRETE_LIGHT)
    c.put(c.mask(lambda p: [p.rect(x, f - 38, x + 1.6, f) for x in range(X0, X1 + 18, 64)]), scale(CONCRETE_DARK, 0.85))
    # The banners, either side.
    banner(c, 2580, 150, 420)
    banner(c, 2860, 150, 420)
    # The doorway: a deep round-headed arch in a steel frame.
    x0, x1 = DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2
    top = f - DOOR_H
    c.put(c.mask(lambda p: p.arch(x0 - 22, top - 22, x1 + 22, f)), CONCRETE_DARK)
    c.put(c.mask(lambda p: p.arch(x0 - 14, top - 14, x1 + 14, f)), STEEL)
    c.put(c.mask(lambda p: p.arch(x0 - 9, top - 9, x1 + 9, f)), STEEL_DARK)
    door = c.mask(lambda p: p.arch(x0, top, x1, f))
    c.paint(door, c.ramp([(top, mix(WOOD, CREAM, 0.12)), (f, scale(WOOD, 0.8))]))
    c.put(door * c.mask(lambda p: [p.line([(x, top), (x, f)], 1.4) for x in (DOOR_X - 28, DOOR_X - 14, DOOR_X, DOOR_X + 14, DOOR_X + 28)]), scale(WOOD, 0.62))
    # Iron straps and studs.
    for y in (top + 52, f - 58, f - 22):
        c.put(door * c.mask(box(x0, y, x1, y + 7)), STEEL_DARK)
        c.put(door * c.mask(box(x0, y, x1, y + 2.4)), STEEL_LIGHT)
        c.put(c.mask(lambda p: [p.ellipse(x, y + 3.5, 1.8) for x in range(int(x0 + 8), int(x1), 13)]), STEEL_LIGHT)
    c.put(c.mask(lambda p: p.line([(DOOR_X, top + 6), (DOOR_X, f)], 2.2)), scale(WOOD, 0.5))
    for x in (DOOR_X - 10, DOOR_X + 10):
        c.put(c.mask(lambda p: p.ring(x, f - 72, 5, 2)), BRASS)
    # The faction's mark over the door.
    roundel(c, DOOR_X, top - 52, 26)
    # Sentry lamps by the door.
    for x in (x0 - 40, x1 + 40):
        c.put(c.mask(box(x - 3, f - 150, x + 3, f - 120)), STEEL_DARK)
        c.put(c.mask(lambda p: p.rect(x - 10, f - 176, x + 10, f - 146)), STEEL_DARK)
        c.put(c.mask(lambda p: p.rect(x - 7, f - 172, x + 7, f - 150)), (255, 214, 140))
        c.put(c.mask(box(x - 12, f - 180, x + 12, f - 174)), STEEL)
    # A step at the door.
    c.put(c.mask(box(x0 - 20, f - 8, x1 + 20, f)), CONCRETE_LIGHT)
    c.put(c.mask(box(x0 - 20, f - 2, x1 + 20, f)), CONCRETE_DARK)


PIECES: Dict[str, Piece] = {
    "authority_iron_bastion": Piece((X0 - 24, 0, X1 + 24, FLOOR), bastion),
}

#: The arch's two leaves, down to the step.
_ARCH = (DOOR_X - DOOR_W / 2, DOOR_X + DOOR_W / 2)
split_door(PIECES, "authority_iron_bastion", "authority_bastion_door",
           (DoorLeaf((_ARCH[0], FLOOR - DOOR_H, DOOR_X, FLOOR - 8), round_top=DOOR_W / 2, arch=_ARCH),
            DoorLeaf((DOOR_X, FLOOR - DOOR_H, _ARCH[1], FLOOR - 8), round_top=DOOR_W / 2, arch=_ARCH, hinge="right")))

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
