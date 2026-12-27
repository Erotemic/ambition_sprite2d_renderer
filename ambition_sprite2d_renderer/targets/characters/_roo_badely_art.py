"""Roo Badely's wallaroo art on the Pirate Admiral's existing fighter rig.

All points are in the pirate rig's paint coordinates. The hands, feet,
weapon and joints retain the shared rig. The tail and the accessories do
not have attack sockets. The head, coat and tail have their own contours.
"""
from __future__ import annotations

import math
from dataclasses import replace
from typing import NamedTuple

from ...authoring.part_hierarchy import PartPlacement
from ...authoring.rig import ellipse_points
from ...authoring.sheet_build import circle, line, poly, transform
from ...core.measure import body_metrics_for_box

INK = (21, 19, 26, 255)
FUR, FUR_SHADE, FUR_LIGHT = (66, 57, 64, 255), (45, 39, 47, 255), (98, 86, 92, 255)
EAR = (142, 94, 98, 255)
MUZZLE, MUZZLE_SHADE = (176, 170, 168, 255), (140, 134, 136, 255)
#: He is not young: the jaw, the temple and the brows have gone grey.
GREY, GREY_DARK = (134, 128, 132, 255), (104, 97, 104, 255)
SCAR, SCAR_DEEP, SCAR_EDGE = (226, 162, 144, 255), (190, 112, 104, 255), (92, 48, 54, 255)
NAVY, NAVY_LIGHT, NAVY_DARK = (44, 54, 108, 255), (76, 92, 158, 255), (30, 35, 72, 255)
GOLD, GOLD_LIGHT = (232, 176, 54, 255), (255, 222, 127, 255)
RED, RED_DARK, LINING = (190, 44, 48, 255), (124, 28, 40, 255), (88, 22, 34, 255)
IVORY, IVORY_SHADE = (246, 232, 202, 255), (206, 190, 160, 255)
LEATHER, PANTS = (88, 54, 40, 255), (80, 60, 56, 255)
BOOT, BOOT_DARK, BOOT_LIGHT = (134, 82, 46, 255), (84, 48, 32, 255), (178, 116, 66, 255)
STEEL, STEEL_DARK = (216, 226, 238, 255), (142, 158, 184, 255)
GRIP = (86, 48, 34, 255)
ROPE, ROPE_DARK = (214, 184, 132, 255), (150, 112, 68, 255)
MOUTH = (74, 22, 30, 255)


class Dress(NamedTuple):
    """The colours of one of the pirates, for the drawings they share."""
    coat: tuple = NAVY
    cuff: tuple = NAVY_LIGHT
    trim: tuple | None = GOLD
    lining: tuple = RED_DARK
    fold: tuple = NAVY_DARK
    skin: tuple = FUR
    skin_light: tuple = FUR_LIGHT
    pants: tuple = PANTS
    boot: tuple = BOOT
    boot_dark: tuple = BOOT_DARK
    boot_light: tuple = BOOT_LIGHT
    epaulettes: bool = True
    #: How broad he is: the width of a limb.
    width: float = 1.0


ROO = Dress()


def waist_frames(joints):
    hip, chest = joints['hip'], joints['chest']
    pelvis = PartPlacement('pelvis', hip.point, hip.angle)
    return pelvis, PartPlacement('torso', chest.point, chest.angle, pelvis.name)


def curve(start, *segments, steps=10):
    """Sample cubic contours. The same points serve paint and floor placement."""
    out = [start]
    for a, b, end in segments:
        x, y = out[-1]
        for i in range(1, steps + 1):
            t = i / steps
            u = 1 - t
            out.append((u**3*x + 3*u*u*t*a[0] + 3*u*t*t*b[0] + t**3*end[0],
                        u**3*y + 3*u*u*t*a[1] + 3*u*t*t*b[1] + t**3*end[1]))
    return out


# ── the head ──────────────────────────────────────────────────────────────────


_HEAD = curve((-28, -6), ((-32, -22), (-20, -34), (-4, -35)), ((10, -37), (22, -31), (27, -17)), ((33, -12), (42, -9), (50, -4)),
                 ((56, 2), (54, 14), (46, 20)), ((38, 28), (20, 32), (8, 29)), ((2, 32), (-4, 31), (-8, 27)), ((-14, 30), (-19, 26), (-20, 20)), ((-27, 16), (-29, 4), (-28, -6)))


_FRONT_HEAD = curve((-30, -8), ((-33, -24), (-17, -36), (0, -36)),
                    ((18, -36), (32, -24), (30, -8)), ((34, 1), (31, 15), (24, 21)),
                    ((14, 34), (-14, 34), (-24, 21)), ((-32, 15), (-34, 1), (-30, -8)))


_THREEQ_HEAD = curve((-29, -7), ((-32, -24), (-18, -35), (-2, -35)),
                     ((16, -35), (31, -28), (35, -14)), ((40, -8), (44, -3), (45, 3)),
                     ((43, 13), (36, 23), (26, 26)), ((14, 30), (3, 29), (-7, 27)),
                     ((-17, 25), (-26, 18), (-30, 9)), ((-31, 2), (-31, -2), (-29, -7)))


_HAT = curve((-51, -19), ((-43, -33), (-36, -43), (-28, -49)),
             ((-17, -43), (-7, -41), (0, -45)), ((9, -53), (19, -59), (26, -55)),
             ((34, -41), (45, -34), (54, -21)), ((36, -17), (13, -23), (-4, -24)),
             ((-24, -23), (-39, -17), (-51, -19)))


