"""Draw the yard where the line taught its brakemen to run the roofs, and what
Red Mesa's blasting crew left at the rock fall.

Each piece is in its own coordinates, its top left at (0, 0). The sizes and the
walk lines are those of `generators/frontier/brake_yard.py` and `red_mesa.py`.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np

from ...authoring.sheet_build import build_sheet
from ._district_props import Piece, _actor, draw, frame_size, targets
from ._town_kit import box, mix, scale
from .castle_godwin_dressing import BREAK_FRAMES, BREAK_MS, break_frame
from .frontier_line_train import LINE_CREAM, LINE_GREEN
from .frontier_red_mesa import BEDS, JOINT, ORE
from .frontier_slice_props import (
    BRASS, PAL, PLANK, PLANK_DARK, PLANK_LIGHT, RAIL_EDGE, RAIL_INK, RAIL_IRON, STEEL_LIGHT, deck_edge, planks,
    rail_bolts,
)

SIGNAL_RED = (190, 52, 40)
ROPE = (188, 158, 108)
#: The signal ladder: its mast, and each arm `(x0, x1, y)`.
LADDER = (176, 528)
MAST = 87
ARMS = ((96, 168, 32), (6, 78, 96), (96, 168, 160), (6, 78, 224))
#: The signal box: its floor, its porch and its strongroom.
SIGNAL_BOX = (264, 640)
BOX_FLOOR = 144
STRONGROOM = (88, 248)
FALL = (320, 160)


def _post(c, x0, x1, y0, y1, colour):
    body = c.mask(box(x0, y0, x1, y1))
    c.put(body, RAIL_INK)
    c.put(c.mask(box(x0 + 1.4, y0 + 1, x1 - 1.4, y1)), colour)
    c.tone(body * np.clip((c.x - x0) / (x1 - x0) - .35, 0, 1), -.7)
    c.put(c.mask(box(x0 + 2, y0 + 2, x0 + 3.6, y1)), mix(colour, LINE_CREAM, .35), .7)
    return body


def signal_ladder(c, _kit):
    """A training mast: four signal arms, all at danger, one over the other."""
    w, h = LADDER
    _post(c, MAST - 9, MAST + 9, 4, h, (86, 80, 84))
    # The lattice of the mast.
    for y in range(24, h - 30, 30):
        c.put(c.mask(lambda p: [p.line([(MAST - 6, y), (MAST + 6, y + 26)], 1.6), p.line([(MAST + 6, y), (MAST - 6, y + 26)], 1.6)]), RAIL_INK, .55)
    c.put(c.mask(box(MAST - 26, h - 18, MAST + 26, h)), RAIL_INK)
    c.put(c.mask(box(MAST - 24, h - 16, MAST + 24, h)), (122, 112, 104))
    c.put(c.mask(lambda p: p.poly([(MAST - 8, 6), (MAST, -8), (MAST + 8, 6)])), BRASS)
    for x0, x1, y in ARMS:
        side = 1 if x0 > MAST else -1
        near, far = (x0, x1) if side > 0 else (x1, x0)
        # The stay under the arm.
        c.put(c.mask(lambda p: p.line([(MAST + side * 7, y + 46), (near + side * 40, y + 13)], 4)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([(MAST + side * 7, y + 45), (near + side * 40, y + 12)], 1.8)), STEEL_LIGHT)
        c.put(c.mask(box(min(MAST, near), y + 3, max(MAST, near), y + 13)), RAIL_INK)
        arm = c.mask(box(x0, y, x1, y + 16))
        c.put(arm, RAIL_INK)
        c.put(c.mask(box(x0 + 1.5, y + 1.5, x1 - 1.5, y + 14.5)), SIGNAL_RED)
        stripe = far - side * 18
        c.put(c.mask(box(min(stripe, stripe - side * 9), y + 1.5, max(stripe, stripe - side * 9), y + 14.5)), LINE_CREAM)
        c.tone(arm * np.clip((c.y - y) / 16, 0, 1), -.3)
        c.put(c.mask(box(x0, y, x1, y + 2.4)), mix(SIGNAL_RED, LINE_CREAM, .55))
        # The lamp at the pivot.
        cx = near + side * 4
        c.put(c.mask(lambda p: p.ellipse(cx, y + 8, 8)), RAIL_INK)
        c.put(c.mask(lambda p: p.ellipse(cx, y + 8, 5.4)), (244, 96, 58))
        c.put(c.mask(lambda p: p.ellipse(cx - 1.6, y + 6, 1.8)), (255, 214, 170))


def brakeman_pole(c, _kit):
    """A pole with a board on top that is as wide as a pair of boots."""
    w, h = 48, 496
    body = c.mask(lambda p: p.poly([(18, 8), (30, 8), (33, h), (15, h)]))
    c.put(body, RAIL_INK)
    c.put(c.mask(lambda p: p.poly([(19.4, 8), (28.6, 8), (31.4, h), (16.6, h)])), PLANK)
    c.tone(body * (c.noise("grain", 6, 90, 2) - .5), .3)
    c.tone(body * np.clip((c.x - 22) / 12, 0, 1), -.4)
    for y in range(70, h - 40, 46):
        side = 1 if (y // 46) % 2 else -1
        c.put(c.mask(box(24, y, 24 + side * 17, y + 4) if side > 0 else box(24 + side * 17, y, 24, y + 4)), RAIL_IRON)
    for side in (-1, 1):
        c.put(c.mask(lambda p: p.line([(24 + side * 20, 10), (24 + side * 4, 38)], 4)), PLANK_DARK)
    board = c.mask(box(0, 0, w, 12))
    c.put(board, RAIL_INK)
    c.put(c.mask(box(1.4, 1.4, w - 1.4, 10.6)), PLANK_LIGHT)
    # Two boots are painted on it, for who needs to be told.
    c.put(c.mask(lambda p: [p.ellipse(x, 6.2, 6.5, 2.4) for x in (15, 33)]), SIGNAL_RED, .75)
    c.put(c.mask(box(0, 0, w, 2)), mix(PLANK_LIGHT, LINE_CREAM, .6))


def yard_clock(c, _kit):
    """The clock of the run: once round is the time that a brakeman has."""
    _post(c, 31, 41, 60, 240, LINE_GREEN)
    c.put(c.mask(box(22, 226, 50, 240)), RAIL_INK)
    c.put(c.mask(box(24, 228, 48, 240)), LINE_GREEN)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 36)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 34)), BRASS)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 28.6)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 27)), (250, 243, 222))
    # The last quarter is red.
    wedge = [(36, 36), *((36 + 27 * math.sin(a), 36 - 27 * math.cos(a)) for a in np.linspace(math.tau * .75, math.tau, 14))]
    c.put(c.mask(lambda p: p.poly(wedge)), (236, 142, 116))
    c.put(c.mask(lambda p: [p.line([(36 + r * math.sin(a), 36 - r * math.cos(a)) for r in (21 if n % 3 else 18, 26)], 1.6 if n % 3 else 3)
                            for n, a in enumerate(np.linspace(0, math.tau, 12, endpoint=False))]), RAIL_INK)


def clock_hand(c, _kit):
    """The clock's one hand. A prop turns about the middle of its picture, so
    the weight on the tail goes as far below the pin as the point is over it."""
    c.put(c.mask(lambda p: [p.line([(36, 44), (36, 54)], 3), p.ring(36, 58, 4, 2.4)]), RAIL_INK)
    c.put(c.mask(box(35, 62, 37, 63)), RAIL_INK)
    c.put(c.mask(lambda p: p.poly([(33.4, 44), (38.6, 44), (37.4, 16), (41, 17), (36, 9), (31, 17), (34.6, 16)])), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 4.6)), RAIL_INK)
    c.put(c.mask(lambda p: p.ellipse(36, 36, 2.8)), BRASS)


def start_bell(c, _kit):
    """The bell that starts the clock, and its rope."""
    _post(c, 6, 16, 0, 128, PLANK)
    c.put(c.mask(box(6, 6, 58, 14)), RAIL_INK)
    c.put(c.mask(box(7, 7, 57, 13)), PLANK_LIGHT)
    c.put(c.mask(lambda p: p.line([(16, 34), (34, 13)], 4)), PLANK_DARK)
    bell = c.mask(lambda p: p.poly([(37, 18), (47, 18), (51, 34), (57, 42), (27, 42), (33, 34)]))
    c.put(c.mask(lambda p: p.ellipse(42, 44, 4)), RAIL_INK)
    c.put(c.mask(lambda p: p.poly([(36, 16), (48, 16), (53, 34), (59, 44), (25, 44), (31, 34)])), RAIL_INK)
    c.put(bell, BRASS)
    c.tone(bell * np.clip((c.x - 40) / 16, 0, 1), -.45)
    c.put(c.mask(lambda p: p.line([(37, 22), (34, 38)], 2.4), blur=.5), (255, 236, 176), .85)
    c.put(c.mask(lambda p: p.line([(42, 46), (43, 70), (41, 92)], 2.6)), ROPE)
    c.put(c.mask(lambda p: p.ellipse(41, 95, 4, 5)), scale(ROPE, .8))


def yard_board(c, _kit):
    """A board on two posts, for the yard's rules."""
    w = 344
    for x in (34, w - 46):
        _post(c, x, x + 12, 30, 132, PLANK)
    c.put(c.mask(box(0, 0, w, 40)), RAIL_INK)
    planks(c, None, 2, 2, w - 2, 38, scale(PLANK, .62), step=12, vertical=False, tag="yard board")
    c.put(c.mask(box(2, 2, w - 2, 4)), PLANK_LIGHT, .8)
    rail_bolts(c, [(x, y) for x in (40, w - 40) for y in (9, 31)], 1.5)


