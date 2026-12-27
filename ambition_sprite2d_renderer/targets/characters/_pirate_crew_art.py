"""The four of Roo Badely's crew in his own flat style: the raider, the
quartermaster, the lookout and the navigator.

The limbs, the boots, the coat skirts and the cutlass are his drawings
(``_roo_badely_art``) in each one's colours (``Dress``). What is here is what
makes them four people: the trunk, the face, the hair and what is on the head.
All shapes are in the paint coordinates of the shared rig.
"""
from __future__ import annotations

import math
from typing import TYPE_CHECKING

from ...authoring.part_hierarchy import PartPlacement
from ...authoring.rig import ellipse_points
from ...authoring.sheet_build import circle, line, poly, transform
from . import _roo_badely_art as roo
from ._roo_badely_art import GOLD, GOLD_LIGHT, INK, IVORY, IVORY_SHADE, MOUTH, Dress, curve

if TYPE_CHECKING:
    from ._pirate_common import Look, Palette

LEATHER = roo.LEATHER
LIP = (176, 58, 66, 255)
#: The rows that shake a hat. In any other it is fixed on the head.
KNOCKED = ("hurt", "death", "notice")


def tone(color, k: float):
    return tuple(max(0, min(255, round(c * k))) for c in color[:3]) + (255,)


def dress_of(pal: Palette, look: Look) -> Dress:
    return Dress(
        coat=pal.coat, cuff=pal.coat2 if look.coat == "long" else tone(pal.coat, 1.14), trim=pal.gold if look.coat == "long" else None,
        lining=tone(pal.coat, .5), fold=tone(pal.coat, .68), skin=pal.skin, skin_light=tone(pal.skin, 1.05), pants=pal.pants,
        boot=pal.boots, boot_dark=tone(pal.boots, .6), boot_light=tone(pal.boots, 1.42), epaulettes=False, width=look.build)


# ── the trunk ─────────────────────────────────────────────────────────────────


def draw_torso(draw, torso, pal, look):
    """A long coat with wide lapels, or a short jacket open on a striped shirt."""
    b = look.build; long = look.coat == "long"; belt = pal.sash
    with torso.scope(draw):
        poly(draw, curve((-35*b, -10), ((-35*b, -24), (-27*b, -31), (-18*b, -31)), ((-6, -33), (8, -33), (18*b, -31)), ((28*b, -31), (35*b, -23), (35*b, -8)),
                         ((35*b, 12), (31*b, 26), (34*b, 48)), ((14, 54), (-16, 54), (-35*b, 48)), ((-32*b, 26), (-36*b, 12), (-35*b, -10))), pal.coat, INK, width=5)
        if long:
            poly(draw, [(-14, -27), (16, -27), (13, 36), (-11, 36)], pal.shirt, INK, width=3)
            for y in (2, 13, 24): line(draw, [(-5, y), (7, y+1)], IVORY_SHADE, width=2)
            for s, q in ((-1, 0), (1, 2)):
                poly(draw, curve((s*12+q, -29), ((s*9+q, -10), (s*8+q, 14), (s*12+q, 36)), ((s*22, 28), (s*28*b, 12), (s*30*b, -6)), ((s*29*b, -18), (s*24*b, -26), (s*12+q, -29))), pal.coat2, INK, width=4)
        else:
            x = 21*b
            poly(draw, [(-x, -28), (x+2, -28), (x, 40), (-x, 40)], pal.shirt)
            for y in (-13, 3, 19):
                poly(draw, curve((-x, y), ((-8, y+4), (8, y+4), (x+1, y)))+curve((x+1, y+8), ((8, y+12), (-8, y+12), (-x, y+8))), pal.coat)
            for s in (-1, 1):
                poly(draw, curve((s*17*b, -31), ((s*17*b, -8), (s*18*b, 16), (s*24*b, 38)), ((s*30*b, 38), (s*33*b, 36), (s*33*b, 36)), ((s*32*b, 24), (s*35*b, 10), (s*35*b, -8)), ((s*35*b, -22), (s*28*b, -31), (s*17*b, -31))), pal.coat, INK, width=4)
        poly(draw, [(-36*b, 34), (34*b, 34), (36*b, 51), (-38*b, 51)], belt, INK, width=4)
        poly(draw, [(-10, 32), (10, 32), (10, 53), (-10, 53)], pal.gold, INK, width=3)
        poly(draw, [(-4, 38), (4, 38), (4, 47), (-4, 47)], belt, INK, width=2)


