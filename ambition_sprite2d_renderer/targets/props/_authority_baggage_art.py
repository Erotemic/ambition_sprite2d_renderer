"""The things of the Gate Authority's baggage hall, drawn with the cartoon pen.

A bold contour, flat colours and a hard shade (`_toon_pen`). Each lost thing
has one small joke, and a tag with a question mark: nobody knows whose it is.

Each drawing is in the units of its own frame, from its top left. `props.py`
of the room places a thing by the body box that its sheet publishes, so the
outer edges here are the room's: a thing ends on the surface that it stands on.
"""

from __future__ import annotations

import math
from contextlib import contextmanager

from ._toon_pen import blend, box, oval, path, poly, toon

INK, COOL, WARM = (20, 16, 34), (34, 26, 84), (255, 246, 222)
NAVY, NAVY_DARK, NAVY_LIGHT = (62, 78, 140), (36, 44, 86), (112, 134, 200)
BRASS, BRASS_DARK = (232, 178, 74), (164, 106, 50)
WINE, WINE_LIGHT = (164, 44, 72), (212, 92, 108)
STEEL, STEEL_DARK = (132, 148, 186), (70, 82, 118)
WOOD, WOOD_DARK, WOOD_LIGHT = (184, 122, 74), (118, 72, 52), (216, 158, 100)
PAPER, RUBBER = (248, 236, 208), (52, 52, 74)
SCREEN, CYAN = (28, 40, 72), (112, 232, 255)


def T(draw):
    return toon(draw, INK, COOL, WARM)


@contextmanager
def placed(p, x, y, turn=0.0, sx=1.0, sy=None):
    p.out.append(f'<g transform="translate({x},{y}) rotate({turn}) scale({sx},{sx if sy is None else sy})">')
    yield
    p.out.append("</g>")


def mark(p, x, y, r, colour=BRASS, width=None):
    """The Authority's triangle."""
    at = [(x + r * math.cos(math.radians(a)), y - r * math.sin(math.radians(a))) for a in (90, 210, 330)]
    p.line(poly(at), width or max(1.1, r * .32), colour)


def bolt(p, x, y, r=1.3, colour=BRASS):
    p.fill(oval(x, y, r + .6), INK)
    p.fill(oval(x, y, r), colour)
    p.fill(oval(x - r * .3, y - r * .3, r * .4), WARM)


def tag(p, x, y, to_x, to_y, turn=0.0, size=1.0, sign="?"):
    """A paper tag. Its string starts at `x`, `y`, and its eye is at `to_x`, `to_y`."""
    p.line(f"M {x},{y} Q {(x + to_x) / 2 + 1},{(y + to_y) / 2 + 1.4} {to_x},{to_y}", 1.7)
    p.line(f"M {x},{y} Q {(x + to_x) / 2 + 1},{(y + to_y) / 2 + 1.4} {to_x},{to_y}", .7, PAPER)
    with placed(p, to_x, to_y, turn, size):
        p.shape(poly([(-2, -1.8), (2, -1.8), (4.2, .8), (4.2, 11), (-4.2, 11), (-4.2, .8)]), PAPER, 1.3, 1.1, 0)
        p.fill(oval(0, .4, .9), WINE)
        if sign == "?":
            p.line("M -1.7,4.2 C -1.7,1.9 2,2 1.9,4.2 C 1.8,5.6 0,5.4 0,7.2", 1.25, WINE)
            p.fill(oval(0, 9.2, .8), WINE)
        else:
            mark(p, 0, 6.6, 2.7, NAVY, 1.1)


# The odd things on the shelves.

def hat(p):
    """An officer's cap. Somebody sat on it."""
    crown = ("M 15,20.6 C 9,18.6 3.3,14.6 3.4,10.6 C 3.6,6.6 14,7.6 21,4.6 C 26,2.5 30,3.7 32.4,6.6 L 36.4,11 L 40.4,8.4 "
             "C 44,6.2 49,6.6 53,8.2 C 58,9.8 61,10.4 60.8,13 C 60.4,16.4 54,19.4 49,20.6 Z")
    p.shape(crown, NAVY, 1.7, (4, 3), 1.6)
    p.line("M 36.4,11 L 35,15.6 M 36.4,11 L 41,14.4 M 36.4,11 L 30.6,11.6 M 9.6,11.6 Q 14,12.6 16.4,16", 1.3)
    p.shape("M 13.6,18.4 Q 32,23 50.4,18.4 L 51,25.4 Q 32,30 13,25.4 Z", WINE, 1.6, (3, 1.6), 1.1)
    p.shape("M 13,24.4 Q 32,29 51,24.4 C 53,28 47,30.9 32,30.9 C 17,30.9 11,28 13,24.4 Z", INK, 1.7, 0, 0)
    p.line("M 17.6,28 Q 24,29.6 31,29.4", 1.1, NAVY_LIGHT)
    p.line("M 13.8,23.6 Q 32,28.2 50.2,23.6", 3)
    p.line("M 13.8,23.6 Q 32,28.2 50.2,23.6", 1.3, BRASS)
    with placed(p, 25, 17, -9):
        p.shape(oval(0, 0, 6.2), BRASS, 1.5, 1.4, .9)
        mark(p, 0, .8, 3.3, NAVY_DARK, 1.4)


