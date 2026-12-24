"""Fittings of the haunted floors of Hylbert's Hotel, one thing to a prop.

- ``hylbert_wall_sconce``: a carved brass plate and arm, a tulip glass, and a
  ghost flame at its middle. ``idle`` 8 frames.
- ``hylbert_chandelier``: a tarnished brass ring of five ghost candles, hung
  by its top edge, cobwebs between the arms. ``idle`` 8.
- ``hylbert_luggage_cart``: the bellhop's brass cart, empty. What stands on
  it is placed on its deck (`CART_DECK` from its foot).
- ``hylbert_case_trunk``, ``hylbert_case_valise``, ``hylbert_case_open``: the
  guests' luggage, each a prop a room can stack, break or haunt. In the open
  one something looks out; ``idle`` 8.
- ``hylbert_floor_strip``: checkered marble that tiles end to end. Its cracks
  are ``hylbert_floor_crack``, laid over it.

No drop shadows.
"""

from __future__ import annotations

import math
from typing import Dict

import numpy as np

from ._district_props import Piece, targets
from ._finish import GILT, bump, contour, curve, gloss, relief, rod, smooth, solid
from ._flame import GHOST, flames, glow
from ._town_kit import box, mix, scale

INK = (30, 20, 34)
#: Brass gone dull: the wing's lamps burn green on it.
BRASS = ((40, 26, 30), (92, 64, 44), (156, 116, 66), (206, 170, 104), (240, 226, 178))
TUBE = (176, 132, 70)
WAX = (206, 202, 188)
WEB = (206, 214, 222)
LEATHER = (132, 72, 46)
PLUM = (104, 60, 108)
TAN = (156, 110, 66)
#: The cart's deck is this high over its feet.
CART_DECK = 25


def spectral(c, m, x, y, reach, amount=0.35):
    """The ghost light on the faces near (x, y)."""
    c.put(m * np.clip(1 - np.hypot(c.x - x, c.y - y) / reach, 0, 1), GHOST[1], amount)


def wall_sconce(c, _k, t):
    x, fx, fy = 24, 24, 25
    glow(c, fx, fy, 24, GHOST[1], 0.42, t)
    # The plate: a carved oval with a leaf at each end.
    d = np.sqrt(((c.x - x) / 9.0) ** 2 + ((c.y - 50) / 14.0) ** 2)
    plate = np.clip((1.0 - d) * 9 * c.k + 0.5, 0, 1)
    height = np.interp(d, [0, 0.5, 0.62, 0.74, 0.88, 1.0], [1.6, 1.3, 0.5, 1.5, 1.7, 0.0]).astype(np.float32)
    leaves = np.zeros_like(height)
    for cy, way in ((36.5, -1), (64.0, 1)):
        for a in (-0.95, 0.0, 0.95):
            leaves = np.maximum(leaves, bump(c, x + math.sin(a) * 4.2, cy + way * math.cos(a) * 1.4, 4.6, 1.8, height=2.4, angle=way * (math.pi / 2 - a) if way > 0 else -(math.pi / 2 - a)))
    whole = np.maximum(plate, np.clip(leaves * 2, 0, 1))
    contour(c, whole, INK, 0.8)
    relief(c, whole, np.maximum(height * (plate > 0), leaves), BRASS)
    # The arm swings down off the plate and up to the cup.
    rod(c, curve([(x, 55), (x + 6, 60), (x + 9, 54), (x + 5, 47), (x, 43)], closed=False), 2.4, TUBE, ink=INK)
    rod(c, curve([(x, 55), (x - 6, 60), (x - 9, 54), (x - 5, 47), (x, 43)], closed=False), 2.4, TUBE, ink=INK)
    boss = bump(c, x, 55, 3.4, height=3.0)
    relief(c, np.clip(boss * 2, 0, 1), boss, BRASS)
    cup = c.mask(lambda p: p.poly([(x - 8.5, 35), (x + 8.5, 35), (x + 5, 40), (x + 2, 42), (x + 1.6, 45), (x - 1.6, 45), (x - 2, 42), (x - 5, 40)]))
    solid(c, cup, TUBE, ink=INK, light=0.35, shade=0.45, lip=0.9)
    solid(c, c.mask(box(x - 2.3, 29, x + 2.3, 35.4)), WAX, ink=INK, ink_width=0.4, light=0.3)
    # A tulip glass, open at the top, seen through.
    glass = smooth(c, [(x - 7, 35), (x - 7, 35), (x - 9.5, 28), (x - 8, 20), (x - 9.5, 13), (x - 9.5, 13), (x + 9.5, 13), (x + 9.5, 13), (x + 8, 20), (x + 9.5, 28), (x + 7, 35), (x + 7, 35)])
    c.put(glass, (150, 226, 224), 0.13)
    flames(c, [(fx, 30.5, 17, 3.7, 0.4)], t, GHOST)
    rim = np.clip(glass - np.clip(c.soften(glass, 0.8) * 2 - 1, 0, 1), 0, 1)
    c.put(rim, (190, 240, 238), 0.55)
    gloss(c, c.mask(lambda p: p.line([(x - 7.2, 30), (x - 6.4, 22), (x - 7.2, 16)], 1.3)), amount=0.6, blur=0.4)
    spectral(c, np.maximum(plate, cup), fx, fy, 34, 0.3 + 0.05 * math.sin(math.tau * t))