_FRONT_HAT = curve((-49, -20), ((-41, -37), (-31, -45), (-25, -49)),
                   ((-12, -44), (-5, -42), (0, -46)), ((8, -48), (18, -54), (25, -49)),
                   ((36, -42), (43, -31), (49, -20)), ((32, -17), (15, -24), (0, -25)),
                   ((-15, -24), (-32, -17), (-49, -20)))


_THREEQ_HAT = curve((-50, -20), ((-42, -36), (-31, -45), (-21, -48)),
                    ((-10, -43), (-3, -43), (6, -46)), ((16, -50), (28, -49), (39, -38)),
                    ((46, -30), (51, -25), (52, -19)), ((32, -16), (14, -22), (0, -24)),
                    ((-16, -24), (-33, -18), (-50, -20)))


def _placed(points, origin, angle):
    return [transform(pt, origin, angle) for pt in points]


def _view(anim, index, count):
    if anim != 'turnaround' or count < 2:
        return 1.0
    return max(-1., min(1., 2 * index / (count - 1) - 1))


_EAR_OUTER = curve((-10,0), ((-20,-15),(-21,-42),(-10,-51)),
                   ((1,-55),(13,-24),(10,-5)), ((7,5),(-5,7),(-10,0)))


_EAR_INNER = curve((-6,-3), ((-13,-18),(-16,-39),(-10,-43)),
                   ((-3,-40),(6,-20),(5,-5)), ((2,0),(-3,1),(-6,-3)))


_BANDANA_LONG = curve((0,-4), ((-13,-5),(-26,2),(-37,14)),
                      ((-25,12),(-16,10),(-8,7)), ((-4,4),(0,3),(0,-4)))


_BANDANA_SHORT = curve((0,-3), ((-12,2),(-20,14),(-23,27)),
                       ((-13,22),(-6,14),(2,4)), ((5,0),(4,-3),(0,-3)))


def _ear_parts(pose, view):
    # Ear roots move around the skull at a turn, but never change anatomical
    # track identity. Both ears have the same reusable local outline.
    droop = (13 if pose.get('mouth_open',0) >= .6 else 0)
    droop += max(-12., min(12., pose.get('head_tilt',0)*.4))
    droop += max(-10., min(10., pose.get('coat_sway',0)*.25))
    for side in (-1,1):
        near = side == -1 if view >= 0 else side == 1
        root = (side*(18-3*abs(view))-2*view, -31+2*side*view)
        angle = side*12 + view*8 + droop
        # Depth order changes, but the texture does not change with pose.
        yield ('roo_ear_left' if side < 0 else 'roo_ear_right', root, angle,
               _EAR_OUTER, _EAR_INNER, near)


def _bandana_parts(pose, view):
    sway = max(-28., min(28., pose.get('coat_sway',0)*.65))
    # At the front the knot remains behind the skull; when turning it moves
    # to the old/new rear cheek. Local ribbons rotate, rather than warp.
    side = -1 if view < 0 else 1
    root = (-27*view,-8)
    for name, outline, lag in (('roo_head_bandana_long',_BANDANA_LONG,sway),
                                ('roo_head_bandana_short',_BANDANA_SHORT,sway*.6-8)):
        # Fixed left/right artwork variants only at the view change.
        pts = [(side*x,y) for x,y in outline]
        yield name, root, side*lag, pts


def head_bounds(pose):
    """Bounds for the normal view used by the floor and portrait solvers."""
    ears = [(_placed(outline, root, angle), 2)
            for _,root,angle,outline,_,_ in _ear_parts(pose,1.)]
    ribbons = [(_placed(outline, root, angle), 2)
               for _,root,angle,outline in _bandana_parts(pose,1.)]
    return [(_HEAD, 2), *ears, *ribbons], [(_HAT, 2)]


def scar(draw, face, x, side):
    """One old cut from the brow to the cheek. The eye is drawn over it."""
    f = lambda q: [(side*a, b) for a, b in q]
    with face.attach('roo_scar', offset=(x, -8)).scope(draw):
        poly(draw, f([(8, -22), (5, -12), (6, -9), (1, 3), (-1, 10), (-4, 17), (-12, 29), (-9, 17), (-9, 9), (-5, 0), (-4, -6), (0, -15)]), SCAR, SCAR_EDGE, width=2)
        line(draw, f([(1, -8), (-3, 6), (-8, 20)]), SCAR_DEEP, width=2)


def eye(draw, face, name, x, y, w, side, pose, cut):
    f = lambda q: [(side*a*w, b) for a, b in q]; wide = pose.get('wide'); h = 9 if wide else 6; up = -4 if wide else 0
    with face.attach(name, offset=(x, y)).scope(draw):
        if pose.get('x_eyes'): line(draw, f([(-7, -5), (7, 5)]), INK, width=4); line(draw, f([(-7, 5), (7, -5)]), INK, width=4)
        elif pose.get('blink'): line(draw, f(curve((-10, 0), ((-5, 5), (5, 5), (10, 0)))), INK, width=4)
        else:
            poly(draw, f(curve((-10, 1), ((-7, -h+1), (5, -h+2), (11, 1)), ((8, h), (-5, h), (-10, 1)))), IVORY, INK, width=3)
            poly(draw, [(side*4*w+a, b) for a, b in ellipse_points((0, 1), (3.4, 4), samples=16)], INK)
        if not wide and not pose.get('blink'): line(draw, f(curve((-8, h+3), ((-3, h+5.5), (4, h+5), (9, h+1)))), GREY_DARK, width=2)
        # The brow, heavy and low at the nose, gone grey. The cut leaves a gap in it.
        brow = [(-13, -8), (-1, -9.5), (14, -3), (13, 2), (-2, -4.5), (-12, -4)]
        if cut:
            poly(draw, f([(-13, -11+up), (-3, -10+up), (-4, -4.4+up), (-13, -7+up)]), GREY, INK, width=2); poly(draw, f([(4, -9.5+up), (15, -4+up), (14, 1.5+up), (3, -4+up)]), GREY, INK, width=2)
        else: poly(draw, f([(a, b+up) for a, b in brow]), GREY, INK, width=2)