def noodle_jar(p):
    """Noodles. They have been here for so long that they can see."""
    glass = "M 7,10 L 28,10 C 32,12 32.9,14 32.9,17 L 32.9,31 Q 32.9,35.6 28,35.6 L 8,35.6 Q 3.4,35.6 3.4,31 L 3.4,17 C 3.4,14 4,12 7,10 Z"
    def inside():
        p.fill(box(0, 15.4, 36, 38), (238, 186, 84))
        p.fill("M 0,17 Q 5,13.4 10,16 Q 16,19 21,15.4 Q 28,12.6 36,17 L 36,20 L 0,20 Z", (238, 186, 84))
        for y, s in ((19.4, 1), (23.6, -1), (27.8, 1), (32, -1)):
            d = path([(x, y + s * (1.5 if i % 2 else -1.5)) for i, x in enumerate(range(0, 40, 6))])
            p.line(d, 3.0, (176, 104, 50))
            p.line(d, 1.5, (255, 226, 132))
        p.fill(" ".join(oval(x, y, r) for x, y, r in ((26.5, 17, 3.6), (30.5, 19.5, 3.4), (23, 15.6, 2.2), (31, 23.6, 2))), (112, 176, 92), turn=' fill-rule="nonzero"')
    p.shape(glass, (154, 214, 214), 1.7, (3, 1.2), 1.3, inside)
    p.line("M 29.8,26 L 29.8,31", 1.4, WARM)
    for x in (14.6, 22.2):
        p.fill(oval(x, 23.4, 3.5), INK)
        p.fill(oval(x, 23.4, 2.6), WARM)
        p.fill(oval(x + .9, 23.8, 1.3), INK)
    # The lid does not close any more, and one noodle is on its way out.
    for w, c in ((4.4, INK), (2.4, (255, 214, 112))):
        p.line("M 9.4,11 C 6.4,8.6 4.9,10 5.2,13 C 5.6,17 8.6,18 7.6,21.6 C 7,24 5.4,24.4 5.6,26.6", w, c)
    with placed(p, 18.4, 7.4, 8):
        p.shape(box(-11.6, -3, 11.8, 3, 1.6), BRASS, 1.6, (2, 1.8), 1)
        p.line("M -6,-1.2 V 1.2 M 0,-1.2 V 1.2 M 6,-1.2 V 1.2", 1, BRASS_DARK)


def umbrella(p):
    """An umbrella that keeps the rain in."""
    p.line("M 23,8 V 38", 3.8)
    p.line("M 23,8 V 38", 1.7, BRASS)
    for x, y in ((13, 25), (31.5, 23.4), (17.6, 31.4), (29, 31)):
        p.shape(f"M {x},{y - 3} C {x - 2.6},{y + .4} {x - 1.8},{y + 2} {x},{y + 2} C {x + 1.8},{y + 2} {x + 2.6},{y + .4} {x},{y - 3} Z", CYAN, 1, 0, 0)
    dome = "M 3.45,20.6 C 4.1,10 13,4.4 23,4.4 C 33,4.4 41.9,10 42.55,20.6 Q 38.6,17 34.4,20.6 Q 28.6,16.4 23,20.6 Q 17.4,16.4 11.6,20.6 Q 7.4,17 3.45,20.6 Z"
    def panels():
        p.fill("M 23,4.4 C 15,8 11.6,14 11.6,22 L 23,22 Z", WINE_LIGHT)
        p.fill("M 23,4.4 C 31,8 34.4,14 34.4,22 L 44,22 L 44,4 Z", blend(WINE, COOL, .35))
    p.shape(dome, WINE, 1.7, 0, 0, panels)
    p.line("M 23,4.4 C 15,8 11.6,14 11.6,20 M 23,4.4 V 20 M 23,4.4 C 31,8 34.4,14 34.4,20", 1.1)
    p.shape(box(21.4, 2.3, 24.6, 6, 1.4), BRASS, 1.5, 0, 0)
    p.shape("M 14.6,35.2 L 31.4,35.2 L 29.4,44.2 L 16.6,44.2 Z", STEEL, 1.6, (3.4, 0), 1.2)
    p.shape(box(13.2, 33.4, 32.8, 36.8, 1.4), STEEL, 1.5, (1.6, 1), .8)
    p.line("M 15.4,35.6 C 17,42.6 29,42.6 30.6,35.6", 1.3)


def lantern(p):
    """Still lit. Nobody has paid for the oil in years, and a moth lives here."""
    p.line("M 6,12 C 5.4,-.3 20.6,-.3 20,12", 3.6)
    p.line("M 6,12 C 5.4,-.3 20.6,-.3 20,12", 1.4, BRASS)
    p.shape("M 5.6,13.6 C 6.4,8.4 10,7 13,7 C 16,7 19.6,8.4 20.4,13.6 Z", BRASS, 1.5, (2.4, 1), 1)
    p.shape("M 6.4,14.8 C 3.6,19 3.6,25 6.6,29 L 19.4,29 C 22.4,25 22.4,19 19.6,14.8 Z", (255, 214, 112), 1.5, 0, 0,
            lambda: (p.fill(oval(13, 23.4, 6.4, 7), (255, 238, 172)), p.fill("M 13,15.6 C 18.4,22 17,28 13,28 C 9,28 7.6,22 13,15.6 Z", (246, 138, 52)),
                     p.fill("M 13,20.4 C 16,24 15.4,28 13,28 C 10.6,28 10,24 13,20.4 Z", WARM)))
    p.line("M 7.6,17 Q 6,21 7.4,25.4", 1.2, WARM)
    p.shape(box(4.6, 12.4, 21.4, 15.6, 1.3), BRASS, 1.4, (1.4, 1), .8)
    p.shape(box(3.3, 29, 22.7, 35, 1.8), BRASS, 1.5, (2, 1.8), 1)


