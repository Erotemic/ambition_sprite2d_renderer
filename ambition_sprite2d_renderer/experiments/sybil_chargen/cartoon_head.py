"""Sybil's own drawn head on the native CharGen head tracks.

The face is her face of the cryptography crew: long, with arched brows, gold
eyes, violet lips and gold at each ear. It is painted by the cast's makers
(``_person_rig``) through the vector backend. The maintainer's concept sheets
(2026-12-26) add the full curls with their lights and the thick rings. Her
eyes are open and bright: half-closed lids looked sleepy to the maintainer.

Coordinates are the makers': the middle of the head is 0, x is forward.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import _person_rig as R
from ...targets.characters._ai_era_kit import WHITE, mix

SKIN, SKIN_SHADE, SKIN_DEEP = (134, 86, 62, 255), (106, 64, 50, 255), (70, 40, 38, 255)
HAIR, HAIR_MID, HAIR_LIGHT = (42, 23, 36, 255), (78, 44, 60, 255), (150, 90, 98, 255)
IRIS, LIPS, MOUTH = (176, 116, 46, 255), (172, 64, 96, 255), (96, 30, 60, 255)
GOLD, GOLD_DARK, INK = (252, 206, 72, 255), (206, 136, 40, 255), (26, 22, 30, 255)

#: The middle and the size of her round of hair, by view.
BALL = {"front": (0.0, -6.8, 13.4, 12.4), "front_3q": (-1.8, -6.6, 13.4, 12.4), "side": (-3.0, -6.4, 13.4, 12.4),
        "back_3q": (-0.6, -6.2, 13.4, 12.4), "back": (0.0, -6.2, 13.4, 12.4)}


@dataclass(frozen=True)
class Head:
    """What differs on the heads of her associates. The face does not."""

    hair: tuple = (HAIR, HAIR_MID, HAIR_LIGHT)
    #: The size of the round of hair.
    size: float = 1.0
    #: The colour of the frames, or none.
    glasses: tuple | None = None
    #: (crown, band) of a hat with a wide brim, or none.
    hat: tuple | None = None
    #: (cloth, band) of a cap with a peak, or none.
    cap: tuple | None = None
    rings: bool = True
    #: A gold band on the forehead, with lit cells.
    circlet: bool = False
    moustache: bool = False


#: Under a hat there is no hair over this height.
UNDER_HAT = -9.5


def ball_of(look, view):
    x, y, rx, ry = BALL[view]
    if look.hat or look.cap:
        return x, y + 3.4, rx * look.size, ry * .80 * look.size
    return x, y + (1 - look.size) * 5., rx * look.size, ry * look.size


def ball_edge(k, d, view, look):
    """The outline of the hair: one ball with a curled edge."""
    x, y, rx, ry = ball_of(look, view)
    k.oval(d, k.at(x, y), rx - 1.0, ry - 1.0, WHITE)
    for i in range(15):
        a = math.tau * (i + .5) / 15
        r = (3.3, 2.7, 3.0)[i % 3]
        k.oval(d, k.at(x + (rx + .5 - r) * math.cos(a), y + (ry + .5 - r) * math.sin(a)), r, r, WHITE)


def curls(k, d, view, look, keep=lambda x, y: True):
    """Round tufts, one over the other, each with a light at its upper left.
    The most light is at the top of the ball."""
    x, y, rx, ry = ball_of(look, view)
    dark, mid, top = look.hair
    tufts = []
    for row, (n, at) in enumerate(((15, .93), (12, .68), (7, .38), (1, 0.))):
        for i in range(n):
            a = math.tau * (i + .5 * (row % 2)) / n + .2
            tufts.append((x + rx * at * math.cos(a), y + ry * at * math.sin(a), (3.1, 2.6, 2.9)[(i + row) % 3] * rx / 13.4))
    # From the bottom to the top, so that each lies on the one under it.
    for cx, cy, r in sorted(tufts, key=lambda t: -t[1]):
        if not keep(cx, cy):
            continue
        up = max(0., min(1., .36 - (cy - y) / (1.7 * ry) - (cx - x) / (3.4 * rx)))
        k.oval(d, k.at(cx, cy), r, r, mix(dark, INK, .25))
        k.oval(d, k.at(cx - r * .08, cy - r * .10), r * .86, r * .86, mix(dark, mid, .25 + .75 * up))
        arc = [k.at(cx + r * .58 * math.cos(t), cy + r * .58 * math.sin(t)) for t in (2.9, 3.5, 4.1, 4.7)]
        k.stroke(d, arc, mix(mid, top, up), .5 + .75 * up)


def hairline(k, d, look, points):
    """Small curls on the edge of the hair, so that it is not cut with a knife."""
    for n, (x, y) in enumerate(points):
        r = (1.35, 1.05, 1.2)[n % 3]
        k.oval(d, k.at(x, y), r, r, look.hair[0])


def ring(k, d, x, y, rx=2.5):
    """A thick gold ring at the ear."""
    k.oval(d, k.at(x, y), rx + .6, 3.3, INK)
    k.oval(d, k.at(x, y), rx, 2.7, GOLD_DARK)
    k.oval(d, k.at(x - .15, y - .25), rx * .92, 2.35, GOLD)
    k.oval(d, k.at(x + .1, y - .1), rx * .46, 1.2, INK)
    k.oval(d, k.at(x - rx * .50, y - 1.5), .5, .42, WHITE)


def front_painters(k, look):
    def shape(d):
        ball_edge(k, d, "front", look)
        for s in (-1., 1.):
            look.rings and k.oval(d, k.at(8.0 * s, 6.4), 2.9, 3.1, WHITE)

    def hair(d):
        # The skin of the face is a tall arch in the ball.
        k.poly(d, [k.at(-30, -30), k.at(30, -30), k.at(30, -2), k.at(7., -2.), k.at(6.5, -5.2), k.at(5.0, -7.4), k.at(2.6, -8.5), k.at(0., -8.8), k.at(-2.6, -8.5),
                   k.at(-5.0, -7.4), k.at(-6.5, -5.2), k.at(-7., -2.), k.at(-30, -2)], look.hair[0])
        for s in (-1., 1.):
            k.poly(d, [k.at(7. * s, -2.), k.at(6.9 * s, 2.8), k.at(6.6 * s, 3.4), k.at(30 * s, 3.4), k.at(30 * s, -2.)], look.hair[0])
        curls(k, d, "front", look, lambda x, y: y < -11.2 or abs(x) > 9.8)
        hairline(k, d, look, [(s * x, y) for s in (-1., 1.) for x, y in ((.6, -9.3), (2.4, -9.0), (4.2, -8.2), (5.7, -6.8), (6.8, -4.9), (7.4, -2.9), (7.6, -.9), (7.5, 1.1), (7.2, 2.9))])

    def marks(d):
        for s in (-1., 1.):
            look.rings and ring(k, d, 8.0 * s, 6.4)
        k.stroke(d, [k.at(-1.3, 3.2), k.at(-.9, 4.2), k.at(0., 4.5), k.at(.9, 4.2), k.at(1.3, 3.2)], SKIN_DEEP, .6)

    head = R.make_front_head(k, ("sybil",), SKIN, SKIN_DEEP, wide=7.4, jaw=5.8, chin=3.4, shape=shape, hair=hair, face=marks)
    return (head, R.make_front_eyes(k, ("sybil",), ink=INK, iris=IRIS, spread=3.2, y=-.4, size=1.06, lash=.75),
            R.make_front_brows(k, ("sybil",), look.hair[0], spread=3.2, y=-4.0, width=1.0),
            R.make_front_mouth(k, ("sybil",), y=7.4, colour=MOUTH, lips=LIPS, wide=.9), ((-3.2, -.4), (3.2, -.4)))


def oblique_painters(k, look):
    def under(d):
        k.poly(d, [k.at(20, -7.6), k.at(8.6, -7.6), k.at(5., -8.5), k.at(1.6, -7.2), k.at(-1.2, -4.6), k.at(-2.4, -1.), k.at(-4.4, 1.6), k.at(-5.8, 5.6),
                   k.at(-30, 5.6), k.at(-30, -30), k.at(20, -30)], look.hair[0])
        curls(k, d, "front_3q", look, lambda x, y: x < -7.4 or y < -11.0 or (x < -4.4 and y < -6.8))
        hairline(k, d, look, ((8.6, -8.4), (6.8, -8.9), (5.0, -9.2), (3.3, -8.5), (1.6, -7.5), (.2, -6.1), (-1.3, -4.6), (-2.2, -2.9), (-2.8, -1.1), (-4.2, .4), (-6.6, 3.0), (-6.6, 5.0)))

    def over(d):
        look.rings and ring(k, d, -4.6, 6.6)

    head = R.make_head(k, ("sybil",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0., -2.2, 7.8, 8.8), jaw=(2.6, 3.8, 5.4, 7.0),
                       nose=((7.4, .6), (9.4, 3.), (9.2, 4.), (7.4, 4.2)), ear=(-4.6, 1.2, 1.9, 2.6),
                       shape=lambda d: (ball_edge(k, d, "front_3q", look), look.rings and k.oval(d, k.at(-4.6, 6.6), 2.9, 3.1, WHITE)), under=under, over=over, far_shade=False)
    return (head, R.make_eyes(k, (2., -.4), (7.4, -.6), ink=INK, iris=IRIS, size=1.06, lash=.9),
            R.make_brows(k, [(-.2, -4.), (2., -4.8), (4.4, -4.)], [(5.8, -4.2), (7.4, -4.8), (8.8, -4.2)], look.hair[0], 1.),
            R.make_mouth(k, (5.8, 7.4), MOUTH, wide=.9, lips=LIPS), ((2., -.4), (7.4, -.6)))


def profile_painters(k, look):
    def under(d):
        k.poly(d, [k.at(20, -7.6), k.at(9.2, -7.6), k.at(5.8, -8.4), k.at(2.4, -7.), k.at(.8, -4.6), k.at(.6, -1.), k.at(-1.4, 1.6), k.at(-3., 5.6),
                   k.at(-30, 5.6), k.at(-30, -30), k.at(20, -30)], look.hair[0])
        curls(k, d, "side", look, lambda x, y: (x < -3.0 and y < -1.) or x < -5.4 or y < -11.0)
        hairline(k, d, look, ((9.2, -8.3), (7.6, -8.9), (5.8, -9.1), (4.1, -8.3), (2.4, -7.4), (1.2, -5.9), (.5, -4.2), (.3, -2.2), (.1, -.6), (-3.6, 3.2), (-3.4, 5.0)))

    def over(d):
        look.rings and ring(k, d, -1.4, 6.6)

    head = R.make_head(k, ("sybil_side",), SKIN, SKIN_SHADE, SKIN_DEEP, skull=(0., -2.2, 8.6, 8.8), jaw=(3.4, 3.8, 5.8, 7.0),
                       nose=((8.2, .6), (10.2, 3.), (10., 4.), (8.2, 4.2)), ear=(-1.6, 1.2, 1.9, 2.6),
                       shape=lambda d: (ball_edge(k, d, "side", look), look.rings and k.oval(d, k.at(-1.4, 6.6), 2.9, 3.1, WHITE)), under=under, over=over, far_shade=False)
    return (head, R.make_eyes(k, (6.6, -.4), None, ink=INK, iris=IRIS, size=1.06, lash=.9),
            R.make_brows(k, [(4.4, -4.), (6.6, -4.8), (8.8, -4.2)], None, look.hair[0], 1.),
            R.make_mouth(k, (8.2, 7.4), MOUTH, wide=.6, lips=LIPS), ((6.6, -.4),))


def rear_head(k, view, look):
    """From behind: the ball, the nape under it and a ring at each ear."""
    ears = ((-7.6, 7.6) if view == "back" else (6.4,))

    def shape(d):
        ball_edge(k, d, view, look)
        k.oval(d, k.at(0. if view == "back" else .8, 3.6), 5.8, 7.2, WHITE)
        for x in ears:
            look.rings and k.oval(d, k.at(x, 6.4), 2.6, 3.1, WHITE)

    def hair(d):
        k.poly(d, [k.at(-30, -30), k.at(30, -30), k.at(30, 4.6), k.at(5.4, 4.6), k.at(3.4, 6.4), k.at(0., 7.), k.at(-3.4, 6.4), k.at(-5.4, 4.6), k.at(-30, 4.6)], look.hair[0])
        curls(k, d, view, look, lambda x, y: y < 4.6)
        for x in ears:
            look.rings and ring(k, d, x, 6.4, 2.2)
    return k.solid(("sybil_rear", view), shape, SKIN, hair, outline=1.3, rim=.3, shade=.35, shade_colour=SKIN_DEEP)


def _eye_mode(e):
    return "closed" if e.lid > .75 or e.squint > .65 else "wide" if e.lid < -.32 else "up" if e.gaze[1] > .2 else "open"


def _mouth_mode(e):
    if e.open < .17:
        return "smile" if e.smile > .25 else "flat"
    return "o" if e.round > .45 else "grit" if e.teeth > .6 else "big" if e.open > .65 else "open"


CELL = (150, 246, 224, 255)


#: Where the band crosses her forehead, from end to end, and its cells.
BAND = {"front": (((-7.4, -4.6), (-5.0, -6.3), (0., -7.0), (5.0, -6.3), (7.4, -4.6)), ((0., -7.0, 1.75), (-5.4, -6.0, 1.15), (5.4, -6.0, 1.15))),
        "front_3q": (((-2.2, -3.8), (.6, -6.0), (4.6, -6.9), (8.4, -6.4)), ((5.2, -6.9, 1.7), (.7, -6.0, 1.2))),
        "side": (((.2, -3.8), (3.2, -5.9), (6.4, -6.8), (8.9, -6.4)), ((8.2, -6.6, 1.5), (3.4, -6.0, 1.25)))}


def circlet(k, view):
    """A gold band on her head: it lies on her forehead and goes in under her
    hair, with lit cells in it."""
    points, cells = BAND[view]

    def paint(d):
        for wide, tone in ((2.7, INK), (1.65, GOLD_DARK), (.95, GOLD)):
            k.stroke(d, [k.at(*q) for q in points], tone, wide)
        for x, y, r in cells:
            k.oval(d, k.at(x, y), r + .55, r + .55, INK)
            k.oval(d, k.at(x, y), r, r, GOLD)
            k.oval(d, k.at(x, y), r * .64, r * .64, CELL)
            k.oval(d, k.at(x - r * .2, y - r * .24), r * .22, r * .22, WHITE)
    return k.piece(("circlet",), paint)


def temples(k, view, look):
    """The curls over the two ends of the band."""
    ends = {"front": ((-7.9, -4.4), (7.9, -4.4)), "front_3q": ((-2.9, -3.6),), "side": ((-.5, -3.6),)}[view]

    def paint(d):
        for x, y in ends:
            for dx, dy, r in ((0., -1.6, 1.5), (0., .1, 1.35), (0., 1.6, 1.2)):
                k.oval(d, k.at(x + dx, y + dy), r, r, look.hair[0])
    return k.piece(("temples",), paint)


def _on_top(add, k, view, look):
    if look.circlet and view in BAND:
        add("circlet", 54.9, circlet(k, view))
        add("temples", 55.0, temples(k, view, look))
    if look.hat:
        add("hat", 56., brimmed_hat(k, view, look.hat))
    if look.cap:
        add("hat", 56., peaked_cap(k, view, look.cap))


class _Kit(VectorKit):
    """The vector kit with soft light and shade: the cast's make ash and spots
    on dark skin."""

    def solid(self, *args, rim=.36, shade=.34, **kw):
        return super().solid(*args, rim=0., shade=min(shade, .16), **kw)


def spectacles(k, view, sockets, colour):
    def paint(d):
        for cx, cy in sockets:
            rx = 2.9 if view != "front_3q" or cx < 5 else 2.0
            k.oval(d, k.at(cx, cy + .1), rx + .35, 2.95, None, INK, 1.5)
            k.oval(d, k.at(cx, cy + .1), rx + .1, 2.7, None, colour, .8)
        if view == "front":
            k.stroke(d, [k.at(-.5, -.6), k.at(0., -.9), k.at(.5, -.6)], colour, .8)
            for s in (-1., 1.):
                k.stroke(d, [k.at(6.2 * s, -.5), k.at(7.3 * s, -.9)], colour, .8)
        elif view == "front_3q":
            k.stroke(d, [k.at(4.9, -.8), k.at(5.5, -.8)], colour, .8)
            k.stroke(d, [k.at(-.9, -.5), k.at(-4.4, -.2)], colour, .8)
        else:
            k.stroke(d, [k.at(3.8, -.5), k.at(-1.4, -.2)], colour, .8)
    return k.piece(("spectacles",), paint)


def brimmed_hat(k, view, colours):
    felt, band = colours
    x = {"front": 0., "back": 0., "front_3q": -.6, "back_3q": .2, "side": -1.4}[view]

    def shape(d):
        k.poly(d, [k.at(x - 8.2, -9.6), k.at(x - 7.6, -17.4), k.at(x - 4.6, -19.6), k.at(x, -18.4), k.at(x + 4.6, -19.6), k.at(x + 7.6, -17.4), k.at(x + 8.2, -9.6)], WHITE)
        k.oval(d, k.at(x, -9.2), 16.4, 3.0, WHITE)

    def marks(d):
        k.poly(d, [k.at(x - 8.2, -12.8), k.at(x + 8.2, -12.8), k.at(x + 8.4, -10.0), k.at(x, -8.8), k.at(x - 8.4, -10.0)], band)
        k.stroke(d, [k.at(x - 15.6, -8.8), k.at(x - 8., -7.4), k.at(x, -6.9), k.at(x + 8., -7.4), k.at(x + 15.6, -8.8)], mix(felt, WHITE, .35), .7)
    return k.solid(("hat", view), shape, felt, marks, outline=1.3, rim=.2, shade=.3)


def peaked_cap(k, view, colours):
    cloth, band = colours
    x = {"front": 0., "back": 0., "front_3q": 0., "back_3q": 0., "side": -.8}[view]
    ahead = {"front": 0., "front_3q": 1., "side": 1.}.get(view)

    def shape(d):
        k.poly(d, [k.at(x - 8.4, -8.2), k.at(x - 11.4, -13.4), k.at(x - 7., -16.4), k.at(x + 7., -16.8), k.at(x + 11.6, -13.8), k.at(x + 8.4, -8.2)], WHITE)
        if ahead is not None:
            k.poly(d, [k.at(x - 7.6 + 5. * ahead, -8.6), k.at(x + 8.4, -8.6), k.at(x + 8.4 + 5.6 * ahead, -6.4), k.at(x + 4. + 5. * ahead, -5.9), k.at(x - 6. + 7. * ahead, -6.6)], WHITE)

    def marks(d):
        k.poly(d, [k.at(x - 9.2, -10.8), k.at(x + 9.2, -10.8), k.at(x + 8.4, -8.4), k.at(x - 8.4, -8.4)], band)
        if ahead is not None:
            k.poly(d, [k.at(x - 7.6 + 5. * ahead, -8.6), k.at(x + 8.4, -8.6), k.at(x + 20., -5.), k.at(x - 7., -5.)], (40, 30, 48, 255))
            k.oval(d, k.at(x + 4. * ahead, -12.6), 1.5, 1.6, GOLD)
    return k.solid(("cap", view), shape, cloth, marks, outline=1.3, rim=.15, shade=.3)


def false_moustache(k, view, tone):
    x, y = {"front": (0., 6.0), "front_3q": (6.2, 6.0), "side": (8.6, 6.0)}[view]
    wide = {"front": 1., "front_3q": .85, "side": .6}[view]

    def paint(d):
        for s in ((-1., 1.) if view != "side" else (-1.,)):
            k.poly(d, [k.at(x, y - .9), k.at(x + s * 2.6 * wide, y - .8), k.at(x + s * 4.4 * wide, y + .9), k.at(x + s * 2.4 * wide, y + .9), k.at(x, y + .4)], tone)
    return k.piece(("moustache",), paint)


def head_parts(ctx, parts, joints, look=Head()):
    """The head of one view, in place of the generator's."""
    view = ctx.view.key
    k = _Kit(f"sybil-{view}-head")
    scale = ctx.fig.hh / 25.4 * ctx.cv.unit
    x, y = ctx.cv.xy(joints["neck"])
    flip = -1 if ctx.view.mirrored and view in ("front", "back") else 1
    tf = f"translate({x:.6f} {y:.6f}) scale({scale * flip:.8f} {scale:.8f}) translate({.8 if view in ('front_3q', 'side') else 0.} -11.4)"
    out = [p for p in parts if p.bone != "head" or p.name == "neck_upper"]

    def add(name, z, xml, channel=None, default=None):
        if xml:
            out.append(Part(name, "head", z, [SvgFragment(xml, tf)], name.replace("_", " "), channel, default))
    if view.startswith("back"):
        add("head", 50, rear_head(k, view, look))
        _on_top(add, k, view, look)
        return out
    head, eyes, brows, mouth, sockets = {"front": front_painters, "front_3q": oblique_painters, "side": profile_painters}[view](k, look)
    add("head", 50, head())
    expressions = face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name, e in expressions.items():
        mood = 1 if e.brow_raise > .45 else -1 if e.brow_inner < -.35 or e.brow_raise < -.35 else 0
        eye, dx, dy = eyes(_eye_mode(e)), .4 * e.gaze[0] * flip, .4 * max(0., -e.gaze[1])
        if dx or dy:
            eye = f'<g transform="translate({dx:.4f} {dy:.4f})">{eye}</g>'
        en, bn = face.eyes_part(name), face.brows_part(name)
        add(en, 54.2, eye, en + "_vis", int(name == "neutral"))
        add(bn, 54.3, brows(mood), bn + "_vis", int(name == "neutral"))
    for name in face.TALKING:
        for vis in face.VISEMES:
            mn, mode = face.mouth_part(name, vis), _mouth_mode(face.with_viseme(expressions[name], vis))
            # At rest she is amused, and she shows her teeth only in a fight.
            mode = "smile" if name in ("neutral", "happy") and vis == "rest" else "open" if mode == "grit" and (view == "front" or name in ("neutral", "happy")) else mode
            add(mn, 54.6, mouth(mode), mn + "_vis", int((name, vis) == ("neutral", "rest")))

    def lids(d):
        for cx, cy in sockets:
            k.oval(d, k.at(cx, cy), 2.6, 2.5, mix(SKIN, SKIN_SHADE, .35))
    _on_top(add, k, view, look)
    if look.glasses:
        add("spectacles", 55.6, spectacles(k, view, sockets, look.glasses))
    if look.moustache:
        add("moustache", 54.8, false_moustache(k, view, look.hair[0]))
    add("face_blink", 55., k.piece(("lids",), lids) + eyes("closed"), "face_blink_vis", 0)
    return out
