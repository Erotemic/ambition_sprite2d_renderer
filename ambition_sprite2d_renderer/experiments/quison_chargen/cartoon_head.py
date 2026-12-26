"""Quison's own drawn head: a big laughing face held high, a broad red nose,
heavy brows, a thin curled moustache, a pointed beard with a white lock, and
dark hair with a white streak, pulled up into a tail of spikes by a gold tie.

Coordinates: the middle of the head is 0, x is forward (to the right of the
picture), y is down. A left view is the mirror of its right twin.
"""
from __future__ import annotations

import math

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...core.curves import catmull_rom

SKIN, SKIN_SHADE, SKIN_DEEP = (235, 168, 115, 255), (206, 128, 88, 255), (150, 78, 62, 255)
BLUSH, NOSE = (236, 128, 96, 255), (226, 122, 88, 255)
HAIR, HAIR_LIGHT = (66, 38, 42, 255), (112, 66, 62, 255)
WHITE_HAIR, WHITE_SHADE = (252, 238, 216, 255), (214, 178, 158, 255)
GOLD, GOLD_DARK = (247, 189, 58, 255), (201, 130, 34, 255)
MOUTH, TONGUE, TEETH = (104, 30, 44, 255), (226, 112, 104, 255), (255, 252, 242, 255)
INK, WHITE = (34, 22, 48, 255), (255, 255, 255, 255)
#: How much larger than the generator's his head is.
SIZE = 1.32
#: The place on the head that the tail of hair swings from, by view.
TIE = {"front": (-1.0, -11.4), "front_3q": (-6.6, -9.6), "side": (-8.2, -8.6), "back_3q": (-4.6, -9.4), "back": (0.6, -10.0)}


def curve(points, closed=False, n=5):
    """A soft line through the points."""
    pts, out, m = list(points), [], len(points)
    for i in range(m if closed else m - 1):
        get = (lambda j: pts[j % m]) if closed else (lambda j: pts[max(0, min(m - 1, j))])
        a, b, c, d = (get(i + j) for j in (-1, 0, 1, 2))
        out += [tuple(catmull_rom(a[q], b[q], c[q], d[q], t / n) for q in (0, 1)) for t in range(n)]
    return out if closed else out + [pts[-1]]


def lock(root, middle, tip, width):
    """A lock of hair: broad at its root, bent at its middle, sharp at its tip."""
    dx, dy = tip[0] - root[0], tip[1] - root[1]
    n = math.hypot(dx, dy) or 1.
    nx, ny = -dy / n * width, dx / n * width
    one = curve([(root[0] + nx * .7, root[1] + ny * .7), (middle[0] + nx, middle[1] + ny), tip])
    two = curve([tip, (middle[0] - nx, middle[1] - ny), (root[0] - nx * .7, root[1] - ny * .7)])
    return one + two[1:]


# ---- the hair ---------------------------------------------------------------------

#: The spikes of the tail from its tie: (middle, tip, half width), back to front.
TAIL = {
    "side": (((-2.6, 6.0), (-1.6, 14.4), 2.2), ((-6.6, 4.6), (-7.6, 14.2), 2.7), ((-9.4, 1.0), (-14.6, 9.4), 2.9), ((-9.2, -3.2), (-17.8, 2.2), 2.9),
             ((-7.0, -6.6), (-16.6, -6.0), 2.8), ((-3.4, -7.4), (-10.6, -12.0), 2.5), ((.4, -5.6), (-2.6, -12.4), 2.0), ((2.4, -3.2), (4.4, -8.2), 1.4)),
    "back": (((6.8, 3.0), (10.4, 11.2), 2.6), ((-6.0, 3.6), (-8.4, 11.6), 2.6), ((8.4, -1.6), (15.6, 2.8), 2.8), ((-7.8, -1.2), (-14.4, 3.0), 2.7),
             ((6.4, -5.8), (14.2, -7.4), 2.6), ((-5.8, -5.6), (-12.4, -8.0), 2.5), ((1.4, -6.8), (4.6, -12.6), 2.4), ((-2.0, -6.0), (-3.6, -11.4), 1.9), ((2.8, 5.0), (3.8, 13.6), 2.7), ((-1.8, 5.2), (-2.6, 12.4), 2.4)),
    "front": (((-8.4, .2), (-14.2, 7.0), 2.6), ((7.0, .2), (12.6, 5.6), 2.4), ((-8.0, -4.0), (-16.2, -2.4), 2.8), ((6.6, -4.2), (13.8, -3.8), 2.5),
              ((-4.8, -6.8), (-11.0, -10.8), 2.6), ((3.4, -6.4), (8.4, -11.0), 2.3), ((-.6, -6.4), (-2.0, -12.6), 2.2)),
}
TAIL["front_3q"], TAIL["back_3q"] = TAIL["side"], TAIL["side"][:3] + TAIL["back"][2:3] + TAIL["side"][3:]