def signal_box(c, kit):
    """The signal box at the end of the run: a porch, and the strongroom where
    the brakemen kept what they had won from each other."""
    w, h = SIGNAL_BOX
    x0, x1 = STRONGROOM
    # Its legs and their braces.
    for x in (14, 122, 236):
        _post(c, x, x + 14, BOX_FLOOR + 10, h, PLANK)
        c.put(c.mask(box(x - 5, h - 12, x + 19, h)), (122, 112, 104))
    for top in range(BOX_FLOOR + 34, h - 60, 150):
        for a, b in ((28, 122), (136, 236)):
            c.put(c.mask(lambda p: [p.line([(a, top), (b, top + 116)], 5), p.line([(b, top), (a, top + 116)], 5)]), PLANK_DARK)
            c.put(c.mask(box(a, top + 118, b, top + 126)), PLANK)
    # The room.
    back = planks(c, None, x0, 32, x1, BOX_FLOOR, scale(PLANK, .5), step=11, vertical=True, tag="strongroom")
    c.tone(back * np.clip((c.y - 32) / 112, 0, 1), .15)
    c.put(c.mask(box(x0 + 40, 58, x0 + 128, 62)), PLANK_LIGHT)
    for n, x in enumerate(range(x0 + 46, x0 + 124, 16)):
        # Cups: every year had a winner.
        c.put(c.mask(lambda p: [p.poly([(x, 46), (x + 9, 46), (x + 6.5, 54), (x + 2.5, 54)]), p.rect(x + 1.5, 55, x + 7.5, 58)]), (BRASS, STEEL_LIGHT, (178, 110, 66))[n % 3])
    c.put(c.mask(box(x1, 16, x1 + 16, BOX_FLOOR)), RAIL_INK)
    planks(c, None, x1 + 1, 17, x1 + 15, BOX_FLOOR, LINE_GREEN, step=7, vertical=True, tag="east wall")
    # The roof covers the room. The porch is open, so a jump on to it is clear.
    e = x0 - 6
    c.put(c.mask(lambda p: p.poly([(e, 32), (e, 14), (e + 18, 0), (w - 18, 0), (w, 14), (w, 32)])), RAIL_INK)
    roof = c.mask(lambda p: p.poly([(e + 2, 30), (e + 2, 15), (e + 19, 2), (w - 19, 2), (w - 2, 15), (w - 2, 30)]))
    c.put(roof, scale(SIGNAL_RED, .72))
    c.put(c.mask(lambda p: [p.line([(x, 3), (x + (x - w / 2) * .08, 30)], 1.4) for x in range(e + 24, w - 20, 16)]), RAIL_INK, .4)
    c.put(c.mask(box(e + 2, 24, w - 2, 30)), LINE_CREAM)
    # The floor.
    c.put(c.mask(box(0, BOX_FLOOR, w, BOX_FLOOR + 16)), RAIL_INK)
    c.put(c.mask(box(1.5, BOX_FLOOR + 1, w - 1.5, BOX_FLOOR + 14)), PLANK)
    deck_edge(c, 0, w, BOX_FLOOR, PLANK_LIGHT)
    rail_bolts(c, [(x, BOX_FLOOR + 9) for x in range(16, w, 38)], 1.3)


