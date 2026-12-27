"""Short drawing words for the districts of Capital (`business_*_props.py`).

A pen draws flat shapes in room units on a district canvas: bold tones with a
light edge and a shade edge, and no soft forms. Things that move are pieces of
their own with frames; nothing here is a person.
"""
from __future__ import annotations

import math

import numpy as np

from ._district_props import INK, Piece
from ._town_kit import box, mix, scale
from .business_associates_props import GLYPHS, lettering
from .business_props import (CREAM, GLASS, GLASS_DARK, GOLD, GOLD_DARK, GOLD_LIGHT, LAMP, PAL, PAPER, PAPER_SHADE, RED, STEEL, STEEL_DARK,
                             STEEL_LIGHT, STONE, STONE_DARK, STONE_LIGHT, WOOD, WOOD_DARK, WOOD_LIGHT)

#: The capitals that the firm's billboard did not need.
GLYPHS.update({
    "F": [[(4, 0), (0, 0), (0, 6)], [(0, 3), (3, 3)]],
    "G": [[(4, 1.1), (3, 0), (1, 0), (0, 1.1), (0, 4.9), (1, 6), (3, 6), (4, 4.9), (4, 3.2), (2.4, 3.2)]],
    "H": [[(0, 0), (0, 6)], [(4, 0), (4, 6)], [(0, 3), (4, 3)]],
    "J": [[(3.4, 0), (3.4, 4.8), (2.4, 6), (1, 6), (0, 4.8)]],
    "K": [[(0, 0), (0, 6)], [(4, 0), (0, 3.6)], [(1.5, 2.6), (4, 6)]],
    "M": [[(0, 6), (0, 0), (2, 3.4), (4, 0), (4, 6)]],
    "Q": [[(1, 0), (3, 0), (4, 1.1), (4, 4.9), (3, 6), (1, 6), (0, 4.9), (0, 1.1), (1, 0)], [(2.6, 4.2), (4.2, 6.4)]],
    "U": [[(0, 0), (0, 4.9), (1, 6), (3, 6), (4, 4.9), (4, 0)]],
    "W": [[(0, 0), (1, 6), (2, 2.4), (3, 6), (4, 0)]],
    "X": [[(0, 0), (4, 6)], [(4, 0), (0, 6)]],
    "Z": [[(0, 0), (4, 0), (0, 6), (4, 6)]],
})

INKY = (38, 30, 46)
CARD = (206, 158, 104)
CARD_D = (160, 112, 70)
CARD_L = (236, 198, 146)
TAPE = (240, 224, 178)