def tail(k, view):
    """The spikes, each with its ink and a light along it, and the gold tie."""
    x, y = TIE[view]
    out = []
    for (mx, my), (tx, ty), wide in TAIL[view]:
        spike = lock((x, y), (x + mx, y + my), (x + tx, y + ty), wide)

        def shine(d, mx=mx, my=my, tx=tx, ty=ty):
            k.stroke(d, curve([(x + mx * .5, y + my * .5 - .5), (x + mx * .95, y + my * .95 - .6), (x + (mx + tx) * .5, y + (my + ty) * .5 - .3)]), HAIR_LIGHT, .7)
        out.append(k.solid(("spike",), lambda d, s=spike: k.poly(d, s, WHITE), HAIR, shine, outline=1.15, rim=0., shade=0.))
    if not view.startswith("back") or view == "back_3q":
        lean = {"front": 0., "front_3q": -.7, "side": -.75, "back_3q": -.6}[view]
        band = [(x + math.cos(t) * 2.7 * (math.cos(lean)) - math.sin(t) * 1.5 * math.sin(lean) + .5, y + math.cos(t) * 2.7 * math.sin(lean) * -1. + math.sin(t) * 1.5 * math.cos(lean) + .6)
                for t in (math.tau * i / 18 for i in range(18))]
    else:
        band = [(x + 2.6 * math.cos(t), y + 1.8 * math.sin(t)) for t in (math.tau * i / 18 for i in range(18))]
    out.append(k.solid(("tie",), lambda d: k.poly(d, band, WHITE), GOLD, lambda d: k.stroke(d, [(x - 1.4, y + 1.1), (x + 1.8, y + 1.3)], GOLD_DARK, .8), outline=1.1, rim=0., shade=0.))
    return "".join(out)


def streaks(k, d, locks):
    """White locks combed back, each with its own ink."""
    for root, middle, tip, wide in locks:
        k.poly(d, lock(root, middle, tip, wide + .55), INK)
        k.poly(d, lock(root, middle, tip, wide), WHITE_HAIR)
        k.stroke(d, curve([((root[0] + middle[0]) / 2, (root[1] + middle[1]) / 2 + .5), (middle[0], middle[1] + .5), ((middle[0] + tip[0]) / 2, (middle[1] + tip[1]) / 2 + .3)]), WHITE_SHADE, .6)


def ear(k, d, x, y, s=1.):
    k.oval(d, (x, y), 2.5 * s, 3.3, INK)
    k.oval(d, (x + .1, y), 1.9 * s, 2.7, SKIN)
    k.stroke(d, curve([(x + .8 * s, y - 1.3), (x - .7 * s, y - .8), (x - .2 * s, y + .4), (x - .6 * s, y + 1.4)]), SKIN_DEEP, .6)


# ---- the head, by view ----------------------------------------------------------------


