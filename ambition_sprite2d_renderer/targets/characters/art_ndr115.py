"""Drew: the android of the Picture Palace who draws. His model is NDR-115.

A slim household android of warm pale metal, with a quiet sculpted face, a
loose bow tie from his years as a butler, a pencil behind his ear and a
satchel of rolled drawings. One hand is a real hand of skin; he draws with
it. The other holds a sketchbook.

A parody of the film android who wanted for two hundred years to be a man
(an original drawing, no likeness). He is peaceful; in ``attack_side`` he
swats an attacker with the sketchbook. In ``interact`` he draws. His other form
is `art_drew_disguised`.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from ._picture_palace_robots import INK, Look, Robot, blend, dim, metadata, targets
from ._side_view import fill, ink, stroke

TARGET_NAME = 'art_ndr115'
LOOK = Look('#efe6d6', '#bba893', '#fffdf6', '#6d6570', '#c9954f')
BRASS = '#d9a75e'
SKIN, SKIN_SHADE = '#e3a582', '#b9755a'
TIE = '#2f6f8f'
CANVAS, CANVAS_DARK = '#8a6a48', '#624a34'
PAPER = '#fffaf0'
CHARCOAL = '#3b3a45'
WAISTCOAT, WAISTCOAT_DARK, WAISTCOAT_LIGHT = '#4d6a80', '#344b60', '#7f9db0'


def pencil_line(c, a, b):
    m = (a[0]+(b[0]-a[0])*.84, a[1]+(b[1]-a[1])*.84)
    c.line([a, b], INK, 4.4); c.line([a, m], '#f2b83a', 2.4); c.line([m, b], '#f3dcb4', 2.)


def head(c, look, pose, *, paint=None, hat=None):
    """``paint`` draws on the bare face, before the seam and the eye, and
    ``hat`` on the hair."""
    talking, power = pose.talking, pose.power
    # A sculpted face in profile: a brow, a small nose, lips and a chin.
    ink(c, [(-17, 0), (-18, -12), (-11, -22), (2, -25), (13, -19), (16.5, -10), (16, -6), (21, 1), (17.5, 4), (18, 7.5), (16.5, 11),
            (16, 17), (9, 21), (1, 18), (-6, 13), (-13, 10)], look.shell, (
        fill([(-30, 4), (-7, 4), (0, 12), (10, 17), (30, 17), (30, 30), (-30, 30)], look.shadow),
        fill([(-30, -30), (-13, -30), (-13, 14), (-30, 14)], look.shadow),
        stroke([(-7, -18), (1, -21), (9, -17)], look.gleam, 2.8)), INK, 2.2)
    if paint:
        paint(c)
    # The seam of the face plate.
    c.spline_line([(3, -24), (0, -12), (1, 2), (6, 12), (8, 20)], dim(look.shadow, .92), 1.4, steps=6)
    # The eye: a lid, and an iris with a light behind it.
    lamp = blend('#5b4a44', '#e08a2c', power)
    if pose.blink or power < .15:
        c.spline_line([(7, -3.5), (11, -1.6), (15, -3.5)], INK, 2., steps=5)
    else:
        c.oval((11.2, -4), 4.4, 4.8, '#fffdf8', INK, 1.4)
        look_down = 1.5*pose.work
        c.oval((12.4, -3.6+look_down), 2.5, 3.3, lamp, None)
        c.oval((12.8, -3.4+look_down), 1.3, 1.9, INK, None)
        c.disk((11.6, -5.4+look_down), .95, '#ffffff', None)
        c.spline_line([(6.4, -6.5+look_down), (11, -9+look_down), (15.8, -6.8+look_down)], INK, 1.9, steps=5)
    c.spline_line([(6, -12.5-talking), (10.5, -14.8-talking), (15, -13-talking)], dim(look.shadow, .72), 1.9, steps=5)
    # A small smile, and warmth in the cheek.
    if talking > .12:
        c.oval((14, 10), 2.8, 1.+2.2*talking, '#6b3640', INK, 1.2)
    else:
        c.spline_line([(9, 8.6), (12.5, 10.6), (17, 9)], INK, 1.7, steps=5)
    c.oval((6.6, 5), 2.8, 1.8, '#e2b295', None)
    # Sculpted hair: waves of brass, combed back from a quiff.
    ink(c, [(13, -16), (21, -21), (20, -30), (10, -33), (1, -30), (-7, -33), (-17, -28), (-19, -20), (-26, -15), (-23, -7), (-26, 0),
            (-17, 5), (-12, 0), (-10, -8), (-5, -14), (4, -15)], look.accent, (
        fill([(-34, -14), (-17, -17), (-11, -8), (-10, 12), (-34, 12)], dim(look.accent, .74)),
        stroke([(16, -27), (8, -28.5), (0, -25), (-9, -27)], '#f3d49c', 2.4),
        stroke([(12, -20.5), (3, -20), (-6, -21), (-14, -15), (-18, -7)], dim(look.accent, .6), 1.6),
        stroke([(-13, -25), (-17, -20)], dim(look.accent, .6), 1.5)), INK, 2.)
    if hat:
        hat(c)
    # The ear is a brass disc, with a pencil behind it.
    pencil_line(c, (-19, 7), (5, -11.5))
    c.disk((-6, 0), 5.4, BRASS, INK, 1.8); c.disk((-6, 0), 2.3, dim(BRASS, .62), None)


def neck(c, look):
    c.poly([(-5, 10), (6, 9), (5, -12), (-4, -12)], look.joint, INK, 1.9)
    for y in (-6, -1, 4):
        c.line([(-3.8, y), (4.6, y-.4)], BRASS, 1.7)


def body(c, look):
    # Bellows at the waist.
    ink(c, [(-9, -40), (9, -41), (8, -26), (10, -10), (-10, -10), (-8, -26)], look.joint, w=2.)
    for y in (-34, -27, -20):
        c.line([(-7.4, y), (8, y-.5)], BRASS, 2.1)
    ink(c, [(-13, -17), (11, -18), (14, -6), (8, 7), (-6, 8), (-15, -2)], look.shell, (
        fill([(-20, -5), (20, -6), (20, 12), (-20, 12)], look.shadow),
        stroke([(-7, -13.5), (7, -14)], look.gleam, 2.2)), INK, 2.1)
    ink(c, [(-14, -64), (-7, -74), (4, -77), (14, -70), (18, -57), (15, -43), (8, -37), (-8, -37), (-15, -48)], look.shell, (
        fill([(-24, -80), (-9, -80), (-8, -50), (-4, -30), (-24, -30)], look.shadow),
        fill([(-24, -45), (24, -46), (24, -30), (-24, -30)], look.shadow),
        stroke([(5, -72), (12, -66), (14.5, -57)], look.gleam, 2.6)), INK, 2.2)
    c.spline_line([(3, -75), (5, -58), (4, -38)], dim(look.shadow, .92), 1.4, steps=6)
    # A waistcoat, open, with chalk on it.
    ink(c, [(2, -74), (-8, -73), (-15, -62), (-15, -46), (-12, -29), (3, -27), (8, -36), (5, -52), (7, -66)], WAISTCOAT, (
        fill([(-24, -80), (-9, -80), (-8, -20), (-24, -20)], WAISTCOAT_DARK),
        stroke([(4, -70), (2, -54), (5, -38)], WAISTCOAT_LIGHT, 2.2)), INK, 2.)
    c.spline_line([(-3, -36), (0, -34.5), (3, -36.5)], PAPER, 2., steps=5)
    # The bow tie, loose, with one end down.
    c.spline_line([(9, -73), (13, -66), (12, -59)], INK, 4.6, steps=5); c.spline_line([(9, -73), (13, -66), (12, -60)], TIE, 2.4, steps=5)
    ink(c, [(8, -75), (0, -81), (-2, -73), (1, -69)], TIE, w=1.6)
    ink(c, [(8, -75), (17, -80), (19, -73), (15, -69)], TIE, w=1.6)
    c.disk((8.4, -74.6), 2.6, '#4f93b4', INK, 1.4)
    # The strap of the satchel, and the satchel with its rolls of paper.
    c.spline_line([(6, -72), (-1, -50), (-13, -16)], INK, 6., steps=6)
    c.spline_line([(6, -72), (-1, -50), (-13, -16)], CANVAS, 3.6, steps=6)
    for x0, y0, x1, y1 in ((-19, -8, -27, -40), (-14, -8, -18, -46)):
        c.line([(x0, y0), (x1, y1)], INK, 9.4); c.line([(x0, y0), (x1, y1)], PAPER, 6.4)
        c.oval((x1, y1), 3.8, 2.2, '#e4d9c4', INK, 1.4); c.oval((x1, y1), 1.6, .9, INK, None)
    ink(c, [(-29, -16), (-6, -18), (-4, 6), (-8, 11), (-26, 12), (-31, 6)], CANVAS, (
        fill([(-36, -20), (-24, -20), (-24, 18), (-36, 18)], CANVAS_DARK),), INK, 2.1)
    ink(c, [(-30, -17), (-5, -19), (-5, -5), (-16, 0), (-29, -3)], '#a78359', (
        stroke([(-25, -13), (-10, -14)], '#c9a679', 1.9),), INK, 1.8)
    c.disk((-16, -2.6), 2.4, BRASS, INK, 1.3)


def shell_limb(c, look, length, w, *, end=.9):
    """A tapered shell on a slim rod."""
    c.line([(0, 0), (0, length)], INK, w*.8+3); c.line([(0, 0), (0, length)], look.joint, w*.8)
    ink(c, [(-w*.9, 3), (0, -w*.45), (w*.9, 3), (w*1.02, length*.32), (w*.66, length*end), (-w*.66, length*end), (-w, length*.36)], look.shell, (
        fill([(-w*2, -9), (-w*.2, -9), (-w*.1, length), (-w*2, length)], look.shadow),
        stroke([(w*.42, length*.16), (w*.45, length*.6)], look.gleam, 1.9)), INK, 2.)


def joint(c, look, r):
    c.disk((0, 0), r, look.accent, INK, 1.8); c.disk((0, 0), r*.4, dim(look.accent, .6), None)


def thigh(c, look, length, near):
    shell_limb(c, look, length, 8.2)


def shin(c, look, length):
    shell_limb(c, look, length, 7.)
    joint(c, look, 5.2)


def foot(c, look):
    ink(c, [(-9, 10), (-10, 0), (-4, -6), (6, -4), (17, 3), (20, 10)], look.shell, (
        fill([(-14, 4), (6, 5), (26, 7), (26, 15), (-14, 15)], look.shadow),
        stroke([(-2, -2), (6, -.5), (12, 3)], look.gleam, 2.)), INK, 2.)
    c.line([(-9, 10), (20, 10)], INK, 3.4)


def upper(c, look, length):
    shell_limb(c, look, length, 6.2)
    joint(c, look, 7.)


def fore(c, look, length, near):
    shell_limb(c, look, length, 5.6, end=.84)
    joint(c, look, 4.6)
    if near:
        # A brass cuff, where the metal stops and the skin starts.
        c.line([(-5, length*.88), (5, length*.88)], INK, 6.4); c.line([(-4.4, length*.88), (4.4, length*.88)], BRASS, 3.6)


def drawing_hand(c):
    # Skin, with a pencil between the finger and the thumb.
    pencil_line(c, (-9, -9), (13, 13))
    ink(c, [(-5, -5), (2, -6), (6, -2), (11, 4), (9, 7.5), (4, 7), (1, 9), (-4, 7), (-6, 1)], SKIN, (
        fill([(-10, 2), (3, 4), (12, 9), (12, 14), (-10, 14)], SKIN_SHADE),), INK, 1.8)
    c.spline_line([(1, -2), (5, 2), (9, 5)], INK, 1.2, steps=5)
    # Charcoal on the side of the hand.
    c.spline_line([(-3, 6), (0, 7.4), (3, 6)], CHARCOAL, 1.8, steps=5)


def open_hand(c):
    pencil_line(c, (-8, 7), (9, -7))
    ink(c, [(-5, -5), (2, -6), (6, -1), (5, 6), (1, 9), (-5, 6)], SKIN, (
        fill([(-10, 2), (12, 3), (12, 14), (-10, 14)], SKIN_SHADE),), INK, 1.8)
    for k in range(3):
        c.line([(2, 1+3*k), (8-.7*k, 2+3*k)], INK, 4.6); c.line([(2, 1+3*k), (8-.7*k, 2+3*k)], SKIN, 2.4)
    c.line([(0, -3), (6, -7)], INK, 4.6); c.line([(0, -3), (6, -7)], SKIN, 2.4)


def sketchbook(c, page):
    """Seen from its side and a little from above, open toward him."""
    c.poly([(-13, 9), (17, -13), (21, -8), (-9, 14)], '#7a3f4c', INK, 1.9)
    c.poly([(-15, 5), (15, -17), (18, -12), (-12, 10)], PAPER, INK, 1.5)
    c.spline_line([(-9, 4), (-4, -1), (0, 0), (5, -7), (10, -9)], CHARCOAL, 1.8, steps=5)
    if page > .5:
        c.spline_line([(-5, 4), (1, 1), (7, -4)], TIE, 1.6, steps=5)


def metal_hand(c, look):
    ink(c, [(-5, -4), (3, -5), (7, 0), (6, 6), (0, 9), (-5, 6)], look.shell, (
        fill([(-10, 2), (12, 3), (12, 14), (-10, 14)], look.shadow),), INK, 1.8)
    c.line([(0, 2), (6, 1.4)], INK, 1.3)


def hand(c, part, pose, look, near, at, aim):
    wide = 1. if c.turn > 0 else -1.
    if near:
        draws = pose.work > .3
        part('right_hand', at, ('hand', draws), drawing_hand if draws else open_hand, angle=0. if draws else aim*.5, wide=wide)
        return
    page = pose.t if pose.row == 'interact' else 1.
    part('sketchbook', (at[0]+wide*7, at[1]-6), ('book', page > .5), lambda c: sketchbook(c, page),
         angle=6*pose.work+30*pose.dead-70*pose.windup+48*pose.strike, wide=wide)
    part('left_hand', at, 'metal', lambda c: metal_hand(c, look), angle=aim*.5, wide=wide)


def reach(pose, near):
    s = math.sin(pose.a+(math.pi if near else 0.))
    if not near and pose.row == 'attack_side':
        return .52-.34*pose.windup+.44*pose.strike, .52-.66*pose.windup-.30*pose.strike
    if not near:
        # The book stays up before him, and comes nearer when he draws.
        return .52+.05*pose.work-.18*pose.dead+(.04*s if pose.row == 'walk' else 0.), .52-.12*pose.work+.40*pose.dead+.02*math.sin(pose.a)
    if pose.row == 'walk':
        return .10+.40*s, .93-.10*abs(s)
    if pose.row == 'interact':
        w = pose.work
        return .20+w*(.36+.10*math.sin(4*pose.a)), .90-w*(.55+.07*math.sin(3*pose.a))
    if pose.row == 'talk':
        g = .55+.35*math.sin(pose.a)
        return .22+.48*g, .92-.56*g
    # At rest he looks at the hand, a little raised.
    g = .5+.5*math.sin(pose.a) if pose.row == 'idle' else 0.
    return .18+.10*g-.1*pose.hit, .92-.08*g


def front_face(c, look, pose, *, paint=None, hat=None):
    talking = pose.talking
    pencil_line(c, (-23, 7), (-12, -17))
    for x in (-16.4, 16.4):
        c.oval((x, 0), 3.6, 5.4, BRASS, INK, 1.8)
    ink(c, [(0, -25), (12, -21), (16, -8), (14.4, 6), (8.6, 16.6), (0, 20.4), (-8.6, 16.6), (-14.4, 6), (-16, -8), (-12, -21)], look.shell, (
        fill([(-24, 10), (0, 15), (24, 10), (24, 30), (-24, 30)], look.shadow),
        fill([(-24, -30), (-12.6, -30), (-12, 12), (-24, 12)], look.shadow)), INK, 2.2)
    if paint:
        paint(c)
    for s in (-1, 1):
        # The seams of the face plate.
        c.spline_line([(10.6*s, -20), (12.6*s, -6), (10.4*s, 6), (5*s, 17.6)], dim(look.shadow, .92), 1.3, steps=6)
        x = 6.5*s
        if pose.blink:
            c.spline_line([(x-4, -3.5), (x, -1.4), (x+4, -3.5)], INK, 2., steps=5)
        else:
            c.oval((x, -4), 4.2, 4.8, '#fffdf8', INK, 1.4)
            c.oval((x-.3*s, -4), 3.1, 4, '#e08a2c', None); c.oval((x-.3*s, -3.9), 1.7, 2.3, INK, None)
            c.disk((x-1.2, -5.4), .95, '#ffffff', None)
            c.spline_line([(x-2.8*s, -8), (x, -8.9), (x+4.9*s, -5)], INK, 2.4, steps=5)
        c.spline_line([(3*s, -15.4-talking), (7*s, -15-talking), (11.2*s, -11.4-talking)], dim(look.shadow, .72), 1.9, steps=5)
        if not paint:
            c.oval((9.4*s, 4.6), 2.6, 1.7, '#e2b295', None)
    c.spline_line([(.6, -1), (2.6, 3.4), (-.8, 4.4)], dim(look.shadow, .7), 1.6, steps=5)
    if talking > .12:
        c.oval((0, 10.4), 3.6, 1.+2.4*talking, '#6b3640', INK, 1.2)
    else:
        c.spline_line([(-5.4, 8.8), (0, 11.4), (5.4, 8.8)], INK, 1.7, steps=5)
    ink(c, [(-15.6, -4), (-20, -13), (-19, -25), (-10, -31), (-3, -30), (5, -35), (15, -32), (20, -23), (19, -12), (15.6, -4), (13.6, -14),
            (6, -19), (-3, -16.4), (-11, -18), (-14, -13)], look.accent, (
        fill([(-28, -40), (-13, -40), (-15, 4), (-28, 4)], dim(look.accent, .74)),
        stroke([(-9, -26), (-2, -25), (6, -29.6), (13, -27)], '#f3d49c', 2.4),
        stroke([(-6, -20.4), (3, -21.4), (10, -20), (15.6, -14)], dim(look.accent, .6), 1.5)), INK, 2.)
    if hat:
        hat(c)


def front_body(c, look):
    ink(c, [(-9, -40), (9, -40), (8, -26), (10, -10), (-10, -10), (-8, -26)], look.joint, w=2.)
    for y in (-34, -27, -20):
        c.line([(-7.6, y), (7.6, y)], BRASS, 2.1)
    ink(c, [(-12, -17), (12, -17), (16, -4), (14, 4), (4, 9), (-4, 9), (-14, 4), (-16, -4)], look.shell, (
        fill([(-22, -2), (0, 3), (22, -2), (22, 14), (-22, 14)], look.shadow),
        stroke([(-7, -13.4), (7, -13.4)], look.gleam, 2.2)), INK, 2.1)
    ink(c, [(-20, -64), (-11, -75), (11, -75), (20, -64), (18, -48), (11, -37), (-11, -37), (-18, -48)], look.shell, (
        fill([(-26, -46), (26, -46), (26, -30), (-26, -30)], look.shadow),), INK, 2.2)
    c.line([(0, -72), (0, -39)], dim(look.shadow, .92), 1.4)
    for s in (-1, 1):
        ink(c, [(8*s, -75), (19*s, -66), (18.6*s, -46), (13.6*s, -29), (4*s, -27), (6*s, -40), (8.6*s, -56)], WAISTCOAT, (
            fill([(14*s, -80), (28*s, -80), (28*s, -20), (12*s, -20)], WAISTCOAT_DARK),
            stroke([(9*s, -70), (10*s, -54), (7.4*s, -38)], WAISTCOAT_LIGHT, 2.)), INK, 2.)
    c.spline_line([(9, -40), (12, -38.5), (14.6, -41)], PAPER, 2., steps=5)
    c.spline_line([(2, -72), (6, -64), (4, -57)], INK, 4.6, steps=5); c.spline_line([(2, -72), (6, -64), (4, -58)], TIE, 2.4, steps=5)
    for s in (-1, 1):
        ink(c, [(0, -73.6), (10*s, -79.4), (12*s, -73), (9.4*s, -67.4)], TIE, w=1.6)
    c.disk((0, -73.4), 2.7, '#4f93b4', INK, 1.4)
    # The strap goes across, to the satchel on the hip.
    c.spline_line([(15, -70), (0, -44), (-18, -14)], INK, 6., steps=6)
    c.spline_line([(15, -70), (0, -44), (-18, -14)], CANVAS, 3.6, steps=6)
    for x0, y0, x1, y1 in ((-26, -8, -34, -34), (-21, -8, -26, -40)):
        c.line([(x0, y0), (x1, y1)], INK, 9.4); c.line([(x0, y0), (x1, y1)], PAPER, 6.4)
        c.oval((x1, y1), 3.8, 2.2, '#e4d9c4', INK, 1.4); c.oval((x1, y1), 1.6, .9, INK, None)
    ink(c, [(-34, -14), (-17, -16), (-13, 5), (-16, 11), (-30, 12), (-36, 6)], CANVAS, (
        fill([(-42, -20), (-30, -20), (-31, 18), (-42, 18)], CANVAS_DARK),), INK, 2.1)
    ink(c, [(-35, -15), (-16, -17), (-14.6, -4), (-23, 0), (-35, -2)], '#a78359', (
        stroke([(-31, -11), (-20, -12)], '#c9a679', 1.9),), INK, 1.8)
    c.disk((-23, -2.6), 2.4, BRASS, INK, 1.3)


def front_foot(c, look):
    ink(c, [(-9, 10), (-9.6, 2), (-5, -5), (5, -5), (9.6, 2), (9, 10)], look.shell, (
        fill([(-14, 5), (14, 5), (14, 15), (-14, 15)], look.shadow),
        stroke([(-4, -1.4), (4, -1.4)], look.gleam, 2.)), INK, 2.)
    c.line([(-9.4, 10), (9.4, 10)], INK, 3.4)


def book_cover(c):
    """The sketchbook from its back: he holds it toward himself."""
    c.poly([(-13, -19), (14, -21), (16, 13), (-11, 15)], PAPER, INK, 1.6)
    c.poly([(-15, -18), (12, -20), (14, 14), (-13, 16)], '#7a3f4c', INK, 1.9)
    c.line([(-11, -17), (-9, 15)], dim('#7a3f4c', .7), 2.)
    c.poly([(-5, -11), (7, -12), (7.6, -4), (-4.4, -3)], PAPER, INK, 1.2)
    c.spline_line([(-2, -6), (1, -8.6), (3, -6), (5.6, -9)], CHARCOAL, 1.4, steps=4)


def front_hand(c, part, pose, look, near, at, wide):
    if near:
        part('right_hand', at, 'hand', open_hand, angle=-24., wide=-wide)
        return
    part('sketchbook', (at[0]-wide*7, at[1]-9), 'book', book_cover, angle=-5+1.5*math.sin(pose.a), wide=wide)
    part('left_hand', at, 'metal', lambda c: metal_hand(c, look), wide=-wide)


def front_reach(pose, near):
    if not near:
        return (.17, .47), (-.17, .60+.02*math.sin(pose.a))
    if pose.row == 'talk':
        g = .5+.5*math.sin(pose.a)
        return (.12+.04*g, .46), (.20+.10*g, .86-.44*g)
    return (.13, .48), (.15, .93)


ACTOR_METADATA = metadata(
    TARGET_NAME, 'npc_art_ndr115', 'Drew', ['robot', 'android', 'artist', 'becoming_human'],
    'Drew, a household android (model NDR-115) of the Picture Palace in the Art dimension, drawn from the side: a slim body of warm '
    'pale metal on brass joints, a quiet sculpted face, a loose bow tie, a pencil behind the ear, a satchel of rolled drawings and a '
    'sketchbook. One hand is a real hand of skin, and he draws with it. A parody of the android of the films who wanted to be a man; '
    'an original drawing.', 'civic_robot_tool_shove')

ROBOT = Robot(
    target=TARGET_NAME, look=LOOK, leg=74., arm=62., shoulder=(-3., -63.), neck=(3., -78.), head=(5., -102.), stoop=1.5, step=22.,
    art=SimpleNamespace(head=head, neck=neck, body=body, thigh=thigh, shin=shin, foot=foot, upper=upper, fore=fore, hand=hand),
    reach=reach, metadata=ACTOR_METADATA, parents={'sketchbook': 'left_hand'},
    front=SimpleNamespace(face=front_face, body=front_body, foot=front_foot, hand=front_hand, reach=front_reach,
                          shoulder=21., hip=8.4, stance=11.5, head=-102.))

TARGETS = targets(ROBOT)
