"""The Pirate Sky Lookout (`pirate_sky_lookout`, PvN dimension): up the
ladder from the cove, the open deck of a raider of Captain Badely's, where the
crew keep their burning sharks.

Drawn in room coordinates (`_district_props`) on the level's own numbers
(edited in place: `tools/ambition_ldtk_tools/specs/scenery_overlay.py`): the
deck (y 720, the whole width), the captain's perch (x 80..272, y 480), the
crow's nest (x 960..1152, y 384), the way down to the cove (its door
x 592..688). The parts and the colours are those of the captain's own ship
(`voyage_ship_props`).

- `sky_lookout_deck`: the deck and the ship's side under it; a bat wing up
  behind it, whose fires are the engine's (`ignition_looks.ron`); the mast, the
  red sail with the captain's skull and the crow's nest; the perch with the
  wheel; the little house round the door; a hitching rail for the sharks with
  its fire bucket; a spyglass, an anti-shark gun and barrels.
- `sky_lookout_flag`: the captain's flag, which moves.

No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

from . import voyage_ship_props as ship
from ._district_props import Piece, targets
from ._toon_pen import box, oval, poly
from ._town_kit import box as rect
from .pirate_port_props import PAL, PLANK_DARK, PLANK_LIGHT, TIMBER, lantern, planks, post

W, DECK = 1280, 720
PERCH = (80, 272, 480)
NEST = (960, 1152, 384)
RIGGING_WALK = ((240, 480), (272, 480), (960, 384), (992, 384))
DOOR = (592, 688)
MAST_X, MAST_TOP = 1056, 130
#: The ends of the wing's spars, the leading one first.
WING_TIPS = ((196, 150), (112, 262), (168, 372), (262, 452))
#: Where the captain's flag (`voyage_ship_props.flag`) has its 0, 0.
FLAG_AT = (MAST_X - 148, MAST_TOP - 100)
BRASS = (206, 160, 76)
IRON = (52, 54, 60)


def _wing(p):
    """One of her bat wings, up behind the deck. Its baskets burn
    (`ignition_looks.ron`)."""
    ship._wing(p, ((474, DECK), (384, DECK)), (428, 330), WING_TIPS, (226, 106, 74), (176, 62, 66), (.45, .74), 15)


def _driver(p):
    """The red sail with the captain's skull, on the mast under the rigging."""
    def cloth():
        for q in range(1, 6):
            p.line(f"M {1048 - 46 * q},{432 + 3 * q} Q {1034 - 52 * q},530 {1046 - 50 * q},632", 1.8, (170, 56, 52))
        p.shape(poly([(966, 580), (1000, 583), (997, 610), (963, 607)]), ship.SAIL_PATCH, 1.8, 0, 0)

    p.shape("M 1050,424 L 770,466 C 736,520 726,580 716,640 Q 880,616 1050,634 Z", (232, 94, 60), 3.4, (-10, 0), 3, cloth)
    ship.skull(p, 876, 536, 2.1, (255, 226, 150))
    for d in ("M 1056,424 L 758,468", "M 1056,638 L 700,646"):
        p.line(d, 12)
        p.line(d, 6.4, ship.SPAR)


def _hull(p):
    """Her side under the deck, as the captain's own ship has it: oak, a red
    wale and a gold one, and the lids of the gun ports."""
    def planks():
        for y in (742, 757):
            p.line(f"M -10,{y} H {W + 10}", 1.5, ship.OAK_DARK)
        for n, x in enumerate(range(40, W, 92)):
            p.line(f"M {x},{742 if n % 2 else 757} v 15", 1.5, ship.OAK_DARK)

    p.shape(box(-6, DECK, W + 6, 800), ship.OAK, 3.4, 0, 0, planks)
    p.shape(box(-6, DECK + 11, W + 6, DECK + 20), ship.RED, 2.2, (0, 3), (0, 2))
    p.shape(box(-6, DECK + 22, W + 6, DECK + 27), ship.GOLD, 2.0, (0, 1.6), (0, 1.2))
    for x in range(110, W, 212):
        p.shape(box(x - 19, DECK + 32, x + 19, 790, 3), ship.RED, 2.6, 3, 2)
        p.fill(box(x - 13, DECK + 38, x + 13, 790), (30, 18, 26))
        p.shape(oval(x, DECK + 49, 9.5), ship.IRON, 2.2, 3, 2)