def oblique_head(k):
    """Three quarters: he looks up and to the right."""
    skull = curve([(-7.8, -3.), (-6.8, -8.2), (-2.6, -11.2), (2.8, -11.2), (7.0, -8.4), (8.5, -4.4), (8.7, -1.4), (9.0, 3.), (8.8, 7.0), (6.6, 10.2), (2.6, 10.6), (-1.4, 8.8), (-4.6, 5.8), (-7.4, 1.6)], True)
    nose = curve([(5.4, -2.2), (7.8, -.6), (10.1, 1.3), (9.9, 3.1), (8.0, 3.8), (5.6, 3.2)], True)
    beard = curve([(1.0, 8.4), (3.8, 9.2), (6.8, 8.4), (9.0, 9.0), (10.0, 11.4), (10.8, 15.0), (7.4, 14.0), (4.4, 12.8), (2.2, 11.0)], True)
    nape = [lock((-6., 2.), (-8.4, 5.4), (-11.4, 6.2), 1.9), lock((-5., 4.), (-6.6, 7.6), (-9.4, 9.8), 1.8), lock((-4., 5.), (-4.4, 8.6), (-5.6, 11.2), 1.6)]

    def shape(d):
        for p in (skull, nose, beard, *nape):
            k.poly(d, p, WHITE)

    def detail(d):
        # The shade of the jaw, the blush and the red nose.
        k.poly(d, curve([(-5., 4.4), (-1., 7.2), (3., 8.8), (8., 8.6), (6., 12.), (-2., 11.), (-7., 7.)], True), SKIN_SHADE)
        k.oval(d, (1.5, 2.5), 2.5, 1.5, BLUSH)
        k.oval(d, (8.1, 1.9), 2.1, 1.75, NOSE)
        k.oval(d, (8.7, 1.1), .55, .45, (255, 208, 170, 255))
        k.stroke(d, curve([(5.5, -1.4), (5.9, .5), (5.5, 2.2), (6.2, 3.5), (7.8, 3.7), (9.2, 3.3)]), SKIN_DEEP, .75)
        # The dark hair: the crown, the side whisker and the nape.
        k.poly(d, [(-30, -30), (30, -30), (30, -8.6), (7.6, -8.0), (5.4, -8.9), (2.4, -8.6), (-.6, -6.6), (-2.2, -4.), (-1.8, -1.4), (-.9, 1.2), (-.6, 4.2), (.6, 6.6), (-.9, 6.4), (-2.6, 4.4), (-3.2, 1.6), (-4.4, 1.4), (-5.8, 4.), (-30, 14.)], HAIR)
        for p in nape:
            k.poly(d, p, HAIR)
        # The beard, joined to the whisker by a dark line on the jaw.
        k.poly(d, curve([(-1.2, 5.6), (.8, 7.4), (3.6, 8.9), (3.4, 11.4), (.6, 9.4), (-1.6, 7.0)], True), HAIR)
        k.poly(d, beard, HAIR)
        k.poly(d, curve([(5.6, 8.9), (7.2, 9.0), (8.8, 11.8), (8.6, 13.4), (6.8, 11.8)], True), WHITE_HAIR)
        k.stroke(d, curve([(4.2, 10.2), (6.0, 12.0), (8.2, 13.4)]), HAIR_LIGHT, .6)
        streaks(k, d, (((6.4, -8.8), (.6, -11.4), (-6.6, -9.4), 1.9), ((4.2, -8.0), (-1.4, -8.8), (-6.8, -7.4), 1.7), ((1.4, -6.8), (-3.4, -5.0), (-8.6, -.4), 2.2)))
        ear(k, d, -4.2, .8)
    head = k.solid(("head",), shape, SKIN, detail, outline=1.35, rim=0., shade=0.)
    return head, ((2.2, -1.9), (7.7, -2.1)), (5.2, 5.6), (.92, .56)


