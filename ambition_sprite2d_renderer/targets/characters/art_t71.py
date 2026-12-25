"""T-71: the robot of the Picture Palace that is the old model.

A heavy endoskeleton of gunmetal and chrome, with a square skull, a jaw of
teeth and one red eye in profile. It looks like a weapon and it is a painter
of storms. The brow is worried, the holster on the thigh holds paintbrushes,
and the fingers have blue paint on them. A leather jacket hangs from the
shoulders with its sleeves empty, because T-71 does not understand sleeves.

A parody of the film robot from the future (an original drawing, no
likeness). It is peaceful; in ``attack_side`` it pushes an attacker away with
an open hand. In ``interact`` it paints.
"""
from __future__ import annotations

import math
from types import SimpleNamespace

from ._picture_palace_robots import INK, Look, Robot, blend, dim, metadata, targets
from ._side_view import fill, ink, stroke

TARGET_NAME = 'art_t71'
STORM, OCHRE = '#4f8fd0', '#e6a93c'
LEATHER, LEATHER_DARK, LEATHER_LIGHT, LINING = '#6b4231', '#452920', '#a06b4d', '#93303a'
LOOK = Look('#a9b6c9', '#6a7690', '#eef5ff', '#3c4359', '#59647d')


def piston(c, a, b, w, look):
    c.line([a, b], INK, w+3.2)
    c.line([a, b], look.joint, w)
    m = (a[0]+(b[0]-a[0])*.45, a[1]+(b[1]-a[1])*.45)
    c.line([m, b], look.gleam, w*.55)


def bolt(c, p, r, look):
    c.disk(p, r, look.shell, INK, 1.7); c.disk(p, r*.38, look.joint, None)


def head(c, look, pose):
    talking, power = pose.talking, pose.power
    drop = 4.*talking
    # The jaw, with a hinge at the back.
    ink(c, [(-8, 3+drop*.2), (0, 9+drop*.6), (17, 9+drop), (20, 15+drop), (15, 22+drop), (2, 22+drop), (-8, 14+drop*.4)], look.shell, (
        fill([(-12, 16+drop*.6), (24, 17+drop), (24, 30+drop), (-12, 30+drop)], look.shadow),), INK, 2.1)
    if drop > .4:
        c.poly([(0, 7), (18, 7), (17, 11+drop), (1, 11+drop)], INK, None)
    c.poly([(1, 9.5+drop), (18.5, 9.5+drop), (18, 14.5+drop), (2, 14.5+drop)], '#f6f1e2', INK, 1.2)
    # The skull: a long square brain case, a heavy brow and a cheek.
    ink(c, [(-23, -5), (-22, -18), (-10, -25), (7, -25), (18, -19), (21, -11), (17, -6), (20, 1), (20, 7), (5, 8), (-3, 5), (-15, 6)],
        look.shell, (
            fill([(-30, -4), (-8, -1), (0, 4), (26, 3), (26, 14), (-30, 14)], look.shadow),
            fill([(-30, -30), (-17, -30), (-20, 10), (-30, 10)], look.shadow),
            stroke([(-13, -20), (-3, -22), (8, -21)], look.gleam, 2.8),
        ), INK, 2.3)
    c.poly([(1, 5), (19.5, 5), (18.7, 9.2), (2, 9.2)], '#f6f1e2', INK, 1.2)
    for x in (5, 9, 13, 16.5):
        c.line([(x, 5.6), (x, 9)], INK, 1.); c.line([(x, 10+drop), (x, 14+drop)], INK, 1.)
    c.line([(-13, -24), (-12, -8)], look.joint, 1.3)
    bolt(c, (-9, 2), 5.2, look)
    # The eye: a red lamp far back in a round socket.
    c.oval((10.5, -5.5), 8., 7., '#191420', INK, 1.4)
    red = blend('#3b1a22', '#ff4a3d', power)
    if pose.blink or power < .15:
        c.spline_line([(5, -5.5), (10.5, -3), (16, -5.5)], red, 2.2, steps=5)
    else:
        c.disk((11.5, -5), 5., blend('#191420', '#c22a30', power), None)
        c.disk((11.8, -5), 3.4, red, None)
        c.disk((10.4, -6.6), 1.4, '#ffe3d2', None)
    # The brow plate goes up at the front: a worried look, not an angry one.
    up = 2.5*pose.work+1.5*talking
    ink(c, [(-1, -8), (8, -15-up*.5), (18, -19-up), (20.5, -14-up), (12, -10-up*.5), (3, -5)], look.shell, (
        stroke([(4, -11), (10, -14.5-up*.5), (17, -17-up)], look.gleam, 1.8),), INK, 1.9)