def draw_head(draw, face, pose, anim, index, count):
    """His head: a heavy grey brow, one old scar, and a scowl under the nose."""
    view = _view(anim, index, count)
    if abs(view) < .75: return turned_head(draw, face, pose, view)
    side = -1 if view < 0 else 1; f = lambda s: [(side*x, y) for x, y in s]
    P = lambda s, c, e=None, w=2: poly(draw, f(s), c, e, width=w); L = lambda s, c, w=2: line(draw, f(s), c, width=w)
    for name, root, angle, outline in _bandana_parts(pose, view):
        with face.attach(name, offset=root, degrees=angle).scope(draw): poly(draw, outline, RED, INK, width=4)
    for name, root, angle, outer, inner, near in sorted(_ear_parts(pose, view), key=lambda p: p[-1]):
        with face.attach(name, offset=root, degrees=angle).scope(draw):
            poly(draw, outer, FUR, INK, width=4); poly(draw, inner, EAR)
    with face.scope(draw):
        P(_HEAD, FUR, INK, 4)
        P(curve((17, 0), ((26, -7), (38, -5), (48, -2)), ((54, 4), (51, 14), (44, 18)), ((36, 26), (20, 28), (12, 25)), ((6, 18), (8, 6), (17, 0))), MUZZLE)
        P(curve((13, 22), ((22, 24), (36, 21), (45, 15)), ((40, 24), (24, 29), (12, 25))), MUZZLE_SHADE)
        # Grey has come in along the jaw and the cheek, in tufts, and at the temple.
        P([(-22, 2), (-13, -1), (-6, 6), (1, 7), (-2, 12), (8, 15), (12, 26), (1, 27), (-2, 31), (-7, 25), (-13, 27), (-14, 21), (-21, 20), (-19, 14), (-26, 11), (-21, 8)], GREY)
        L(curve((-15, 8), ((-10, 12), (-7, 15), (-5, 20))), GREY_DARK, 2); L(curve((-6, 12), ((-1, 16), (3, 19), (4, 24))), GREY_DARK, 2)
        P([(-24, -17), (-15, -18), (-17, -13), (-23, -9)], GREY)
        P(curve((36, -5), ((42, -9), (52, -7), (54, 0)), ((54, 6), (47, 8), (42, 5)), ((38, 3), (35, -1), (36, -5))), INK)
        L(curve((42, -4), ((45, -5), (48, -5), (50, -3))), FUR_LIGHT, 3)
        P([(-26, -19), (-17, -29), (16, -28), (27, -20), (12, -22), (-14, -20)], RED, INK, 3)
    scar(draw, face, side*8, side)
    eye(draw, face, 'roo_eye_near', side*8, -8, 1., side, pose, True)
    with face.attach('roo_mouth', offset=(side*17, 13)).scope(draw):
        gape = pose.get('mouth_open', 0); lip = curve((0, 6), ((3, 1), (8, 0), (13, 1)), ((16, 1), (19, 1), (21, 0)), ((25, 3), (30, 3), (34, 1)))
        if gape > .25:
            P(lip+[(25, 7+10*gape), (13, 10+11*gape), (2, 7+7*gape)], MOUTH, INK, 3); P([(5, 2), (25, 2), (23, 6), (7, 6)], IVORY)
            L([(23, -9), (21, 2)], INK, 3)
        else:
            L(lip, INK, 4); L(curve((23, -9), ((21, -6), (21, -3), (21, 0))), INK, 3); L([(9, 7.5), (19, 8)], MUZZLE_SHADE, 3); L(curve((-3, 0), ((-6, 4), (-6, 8), (-3, 12))), GREY_DARK, 3)
    with face.attach('hat', degrees=pose["hat_tilt"]).scope(draw):
        P(_HAT, NAVY, INK, 5)
        P(curve((-49, -20), ((-32, -23), (-19, -33), (0, -34)), ((18, -34), (35, -25), (51, -21)), ((30, -19), (12, -23), (0, -26)), ((-20, -25), (-32, -18), (-49, -20))), NAVY_DARK)
        L([(-46, -22), (-33, -41), (-27, -46), (-10, -41), (0, -45), (25, -53), (34, -40), (49, -23)], GOLD, 6)
        x, y = 8, -37
        L([(x-9, y+4), (x+9, y+12)], IVORY, 4); L([(x+9, y+4), (x-9, y+12)], IVORY, 4)
        P(ellipse_points((x, y), (7.5, 7), samples=18), IVORY); P([(x-4, y+4), (x+4, y+4), (x+3.5, y+9), (x-3.5, y+9)], IVORY)
        for dx in (-3, 3): P(ellipse_points((x+dx, y), (1.9, 2.1), samples=10), INK)