def side_head(k):
    skull = curve([(-8.4, -2.), (-7.8, -7.4), (-4., -11.), (1.4, -11.4), (6.2, -9.2), (8.4, -5.8), (8.8, -2.6), (8.6, 0.), (9.0, 3.4), (8.6, 7.2), (6.8, 10.), (2.8, 10.2), (-1.2, 8.2), (-4.4, 5.4), (-7.6, 2.)], True)
    nose = curve([(7.6, -3.), (10.2, -1.), (12.8, .8), (12.8, 2.7), (10.6, 3.6), (7.6, 3.)], True)
    beard = curve([(1.8, 8.0), (4.6, 8.8), (7.2, 7.8), (9.2, 8.2), (10.4, 10.6), (11.8, 14.2), (8.4, 13.6), (5.2, 12.4), (2.8, 10.6)], True)
    nape = [lock((-6.6, 1.), (-9.2, 4.), (-12., 4.6), 1.9), lock((-6., 3.), (-7.8, 6.4), (-10.6, 8.6), 1.8), lock((-5., 4.6), (-5.6, 8.), (-7., 10.6), 1.6)]

    def shape(d):
        for p in (skull, nose, beard, *nape):
            k.poly(d, p, WHITE)

    def detail(d):
        k.poly(d, curve([(-5., 4.), (-1., 7.), (3., 8.4), (8., 8.), (6., 12.), (-2., 11.), (-7., 7.)], True), SKIN_SHADE)
        k.oval(d, (5.4, 2.6), 2.5, 1.6, BLUSH)
        k.oval(d, (11.4, 1.5), 1.9, 1.7, NOSE)
        k.oval(d, (11.9, .7), .55, .45, (255, 208, 170, 255))
        k.stroke(d, curve([(9.0, 1.4), (8.8, 2.8), (10.2, 3.3)]), SKIN_DEEP, .75)
        k.poly(d, [(-30, -30), (30, -30), (30, -9.4), (6.4, -8.6), (3.4, -8.6), (.8, -6.4), (-.4, -3.8), (.2, -1.2), (.8, 1.4), (.8, 4.2), (1.8, 6.4), (.4, 6.2), (-1.4, 4.2), (-2., 1.6), (-3.8, 1.6), (-6., 4.), (-30, 14.)], HAIR)
        for p in nape:
            k.poly(d, p, HAIR)
        k.poly(d, curve([(0., 5.4), (2., 7.2), (4.6, 8.6), (4.4, 11.), (1.4, 9.2), (-.6, 6.8)], True), HAIR)
        k.poly(d, beard, HAIR)
        k.poly(d, curve([(6.4, 8.2), (7.8, 8.4), (9.8, 11.2), (9.8, 12.8), (7.8, 11.2)], True), WHITE_HAIR)
        k.stroke(d, curve([(5., 9.8), (6.8, 11.6), (9.2, 13.)]), HAIR_LIGHT, .6)
        streaks(k, d, (((6., -9.2), (0., -11.4), (-7.8, -8.6), 1.9), ((4., -8.0), (-2.2, -8.4), (-8.2, -6.6), 1.7), ((1.8, -6.4), (-3.4, -4.6), (-9.4, -.2), 2.2)))
        ear(k, d, -3.0, .8)
    head = k.solid(("head",), shape, SKIN, detail, outline=1.35, rim=0., shade=0.)
    return head, ((6.2, -2.0),), (7.4, 5.4), (.86,)


def front_head(k):
    skull = curve([(-8.3, -3.), (-7., -8.4), (-3., -11.2), (3., -11.2), (7., -8.4), (8.3, -3.), (8.3, 2.6), (7.5, 6.8), (4.4, 10.2), (-4.4, 10.2), (-7.5, 6.8), (-8.3, 2.6)], True)
    beard = curve([(-4.2, 9.0), (-1.6, 8.6), (1.6, 8.6), (4.2, 9.0), (3.6, 12.), (.6, 15.4), (-3., 12.2)], True)
    sides = [lock((s * 6.4, 3.), (s * 9., 5.4), (s * 11.4, 6.4), 1.7) for s in (-1., 1.)] + [lock((s * 6., 4.), (s * 8., 7.6), (s * 9.6, 9.8), 1.6) for s in (-1., 1.)]

    def shape(d):
        for p in (skull, beard, *sides):
            k.poly(d, p, WHITE)
        for s in (-1., 1.):
            k.oval(d, (s * 8.7, 1.), 2.0, 3.0, WHITE)

    def detail(d):
        k.poly(d, curve([(-7., 6.), (-3., 8.6), (3., 8.6), (7., 6.), (5., 12.), (-5., 12.)], True), SKIN_SHADE)
        for s in (-1., 1.):
            k.oval(d, (s * 4.6, 2.7), 2.4, 1.5, BLUSH)
            k.stroke(d, curve([(s * 9.2, -.4), (s * 8.6, .8), (s * 9.2, 2.2)]), SKIN_DEEP, .6)
            k.poly(d, [(s * 30, -30), (0, -30), (0, -9.), (s * 3., -8.6), (s * 5.8, -6.2), (s * 6.8, -3.4), (s * 6.2, -.6), (s * 6.6, 3.6), (s * 5.4, 6.8), (s * 7.6, 5.8), (s * 8.4, 3.6), (s * 7.6, -.8), (s * 9.4, -3.), (s * 30, -4.)], HAIR)
            k.poly(d, curve([(s * 6.8, 4.6), (s * 5.4, 7.4), (s * 3.2, 9.0), (s * 3.2, 11.), (s * 6.2, 9.0), (s * 7.8, 6.2)], True), HAIR)
        for p in sides:
            k.poly(d, p, HAIR)
        k.oval(d, (0., 1.9), 2.3, 1.8, NOSE)
        k.oval(d, (.5, 1.1), .6, .45, (255, 208, 170, 255))
        k.stroke(d, curve([(-2.2, 2.2), (-1.4, 3.5), (0., 3.8), (1.4, 3.5), (2.2, 2.2)]), SKIN_DEEP, .75)
        k.poly(d, beard, HAIR)
        k.poly(d, curve([(-1.2, 8.8), (1.5, 8.8), (1.8, 11.4), (.5, 14.0), (-.8, 11.2)], True), WHITE_HAIR)
        streaks(k, d, (((6.0, -5.6), (5.6, -9.6), (1.4, -13.4), 1.5), ((-7.2, -1.0), (-7.6, -7.4), (-2.6, -13.2), 1.9), ((2.8, -8.0), (2.4, -10.6), (.2, -13.8), 1.7), ((-3.4, -7.4), (-3.8, -10.6), (-1.6, -13.8), 2.0), ((-.2, -8.4), (-.4, -11.), (-.4, -14.), 1.7)))
    head = k.solid(("head",), shape, SKIN, detail, outline=1.35, rim=0., shade=0.)
    return head, ((-3.7, -1.9), (3.7, -1.9)), (0., 5.6), (.86, .86)


