"""Quison's clothes, and the shape they give him.

He is a barrel of a man, so the generator's trunk, sleeves, trousers and boots
do not fit him: this module draws its own on the figure's joints. A burgundy
vest over a cream shirt with rolled sleeves, a cream apron with a swirl of
udon, a sash with a gold rope and tassels, a bow at the back, trousers like
balloons, laced boots, and a towel with waves on his right shoulder.

Lengths are parts of his height (``u`` is one hundredth of it). Angles go
round the trunk from the front, his right negative; ``ctx.view.lateral`` turns
them for the mirrored figure, so the towel and the long tassels stay on his
right side when he faces left.
"""
from __future__ import annotations

import math

from ...chargen.drape import PANEL_BONES
from ...chargen.drawkit import FINE, INK, SIDES, Part, shaded_region, surface_line
from ...chargen.geometry import Loft, RingKey, hull, lerp, loft_region, smoothstep, wrap180
from ...chargen.svgout import light, shade
from ...chargen.wear import foot_points

CREAM, CREAM_LINE = "#f7e6c6", "#d3a488"
VEST, VEST_DEEP = "#64292f", "#3e1f2b"
SASH, CRIMSON = "#8f2342", "#b3263c"
TRIM, FLECK = "#c4512e", "#f0a63c"
GOLD, GOLD_DEEP, ORANGE = "#f7bd3a", "#c98222", "#e8692e"
PLUM, BOOT, SOLE = "#5b3a55", "#6d3c28", "#3a2024"
TOWEL, WAVE = "#f1eef8", "#7f9bd6"


def drop(old):
    """Whether his own clothes replace the generator's part."""
    if old.bone == "head" or "hand" in old.name or old.name == "neck":
        return False
    return "__" in old.name or old.name.startswith(("torso", "pelvis")) or "_leg_" in old.name or old.name.endswith("_foot")