CUPS = [(80 + u, 74 + v) for u, v in ((-54, 0), (-28, 5), (0, 7), (28, 5), (54, 0))]


def chandelier(c, _k, t):
    x = 80
    glow(c, x, 58, 70, GHOST[1], 0.16, t)
    for i, (px, py) in enumerate(CUPS):
        glow(c, px, py - 19, 17, GHOST[1], 0.34, t + i * 0.2)
    c.still("metal", chandelier_metal)
    flames(c, [(px, py - 11.5, 17, 3.6, i * 1.9) for i, (px, py) in enumerate(CUPS)], t, GHOST)
    # Two long threads of web sway.
    for i, wx in enumerate((x - 52, x + 42)):
        sway = 2.6 * math.sin(math.tau * t + i * 2)
        c.put(c.mask(lambda p, wx=wx, sway=sway: p.line(curve([(wx, 80), (wx + sway * 0.4, 98), (wx + sway, 118 - 6 * i)], closed=False), 0.6)), WEB, 0.6)


def chandelier_metal(c):
    """The chain, the ring, the candles and the webs between the arms."""
    x, ring_y, cups = 80, 80, CUPS
    for y in range(3, 34, 7):  # the chain
        c.put(c.mask(lambda p, y=y: p.ellipse(x, y, 2.6, 4.6)), INK)
        link = np.clip(c.mask(lambda p, y=y: p.ellipse(x, y, 2.0, 4.0)) - c.mask(lambda p, y=y: p.ellipse(x, y, 0.7, 2.5)), 0, 1)
        c.put(link, TUBE)
        c.put(link * (c.x < x), scale(TUBE, 1.35), 0.6)
    far = [(x + 54 * math.cos(a), ring_y - 6 + 9 * math.sin(a)) for a in np.linspace(math.pi, math.tau, 40)]
    rod(c, far, 2.6, scale(TUBE, 0.62), ink=INK)
    for px, py in cups:
        side = px - x
        rod(c, curve([(x + side * 0.05, 58), (x + side * 0.45, 80 + abs(side) * 0.12), (px, py + 8), (px, py)], closed=False), 2.8, TUBE, ink=INK)
    # The turned spindle.
    body = np.zeros_like(c.x)
    for cy, rx, ry in ((37, 4, 3), (43, 6, 5), (52, 9, 7), (61, 5, 5), (70, 7, 5), (78, 4, 5), (85, 2.2, 4)):
        body = np.maximum(body, bump(c, x, cy, rx, ry, height=rx * 0.7))
    cover = np.clip(body * 2, 0, 1)
    contour(c, cover, INK, 0.8)
    relief(c, cover, body, BRASS)
    near = [(x + 54 * math.cos(a), ring_y - 6 + 13 * math.sin(a)) for a in np.linspace(0, math.pi, 50)]
    rod(c, near, 3.4, TUBE, ink=INK)
    for px, py in cups:
        drop = c.mask(lambda p, px=px, py=py: p.poly([(px, py + 9), (px + 2.6, py + 14), (px, py + 22), (px - 2.6, py + 14)]))
        solid(c, drop, (126, 206, 204), ink=INK, ink_width=0.4, light=0.6, shade=0.45, lip=0)
        c.put(c.mask(lambda p, px=px, py=py: p.poly([(px, py + 10), (px - 1.8, py + 14), (px, py + 18)])), (232, 255, 250), 0.75)
        solid(c, c.mask(lambda p, px=px, py=py: p.poly([(px - 7, py - 2), (px + 7, py - 2), (px + 3, py + 3), (px - 3, py + 3)])), TUBE, ink=INK, light=0.4, shade=0.45, lip=0.9)
        wax = c.mask(lambda p, px=px, py=py: (p.rect(px - 2.8, py - 12, px + 2.8, py - 2), p.ellipse(px + 2.2, py - 7, 1.4, 3.4)))
        solid(c, wax, WAX, ink=INK, ink_width=0.5, light=0.25, shade=0.3)
    # Cobwebs between the arms.
    for (ax, ay), (bx, by) in zip(cups, cups[1:]):
        for sag in (6, 11, 17):
            c.put(c.mask(lambda p, a=(ax, ay + 3), b=(bx, by + 3), sag=sag: p.line(curve([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + sag), b], closed=False), 0.45)), WEB, 0.5)
        for u in (0.3, 0.5, 0.7):
            wx = ax + (bx - ax) * u
            c.put(c.mask(lambda p, wx=wx, ay=ay: p.line([(wx, ay + 6), (wx, ay + 18)], 0.35)), WEB, 0.4)