def rear_head(k, view):
    back = view == "back"
    x = 0. if back else 1.2
    skull = curve([(x - 8.3, -3.), (x - 7., -8.4), (x - 3., -11.2), (x + 3., -11.2), (x + 7., -8.4), (x + 8.3, -3.), (x + 7.8, 2.6), (x + 5.4, 7.4), (x, 8.8), (x - 5.4, 7.4), (x - 7.8, 2.6)], True)
    nape = [lock((x + a, 3.), (x + a * 1.2, 6.8), (x + a * 1.5 + b, 10.6), 1.9) for a, b in ((-5., -1.), (-1.8, -.6), (1.8, .6), (5., 1.))]

    def shape(d):
        for p in (skull, *nape):
            k.poly(d, p, WHITE)
        for s in ((-1., 1.) if back else ()):
            k.oval(d, (s * 8.7, 1.), 2.0, 3.0, WHITE)
        if not back:
            k.poly(d, curve([(7.4, 3.), (9.2, 4.4), (9.2, 7.4), (6.4, 9.4), (3., 8.)], True), WHITE)

    def detail(d):
        hair = [(x - 7.9, -30.), (x + (7.9 if back else 7.2), -30.), (x + (7.7 if back else 7.4), .4), (x + 6.4, 4.6), (x, 30.), (x - 6.4, 30.), (x - 7.7, .4)]
        k.poly(d, hair, HAIR)
        for p in nape:
            k.poly(d, p, HAIR)
        if not back:
            k.poly(d, [(6.8, -4.), (9.8, -4.), (9.8, 5.), (7.6, 5.4), (6.6, 2.)], SKIN)
            k.poly(d, curve([(6.8, 5.), (9.6, 5.), (9., 9.6), (5., 9.6)], True), HAIR)
            ear(k, d, 5.4, .9, .9)
        tx, ty = TIE[view]
        for a in (-6.4, -3.4, 0., 3.4, 6.4):
            k.stroke(d, curve([(x + a, 4.8), (x + a * 1.02, -1.), (tx + a * .3, ty + 2.4)]), HAIR_LIGHT, .55)
        streaks(k, d, (((x - 7.6, -3.6), (x - 6., -7.4), (tx - 1., ty + .6), 1.3), ((x + 7.6, -4.4), (x + 6., -8.), (tx + 1., ty + .4), 1.4)))
    return k.solid(("rear",), shape, SKIN, detail, outline=1.35, rim=0., shade=0.)


# ---- the face that moves ----------------------------------------------------------------


def eyes(k, at, scale, mode, dx=0.):
    def paint(d):
        for i, ((x, y), s) in enumerate(zip(at, scale)):
            w = 2.5 * s
            if mode in ("laugh", "closed"):
                bend = -1.5 if mode == "laugh" else .9
                k.stroke(d, curve([(x - w, y + .5), (x, y + .5 + bend), (x + w, y + .5)]), INK, 1.15)
                if mode == "laugh":
                    k.stroke(d, curve([(x - w * .8, y + 1.8), (x, y + 1.2), (x + w * .8, y + 1.8)]), SKIN_DEEP, .5)
                continue
            tall = 2.7 if mode == "wide" else 2.15
            k.oval(d, (x, y), w + .35, tall + .35, INK)
            k.oval(d, (x, y + .1), w, tall, WHITE)
            px = x + .5 * s + dx
            py = y + (-.6 if mode == "up" else .7 if mode == "down" else .1)
            r = 1.0 if mode == "wide" else 1.2
            k.oval(d, (px, py), r * (.6 + .4 * s), r, HAIR)
            k.oval(d, (px + .4, py - .45), .38, .38, WHITE)
            if mode != "wide":
                # A flat upper lid: he looks sure of himself, and awake.
                k.poly(d, [(x - w - .6, y - 3.), (x + w + .6, y - 3.), (x + w + .5, y - 1.45), (x - w - .5, y - 1.45)], SKIN)
                k.stroke(d, [(x - w, y - 1.0), (x, y - 1.55), (x + w, y - 1.0)], INK, .95)
    return k.piece(("eyes",), paint)