def neck(c, look):
    c.poly([(-9, 12), (9, 10), (7, -16), (-6, -16)], look.joint, INK, 2.)
    piston(c, (-9, 10), (-6, -16), 5.4, look)
    piston(c, (8, 9), (7, -15), 5.4, look)
    c.line([(-1, 9), (1, -15)], '#b3474a', 2.4)


def body(c, look):
    # The spine and the lifting pistons of the waist.
    piston(c, (12, -4), (17, -44), 5., look)
    for k in range(5):
        y = -8-8*k
        ink(c, [(-10, y-4), (3, y-4), (4, y+3), (-9, y+4), (-13, y)], look.shell if k % 2 else look.shadow, w=1.7)
    # The hips.
    ink(c, [(-18, -9), (15, -10), (19, -2), (12, 9), (-9, 10), (-19, 2)], look.accent, (
        fill([(-24, 0), (24, -1), (24, 14), (-24, 14)], look.joint),
        stroke([(-12, -6), (12, -7)], look.shell, 2.2)), INK, 2.2)
    # The barrel of the chest: a deep plate over ribs.
    ink(c, [(-27, -74), (-17, -90), (8, -95), (31, -88), (43, -71), (40, -52), (25, -39), (-9, -38), (-24, -52)], look.accent, (
        fill([(-40, -58), (0, -50), (42, -58), (42, -30), (-40, -30)], look.joint),), INK, 2.4)
    for k, (x0, x1) in enumerate(((3, 39), (1, 34), (-1, 26))):
        y = -60+7*k
        c.spline_line([(x0, y+2), ((x0+x1)/2, y+3), (x1, y)], INK, 6.6, steps=5)
        c.spline_line([(x0, y+2), ((x0+x1)/2, y+3), (x1, y)], look.shell, 3.9, steps=5)
    ink(c, [(-6, -88), (10, -93), (31, -86), (42, -71), (39, -63), (16, -60), (-6, -66)], look.shell, (
        fill([(-10, -70), (16, -67), (46, -72), (46, -54), (-10, -54)], look.shadow),
        stroke([(8, -88), (23, -84), (34, -75)], look.gleam, 3.)), INK, 2.1)
    c.disk((33, -72), 1.8, look.joint, None); c.disk((2, -72), 1.8, look.joint, None)
    # A wipe of paint.
    c.spline_line([(17, -78), (23, -76.5), (29, -78.5)], STORM, 3.2, steps=5)


def bone(c, look, length, w, *, plate=.5):
    """A limb of the skeleton: a dark rod, a chrome piston and a plate."""
    c.line([(0, 0), (0, length)], INK, w*1.25+3.4); c.line([(0, 0), (0, length)], look.joint, w*1.25)
    c.line([(w*.62, length*.2), (w*.45, length*.93)], INK, w*.55+2.6)
    c.line([(w*.62, length*.2), (w*.45, length*.93)], look.gleam, w*.5)
    ink(c, [(-w*.95, length*.06), (0, -w*.3), (w*.95, length*.08), (w*.95, length*plate*.7), (w*.4, length*plate), (-w*.6, length*plate),
            (-w*1.05, length*plate*.6)], look.shell, (
        fill([(-w*2, -9), (-w*.25, -9), (-w*.25, length), (-w*2, length)], look.shadow),
        stroke([(w*.45, length*.14), (w*.45, length*plate*.7)], look.gleam, 1.8)), INK, 2.)


def thigh(c, look, length, near):
    bone(c, look, length, 9., plate=.82)
    bolt(c, (0, 0), 8.4, look)


def shin(c, look, length):
    bone(c, look, length, 7.8, plate=.62)
    bolt(c, (0, 0), 7.6, look)


def foot(c, look):
    ink(c, [(-13, 10), (-12, -1), (-4, -7), (7, -5), (12, 0), (24, 3), (27, 10)], look.accent, (
        fill([(-18, 5), (32, 6), (32, 16), (-18, 16)], look.joint),
        stroke([(-6, -2), (5, -1.5), (12, 3)], look.shell, 2.4)), INK, 2.2)
    c.line([(12, 1), (13, 9)], INK, 1.7); c.line([(19, 3), (20, 9)], INK, 1.7)
    bolt(c, (0, -2), 5., look)