#: The middle line of the scabbard and half of its width there.
SABRE = ((9.4, 23.4, 3.6), (22, 30, 4.6), (42, 33.7, 5.2), (64, 30.7, 5.5), (84, 22, 5.6), (100, 12.2, 5.6))


def _sabre(first, last):
    """The outline of a part of the scabbard, between two points of `SABRE`."""
    sides = ([], [])
    for i in range(first, last + 1):
        (x0, y0, _), (x1, y1, _) = SABRE[max(0, i - 1)], SABRE[min(len(SABRE) - 1, i + 1)]
        n = math.hypot(x1 - x0, y1 - y0)
        x, y, half = SABRE[i]
        for side, s in zip(sides, (1, -1)):
            side.append((x + s * (y1 - y0) / n * half, y - s * (x1 - x0) / n * half))
    top, low = path(sides[0]), path(sides[1][::-1])
    return f"{top} L {low[2:]} Z"


def scabbard(p):
    """The sheath of a curved sword, and no sword. A spider has the room."""
    # Two ledgers of the office hold the high end.
    for y, x0, x1, colour in ((35.6, 72, 96, (104, 156, 118)), (30.4, 75, 94, NAVY)):
        p.shape(box(x0, y, x1, y + 4.6, 1), colour, 1.5, (0, 1.4), 0)
        p.fill(box(x1 - 4, y + 1.2, x1 - .7, y + 3.4), PAPER)
    belt = "M 45,34 C 46,20 58,17 63,22 C 66,25 68,27 69,31"
    p.line(belt, 4.4)
    p.line(belt, 2.1, WOOD_LIGHT)
    whole = _sabre(0, 5)
    p.shape(whole, WINE, 1.8, (.6, 3.4), (.4, 1.8))
    for x, y in ((55, 33.4), (76, 27)):
        p.shape(poly([(x - 3.4, y), (x, y - 2.8), (x + 3.4, y), (x, y + 2.8)]), WINE_LIGHT, 1.1, 0, 0)
    p.shape(_sabre(0, 1), BRASS, 1.6, (.6, 2.8), 1, form=whole)
    p.shape(oval(8, 22.6, 3.2), BRASS, 1.6, 1, .7)
    for x, y, turn in ((45, 33.6, 1), (68.6, 29.2, -19)):
        with placed(p, x, y, turn):
            p.shape(box(-2, -6.6, 2, 6.6, .9), BRASS, 1.4, (.8, 2), .7)
    with placed(p, 97.6, 13.6, -31):
        p.shape(box(-6, -6.2, 5.4, 6.2, 1.2), BRASS, 1.6, (1, 2.6), 1)
        mark(p, -1.4, .7, 2.7, WINE, 1.3)
        # The mouth: one narrow slot, for a blade.
        p.shape(oval(5.4, 0, 2.2, 6), BRASS_DARK, 1.4, 0, 0)
        p.fill(oval(5.7, 0, 1, 4), INK)
    # The spider, on its thread.
    p.line("M 106.6,16 V 25", .8, PAPER)
    p.line(" ".join(f"M 106.6,{y} L {106.6 + s * 3.9},{y - 3} L {106.6 + s * 6.4},{y + 2.4}" for y in (26, 28, 30) for s in (-1, 1)), 1.1)
    p.fill(oval(106.6, 28, 3.6, 3.9), INK)
    for x in (105.3, 107.9):
        p.fill(oval(x, 27.4, 1.1), WARM)
    tag(p, 46, 27, 36, 21, 0, .95)


def cloud(p):
    """A small cloud, held down with a strap. It is not happy about it."""
    spots = [(13.4, 22.6, 8.6), (26, 14.9, 11), (43, 13.9, 10), (56, 20.6, 9.6), (22, 23.6, 7.4), (35, 22.8, 8.4), (47, 23.6, 7.6), (61, 26, 5.4)]
    p.puffs(spots, (222, 230, 250), 1.8, 1.2, .8)
    # The strap goes over it and pulls it in.
    strap = "M 46.4,3.6 C 49.6,11 49.8,22 47.6,31.8 L 41.6,31.8 C 43.6,22 43.4,12 40.6,3.6 Z"
    p.shape(strap, WINE, 1.5, (1.6, 0), 1)
    p.shape(box(41, 17, 51, 24.4, 1.4), BRASS, 1.5, 1.2, .8)
    p.shape(box(43.6, 19, 48.4, 22.4, .6), WINE, 1.1, 0, 0)
    # The face.
    p.line("M 15.4,14.6 L 20.6,17 M 32,14.6 L 27,17", 1.7)
    for x in (18.4, 29):
        p.fill(oval(x, 19.4, 1.6, 2), INK)
    p.line("M 20.6,26 Q 23.6,22.6 26.8,26", 1.6)
    for x in (14.4, 33):
        p.fill(oval(x, 23.4, 2.4, 1.4), (240, 158, 178))
    tag(p, 51, 21, 57.6, 18.4, -9, .95)