class Cut:
    """The tailor's measures of one view."""

    def __init__(self, ctx):
        self.ctx, self.fig, self.view = ctx, ctx.fig, ctx.view
        self.u, self.L, self.out = ctx.fig.H / 100., ctx.view.lateral, []
        u, fig = self.u, ctx.fig
        self.belt = -52.5 * u
        ring = lambda y, rx, front, back, cz=0., sq=2.3: RingKey(-y * u, rx * u, front * u, back * u, 0., cz * u, sq)
        self.neck_y = -83.6 * u
        self.trunk = Loft([ring(83.8, 6.4, 5.2, 6.0, -.8, 2.0), ring(82.2, 9.2, 7.0, 7.4, -.6, 2.1), ring(80.0, 13.6, 9.6, 8.8, -.3), ring(76.0, 16.0, 12.0, 10.0),
                           ring(70.0, 17.0, 13.8, 10.8), ring(62.0, 16.6, 14.6, 10.8), ring(56.0, 15.6, 14.4, 10.4), ring(50.0, 15.4, 13.8, 10.6), ring(46.0, 15.6, 13.4, 11.0)])
        self.cloth = Loft([ring(54.0, 15.4, 13.8, 10.6), ring(48.0, 16.2, 14.2, 11.6), ring(36.0, 18.0, 15.0, 13.6), ring(17.0, 20.4, 16.4, 16.0), ring(10.0, 21.0, 16.8, 16.4)])
        self.pivot = ctx.p((0., self.belt, 0.))

    # ---- places
    def at(self, a, y, out=0., loft=None):
        """The projected point at angle ``a`` and height ``y`` (in parts of his height)."""
        return self.ctx.p((loft or self.trunk).point(a * self.L, -y * self.u, out * self.u))

    def p3(self, a, y, dx=0., dy=0., dz=0., loft=None):
        """A point set off from the surface: ``dx`` to his left, ``dy`` down, ``dz`` forward."""
        x, h, z = (loft or self.trunk).point(a * self.L, -y * self.u)
        return self.ctx.p((x + dx * self.L * self.u, h + dy * self.u, z + dz * self.u))

    def sees(self, a, least=.12):
        return self.view.facing(a * self.L) > least

    def surface(self, y1, y0, margin=None, loft=None, out=0., step=.35):
        """The seen part of a surface from height ``y1`` down to ``y0``; ``margin(a, y)`` in degrees."""
        shell = (loft or self.trunk).shell(out * self.u) if out else (loft or self.trunk)
        m = None if margin is None else lambda a, y: margin(wrap180(a) * self.L, -y / self.u) * .2
        return loft_region(self.view, shell, -y1 * self.u, -y0 * self.u, m, step=step * self.u)

    def lines(self, pt, points, colour, width=FINE, loft=None, out=.1):
        dense = [(lerp(a, b, i / 6), lerp(y, z, i / 6)) for (a, y), (b, z) in zip(points, points[1:]) for i in range(6)] + [points[-1]]
        for run in surface_line(self.ctx, loft or self.trunk, [(a * self.L, -y * self.u) for a, y in dense], out=out * self.u, thresh=.06):
            pt.line(run, colour, width)

    def add(self, name, bone, z, pt, *, hung=False, **kw):
        if pt.els:
            more = dict(attachment=("pelvis", self.pivot), depth_layer="fixed") if hung else {}
            self.out.append(Part(name, bone, z, pt.els, name.replace("_", " ").strip(), **more, **kw))

    # ---- limbs
    def rails(self, a, b, widths):
        """A soft tube on a bone: ``widths`` are (place on the bone, half width)."""
        A, B = self.ctx.p(a), self.ctx.p(b)
        dx, dy = B[0] - A[0], B[1] - A[1]
        n = math.hypot(dx, dy) or 1.
        # A bone that points at the camera keeps a direction to be wide across.
        nx, ny = (-dy / n, dx / n) if n > 1. else (1., 0.)
        side = lambda s, t, r: (lerp(A[0], B[0], t) + s * nx * r * self.u, lerp(A[1], B[1], t) + s * ny * r * self.u)
        return [side(1., t, r) for t, r in widths] + [side(-1., t, r) for t, r in reversed(widths)], side

    def shaded_tube(self, pt, a, b, widths, colour, *, dark=.24):
        poly, side = self.rails(a, b, widths)
        pt.region([poly], colour, smooth=True)
        left = 1. if side(1., .5, 1.)[0] < side(-1., .5, 1.)[0] else -1.
        inner = widths[1:-1]
        pt.flat([[side(left, t, r * .97) for t, r in inner] + [side(left, t, r * (.52 + .12 * math.sin(5. * t))) for t, r in reversed(inner)]], shade(colour, dark), smooth=True)
        return side, left


