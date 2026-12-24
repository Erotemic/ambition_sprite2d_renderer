"""The upright pianos of the Drover's Rest and the Wet Whistle, drawn by hand
in the cast's ink style.

The piano is seen from its end, with the player on the right. The keyboard is
tipped up a little so that the keys show, as in a storybook drawing. Clip
``band_piano`` (``targets/characters/_band_instruments.py``) sets the height
of the bench and of the keys: one unit here is half a unit of its rig frame.

The origin is on the floor at the back of the case, ``x`` toward the player
and ``y`` up. No drop shadow: the game draws it.
"""

from __future__ import annotations

import re
from typing import Dict, List, Sequence, Tuple

from ...authoring.draw_recorder import rasterize_svg
from .art_props import _publisher

Point = Tuple[float, float]

WIDTH, HEIGHT = 172, 208
LEFT = 9.0
SCALE = 2
FRAME = (WIDTH * SCALE, HEIGHT * SCALE)

INK = "#2b1a17"
WOOD, WOOD_LIT, WOOD_SHADE, WOOD_DEEP = "#8a4f30", "#b06c40", "#6b3a26", "#4a271d"
GRAIN = "#74412a"
BRASS, BRASS_LIT, BRASS_SHADE = "#d9a441", "#f7dc8c", "#9a6b24"
IVORY, IVORY_SHADE, EBONY = "#f6ecd2", "#d3c09a", "#2a2226"
PLUSH, PLUSH_LIT, PLUSH_SHADE = "#a8343c", "#cf5a56", "#77222f"
PAPER, PAPER_SHADE = "#f8f0da", "#dccda8"

#: The seat, the hand and the floor under the bench, for ``band_piano``.
SEAT: Point = (131.0, 35.0)
HANDS: Point = (86.0, 77.0)


class _Pen:
    """SVG paths in the units of this drawing."""

    def __init__(self) -> None:
        self.out: List[str] = []

    def d(self, path: str) -> str:
        """An SVG path whose coordinates are pairs in this drawing's axes."""
        words, out = path.split(), []
        for w in words:
            if "," in w:
                x, y = w.split(",")
                out.append(f"{LEFT + float(x):.2f},{HEIGHT - 1.0 - float(y):.2f}")
            else:
                out.append(w)
        return " ".join(out)

    def fill(self, path: str, color: str, ink: float = 1.7, opacity: float = 1.0) -> None:
        line = f'stroke="{INK}" stroke-width="{ink}"' if ink else 'stroke="none"'
        self.out.append(f'<path d="{self.d(path)}" fill="{color}" {line} opacity="{opacity}" stroke-linejoin="round" stroke-linecap="round"/>')

    def line(self, path: str, color: str = INK, width: float = 0.9, opacity: float = 1.0) -> None:
        self.out.append(f'<path d="{self.d(path)}" fill="none" stroke="{color}" stroke-width="{width}" opacity="{opacity}" '
                        'stroke-linejoin="round" stroke-linecap="round"/>')

    def clipped(self, path: str, marks: Sequence[Tuple[str, str, float]]) -> None:
        """Shading strokes and shapes kept inside ``path``."""
        key = f"c{len(self.out)}"
        self.out.append(f'<clipPath id="{key}"><path d="{self.d(path)}"/></clipPath><g clip-path="url(#{key})">')
        for mark, color, width in marks:
            if width:
                self.line(mark, color, width)
            else:
                self.fill(mark, color, 0)
        self.out.append("</g>")


#: The end of the case: a straight back, a scroll from the music desk down
#: into the arm beside the keys, and the arm's round nose.
CASE = ("M 1,7 L 1,157 L 47,157 C 48,140 47,128 48,116 C 49,102 52,92 60,87 C 66,83 70,84 74,80 "
        "C 78,75 90,75 96,73 C 102,71 103,62 97,59 C 90,56 84,60 78,56 C 68,50 60,47 57,36 C 55,26 57,14 58,7 Z")


