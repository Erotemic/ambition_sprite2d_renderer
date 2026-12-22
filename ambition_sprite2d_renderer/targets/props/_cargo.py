"""Cargo and dockside gear drawn once: crates, barrels, rope, lanterns, nets.

Each draws at a point in the caller's own coordinates, so a room's art can
hold one or a prop can be one.
"""

from __future__ import annotations

import math

import numpy as np

from ._finish import contour, curve, gloss, rod, smooth, solid
from ._town_kit import box, mix, scale

INK = (34, 24, 20)
OAK = (150, 104, 66)
IRON = (86, 88, 96)
ROPE = (188, 156, 104)
LAMP = (255, 214, 140)


def crate(c, x0, y0, x1, y1, colour=OAK, *, stencil=None, tag=0):
    """A slatted packing crate: boards, a nailed frame and one brace."""
    w, h = x1 - x0, y1 - y0
    rail = min(w, h) * 0.15
    c.put(c.mask(box(x0 - 0.7, y0 - 0.7, x1 + 0.7, y1)), INK)
    count = max(3, int(round(h / 7.0)))
    rng = c.rand("crate", tag)
    for i in range(count):
        a, b = y0 + h * i / count, y0 + h * (i + 1) / count
        solid(c, c.mask(box(x0, a + 0.35, x1, b - 0.35)), scale(colour, 0.78 + rng.uniform(-0.07, 0.07)), light=0.12, shade=0.25,
              lip=0.5, foot=0.4, grain=0.2, grain_tag=("crate", tag, i))
    if stencil:
        stencil(x0 + w / 2, y0 + h / 2)
    frame = scale(colour, 1.02)
    brace = c.mask(lambda p: p.poly([(x0 + rail * 0.6, y1 - rail * 1.7), (x0 + rail * 1.7, y1 - rail * 0.6), (x1 - rail * 0.6, y0 + rail * 1.7), (x1 - rail * 1.7, y0 + rail * 0.6)]))
    if not stencil:
        solid(c, brace, frame, ink=INK, ink_width=0.4, light=0.15, shade=0.25, lip=0.4, foot=0.4, grain=0.14, grain_tag=("brace", tag))
    for part in ((x0, y0, x0 + rail, y1), (x1 - rail, y0, x1, y1), (x0, y0, x1, y0 + rail), (x0, y1 - rail, x1, y1)):
        solid(c, c.mask(box(*part)), frame, ink=INK, ink_width=0.35, light=0.22, shade=0.25, lip=0.6, foot=0.5, grain=0.16,
              grain_tag=("frame", tag, part), vertical=part[3] - part[1] > part[2] - part[0])
    nails = [(x, y) for x in (x0 + rail / 2, x1 - rail / 2) for y in (y0 + rail / 2, y1 - rail / 2)]
    c.put(c.mask(lambda p: [p.ellipse(x, y, 0.7, 0.7) for x, y in nails]), (56, 48, 46))


def barrel(c, x, ground, w=18, h=26, colour=OAK, *, tag=0):
    """A coopered barrel stood on end: swelling staves, iron hoops, a rim."""
    top = ground - h
    a, b = w * 0.40, w * 0.5
    body = smooth(c, [(x - a, top + 1), (x - a, top + 1), (x + a, top + 1), (x + a, top + 1), (x + b * 0.97, top + h * 0.3), (x + b, top + h * 0.5), (x + b * 0.97, top + h * 0.72),
                      (x + a, ground), (x + a, ground), (x - a, ground), (x - a, ground), (x - b * 0.97, top + h * 0.72), (x - b, top + h * 0.5), (x - b * 0.97, top + h * 0.3)])
    solid(c, body, colour, ink=INK, ink_width=0.6, light=0.12, shade=0.2, lip=0, foot=0.6, grain=0.18, grain_tag=("barrel", tag), vertical=True)
    c.tone(body * np.clip((c.x - x) / (w / 2), -1, 1), -0.38)
    c.tone(body * np.clip(1 - np.abs(c.x - (x - w * 0.2)) / (w * 0.16), 0, 1), 0.22)
    for t in (-0.62, -0.3, 0.02, 0.34, 0.66):
        stave = curve([(x + a * t, top + 1), (x + b * t, top + h * 0.5), (x + a * t, ground)], closed=False)
        c.put(c.mask(lambda p, stave=stave: p.line(stave, 0.45)) * body, scale(colour, 0.5), 0.85)
    for y in (top + h * 0.12, top + h * 0.30, top + h * 0.68, top + h * 0.86):
        hoop = c.mask(box(x - w, y, x + w, y + max(1.5, h * 0.06))) * body
        c.put(hoop, IRON)
        c.tone(hoop * np.clip((c.x - x) / (w / 2), -1, 1), -0.42)
        c.put(hoop * c.mask(box(x - w, y, x + w, y + 0.5)), (164, 168, 178), 0.8)
        c.put(c.mask(lambda p, y=y: p.ellipse(x - w * 0.08, y + 0.9, 0.5, 0.5)), INK)
    lid = c.mask(lambda p: p.ellipse(x, top + 1, a, h * 0.05))
    contour(c, lid, INK, 0.4)
    c.put(lid, scale(colour, 0.66))
    c.put(c.mask(lambda p: p.ellipse(x, top + 0.7, a * 0.94, h * 0.03)), scale(colour, 0.95))


