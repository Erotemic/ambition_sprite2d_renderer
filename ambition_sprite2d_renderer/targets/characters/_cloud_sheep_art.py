"""The art that the fell sheep and the cloud sheep share.

They are one animal: a sheep whose fleece is a small cumulus. So one fleece
is drawn, from round tufts, and `grow` takes it from a sheep's back (0) to a
whole cloud (1); one head, one leg and one tail go on both bodies.

The fleece is ink, a blue-grey shade and a cream light, each flat and with a
hard edge, and short ink curls where a tuft stands before its neighbours.

All sizes are frame pixels, y down. The animal faces right. The fleece's
origin is the middle of the barrel, the head's is where it joins the neck.
"""
from __future__ import annotations

import math

from ...authoring.part_scene import PartScene
from ...authoring.rig import add, rotate_point as rot
from ...core.curves import catmull_rom_path
from ._quadruped_contours import articulated
from ._rat_parts import limb_segment

INK = '#2a2430'
WOOL, WOOL_SHADE, WOOL_LINE = '#fbf8ef', '#b9c6dc', '#7f8cab'
FACE, FACE_LIGHT, FACE_FAR = '#4b4454', '#6e6577', '#383240'
MUZZLE = '#8d8294'
EAR_INNER = '#c48f97'
HOOF = '#221d28'
EYE_WHITE = '#fffdf6'
GRASS, GRASS_DARK = '#8fbf4d', '#4d7a35'
#: The width of the contour, and of the lines inside it.
CONTOUR, LINE = 2.7, 1.9

#: Each tuft as (x, y, radius) on the sheep, and on the cloud it becomes: the
#: far ones first. The cloud's last row stands on one flat base.
TUFTS = [
    ((-40, -9, 17), (-66, -2, 30)),
    ((40, -8, 17), (74, 0, 27)),
    ((-20, -20, 18), (-34, -24, 34)),
    ((24, -20, 18), (44, -22, 33)),
    ((2, -24, 19), (4, -38, 39)),
    ((-50, 6, 12), (-92, 16, 20)),
    ((50, 7, 12), (90, 16, 20)),
    ((-37, 16, 13), (-62, 16, 21)),
    ((36, 17, 13), (60, 17, 20)),
    ((-14, 19, 15), (-24, 14, 23)),
    ((13, 20, 14), (20, 16, 21)),
    ((0, 12, 10), (-2, 17, 20)),
]
#: The tufts of the under side.
LOW = range(5, len(TUFTS))
#: The ink curls: (tuft, first and last angle, how far out on its radius).
CURLS = [(4, 150, 250, .98), (2, 160, 235, .98), (3, 285, 350, .98), (9, 190, 285, .98), (10, 300, 20, .98),
         (7, 185, 260, .98), (8, 280, 350, .98)]
#: The curls in the middle of the wool, each (x, y, radius) as the tufts are.
LOCKS = [((-22, -2, 6), (-44, -21, 9)), ((22, -4, 6), (42, -8, 9)), ((2, -11, 5), (2, -24, 9))]


class SheepScene(PartScene):
    """The scene, with the pen strokes of this animal."""

    def shape(self, points, colour, edge=INK, width=CONTOUR):
        self.poly(catmull_rom_path(points, steps=8), colour, edge, width)

    def stroke(self, points, colour=INK, width=LINE):
        self.line(catmull_rom_path(points, closed=False, steps=8), colour, width)


def _arc(x, y, r, first, last):
    if last < first:
        last += 360
    return [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)))
            for a in (first + (last - first) * k / 14 for k in range(15))]


def wool(c, tufts, core=(), curls=(), locks=(), low=(), contour=CONTOUR):
    """One mass of round tufts: its contour, its shade, its light. `core` is
    ellipses (x, y, rx, ry) that fill the middle. The tufts of `low` are on
    the under side, and more of each is in the shade."""
    if c.cached:
        return
    for x, y, r in tufts:
        c.oval((x, y), r + contour / 2, r + contour / 2, INK, None)
    for x, y, r in tufts:
        c.oval((x, y), r - contour / 2, r - contour / 2, WOOL_SHADE, None)
    for x, y, rx, ry in core:
        c.oval((x, y), rx, ry, WOOL_SHADE, None)
    for x, y, rx, ry in core:
        c.oval((x, y - ry * .2), rx * .98, ry * .92, WOOL, None)
    for index, (x, y, r) in enumerate(tufts):
        k = r - contour / 2
        if index in low:
            c.oval((x - k * .1, y - k * .32), k * .8, k * .68, WOOL, None)
        else:
            c.oval((x - k * .05, y - k * .13), k * .87, k * .87, WOOL, None)
    for index, first, last, out in curls:
        x, y, r = tufts[index]
        c.line(_arc(x, y, r * out, first, last), INK, LINE)
    for x, y, r in locks:
        # A lock of wool: a short scroll.
        c.line(_arc(x, y, r, 160, 20) + _arc(x + r * .42, y + r * .2, r * .5, 20, 200), WOOL_LINE, LINE)