def ears_and_cloth(draw, face, pose, view):
    for name, root, angle, outline in _bandana_parts(pose, view):
        with face.attach(name, offset=root, degrees=angle).scope(draw): poly(draw, outline, RED, INK, width=4)
    for name, root, angle, outer, inner, near in sorted(_ear_parts(pose, view), key=lambda q: q[-1]):
        with face.attach(name, offset=root, degrees=angle).scope(draw): poly(draw, outer, FUR, INK, width=4); poly(draw, inner, EAR)


def turned_head(draw, face, pose, view):
    """The face from the front and at an angle, in the shapes of the profile."""
    front = abs(view) < .25; side = -1 if view < 0 and not front else 1; f = lambda q: [(side*x, y) for x, y in q]
    P = lambda q, c, e=None, w=2: poly(draw, f(q), c, e, width=w)
    ears_and_cloth(draw, face, pose, view); n = 0 if front else 14
    with face.scope(draw):
        P(_FRONT_HEAD if front else _THREEQ_HEAD, FUR, INK, 4)
        for q in ([(-28, 0), (-20, 3), (-15, 14), (-10, 24), (-17, 25), (-22, 18), (-27, 12)], [(28, 0), (20, 3), (15, 14), (10, 24), (17, 25), (22, 18), (27, 12)]): P(q, GREY)
        P(curve((n-17, 9), ((n-15, -3), (n-7, -7), (n, -7)), ((n+8, -7), (n+15, -3), (n+17, 9)), ((n+15, 24), (n+7, 28), (n, 28)), ((n-8, 28), (n-16, 24), (n-17, 9))), MUZZLE)
        P(curve((n-10, -1), ((n-9, -8), (n+9, -8), (n+10, -1)), ((n+8, 7), (n+3, 9), (n, 9)), ((n-4, 9), (n-8, 7), (n-10, -1))), INK)
        P([(-26, -20), (-17, -29), (16, -28), (26, -21), (12, -23), (-14, -22)], RED, INK, 3)
    near, far, w = (-15, 15, .75) if front else (-7, 21, .62)
    scar(draw, face, side*near, side); eye(draw, face, 'roo_eye_near', side*near, -9, .85, side, pose, True); eye(draw, face, 'roo_eye_far', side*far, -9, w, -side, pose, False)
    with face.attach('roo_mouth', offset=(side*n, 18)).scope(draw):
        gape = pose.get('mouth_open', 0); lip = curve((-11, 4), ((-6, -2), (6, -2), (11, 4)))
        if gape > .25: poly(draw, lip+[(7, 5+9*gape), (-7, 5+9*gape)], MOUTH, INK, width=3)
        else: line(draw, lip, INK, width=4); line(draw, [(0, -9), (0, -1)], INK, width=3)
    with face.attach('hat', degrees=0.).scope(draw):
        P(_FRONT_HAT if front else _THREEQ_HAT, NAVY, INK, 5)
        line(draw, f([(-45, -22), (-31, -43), (-24, -46), (-8, -41), (2, -43), (22, -48), (33, -40), (47, -23)]), GOLD, width=6)
        x, y = side*(0 if front else 5), -37
        line(draw, [(x-9, y+4), (x+9, y+12)], IVORY, width=4); line(draw, [(x+9, y+4), (x-9, y+12)], IVORY, width=4)
        poly(draw, ellipse_points((x, y), (7.5, 7), samples=18), IVORY); poly(draw, [(x-4, y+4), (x+4, y+4), (x+3.5, y+9), (x-3.5, y+9)], IVORY)
        for dx in (-3, 3): poly(draw, ellipse_points((x+dx, y), (1.9, 2.1), samples=10), INK)


def draw_neck(draw, chest, head_center, tilt, *, torso):
    """The neck, the open collar, and the red cloth tied under it."""
    base = transform((0, -28), chest, deg=tilt); top = (head_center[0]-3, head_center[1]+20)
    neck = PartPlacement("roo_neck", base, math.degrees(math.atan2(top[1]-base[1], top[0]-base[0])), torso.name)
    with neck.scope(draw): poly(draw, [(-5, -15), (39, -14), (39, 14), (-5, 15)], FUR_SHADE, INK, width=4)
    with PartPlacement("collar", chest, tilt, torso.name).scope(draw):
        for s in (-1, 1): poly(draw, [(s*17, -38), (s*2, -25), (s*7, -9), (s*20, -22)], IVORY, INK, width=3)
        # A tied neck cloth: the knot and two ends that fall.
        poly(draw, [(-4, -20), (-13, 3), (-5, 7), (0, -4)], RED_DARK, INK, width=3)
        poly(draw, [(4, -20), (12, 9), (3, 13), (-3, -8)], RED, INK, width=3)
        poly(draw, ellipse_points((0, -20), (8, 6), samples=16), RED, INK, width=3)
    return neck


# ── the tail ──────────────────────────────────────────────────────────────────


def tail_angle(pose):
    tilt = pose['body_tilt']
    fold = 60 * math.exp(-((abs(tilt)-90)/36)**2)
    # Leaning back on his feet he lifts it: it does not go through the deck.
    lift = max(0., -tilt) * math.exp(-(tilt/40)**2)
    return tilt + pose['coat_sway']*.45 - fold + lift