def torso(c):
    ctx = c.ctx
    pt = ctx.new()
    # The shirt is the whole trunk; the vest, the bib and the sash lie on it.
    shaded_region(ctx, pt, c.trunk, c.trunk.top, -47. * c.u, CREAM, None, lit=True)
    throat = lambda a, y: (y - 75.5) * 2.9 - abs(a - 1.)
    pt.region(c.surface(84., 75., throat, out=.02), ctx.skin, outline=FINE)
    pt.flat(c.surface(84., 76., lambda a, y: min(throat(a, y), -a - 1.), out=.03), shade(ctx.skin, .16))
    # The vest: open in front for the bib, short, with a band of flame on each side.
    bib_half = lambda y: lerp(25., 44., smoothstep(74., 57., y))
    vest = lambda a, y: min(abs(a) - max(19. + (82. - y) * .45, 0.), (y - (58.6 + 2.0 * math.cos(math.radians(a)))) * 8.)
    pt.region(c.surface(84., 55., vest, out=.25), VEST)
    pt.flat(c.surface(84., 55., lambda a, y: min(vest(a, y), 150. - abs(a), abs(a) - 104.), out=.26), shade(VEST, .20))
    if ctx.view.c < .2:
        # The yoke, and the seams that meet between his shoulder blades.
        for line in (((-150., 78.), (180., 74.4)), ((150., 78.), (180., 74.4)), ((-128., 62.), (-180., 70.)), ((128., 62.), (180., 70.))):
            (a, y), (b, z) = line
            c.lines(pt, [(a, y), (math.copysign(180., a), z)], shade(VEST, .42), FINE, out=.3)
    for s in (-1., 1.):
        for middle, wide, y1, y0 in ((58., 11., 83.4, 63.), (134., 8.5, 82.4, 63.)):
            band = lambda a, y, m=middle, w=wide: w - abs(a * s - (m - (76. - y) * .25))
            pt.region(c.surface(y1, y0, band, out=.4), TRIM, outline=FINE * 1.1)
            for i in range(5):
                y = lerp(y1 - 3., y0 + 1.6, i / 4)
                m = s * (middle - (76. - y) * .25)
                if c.sees(m, .2):
                    pt.flat([[c.at(m - 4., y + .9, .45), c.at(m + 1., y + 1.3, .45), c.at(m + 5., y - .4, .45), c.at(m, y - .2, .45)]], FLECK, smooth=True)
    # The dark crossed collar round his neck.
    collar = lambda a, y: 8.5 - abs(abs(a - 1.) - max(0., (y - 75.) * 2.9 + 4.))
    pt.region(c.surface(84., 73.6, lambda a, y: min(collar(a, y), 100. - abs(a)), out=.45), VEST_DEEP, outline=FINE * 1.2)
    # The bib and its burgundy hem.
    bib = lambda a, y: bib_half(y) - abs(a)
    pt.region(c.surface(74.6, 50., bib, out=.75), CREAM)
    pt.flat(c.surface(72., 52., lambda a, y: min(bib(a, y), -a - 14. - 6. * math.sin(y * .5)), out=.76), shade(CREAM, .15))
    pt.region(c.surface(74.8, 71.8, lambda a, y: bib_half(y) + 1. - abs(a), out=.85), SASH, outline=FINE * 1.2)
    for a, y1, y0 in ((-21., 71., 58.), (24., 71., 59.)):
        c.lines(pt, [(a, y1), (a * 1.08, (y1 + y0) / 2), (a * 1.35, y0)], CREAM_LINE, FINE, out=.8)
    # The shirt puffs out over the sash.
    puff = lambda a, y: (y - 56.2 + .7 * math.cos(math.radians(a * 5.))) * 9.
    pt.region(c.surface(60.2, 55., lambda a, y: min(puff(a, y), (59.6 + .8 * math.cos(math.radians(a * 7.)) - y) * 9.), out=1.0), CREAM, outline=FINE * 1.3)
    c.add("torso__kitchen", "torso", 33., pt)
    medals(c)
    towel(c)
    sash(c)


def medals(c):
    """The two gold clasps of the bib, each with a bowl on it."""
    pt = c.ctx.new()
    for a in (-27., 27.):
        if not c.sees(a, .10):
            continue
        squash = max(.35, c.view.facing(a * c.L))
        x, y = c.at(a, 74.2, 1.2)
        u = c.u
        spot = lambda dx, dy: (x + dx * u * squash, y + dy * u)
        disc = lambda r: [spot(r * math.cos(t), r * math.sin(t)) for t in (math.tau * i / 16 for i in range(16))]
        for dx in (-.9, .9):
            pt.region([[spot(dx * .4, 1.6), spot(dx * 2.4, 4.6), spot(dx * 1.6, 5.2), spot(dx * .9, 4.8), spot(0., 5.4)]], ORANGE, outline=FINE)
        pt.region([disc(2.7)], GOLD_DEEP, outline=FINE * 1.3, smooth=True)
        pt.flat([disc(2.15)], GOLD, smooth=True)
        pt.flat([[spot(-1.2, .1), spot(1.2, .1), spot(.6, 1.2), spot(-.6, 1.2)]], GOLD_DEEP)
        pt.line([spot(-.2, -.3), spot(.3, -.8), spot(-.1, -1.4)], GOLD_DEEP, FINE * .7)
        pt.dot(spot(-1.1, -1.1), .35 * u, light(GOLD, .7))
    c.add("torso__medals", "torso", 33.5, pt)