def luggage_cart(c, _k):
    deck = 120 - CART_DECK
    # The far hoop, then the deck, then the near hoop.
    def hoop(x0, x1, top, width, tone):
        r = 22
        path = [(x0, deck)] + [(x0 + r - r * math.cos(a), top + r - r * math.sin(a)) for a in np.linspace(0, math.pi / 2, 14)]
        path += [(x1 - r + r * math.sin(a), top + r - r * math.cos(a)) for a in np.linspace(0, math.pi / 2, 14)] + [(x1, deck)]
        rod(c, path, width, tone, ink=INK)

    hoop(20, 118, 5, 3.4, scale(TUBE, 0.72))
    rod(c, [(20, 47), (118, 47)], 2.2, scale(TUBE, 0.66), ink=INK)
    for x, near in ((30, False), (112, False), (17, True), (101, True)):
        tone = 1.0 if near else 0.7
        solid(c, c.mask(lambda p, x=x: p.poly([(x - 4, 102), (x + 4, 102), (x + 2.4, 112), (x - 2.4, 112)])), scale(TUBE, tone * 0.9), ink=INK)
        wheel = c.mask(lambda p, x=x: p.ellipse(x, 113.4, 6.3))
        c.put(c.mask(lambda p, x=x: p.ellipse(x, 113.4, 6.6)), INK)
        c.put(wheel, scale((66, 58, 70), tone))
        c.put(c.mask(lambda p, x=x: p.ellipse(x - 0.6, 112.6, 4.9)), scale((86, 76, 90), tone))
        hub = bump(c, x, 113.4, 3.0, height=2.4)
        relief(c, np.clip(hub * 2, 0, 1), hub, BRASS)
    top = c.mask(lambda p: p.poly([(9, deck + 3), (113, deck + 3), (121, deck - 3), (18, deck - 3)]))
    contour(c, top, INK, 0.8)
    c.paint(top, c.ramp([(deck - 3, (128, 44, 58)), (deck + 3, (166, 62, 72))]))
    pile = np.sin(c.noise("carpet", 60, 6, 2) * 30) * 0.5
    c.tone(top * pile, 0.12)
    side = c.mask(lambda p: p.poly([(9, deck + 3), (113, deck + 3), (121, deck - 3), (121, deck + 4), (113, 105), (9, 105)]))
    contour(c, side, INK, 0.6)
    lit = np.clip(1 - np.abs(c.y - deck - 6) / 6, 0, 1) * 1.6
    relief(c, side, lit, BRASS)
    beads = np.zeros_like(c.x)
    for x in np.arange(13, 111, 4.9):
        beads = np.maximum(beads, bump(c, x, deck + 6.6, 1.25, height=1.4))
    relief(c, np.clip(beads * 3, 0, 1), beads, GILT)
    rod(c, [(121, deck + 1), (125, deck - 6), (125, 58), (116, 52)], 2.8, TUBE, ink=INK)  # the push bar
    hoop(11, 109, 10, 4.4, TUBE)
    rod(c, [(11, 52), (109, 52)], 2.6, TUBE, ink=INK)
    for x in (11, 109):
        for y in (52, deck - 2):
            knob = bump(c, x, y, 4.0, 3.0, height=3.0)
            m = np.clip(knob * 2, 0, 1)
            contour(c, m, INK, 0.5)
            relief(c, m, knob, BRASS)
    ball = bump(c, 60, 9, 5, 4.4, height=4.4)
    contour(c, np.clip(ball * 2, 0, 1), INK, 0.6)
    relief(c, np.clip(ball * 2, 0, 1), ball, GILT)
    # Two hooks for hangers, and the web of the years.
    for x in (42, 78):
        rod(c, curve([(x, 11), (x, 17), (x + 3, 20), (x + 5, 17)], closed=False), 1.4, TUBE, ink=INK)
    for r in (7, 12, 17):
        c.put(c.mask(lambda p, r=r: p.line(curve([(13, 52 - r), (13 + r * 0.55, 52 - r * 0.55), (13 + r, 52)], closed=False), 0.4)), WEB, 0.55)
    c.put(c.mask(lambda p: p.line([(13, 52), (26, 39)], 0.4)), WEB, 0.55)