def fleece_tufts(grow, billow=None, spread=0.):
    """The tufts at `grow`. `billow` is a loop's time, in which each tuft
    swells and settles in its turn; `spread` blows them apart."""
    out = []
    for k, (sheep, cloud) in enumerate(TUFTS):
        x, y, r = (a + (b - a) * grow for a, b in zip(sheep, cloud))
        if billow is not None:
            wave = math.sin(math.tau * (billow + k * .38))
            r *= 1 + .05 * wave
            x += 1.6 * math.sin(math.tau * (billow + k * .27))
            if k < 5:
                y -= 1.8 * wave
        out.append((x * (1 + .13 * spread), y * (1 + .22 * spread), r * (1 - .06 * spread)))
    return out


def fleece(c, at, *, grow=0., billow=None, spread=0., gone=0., degrees=0., squash=1.):
    """The fleece; as `gone` goes to 1 its tufts drift apart and shrink."""
    with c.part('fleece', key=('fleece', grow, billow, spread, gone), at=at, degrees=degrees, scale_y=squash):
        locks = [tuple(a + (b - a) * grow for a, b in zip(*lock)) for lock in LOCKS]
        tufts = fleece_tufts(grow, billow, spread)
        if gone:
            tufts = [(x * (1 + .3 * gone), y * (1 + .5 * gone), max(4., r * (1 - .75 * gone))) for x, y, r in tufts]
            wool(c, tufts, [(0, 0, (44 + 38 * grow) * (1 - 1.6 * gone), (25 + 5 * grow) * (1 - 1.6 * gone))] if gone < .5 else (),
                 low=LOW)
            return
        wool(c, tufts, [(0, 0, 44 + 38 * grow, 25 + 5 * grow)], CURLS, locks, LOW)


def tail(c, at, degrees, size=1.):
    """A tuft of its own: a very small cloud that follows the sheep."""
    with c.part('tail', key=('tail', size), at=at, degrees=degrees):
        wool(c, [(x * size, y * size, r * size) for x, y, r in ((-3, 0, 7), (-10, 2, 6), (-6, 8, 6))])


def neck(c, at, to):
    """The woolly neck from the chest to the head; it is long at the grass."""
    dx, dy = to[0] - at[0], to[1] - at[1]
    with c.part('neck', key='neck', at=at, degrees=math.degrees(math.atan2(-dx, dy)),
                scale_y=max(.3, math.hypot(dx, dy) / 40)):
        wool(c, [(-3, 2, 13), (3, 12, 13), (-3, 22, 12), (1, 32, 11)], [(0, 17, 9, 18)])


def leg(c, name, root, foot, *, near, fore, degrees=0., lengths=(16.2, 15.6)):
    """A thin black leg on a hoof; `foot` is the middle of the hoof's sole."""
    colour, light = (FACE, FACE_LIGHT) if near else (FACE_FAR, FACE)
    goal = add(foot, (0, -6))
    knee, ankle, end = articulated(root, goal, lengths, (0., 3.), -1 if fore else 1, degrees)
    limb_segment(c, name + '_upper', root, knee, 6.4, 4.8, colour, light, INK)
    limb_segment(c, name + '_lower', knee, ankle, 4.8, 4.2, colour, light, INK)
    with c.part(name + '_hoof', key=('hoof', near), at=end, degrees=degrees):
        c.poly([(-5, -3), (4.4, -3), (7.4, 4.8), (-6, 4.8)], HOOF, INK, 2.2)
        c.line([(-3, -.4), (3.4, -.4)], light, 1.5)


