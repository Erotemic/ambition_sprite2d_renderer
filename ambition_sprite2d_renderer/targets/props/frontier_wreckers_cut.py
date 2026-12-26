"""Draw the wreckers' yard in the Capital Rail Cut: carriages in a stack, scrap
bales, the magnet crane, and an engine that came off the viaduct.

Each piece is in its own coordinates, its top left at (0, 0). The sizes and the
walk lines are those of `generators/frontier/wreckers_cut.py`.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

from ._district_props import Piece, targets
from ._town_kit import Canvas, Kit, S, box, mix, scale
from .frontier_cinder_reach import frame, line_pier
from .frontier_line_train import BOILER, LINE_CREAM, LINE_GREEN, LINER, SEAT
from .frontier_line_train import engine as line_engine
from .frontier_slice_props import (
    BRASS, GLOW, PAL, PLANK, PLANK_DARK, PLANK_LIGHT, RAIL_EDGE, RAIL_INK, RAIL_IRON, STEEL_LIGHT, deck_edge,
    girder, planks, rail_bolts, rail_stencil,
)

RUST = (142, 82, 50)
RUST_DARK = (78, 46, 36)
RUST_LIGHT = (196, 128, 78)
MAIL_RED = (128, 58, 46)
BRICK = (112, 78, 64)
#: A hulk's length, its height from its floor to its roof, and the thickness of each.
LENGTH, TALL, SKIN = 640, 160, 16
#: The hatch in the roof and the two crates under it: `(x, width)` and `(x, width, height)`.
COACH_HATCH, MAIL_HATCH = (528, 80), (96, 80)
COACH_CRATES, MAIL_CRATES = ((480, 48, 40), (528, 64, 80)), ((160, 48, 40), (96, 64, 80))
MAGNET = (160, 232)
#: The top of the magnet, in its piece: the crane's cable is over it.
MAGNET_TOP = 176


def _rust(c, where, tag, amount=1.0):
    """Rust in patches, with runs down from them."""
    patches = np.clip((c.noise((tag, "rust"), 26, 9, 3) - .5) * 5, 0, 1)
    runs = np.clip((c.noise((tag, "runs"), 90, 3, 2) - .56) * 5, 0, 1)
    c.put(where * patches, RUST, .8 * amount)
    c.put(where * patches * np.clip((c.noise((tag, "deep"), 60, 26, 2) - .55) * 6, 0, 1), RUST_DARK, .8 * amount)
    c.put(where * runs, RUST_DARK, .45 * amount)


def _crates(c, crates, floor):
    for n, (x, w, h) in enumerate(crates):
        top = floor - h
        planks(c, None, x, top, x + w, floor, scale(PLANK, .9), step=11, vertical=bool(n), tag=("hulk crate", x))
        c.put(c.mask(lambda p: [p.rect(x, top, x + 5, floor), p.rect(x + w - 5, top, x + w, floor)]), PLANK_DARK)
        deck_edge(c, x, x + w, top, PLANK_LIGHT)


def _shell(c, tag, paint, hatch):
    """The floor, the end posts and the roof with its open hatch."""
    floor, foot = TALL, TALL + 12
    bottom = c.mask(box(0, floor, LENGTH, foot + 14))
    c.put(bottom, scale(paint, .6))
    c.put(c.mask(box(3, floor + 5, LENGTH - 3, foot + 10)), paint)
    _rust(c, bottom, (tag, "sill"))
    deck_edge(c, 0, LENGTH, floor, PLANK_LIGHT)
    for x in (0, LENGTH - 12):
        c.put(c.mask(box(x, SKIN, x + 12, 46)), RAIL_INK)
        c.put(c.mask(box(x + 2, SKIN, x + 10, 44)), paint)
    x0, x1 = hatch[0], hatch[0] + hatch[1]
    for a, b in ((-4, x0), (x1, LENGTH + 4)):
        roof = c.mask(box(a, 0, b, SKIN))
        c.put(roof, RAIL_INK)
        c.put(c.mask(box(a + 2, 3, b - 2, SKIN - 2)), paint)
        _rust(c, roof, (tag, "roof", a))
        rail_bolts(c, [(x, 9) for x in range(int(a) + 14, int(b) - 6, 38)], 1.1)
        deck_edge(c, a, b, 0, mix(RAIL_EDGE, LINE_CREAM, .4))
    # The hatch: a slatted cover that a body goes up through.
    c.put(c.mask(lambda p: [p.rect(x, 3, x + 5, 9) for x in range(x0 + 2, x1 - 4, 11)]), PLANK_LIGHT)
    c.put(c.mask(box(x0, 0, x1, 3)), BRASS)
    c.light(c.mask(lambda p: p.poly([(x0 + 4, 10), (x1 - 4, 10), (x1 + 16, floor), (x0 - 16, floor)]), blur=5), (255, 236, 196), .2)


def coach_hulk(c, _k):
    """A passenger coach with its wheels, its glass and most of its seats gone."""
    planks(c, None, 6, SKIN, LENGTH - 6, TALL, LINER, step=14, vertical=True, tag="hulk wall")
    wall = c.mask(box(6, SKIN, LENGTH - 6, TALL))
    c.tone(wall, -.3)
    c.tone(wall * np.clip((52 - c.y) / 40, 0, 1), -.3)
    c.put(c.mask(box(6, 112, LENGTH - 6, TALL)), scale(LINER, .5))
    c.put(c.mask(box(6, 110, LENGTH - 6, 114)), scale(LINE_CREAM, .7))
    rng = c.rand("panes")
    for x in range(58, LENGTH - 90, 88):
        c.put(c.mask(box(x - 4, 42, x + 60, 100)), scale(LINER, .36))
        c.put(c.mask(box(x, 46, x + 56, 96)), (206, 158, 118))
        c.put(c.mask(lambda p: p.poly([(x, 78), (x + 22, 70), (x + 40, 80), (x + 56, 72), (x + 56, 96), (x, 96)])), (150, 98, 72))
        for _ in range(3):
            sx, side = x + rng.uniform(0, 40), rng.choice((46, 96))
            c.put(c.mask(lambda p: p.poly([(sx, side), (sx + rng.uniform(10, 20), side), (sx + rng.uniform(2, 16), 71 + rng.uniform(-9, 9))])),
                  (190, 214, 212), .75)
    _rust(c, wall, "coach wall", .6)
    # What the wreckers have left: two seats, one of them on its back.
    for x, lean in ((132, -7), (352, 26)):
        c.put(c.mask(box(x, 138, x + 44, 148)), scale(SEAT, .6))
        c.put(c.mask(box(x + 1, 136, x + 43, 143)), scale(SEAT, .85))
        c.put(c.mask(lambda p: p.line([(x + 2, 142), (x + 2 + lean, 108)], 7)), scale(SEAT, .7))
        c.put(c.mask(lambda p: [p.rect(xx, 146, xx + 4, TALL) for xx in (x + 5, x + 35)]), RAIL_INK)
    _shell(c, "coach", LINE_GREEN, COACH_HATCH)
    _crates(c, COACH_CRATES, TALL)
    rail_stencil(c, 236, TALL + 8, "CONDEMNED", 11, LINE_CREAM)


def mail_hulk(c, _k):
    """A mail car: its pigeonholes are along the far wall."""
    planks(c, None, 6, SKIN, LENGTH - 6, TALL, scale(PLANK, .62), step=17, vertical=False, tag="mail wall")
    wall = c.mask(box(6, SKIN, LENGTH - 6, TALL))
    c.tone(wall * np.clip((56 - c.y) / 40, 0, 1), -.4)
    rng = c.rand("mail")
    for x0, x1 in ((226, 386), (424, 584)):
        c.put(c.mask(box(x0, 38, x1, 128)), PLANK_DARK)
        for x in range(x0 + 5, x1 - 12, 19):
            for y in range(43, 116, 17):
                c.put(c.mask(box(x, y, x + 15, y + 13)), (36, 26, 24))
                if rng.random() < .3:
                    lean = rng.uniform(-2, 2)
                    c.put(c.mask(lambda p: p.poly([(x + 3, y + 13), (x + 3 + lean, y + 4), (x + 11 + lean, y + 3), (x + 11, y + 13)])), LINE_CREAM, .9)
        c.put(c.mask(box(x0 - 3, 126, x1 + 3, 132)), PLANK_LIGHT)
        c.put(c.mask(lambda p: [p.rect(x, 132, x + 6, TALL) for x in (x0 + 4, x1 - 10)]), PLANK_DARK)
    for x, y, r in ((262, 150, 13), (288, 152, 10), (520, 149, 14)):
        c.put(c.mask(lambda p: (p.ellipse(x, y, r, r * .82), p.poly([(x - 4, y - r * .7), (x - 7, y - r - 5), (x + 7, y - r - 5), (x + 4, y - r * .7)]))), (166, 142, 106))
        c.put(c.mask(lambda p: p.line([(x - 5, y - r * .74), (x + 5, y - r * .74)], 2)), MAIL_RED)
    _rust(c, wall, "mail wall", .4)
    _shell(c, "mail", MAIL_RED, MAIL_HATCH)
    _crates(c, MAIL_CRATES, TALL)
    rail_stencil(c, 262, TALL + 8, "ROYAL POST NO 7", 11, LINE_CREAM)


def crushed_hulk(c, _k):
    """A coach that the press had, or the ones on top of it: solid."""
    rng = c.rand("crush")
    xs = list(range(0, LENGTH + 1, 40))
    waist = [(x, 76 + rng.uniform(-10, 10)) for x in xs]
    shell = c.mask(box(0, 0, LENGTH, TALL))
    c.put(shell, scale(LINE_GREEN, .8))
    for n, (a, b) in enumerate(zip(waist, waist[1:])):
        fold = rng.uniform(-.34, .22)
        c.tone(c.mask(lambda p: p.poly([(a[0], 0), (b[0], 0), b, a])), fold)
        c.tone(c.mask(lambda p: p.poly([a, b, (b[0], TALL), (a[0], TALL)])), -fold - .12)
        c.put(c.mask(lambda p: p.line([(a[0], 0), a, (a[0], TALL)], 1.6)), RAIL_INK, .7)
        if n % 2:
            # A window folded shut.
            y = (a[1] + b[1]) / 2
            c.put(c.mask(lambda p: p.poly([(a[0] + 4, y - 14), (b[0] - 3, y - 11), (b[0] - 6, y + 5), (a[0] + 8, y + 3)])), (34, 30, 32))
            c.put(c.mask(lambda p: p.line([(a[0] + 4, y - 14), (b[0] - 3, y - 11)], 2)), LINE_CREAM, .8)
    c.put(c.mask(lambda p: p.line(waist, 4)), RAIL_INK)
    c.put(c.mask(lambda p: p.line([(x, y + 3) for x, y in waist], 1.6)), scale(LINE_CREAM, .8))
    _rust(c, shell, "crushed")
    for x in (0, LENGTH - 8):
        c.put(c.mask(box(x, 0, x + 8, TALL)), RAIL_INK, .8)
    c.put(c.mask(box(0, TALL - 10, LENGTH, TALL)), RAIL_INK)
    c.put(c.mask(box(2, TALL - 8, LENGTH - 2, TALL - 4)), RAIL_IRON)
    deck_edge(c, 0, LENGTH, 0, mix(RAIL_EDGE, LINE_CREAM, .3))


def bale(n):
    """A cube from the press: 64 by 64, and it is a step."""
    colours = ((RUST, STEEL_LIGHT, LINE_GREEN), (SEAT, RUST, BRASS), (RAIL_IRON, RUST_LIGHT, LINE_CREAM))[n - 1]

    def draw(c, _k):
        cube = c.mask(box(0, 0, 64, 64))
        c.put(cube, RUST_DARK)
        rng = c.rand("bale", n)
        for i in range(62):
            x, y = rng.uniform(-4, 62), rng.uniform(-3, 62)
            w, h, lean = rng.uniform(7, 24), rng.uniform(3, 9), rng.uniform(-5, 5)
            colour = scale(rng.choice(colours if i % 3 else (RUST, RUST_DARK, RAIL_IRON)), rng.uniform(.55, 1.12))
            strip = cube * c.mask(lambda p: p.poly([(x, y), (x + w, y + lean), (x + w - 2, y + h + lean), (x + 1, y + h)]))
            c.put(strip, colour)
            c.put(cube * c.mask(lambda p: p.line([(x, y), (x + w, y + lean)], .9)), mix(colour, (255, 240, 214), .4), .8)
            c.put(cube * c.mask(lambda p: p.line([(x + 1, y + h), (x + w - 2, y + h + lean)], .9)), RAIL_INK, .7)
        # The straps, and the cube's own edges.
        for y in (20, 43):
            c.put(c.mask(box(0, y, 64, y + 4)), RAIL_INK)
            c.put(c.mask(box(0, y + .6, 64, y + 2)), STEEL_LIGHT, .8)
        c.tone(cube * np.clip((c.y - 30) / 34, 0, 1), -.3)
        c.put(c.mask(lambda p: [p.rect(0, 0, 2, 64), p.rect(62, 0, 64, 64), p.rect(0, 62, 64, 64)]), RAIL_INK, .8)
        deck_edge(c, 0, 64, 0, RUST_LIGHT)

    return draw


def magnet(c, _k):
    """The crane's magnet on its chain. A body stands on its back."""
    w, h = MAGNET
    mid, top = w / 2, MAGNET_TOP
    for y in range(0, top - 34, 13):
        c.put(c.mask(lambda p: p.ring(mid, y + 6, 6 if (y // 13) % 2 else 4, 2.6)), RAIL_INK)
        c.put(c.mask(lambda p: p.ring(mid - .6, y + 5.4, 5 if (y // 13) % 2 else 3.2, 1)), STEEL_LIGHT, .8)
    c.put(c.mask(lambda p: p.ring(mid, top - 28, 10, 4)), RAIL_INK)
    for x in (18, w - 18):
        c.put(c.mask(lambda p: p.line([(mid, top - 22), (x, top)], 4)), RAIL_INK)
        c.put(c.mask(lambda p: p.line([(mid, top - 23), (x, top - 1)], 1.4)), STEEL_LIGHT)
    disc = c.mask(lambda p: p.poly([(4, top), (w - 4, top), (w, top + 8), (w - 10, h - 16), (10, h - 16), (0, top + 8)]))
    c.put(disc, RAIL_IRON)
    c.tone(disc * np.clip((c.y - top - 10) / 30, 0, 1), -.4)
    c.put(c.mask(box(8, top + 14, w - 8, top + 20)), (214, 158, 48))
    c.put(c.mask(lambda p: [p.poly([(x, top + 14), (x + 8, top + 14), (x + 2, top + 20), (x - 6, top + 20)]) for x in range(18, w - 12, 18)]), RAIL_INK)
    c.put(c.mask(box(14, h - 16, w - 14, h - 11)), (212, 88, 52))
    rail_bolts(c, [(x, top + 28) for x in range(18, w - 10, 20)], 1.6)
    # A few pieces that it has not let go of.
    rng = c.rand("magnet scraps")
    for x in range(22, w - 20, 17):
        d, lean = rng.uniform(5, 11), rng.uniform(-6, 6)
        c.put(c.mask(lambda p: p.poly([(x, h - 11), (x + 10, h - 11), (x + 7 + lean, h - 11 + d), (x + 1 + lean, h - 12 + d)])), scale(rng.choice((RUST, STEEL_LIGHT, BRASS)), .8))
    deck_edge(c, 4, w - 4, top, STEEL_LIGHT)


def crane_beam(c, _k):
    """The rail that the crane's crab runs on: 560 of it."""
    w = 560
    c.put(c.mask(box(0, 0, w, 10)), RAIL_INK)
    c.put(c.mask(box(0, 34, w, 46)), RAIL_INK)
    for x in range(0, w, 40):
        c.put(c.mask(lambda p: [p.line([(x, 8), (x + 20, 36)], 5), p.line([(x + 20, 36), (x + 40, 8)], 5)]), RAIL_INK)
        c.put(c.mask(lambda p: [p.line([(x, 8), (x + 20, 36)], 2), p.line([(x + 20, 36), (x + 40, 8)], 2)]), RUST_LIGHT)
    for y, h in ((1.5, 6), (36, 7)):
        flange = c.mask(box(0, y, w, y + h))
        c.put(flange, (176, 126, 52))
        _rust(c, flange, ("beam", y), .8)
    rail_bolts(c, [(x, y) for x in range(10, w, 20) for y in (5, 40)], 1.2)


def crane_leg(c, _k):
    """One of the crane's legs, a lattice."""
    w, h = 72, 528
    for x in (4, w - 14):
        girder(c, x, 0, h, 10)
        c.put(c.mask(box(x + 2, 0, x + 5, h)), (176, 126, 52), .8)
    for n, y in enumerate(range(8, h - 60, 62)):
        ends = [(12, y), (w - 12, y + 58)] if n % 2 else [(w - 12, y), (12, y + 58)]
        c.put(c.mask(lambda p: p.line(ends, 5)), RAIL_INK)
        c.put(c.mask(lambda p: p.line(ends, 2)), RUST_LIGHT)
        c.put(c.mask(box(8, y + 58, w - 8, y + 62)), RAIL_IRON)
    c.put(c.mask(box(0, h - 12, w, h)), RAIL_INK)
    c.put(c.mask(box(2, h - 10, w - 2, h - 5)), RAIL_IRON)


#: The fallen engine, and its back from its tender down to the ground. The
#: ground hides what is under it.
FALLEN = (780, 360)
FALLEN_BACK = ((90, 80), (730, 336))


def fallen_engine(c, _k):
    """A Number 4, its cab and its brass gone, where it came to rest: its back
    is the slope from its tender down to its smokebox."""
    whole = Canvas("fallen engine", 768, 420, origin=(-12, 320), ppu=c.k / S)
    kit = Kit(whole, PAL, sun=-1.0)
    line_engine(west=False)(whole, kit)
    whole.alpha *= (whole.y >= BOILER - 1)
    _rust(whole, whole.alpha.copy(), "fallen", .9)
    # The holes where the cab and the domes were.
    whole.put(whole.mask(box(244, BOILER, 384, BOILER + 74)), RAIL_INK, .75)
    whole.put(whole.mask(lambda p: [p.ellipse(x, BOILER + 3, 17, 5) for x in (459, 537, 668)]), RAIL_INK, .9)
    deck_edge(whole, 0, 700, BOILER, RUST_LIGHT)
    (x0, y0), (x1, y1) = FALLEN_BACK
    turn = np.arctan2(y1 - y0, x1 - x0)
    cos, sin = np.cos(turn), np.sin(turn)
    k = whole.k
    # For each pixel here, the pixel of the engine on its wheels.
    ox, oy = (0 - whole.o[0]) * k, (BOILER - whole.o[1]) * k
    a, b = cos * k / c.k, sin * k / c.k
    shift = lambda u, v: (ox - (u * cos + v * sin) * k, oy - (-u * sin + v * cos) * k)
    tx, ty = shift(x0, y0)
    matrix = (a, b, tx, -b, a, ty)
    sample = lambda plane: np.asarray(Image.fromarray(plane.astype(np.float32), "F").transform((c.W, c.H), Image.AFFINE, matrix, Image.BILINEAR), np.float32)
    colour = np.dstack([sample(whole.rgb[:, :, n]) for n in range(3)])
    c.paint(sample(whole.alpha), colour)


def culvert(c, _k):
    """The drain under the yard: brick, with a runnel."""
    w, h = 704, 112
    wall = c.mask(box(0, 0, w, h))
    c.put(wall, scale(BRICK, .5))
    rng = c.rand("culvert")
    for row, y in enumerate(range(0, h, 12)):
        for x in range(-16 * (row % 2), w, 32):
            c.put(c.mask(box(x + 1, y + 1, x + 31, y + 11)), scale(BRICK, rng.uniform(.52, .8)))
    c.tone(wall * np.clip((44 - c.y) / 44, 0, 1), -.5)
    c.put(wall * np.clip((c.noise("damp", 9, 3, 2) - .5) * 4, 0, 1), (54, 66, 54), .5)
    for x in range(88, w, 176):
        c.put(c.mask(box(x - 9, 0, x + 9, h)), scale(BRICK, .42))
        c.put(c.mask(box(x - 6, 0, x + 6, h)), scale(BRICK, .95))
        c.put(c.mask(lambda p: [p.rect(x - 6, y, x + 6, y + 1.2) for y in range(8, h, 12)]), scale(BRICK, .5))
    for x in (176, 528):
        c.put(c.mask(box(x - 7, 10, x + 7, 30)), RAIL_INK)
        c.put(c.mask(box(x - 4, 14, x + 4, 27)), GLOW)
        c.light(c.mask(lambda p: p.ellipse(x, 24, 74, 46), blur=16), GLOW, .4)
    c.put(c.mask(box(0, h - 7, w, h)), (66, 84, 82))
    c.put(c.mask(lambda p: [p.rect(x, h - 6, x + 18, h - 5) for x in range(6, w, 43)]), (150, 172, 164), .8)


def drain_shaft(c, _k):
    """The drain's way up into the yard."""
    w, h = 128, 144
    wall = c.mask(box(0, 0, w, h))
    c.put(wall, scale(BRICK, .4))
    rng = c.rand("shaft")
    for row, y in enumerate(range(0, h, 12)):
        for x in range(-16 * (row % 2), w, 32):
            c.put(c.mask(box(x + 1, y + 1, x + 31, y + 11)), scale(BRICK, rng.uniform(.45, .68)))
    c.light(wall * np.clip((50 - c.y) / 50, 0, 1), (226, 190, 150), .2)


PIECES = {
    "frontier_hulk_coach": Piece((-6, 0, LENGTH + 6, TALL + 28), coach_hulk),
    "frontier_hulk_mail": Piece((-6, 0, LENGTH + 6, TALL + 28), mail_hulk),
    "frontier_hulk_crushed": Piece((0, 0, LENGTH, TALL), crushed_hulk),
    **{f"frontier_scrap_bale_{n}": Piece((0, 0, 64, 64), bale(n)) for n in (1, 2, 3)},
    "frontier_yard_magnet": Piece((0, 0, *MAGNET), magnet),
    "frontier_yard_crane_beam": Piece((0, 0, 560, 48), crane_beam),
    "frontier_yard_crane_leg": Piece((0, 0, 72, 528), crane_leg),
    "frontier_fallen_engine": Piece((0, 0, *FALLEN), fallen_engine),
    "frontier_yard_culvert": Piece((0, 0, 704, 112), culvert),
    "frontier_yard_shaft": Piece((0, 0, 128, 144), drain_shaft),
    "frontier_line_pier_short": Piece((0, 0, 44, 272), line_pier(272)),
    "frontier_timber_frame_320": Piece((0, 0, 320, 160), frame(320, 160)),
}
TARGETS = targets(PIECES, PAL)

__all__ = ["PAL", "PIECES", "TARGETS"]


# Source previews use the same coordinates as publication.
from ._district_props import draw as _draw_piece, frame_size as _piece_size

SCENE_ASSETS = {name: {"size": _piece_size(piece)} for name, piece in PIECES.items()}


def source_frame(target, row, index, density=1):
    from dataclasses import replace
    if row != "idle" or index != 0 or density not in (1, 2, 3):
        raise ValueError("Expected a district idle frame at density 1, 2 or 3")
    piece = PIECES[target]
    return _draw_piece(target, replace(piece, px=density), PAL), _piece_size(piece)