def bell(p):
    """The bell of the counter."""
    p.shape(box(4.8, 15.4, 29.4, 19.5, 1.8), WINE, 1.5, (2, 1.5), .9)
    p.shape("M 7,15.6 C 7,8.6 11,5.6 17,5.6 C 23,5.6 27,8.6 27,15.6 Z", BRASS, 1.6, (3.4, 1), 0)
    p.fill("M 9.6,13.6 C 9.8,10.2 11.6,8.4 14.4,7.8 C 12.6,9.6 12,11.4 12,13.6 Z", WARM)
    p.shape(box(14, 1.2, 20, 5.8, 1.7), STEEL, 1.4, 1, .8)


# What the animals left, and what the passengers left.

def nest(p):
    """Somebody checked in an egg. It is almost ready."""
    straw, light, dark = (206, 152, 78), (246, 206, 122), (134, 86, 54)
    p.shape(oval(40, 33.6, 34, 8.4), dark, 1.8, 0, 0)
    egg = "M 42,4.9 C 50,4.9 56.4,17 56.4,27 C 56.4,36 50,41 42,41 C 34,41 27.6,36 27.6,27 C 27.6,17 34,4.9 42,4.9 Z"
    def spots():
        for x, y, r in ((35, 13.4, 2.6), (47.6, 10.4, 2), (31.6, 30, 2.6), (52.6, 29.6, 3)):
            p.fill(oval(x, y, r, r * 1.15), (112, 168, 130))
    p.shape(egg, (246, 238, 204), 1.8, (4, 1.6), 1.6, spots)
    # The hole in the shell, and the one who looks out.
    p.fill(poly([(35, 20), (38.6, 17.4), (41, 19.8), (44.6, 16.6), (47, 19.6), (51.4, 19), (50, 23), (51.6, 26.6), (46.6, 27), (43.4, 29.4), (40.6, 26.8), (36.6, 27.6), (37, 23.6)]), INK)
    p.line("M 35,20 L 31.6,18.4 L 30.4,20.6 M 51.4,19 L 53.6,16.4", 1.2)
    for x in (40.6, 46.8):
        p.fill(oval(x, 23, 2.4, 2.7), (255, 220, 96))
        p.fill(oval(x + .5, 23.2, .9, 2.1), INK)
    # The front of the nest: thick straws, each with its line.
    p.shape("M 4.2,31.6 C 10,36.6 24,37.6 40,37.6 C 56,37.6 70,36.6 75.6,31.6 C 76,41 63,47.2 40,47.2 C 17,47.2 4.2,41 4.2,31.6 Z", straw, 1.8, (4, 4), 0)
    weave = ((8, 35, 26, 45.4), (17, 38, 36, 46), (43, 46.2, 62, 38.4), (54, 44.8, 72, 35.4), (28, 39, 44, 45), (36, 44, 53, 38.4), (12, 41, 24, 37.8), (58, 38, 67, 42))
    for x0, y0, x1, y1 in weave:
        p.line(f"M {x0},{y0} L {x1},{y1}", 3.2, dark)
        p.line(f"M {x0},{y0} L {x1},{y1}", 1.5, light)
    for x0, y0, x1, y1 in ((9, 36, 4.15, 27.4), (16, 37, 14, 28.6), (69, 37, 75.85, 28), (62, 37, 66, 28.4)):
        p.line(f"M {x0},{y0} L {x1},{y1}", 3.6 if 9 < x0 < 69 else 2.4)
        p.line(f"M {x0},{y0} L {x1},{y1}", 1.5 if 9 < x0 < 69 else .9, light)
    tag(p, 27, 38, 22, 33.6, 14, 1.0, "mark")


def _handle(p, cx, half, y, top, colour):
    d = f"M {cx - half},{y} V {top + 3} Q {cx - half},{top} {cx - half + 3},{top} H {cx + half - 3} Q {cx + half},{top} {cx + half},{top + 3} V {y}"
    p.line(d, 4.4)
    p.line(d, 1.9, colour)