def towel(c):
    """A white towel over his right shoulder, its two ends with blue waves."""
    pt, u = c.ctx.new(), c.u
    # Each end hangs on the trunk, a little off it; the middle lies over the shoulder.
    for front in (False, True):
        if (c.view.c > .2) != front and abs(c.view.c) > .2:
            continue
        mid, half = (-50., 15.) if front else (-138., 13.)
        end = 60.5 if front else 63.
        hang = lambda a, y, m=mid, h=half, e=end: min(h + (80. - y) * .10 - abs(a - (m + (80. - y) * (.35 if front else -.2))), (y - e - .8 * math.sin(math.radians((a - m) * 16.))) * 8.)
        pt.region(c.surface(83.2, 58., hang, out=1.5), TOWEL)
        pt.flat(c.surface(83.2, 58., lambda a, y, m=mid: min(hang(a, y), m - 2. - a if front else a - m - 3.), out=1.52), shade(TOWEL, .14))
        for row in range(3):
            y0 = end + 2.2 + 2.9 * row
            wave = lambda a, y, b=y0, n=row: .8 * 8. - abs(y - b - 1.1 * abs(math.sin(math.radians((a - mid) * 9. + 90. * (n % 2))))) * 8.
            pt.flat(c.surface(75., 58., lambda a, y: min(hang(a, y) - 1.5, wave(a, y)), out=1.55, step=.2), WAVE)
        c.lines(pt, [(mid + (1. if front else -1.), 82.), (mid + (4. if front else -3.), 71.)], shade(TOWEL, .32), FINE, out=1.6)
    # The fold that lies on the shoulder.
    if c.view.c > -.9:
        ridge = [c.p3(-50. - 9. * i, 82.4, dy=-1.6) for i in range(-1, 10)] + [c.p3(-50. - 9. * i, 80.2, dx=-.8) for i in range(9, -2, -1)]
        pt.region([hull(ridge)], TOWEL, smooth=True)
    c.add("torso__towel", "torso", 33.7, pt)


def sash(c):
    """The sash, the gold rope round it and the knots."""
    pt = c.ctx.new()
    around = lambda a, y: 10.
    pt.region(c.surface(56.6, 48.6, around, out=1.3), SASH)
    pt.flat(c.surface(50.6, 48.7, around, out=1.35), shade(SASH, .24))
    pt.flat(c.surface(56.4, 55.4, around, out=1.35), light(SASH, .16))
    for y in (54.2, 51.4):
        c.lines(pt, [(a, y + .5 * math.sin(math.radians(a * 2.))) for a in range(-180, 181, 20)], shade(SASH, .38), FINE, out=1.4)
    # The rope is a row of twisted strands.
    sag = lambda a: 52.9 - 1.0 * math.sin(math.radians((a + 58.) * 180. / 80.)) if a < 22. else 52.9 - .9 * math.sin(math.radians((a - 22.) * 180. / 70.))
    if c.view.c > -.2:
        rope = lambda a, y: min(9. * 1.35 - abs(y - sag(a)) * 9., a + 62., 92. - a)
        pt.region(c.surface(56., 49., rope, out=2.0, step=.2), GOLD, outline=FINE * 1.3)
        for a in range(-58, 92, 7):
            c.lines(pt, [(a - 2.5, sag(a) + 1.2), (a + 2.5, sag(a) - 1.2)], GOLD_DEEP, FINE * 1.1, out=2.1)
    for a, colour, size in ((-57., GOLD, 1.), (20., ORANGE, .92)):
        if c.sees(a, .05):
            knot(c, pt, a, 53.2, colour, size)
    if c.sees(180., .02) or abs(c.view.c) < .2:
        bow(c, pt)
    c.add("torso__sash", "torso", 34., pt)


def knot(c, pt, a, y, colour, size):
    x, h = c.at(a, y, 2.6)
    s = c.u * size
    for dx, dy, rx, ry in ((-1.5, .3, 1.9, 1.7), (1.5, .3, 1.9, 1.7), (0., -.5, 2.1, 1.8)):
        pt.region([[(x + (dx + rx * math.cos(t)) * s, h + (dy + ry * math.sin(t)) * s) for t in (math.tau * i / 12 for i in range(12))]], colour, outline=FINE * 1.2, smooth=True)
    pt.line([(x - 1.5 * s, h - .9 * s), (x - .2 * s, h - 1.4 * s), (x + 1.1 * s, h - .9 * s)], light(colour, .55), FINE)