def upper(c, look, length):
    bone(c, look, length, 8., plate=.75)
    bolt(c, (0, 0), 11., look)


def fore(c, look, length, near):
    bone(c, look, length, 7.6, plate=.7)
    bolt(c, (0, 0), 6.6, look)


def brush(c):
    c.line([(0, 15), (0, -15)], INK, 4.6); c.line([(0, 15), (0, -15)], '#c98a4b', 2.4)
    c.line([(0, -13), (0, -19)], INK, 6.); c.line([(0, -13.5), (0, -18.5)], '#dfe6ee', 3.4)
    ink(c, [(-3.8, -19), (-3.6, -25), (.8, -33), (3.6, -25), (3.8, -19)], STORM, (
        fill([(-6, -40), (-.8, -40), (-.8, -10), (-6, -10)], dim(STORM, .75)),), INK, 1.5)


def hand_art(c, look, near):
    # Three thick fingers and a thumb round what it holds.
    ink(c, [(-7, -5), (5, -6), (9, 0), (8, 8), (1, 12), (-6, 9)], look.shell, (
        fill([(-12, 3), (14, 4), (14, 16), (-12, 16)], look.shadow),), INK, 2.)
    for k in range(3):
        c.line([(2, 0+3.6*k), (9.5, -.6+3.6*k)], INK, 5.); c.line([(2.6, 0+3.6*k), (9.2, -.6+3.6*k)], look.gleam if near else look.shell, 2.5)
    if near:
        c.line([(8, -.6), (10, -.6)], STORM, 2.8); c.line([(7.6, 6.6), (9.6, 6.6)], OCHRE, 2.6)


def open_palm(c, look):
    # Flat, with the fingers up: a push, not a punch.
    for k, y in enumerate((-16, -18, -16)):
        c.line([(1+3.*k, -2), (2+3.4*k, y)], INK, 6.4); c.line([(1+3.*k, -2), (2+3.4*k, y)], look.shell, 3.6)
    ink(c, [(-6, -5), (8, -6), (11, 1), (8, 10), (-3, 10), (-7, 4)], look.shell, (
        fill([(-12, 3), (14, 4), (14, 16), (-12, 16)], look.shadow),), INK, 2.)
    c.line([(0, 3), (-6, -8)], INK, 6.); c.line([(0, 3), (-6, -8)], look.shell, 3.2)


def hand(c, part, pose, look, near, at, aim):
    if near:
        sweep = 26*math.sin(2*pose.a)*pose.work if pose.row == 'interact' else 4*math.sin(pose.a)
        part('brush', at, 'brush', brush, angle=38+sweep+60*pose.dead, wide=1. if c.turn > 0 else -1.)
    push = pose.windup+pose.strike > .35 and not near
    part(('right' if near else 'left')+'_hand', at, ('hand', near, push),
         lambda c: open_palm(c, look) if push else hand_art(c, look, near), angle=0. if push else aim*.6,
         wide=1. if c.turn > 0 else -1.)


def reach(pose, near):
    if pose.row == 'attack_side' and not near:
        return .16-.42*pose.windup+.83*pose.strike, .94-.46*pose.windup-.84*pose.strike
    s = math.sin(pose.a+(math.pi if near else 0.))
    if pose.row == 'walk':
        return (.34+.20*s, .74-.06*abs(s)) if near else (.12+.36*s, .93-.08*abs(s))
    if pose.row == 'interact' and near:
        # Broad strokes on a canvas that is before it.
        w = pose.work
        return .46+w*(.36+.10*math.cos(2*pose.a)), .62-w*(.42+.30*math.sin(2*pose.a))
    if pose.row == 'talk' and not near:
        # An open hand that goes toward the heart.
        g = .5-.5*math.cos(pose.a)
        return .16+.50*g, .94-.62*g
    if near:
        return .46-.30*pose.dead-.2*pose.hit, .62+.34*pose.dead+.03*math.sin(pose.a)
    return .16-.1*pose.hit, .94