def _case(p: _Pen) -> None:
    p.fill(CASE, WOOD, 2.2)
    p.clipped(CASE, [
        ("M -2,0 L -2,160 L 9,160 C 7,110 10,60 8,0 Z", WOOD_SHADE, 0),
        ("M 40,160 C 42,132 40,112 46,98 C 50,88 58,82 68,80 L 98,76 L 98,70 C 84,70 72,74 62,76 C 48,80 38,92 36,112 L 35,160 Z", WOOD_LIT, 0),
        ("M 103,60 C 90,54 82,58 76,53 C 66,48 58,44 54,30 L 60,0 L 110,0 Z", WOOD_SHADE, 0),
        ("M 48,38 C 52,52 66,58 78,62 C 86,64 94,62 100,64", WOOD_SHADE, 3.0),
        ("M 14,156 C 12,140 16,136 14,150", GRAIN, 1.0),
        ("M 26,158 C 24,152 30,148 28,144", GRAIN, 0.9),
        ("M 62,68 C 72,66 82,69 92,66", GRAIN, 1.0),
        ("M 58,62 C 66,62 72,64 80,64", GRAIN, 0.8),
        ("M 12,60 C 22,58 30,63 46,60", GRAIN, 0.9),
        ("M 12,65 C 24,63 34,67 48,64", GRAIN, 0.8),
    ])
    p.fill(CASE, "none", 2.2)
    # The scroll carved on the arm.
    p.line("M 93,66 C 93,70 87,70 87,66 C 87,62 95,61 97,66", WOOD_DEEP, 1.3)
    # The upper panel: a round-topped frame with a brass lyre.
    upper = "M 12,84 L 12,130 C 12,146 38,146 38,130 L 38,96 C 38,88 34,84 28,84 Z"
    p.fill(upper, WOOD_DEEP, 1.4)
    inner = "M 15,87 L 15,130 C 15,142 35,142 35,130 L 35,97 C 35,90 32,87 27,87 Z"
    p.fill(inner, WOOD_SHADE, 0)
    p.line("M 34.5,97 L 34.5,130 C 34,141 17,142 15.5,131", WOOD_LIT, 1.0)
    p.line("M 20,122 C 14,118 17,106 22,103 C 24,101 26,101 28,103 C 33,106 36,118 30,122 C 28,124 28,126 30,127", BRASS_SHADE, 3.0)
    p.line("M 20,127 C 22,126 22,124 20,122 C 14,118 17,106 22,103 C 24,101 26,101 28,103 C 33,106 36,118 30,122 C 28,124 28,126 30,127", BRASS, 1.9)
    for x in (22.6, 25.0, 27.4):
        p.line(f"M {x},104 L {x},121", BRASS_LIT, 0.6)
    p.line("M 19,121 L 31,121", BRASS, 1.5)
    p.line("M 22,97 L 28,97 M 25,102 L 25,97", BRASS, 1.7)
    # The lower panel: a lozenge in a plain frame.
    p.fill("M 13,18 L 13,50 C 13,53 15,55 18,55 L 40,55 C 44,55 46,52 45,48 L 44,18 Z", WOOD_DEEP, 1.4)
    p.fill("M 16,21 L 16,49 C 16,51 17,52 19,52 L 39,52 C 41,52 42,51 42,48 L 41,21 Z", WOOD_SHADE, 0)
    p.line("M 41.3,22 L 42,48 C 42,51 41,52 38,52", WOOD_LIT, 1.0)
    p.fill("M 29,27 C 31,32 34,35 38,37 C 34,39 31,42 29,47 C 27,42 24,39 20,37 C 24,35 27,32 29,27 Z", WOOD, 1.0)
    p.line("M 29,46 C 31,42 34,39 37,37", WOOD_LIT, 1.0)