def _turned_tail_parts(pose, pelvis, view):
    """The tail of the turn: the sections seen from the front and at an angle."""
    # Tail lags the body's turn, with a curved distal follow-through. Normal
    # facing remains the original guard silhouette. No signed-scale tween.
    angle = tail_angle(pose)
    bend = max(-25., min(25., pose['coat_sway']*.6))
    # Discrete projected sections are only selected in the five-view turn.
    # A frontal tail lies behind the body instead of swinging across it.
    v = abs(view)
    side = -1 if view < 0 else 1
    if v < .25:
        root=curve((-10,-10),((-23,-3),(-27,13),(-25,28)),
                   ((-26,40),(-12,43),(-9,31)),((-7,19),(-2,9),(-2,0)),
                   ((-1,-8),(-4,-11),(-10,-10)))
        tip=curve((4,-8),((-5,-4),(-14,1),(-22,1)),
                  ((-22,10),(-9,16),(1,11)),((8,8),(9,-3),(4,-8)))
        joint0=(-19,30)
    else:
        root=curve((-10,-10),((-28,-8),(-35,10),(-44,28)),
                   ((-54,40),(-50,50),(-40,51)),((-24,45),(-15,24),(-7,15)),
                   ((1,5),(-2,-6),(-10,-10)))
        tip=curve((7,-9),((-4,-6),(-17,1),(-33,-7)),
                  ((-37,-10),(-40,-12),(-40,-12)),((-35,6),(-20,13),(-6,13)),
                  ((8,12),(13,0),(7,-9)))
        joint0=(-42,39)
    # Reflect the *local* drawings only at an authored view change. There
    # is never an interpolated signed scale or affine warp of a sprite.
    root=[(side*x,y) for x,y in root]
    tip=[(side*x,y) for x,y in tip]
    base = PartPlacement('roo_tail_root', pelvis.at, angle, pelvis.name)
    end = base.attach('roo_tail_tip', offset=(side*joint0[0], joint0[1]), degrees=side*bend)
    return [(end, tip), (base, root)]


def tail_shape(mid, half):
    """The outline round a middle line, and its two sides."""
    up, low = [], []
    for i, (x, y) in enumerate(mid):
        a, b = mid[max(0, i-1)], mid[min(len(mid)-1, i+1)]
        dx, dy = b[0]-a[0], b[1]-a[1]; n = math.hypot(dx, dy) or 1
        w = half(i/(len(mid)-1)); up.append((x-dy/n*w, y+dx/n*w)); low.append((x+dy/n*w, y-dx/n*w))
    return up, low


_mid_root = curve((4, -2), ((-20, 0), (-40, 22), (-60, 38)), steps=14)


_mid_tip = curve((0, 0), ((-16, 11), (-40, 12), (-66, -14)), steps=14)


ROOT = tail_shape(_mid_root, lambda t: 19-5.5*t)


TIP = tail_shape(_mid_tip, lambda t: 13.5*(1-t**1.7)+1.2)


def tail_parts(pose, pelvis, view=1.):
    if abs(view) < .75: return _turned_tail_parts(pose, pelvis, view)
    side = -1 if view < 0 else 1; f = lambda s: [(side*x, y) for x, y in s]
    bend = max(-25., min(25., pose['coat_sway']*.6))
    base = PartPlacement('roo_tail_root', pelvis.at, tail_angle(pose), pelvis.name)
    end = base.attach('roo_tail_tip', offset=(side*-60, 38), degrees=side*bend)
    return [(end, f(TIP[0]+TIP[1][::-1])), (base, f(ROOT[0]+ROOT[1][::-1]))]


def draw_tail(draw, pelvis, pose, view=1.):
    if abs(view) < .75:
        for part, outline in tail_parts(pose, pelvis, view):
            with part.scope(draw): poly(draw, outline, FUR, INK, width=4)
        return
    side = -1 if view < 0 else 1; f = lambda s: [(side*x, y) for x, y in s]
    (end, tip), (base, root) = tail_parts(pose, pelvis, view)
    # Ink of both parts first, then the fur of both: no line crosses the joint.
    with base.scope(draw):
        poly(draw, root, INK, INK, width=8); circle(draw, (side*-60, 38), 17.5, INK)
    with end.scope(draw):
        poly(draw, tip, INK, INK, width=8); poly(draw, tip, FUR); circle(draw, (0, 0), 13.5, FUR)
        poly(draw, f(TIP[0]+_mid_tip[::-1]), FUR_SHADE)
    with replace(base, name='roo_tail_fur').scope(draw):
        poly(draw, root, FUR); circle(draw, (side*-60, 38), 13.5, FUR)
        poly(draw, f(ROOT[0]+_mid_root[::-1]), FUR_SHADE)


# ── the limbs, the boots and the cutlass ──────────────────────────────────────