def luggage(style, w, h):
    """A case: the frame has 4 units on its left and 10 on its top."""
    a, b, y, g = 4.4, 3.85 + w, 10.6, 9.5 + h
    cx = (a + b) / 2

    def buckle(p, x, at):
        p.shape(box(x - 3, at, x + 3, at + 5.4, 1), BRASS, 1.2, 1, .7)

    def valise(p):
        """Packed in a hurry: a sock is in the lid."""
        _handle(p, cx, 8, y + 1, 5.5, BRASS)
        p.shape(f"M {a + 1},{g} C {a - 1.2},{y + 14} {a + .6},{y + 1} {a + 7},{y} H {b - 7} C {b - .6},{y + 1} {b + 1.3},{y + 14} {b - 1},{g} Z", WINE, 1.8, (5, 3.4), 1.8)
        p.line(f"M {a + 1},{y + 11.6} H {b - 1}", 1.6)
        for x in (a + 10.4, b - 10.4):
            p.shape(box(x - 2.4, y + .4, x + 2.4, g - .4, .4), WOOD_LIGHT, 1.2, (1.4, 0), 0)
            buckle(p, x, y + 9)
        sock = f"M {cx - 5},{y + 11.6} H {cx + 1.4} V {y + 18} L {cx + 6},{y + 20.6} Q {cx + 7.6},{y + 25} {cx + 3},{y + 25} Q {cx - 5},{y + 24.6} {cx - 5},{y + 18} Z"
        p.shape(sock, (240, 236, 222), 1.3, 1.2, 0, lambda: p.fill(box(cx - 6, y + 13.4, cx + 2, y + 15.8) + " " + box(cx - 6, y + 17.6, cx + 2, y + 19.6), NAVY_LIGHT))

    def roller(p):
        """It has been to more places than the clerk."""
        _handle(p, cx, 6.4, y + 1, 5.5, STEEL)
        for x in (a + 7, b - 7):
            p.fill(oval(x, g - 3, 3.7), INK)
            p.fill(oval(x, g - 3, 1.6), STEEL)
        f = g - 4.2
        p.shape(box(a, y, b, f, 6), NAVY, 1.8, (5, 3.4), 1.8)
        for x in (a + 9, a + 17.6, b - 17.6, b - 9):
            p.line(f"M {x:.2f},{y + 4} V {f - 4}", 1.5, NAVY_DARK)
        with placed(p, a + 12, y + 11.4, -12):
            p.shape(oval(0, 0, 6), (244, 196, 92), 1.2, 0, 0)
            mark(p, 0, .8, 3.3, WINE, 1.5)
        with placed(p, b - 12.4, y + 23.6, 9):
            p.shape(box(-7, -4, 7, 4, .8), (112, 190, 160), 1.2, 0, 0)
            p.fill(poly([(-5, 2.6), (-1, -2.2), (1, .4), (2.6, -1), (5, 2.6)]), WARM)

    def trunk(p):
        _handle(p, cx, 8, y + 1, 5.5, WINE)
        p.shape(box(a, y, b, g, 3), WOOD, 1.8, (5, 3), 1.8)
        p.line(f"M {a + 1},{y + 11} H {b - 1}", 1.6)
        for x in (a + 12, b - 12):
            p.shape(box(x - 2.6, y + .4, x + 2.6, g - .4, .4), WINE, 1.2, (1.2, 0), 0)
            buckle(p, x, y + 8.4)
        for sx, e in ((1, a), (-1, b)):
            for sy, k in ((1, y), (-1, g)):
                p.shape(poly([(e, k), (e + sx * 7, k), (e, k + sy * 7)]), BRASS, 1.2, 0, 0)
        p.shape(oval(cx, y + 11, 4), BRASS, 1.3, 1, .6)
        p.fill(oval(cx, y + 10.4, 1.1) + " " + poly([(cx - .7, y + 10.6), (cx + .7, y + 10.6), (cx + 1, y + 13.4), (cx - 1, y + 13.4)]), INK, turn=' fill-rule="nonzero"')

    def canvas_case(p):
        """Mended more than once, and too full."""
        green = (104, 156, 118)
        _handle(p, cx, 7, y + 1, 5.5, WOOD_LIGHT)
        p.shape(f"M {a + 2.6},{g} C {a - 1.3},{y + 22} {a - 1.3},{y + 6} {a + 7},{y + 1} Q {cx},{y - 1} {b - 7},{y + 1} C {b + 1.2},{y + 6} {b + 1.2},{y + 22} {b - 2.6},{g} Z", green, 1.8, (5, 3.4), 1.8)
        p.line(f"M {a + 1.6},{y + 9.4} Q {cx},{y + 12.4} {b - 1.6},{y + 9.4}", 1.6)
        p.shape(box(a + 7, y + 15, b - 7, g - 3.4, 2.4), blend(green, WARM, .22), 1.4, (2, 1.6), 0)
        p.line(f"M {a + 9.6},{y + 18} H {b - 9.6}", 1, INK)
        with placed(p, a + 14.6, y + 25, -10):
            p.shape(box(-5, -4, 5, 4, .6), WINE_LIGHT, 1.1, 0, 0)
            p.line("M -5,-2 h -1.6 M -5,2 h -1.6 M 5,-2 h 1.6 M 5,2 h 1.6 M -2,-4 v -1.6 M 2,-4 v -1.6 M -2,4 v 1.6 M 2,4 v 1.6", 1)

    def tech_case(p):
        """A case with a small mind. It sleeps."""
        _handle(p, cx, 8, y + 1, 5.5, STEEL)
        p.shape(box(a, y, b, g, 4), (92, 102, 136), 1.8, (5, 3.4), 1.8)
        p.line(f"M {a + 1},{y + 5} H {b - 1} M {a + 1},{g - 5.6} H {b - 1}", 1.4)
        for x in (a + 8, b - 8):
            p.shape(box(x - 3, y + 2.6, x + 3, y + 8.6, 1), BRASS, 1.2, 1, .7)
        p.shape(box(cx - 13, y + 7.4, cx + 13, y + 19.4, 2.4), SCREEN, 1.5, 0, 0)
        p.line(f"M {cx - 8.6},{y + 12} q 2.6,2.8 5.2,0 M {cx + 3.4},{y + 12} q 2.6,2.8 5.2,0", 1.7, CYAN)
        p.line(f"M {cx - 1.6},{y + 16} h 3.2", 1.5, CYAN)

    draw = {"valise": valise, "roller": roller, "trunk": trunk, "canvas_case": canvas_case, "tech_case": tech_case}[style]

    def tagged(p):
        draw(p)
        if style != "tech_case":
            tag(p, cx + (8 if style != "roller" else 6.4), 8, b - (8.4 if style != "roller" else 6), y + 2.4, -8, .95, "mark")
    return T(tagged)