def _boulders(c, tag, w, h, crown, count):
    """Red rock in a heap: `crown(x)` is the top of the heap at `x`."""
    rng = c.rand(tag)
    rocks = []
    for _ in range(count):
        x = rng.uniform(-6, w + 6)
        top = crown(min(max(x, 0), w))
        rocks.append((rng.uniform(top, h), x))
    for y, x in sorted(rocks):
        r = rng.uniform(11, 27) * (.7 + .3 * y / h)
        turn = rng.uniform(0, math.tau)
        ring = [(x + r * rng.uniform(.78, 1.08) * math.cos(turn + a), min(h, y + r * .82 * rng.uniform(.78, 1.08) * math.sin(turn + a)))
                for a in np.linspace(0, math.tau, 8, endpoint=False)]
        middle = (sum(p[0] for p in ring) / 8, sum(p[1] for p in ring) / 8)
        colour = scale(BEDS[rng.randrange(len(BEDS))], rng.uniform(1.15, 1.5))
        face = c.mask(lambda p: p.poly(ring))
        c.put(face, JOINT)
        c.put(c.mask(lambda p: p.poly([(middle[0] + (px - middle[0]) * .9, middle[1] + (py - middle[1]) * .9) for px, py in ring])), colour)
        # Light on the top of each rock, and its foot in the dark.
        c.tone(face * np.clip((c.y - middle[1]) / r, -1, 1), -.42)
        if rng.random() < .16:
            c.put(c.mask(lambda p: [p.ellipse(x + rng.uniform(-r, r) * .4, y + rng.uniform(-r, r) * .3, rng.uniform(1, 2.6)) for _ in range(5)]), ORE, .9)