def bow(c, pt):
    """The great bow of the sash behind him."""
    q = lambda x, y, z: c.p3(180., 53., dx=x * 1.4, dy=y * 1.4 + .4, dz=-1.4 - z * 1.7)
    for s in (-1., 1.):
        pt.region([[q(.6 * s, -1., 0.), q(4.6 * s, -3.6, 1.8), q(8.4 * s, -2.6, 2.6), q(9.0 * s, 1.6, 3.2), q(7.6 * s, 4.8, 3.2), q(4.2 * s, 2.8, 2.2), q(.6 * s, 1.2, 0.)]], SASH, smooth=True)
        pt.flat([[q(3.4 * s, .4, 1.6), q(7.9 * s, .8, 3.), q(7.4 * s, 4.2, 3.2), q(4.2 * s, 2.4, 2.2)]], shade(SASH, .26), smooth=True)
        pt.line([q(1.6 * s, -.4, .8), q(4.4 * s, -1.2, 1.8), q(7. * s, -1., 2.6)], shade(SASH, .42), FINE)
    pt.region([[q(-1.9, -2., .4), q(0., -2.4, 1.6), q(1.9, -2., .4), q(2.1, 2., .4), q(0., 2.4, 1.6), q(-2.1, 2., .4)]], light(SASH, .06), smooth=True)
    pt.line([q(-.7, -1.4, 1.6), q(-.5, 1.4, 1.6)], shade(SASH, .36), FINE)


APRON_HEM = 16.5
#: Where the middle of the apron is, by view: in the three-quarter view it
#: comes a little round to the camera, so that the swirl is read whole.
APRON_AT = {"front_3q": -13.}


def swirl(c, pt, centre):
    """The mark of his kitchen: a bowl of udon seen from over it, with steam."""
    R = 7.0
    y0 = 28.6

    def spot(x, y):
        # The cloth is a cylinder here: a step along it is an angle.
        a = centre + math.degrees(x / 19.5)
        edge = 87.
        seen = max(-edge, min(edge, wrap180(a * c.L + c.view.yaw)))
        return c.at((seen - c.view.yaw) * c.L, y0 - y, .5, c.cloth)

    def noodle(t0, t1, r0, r1, thick, turn=0.):
        """A strand that winds in, thin at both ends."""
        n, rows = 34, []
        for i in range(n + 1):
            f = i / n
            t, r = math.radians(lerp(t0, t1, f) + turn), lerp(r0, r1, f ** .9)
            w = thick * math.sin(math.pi * min(1., .08 + f * .92)) ** .55 * .5
            rows.append((spot((r + w) * math.cos(t), (r + w) * math.sin(t) * .92), spot((r - w) * math.cos(t), (r - w) * math.sin(t) * .92)))
        pt.flat([[a for a, _ in rows] + [b for _, b in reversed(rows)]], CRIMSON)
    noodle(-60., 215., R, R * .86, 1.9)
    noodle(120., 330., R * .98, R * .52, 1.7, 100.)
    noodle(-30., 300., R * .66, R * .12, 1.7)
    noodle(150., 330., R * .62, R * .34, 1.2)
    for x0, y1, lean, thick in ((-1.6, -7.8, 1., 1.7), (1.9, -8.2, 1.25, 1.35)):
        rows = []
        for i in range(17):
            f = i / 16
            x, y = x0 + lean * 1.9 * math.sin(f * 5.2) + f * 2.2, y1 - f * 7.2 * lean
            w = thick * (1. - f) ** .6 * .62 + .05
            rows.append((spot(x - w, y), spot(x + w, y)))
        pt.flat([[a for a, _ in rows] + [b for _, b in reversed(rows)]], CRIMSON)
    for s in (-1., 1.):
        for x, y, r in ((8.4, 7.4, 1.15), (6.7, 9.0, .95), (9.0, 9.8, .85)):
            pt.flat([[spot(s * x + r * math.cos(t), y + r * math.sin(t)) for t in (math.tau * i / 10 for i in range(10))]], CRIMSON, smooth=True)