def holster(c):
    """Brushes on the hip, as another robot carries a gun."""
    for x, tip, col in ((-6.5, -9, STORM), (-1.5, -13, OCHRE), (3.5, -8, '#f4efe4')):
        c.line([(x, 12), (x-.8, tip+5)], INK, 4.2); c.line([(x, 12), (x-.8, tip+5)], '#c98a4b', 2.2)
        ink(c, [(x-2.6, tip+5), (x-1, tip-3), (x+1.6, tip+5)], col, w=1.2)
    c.line([(-10, 24), (10.5, 23)], INK, 4.4); c.line([(-9.5, 24), (10, 23)], LEATHER_LIGHT, 2.)
    ink(c, [(-10.5, 8), (8, 7), (6.4, 26), (1, 32), (-6, 32), (-10, 26)], LEATHER, (
        fill([(-14, 0), (-6, 0), (-6, 38), (-14, 38)], LEATHER_DARK),
        stroke([(-6, 12), (4, 11.4)], LEATHER_LIGHT, 1.7)), INK, 1.8)


def jacket(c):
    """Hung on the shoulders. The origin is the top of the back."""
    ink(c, [(19, -8), (8, -13), (-7, -9), (-16, 3), (-18, 28), (-26, 70), (-30, 92), (-12, 98), (-3, 92), (-3, 50), (5, 24), (20, 8)], LEATHER, (
        fill([(-40, -10), (-12, -4), (-14, 34), (-22, 100), (-40, 100)], LEATHER_DARK),
        fill([(-40, 86), (10, 91), (10, 110), (-40, 110)], LEATHER_DARK),
        stroke([(-8, -5), (4, -9), (13, -6)], LEATHER_LIGHT, 3.)), INK, 2.3)
    # The open edge shows the lining, and a zip.
    ink(c, [(19, 6), (8, 22), (0, 48), (-1, 92), (-7, 95), (-7, 50), (1, 22), (12, 4)], LINING, w=1.6)
    c.spline_line([(18, 8), (7, 25), (-.4, 49), (-1.4, 90)], '#d7dbe4', 1.8, steps=6)
    # The collar, up.
    ink(c, [(7, -12), (16, -20), (26, -13), (24, 3), (15, 11), (12, 0)], LEATHER, (
        stroke([(14, -14), (20, -10), (20, 1)], LEATHER_LIGHT, 2.),), INK, 2.)


def empty_sleeve(c):
    """A sleeve with no arm in it: flat, folded, and open at the cuff."""
    ink(c, [(-9, 0), (0, -5), (9, 1), (10, 22), (6, 34), (9, 50), (7, 60), (-6, 61), (-7, 48), (-10, 35), (-8, 20)], LEATHER, (
        fill([(-16, -4), (-4, -4), (-5, 34), (-2, 66), (-16, 66)], LEATHER_DARK),
        stroke([(4, 5), (5, 20)], LEATHER_LIGHT, 2.4),
        stroke([(-6, 31), (0, 35), (6, 33)], LEATHER_DARK, 2.2)), INK, 2.1)
    c.oval((.6, 60), 6.6, 2.8, INK, INK, 1.4); c.oval((.6, 59.6), 4.4, 1.4, LINING, None)


def over(c, part, pose, look, P, lean):
    part('holster', P(4, -1), 'holster', holster, angle=-6*math.sin(pose.a)*(pose.row == 'walk')-12*pose.dead)
    sway = 5*math.sin(pose.a-.6) if pose.row == 'walk' else 1.2*math.sin(pose.a)
    part('jacket', P(-9, -82), 'jacket', jacket, angle=lean*.35+sway*.5+4*pose.hit)
    part('sleeve', P(-12, -72), 'sleeve', empty_sleeve, angle=4+sway*1.6-14*pose.hit)


ACTOR_METADATA = metadata(
    TARGET_NAME, 'npc_art_t71', 'T-71', ['robot', 'endoskeleton', 'jacket', 'painter'],
    'A heavy gunmetal-and-chrome endoskeleton robot of the Picture Palace in the Art dimension, drawn from the side: a square skull '
    'with a worried brow and a red eye, a deep chest, and a stoop. It paints storms: brushes in a thigh holster, paint on the fingers. '
    'A leather jacket hangs from its shoulders with the sleeves empty. A parody of the old-model robot from the future of the action '
    'films; an original drawing.', 'studio_robot_shove')

ROBOT = Robot(
    target=TARGET_NAME, look=LOOK, leg=76., arm=68., shoulder=(3., -74.), neck=(20., -91.), head=(29., -116.), stoop=5., step=25.,
    art=SimpleNamespace(head=head, neck=neck, body=body, thigh=thigh, shin=shin, foot=foot, upper=upper, fore=fore, hand=hand, over=over),
    reach=reach, metadata=ACTOR_METADATA, parents={'brush': 'right_hand', 'jacket': 'torso', 'sleeve': 'jacket', 'holster': 'torso'})

TARGETS = targets(ROBOT)