def case_body(c, x0, y0, x1, y1, colour, tag, *, straps=(), seam=0.3, bound=True):
    """A leather case on its side: grain, a stitched edge, corners and straps."""
    r = 3.2
    m = smooth(c, [(x0, y0 + r), (x0, y0 + r), (x0 + r * 0.3, y0 + r * 0.3), (x0 + r, y0), (x0 + r, y0), (x1 - r, y0), (x1 - r, y0), (x1 - r * 0.3, y0 + r * 0.3), (x1, y0 + r), (x1, y0 + r),
                   (x1, y1 - r), (x1, y1 - r), (x1 - r * 0.3, y1 - r * 0.3), (x1 - r, y1), (x1 - r, y1), (x0 + r, y1), (x0 + r, y1), (x0 + r * 0.3, y1 - r * 0.3), (x0, y1 - r), (x0, y1 - r)])
    solid(c, m, colour, ink=INK, ink_width=0.8, light=0.25, shade=0.4, lip=0.9, foot=0.8)
    c.tone(m * (c.noise(("hide", tag), 30, 22, 3) - 0.5), 0.35)
    inner = np.clip(c.soften(m, 1.6) * 3 - 2.1, 0, 1)
    stitch = np.clip(1 - np.abs(inner - 0.5) * 3.2, 0, 1) * (np.sin((c.x + c.y) * 3.4) > -0.1)
    c.put(stitch * m, mix(colour, (250, 220, 170), 0.55), 0.6)
    y = y0 + (y1 - y0) * seam
    c.put(c.mask(lambda p: p.line([(x0, y), (x1, y)], 1.0)) * m, scale(colour, 0.35))
    c.put(c.mask(lambda p: p.line([(x0 + 1, y + 0.9), (x1 - 1, y + 0.9)], 0.45)) * m, mix(colour, (255, 224, 180), 0.4), 0.7)
    for x in straps:
        solid(c, c.mask(box(x - 2.2, y0, x + 2.2, y1)) * m, scale(colour, 0.55), ink=INK, ink_width=0.4, light=0.2, shade=0.3)
        buckle = np.clip(c.mask(box(x - 3.1, y - 1.0, x + 3.1, y + 4.6)) - c.mask(box(x - 1.7, y + 0.5, x + 1.7, y + 3.1)), 0, 1)
        contour(c, buckle, INK, 0.4)
        relief(c, buckle, np.clip(c.soften(buckle, 0.5) * 2, 0, 2), BRASS)
    if bound:
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            cap = bump(c, cx, cy, 6.0, 6.0, height=2.0)
            k = np.clip(cap * 4, 0, 1) * m
            c.put(np.clip(c.soften(k, 0.5) * 2, 0, 1) * m, INK, 0.7)
            relief(c, k, cap, BRASS)
    return m, y


def handle(c, x, y, half, tone):
    rod(c, curve([(x - half, y + 0.5), (x - half, y - 3), (x - half + 2.4, y - 4.6), (x + half - 2.4, y - 4.6), (x + half, y - 3), (x + half, y + 0.5)], closed=False), 2.0, tone, ink=INK)