def tassel(c, pt, a, top, length, colour, size=1., beads=False):
    x, y = c.at(a, top, 2.4, c.cloth if top < 48. else None)
    u = c.u * size
    at = lambda dx, dy: (x + dx * u, y + dy * u)
    if beads:
        for dy in (.8, 2.7):
            pt.region([[at(1.15 * math.cos(t), dy + 1.05 * math.sin(t)) for t in (math.tau * i / 10 for i in range(10))]], colour, outline=FINE, smooth=True)
        y += 3.6 * u
    skirt = [at(-1., 0.), at(1., 0.), at(1.7, 2.2), at(2.5, length), at(1.2, length + .5), at(0., length + .2), at(-1.2, length + .5), at(-2.5, length), at(-1.7, 2.2)]
    pt.region([skirt], colour, outline=FINE * 1.5)
    pt.flat([[at(-.9, .2), at(-.2, .2), at(-.7, length), at(-2.3, length - .2), at(-1.6, 2.2)]], shade(colour, .24))
    for dx in (-.3, .9):
        pt.line([at(dx * .5, 2.4), at(dx * 1.5, length - .6)], shade(colour, .34), FINE * .9)
    pt.region([[at(-1.35, -.5), at(1.35, -.5), at(1.45, 1.3), at(-1.45, 1.3)]], light(colour, .14), outline=FINE)


def hangings(c):
    """What hangs from the sash: the apron in front; plum panels at his sides,
    the cream tails and the ends of the bow behind."""
    ctx, cloth = c.ctx, c.cloth
    front_bone, back_bone = PANEL_BONES
    rear = c.view.c < -.2
    # Behind and at the sides. The lining is seen when a leg swings out.
    pt = ctx.new()
    side = lambda a, y: 47. - abs(abs(a) - 86.)
    hem = lambda a, y: (y - 19.5 - 1.2 * math.cos(math.radians(a * 6.))) * 8.
    tails = lambda a, y: min(abs(a) - 116., 176. - max(0., 38. - y) * .75 - abs(a), (y - 16.) * 8.)
    pt.region(c.surface(54., 10., tails, cloth), CREAM)
    pt.flat(c.surface(52., 10., lambda a, y: min(tails(a, y), 141. - abs(a)), cloth, .02), shade(CREAM, .16))
    for a in (-160., -146., 146., 160.):
        c.lines(pt, [(a, 45.), (a, 19.)], CREAM_LINE, FINE, cloth)
    pt.region(c.surface(54., 10., lambda a, y: min(side(a, y), hem(a, y)), cloth, .5), PLUM)
    for s in (-1., 1.):
        pt.flat(c.surface(52., 10., lambda a, y: min(side(a, y), hem(a, y), a * s - 98.), cloth, .52), shade(PLUM, .22))
        for a in (58., 76., 108.):
            c.lines(pt, [(a * s, 47.), (a * s * 1.02, 22.)], shade(PLUM, .36), FINE, cloth, .6)
        pt.flat(c.surface(23.5, 21.2, lambda a, y: min(side(a, y) - 3., a * s), cloth, .54), TRIM)
    if c.view.c < .3:
        q = lambda x, y, z: c.p3(180., 52., dx=x, dy=y, dz=-1.8 - z)
        for x, long, colour in ((0., 24., TRIM), (-3.4, 20., SASH), (3.6, 22., SASH)):
            lean = x * .75
            tail = [q(x - 1.1, 1., 0.), q(x + 1.1, 1., 0.), q(x + lean + 2.9, long * .6, 4.), q(x + lean * 1.3 + 3., long, 5.), q(x + lean * 1.3 - 2.6, long + 1.6, 5.), q(x + lean - 2.4, long * .6, 4.)]
            pt.region([tail], colour)
            pt.flat([[tail[0], q(x - .1, 1., 0.), q(x + lean, long * .6, 4.), q(x + lean * 1.3 - .4, long + .8, 5.), tail[4], tail[5]]], shade(colour, .2))
            if colour == TRIM:
                for i in range(4):
                    y = 5. + 4.6 * i
                    pt.flat([[q(-1.4, y, 1.5), q(.6, y - 1.1, 1.5), q(1.6, y + .5, 1.5), q(-.2, y + 1.4, 1.5)]], FLECK, smooth=True)
    c.add("back__hanging", back_bone, 32.6 if rear else 32., pt, hung=True)

    pt = ctx.new()
    centre = APRON_AT.get(c.view.key, 0.)
    half = lambda y: 42. + (50. - y) * .12
    apron = lambda a, y: half(y) - abs(a - centre)
    if rear:
        pt.region(loft_region(c.view, cloth, -50. * c.u, -(APRON_HEM + 2.) * c.u, lambda a, y: (30. - abs(wrap180(a))) * .2, solid=True), shade(CREAM, .3))
        c.add("front__hanging", front_bone, 1.4, pt, hung=True)
        return
    pt.region(c.surface(54., APRON_HEM, apron, cloth, 1.4), CREAM)
    pt.flat(c.surface(52., APRON_HEM + .1, lambda a, y: min(apron(a, y), centre - 27. - 5. * math.sin(y * .22) - a), cloth, 1.42), shade(CREAM, .15))
    c.lines(pt, [(centre + a, APRON_HEM + 1.7) for a in range(-44, 45, 8)], CREAM_LINE, FINE, cloth, 1.5)
    for a in (-39., 39.):
        c.lines(pt, [(centre + a, 47.), (centre + a * 1.06, APRON_HEM + 1.7)], CREAM_LINE, FINE, cloth, 1.5)
    for a, y in ((-8., 40.), (12., 41.), (30., 38.)):
        c.lines(pt, [(centre + a, 48.), (centre + a * 1.2, y)], CREAM_LINE, FINE, cloth, 1.5)
    swirl(c, pt, centre + 2.)
    c.add("front__hanging", front_bone, 32.6, pt, hung=True)
    pt = ctx.new()
    if c.sees(-57., .05):
        tassel(c, pt, -52., 51., 12.5, GOLD, 1.1, beads=True)
        tassel(c, pt, -63., 51., 15.5, GOLD, 1.1, beads=True)
    if c.sees(20., .05):
        tassel(c, pt, 25., 51., 7.4, ORANGE)
        tassel(c, pt, 15., 51., 8.8, GOLD)
    c.add("front__tassels", front_bone, 33.9, pt, hung=True)