# Freight.

def crate(w, h, joke):
    """A crate, `w` by `h`. The large one is upside down. The small one looks at you."""
    a, y, b, g = 4.15, 4.15, 3.85 + w, 3.1 + h

    def draw(p):
        n = 4
        p.shape(box(a, y, b, g, 1), WOOD, 1.8, 0, 0)
        gap = joke == "eyes"
        x0, x1 = a + 6, b - 6
        if gap:
            p.fill(box(x0, y + 7, x1, g - 7), INK)
        step = (x1 - x0) / n
        for i in range(n):
            tone = blend(WOOD, WOOD_DARK, (.0, .22, .08, .3)[i])
            r = x0 + (i + 1) * step
            if gap and i in (1, 2):
                # Two short boards: it broke them, and it looks out.
                cut = y + h * .33
                p.fill(poly([(r - step, y + 6), (r, y + 6), (r, cut + (2 if i == 1 else -1)), (r - step / 2, cut - 2.4), (r - step, cut + 1.4)]), tone)
                cut = y + h * .67
                p.fill(poly([(r - step, g - 6), (r, g - 6), (r, cut + 1), (r - step * .4, cut + 2.4), (r - step, cut - 1.4)]), tone)
            else:
                p.fill(box(r - step, y + 6, r, g - 6), tone)
                p.line(f"M {r - step + 2.4},{y + 11} V {y + h * .5}", 1, WOOD_LIGHT)
            p.line(f"M {r},{y + 7} V {g - 7}" if not (gap and i in (0, 1, 2)) else f"M {r},{y + 7} V {y + h * .33} M {r},{g - 7} V {y + h * .67}", 1.3)
        if gap:
            for s in (-1, 1):
                x, v = a + w / 2 + s * 4.4, y + h * .5
                p.fill(oval(x, v, 3.2, 3.6), (255, 236, 140))
                p.fill(oval(x + .8, v + .3, 1.4, 1.9), INK)
        else:
            for s in (-1, 1):
                x, v = a + w / 2 + s * 8.6, y + h / 2
                p.fill(poly([(x, v + 11), (x - 6.6, v + 3), (x - 2.4, v + 3), (x - 2.4, v - 9), (x + 2.4, v - 9), (x + 2.4, v + 3), (x + 6.6, v + 3)]), WINE)
            p.fill(box(a + w / 2 - 15, y + h / 2 - 13, a + w / 2 + 15, y + h / 2 - 10.6), WINE)
        for k in (y, g - 7):
            p.shape(box(a, k, b, k + 7, 1), WOOD_LIGHT, 1.6, (0, 2.4), 1.2)
        for k in (a, b - 7):
            p.shape(box(k, y, k + 7, g, 1), WOOD_LIGHT, 1.6, (2.2, 0), 1.2)
        for x in (a + 3.5, b - 3.5):
            for v in (y + 3.5, g - 3.5):
                bolt(p, x, v, 1.1, STEEL)
    return T(draw)


def freight_case(p):
    """An instrument, alive in there."""
    p.shape(box(4.9, 4.9, 63.1, 47.1, 3.4), NAVY, 1.8, (5, 3.4), 1.8)
    p.line("M 5,11.4 H 63 M 5,40.6 H 63", 1.4)
    for x in (12, 56):
        p.shape(box(x - 3, 5.2, x + 3, 46.8, .5), BRASS, 1.3, (1.8, 0), 1)
        bolt(p, x, 8.4, 1, STEEL)
        bolt(p, x, 43.8, 1, STEEL)
    p.shape(box(19, 15, 49, 33, 2.4), SCREEN, 1.6, 0, 0)
    p.line("M 21.6,25 H 27 L 30,18.6 L 34.4,30 L 37.6,22.6 L 39,25 H 46.4", 1.8, CYAN)
    p.shape(box(24, 36, 30, 39, 1.2), WINE_LIGHT, 1.1, 0, 0)
    p.shape(box(33, 36, 44, 39, 1.2), BRASS, 1.1, 0, 0)


# Furniture and machines.

def conveyor(p):
    """The belt, 820 long. Its top is one straight walk line."""
    a, b = 4, 824
    for x in range(40, 820, 124):
        p.shape(poly([(x - 5, 28), (x + 5, 28), (x + 5, 40), (x - 5, 40)]), STEEL_DARK, 1.7, (2.4, 0), 0)
        p.shape(box(x - 11, 38.6, x + 11, 43.1, 1.2), STEEL_DARK, 1.7, 0, 1)
    for x in (84, 704):
        p.shape(box(x, 26, x + 44, 41.6, 2), WINE, 1.7, (3, 2), 1.2)
        p.line(f"M {x + 8},33 H {x + 28} M {x + 8},36.6 H {x + 28}", 1.4)
        p.fill(oval(x + 36, 35, 2.6), INK)
        p.fill(oval(x + 36, 35, 1.5), CYAN)
    p.shape(box(a + 1, 10, b - 1, 32, 2), NAVY, 1.9, (0, 4), 0)
    p.line(f"M {a + 2},28.4 H {b - 2}", 1.4, BRASS)
    for x in range(20, 820, 41):
        p.shape(oval(x, 20.4, 6.6), BRASS, 1.7, 1.8, 1.1)
        p.fill(oval(x, 20.4, 1.9), INK)
        if x + 41 < 820:
            bolt(p, x + 20.5, 20.4, 1, STEEL)
    p.fill(box(a, 4, b, 13.4), INK)
    p.fill(box(a, 5.4, b, 11.6), RUBBER)
    p.fill(box(a, 5.4, b, 7), STEEL)
    for x in range(a + 10, b - 4, 20):
        p.line(f"M {x},8.4 V 11", 2, blend(RUBBER, STEEL, .5))