def draw_limb(draw, name, root, joint, end, *, parent=None, boot=False, dress=ROO, hand="open"):
    """An arm or a leg in two rigid parts. The far one is the colour of the near
    one: he is flat cloth and ink, and the ink is what parts them."""
    arm = 'arm' in name
    w0, w1, w2 = (29, 26, 25) if arm else (35, 29, 24); k = dress.width; w0, w1, w2 = w0*k, w1*k, w2*k
    fill = dress.coat if arm else dress.pants
    owner = parent
    for bone, a, b, wa, wb in (("upper", root, joint, w0, w1), ("lower", joint, end, w1, w2)):
        n = round(math.hypot(b[0]-a[0], b[1]-a[1]), 2); deg = math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))
        ha, hb = wa/2, wb/2; part = PartPlacement(f"{name}_{bone}", a, deg, owner); owner = part.name
        with part.scope(draw):
            if bone == "upper" or not arm: circle(draw, (0, 0), ha+2, fill, INK, width=4) if bone == "upper" else None
            if arm or bone == "upper": circle(draw, (n, 0), hb+2, fill, INK, width=4)
            poly(draw, [(0, -ha), (n, -hb), (n, hb), (0, ha)], fill)
            e = n-10 if boot and bone == "lower" else n  # not out under the sole
            line(draw, [(0, -ha), (e, -hb)], INK, width=4); line(draw, [(0, ha), (e, hb)], INK, width=4)
            if dress.epaulettes and arm and bone == "upper":
                # The epaulette caps the shoulder and turns with the arm.
                for y in (-13, -6.5, 0, 6.5, 13): poly(draw, [(4, y-3), (17, y-2.4), (17, y+2.4), (4, y+3)], GOLD, INK, width=2)
                poly(draw, curve((7, -19), ((-6, -21), (-19, -13), (-19, 0)), ((-19, 13), (-6, 21), (7, 19))), GOLD, INK, width=4)
                line(draw, curve((1, -13), ((-8, -13), (-13, -7), (-13, 1))), GOLD_LIGHT, width=4)
            if arm and bone == "lower":
                paw(draw, n+5, dress, hand) if name == 'back_arm' and hand != "none" else None
                poly(draw, [(n-6, -hb-1), (n+5, -hb+2), (n+5, hb-2), (n-6, hb+1)], IVORY, INK, width=3)
                poly(draw, [(n-23, -hb-3), (n-5, -hb-5), (n-5, hb+5), (n-23, hb+3)], dress.cuff, INK, width=4)
                if dress.trim: poly(draw, [(n-9, -hb-3), (n-5.5, -hb-3), (n-5.5, hb+3), (n-9, hb+3)], dress.trim)
            if boot and bone == "lower":
                poly(draw, [(n-24, -14), (n-6, -14), (n+1, -8), (n+1, 8), (n-6, 14), (n-24, 14)], dress.boot)
                poly(draw, [(n-20, 5), (n-4, 5), (n-4, 11), (n-8, 13), (n-20, 13)], dress.boot_dark)
                for y in (-14, 14): line(draw, [(n-24, y), (n-8, y)], INK, width=4)
                poly(draw, curve((n-34, -hb-6), ((n-28, -hb-8), (n-22, -hb-7), (n-17, -hb-5)), ((n-20, -4), (n-20, 4), (n-17, hb+5)), ((n-24, hb+7), (n-30, hb+7), (n-34, hb+6)), ((n-37, 4), (n-37, -4), (n-34, -hb-6))), dress.boot_light, INK, width=4)
    return part


def draw_seat(draw, pelvis, dress=ROO):
    """The seat of the trousers, between the legs. No ink round it: the legs'."""
    with pelvis.scope(draw):
        poly(draw, [(-27, -20), (27, -20), (25, 2), (9, 13), (0, 17), (-9, 13), (-25, 2)], dress.pants)
        line(draw, [(0, 6), (0, 17)], INK, width=3)


def paw(draw, x, dress=ROO, hand="open"):
    """An open hand at the end of the arm, fingers on along it, or one that
    points: the first finger out and the others shut."""
    if hand == "point":
        poly(draw, curve((x+8, -11), ((x+20, -13), (x+30, -12), (x+36, -9)), ((x+39, -6), (x+37, -3), (x+34, -3)), ((x+24, -2), (x+14, -2), (x+8, -2))), dress.skin, INK, width=4)
        poly(draw, curve((x-3, -10), ((x+6, -13), (x+17, -11), (x+18, -4)), ((x+19, 4), (x+15, 11), (x+7, 11)), ((x+2, 11), (x-3, 9), (x-3, 9))), dress.skin, INK, width=4)
        for y in (-2, 4): line(draw, [(x+9, y), (x+16, y+.5)], INK, width=2)
        return
    poly(draw, [(x+1, -5), (x+5, -14), (x+14, -15), (x+13, -5)], dress.skin, INK, width=3)
    poly(draw, curve((x-3, -10), ((x+8, -13), (x+22, -11), (x+23, -4)), ((x+25, 4), (x+18, 10), (x+8, 10)), ((x+2, 10), (x-3, 9), (x-3, 9))), dress.skin, INK, width=4)
    for y in (-4, 2): line(draw, [(x+13, y), (x+21, y+.5)], INK, width=2)




def draw_boot(draw, boot, dress=ROO):
    """The foot, round the ankle that the shaft comes into."""
    with boot.scope(draw):
        heel = [(-14, -12), (-15, -4), (-16, 7)]
        toe = [(34, 7)]+curve((34, 7), ((37, -1), (31, -8), (23, -9)), ((19, -10), (15, -12), (14, -15)))
        poly(draw, heel+toe, dress.boot); circle(draw, (0, -6), 12, dress.boot)
        poly(draw, [(-16, 2.5), (34.5, 2.5), (34, 7.5), (-16, 7.5)], dress.boot_dark)
        line(draw, heel, INK, width=4); line(draw, toe, INK, width=4); line(draw, [(-16, 7), (34, 7)], INK, width=3)
        line(draw, curve((21, -4), ((25, -5), (29, -2), (30, 0))), dress.boot_light, width=4)


