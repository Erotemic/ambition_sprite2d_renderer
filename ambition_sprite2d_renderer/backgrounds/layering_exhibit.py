"""Draw three equal survey markers for the depth exhibit."""

import math

from ._scenery_canvas import SceneryCanvas
from .math_cards import math_clear_sky


def marker(c, x, floor, palette):
    stone, side, trim, glass = palette
    top = floor - .23
    c.poly([(x - .045, top + .05), (x, top), (x + .045, top + .05)], trim)
    c.rect(x - .042, top + .05, x + .041, floor, stone)
    c.rect(x + .019, top + .057, x + .038, floor, side)
    c.rect(x - .045, floor - .018, x + .045, floor, trim)
    c.oval(x - .005, top + .086, .023, .026, side)
    c.oval(x - .005, top + .086, .018, .020, glass)
    for angle in range(12):
        a = math.tau * angle / 12
        c.oval(x - .005 + .014 * math.cos(a), top + .086 + .016 * math.sin(a), .0014, .002, trim)
    c.line([(x - .005, top + .075), (x - .005, top + .086),
            (x + .003, top + .092)], trim, .0022)
    for y in (top + .13, top + .167, top + .205):
        c.rect(x - .017, y, x + .006, y + .021, side)


def distant_tower(art):
    c = SceneryCanvas(art)
    for a, b, top in ((.01, .16, .54), (.16, .25, .48), (.25, .39, .55), (.37, .57, .58),
                      (.55, .71, .52), (.70, .84, .56), (.83, .99, .50)):
        c.rect(a, top, b, .79, (129, 153, 167))
        steps = round((b - a) * 44)
        for row in range(3):
            for j in range(steps):
                x = a + .009 + (b - a - .018) * j / max(steps, 1)
                y = top + .024 + row * .055
                c.rect(x, y, x + .007, y + .015, (166, 177, 173))
    marker(c, .285, .68, ((149, 163, 170), (102, 127, 151), (220, 210, 177), (70, 111, 129)))
    return art.over(math_clear_sky(art), c.layer())


def garden_tower(art):
    c = SceneryCanvas(art)
    for x in (.06, .12, .29, .72, .82, .9, .97):
        base = .84
        height = .16 + .06 * math.cos(x * 21)
        c.line([(x, base), (x + .011, base - height)], (70, 70, 68), .012)
        for j in range(5):
            c.oval(x + .014 * math.cos(j * 2.1), base - height + .012 * j,
                   .039 - j * .003, .027, (53 + j * 7, 99 + j * 6, 98 + j * 5))
    marker(c, .51, .70, ((186, 164, 133), (113, 110, 105), (223, 205, 153), (65, 102, 103)))
    return c.layer()


def foreground_tower(art):
    c = SceneryCanvas(art)
    marker(c, .69, .82, ((137, 100, 76), (83, 61, 54), (224, 181, 108), (48, 77, 77)))
    for side in (0., 1.):
        sign = 1. if side == 0. else -1.
        stem = [(side, .94), (side + sign * .018, .79), (side + sign * .064, .61)]
        c.line(stem, (43, 62, 58), .012)
        for i in range(7):
            y = .65 + .035 * i
            x = side + sign * (.055 - .006 * i)
            c.oval(x + sign * .022, y, .03, .012, (40, 69, 62))
            c.oval(x - sign * .016, y + .01, .024, .012, (32, 55, 55))
    return c.layer()