def brows(k, at, scale, view, mood):
    """Thick brows like strokes of a brush. -1 set, 0 proud, 1 raised, 2 sad."""
    rise = {-1: .7, 0: 0., 1: -1.4, 2: -.6}[mood]
    slant = {-1: 1.5, 0: .9, 1: .1, 2: -1.4}[mood]

    def paint(d):
        for i, ((x, y), s) in enumerate(zip(at, scale)):
            # From the nose out to the temple.
            out = -1. if i == 0 else 1.
            y0 = y - 3.7 + rise
            p = lambda t, h: (x - out * 2.2 * s + out * t * 5.6 * s, y0 + h)
            k.poly(d, curve([p(0., slant - .7), p(.35, slant * .2 - 1.3), p(.75, -1.5), p(1., -.3), p(.72, .0), p(.4, slant * .3 + .7), p(.04, slant + 1.1)], True), HAIR)
    return k.piece(("brows",), paint)


def mouth(k, at, view, mode):
    """A grin, a laugh or a word; the moustache lies on its upper edge."""
    x, y = at
    left, right = {"front": (4.3, 4.3), "front_3q": (4.7, 3.3), "side": (4.4, 1.4)}[view]

    def bowl(depth, lift, w=1.):
        top = curve([(x - left * w, y - lift), (x - left * .4 * w, y + .3), (x + right * .4 * w, y + .3), (x + right * w, y - lift)])
        low = curve([(x + right * w, y - lift), (x + right * .62 * w, y + depth * .78), (x, y + depth), (x - left * .62 * w, y + depth * .72), (x - left * w, y - lift)])
        return top, low

    def paint(d):
        if mode in ("grin", "big", "laugh", "open", "grit"):
            depth, lift, w = {"grin": (2.3, 1.2, 1.), "grit": (2.1, .1, .92), "open": (3.0, .7, .86), "big": (4.2, .9, .95), "laugh": (4.3, 1.5, 1.05)}[mode]
            top, low = bowl(depth, lift, w)
            k.poly(d, top + low[1:], MOUTH, INK, .9)
            if mode in ("grin", "grit"):
                inner, below = bowl(depth - .45, lift - .15, w * .93)
                k.poly(d, inner + below[1:], TEETH)
                if mode == "grit":
                    k.line(d, [(x - left * .8, y + .9), (x + right * .8, y + .9)], WHITE_SHADE, .4)
                else:
                    k.stroke(d, curve([(x - left * .72, y + .7), (x, y + 1.5), (x + right * .7, y + .7)]), WHITE_SHADE, .4)
            else:
                inner, _ = bowl(1.2, lift - .2, w * .9)
                k.poly(d, inner + [(px, py + 1.0 + .2 * depth) for px, py in reversed(inner[2:-2])], TEETH)
                k.oval(d, (x + (right - left) * .16, y + depth * .80), left * .42 * w, depth * .22, TONGUE)
            k.stroke(d, curve([(x - left * w - .5, y - lift - .8), (x - left * w - .3, y - lift + .2), (x - left * w + .3, y - lift + .6)]), SKIN_DEEP, .6)
        elif mode == "o":
            k.oval(d, (x + (right - left) * .2, y + 1.5), 1.7, 2.0, MOUTH, INK, .7)
        else:
            up = {"smile": .9, "flat": .1, "frown": -1.1}[mode]
            k.stroke(d, curve([(x - left * .8, y + .6 - up), (x, y + .8 + .3 * up), (x + right * .85, y + .6 - up)]), INK, 1.0)
            k.stroke(d, [(x - 1.0, y + 2.3), (x + .9, y + 2.3)], SKIN_DEEP, .55)
    return k.piece(("mouth",), paint)


