"""The field site in the cave of the high country: the samples that a visitor
throws into the outcrop, what the outcrop leaves of them, and the camp.

A sample of two stuffs and what is left of it are one drawing: the second has
a part missing, along the line where the two stuffs met. The held items are
rows of `held_item_art.ron`; the room places the camp
(`generators/frontier/field_site.py`).
"""

from __future__ import annotations

from ._ink_svg import INK, InkPen, box, ink_targets, oval, poly

OAK, OAK_LIT, OAK_SHADE = "#a9713f", "#d29a5b", "#7d4f2c"
IRON, IRON_LIT, IRON_SHADE = "#5d6a70", "#9fb0b2", "#3a464d"
BRASS, BRASS_LIT, BRASS_SHADE = "#d9a441", "#f8e09a", "#94652a"
STONE, STONE_LIT, STONE_SHADE = "#a7917c", "#d2bfa4", "#76614f"
GLASS, GLASS_LIT, GLASS_SHADE = "#9fd0cf", "#e4f7f2", "#5f9ba0"
SLATE, SLATE_LIT, CHALK = "#2f3b3f", "#46555a", "#e9e4d2"
CANVAS, CANVAS_LIT, CANVAS_SHADE = "#c9ad7c", "#e8d3a6", "#94794e"
PAPER, PAPER_SHADE = "#f1e2bf", "#cbb285"
#: The Authority's part: black glass with cold light in it.
BLACK, BLACK_LIT, COLD, COLD_LIT = "#171d2b", "#39455f", "#58c7ea", "#d8f6ff"
GLOW = "#ffd58a"


def _bar(p: InkPen, path: str, color: str, width: float, lit: str = "", ink: float = 1.1) -> None:
    p.line(path, INK, width + 2 * ink)
    p.line(path, color, width)
    if lit:
        p.line(path, lit, width * .34, .9)


def field_stone(p: InkPen) -> None:
    body = poly([(2, 12), (4, 6), (9, 2), (16, 2.4), (21, 7), (22, 13), (18, 17), (7, 17.2)])
    with p.inside(body, 1.4):
        p.fill(box(0, 0, 24, 19), STONE)
        p.fill(poly([(4, 6), (9, 2), (16, 2.4), (14, 6.5), (8, 8)]), STONE_LIT)
        p.fill(poly([(2, 12), (8, 8), (9, 14), (7, 18), (0, 18)]), STONE_SHADE, opacity=.65)
        p.fill(poly([(14, 6.5), (21, 7), (22, 13), (16, 12)]), "#bda68c")
        p.line("M 8,8 L 9,14 M 14,6.5 L 16,12 L 18,17", STONE_SHADE, .7)


def glass_jar(p: InkPen) -> None:
    body = "M 5,8 Q 2.5,9.5 2.5,13 L 2.5,24 Q 2.5,27 5.5,27 L 14.5,27 Q 17.5,27 17.5,24 L 17.5,13 Q 17.5,9.5 15,8 Z"
    with p.inside(body, 1.2):
        p.fill(box(0, 6, 20, 28), GLASS, opacity=.55)
        p.fill(box(13.5, 6, 20, 28), GLASS_SHADE, opacity=.55)
        p.fill(box(4.5, 10, 6.8, 24, 1), GLASS_LIT, opacity=.9)
    p.fill(box(5, 13.5, 15, 20.5, .6), PAPER, .7)
    p.line("M 6.8,16 L 13,16 M 6.8,18.2 L 11,18.2", INK, .6, .7)
    p.fill(box(4, 2, 16, 8.4, 1.2), OAK, 1.2)
    p.fill(box(5, 3, 9, 7.4, .6), OAK_LIT)


def _lantern(p: InkPen, glass: bool) -> None:
    p.line("M 6,9 Q 12,-3.5 18,9", INK, 3)
    p.line("M 6,9 Q 12,-3.5 18,9", IRON_LIT, 1.2)
    if glass:
        body = "M 7,12 Q 3.5,19 7,27 L 17,27 Q 20.5,19 17,12 Z"
        with p.inside(body, 1.0):
            p.fill(box(0, 10, 24, 29), "#ffe9b0")
            p.glow(12, 21, 9, "#ff9d3c", .9)
            p.fill("M 12,14.5 Q 15.4,19.5 12,24.5 Q 8.6,19.5 12,14.5 Z", "#fff6d8")
            p.fill(box(6.6, 13, 8.4, 25, .8), GLASS_LIT, opacity=.85)
    else:
        # The burner stands in the open.
        p.fill(box(10.4, 22.4, 13.6, 28, .5), BRASS, .8)
        p.line("M 12,22 L 12,20.4", INK, 1)
    for x in (4.6, 19.4):
        _bar(p, f"M {x},11 L {x},28", IRON, 1.5, IRON_LIT, .8)
    p.fill(poly([(5, 11.6), (8, 6.4), (16, 6.4), (19, 11.6)]), IRON, 1.1)
    p.fill(poly([(7, 10.8), (9.2, 7.4), (11.6, 7.4), (10.6, 10.8)]), IRON_LIT)
    p.fill(box(3, 27, 21, 33, 1), IRON, 1.1)
    p.fill(box(4.2, 28, 19.8, 29.4), IRON_LIT)