def _perch(p):
    """The captain's perch on its braces, and the wheel on it."""
    x0, x1, y = PERCH
    for a, b in (((x0 + 18, y + 16), (x0 + 74, DECK)), ((x1 - 18, y + 16), (x1 - 74, DECK)), ((x0 + 44, y + 112), (x1 - 44, y + 112))):
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 12)
        p.line(f"M {a[0]},{a[1]} L {b[0]},{b[1]}", 7, ship.OAK_LIGHT)
    p.shape(box(x0, y + 2, x1, y + 16, 2), ship.OAK, 2.6, (0, 5), 0)
    ship.board(p, x0 - 2, x1 + 2, y, 8)
    ship.rail(p, x0 + 6, x0 + 58, y)
    x, cy = (x0 + x1) / 2 + 14, y - 46
    p.shape(poly([(x - 12, y), (x - 7, cy), (x + 7, cy), (x + 12, y)]), ship.OAK, 2.6, (5, 0), 2)
    for n in range(8):
        c, q = math.cos(n * math.tau / 8), math.sin(n * math.tau / 8)
        p.line(f"M {x},{cy} L {x + 38 * c},{cy + 38 * q}", 7)
        p.line(f"M {x},{cy} L {x + 37 * c},{cy + 37 * q}", 3.4, ship.OAK_LIGHT)
    p.line(oval(x, cy, 25), 9.4)
    p.line(oval(x, cy, 25), 5, ship.GOLD)
    p.shape(oval(x, cy, 7.4), ship.RED, 2.4, 2, 2)


def _rigging(p):
    """The walk between the perch and the nest: planks, posts and a rope."""
    _, (left, low), (right, high), _ = RIGGING_WALK
    at = lambda x: low + (high - low) * (x - left) / (right - left)
    p.shape(poly([*RIGGING_WALK, *[(x, y + 11) for x, y in reversed(RIGGING_WALK)]]), ship.DECK_WOOD, 2.6, (0, 4), (0, 2),
            lambda: [p.line(f"M {x},{at(x)} v 11", 1.5, ship.OAK_DARK) for x in range(left + 16, right, 18)])
    posts = [(left + n, at(left + n)) for n in (36, 164, 292, 420, 548, 672)]
    for x, y in posts:
        p.shape(box(x - 2.6, y - 25, x + 2.6, y + 3, 1), ship.OAK_LIGHT, 1.8, (1.6, 0), 1)
    for (ax, ay), (bx, by) in zip(posts, posts[1:]):
        d = f"M {ax},{ay - 22} Q {(ax + bx) / 2},{(ay + by) / 2 - 10} {bx},{by - 22}"
        p.line(d, 4)
        p.line(d, 1.9, ship.ROPE)


def _nest(p):
    """The mast, its shrouds, and the crow's nest: its floor is walked on."""
    for foot in (902, 1214):
        ship._rope(p, (MAST_X, 212), (foot, DECK - 4))
    ship.mast(p, MAST_X, MAST_TOP, DECK, 24)
    x0, x1, y = NEST
    p.shape(poly([(x0, y + 3), (x1, y + 3), (x1 - 22, y + 50), (x0 + 22, y + 50)]), ship.OAK, 3.0, (9, 5), 2,
            lambda: [p.line(f"M {x},{y} L {MAST_X + (x - MAST_X) * .78},{y + 52}", 1.6, ship.OAK_DARK) for x in range(x0 + 14, x1, 17)])
    p.shape(poly([(x0 + 10, y + 22), (x1 - 10, y + 22), (x1 - 14, y + 30), (x0 + 14, y + 30)]), ship.RED, 2.2, (0, 3), (0, 1.6))
    for x in (x0 + 4, x0 + 52, x1 - 52, x1 - 4):
        p.shape(box(x - 3.4, y - 36, x + 3.4, y + 3, 2), ship.OAK_LIGHT, 2.2, 2, 1)
    for h in (31, 16):
        p.line(f"M {x0 + 4},{y - h} H {x1 - 4}", 4.8)
        p.line(f"M {x0 + 4},{y - h} H {x1 - 4}", 2.2, ship.ROPE)
    ship.board(p, x0 - 4, x1 + 4, y, 8)