def tag(c, x, y, lean):
    """A paper luggage label on a string."""
    c.put(c.mask(lambda p: p.line([(x, y), (x + lean, y + 5)], 0.6)), WEB)
    card = c.mask(lambda p: p.poly([(x + lean - 2.6, y + 6.4), (x + lean, y + 4.4), (x + lean + 2.6, y + 6.4), (x + lean + 2.6, y + 14), (x + lean - 2.6, y + 14)]))
    solid(c, card, (222, 206, 170), ink=INK, ink_width=0.4, lip=0)
    # Infinity: the next room, always.
    c.put(c.mask(lambda p: [p.line([(x + lean + s * (1.3 + 0.9 * math.cos(a)), y + 10 + 0.9 * math.sin(a)) for a in np.linspace(0, math.tau, 14)], 0.5) for s in (-1, 1)]), (110, 40, 50))


def case_trunk(c, _k):
    case_body(c, 2, 7, 60, 33, LEATHER, "trunk", straps=(15, 47))
    handle(c, 31, 7, 7, scale(LEATHER, 0.7))
    lock = c.mask(box(28, 13.5, 34, 20))
    contour(c, lock, INK, 0.4)
    relief(c, lock, np.clip(c.soften(lock, 0.7) * 2, 0, 2), BRASS)
    c.put(c.mask(lambda p: (p.ellipse(31, 16.2, 0.9), p.rect(30.6, 16.2, 31.4, 18.6))), INK)
    stamp = c.mask(lambda p: p.ellipse(39, 26.5, 4.4, 3.4))
    c.put(stamp, (214, 190, 140), 0.85)
    c.put(c.mask(lambda p: p.poly([(36, 28.4), (38.6, 24.6), (40, 26.4), (41, 25.4), (42.4, 28.4)])), (70, 100, 108), 0.9)


def case_valise(c, _k):
    case_body(c, 2, 8, 34, 48, PLUM, "valise", straps=(9.5, 26.5), seam=0.24)
    handle(c, 18, 8, 6, scale(PLUM, 0.7))
    tag(c, 18, 7, 1.2)


def case_open(c, _k, t):
    mouth = 32
    glow(c, 28, mouth - 2, 25, GHOST[1], 0.34, t)
    # The lid stands up behind, its lining showing.
    lid = c.mask(lambda p: p.poly([(6, mouth), (3.5, 10), (6, 7), (50, 4.5), (53, 7), (52, mouth)]))
    solid(c, lid, TAN, ink=INK, ink_width=0.8, light=0.25, shade=0.35)
    lining = c.mask(lambda p: p.poly([(9.5, mouth), (7.4, 12), (49, 9.4), (48.6, mouth)]))
    c.paint(lining, c.ramp([(9, (116, 46, 66)), (mouth, (40, 22, 40))]))
    for u in range(5):
        for v in range(3):
            c.put(c.mask(lambda p, u=u, v=v: p.ellipse(13.5 + u * 7.6 + (v % 2) * 3.6, 14.5 + v * 5.6 - u * 0.4, 0.7)) * lining, (206, 160, 96), 0.8)
    c.put(lining * np.clip(1 - (mouth - c.y) / 20, 0, 1), GHOST[1], 0.35)
    # Something looks out of it.
    y = mouth - 3.2 + 1.1 * math.sin(math.tau * t)
    head = smooth(c, [(17, mouth + 4), (16, y - 2), (20, y - 9), (28, y - 12), (36, y - 9), (40, y - 2), (39, mouth + 4)])
    c.paint(head * 0.86, c.ramp([(y - 12, (196, 250, 238)), (mouth + 3, (44, 150, 156))]))
    shut = 0.75 < t < 0.87
    for ex in (24, 32):
        eye = c.mask(lambda p, ex=ex: p.ellipse(ex, y - 3.6, 2.0, 0.5 if shut else 2.6))
        c.put(eye, INK)
        if not shut:
            c.put(c.mask(lambda p, ex=ex: p.ellipse(ex - 0.5, y - 4.6, 0.6)), (240, 255, 250))
    case_body(c, 4, mouth, 53, 53, TAN, "open", straps=(13, 44), seam=0.0)
    for x in (20, 36):  # its fingers on the edge
        for i in range(3):
            f = c.mask(lambda p, x=x, i=i: p.ellipse(x - 2.6 + i * 2.6, mouth + 1.2, 1.25, 2.5))
            contour(c, f, (24, 84, 96), 0.35)
            c.put(f, (170, 244, 232))
    glint = bump(c, 28.5, mouth + 5, 2.6, 2.2, height=2)
    relief(c, np.clip(glint * 3, 0, 1), glint, BRASS)