def mine_lantern(p: InkPen) -> None:
    _lantern(p, True)


def lantern_frame(p: InkPen) -> None:
    _lantern(p, False)


def _handle(p: InkPen, x0: float, x1: float, y: float) -> None:
    body = f"M {x0},{y - 2} Q {x0 - 2},{y} {x0},{y + 2} L {x1},{y + 1.7} L {x1},{y - 1.7} Z"
    with p.inside(body, 1.1):
        p.fill(box(x0 - 3, y - 4, x1 + 1, y + 4), OAK)
        p.fill(box(x0 - 3, y - 4, x1 + 1, y - .5), OAK_LIT)
        p.line(f"M {x0 + 2},{y + .8} L {x1 - 3},{y + .5}", OAK_SHADE, .6)
        p.fill(box(x0 - 3, y - 4, x0 + 7, y + 4), "#6d3f35", opacity=.75)


def rock_hammer(p: InkPen) -> None:
    _handle(p, 3, 35, 10)
    head = "M 32,4.4 L 37.4,4.4 L 38.4,1.6 L 43,1.6 L 43,6 L 40.6,7 L 40.4,12.8 Q 40,17.4 35.4,18.6 Q 36.6,15 33.4,12.8 Z"
    p.fill(head, IRON, 1.2)
    p.fill("M 34,5.6 L 38.4,5.6 L 39.4,2.8 L 41.6,2.8 L 41.6,5 L 36.4,8 Z", IRON_LIT)


def hammer_handle(p: InkPen) -> None:
    """Oak, and a clean square end where the iron was."""
    _handle(p, 3, 32, 4)
    p.fill(box(30.8, 2.2, 33, 5.8), "#f4d9a4", .8)


def _gate_part(p: InkPen, black: bool) -> None:
    p.fill(box(2, 8, 40, 26, 2), BRASS, 1.3)
    p.fill(box(3.4, 9.2, 38.6, 11.8, 1), BRASS_LIT)
    p.fill(box(3.4, 21.6, 38.6, 24.8, 1), BRASS_SHADE)
    if black:
        body = poly([(8, 3), (30, 3), (34, 7), (34, 21), (8, 21)])
        with p.inside(body, 1.3):
            p.fill(box(6, 0, 36, 24), BLACK)
            p.fill(poly([(8, 3), (20, 3), (12, 21), (8, 21)]), BLACK_LIT, opacity=.8)
            for path in ("M 11,17 L 17,17 L 17,9 L 27,9", "M 21,21 L 21,13 L 34,13", "M 27,9 L 27,5"):
                p.line(path, COLD, 1.5)
                p.line(path, COLD_LIT, .55)
        for x, y in ((17, 9), (21, 13), (27, 9)):
            p.fill(oval(x, y, 1.4), COLD_LIT)
    else:
        # The bed it was set in: bright, and square to the last hair.
        p.fill(box(8, 11, 34, 21), "#fff0bd", .9)
        p.fill(box(8, 17.6, 34, 21), "#eac46c")
        for x in (13, 21, 29):
            p.fill(oval(x, 16, 1.7), BRASS_SHADE)
    for x in (5, 37):
        p.fill(oval(x, 16.6, 1.6), BRASS_LIT, .8)
    for x in (12, 21, 30):
        p.fill(box(x - 1.6, 25.4, x + 1.6, 29, .4), BRASS_SHADE, .9)


def gate_part(p: InkPen) -> None:
    _gate_part(p, True)


def gate_part_clean(p: InkPen) -> None:
    _gate_part(p, False)