def moustache(k, at, view):
    x, y = at[0], at[1] - .5
    arms = {"front": ((-1., 1.), (1., 1.)), "front_3q": ((-1., 1.08), (1., .72)), "side": ((-1., 1.05),)}[view]
    x += {"front": 0., "front_3q": 1.2, "side": 2.0}[view]

    def paint(d):
        for s, long in arms:
            p = lambda a, b: (x + s * a * long, y + b)
            k.poly(d, curve([p(0., -.9), p(2., -.8), p(4.2, .2), p(5.6, -.9), p(5.5, -2.3), p(6.5, -.8), p(5.4, .9), p(3.4, 1.3), p(1.4, .7), p(0., .6)], True), HAIR)
    return k.piece(("moustache",), paint)


def _eye_mode(name, e):
    if name == "happy":
        return "laugh"
    return "wide" if e.lid < -.3 else "closed" if name in ("pained",) else "up" if e.gaze[1] > .4 else "down" if e.gaze[1] < -.4 else "open"


def _brow_mood(name, e):
    return 2 if name in ("sad", "afraid", "pained") else 1 if e.brow_raise > .5 or name in ("happy", "look_up") else -1 if e.brow_inner < -.4 else 0


#: The mouth of a face at rest. In plain talk he grins between the words.
REST = {"neutral": "grin", "happy": "laugh", "smug": "smile", "angry": "grit", "determined": "smile", "pained": "grit", "sad": "frown", "afraid": "frown", "surprised": "o"}


def _mouth_mode(name, vis):
    if vis == "rest":
        return REST[name]
    glad = name in ("neutral", "happy", "smug")
    return {"a": "laugh" if glad else "big", "e": "grin" if glad else "grit", "o": "o", "m": "smile" if glad else "flat"}[vis]


def head_parts(ctx, parts, joints):
    """The head of one view, in place of the generator's."""
    view = ctx.view.key
    k = VectorKit(f"quison-{view}{'-m' if ctx.view.mirrored else ''}-head")
    cm = ctx.fig.hh / 25.4 * SIZE
    ox, oy = {"front": 0., "back": 0., "front_3q": 1.4, "side": 1.8, "back_3q": -.2}[view], -10.2
    neck = joints["neck"]
    x, y = ctx.cv.xy(neck)
    scale = cm * ctx.cv.unit
    # A mirrored figure is drawn as a right view and flipped: his streak and
    # his tail are near enough the same on both sides to go with it.
    tf = f"translate({x:.6f} {y:.6f}) scale({scale:.8f}) translate({ox} {oy})"
    out = [p for p in parts if p.bone != "head" or p.name == "neck_upper"]

    def add(name, z, xml, channel=None, default=None, bone="head", **kw):
        if xml:
            out.append(Part(name, bone, z, [SvgFragment(xml, tf)], name.replace("_", " "), channel, default, **kw))
    tx, ty = TIE[view]
    root = (neck[0] + (tx + ox) * cm, neck[1] + (ty + oy) * cm)
    add("hair_tail", 52. if view.startswith("back") else 49., tail(k, view), bone="ponytail", attachment=("head", root))
    if view.startswith("back"):
        add("head", 50., rear_head(k, view))
        return out
    head, at, lips, scales = {"front": front_head, "front_3q": oblique_head, "side": side_head}[view](k)
    add("head", 50., head)
    expressions = face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name, e in expressions.items():
        en, bn, shown = face.eyes_part(name), face.brows_part(name), int(name == "neutral")
        add(en, 54.2, eyes(k, at, scales, _eye_mode(name, e), .7 * e.gaze[0] * (0. if view == "side" else 1.)), en + "_vis", shown)
        add(bn, 55.2, brows(k, at, scales, view, _brow_mood(name, e)), bn + "_vis", shown)
    for name in face.TALKING:
        for vis in face.VISEMES:
            mn = face.mouth_part(name, vis)
            add(mn, 54.6, mouth(k, lips, view, _mouth_mode(name, vis)), mn + "_vis", int((name, vis) == ("neutral", "rest")))
    add("moustache", 54.8, moustache(k, lips, view))

    def lids(d):
        for (ex, ey), s in zip(at, scales):
            k.oval(d, (ex, ey), 3.1 * s, 2.5, SKIN)
    add("face_blink", 55., k.piece(("lids",), lids) + eyes(k, at, scales, "closed"), "face_blink_vis", 0)
    return out