def head(c, at, degrees, *, eye='open', look=(0., 0.), ear=0., chew=0., grass=False, puff=0.):
    """The long black face under its topknot. `eye` is open, sleepy, wide or
    shut (at peace) or blink; `look` moves the pupils; `ear` turns the ears up; `chew` (-1 to 1)
    slides the jaw."""
    def A(x, y):
        return add(at, rot((x, y), degrees))

    def eyeball(x, y, rx, ry, dot):
        c.oval((x, y), rx, ry, EYE_WHITE, INK, 1.9)
        c.disk((x + look[0], y + 1 + look[1]), dot, INK, None)
        if eye in ('open', 'sleepy'):
            # A heavy lid: it has seen shepherds come and go.
            # It hangs to the back, or the sheep would look angry.
            low, slope = (.36, 20) if eye == 'open' else (-.12, 38)
            first, last = (math.degrees(math.asin(-low)) + k for k in (slope, -slope))
            lid = [(x + rx * 1.02 * math.cos(math.radians(a)), y - ry * 1.02 * math.sin(math.radians(a)))
                   for a in (180 + first + (-last - 180 - first) * k / 16 for k in range(17))]
            c.poly(lid, FACE_LIGHT, None)
            c.line([lid[0], lid[-1]], INK, 1.9)

    lids = eye in ('shut', 'blink')
    if not lids:
        wide = eye == 'wide'
        with c.part('eye_far', key=('eye_far', eye, look), at=A(20, -11), degrees=degrees):
            eyeball(0, 0, 5.4, 7.4 if wide else 6.6, 1.9 if wide else 2.4)
    if grass:
        with c.part('grass', key='grass', at=A(30, 21), degrees=9 * chew - 4):
            for tip in ((12, 2), (11, -5), (9, 5)):
                c.line([(-3, 0), (tip[0] * .5, tip[1] * .3 - 1), tip], INK, 4.6)
            for tip, colour in (((9, 5), GRASS_DARK), ((11, -5), GRASS), ((12, 2), GRASS)):
                c.line([(-3, 0), (tip[0] * .5, tip[1] * .3 - 1), tip], colour, 2.2)
    with c.part('jaw', key='jaw', at=A(17 + 1.4 * chew, 17 + 1.6 * abs(chew)), degrees=degrees):
        c.shape([(-8, -5), (4, -5), (14, -3), (14, 5), (8, 9), (-1, 7), (-7, 2)], FACE)
    with c.part('head', key=('head', eye, look), at=at, degrees=degrees):
        c.shape([(-11, -8), (-2, -17), (10, -17), (18, -9), (24, 1), (32, 8), (36, 15), (33, 21),
                 (24, 22), (14, 18), (3, 15), (-8, 9), (-13, 1)], FACE)
        c.shape([(24, 5), (31, 9), (34.4, 15), (32, 19.4), (25, 20), (21, 15), (21, 9)], MUZZLE, None)
        c.oval((30.6, 12.6), 1.5, 2.2, INK, None, angle=-30)
        smile = [(33.4, 16.6), (28, 18.6), (21, 17), (15.6, 11)] if eye == 'shut' else [(33, 18), (27, 17.4), (21, 18), (17.6, 14.6)]
        c.stroke(smile, INK, 1.8)
        if lids:
            c.stroke([(2, -4), (7, .4), (13, -3)], EYE_WHITE, 2.7)
            c.stroke([(16.4, -8), (18.6, -4.6), (20.8, -5.4)], EYE_WHITE, 2.4)
        else:
            wide = eye == 'wide'
            eyeball(8, -4, 7.4, 8.8 if wide else 7.8, 2.4 if wide else 3.1)
    with c.part('ear', key='ear', at=A(-5, -7), degrees=degrees + ear):
        c.shape([(3, -5), (-6, -8), (-17, -4), (-23, 5), (-18, 9), (-8, 7), (2, 4)], FACE)
        c.shape([(-3, -2), (-10, -3.4), (-17, 1), (-18, 5), (-10, 4), (-3, 2)], EAR_INNER, None)
    with c.part('topknot', key=('topknot', puff), at=A(0, -15), degrees=degrees):
        k = 1 + .2 * puff
        wool(c, [(-8 * k, 1, 7 * k), (8 * k, 0, 6.4 * k), (0, -4 * k, 8.4 * k)], [(0, 1, 8, 5)])


#: The parts that hang from another part.
PARENTS = {'tail': 'fleece', 'neck': 'fleece', 'head': 'neck', 'jaw': 'head', 'grass': 'jaw', 'eye_far': 'head',
           'ear': 'head', 'topknot': 'head'}
for _leg in ('near_hind', 'near_fore', 'far_hind', 'far_fore'):
    PARENTS.update({_leg + '_upper': 'fleece', _leg + '_lower': _leg + '_upper', _leg + '_hoof': _leg + '_lower'})