class Pen:
    """The canvas `c`, with one word for each flat shape."""

    def __init__(self, c):
        self.c = c

    def rect(self, x0, y0, x1, y1, col, a=1.0):
        self.c.put(self.c.mask(box(x0, y0, x1, y1)), col, a)

    def rects(self, boxes, col, a=1.0):
        boxes = list(boxes)
        if boxes:
            self.c.put(self.c.mask(lambda p: [p.rect(*b) for b in boxes]), col, a)

    def poly(self, pts, col, a=1.0):
        self.c.put(self.c.mask(lambda p: p.poly(pts)), col, a)

    def polys(self, many, col, a=1.0):
        many = list(many)
        if many:
            self.c.put(self.c.mask(lambda p: [p.poly(q) for q in many]), col, a)

    def oval(self, x, y, rx, ry, col, a=1.0):
        self.c.put(self.c.mask(lambda p: p.ellipse(x, y, rx, ry)), col, a)

    def ovals(self, many, col, a=1.0):
        many = list(many)
        if many:
            self.c.put(self.c.mask(lambda p: [p.ellipse(*q) for q in many]), col, a)

    def line(self, pts, w, col, a=1.0):
        self.c.put(self.c.mask(lambda p: p.line(pts, w)), col, a)

    def lines(self, many, w, col, a=1.0):
        many = list(many)
        if many:
            self.c.put(self.c.mask(lambda p: [p.line(q, w) for q in many]), col, a)

    def block(self, x0, y0, x1, y1, col, edge=3.0, ink=True):
        """A box with a light top and left and a shaded right and foot."""
        if ink:
            self.rect(x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, INKY)
        self.rect(x0, y0, x1, y1, col)
        self.rect(x1 - edge, y0, x1, y1, scale(col, .74)); self.rect(x0, y1 - edge, x1, y1, scale(col, .74))
        self.rect(x0, y0, x1 - edge, y0 + edge * .7, mix(col, (255, 250, 230), .45)); self.rect(x0, y0, x0 + edge * .7, y1 - edge, mix(col, (255, 250, 230), .3))

    def opening(self, x0, y0, x1, y1, bars=(1, 1), frame=INKY, w=4.0, sill=True):
        """A window in the wall of a room: a frame with its contour, and an
        opening on the scenery behind the wall. Draw it after the wall."""
        c, e = self.c, 2.0
        self.rect(x0 - w - e, y0 - w - e, x1 + w + e, y1 + w + e, INKY); self.rect(x0 - w, y0 - w, x1 + w, y1 + w, frame)
        self.rect(x0 - w, y0 - w, x1 + w, y0 - w + 1.6, mix(frame, (255, 255, 255), .4)); self.rect(x0 - 1.4, y0 - 1.4, x1 + 1.4, y1 + 1.4, INKY)
        m = c.mask(box(x0 + 1.6, y0 + 3, x1, y1))
        c.cut(m)
        k = (x1 - x0) * .42
        for a, b in ((.3, .9), (1.1, 1.3)):
            c.put(m * c.mask(lambda p: p.poly([(x0 + k * a, y1), (x0 + k * b, y1), (x0 + k * (b + 1), y0), (x0 + k * (a + 1), y0)])), (255, 250, 232), .2)
        nx, ny = bars
        for r, col in ((1.9, INKY), (.8, frame)):
            self.rects([(x0 + (x1 - x0) * i / (nx + 1) - r, y0, x0 + (x1 - x0) * i / (nx + 1) + r, y1) for i in range(1, nx + 1)]
                       + [(x0, y0 + (y1 - y0) * i / (ny + 1) - r, x1, y0 + (y1 - y0) * i / (ny + 1) + r) for i in range(1, ny + 1)], col)
        if sill:
            self.rect(x0 - w - 8, y1 + w, x1 + w + 8, y1 + w + 11, INKY); self.rect(x0 - w - 6, y1 + w + 2, x1 + w + 6, y1 + w + 9, mix(frame, (255, 255, 255), .3))

    def glass(self, x0, y0, x1, y1, lit=False, bars=(1, 1), frame=INKY, w=2.0):
        """The window of a front, seen from the street: two flat tones and a
        slanted light. A room looks out through `opening`."""
        self.rect(x0 - w * 1.6, y0 - w * 1.6, x1 + w * 1.6, y1 + w * 1.6, frame)
        a, b = ((255, 214, 128), (255, 236, 178)) if lit else ((112, 142, 186), (164, 194, 222))
        self.rect(x0, y0, x1, y1, a)
        k = (x1 - x0) * .42
        m = self.c.mask(box(x0, y0, x1, y1)) * self.c.mask(lambda p: p.poly([(x0 + k * .3, y1), (x0 + k * 1.1, y1), (x0 + k * 2.1, y0), (x0 + k * 1.3, y0)]))
        self.c.put(m, b)
        nx, ny = bars
        self.rects([(x0 + (x1 - x0) * i / (nx + 1) - w / 2, y0, x0 + (x1 - x0) * i / (nx + 1) + w / 2, y1) for i in range(1, nx + 1)]
                   + [(x0, y0 + (y1 - y0) * i / (ny + 1) - w / 2, x1, y0 + (y1 - y0) * i / (ny + 1) + w / 2) for i in range(1, ny + 1)], frame)

    def text(self, words, cx, top, h, col, under=None, weight=1.15):
        lettering(self.c, words, cx, top, h, col, weight=weight, under=under)

    def bricks(self, x0, y0, x1, y1, col, joint=None, course=16, long=36):
        """Flat courses with a few bricks of another tone."""
        self.rect(x0, y0, x1, y1, col)
        rng = self.c.rand("bricks", x0, y0)
        cells = [(max(x0, x), y, min(x1, x + long), min(y1, y + course)) for r, y in enumerate(_steps(y0, y1, course)) for x in _steps(x0 - (long / 2 if r % 2 else 0), x1, long)]
        cells = [b for b in cells if b[2] - b[0] > 3]
        for tone in (.9, 1.09):
            self.rects([b for b in cells if rng.random() < .16], scale(col, tone))
        self.rects([(x0, y - .8, x1, y + .8) for y in _steps(y0 + course, y1, course)] + [(b[0] - .7, b[1], b[0] + .7, b[3]) for b in cells if b[0] > x0], joint or scale(col, .72), .7)

    def carton(self, x, foot, w, h, col=CARD, tape=True):
        self.block(x, foot - h, x + w, foot, col, 2.6)
        if tape:
            self.rect(x + w * .42, foot - h, x + w * .58, foot, TAPE); self.rect(x + w * .12, foot - h * .34, x + w * .34, foot - h * .16, CREAM)


def _steps(a, b, step):
    out = []
    while a < b:
        out.append(a)
        a += step
    return out


def pen(draw):
    """Give a piece's `draw(c, k[, t])` a Pen in place of the canvas and kit."""
    def go(c, _k, *t):
        draw(Pen(c), *t)
    return go


def still(name, draw):
    """A still part of a piece that moves, drawn one time."""
    def go(b, *args):
        b.c.still(name, lambda q: draw(Pen(q), *args))
    return go


def thing(w, h, draw, px=4, **kw):
    """A single thing in a frame of its own; its floor is the frame's foot."""
    return Piece((0, 0, w, h), pen(draw), px=px, ink=kw.pop("ink", INK), **kw)


def bay(w, h, draw, px=2):
    """A bay of a wall that repeats side by side, and floor over floor. Its
    drawing goes one unit past each side, so no light shows between two."""
    def go(c, _k):
        draw(Pen(c))
        cols, rows = np.where((c.x[0] >= 0) & (c.x[0] <= w))[0], np.where((c.y[:, 0] >= 0) & (c.y[:, 0] <= h))[0]
        for sheet in (c.rgb, c.alpha):
            sheet[:, :cols[0]], sheet[:, cols[-1] + 1:] = sheet[:, cols[:1]], sheet[:, cols[-1:]]
            sheet[:rows[0]], sheet[rows[-1] + 1:] = sheet[rows[:1]], sheet[rows[-1:]]
    return Piece((-1, -1, w + 1, h + 1), go, px=px, ink=0, body=(0, 0, w, h))


def place(frame, draw, **kw):
    """A piece in the coordinates of its room."""
    return Piece(frame, pen(draw), ink=kw.pop("ink", INK), **kw)


__all__ = [n for n in dir() if not n.startswith("__")]