def floor_strip(c, _k):
    """Two courses of polished checks. Each check is cut from its own piece of
    marble, and the pattern meets itself at the ends."""
    dark, pale = (54, 50, 82), (176, 168, 188)
    # Veins that repeat every 128: the field is made of whole waves.
    a = math.tau * c.x / 128
    warp = 1.6 * np.sin(2 * a + c.y * 0.21) + 1.1 * np.sin(5 * a - c.y * 0.33 + 1.0)
    for col in range(8):
        for row in range(2):
            x0, y0 = col * 16, row * 16
            is_pale = (col + row) % 2 == 0
            m = c.mask(box(x0 + 0.25, y0 + 0.25, x0 + 15.75, y0 + 15.75))
            rng = c.rand("check", col, row)
            tone = scale(pale if is_pale else dark, rng.uniform(0.93, 1.07))
            c.paint(m, c.ramp([(y0, mix(tone, (255, 255, 255), 0.10)), (y0 + 16, scale(tone, 0.90))]))
            turn = rng.uniform(0, math.pi)
            u = (c.x * math.cos(turn) + c.y * math.sin(turn)) * 0.36 + warp + rng.uniform(0, 6)
            vein = np.clip(1 - np.abs(np.sin(u)) * 7, 0, 1)
            c.put(vein * m, (128, 112, 150) if is_pale else (122, 112, 164), 0.42)
            edge = np.clip(m - c.mask(box(x0 + 0.9, y0 + 0.9, x0 + 16, y0 + 16)), 0, 1)
            c.put(edge, (255, 250, 255), 0.42 if is_pale else 0.26)
            foot = np.clip(m - c.mask(box(x0, y0, x0 + 15.1, y0 + 15.1)), 0, 1)
            c.put(foot, INK, 0.30)
            c.tone(m * np.clip(1 - np.abs((c.x - x0) + (c.y - y0) - 13) / 3.4, 0, 1), 0.13)
    c.put(np.clip(1 - c.alpha, 0, 1), INK)
    c.put(c.mask(box(-1, 0, 129, 1.3)), (232, 224, 240), 0.75)  # the worn nosing
    c.tone(np.clip((c.y - 20) / 12, 0, 1), -0.38)


def floor_crack(c, _k, t):
    """A crack the wing's light comes up through."""
    beat = 0.72 + 0.28 * math.sin(math.tau * t)
    main = [(6, 1), (13, 7), (10, 12), (19, 17), (17, 23), (26, 29)]
    forks = [[(13, 7), (22, 6), (28, 10)], [(19, 17), (30, 16), (36, 21)], [(10, 12), (3, 16)]]
    for path, w in [(main, 1.9)] + [(f, 1.2) for f in forks]:
        c.put(c.soften(c.mask(lambda p, path=path, w=w: p.line(path, w * 2.4)), 1.6), GHOST[1], 0.5 * beat)
    for path, w in [(main, 1.9)] + [(f, 1.2) for f in forks]:
        c.put(c.mask(lambda p, path=path, w=w: p.line(path, w + 0.9)), INK)
    for path, w in [(main, 1.9)] + [(f, 1.2) for f in forks]:
        c.put(c.mask(lambda p, path=path, w=w: p.line(path, w * 0.5)), GHOST[2], 0.55 + 0.4 * beat)


_HOTEL = ("math", "hylberts_hotel")
PIECES: Dict[str, Piece] = {
    "hylbert_wall_sconce": Piece((0, 0, 48, 72), wall_sconce, px=3, traits=_HOTEL, frames=8, frame_ms=100),
    "hylbert_chandelier": Piece((0, 0, 160, 128), chandelier, px=2, traits=_HOTEL, frames=8, frame_ms=110),
    "hylbert_luggage_cart": Piece((0, 0, 128, 120), luggage_cart, traits=_HOTEL),
    "hylbert_case_trunk": Piece((0, 0, 62, 34), case_trunk, traits=_HOTEL),
    "hylbert_case_valise": Piece((0, 0, 36, 49), case_valise, traits=_HOTEL),
    "hylbert_case_open": Piece((0, 0, 57, 54), case_open, px=3, traits=_HOTEL, frames=8, frame_ms=160),
    "hylbert_floor_strip": Piece((0, 0, 128, 32), floor_strip, px=2, traits=_HOTEL),
    "hylbert_floor_crack": Piece((0, 0, 40, 32), floor_crack, px=3, traits=_HOTEL, frames=8, frame_ms=160),
}
PAL: dict = {}
TARGETS = targets(PIECES, PAL)