def fall(c, _kit):
    """The rock that came down in the adit, with the timbers that did not hold it."""
    w, h = FALL
    c.put(c.mask(box(0, 0, w, h)), scale(BEDS[5], .6))
    for x, y, x1, y1 in ((8, 40, 120, 2), (210, 6, 312, 58)):
        c.put(c.mask(lambda p: p.line([(x, y), (x1, y1)], 15)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([(x, y), (x1, y1)], 12)), PLANK)
    _boulders(c, "fall", w, h, lambda x: 0, 190)
    c.put(c.mask(lambda p: p.line([(46, 152), (138, 88)], 15)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(46, 152), (138, 88)], 12)), PLANK_LIGHT)
    # Three sticks of the charge, set and never fired.
    for x, y in ((292, 98), (300, 101), (308, 97)):
        c.put(c.mask(box(x - 4, y - 13, x + 4, y + 13)), RAIL_INK)
        c.put(c.mask(box(x - 3, y - 12, x + 3, y + 12)), SIGNAL_RED)
    c.put(c.mask(box(286, 96, 314, 101)), LINE_CREAM)
    c.put(c.mask(lambda p: p.line([(300, 88), (306, 60), (320, 20)], 1.8)), BRASS)


def rubble(c, _kit):
    """What is left of the fall at the back of the road."""
    w, h = 320, 48
    _boulders(c, "rubble", w, h, lambda x: h * (.34 + .5 * abs(x / w - .5) * 2), 64)