def sleeves(c, zmap):
    j = c.fig.joints
    for depth, side, _ in SIDES:
        S, E = j[f"{side}_shoulder"], j[f"{side}_elbow"]
        pt = c.ctx.new()
        # A full sleeve, and the two thick rolls he pushed it up into.
        s, left = c.shaded_tube(pt, S, E, [(-.20, 2.6), (-.15, 4.6), (0., 6.3), (.22, 7.6), (.48, 8.0), (.64, 7.2)], CREAM, dark=.17)
        for t, x0, x1 in ((.12, .9, .2), (.30, .95, .1), (.36, -.9, -.3)):
            pt.line([s(left, t, 7.2 * x0), s(left, t + .07, 7.8 * (x0 + x1) / 2), s(left, t + .06, 7.2 * x1)], shade(CREAM, .30), FINE)
        for t0, t1, r in ((.48, .76, 8.5), (.68, .95, 8.3)):
            h = t1 - t0
            roll = [(t0, r * .80), (t0 + h * .18, r * .97), (t0 + h * .5, r * 1.03), (t0 + h * .84, r * .97), (t1, r * .78)]
            c.shaded_tube(pt, S, E, roll, light(CREAM, .10), dark=.20)
            pt.line([s(-left, t0 + h * .45, r * .85), s(-left, t0 + h * .62, r * .3), s(-left, t0 + h * .56, -r * .1)], shade(CREAM, .26), FINE)
        c.add(f"{depth}_arm_u__sleeve", f"{depth}_arm_u", zmap[f"{depth}_arm_u"] + .2, pt)