def cart(p):
    """A trolley. One of its wheels has its own plans."""
    # Farther wheels.
    for x in (25, 93):
        p.fill(oval(x, 69, 6.4, 7.6), INK)
        p.fill(oval(x, 69, 2.4, 3), STEEL_DARK)
    # The handle goes up behind the load.
    p.line("M 10,60 L 6.6,16 Q 6,11.6 3.6,11.6 M 3.6,11.6 H 17", 5.2)
    p.line("M 10,60 L 6.6,16 Q 6,11.6 3.6,11.6", 2.4, STEEL)
    p.line("M 4.4,11.6 H 16.4", 2.4, WINE_LIGHT)
    for x in (17, 101):
        p.shape(poly([(x - 5, 60), (x + 5, 60), (x + 3, 69), (x - 3, 69)]), STEEL_DARK, 1.6, 0, 0)
    p.shape(oval(17, 69.3, 8.1), RUBBER, 1.7, 0, 0)
    p.shape(oval(17, 69.3, 4.4), BRASS, 1.3, 1.2, .8)
    p.fill(oval(17, 69.3, 1.3), INK)
    with placed(p, 101, 69.4, 14):
        p.shape(box(-4.4, -7.4, 4.4, 7.6, 3.4), RUBBER, 1.7, 0, 0)
        p.line("M -2,-5 V 5 M 1.6,-5 V 5", 1.2, STEEL_DARK)
    p.shape("M 5.4,30 H 112.6 L 107,62 H 11 Z", NAVY, 1.9, (6, 4), 0)
    p.line("M 33,33 L 34.6,61 M 85,33 L 83.4,61", 1.4)
    for x in (17, 101):
        p.shape(poly([(x - 3, 30), (x + 3, 30), (x + 3 - (x - 59) * .04, 62), (x - 3 - (x - 59) * .04, 62)]), BRASS, 1.4, (1.8, 0), .9)
        bolt(p, x - (x - 59) * .03, 56, 1.1, STEEL)
    p.shape(oval(59, 47, 10.6), WINE, 1.6, (2.4, 2), 1.2)
    mark(p, 59, 48.4, 6.2, BRASS, 2.2)
    p.shape(box(3.5, 26.2, 114.1, 33, 2.6), STEEL, 1.8, (1, 2.4), 1.5)


def claw(p):
    """The claw of the belt. It caught a sock in the year the hall opened."""
    p.shape(box(5, 5, 403, 17.4, 2), STEEL_DARK, 2, (0, 4), 2)
    for x in range(23, 400, 40):
        bolt(p, x, 10.6, 1.8)
    p.line("M 6,15.4 H 402", 1.6, BRASS_DARK)
    # The carriage: two wheels on the rail and a striped plate.
    for x in (188, 220):
        p.shape(oval(x, 19, 6.4), STEEL, 1.8, 1.6, 1)
        p.fill(oval(x, 19, 1.8), INK)
    plate = box(178, 22, 230, 42, 3)
    def stripes():
        for i in range(-1, 6):
            p.fill(poly([(178 + i * 12, 42), (184 + i * 12, 42), (190 + i * 12, 34), (184 + i * 12, 34)]), INK)
    p.shape(plate, BRASS, 2, (4, 0), 2, stripes)
    p.line("M 178,34 H 230", 1.6)
    mark(p, 204, 29.4, 4.4, WINE, 1.9)
    # A cable, an arm of two beams, and round joints.
    cable = "M 222,42 C 236,54 232,62 246,72 C 266,84 268,104 252,116 C 244,122 240,126 232,132"
    p.line(cable, 5)
    p.line(cable, 2, WINE_LIGHT)
    p.shape(poly([(196, 42), (212, 42), (210, 62), (198, 62)]), STEEL, 2, (4, 0), 1.6)
    joints = ((204, 64), (246, 98), (222, 134))
    for (x0, y0), (x1, y1), half in ((joints[0], joints[1], 8), (joints[1], joints[2], 6.6)):
        n = math.hypot(x1 - x0, y1 - y0)
        u, v = (x1 - x0) / n, (y1 - y0) / n
        nx, ny = -v * half, u * half
        p.shape(poly([(x0 + nx, y0 + ny), (x1 + nx * .8, y1 + ny * .8), (x1 - nx * .8, y1 - ny * .8), (x0 - nx, y0 - ny)]), BRASS, 2, 3.4, 1.8)
        q = [(x0 + u * n * k, y0 + v * n * k) for k in (.34, .68)]
        p.line(f"M {q[0][0]},{q[0][1]} L {q[1][0]},{q[1][1]}", 4.4)
        p.line(f"M {q[0][0]},{q[0][1]} L {q[1][0]},{q[1][1]}", 1.8, BRASS_DARK)
    for (x, y), r in zip(joints, (10.6, 9.8, 8.6)):
        p.shape(oval(x, y, r), NAVY, 2, 2.4, 1.6)
        p.shape(oval(x, y, r * .42), BRASS, 1.4, 1, .7)
    # The sock is behind the near finger.
    sock = "M 215.6,160 H 229 V 172 L 236,176.4 Q 239.4,185.8 230,185.8 Q 215.6,185.6 215.6,174 Z"
    p.shape(sock, WINE_LIGHT, 1.8, (2.6, 2), 1.2, lambda: p.fill(box(210, 166, 234, 169.6), WARM))
    p.shape(box(211, 141, 233, 151, 2.4), NAVY, 2, (3, 2), 1.4)
    p.fill(box(216, 144, 228, 147.6, 1.4), CYAN)
    for s in (-1, 1):
        x = 222
        p.shape(poly([(x + s * 5, 150), (x + s * 11, 150), (x + s * 20, 159), (x + s * 17, 169), (x + s * 5.4, 169.6), (x + s * 6.4, 164.6), (x + s * 12, 162.6), (x + s * 12.6, 160)]), STEEL, 1.9, (2.4, 2), 1.3)
        bolt(p, x + s * 9, 154, 1.3)