def fuse(c, _kit):
    """The wire from the fall to the blasting box, on its hooks."""
    w = 336
    hooks = [0, 84, 168, 252, 336]
    for a, b in zip(hooks, hooks[1:]):
        c.put(c.mask(lambda p: p.line([(a + (b - a) * t, 4 + 34 * t * (1 - t) * 4 * .5) for t in np.linspace(0, 1, 12)], 1.9)), BRASS)
    c.put(c.mask(lambda p: [p.line([(x, 0), (x, 6)], 3) for x in hooks[1:-1]]), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(335, 4), (334, 60), (330, 124)], 1.9)), BRASS)


def blasting_box(c, _kit):
    """The plunger, up. Nobody was left on this side to push it."""
    planks(c, None, 4, 26, 44, 56, scale(SIGNAL_RED, .8), step=10, vertical=False, tag="blasting box")
    c.put(c.mask(lambda p: [p.rect(4, 26, 44, 29), p.rect(4, 53, 44, 56), p.rect(4, 26, 7, 56), p.rect(41, 26, 44, 56)]), RAIL_INK)
    c.put(c.mask(box(22, 6, 26, 26)), STEEL_LIGHT)
    c.put(c.mask(box(9, 1, 39, 8)), RAIL_INK)
    c.put(c.mask(box(10.5, 2.4, 37.5, 6.6)), PLANK_LIGHT)
    c.put(c.mask(lambda p: [p.ellipse(x, 24, 2.6) for x in (13, 35)]), BRASS)


PIECES = {
    "frontier_signal_ladder": Piece((0, -8, *LADDER), signal_ladder),
    "frontier_brakeman_pole": Piece((0, 0, 48, 496), brakeman_pole),
    "frontier_brakemen_clock": Piece((0, 0, 72, 240), yard_clock),
    "frontier_brakemen_clock_hand": Piece((0, 0, 72, 72), clock_hand),
    "frontier_brakemen_bell": Piece((0, 0, 64, 128), start_bell),
    "frontier_yard_board": Piece((0, 0, 344, 132), yard_board),
    "frontier_brakemen_box": Piece((0, 0, *SIGNAL_BOX), signal_box),
    "frontier_red_mesa_fall": Piece((0, 0, *FALL), fall),
    "frontier_red_mesa_rubble": Piece((0, 0, 320, 48), rubble),
    "frontier_red_mesa_fuse": Piece((0, 0, 337, 126), fuse),
    "frontier_red_mesa_blasting_box": Piece((0, 0, 48, 56), blasting_box),
}
TARGETS = targets(PIECES, PAL)


def _render_fall(out_dir, **_opts):
    """The fall is a lock wall's look: its row `break` plays when it opens."""
    name = "frontier_red_mesa_fall"
    piece = PIECES[name]
    whole = draw(name, piece, PAL)
    w, h = frame_size(piece)

    def frame(anim, index, count):
        return whole if anim == "idle" else break_frame(whole, name, index, count, round(40 * piece.px))

    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs = build_sheet(
        target=name, rows=[("idle", 1, 400), ("break", BREAK_FRAMES, BREAK_MS)], render_fn=frame, out_dir=out_dir,
        frame_size=(w, h), auto_crop=False, actor_metadata=_actor(name, piece),
        frame_meta_fn=lambda *_: {"anchors": {"foot": {"x": w / 2, "y": float(h)}}, "forward": {"x": 0.0, "y": -1.0}, "angle_deg": 0.0},
    )
    return [outputs[key] for key in ("canonical", "canonical_transparent", "spritesheet", "yaml", "ron", "actor", "preview")]


TARGETS["frontier_red_mesa_fall"]["render"] = _render_fall

__all__ = ["PAL", "PIECES", "TARGETS"]