def draw_jacket_hem(draw, torso, pal, look, sway):
    """The two short flaps of a jacket, from under the belt."""
    b = look.build
    for s, name in ((-1, "coat_tail_left"), (1, "coat_tail_right")):
        with torso.attach(name, offset=(s*20*b, 48.), degrees=max(-18., min(18., sway*.5))-s*4).scope(draw):
            poly(draw, [(-16*b, -6), (16*b, -6)]+curve((17*b, 14), ((14*b, 21), (-14*b, 21), (-17*b, 14))), pal.coat, INK, width=4)


def draw_neck(draw, chest, head_center, tilt, pal, look, torso):
    base = transform((0, -28), chest, deg=tilt); top = (head_center[0]-3, head_center[1]+20); h = 11 if look.lashes else 14*look.build
    neck = PartPlacement("neck", base, math.degrees(math.atan2(top[1]-base[1], top[0]-base[0])), torso.name)
    with neck.scope(draw): poly(draw, [(-5, -h), (32, -h), (32, h), (-5, h)], pal.skin_shadow, INK, width=4)
    with PartPlacement("collar", chest, tilt, torso.name).scope(draw):
        for s in (-1, 1): poly(draw, [(s*18, -38), (s*2, -25), (s*8, -8), (s*22, -21)], pal.shirt, INK, width=3)
        if look.coat == "long":
            tie = pal.accent
            poly(draw, [(-4, -20), (-13, 3), (-5, 7), (0, -4)], tone(tie, .72), INK, width=3)
            poly(draw, [(4, -20), (12, 9), (3, 13), (-3, -8)], tie, INK, width=3)
            poly(draw, ellipse_points((0, -20), (8, 6), samples=16), tie, INK, width=3)
    return neck


# ── the head ──────────────────────────────────────────────────────────────────

_MAN = curve((-26, -6), ((-28, -24), (-14, -35), (2, -35)), ((18, -35), (28, -24), (28, -8)), ((28, 4), (27, 13), (23, 21)), ((17, 32), (4, 35), (-5, 31)), ((-16, 26), (-24, 12), (-26, -6)))
_WOMAN = curve((-26, -6), ((-28, -24), (-14, -35), (2, -35)), ((18, -35), (28, -24), (27, -8)), ((27, 3), (25, 12), (20, 20)), ((14, 30), (6, 33), (1, 30)), ((-12, 24), (-24, 12), (-26, -6)))
#: Where the eyes are, and how wide: the nearer one, and the one past the nose.
_EYES = ((-6., 1.), (16.5, .78))


def draw_hair(draw, face, pal, look, sway):
    """The hair behind the head."""
    hair, dark = look.hair, tone(look.hair, .72); lag = max(-14., min(14., sway*.5))
    if look.hair_style == "long":
        with face.attach("hair", offset=(-14, -18), degrees=lag).scope(draw):
            poly(draw, curve((10, -14), ((-10, -18), (-22, 0), (-22, 24)), ((-22, 44), (-32, 56), (-26, 78)), ((-16, 84), (-6, 76), (2, 68)), ((12, 52), (14, 30), (16, 10)), ((18, -2), (16, -12), (10, -14))), hair, INK, width=4)
            line(draw, curve((-10, 8), ((-12, 32), (-18, 46), (-16, 66))), dark, width=3); line(draw, curve((2, 14), ((2, 36), (-4, 50), (-5, 66))), dark, width=3)
    elif look.hair_style == "tail":
        with face.attach("hair", offset=(-26, -10), degrees=lag).scope(draw):
            poly(draw, curve((4, -8), ((-16, -12), (-30, 2), (-30, 24)), ((-30, 36), (-26, 44), (-20, 50)), ((-12, 40), (-10, 30), (-8, 20)), ((-6, 12), (0, 8), (6, 6)), ((8, 0), (8, -6), (4, -8))), hair, INK, width=4)
            line(draw, curve((-8, 0), ((-20, 6), (-22, 20), (-20, 36))), tone(hair, 1.9), width=2)
    else:
        with face.attach("hair", degrees=0.).scope(draw):
            poly(draw, curve((-6, -30), ((-24, -30), (-33, -16), (-31, 0)), ((-31, 8), (-27, 14), (-22, 14)), ((-16, 4), (-10, -12), (-6, -30))), hair, INK, width=4)