def _lid(p: _Pen) -> None:
    p.fill("M 3,157 L 47,157 L 49,162 L 0,162 Z", WOOD_SHADE, 1.5)
    top = "M -3,162 L 51,162 C 55,162 56,169 51,170 L -2,170 C -7,169 -7,163 -3,162 Z"
    p.fill(top, WOOD, 2.0)
    p.clipped(top, [("M -8,171 L 56,171 L 56,167.4 L -8,167.4 Z", WOOD_LIT, 0), ("M -8,163 L 10,163 L 6,170 L -8,170 Z", WOOD_SHADE, 0)])
    p.fill(top, "none", 2.0)
    p.line("M 6,166 C 18,165 30,167 44,165.4", GRAIN, 0.8)


def _base(p: _Pen) -> None:
    # The turned leg under the arm, on its toe.
    leg = ("M 84,58 L 94,58 C 95,54 92,53 92,50 C 97,46 97,36 92,29 C 91,26 94,25 94,22 C 94,19 91,19 91,16 L 93,9 L 84,9 L 86,16 "
           "C 86,19 83,19 83,22 C 83,25 86,26 85,29 C 80,36 80,46 85,50 C 85,53 83,54 84,58 Z")
    p.fill(leg, WOOD, 1.7)
    p.clipped(leg, [("M 80,60 L 87,60 C 82,44 86,30 87,8 L 80,8 Z", WOOD_SHADE, 0), ("M 92.6,46 C 94,40 93,35 91,31", WOOD_LIT, 1.7)])
    p.line("M 85,50 L 92,50 M 85,29 L 92,29 M 83.5,22 L 94,22", INK, 0.9)
    toe = "M 0,1 L 0,9 L 54,10 C 66,11 82,11 94,10 C 100,9 101,1 97,1 Z"
    p.fill(toe, WOOD_SHADE, 2.0)
    p.line("M 4,7.4 L 54,8 C 68,9 82,9 94,7.8", WOOD, 1.5)
    # The pedal.
    p.fill("M 96,4 C 102,3 108,3.4 111,5 C 113,6.4 111,8 108,7.8 C 104,7.4 100,7 96,7.4 Z", BRASS, 1.2)
    p.line("M 99,6 C 103,5.8 106,6.4 109,6.6", BRASS_LIT, 0.9)


def _keys(p: _Pen) -> None:
    # The board that covers the keys, folded back with its brass inlay.
    p.fill("M 52,90 C 50,98 51,106 55,109 C 58,110 60,108 59,105 C 57,98 58,93 60,88 Z", WOOD_DEEP, 1.5)
    p.line("M 55,95 C 54.6,99 55,102 56.4,105", BRASS, 1.1)
    # Each key is a bar toward the player; the row goes back and up.
    rows = 6
    for i in reversed(range(rows)):
        y = 78.0 + 2.5 * i
        a, b = 58.0 - 0.5 * i, 96.0 - 1.2 * i
        p.fill(f"M {a},{y} L {b - 1},{y} C {b + 1},{y} {b + 1},{y + 2.5} {b - 1},{y + 2.5} L {a},{y + 2.5} Z", IVORY if i else IVORY_SHADE, 0.7)
        if i in (1, 2, 4, 5):
            p.fill(f"M {a},{y - 0.5} L {a + 21},{y - 0.5} C {a + 23},{y} {a + 23},{y + 1.6} {a + 21},{y + 1.8} L {a},{y + 1.8} Z", EBONY, 0.5)
            p.line(f"M {a + 3},{y + 1.1} L {a + 18},{y + 1.1}", "#6a5c66", 0.5)
    # The cheek of the arm in front of them.
    p.fill("M 58,84 C 66,83 70,83 74,80 C 80,76 90,78 97,77 C 101,76 101,72 97,72 C 88,73 78,72 72,76 C 67,79 62,79 57,80 Z", WOOD_LIT, 1.4)