def bench(p: InkPen) -> None:
    """A door on two trestles: a notebook, a balance, a lamp and a mug."""
    for x in (24, 132):
        _bar(p, f"M {x},36 L {x - 13},80 M {x},36 L {x + 13},80", OAK_SHADE, 4.4, OAK)
        _bar(p, f"M {x - 8},62 L {x + 8},62", OAK_SHADE, 3, OAK)
    top = box(3, 32, 157, 39, 1.2)
    p.fill(top, OAK, 1.5)
    p.fill(box(5, 33, 155, 35.2), OAK_LIT)
    # The balance: one pan is lower.
    _bar(p, "M 34,32 L 34,9", BRASS, 2.4, BRASS_LIT)
    _bar(p, "M 18,13 L 50,8", BRASS, 1.8, BRASS_LIT)
    for x, y in ((18, 13), (50, 8)):
        p.line(f"M {x},{y} L {x - 6},{y + 11} M {x},{y} L {x + 6},{y + 11}", INK, .8)
        p.fill(f"M {x - 7.5},{y + 11} L {x + 7.5},{y + 11} Q {x},{y + 17} {x - 7.5},{y + 11} Z", BRASS, 1)
    p.fill(box(27, 29.4, 41, 32.6, 1), BRASS_SHADE, 1)
    # The notebook lies open.
    p.fill("M 64,31.8 Q 74,26.6 84,31 Q 94,26.6 104,31.8 L 104,33.2 L 64,33.2 Z", PAPER, 1.1)
    p.line("M 84,31 L 84,33", INK, .8)
    p.line("M 68,31 Q 74,28.4 81,30.4 M 88,30.4 Q 94,28.4 100,31", PAPER_SHADE, .9)
    _bar(p, "M 92,28 L 101,21", OAK_LIT, 1.3, "", .7)
    # A lamp and a mug.
    p.glow(128, 18, 22, GLOW, .5)
    p.fill("M 121,24 Q 118,15 123,9 L 133,9 Q 138,15 135,24 Z", "#ffe9b0", 1.1)
    p.fill("M 128,12 Q 131.4,17 128,22 Q 124.6,17 128,12 Z", "#fff6d8")
    p.fill(box(121, 5, 135, 9.6, 1), IRON, 1.1)
    p.fill(box(119, 24, 137, 32, 1.4), IRON, 1.1)
    p.fill(box(120.4, 25, 135.6, 26.8), IRON_LIT)
    p.fill(box(109, 24.6, 116, 32, .8), "#f0ead8", 1.1)
    p.line("M 109,26.4 Q 105,28 109,30.4", INK, 1.2)
    p.fill(box(109.6, 27, 115.4, 28.6), "#a8483a")


def board(p: InkPen) -> None:
    """A slate on an easel: the outcrop, and a tally of trials."""
    _bar(p, "M 18,96 L 38,4 M 62,96 L 42,4 M 40,8 L 40,96", OAK_SHADE, 3.6, OAK)
    p.fill(box(5, 16, 75, 66, 1.4), OAK, 1.5)
    with p.inside(box(9, 20, 71, 62), 1):
        p.fill(box(9, 20, 71, 62), SLATE)
        p.fill(poly([(9, 20), (34, 20), (18, 62), (9, 62)]), SLATE_LIT, opacity=.5)
        p.line("M 13,57 L 17,44 L 22,37 L 27,29 L 33,33 L 36,45 L 39,57", CHALK, 1.1)
        p.line("M 21,53 L 27,36 L 31,43 L 25,55 Z", CHALK, .9)
        p.line("M 43,30 L 66,30 M 43,38 L 60,38 M 43,46 L 66,46", CHALK, .8, .8)
        for y, n in ((27, 4), (35, 2), (43, 5)):
            for k in range(n):
                p.line(f"M {45 + k * 3.4},{y - 4.4} L {44.4 + k * 3.4},{y + .6}", CHALK, .9)
        p.line("M 43,54 L 50,54 M 53,54 L 58,54", CHALK, .9)
        p.line("M 62,57 Q 60,51 64,51 Q 68,51 65,55", CHALK, 1)
    p.fill(box(7, 64.6, 73, 68.6, 1), OAK_LIT, 1.2)
    p.fill(box(30, 62.4, 36, 64.8, .5), CHALK, .7)


def crate(p: InkPen) -> None:
    """A sample crate: straw, and a place for each thing."""
    p.fill("M 5,12 Q 16,3 28,8 Q 42,2 59,12 L 59,17 L 5,17 Z", "#dcbf6d", 1.1)
    for k in range(9):
        x = 8 + k * 5.6
        p.line(f"M {x},13 Q {x + 2},8 {x + 5},{6.6 + (k % 3)}", "#f4e2a0" if k % 2 else "#a98a3f", .8)
    p.fill(box(3, 13, 61, 33, 1), OAK, 1.4)
    for y in (14.4, 21, 27.6):
        p.fill(box(4.4, y, 59.6, y + 1.8), OAK_LIT)
    p.line("M 4,20 L 60,20 M 4,26.6 L 60,26.6", OAK_SHADE, 1)
    for x in (7, 52):
        p.fill(box(x, 12.4, x + 5, 33.4, .5), OAK_SHADE, 1)
    p.fill(box(22, 17, 42, 27, .6), PAPER, .8)
    p.line("M 25,20.4 L 38,20.4 M 25,23.6 L 34,23.6", INK, .7, .7)