def ceiling_lamp(p):
    p.shape("M 9,10 L 39,10 L 35.4,19.6 L 12.6,19.6 Z", NAVY, 1.7, (4, 0), 1.2)
    p.shape("M 15,13.4 H 33 L 31,19.6 H 17 Z", (255, 232, 158), 1.4, 0, 0)
    p.shape(box(4.9, 4.9, 43.1, 11, 1.6), BRASS, 1.7, (2, 2), 1.2)


#: The tops of the shelves, from the frame's top: what stands on one ends here.
SHELVES = (44, 94, 144)


def shelf(p):
    """The shelves of the lost things. The top of each board is seen, a little
    from above, so that a thing stands on it and not on its edge."""
    back = (74, 82, 116)
    p.shape(box(5, 5, 283, 193, 2), back, 2, 0, 0)
    for x in range(40, 276, 33):
        p.line(f"M {x},9 V 190", 1.3, blend(back, INK, .34))
    for y0, x0, x1 in ((62, 74, 106), (118, 172, 204), (166, 41, 72), (178, 206, 238), (24, 238, 270)):
        p.line(f"M {x0 + 6},{y0} h {x1 - x0 - 12}", 1.3, blend(back, WARM, .2))
    # Under each board the back is dark: a hard edge, not a blur.
    for y in (9, *[s + 8 for s in SHELVES]):
        p.fill(box(12, y, 276, y + 5), blend(back, INK, .4))
    for y in SHELVES:
        p.fill(box(12, y - 4.4, 276, y + 1.4), WOOD_LIGHT)
        p.line(f"M 12,{y - 4.6} H 276", 1.4)
        p.shape(box(11, y + 1.4, 277, y + 8.4, 1), WOOD, 1.7, (0, 2.6), 0)
        for x in (52, 144, 236):
            p.shape(box(x - 8, y + 2.8, x + 8, y + 7, .8), PAPER, 1, 0, 0)
            p.line(f"M {x - 5},{y + 4.9} h {(10, 6, 8)[(x + y) % 3]}", 1, WINE)
    p.shape(box(5, 184, 283, 193, 1.4), WOOD, 2, (0, 3), 1.4)
    p.shape(box(5, 5, 283, 11.6, 1.4), BRASS, 2, (0, 2.4), 1.4)
    for x in (5, 275):
        p.shape(box(x, 5, x + 8, 193, 1.6), WOOD_LIGHT, 2, (3, 0), 1.4)
        for y in (17, 99, 180):
            bolt(p, x + 4, y, 1.4)


#: The counter's height in the room, and in its frame. The room draws the
#: frame that much lower, and the drawing allows for it.
COUNTER_HEIGHT, COUNTER_FRAME = 50.0, 74.0


def counter(p):
    with placed(p, 4, 4, 0, 1, COUNTER_FRAME / COUNTER_HEIGHT):
        p.shape(box(8, 6, 300, 49.1, 1), WOOD, 1.8, (5, 0), 1.6)
        for x in (18, 111, 204):
            p.shape(box(x, 13, x + 86, 40, 2.4), NAVY_DARK, 1.6, 0, 0)
            p.shape(box(x + 5, 17, x + 81, 36.4, 1.6), NAVY, 1.3, (3, 2.6), 1.4)
        p.shape(oval(154, 26.6, 11.4), WINE, 1.7, (2.4, 2), 1.2)
        mark(p, 154, 28, 6.8, BRASS, 2.3)
        for x in (61, 247):
            p.shape(oval(x, 26.6, 3.2), BRASS, 1.4, 1, .8)
        p.shape(box(5, 43, 303, 49.1, 1), WOOD_DARK, 1.7, 0, 1.2)
        p.shape(box(.9, .9, 307.1, 8, 2), WOOD_LIGHT, 1.8, (0, 2.8), 1.5)
        p.line("M 12,9.9 H 296", 1.7, BRASS)


hat, noodle_jar, umbrella, lantern, scabbard, cloud, bell, nest, freight_case, conveyor, cart, claw, ceiling_lamp, shelf, counter = (
    T(one) for one in (hat, noodle_jar, umbrella, lantern, scabbard, cloud, bell, nest, freight_case, conveyor, cart, claw, ceiling_lamp, shelf, counter))