def draw_fist(draw, dress=ROO):
    """A hand shut round a grip along x."""
    # The fist: the back of the hand to us, the thumb along to the guard.
    poly(draw, curve((-15, -8), ((-10, -13), (2, -13), (7, -9)), ((9, -2), (9, 8), (6, 12)), ((-2, 15), (-11, 14), (-15, 10)), ((-18, 4), (-18, -3), (-15, -8))), dress.skin, INK, width=4)
    for x in (-9.5, -4, 1.5): line(draw, [(x, 4), (x-.5, 11.5)], INK, width=2)
    poly(draw, curve((-6, -8), ((0, -12), (8, -10), (10, -5)), ((8, -1), (0, -2), (-6, -4))), dress.skin_light, INK, width=2)


def draw_sword(draw, sword, length, bend=0.0, dress=ROO):
    """A cutlass: a broad curved blade, a brass bow over the knuckles, and the fist round the grip."""
    def spine(t):
        return 13+(length-13)*t, bend*t*t
    back, edge = [], []
    for i in range(13):
        t = i/12; x, y = spine(t); half = 6+4.5*t if t <= .72 else 9.24*(1-(t-.72)/.28)**.7
        back.append((x, y-half*(.7 if t < .72 else .7+.5*(t-.72)/.28))); edge.append((x, y+half*1.15))
    with sword.scope(draw):
        poly(draw, back+edge[::-1], STEEL, INK, width=4)
        poly(draw, [((a[0]+b[0])/2, a[1]*.35+b[1]*.65) for a, b in zip(back, edge)][:-1]+edge[::-1][1:], STEEL_DARK)
        line(draw, [(x+1, y+3.4) for x, y in back[1:9]], (255, 255, 255, 255), width=2)
        poly(draw, [(-20, -4), (9, -4), (9, 4), (-20, 4)], GRIP, INK, width=3)
        draw_fist(draw, dress)
        bow = curve((11, 9), ((6, 23), (-17, 24), (-21, 3)))
        line(draw, bow, INK, width=8); line(draw, bow, GOLD, width=4)
        circle(draw, (-21, 0), 5.5, GOLD, INK, width=3)
        poly(draw, [(8, -13), (14, -12), (14, 13), (8, 14)], GOLD, INK, width=3)


# ── the coat ──────────────────────────────────────────────────────────────────


def draw_torso(draw, torso, look):
    """The coat open over the shirt, the sash, the belt and its buckle."""
    b = look.build
    with torso.scope(draw):
        poly(draw, curve((-36*b, -10), ((-36*b, -24), (-28*b, -31), (-18*b, -31)), ((-6, -33), (8, -33), (18*b, -31)), ((29*b, -31), (36*b, -23), (36*b, -8)),
                         ((36*b, 12), (32*b, 26), (35*b, 48)), ((14, 54), (-16, 54), (-36*b, 48)), ((-33*b, 26), (-37*b, 12), (-36*b, -10))), NAVY, INK, width=5)
        poly(draw, [(-14, -27), (16, -27), (13, 36), (-11, 36)], IVORY, INK, width=3)
        for y in (2, 13, 24): line(draw, [(-5, y), (7, y+1)], IVORY_SHADE, width=2)
        poly(draw, curve((-12, -29), ((-8, -10), (-7, 14), (-12, 36)), ((-20, 28), (-28, 12), (-31, -6)), ((-30, -18), (-24, -26), (-12, -29))), NAVY_LIGHT, INK, width=4)
        poly(draw, curve((14, -29), ((11, -10), (9, 14), (14, 36)), ((22, 28), (28, 12), (31, -6)), ((30, -18), (25, -26), (14, -29))), NAVY_LIGHT, INK, width=4)
        line(draw, curve((-14, -22), ((-10, -8), (-10, 12), (-14, 30))), GOLD, width=4)
        line(draw, curve((16, -22), ((13, -8), (12, 12), (16, 30))), GOLD, width=4)
        for x, y in ((-23, -4), (-20, 13), (25, -4), (22, 13)): circle(draw, (x, y), 3.6, GOLD, INK, width=2)
        # The sash round the waist, and the belt over it.
        poly(draw, [(-36*b, 31), (34*b, 31), (37*b, 54), (-39*b, 54)], RED, INK, width=4)
        poly(draw, [(-37*b, 38), (35*b, 38), (36.5*b, 49), (-38.5*b, 49)], LEATHER, INK, width=3)
        poly(draw, [(-11, 33), (11, 33), (11, 54), (-11, 54)], GOLD, INK, width=3)
        poly(draw, [(-5, 39), (5, 39), (5, 48), (-5, 48)], LEATHER, INK, width=2)


JOIN = 24.


def edge(y, side):
    """The outer (-1) and the open front (1) edge of a coat front, y from the belt."""
    return -19.-(y+10)*.11 if side < 0 else 17.+(y+10)*.085


def front_shape(y0, y1, drop, off):
    q = [(edge(y0, -1), y0-off), (edge(y1, -1), y1-off)]
    return q+curve(q[-1], ((-12, y1+drop-off), (8, y1+drop-off), (edge(y1, 1), y1-off)))[1:]+[(edge(y0, 1), y0-off)]


UPPER = front_shape(-10, 32, 3, 0); HEM = front_shape(12, 55, 9, JOIN)