def tripod(p: InkPen) -> None:
    """A level on three legs, with a plumb line."""
    _bar(p, "M 28,30 L 10,96 M 28,30 L 46,96 M 28,30 L 29,96", OAK_SHADE, 3.4, OAK)
    p.line("M 28,32 L 28,74", INK, .8)
    p.fill(poly([(25.4, 74), (30.6, 74), (28, 83)]), BRASS, .9)
    p.fill(box(20, 26, 36, 32, 1.4), BRASS, 1.2)
    p.fill(box(8, 12, 44, 23, 3), BRASS, 1.3)
    p.fill(box(10, 13.4, 42, 16, 1.2), BRASS_LIT)
    p.fill(box(43, 10, 50, 25, 1.6), BRASS_SHADE, 1.2)
    p.fill(box(4, 14.4, 9, 20.6, 1), IRON, 1.1)
    _bar(p, "M 26,26 L 26,23", BRASS_SHADE, 3)
    p.fill(box(19, 7, 33, 12, 1), GLASS, 1)
    p.fill(oval(26, 9.4, 2, 1.3), GLASS_LIT)


def rope(p: InkPen) -> None:
    """A line that nobody stands past: pegs, a rope, and a card on it."""
    for x in (6, 58, 110):
        _bar(p, f"M {x},40 L {x},8", OAK, 3.4, OAK_LIT)
        p.fill(oval(x, 7, 3), "#a8483a", 1)
    for x in (6, 58):
        p.line(f"M {x},12 Q {x + 26},27 {x + 52},12", INK, 3.4)
        p.line(f"M {x},12 Q {x + 26},27 {x + 52},12", CANVAS_LIT, 1.6)
    p.line("M 27,18 L 27,21 M 39,18 L 39,21", INK, .8)
    p.fill(box(22, 20.6, 44, 33, .8), PAPER, 1)
    p.line("M 25,24 L 41,24 M 25,27 L 37,27 M 25,30 L 40,30", INK, .8, .75)


def tent(p: InkPen) -> None:
    """A sheet over a pole, to keep the drip off the paper."""
    for x in (10, 214):
        _bar(p, f"M {x},112 L {x},22", OAK_SHADE, 4, OAK)
    sheet = "M 2,26 Q 58,2 112,14 Q 168,2 222,26 Q 168,24 112,32 Q 58,24 2,26 Z"
    with p.inside(sheet, 1.5):
        p.fill(box(0, 0, 224, 40), CANVAS)
        p.fill("M 2,26 Q 58,2 112,14 L 112,22 Q 58,14 2,26 Z", CANVAS_LIT)
        p.fill("M 112,32 Q 168,24 222,26 Q 168,16 112,24 Z", CANVAS_SHADE, opacity=.7)
        p.line("M 112,14 L 112,32 M 56,9 L 58,26 M 168,9 L 166,26", CANVAS_SHADE, 1)
    for x in (2, 222):
        p.line(f"M {x},26 L {x + (6 if x < 9 else -6)},40", CANVAS_LIT, 1)


HELD = ("prop", "held", "sample")
TARGETS = {
    **ink_targets({
        "field_stone": ("A stone", 24, 19, field_stone, 4.0),
        "glass_jar": ("An empty jar", 20, 29, glass_jar, 4.0),
        "mine_lantern": ("A mine lantern", 24, 35, mine_lantern, 4.0),
        "lantern_frame": ("A lantern with no glass", 24, 35, lantern_frame, 4.0),
        "rock_hammer": ("A rock hammer", 45, 20, rock_hammer, 4.0),
        "hammer_handle": ("A hammer handle", 35, 8, hammer_handle, 4.0),
        "gate_part": ("A piece of a gate's controller", 42, 30, gate_part, 4.0),
        "gate_part_clean": ("The brass of a gate's controller", 42, 30, gate_part_clean, 4.0),
    }, HELD),
    **ink_targets({
        "frontier_field_bench": ("A bench on trestles", 160, 82, bench),
        "frontier_field_board": ("A slate on an easel", 80, 98, board),
        "frontier_field_crate": ("A crate of samples", 64, 35, crate),
        "frontier_field_tripod": ("A level on a tripod", 54, 98, tripod),
        "frontier_field_rope": ("A rope on pegs", 116, 42, rope),
        "frontier_field_tent": ("A sheet on two poles", 224, 114, tent),
    }),
}

__all__ = ["TARGETS"]