def _desk(p: _Pen) -> None:
    # Two pages of a song on the desk, one with a curled corner.
    p.fill("M 47,116 L 61,113 L 62,116.4 L 47,120 Z", WOOD_LIT, 1.4)
    p.fill("M 51,118 L 60,116 C 62,128 59,140 56,150 L 47,151 C 50,140 52,128 51,118 Z", PAPER_SHADE, 1.2)
    page = "M 54,118 L 65,115.6 C 67,127 65,137 61,147 C 60,150 57,149 55,149.6 L 52,150 C 55,139 56,128 54,118 Z"
    p.fill(page, PAPER, 1.3)
    p.line("M 61,147 C 59,146 58,147 57.6,149", INK, 0.8)
    for y in (123, 129, 135, 141):
        s = (y - 120) * 0.08
        p.line(f"M {56.6 - s},{y} C {59 - s},{y + 0.4} {62 - s},{y - 1} {64.4 - s},{y - 1}", "#8d7d72", 0.55)
        p.line(f"M {57 - s},{y - 1.7} C {59 - s},{y - 1.3} {62 - s},{y - 2.7} {64.2 - s},{y - 2.7}", "#8d7d72", 0.55)
    for x, y in ((58.6, 124), (61.4, 121.4), (60, 130.4), (62, 128), (57.6, 135), (60.6, 136), (57.4, 142)):
        p.line(f"M {x},{y} L {x + 0.1},{y}", INK, 1.9)
        p.line(f"M {x + 0.8},{y} L {x + 0.9},{y + 3}", INK, 0.6)


def _on_the_lid(p: _Pen) -> None:
    # Song books and a tankard that somebody forgot.
    p.fill("M 3,170.6 L 30,170.6 C 31.6,172 31.6,175 30,176.4 L 3,176.4 C 1,175 1,172 3,170.6 Z", "#3f6b63", 1.4)
    p.line("M 6,172 L 6,175 M 9,172 L 9,175", BRASS, 1.0)
    p.line("M 14,173.4 L 29.6,173.4", PAPER_SHADE, 1.5)
    p.fill("M 7,176.6 L 28,177.4 C 29.4,179 29,181 27.8,182 L 6.6,181 C 5,180 5.4,177.6 7,176.6 Z", "#8c3b3f", 1.4)
    p.line("M 13,179 L 27.6,179.6", PAPER_SHADE, 1.3)
    p.line("M 47,183 C 53,184 53,175 46.4,175.4", INK, 4.0)
    p.line("M 47,183 C 53,184 53,175 46.4,175.4", "#a9adb3", 2.0)
    mug = "M 35,170.6 L 47,170.6 L 46.4,186 L 35.6,186 Z"
    p.fill(mug, "#8f959d", 1.5)
    p.clipped(mug, [("M 34,170 L 38.4,170 L 38.4,187 L 34,187 Z", "#6a7079", 0), ("M 44,172 L 43.6,184", "#dfe3e8", 1.4)])
    p.line("M 35.4,174.4 L 46.8,174.4", INK, 0.8)
    p.fill("M 34.6,185.4 C 33,188 36,190.6 38.4,189 C 40,192 44,191.4 44.6,189 C 47.6,190 48.6,187 47.2,185.4 Z", "#fbf6e6", 1.3)