def _deck_things(p):
    g, (d0, d1) = DECK, DOOR
    for a, b in ((20, d0 - 46), (d1 + 46, W - 20)):
        ship.rail(p, a, b, g, 34)
    # The little house over the way down to the cove.
    p.shape(box(d0 - 16, g - 118, d1 + 16, g, 0), ship.OAK, 3.0, (9, 0), 2,
            lambda: [p.line(f"M {x},{g - 118} V {g}", 1.5, ship.OAK_DARK) for x in range(d0 - 2, d1 + 16, 14)])
    p.shape(poly([(d0 - 30, g - 108), (d0 - 18, g - 126), (d1 + 18, g - 126), (d1 + 30, g - 108)]), ship.RED, 3.0, (0, 6), 2.4)
    p.shape(box(d0 - 32, g - 110, d1 + 32, g - 103, 2), ship.GOLD, 2.2, (0, 2), 1.4)
    ship.skull(p, (d0 + d1) / 2, g - 140, 1.1)
    for x in (d0 - 6, d1 + 6):
        ship.lantern(p, x, g - 92, .8)
    # The sharks' hitching rail: a ring for each, and what one left there.
    x0, x1 = 760, 900
    for x in (x0 + 4, x1 - 4):
        p.shape(box(x - 5, g - 56, x + 5, g, 2), ship.OAK, 2.6, 3, 1.6)
    p.shape(box(x0 - 8, g - 60, x1 + 8, g - 49, 3), ship.OAK_LIGHT, 2.6, (0, 4), 2)
    for x in (796, 830, 864):
        p.line(oval(x, g - 41, 7), 5.4)
        p.line(oval(x, g - 41, 7), 2.4, ship.GOLD)
    p.line(f"M 830,{g - 34} q 3,15 -4,22", 4)
    p.line(f"M 830,{g - 34} q 3,15 -4,22", 1.8, ship.ROPE)
    p.shape(poly([(911, g - 31), (949, g - 31), (943, g), (917, g)]), ship.RED, 2.6, (7, 0), 2)
    p.shape(oval(930, g - 31, 19, 4.6), (120, 186, 220), 2.2, 0, 0)
    # A spyglass on its legs.
    for dx in (-22, 0, 22):
        p.line(f"M 400,{g - 58} L {400 + dx},{g}", 6)
        p.line(f"M 400,{g - 58} L {400 + dx},{g}", 2.8, ship.OAK_LIGHT)
    p.shape(poly([(366, g - 46), (369, g - 58), (440, g - 85), (445, g - 71)]), ship.GOLD, 2.6, (0, 4), 2)
    p.shape(poly([(438, g - 88), (460, g - 97), (467, g - 78), (445, g - 68)]), ship.GOLD, 2.6, (0, 5), 2)
    # The anti-shark gun, pointed up, and its shot.
    x = 1190
    p.shape(poly([(x - 36, g - 18), (x - 8, g - 34), (x + 42, g - 104), (x + 18, g - 119), (x - 28, g - 48)]), ship.IRON, 3.0, (5, 6), 3)
    p.shape(poly([(x + 14, g - 116), (x + 46, g - 98), (x + 51, g - 107), (x + 20, g - 126)]), ship.IRON, 2.8, 3, 2)
    p.shape(poly([(x - 46, g - 6), (x - 40, g - 30), (x + 16, g - 30), (x + 24, g - 6)]), ship.OAK, 2.8, (0, 7), 2)
    for w in (x - 32, x + 10):
        p.shape(oval(w, g - 8, 8.6), ship.OAK_LIGHT, 2.6, 2.4, 1.6)
    p.puffs([(1108, g - 9, 9), (1126, g - 9, 9), (1117, g - 24, 9)], ship.IRON, 2.4, 0, .5)
    for x, w, h in ((338, 32, 44), (478, 34, 46), (512, 30, 40)):
        ship.barrel(p, x, g, w, h)


def deck(c, k):
    def draw(p):
        _wing(p)
        _nest(p)
        _driver(p)
        _hull(p)
        _perch(p)
        _rigging(p)
        _deck_things(p)
        ship.board(p, -8, W + 8, DECK, 10)

    ship.art(draw)(c, k)


def colours(c, k, t):
    """The captain's flag at the head of the mast."""
    ship.art(ship.flag)(ship._Window(c, FLAG_AT, 1.0), k, t)


SHORE_FLOOR = 736
SHORE_BOARDING = (600, 720, 660)


def shore_mooring(c, k):
    """Draw the mooring below the shark's boarding span."""
    left, right, top = SHORE_BOARDING
    ground = SHORE_FLOOR
    planks(c, k, left - 18, ground - 8, right + 18, ground, PLANK_DARK, step=12,
           vertical=True, tag="shore_mooring")
    for x, direction in ((left - 18, 1), (right + 18, -1)):
        post(c, x, top - 2, ground, 8, TIMBER)
        c.put(c.mask(rect(x - 7, top - 5, x + 7, top + 1)), PLANK_LIGHT)
        c.put(c.mask(lambda p: p.line([(x, ground - 22), (x, ground - 38),
                                      (x + direction * 18, ground - 38)], 2.5)), IRON)
        lantern(c, k, x + direction * 18, ground - 39, 0.65)
    c.put(c.mask(lambda p: (
        p.line([(left + 20, ground - 2), (right - 20, ground - 2)], 2.5),
        p.line([(654, ground - 5), (660, ground - 10), (666, ground - 5)], 2.5),
    )), BRASS)


PIECES: Dict[str, Piece] = {
    "sky_lookout_deck": Piece((0, 104, W, 768), deck),
    "sky_lookout_flag": Piece((FLAG_AT[0], FLAG_AT[1] - 4, FLAG_AT[0] + 156, FLAG_AT[1] + 104), colours, frames=8, frame_ms=110),
    "mockingbird_shore_mooring": Piece((568, 648, 752, SHORE_FLOOR), shore_mooring),
}

TARGETS = targets(PIECES, PAL)

__all__ = ["PIECES", "TARGETS"]