def legs(c, zmap):
    ctx, j, u = c.ctx, c.fig.joints, c.u
    pt = ctx.new()
    pt.region(c.surface(50., 37., lambda a, y: (y - 38. - 3. * abs(math.sin(math.radians(a)))) * 8.), PLUM, ink=False)
    c.add("pelvis__seat", "pelvis", 31., pt)
    for depth, side, _ in SIDES:
        H, K, A = (j[f"{side}_{n}"] for n in ("hip", "knee", "ankle"))
        pt = ctx.new()
        c.shaded_tube(pt, H, K, [(-.10, 7.4), (.1, 8.6), (.5, 9.2), (.85, 9.0), (1.1, 7.6), (1.22, 4.)], PLUM)
        c.add(f"{depth}_leg_u__balloon", f"{depth}_leg_u", zmap[f"{depth}_leg_u"] + .1, pt)
        pt = ctx.new()
        s, left = c.shaded_tube(pt, K, A, [(-.24, 6.4), (-.05, 9.), (.22, 9.6), (.42, 8.8), (.54, 6.2)], PLUM)
        for x in (-.62, -.2, .25, .66):
            pt.line([s(1., .52, 6. * x), s(1., .40, 7.6 * x), s(1., .24, 8. * x)], shade(PLUM, .38), FINE)
        c.add(f"{depth}_leg_l__balloon", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + .4, pt)
        boots(c, zmap, depth, side, K, A)


def boots(c, zmap, depth, side, K, A):
    ctx, u = c.ctx, c.u
    pt = ctx.new()
    s, left = c.shaded_tube(pt, K, A, [(.44, 5.0), (.50, 5.5), (.75, 5.3), (1.0, 5.2), (1.2, 4.6)], BOOT)
    pt.region([[s(1., .47, 5.7), s(1., .56, 5.9), s(-1., .56, 5.9), s(-1., .47, 5.7)]], light(BOOT, .12), outline=FINE * 1.4)
    c.add(f"{depth}_leg_l__shaft", f"{depth}_leg_l", zmap[f"{depth}_leg_l"] + .2, pt)
    pt = ctx.new()
    sole, top, collar = foot_points(c.fig, side, 1.16)
    P = lambda q, up=0.: ctx.p((q[0], q[1] - up * u, q[2]))
    # A round toe: the upper swells over the front of the foot.
    toe = [(q[0], q[1] - (1.9 if 6 <= i <= 9 else .8 if i > 9 else .2) * u, q[2]) for i, q in enumerate(top)]
    upper = hull([P(q) for q in sole + toe + collar])
    pt.region([upper], BOOT, smooth=True)
    middle = (sum(x for x, _ in upper) / len(upper), sum(y for _, y in upper) / len(upper))
    pt.flat([[(lerp(middle[0], x, .62) + .9 * u, lerp(middle[1], y, .50) - .7 * u) for x, y in upper]], light(BOOT, .13), smooth=True)
    pt.region([hull([P(q) for q in sole] + [P(q, 1.7) for q in sole])], SOLE, outline=FINE * 1.3)
    k = 1. if ctx.view.c > -.2 else 0.
    if k:
        # Gold laces over the instep, and a gold line round the toe.
        rows = [toe[i:i + 2] for i in (4, 6, 8)]
        for (l0, r0), (l1, r1) in zip(rows, rows[1:]):
            mid = lambda a, b, f: tuple(lerp(x, y, f) for x, y in zip(a, b))
            for f, g in ((.12, .88), (.88, .12)):
                pt.line([P(mid(l0, r0, f), .5), P(mid(l1, r1, g), .5)], GOLD, FINE * 1.8, smooth=False)
        a, b = rows[-1]
        pt.line([P(a, -.8), P(a, .5), P(b, .5), P(b, -.8)], GOLD, FINE * 1.7)
    ring = [P(q, .2) for q in collar]
    x0, x1 = min(x for x, _ in ring), max(x for x, _ in ring)
    y = sum(y for _, y in ring) / len(ring)
    pt.line([(x0 + .3 * u, y - .4 * u), ((x0 + x1) / 2, y + 1.5 * u), (x1 - .3 * u, y - .4 * u)], GOLD, FINE * 1.8)
    c.add(f"{depth}_foot__boot", f"{depth}_leg_foot", zmap[f"{depth}_leg_foot"] + .3, pt)


def dress(ctx, parts):
    from ...chargen.draw import zmap_for

    c, zmap = Cut(ctx), zmap_for(ctx.view, True)
    legs(c, zmap)
    torso(c)
    hangings(c)
    sleeves(c, zmap)
    return [p for p in parts if not drop(p)] + c.out