def _bench(p: _Pen) -> None:
    x = SEAT[0]
    for sgn in (-1, 1):
        a = x + sgn * 16
        leg = (f"M {a - 3.4},27 L {a + 3.4},27 C {a + 4},23 {a + 1.6},23 {a + 1.8},20 C {a + 4.4},17 {a + 4},11 {a + 1.8},9 "
               f"C {a + 1.4},7 {a + 3.4},4 {a + 3},1 L {a - 3},1 C {a - 3.4},4 {a - 1.4},7 {a - 1.8},9 C {a - 4},11 {a - 4.4},17 {a - 1.8},20 "
               f"C {a - 1.6},23 {a - 4},23 {a - 3.4},27 Z")
        p.fill(leg, WOOD, 1.6)
        p.clipped(leg, [(f"M {a - 5},28 L {a - 0.8},28 L {a - 0.8},0 L {a - 5},0 Z", WOOD_SHADE, 0)])
    rail = f"M {x - 14},11.4 L {x + 14},11.4 L {x + 14},14.6 L {x - 14},14.6 Z"
    p.fill(rail, WOOD_SHADE, 1.3)
    p.fill(f"M {x - 21},24 L {x + 21},24 L {x + 21},29 L {x - 21},29 Z", WOOD, 1.7)
    p.line(f"M {x - 18},27.4 L {x + 19},27.4", WOOD_LIT, 1.1)
    top = SEAT[1] + 1.0
    cushion = (f"M {x - 20},28.6 C {x - 25},30 {x - 24},{top - 1} {x - 18},{top} C {x - 8},{top + 1} {x + 8},{top + 1} {x + 18},{top} "
               f"C {x + 24},{top - 1} {x + 25},30 {x + 20},28.6 Z")
    p.fill(cushion, PLUSH, 1.7)
    p.clipped(cushion, [(f"M {x - 25},28 L {x + 22},28 L {x + 18},30.6 L {x - 14},30.6 L {x - 19},37 L {x - 26},37 Z", PLUSH_SHADE, 0),
                        (f"M {x - 10},{top - 1.4} C {x},{top - 0.8} {x + 10},{top - 0.8} {x + 17},{top - 2}", PLUSH_LIT, 1.6)])
    for i in range(-3, 4):
        p.line(f"M {x + 5.4 * i},29 L {x + 5.4 * i},28.8", BRASS_LIT, 1.7)


#: The Wet Whistle's piano: the same maker, in black walnut, and shot.
SALOON_INKS = {
    WOOD: "#5d3a33", WOOD_LIT: "#865448", WOOD_SHADE: "#452a28", WOOD_DEEP: "#2f1c1e", GRAIN: "#4d2f2b",
    PLUSH: "#2f7f7c", PLUSH_LIT: "#56aaa2", PLUSH_SHADE: "#1f5a5c",
}
#: Where somebody did not read the sign.
BULLET_HOLES = ((25.0, 72.0), (42.0, 66.0), (8.0, 140.0), (66.0, 43.0))


def _bullet_holes(p: _Pen) -> None:
    for x, y in BULLET_HOLES:
        for dx, dy in ((4.6, 2.0), (-3.8, 3.4), (-3.0, -4.2), (3.4, -3.6)):
            p.line(f"M {x},{y} L {x + dx},{y + dy}", WOOD_LIT, 1.0)
        p.fill(f"M {x - 2.5},{y} C {x - 2.4},{y + 3.2} {x + 2.4},{y + 3.2} {x + 2.5},{y} C {x + 2.4},{y - 3.2} {x - 2.4},{y - 3.2} {x - 2.5},{y} Z",
               INK, 0.8)


def _draw(saloon: bool = False):
    p = _Pen()
    _desk(p)
    _case(p)
    if saloon:
        _bullet_holes(p)
    _keys(p)
    _lid(p)
    _base(p)
    _on_the_lid(p)
    _bench(p)
    body = "".join(p.out)
    if saloon:
        body = re.sub("|".join(SALOON_INKS), lambda found: SALOON_INKS[found.group()], body)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{FRAME[0]}" height="{FRAME[1]}" viewBox="0 0 {WIDTH} {HEIGHT}">'
           + body + "</svg>")
    return rasterize_svg(svg, FRAME)


def _at(point: Point) -> Point:
    return ((LEFT + point[0]) / WIDTH, (HEIGHT - 1.0 - point[1]) / HEIGHT)


def _piano(name: str, display: str, saloon: bool) -> dict:
    return _publisher(
        name, display, [("idle", 1, 1000)], FRAME, lambda *_: _draw(saloon),
        {"foot": (FRAME[0] / 2.0, float(FRAME[1])), "contact:approach": _at((SEAT[0], -1.0)), "contact:seat": _at(SEAT),
         "contact:play": _at((78.0, 80.0)), "contact:hands": _at(HANDS)},
        "Scenery", ["prop", "scenery", "instrument"])


TARGETS: Dict[str, dict] = {
    "tavern_upright_piano": _piano("tavern_upright_piano", "Tavern Piano", False),
    "saloon_upright_piano": _piano("saloon_upright_piano", "Saloon Piano", True),
}

__all__ = ["TARGETS"]