def draw_face(draw, face, pal, look, pose):
    woman = look.lashes; skin, dark = pal.skin, pal.skin_shadow; brow = look.hair if not woman else tone(look.hair, .8)
    with face.scope(draw):
        poly(draw, ellipse_points((-26, 1), (7, 9), samples=20), skin, INK, width=4)
        line(draw, curve((-29, -2), ((-26, -4), (-24, 0), (-26, 4))), dark, width=2)
        if look.earring: circle(draw, (-28, 14), 5, pal.gold, INK, width=3)
        poly(draw, _WOMAN if woman else _MAN, skin, INK, width=4)
        if pal.beard:
            low = 50 if look.headwear == "bandana" else 40
            poly(draw, curve((-27, -4), ((-29, 20), (-22, low), (-2, low)), ((18, low), (30, 30), (28, 2)), ((26, 8), (24, 10), (21, 9)), ((17, 5), (12, 8), (9, 11)), ((4, 6), (-6, 7), (-11, 13)), ((-16, 10), (-18, 2), (-18, -5)), ((-21, -6), (-24, -6), (-27, -4))), pal.beard, INK, width=4)
            if low == 50:
                for q in (((-16, 24), (-13, 38)), ((-1, 34), (1, 44)), ((16, 28), (13, 38))): line(draw, q, tone(pal.beard, 1.5), width=3)
        elif not woman:
            line(draw, [(4, 27), (10, 27)], dark, width=2)
    mouth(draw, face, pal, look, pose)
    for i, (x, w) in enumerate(_EYES):
        eye(draw, face, f"eye_{'far' if i else 'near'}", x, w, 1 if i else -1, pal, look, pose, brow)
    with face.attach("nose", degrees=0.).scope(draw):
        nose = curve((8, -6), ((11, 0), (15, 3), (14, 6)), ((12, 9), (8, 9), (5, 7))) if woman else curve((7, -8), ((12, -3), (19, 2), (17, 7)), ((15, 12), (7, 12), (3, 8)))
        poly(draw, nose, skin); line(draw, nose, INK, width=3)


def eye(draw, face, name, x, w, side, pal, look, pose, brow):
    """One eye and the brow over it. ``side`` is out from the nose."""
    f = lambda q: [(side*a*w, b) for a, b in q]; wide = pose.get("wide"); h = 9 if wide else 6; up = -5 if wide else 0
    with face.attach(name, offset=(x, -7)).scope(draw):
        if pose.get("x_eyes"):
            line(draw, f([(-6, -6), (6, 6)]), INK, width=4); line(draw, f([(-6, 6), (6, -6)]), INK, width=4)
        elif pose.get("blink"):
            line(draw, f(curve((-8, 1), ((-4, 5), (4, 5), (8, 0)))), INK, width=4)
        else:
            poly(draw, f(curve((-8, 2), ((-6, -h+2), (4, -h), (9, 0)), ((6, h), (-4, h+1), (-8, 2)))), IVORY, INK, width=3)
            poly(draw, ellipse_points((1.8*w, 1), (3.1, 3.8), samples=16), INK)
            if look.lashes: line(draw, f([(8, -1), (14, -5)]), INK, width=3)
        thick = 3 if look.lashes else 5
        poly(draw, f([(-9, -4+up), (12, -12+up), (14, -8+up), (-8, -4+thick+up)]), brow, INK, width=2)


