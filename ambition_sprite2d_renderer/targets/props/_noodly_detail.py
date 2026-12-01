"""Repeated stone and bronze motifs for the Noodly Temple fixtures."""
from __future__ import annotations

import math
from ._town_kit import box, mix


def arch_courses(c, x0, y0, x1, bottom, inset, stone, mortar, gold):
    """Dress a half-round arch without extending its silhouette.

    The inner and outer circles are concentric. Joints stop at the jambs;
    neither the opening nor the existing threshold is filled.
    """
    r = (x1 - x0) / 2
    x, y = (x0 + x1) / 2, y0 + r
    outer = c.mask(box(x0, y0, x1, bottom)) * c.mask(lambda p: p.arch(x0, y0, x1, bottom))
    inner = c.mask(lambda p: p.arch(x0 + inset, y0 + inset, x1 - inset, bottom))
    band = outer * (1 - inner)
    c.put(band, stone)
    c.put(band * c.mask(lambda p: p.ring(x, y, r - 1, 2)), mix(stone, gold, .45))
    def joints(p):
        for i in range(1, 12):
            a = math.pi + i * math.pi / 12
            p.line([(x + rr * math.cos(a), y + rr * math.sin(a)) for rr in (r - inset - 1, r + 1)], 1.6)
        for yy in range(int(y), int(bottom), max(14, int(inset * 1.6))):
            p.rect(x0, yy, x0 + inset + 1, yy + 1.5)
            p.rect(x1 - inset - 1, yy, x1, yy + 1.5)
    c.put(band * c.mask(joints), mortar)
    def inner_rim(p):
        p.ring(x, y, r - inset + 2, 2)
        p.rect(x0 + inset - 3, y, x0 + inset - 1, bottom)
        p.rect(x1 - inset + 1, y, x1 - inset + 3, bottom)
    c.put(band * c.mask(inner_rim), gold, .7)


def lantern_body(c, x, top, width, height, dark, metal, light):
    """A caged lantern with a peaked cap, enclosed glass, and lower finial."""
    w, h = width / 2, height
    c.put(c.mask(lambda p: p.poly([(x, top), (x-w, top+h*.25), (x-w*.78, top+h*.83), (x, top+h), (x+w*.78, top+h*.83), (x+w, top+h*.25)])), dark)
    c.put(c.mask(lambda p: p.poly([(x-w*.62, top+h*.3), (x+w*.62, top+h*.3), (x+w*.48, top+h*.76), (x-w*.48, top+h*.76)])), light)
    c.put(c.mask(lambda p: (p.line([(x,top+h*.28),(x,top+h*.81)], max(1.1,width*.11)), p.line([(x-w*.93,top+h*.25),(x+w*.93,top+h*.25)], max(1.3,width*.13)), p.line([(x-w*.76,top+h*.83),(x+w*.76,top+h*.83)], max(1.3,width*.11)))), metal)


def noodle_band(c, left, right, y, amplitude, period, colour, width=2):
    """A low-relief strand used in the temple's bronze friezes."""
    points = [(x, y + amplitude * math.sin(math.tau * (x-left) / period)) for x in range(int(left), int(right)+1, 2)]
    c.put(c.mask(lambda p: p.line(points, width)), colour)