def coil(c, x, ground, r=10, colour=ROPE):
    """A coil of rope lying on the boards, its end thrown clear of it."""
    turns = 4
    for i in range(turns):
        y = ground - 1.6 - i * r * 0.16
        rx = r * (1.0 - 0.05 * i)
        ring = [(x + rx * math.cos(a), y + r * 0.22 * math.sin(a)) for a in np.linspace(0, math.tau, 41)]
        c.put(c.mask(lambda p, ring=ring: p.line(ring, r * 0.30)), INK)
        c.put(c.mask(lambda p, ring=ring: p.line(ring, r * 0.21)), scale(colour, 0.78 + 0.07 * i))
        twists = [(x + rx * math.cos(a), y + r * 0.22 * math.sin(a)) for a in np.arange(0.1, math.pi, 0.21)]
        c.put(c.mask(lambda p, twists=twists: [p.line([(u - 0.6, v + r * 0.09), (u + 0.6, v - r * 0.09)], 0.4) for u, v in twists]), scale(colour, 0.5), 0.8)
    tail = curve([(x + r * 0.9, ground - 2), (x + r * 1.3, ground - 1.2), (x + r * 1.7, ground - 1.8)], closed=False)
    rod(c, tail, r * 0.17, colour, ink=INK, ink_width=0.35)


def lantern(c, x, y, size=1.0, *, lit=0.7, hook=6.0):
    """A ship's lantern hung with its ring at (x, y - hook): a brass-caged
    glass, a domed cap, a flame."""
    s = size
    rod(c, [(x, y - hook), (x, y)], 0.7 * s, IRON, ink=INK, ink_width=0.3)
    c.light(c.mask(lambda p: p.ellipse(x, y + 8 * s, 15 * s, 15 * s), blur=7 * s), LAMP, lit * 0.45)
    glass = smooth(c, [(x - 3.4 * s, y + 4 * s), (x + 3.4 * s, y + 4 * s), (x + 4.4 * s, y + 8 * s), (x + 3.4 * s, y + 13 * s), (x - 3.4 * s, y + 13 * s), (x - 4.4 * s, y + 8 * s)])
    contour(c, glass, INK, 0.5 * s)
    c.paint(glass, c.ramp([(y + 4 * s, (224, 150, 70)), (y + 9 * s, (255, 232, 170)), (y + 13 * s, (232, 160, 80))]))
    c.put(smooth(c, [(x, y + 5.6 * s), (x + 1.4 * s, y + 9 * s), (x + 0.9 * s, y + 11.4 * s), (x - 0.9 * s, y + 11.4 * s), (x - 1.4 * s, y + 9 * s)]), (255, 252, 230))
    brass = (190, 142, 66)
    for u in (-1, 0, 1):
        c.put(c.mask(lambda p, u=u: p.line(curve([(x + u * 3.2 * s, y + 4 * s), (x + u * 4.6 * s, y + 8.4 * s), (x + u * 3.2 * s, y + 13 * s)], closed=False), 0.6 * s)), scale(brass, 0.72))
    cap = smooth(c, [(x, y - 0.4 * s), (x + 2 * s, y + 1 * s), (x + 4.4 * s, y + 4 * s), (x + 4.4 * s, y + 4 * s), (x - 4.4 * s, y + 4 * s), (x - 4.4 * s, y + 4 * s), (x - 2 * s, y + 1 * s)])
    solid(c, cap, brass, ink=INK, ink_width=0.4 * s, light=0.45, shade=0.35, lip=0, foot=0)
    solid(c, c.mask(box(x - 4 * s, y + 12.6 * s, x + 4 * s, y + 15 * s)), brass, ink=INK, ink_width=0.4 * s, light=0.35, shade=0.35, lip=0.4, foot=0)


def net_heap(c, x0, x1, ground, h, colour=ROPE):
    """A fishing net dumped in a heap, its cork floats along the top."""
    w = x1 - x0
    ridge = [(x0, ground), (x0 + w * 0.10, ground - h * 0.52), (x0 + w * 0.30, ground - h * 0.92), (x0 + w * 0.48, ground - h * 0.74), (x0 + w * 0.68, ground - h),
             (x0 + w * 0.88, ground - h * 0.48), (x1, ground)]
    top = curve(ridge, closed=False)
    heap = c.mask(lambda p: p.poly([*top, (x1, ground), (x0, ground)]))
    solid(c, heap, scale(colour, 0.36), ink=INK, ink_width=0.5, light=0.1, shade=0.3, lip=0, foot=0)
    sag = np.sin((c.x - x0) / w * math.tau * 1.3) * 2.0
    u, v = (c.x + sag) / 4.4, (c.y + sag * 0.6) / 4.4
    mesh = np.minimum(np.abs((u + v) % 1.0 - 0.5), np.abs((u - v) % 1.0 - 0.5))
    c.put(heap * np.clip(1.6 - mesh * 14.0, 0, 1), colour)
    c.tone(heap * np.clip((c.y - (ground - h)) / h, 0, 1), -0.28)
    rod(c, top[2:-2], 1.3, colour, ink=INK, ink_width=0.35)
    for x, y in top[5:-3:7]:
        cork = c.mask(lambda p, x=x, y=y: p.ellipse(x, y - 0.6, 2.6, 1.9))
        solid(c, cork, (196, 92, 62), ink=INK, ink_width=0.4, light=0.4, shade=0.3, lip=0, foot=0)


__all__ = ["INK", "IRON", "LAMP", "OAK", "ROPE", "barrel", "coil", "crate", "gloss", "lantern", "net_heap", "mix"]