def mouth(draw, face, pal, look, pose):
    gape = pose.get("mouth_open", 0)
    with face.attach("mouth", offset=(6, 18)).scope(draw):
        if gape > .12:
            drop = 5+10*gape
            poly(draw, curve((-9, -1), ((-3, 2), (6, 1), (13, -3)), ((14, drop*.7), (8, drop), (2, drop)), ((-5, drop), (-9, drop*.6), (-9, -1))), MOUTH, INK, width=3)
            poly(draw, [(-7, 1), (11, -1), (10, 3), (-5, 4.5)], IVORY)
        elif look.lashes:
            poly(draw, curve((-6, 1), ((-2, -2), (1, -2), (3, -.5)), ((5, -2), (8, -2), (11, -1)), ((8, 6), (0, 7), (-6, 1))), LIP, INK, width=2)
            line(draw, [(-6, 1), (3, 1.5), (11, -1)], INK, width=2)
        else:
            poly(draw, curve((-7, 2), ((-2, 0), (6, 0), (12, 0)), ((8, 7), (-1, 8), (-7, 2))), pal.skin_shadow, INK, width=2)
            line(draw, curve((-9, 3), ((-3, 0), (6, 1), (14, -3))), INK, width=3)


def draw_hat(draw, face, pal, look, pose, anim, sway):
    band = getattr(pal, look.band) or pal.sash; lag = max(-16., min(16., sway*.6))
    hat = face.attach("hat", degrees=pose["hat_tilt"] if anim.startswith(KNOCKED) else 0.)
    if look.headwear == "bandana":
        for name, k, q in (("knot_long", 1., roo._BANDANA_LONG), ("knot_short", .8, roo._BANDANA_SHORT)):
            with hat.attach(name, offset=(-26, -13), degrees=lag).scope(draw): poly(draw, q, tone(band, k), INK, width=4)
        with hat.scope(draw):
            poly(draw, curve((-29, -11), ((-31, -30), (-16, -41), (2, -41)), ((20, -41), (31, -30), (30, -14)), ((18, -21), (-10, -22), (-29, -11))), band, INK, width=4)
            line(draw, curve((-20, -27), ((-10, -35), (6, -36), (17, -31))), tone(band, .74), width=3)
            circle(draw, (-27, -13), 6, band, INK, width=3)
    elif look.headwear == "plume":
        with hat.attach("plume", offset=(6, -44), degrees=lag).scope(draw):
            poly(draw, curve((6, 6), ((8, -16), (-14, -34), (-40, -28)), ((-60, -24), (-68, -8), (-64, 8)), ((-54, -4), (-44, -6), (-32, -5)), ((-18, -3), (-10, 2), (-4, 10)), ((0, 12), (4, 10), (6, 6))), pal.accent, INK, width=4)
            line(draw, curve((1, 5), ((-8, -14), (-28, -20), (-50, -13))), tone(pal.accent, .68), width=3)
        with hat.scope(draw):
            poly(draw, curve((-22, -24), ((-24, -44), (-16, -54), (2, -53)), ((18, -54), (24, -44), (23, -26))), pal.hat, INK, width=4)
            poly(draw, curve((-23, -29), ((-8, -34), (10, -34), (24, -30)))+curve((24, -39), ((10, -43), (-8, -43), (-23, -38))), band, INK, width=3)
            poly(draw, curve((-58, -27), ((-44, -18), (-30, -27), (-8, -29)), ((14, -31), (40, -30), (56, -24)), ((44, -14), (24, -13), (0, -14)), ((-26, -13), (-50, -12), (-58, -27))), pal.hat, INK, width=4)
    else:
        with hat.scope(draw):
            poly(draw, roo._HAT, pal.hat, INK, width=5)
            line(draw, [(-46, -22), (-33, -41), (-27, -46), (-10, -41), (0, -45), (25, -53), (34, -40), (49, -23)], band, width=6)
            x, y = 6, -37
            line(draw, [(x-9, y+4), (x+9, y+12)], IVORY, width=4); line(draw, [(x+9, y+4), (x-9, y+12)], IVORY, width=4)
            poly(draw, ellipse_points((x, y), (7.5, 7), samples=18), IVORY); poly(draw, [(x-4, y+4), (x+4, y+4), (x+3.5, y+9), (x-3.5, y+9)], IVORY)
            for dx in (-3, 3): poly(draw, ellipse_points((x+dx, y), (1.9, 2.1), samples=10), INK)


def draw_head(draw, face, pal, look, pose, anim):
    sway = pose["coat_sway"]
    draw_hair(draw, face, pal, look, sway); draw_face(draw, face, pal, look, pose); draw_hat(draw, face, pal, look, pose, anim, sway)
