"""Drew in disguise: the second form of `art_ndr115`.

He tries to look like a human, and nobody is deceived. He painted his face
the colour of skin, by hand, and did not get to the jaw or the ear. The
moustache is drawn in pencil. He has a cap, a scarf, an overcoat with short
sleeves, socks and good shoes, and he forgot the trousers: two metal legs come
out of the coat. It is careful work by a person who draws well, not a costume that
makes fun of him.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from . import art_ndr115 as drew
from ._picture_palace_robots import INK, Look, Robot, dim, metadata, targets
from ._side_view import fill, ink, stroke

TARGET_NAME = 'art_drew_disguised'
SKIN = '#e59f78'
COAT, COAT_DARK, COAT_LIGHT = '#7d6a8e', '#594a69', '#a693b6'
SOCK = '#3f6f86'
SCARF, SCARF_STRIPE = '#c9523f', '#f1d9a0'
SHOE, SHOE_DARK = '#8a4b33', '#5f3224'
CAP, CAP_DARK, CAP_LIGHT = '#6d7f63', '#4d5b46', '#94a687'


def cloth(look, colours):
    """The cloth of one side of the body, over the joints of ``look``."""
    near = look.shell == drew.LOOK.shell
    shell, shadow, gleam = colours
    return Look(shell if near else shadow, shadow if near else dim(shadow, .78), gleam if near else shadow, look.joint, look.accent)


def paint(c):
    # Skin on the middle of the face. The strokes of the brush end where they end.
    ink(c, [(6, -15), (13, -16), (15.4, -10), (15, -6), (20, 1), (16.6, 4), (17, 7.5), (15.4, 11), (10, 13), (6, 10),
            (2, 9), (4, 5), (0, 2), (3, -3), (1, -8), (5, -11)], SKIN, (), None, 0.)
    for a, b in (((4, -6), (-1, -7)), ((3, 5.6), (-2, 6.6)), ((9, 12), (8, 15.6)), ((13, 11.6), (12.6, 14.6))):
        c.line([a, b], SKIN, 2.4)


def cap(c):
    ink(c, [(20, -21), (15, -31), (1, -36), (-14, -32), (-23, -21), (-18, -17), (0, -21), (13, -20)], CAP, (
        fill([(-30, -40), (-11, -40), (-13, -10), (-30, -10)], CAP_DARK),
        stroke([(-4, -30.5), (5, -31.5), (12, -28)], CAP_LIGHT, 2.4)), INK, 2.)
    ink(c, [(12, -24), (23, -23), (30, -18), (27, -15.6), (14, -18.6)], CAP_DARK, w=1.8)
    c.disk((-1, -35.4), 2., CAP_DARK, INK, 1.2)


def head(c, look, pose):
    drew.head(c, look, pose, paint=paint, hat=cap)
    # The moustache is a drawing: lines of pencil, one end higher.
    lift = 1.2*pose.talking
    for a, m, b in (((4.6, 5.4), (9, 7.4), (17.4, 5.4)), ((6, 8.4), (10.6, 7), (17.6, 6))):
        c.spline_line([(a[0], a[1]-lift), (m[0], m[1]-lift), (b[0], b[1]-lift)], drew.CHARCOAL, 1.9, steps=5)


def neck(c, look):
    drew.neck(c, look)


def body(c, look):
    """The coat, to the hip. Its skirt is a part of its own."""
    ink(c, [(-17, -61), (-8, -74), (5, -78), (17, -70), (23, -54), (21, -34), (20, -4), (-17, -3), (-17, -32)], COAT, (
        fill([(-30, -84), (-10, -84), (-9, -40), (-10, 6), (-30, 6)], COAT_DARK),
        stroke([(11, -64), (15, -52), (14.6, -36)], COAT_LIGHT, 2.6)), INK, 2.2)
    # The front edge, and buttons done up one hole out.
    c.spline_line([(12, -70), (10, -44), (10, -4)], INK, 1.8, steps=6)
    for x, y in ((14, -46), (14.6, -33), (14.2, -20)):
        c.disk((x, y), 2.3, '#e9d7ae', INK, 1.3)
    # The scarf, high, to hide the neck.
    ink(c, [(-9, -70), (-10, -79), (0, -83), (13, -82), (17, -75), (12, -69), (0, -66)], SCARF, (
        fill([(-16, -75), (0, -71), (22, -75), (22, -60), (-16, -60)], dim(SCARF, .76)),
        stroke([(-2, -84), (0, -65)], SCARF_STRIPE, 2.6), stroke([(7, -84), (9, -65)], SCARF_STRIPE, 2.6)), INK, 2.)
    ink(c, [(8, -73), (16, -73), (19, -56), (18, -45), (10, -45), (10, -58)], SCARF, (
        stroke([(6, -58), (22, -59)], SCARF_STRIPE, 2.6), stroke([(6, -50), (22, -51)], SCARF_STRIPE, 2.6)), INK, 1.9)


def skirt(c):
    ink(c, [(-17, -5), (20, -6), (22, 12), (23, 27), (4, 30), (-22, 28), (-20, 12)], COAT, (
        fill([(-34, -10), (-9, -10), (-12, 44), (-34, 44)], COAT_DARK),
        stroke([(14, 0), (16, 19)], COAT_LIGHT, 2.4)), INK, 2.2)
    c.spline_line([(10, -5), (11, 12), (10, 28)], INK, 1.8, steps=5)
    # The pocket, with a roll of paper that does not fit.
    c.line([(-3, 14), (-8, -9)], INK, 9.); c.line([(-3, 14), (-8, -9)], drew.PAPER, 6.)
    c.oval((-8, -9), 3.6, 2.1, '#e4d9c4', INK, 1.3)
    ink(c, [(-11, 5), (5, 4), (5, 18), (-3, 21), (-11, 18)], COAT, (
        stroke([(-8, 8.4), (2, 7.8)], COAT_LIGHT, 1.8),), INK, 1.8)


def tube(c, look, length, w, end, colours):
    """A loose sleeve, that stops before the arm does."""
    k = cloth(look, colours)
    ink(c, [(-w, 0), (0, -w*.7), (w, 0), (w*1.06, length*end*.6), (w*1.1, length*end), (-w*1.1, length*end), (-w*1.08, length*end*.6)], k.shell, (
        fill([(-w*2, -12), (-w*.2, -12), (-w*.15, length), (-w*2, length)], k.shadow),
        stroke([(w*.45, length*.12), (w*.5, length*end*.7)], k.gleam, 2.)), INK, 2.)


def thigh(c, look, length, near):
    drew.thigh(c, look, length, near)


def shin(c, look, length):
    drew.shin(c, look, length)
    sock = SOCK if look.shell == drew.LOOK.shell else dim(SOCK, .72)
    ink(c, [(-7, length*.62), (7, length*.6), (6.4, length*.8), (6.6, length*1.04), (-6.6, length*1.04), (-6.4, length*.8)], sock, w=1.9)
    for y in (.70, .84):
        c.line([(-5.6, length*y), (5.6, length*y)], SCARF_STRIPE, 2.)


def foot(c, look):
    near = look.shell == drew.LOOK.shell
    shoe, dark = (SHOE, SHOE_DARK) if near else (SHOE_DARK, dim(SHOE_DARK, .78))
    ink(c, [(-10, 10), (-10, -1), (-5, -5), (4, -4), (12, 1), (22, 3), (24, 10)], shoe, (
        fill([(-16, 5), (8, 6), (30, 7), (30, 16), (-16, 16)], dark),
        stroke([(12, 3), (18, 5)], dim(shoe, 1.28), 2.)), INK, 2.)
    c.line([(-10, 10), (24, 10)], INK, 3.6)
    for x in (4, 8):
        c.line([(x-1.6, -2), (x+2, 1.4)], SCARF_STRIPE, 1.5)


def upper(c, look, length):
    tube(c, look, length, 9., 1.06, (COAT, COAT_DARK, COAT_LIGHT))


def fore(c, look, length, near):
    drew.fore(c, look, length, near)
    tube(c, look, length, 8.2, .40, (COAT, COAT_DARK, COAT_LIGHT))


def coat_skirt(c, part, pose, look, P, lean):
    sway = 4*math.sin(pose.a) if pose.row == 'walk' else .8*math.sin(pose.a)
    part('skirt', P(0, 0), 'skirt', skirt, angle=lean*.3+sway-8*pose.dead)


def front_paint(c):
    ink(c, [(-10, -15), (0, -17), (10, -16), (12, -7), (10.6, 2), (11, 7), (5, 12), (1, 10.6), (-4, 13), (-10, 8), (-9, 2), (-12.4, -5)],
        SKIN, (), None, 0.)
    for a, b in (((10, -10), (14, -11)), ((-9, 5), (-13, 6.4)), ((-3, 11), (-4, 16)), ((4, 11), (4.6, 14.6)), ((9, 5), (12.6, 6))):
        c.line([a, b], SKIN, 2.4)


def front_cap(c):
    ink(c, [(-20, -20), (-18, -32), (-7, -39), (7, -39), (18, -32), (20, -20), (0, -22)], CAP, (
        fill([(-30, -44), (-12, -44), (-13, -10), (-30, -10)], CAP_DARK),
        stroke([(-4, -34), (5, -34.4), (12, -30)], CAP_LIGHT, 2.4)), INK, 2.)
    ink(c, [(-17, -21), (0, -25), (17, -21), (18.6, -15.6), (9, -17), (0, -17.6), (-9, -17), (-18.6, -15.6)], CAP_DARK, w=1.8)
    c.oval((0, -39.4), 2.6, 1.7, CAP_DARK, INK, 1.2)


def front_face(c, look, pose):
    drew.front_face(c, look, pose, paint=front_paint, hat=front_cap)
    # One side of the drawn moustache is higher than the other.
    lift = 1.2*pose.talking
    for pts in (((0, 6.2), (-5, 8.4), (-11, 4.8)), ((0, 6.2), (5, 7.4), (11.4, 3)), ((-1, 7.4), (-6, 8.8), (-10, 6.6)),
                ((1, 7.2), (6, 7.6), (10.4, 5))):
        c.spline_line([(x, y-lift) for x, y in pts], drew.CHARCOAL, 1.7, steps=5)


def front_body(c, look):
    ink(c, [(-22, -62), (-10, -76), (10, -76), (22, -62), (22, -34), (21, -3), (-21, -3), (-22, -34)], COAT, (
        fill([(-34, -84), (-13, -84), (-13, 6), (-34, 6)], COAT_DARK),
        stroke([(14, -62), (15.6, -36)], COAT_LIGHT, 2.6)), INK, 2.2)
    c.spline_line([(3, -70), (3, -40), (3, -3)], INK, 1.8, steps=6)
    for y in (-46, -33, -20):
        c.disk((-2.4, y), 2.3, '#e9d7ae', INK, 1.3)
    ink(c, [(-14, -72), (-13, -80), (0, -84), (13, -80), (14, -72), (0, -65)], SCARF, (
        fill([(-20, -74), (0, -69), (20, -74), (20, -60), (-20, -60)], dim(SCARF, .76)),
        stroke([(-6, -86), (-5, -64)], SCARF_STRIPE, 2.6), stroke([(6, -86), (5, -64)], SCARF_STRIPE, 2.6)), INK, 2.)
    ink(c, [(4, -71), (12.6, -71), (15, -54), (14, -42), (5.6, -42), (6, -56)], SCARF, (
        stroke([(0, -56), (20, -57)], SCARF_STRIPE, 2.6), stroke([(0, -48), (20, -49)], SCARF_STRIPE, 2.6)), INK, 1.9)


def front_skirt(c):
    ink(c, [(-21, -5), (21, -5), (24, 12), (25, 27), (0, 30), (-25, 27), (-24, 12)], COAT, (
        fill([(-36, -10), (-14, -10), (-16, 40), (-36, 40)], COAT_DARK),
        stroke([(16, 0), (18, 19)], COAT_LIGHT, 2.4)), INK, 2.2)
    c.line([(3, -5), (3, 29)], INK, 1.8)
    c.line([(-13, 10), (-17, -11)], INK, 9.); c.line([(-13, 10), (-17, -11)], drew.PAPER, 6.)
    c.oval((-17, -11), 3.6, 2.1, '#e4d9c4', INK, 1.3)
    for s in (-1, 1):
        ink(c, [(7*s, 4), (20*s, 5), (21*s, 17), (14*s, 20), (7*s, 17)], COAT if s > 0 else COAT_DARK, (
            stroke([(10*s, 7.8), (17.6*s, 8.4)], COAT_LIGHT, 1.8),), INK, 1.8)


def front_foot(c, look):
    ink(c, [(-10, 10), (-10.6, 2), (-5.4, -5), (5.4, -5), (10.6, 2), (10, 10)], SHOE, (
        fill([(-16, 5), (16, 5), (16, 16), (-16, 16)], SHOE_DARK),), INK, 2.)
    c.line([(-10, 10), (10, 10)], INK, 3.6)
    c.line([(-3, -2), (3, 1)], SCARF_STRIPE, 1.5); c.line([(3, -2), (-3, 1)], SCARF_STRIPE, 1.5)


ACTOR_METADATA = metadata(
    TARGET_NAME, 'npc_art_drew_disguised', 'Drew (in disguise)', ['robot', 'android', 'artist', 'disguise'],
    'Drew, the android artist of the Picture Palace, in a disguise that deceives nobody: a face half painted by hand, a moustache in '
    'pencil, a cap, a scarf, an overcoat with short sleeves, socks and good shoes, and between the coat and the socks two bare metal '
    'legs. The second form of npc_art_ndr115; an original drawing.', 'civic_robot_tool_shove')

ROBOT = Robot(
    target=TARGET_NAME, look=drew.LOOK, leg=74., arm=62., shoulder=(-3., -63.), neck=(3., -78.), head=(5., -103.), stoop=1.5, step=22.,
    art=SimpleNamespace(head=head, neck=neck, body=body, thigh=thigh, shin=shin, foot=foot, upper=upper, fore=fore, hand=drew.hand,
                        before_arm=coat_skirt),
    reach=drew.reach, metadata=ACTOR_METADATA, parents={'sketchbook': 'left_hand', 'skirt': 'torso'},
    front=SimpleNamespace(face=front_face, body=front_body, foot=front_foot, hand=drew.front_hand, reach=drew.front_reach,
                          over=lambda c, part, pose, P: part('skirt', P(0, 0), 'skirt', front_skirt, angle=.8*math.sin(pose.a)),
                          shoulder=20., hip=8.4, stance=11.5, head=-103.))

TARGETS = targets(ROBOT)