def coat_parts(pose, torso, b):
    tilt = torso.degrees; sway = max(-40., min(40., pose['coat_sway'])); lean = math.sin(math.radians(tilt))
    hang = max(-22., min(22., .28*sway-12.*lean)); bend = max(-23., min(23., .52*sway-7.*lean)); parts = []
    for side, suffix in ((-1, 'left'), (1, 'right')):
        root = torso.attach('coat_tail_'+suffix, offset=(side*22*b, 50.), degrees=hang); root = replace(root, degrees=root.degrees-side*3)
        m = lambda pts: [(-side*x, y) for x, y in pts]
        hem = root.attach('coat_hem_'+suffix, offset=(0, JOIN), degrees=bend*(.9 if side < 0 else 1.))
        parts += [(root, m(UPPER)), (hem, m(HEM))]
    back = torso.attach('roo_sash_tail', offset=(0, 48.), degrees=hang*.9)
    parts.append((back, [(-34*b, 0), (34*b, 0), (40*b, 52), (-44*b, 52)]))
    return parts


def tone_down(color):
    return tuple(round(c * .7) for c in color[:3]) + (255,)


def draw_coat_panel(draw, parts, side, dress=ROO):
    if side < 0:
        # Behind both legs: the lining.
        part, outline = parts[-1]
        with part.scope(draw): poly(draw, outline, dress.lining, INK, width=4); poly(draw, [(-16, 0), (16, 0), (20, 52), (-20, 52)], tone_down(dress.lining))
        return
    for sd, suffix in ((-1, 'left'), (1, 'right')):
        base, m = dress.coat, lambda p: [(-sd*x, y) for x, y in p]
        (root, _), (hem, _) = [q for q in parts if q[0].name.endswith(suffix)]
        # In the shapes -x is the outer side of the coat, +x the open front.
        def edges(y0, y1, off):
            for sd2 in (-1, 1): line(draw, m([(edge(y0, sd2), y0-off), (edge(y1, sd2), y1-off)]), INK, width=4)
            if dress.trim: line(draw, m([(edge(y0, 1)-4.5, y0-off), (edge(y1, 1)-4.5, y1-off)]), dress.trim, width=4)
        with hem.scope(draw):
            poly(draw, m(HEM), base); edges(14, 53, JOIN)
            low = curve((edge(55, -1), 55-JOIN), ((-12, 64-JOIN), (8, 64-JOIN), (edge(55, 1), 55-JOIN)))
            if dress.trim: poly(draw, m([(x, y-7) for x, y in low]+low[::-1]), dress.trim)
            line(draw, m(low), INK, width=4)
            for sd2 in (-1, 1): line(draw, m([(edge(46, sd2), 46-JOIN), (edge(55, sd2), 55-JOIN)]), INK, width=4)
            line(draw, m([(-9, 30-JOIN), (-11, 46-JOIN)]), dress.fold, width=3)
        with root.scope(draw):
            poly(draw, m([(edge(-10, -1), -10), (edge(27, -1), 27), (edge(27, 1), 27), (edge(-10, 1), -10)]), base); edges(-10, 29, 0)


# ── the belt ──────────────────────────────────────────────────────────────────


def gear_frames(pelvis, coat_sway):
    sway = max(-36., min(36., coat_sway*.85))
    return pelvis.attach('roo_watch', offset=(25, -22), degrees=sway), pelvis.attach('roo_string', offset=(-25, -22), degrees=sway*.65)


def draw_gear(draw, pelvis, coat_sway):
    """Each thing hangs from its own loop on the belt."""
    watch, coil = gear_frames(pelvis, coat_sway)
    with watch.scope(draw):
        line(draw, [(0, 0), (0, 14)], INK, width=7); line(draw, [(0, 0), (0, 14)], GOLD, width=3)
        circle(draw, (0, 15), 3.5, GOLD, INK, width=2); circle(draw, (0, 28), 11.5, GOLD, INK, width=3); circle(draw, (0, 28), 7.5, IVORY)
        line(draw, [(0, 23.5), (0, 28), (3.6, 30)], INK, width=2)
        poly(draw, [(-4, -9), (4, -9), (4, 4), (-4, 4)], LEATHER, INK, width=3)
    with coil.scope(draw):
        for dx, rx in ((-3, 9), (3, 9)):
            ring = ellipse_points((dx, 18), (rx, 16), samples=24); ring.append(ring[0])
            line(draw, ring, INK, width=8); line(draw, ring, ROPE, width=4)
        poly(draw, [(-7, 1), (7, 1), (7, 9), (-7, 9)], ROPE_DARK, INK, width=2)
        poly(draw, [(-4, -9), (4, -9), (4, 4), (-4, 4)], LEATHER, INK, width=3)


#: His body in the 224 x 164 frame: the coat from side to side, the hat to the
#: soles. ⛔ Not the arms, the cutlass, the tail or the ears: a box that held
#: the sword arm was twice as wide as he is and stood in front of him, so he
#: bumped into things with his sword (Jon, 2026-12-27).
BODY_BOX = (84, 35, 126, 149)


def body_metrics(w, h):
    """The body the game collides, and the point between his feet he turns on."""
    x0, y0, x1, y1 = BODY_BOX
    return body_metrics_for_box((round(x0 * w / 224), round(y0 * h / 164),
                                 round(x1 * w / 224), round(y1 * h / 164)), w, h)
