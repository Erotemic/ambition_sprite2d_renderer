"""The Wizard of Odds: a probability magician with a die in his staff."""
from __future__ import annotations

import math

from ...authoring.part_hierarchy import PartPlacement
from . import _person_rig as R
from ._person_rig import Build, MountedStamp, Person, loop, shot
from ._ai_era_kit import OUTLINE, WHITE, lerp
from ._round_looks import round_preview

TARGET_NAME = "wizard_of_odds"
DISPLAY_NAME = "The Wizard of Odds"

ROBE = (51, 64, 104, 255)
ROBE_DARK = (29, 35, 68, 255)
ROBE_LIGHT = (82, 102, 145, 255)
HAT = (61, 48, 102, 255)
HAT_DARK = (33, 28, 62, 255)
HAT_LIGHT = (100, 81, 147, 255)
TEAL = (40, 117, 115, 255)
TEAL_DARK = (25, 72, 81, 255)
TEAL_LIGHT = (107, 192, 169, 255)
GOLD = (230, 188, 92, 255)
GOLD_DARK = (142, 91, 51, 255)
CREAM = (255, 231, 169, 255)
SKIN = (220, 169, 124, 255)
SKIN_SHADE = (181, 122, 91, 255)
SKIN_DEEP = (132, 77, 68, 255)
HAIR = (222, 220, 209, 255)
HAIR_DARK = (152, 161, 176, 255)
INK = (35, 31, 49, 255)
BOOT = (68, 47, 62, 255)
BOOT_DARK = (36, 31, 49, 255)
WOOD = (109, 69, 56, 255)
WOOD_DARK = (65, 42, 42, 255)

BUILD = Build(hip_up=46.0, thigh=22.5, shin=22.0, neck=(1.0, -35.5),
              upper=18.8, fore=17.6, near_shoulder=(-6.0, -30.9),
              far_shoulder=(6.6, -30.5), near_hip=(-3.8, 0.0), far_hip=(3.8, 0.0),
              head_up=(1.5, -11.8), height=105.0, half_width=(13.5, 14.0))
class OddsPerson(Person):
    def sockets(self):
        sockets = super().sockets()
        # The hat extends above the head collision bounds.
        sockets["speech_bubble"]["point"]["y"] = self.ground - self.b.hip_up + self.b.neck[1] + self.b.head_up[1] - 52.
        return sockets


X = OddsPerson(TARGET_NAME, BUILD, frame=(248, 208), ground=190., cx=114., supersample=3)
K = X.K
P = X.P
TOP = BUILD.neck[1] - 2.
HEM = 32.


def poly(d, points, fill, outline=None, width=1.):
    K.poly(d, [K.at(*p) for p in points], fill, outline, width)


def line(d, points, fill, width=1.):
    K.line(d, [K.at(*p) for p in points], fill, width)


def oval(d, x, y, rx, ry, fill, outline=None, width=1.):
    K.oval(d, K.at(x, y), rx, ry, fill, outline, width)


def _distribution(d, x, y, scale):
    # The emblem is a normal density curve, not a set of random pips.
    pts = [(x + scale * t, y - scale * 1.65 * math.exp(-t*t/2))
           for t in (k / 8 for k in range(-20, 21))]
    line(d, [(x - 2.7*scale, y), (x + 2.7*scale, y)], GOLD, .65)
    line(d, pts, CREAM, .75)
    line(d, [(x, y), (x, y - 1.65*scale)], GOLD, .45)


def _robe_detail(d, hb, hf, front=False):
    c = 0. if front else 3.4
    poly(d, [(c-4, TOP), (c+4, TOP), (c+5, -12),
             (c+7+hf*.35, HEM), (c-7-hb*.35, HEM), (c-5, -12)], TEAL_DARK)
    poly(d, [(c-3, TOP), (c+3, TOP), (c+3.5, -12),
             (c+4.8+hf*.3, HEM), (c-4.8-hb*.3, HEM), (c-3.5, -12)], TEAL)
    # Gold cord runs along the front edges of the robe.
    for side, sway in ((-1, hb), (1, hf)):
        line(d, [(c+side*4, TOP), (c+side*4.5, -12),
                 (c+side*(6+sway*.35), HEM)], GOLD, .9)
    poly(d, [(c-9, -12.5), (c+9, -12.5), (c+9, -8.2), (c-9, -8.2)], WOOD_DARK)
    line(d, [(c-9, -12.5), (c+9, -12.5)], GOLD_DARK, .7)
    poly(d, [(c, -14), (c+4, -10.4), (c, -6.8), (c-4, -10.4)], GOLD, OUTLINE, .65)
    poly(d, [(c, -12), (c+2, -10.4), (c, -8.8), (c-2, -10.4)], HAT_DARK)
    _distribution(d, c, 12., 1.5)
    # Pascal's triangle, in small embroidered beads below the density curve.
    for row in range(3):
        for col in range(row+1):
            oval(d, c+(col-row/2)*2.35, 17.+row*2.2, .57, .57, CREAM)
    # Trim at the lower edge of the robe.
    poly(d, [(-30, HEM-4.5), (30, HEM-4.5), (30, HEM+2), (-30, HEM+2)], ROBE_DARK)
    line(d, [(-30, HEM-4.6), (30, HEM-4.6)], GOLD, 1.05)
    for x in (-14, -9, -4, 1, 6, 11, 16):
        poly(d, [(x, HEM-3), (x+1.25, HEM-1.6), (x, HEM-.4), (x-1.25, HEM-1.6)], GOLD_DARK)
    # The folded collar is part of the torso.
    poly(d, [(c-5, TOP-.5), (c-10, TOP+4.5), (c-4, TOP+13), (c, TOP+7)], ROBE_LIGHT)
    poly(d, [(c+5, TOP-.5), (c+9, TOP+4.5), (c+4, TOP+13), (c, TOP+7)], ROBE_DARK)
    line(d, [(c-5, TOP), (c, TOP+7), (c+5, TOP)], GOLD, 1.)
    oval(d, c, TOP+8, 1.8, 1.8, GOLD, OUTLINE, .65)


X.torso = R.make_torso(K, (TARGET_NAME,), ROBE, ROBE_DARK,
                       back=(10., 10.5, 8.8, 13.7), front=(9., 10.5, 9.5, 12.8),
                       top=TOP, hem_y=HEM, shoulders=((-5.8, -30.9), (5.8, -30.5)),
                       shoulder_r=(5.3, 4.4), shade_from=8.1, detail=_robe_detail)
X.front_torso = R.make_front_torso(K, (TARGET_NAME,), ROBE, ROBE_DARK,
                                  [(TOP, 4.4), (TOP+5., 10.2), (-23., 10.3),
                                   (-11., 8.4), (0., 9.5), (HEM, 14.2)],
                                  shoulder=(8., -30.9, 5.0, 4.6),
                                  detail=lambda d: _robe_detail(d, 0, 0, True))


def _hat(front=False):
    # One broad brim and a bent, pointed crown. The band carries no text.
    shift = 0 if front else 1.2
    crown = [(-11+shift, -9), (-9+shift, -19), (-5+shift, -29),
             (1+shift, -41), (9+shift, -44), (5+shift, -35),
             (9+shift, -27), (12+shift, -11)]
    brim = [(-24+shift, -8), (-18+shift, -11.8), (-9+shift, -12.8),
            (10+shift, -12.8), (22+shift, -10.4), (26+shift, -6.9),
            (20+shift, -4.7), (8+shift, -6.4), (-4+shift, -5.5),
            (-17+shift, -4.6)]

    def shape(d):
        poly(d, crown, WHITE)
        poly(d, brim, WHITE)

    def detail(d):
        poly(d, [(1+shift, -40), (9+shift, -44), (5+shift, -35),
                 (9+shift, -27), (12+shift, -11), (4+shift, -12),
                 (2+shift, -24), (-1+shift, -31)], HAT_DARK)
        line(d, [(-8+shift, -19), (-5+shift, -28), (1+shift, -40)], HAT_LIGHT, .9)
        poly(d, [(-10+shift, -16.5), (10+shift, -17), (12+shift, -11), (-11+shift, -10.5)], TEAL_DARK)
        line(d, [(-10+shift, -16.5), (10+shift, -17)], GOLD, .85)
        line(d, [(-11+shift, -11), (12+shift, -11)], GOLD, .85)
        oval(d, 1+shift, -14, 2.7, 2.7, GOLD, OUTLINE, .7)
        poly(d, [(1+shift, -15.8), (2.8+shift, -14), (1+shift, -12.2), (-.8+shift, -14)], TEAL_LIGHT)
        poly(d, brim, HAT, OUTLINE, .65)
        line(d, [(-22+shift, -7.7), (-17+shift, -9.4), (-7+shift, -10.4),
                 (10+shift, -10.5), (22+shift, -7.8)], HAT_LIGHT, .85)
        line(d, [(-21+shift, -7.2), (-17+shift, -5.4), (-4+shift, -6.2),
                 (8+shift, -7.1), (20+shift, -5.4), (24+shift, -6.9)], GOLD_DARK, .75)

    return K.solid(("odds_hat", front), shape, HAT, detail, outline=1.15, rim=.24, shade=.3, shade_colour=HAT_DARK)


def _hair_shape(d):
    oval(d, -4.8, -.2, 5.8, 8.7, WHITE)
    poly(d, [(-5.5, 3), (1, 4.5), (10.4, 6.1), (10.8, 11), (8.4, 16.4),
             (5.8, 22.2), (2.0, 18.6), (-3.7, 12), (-6, 8)], WHITE)


def _hair(d):
    poly(d, [(-16, -14), (-2.8, -14), (-2.4, -7), (-4.5, -3),
             (-4.4, 2), (-2, 6.5), (-6, 10), (-16, 10)], HAIR)
    line(d, [(-7, -5), (-7.9, 2.6), (-6, 6.5)], HAIR_DARK, .6)


def _beard(d, front=False):
    # Keep the mouth above the beard tip for the shared mouth poses.
    if front:
        pts = [(-8.2, 3.2), (-4.8, 5.5), (0, 7.4), (4.8, 5.5), (8.2, 3.2),
               (8.8, 10), (5.6, 17), (0, 22.5), (-5.6, 17), (-8.8, 10)]
        c = 0.
    else:
        pts = [(-5.5, 3), (1, 4.5), (5.8, 7.2), (10.4, 6.1), (10.8, 11),
               (8.4, 16.4), (5.8, 22.2), (2, 18.6), (-3.7, 12), (-6, 8)]
        c = 5.2
    poly(d, pts, HAIR, OUTLINE, .55)
    line(d, [(c-3, 10), (c-2.5, 14), (c, 18.5)], HAIR_DARK, .75)
    line(d, [(c+3, 10.5), (c+2.4, 15), (c+.9, 18)], HAIR_DARK, .75)
    poly(d, [(c-5.2, 6.4), (c-2, 4.8), (c, 5.6), (c+2, 4.8),
             (c+5.1, 6.5), (c+2.7, 7.8), (c, 7), (c-3.1, 7.8)], HAIR, HAIR_DARK, .55)


_head = R.make_head(K, (TARGET_NAME,), SKIN, SKIN_SHADE, SKIN_DEEP,
                    skull=(0., -2.0, 8.5, 9.1), jaw=(2.5, 3.4, 6.1, 7.4),
                    nose=((7.1, -.5), (11, 2.6), (10.4, 4.8), (7.0, 4.9)),
                    ear=(-5.3, .5, 2.1, 3.0), shape=_hair_shape, under=_hair, over=_beard)
_eyes = R.make_eyes(K, (2., -.2), (7.3, -.4), white=WHITE, ink=INK, lid=INK, size=1.0)
_brows = R.make_brows(K, [(-.5, -3.7), (2.0, -4.7), (4.8, -3.8)],
                     [(6.0, -4.2), (7.4, -4.6), (8.8, -3.8)], HAIR, 1.2)
_mouth = R.make_mouth(K, (5.5, 8.2), (108, 52, 56, 255), wide=.85)
X.head_layers = lambda p: [(_head(), "head"), (_eyes(str(p['eyes'])), "eyes"),
                           (_brows(R.brow_mood(p)), "brows"), (_mouth(str(p['mouth'])), "mouth"), (_hat(), "hat")]


def _front_hair_shape(d):
    oval(d, 0, -1., 10.2, 9.2, WHITE)
    poly(d, [(-8.2, 3.2), (-8.8, 10), (-5.6, 17), (0, 22.5), (5.6, 17), (8.8, 10), (8.2, 3.2)], WHITE)


def _front_hair(d):
    for s in (-1, 1):
        poly(d, [(s*6.2, -10), (s*13, -10), (s*13, 8), (s*7.7, 6), (s*6.5, 0)], HAIR)


def _front_face(d):
    _beard(d, True)
    line(d, [(-.4, -.5), (-1.4, 3.1), (0, 4.0), (1.5, 3.1)], SKIN_DEEP, .7)


X.front_head_layers = R.front_face(
    R.make_front_head(K, (TARGET_NAME,), SKIN, SKIN_DEEP, wide=8.4, jaw=6.8,
                      ears=SKIN_SHADE, shape=_front_hair_shape, hair=_front_hair, face=_front_face),
    R.make_front_eyes(K, (TARGET_NAME,), spread=3.5, y=-.2, ink=INK),
    R.make_front_brows(K, (TARGET_NAME,), HAIR, spread=3.5, y=-3.9, width=1.2),
    R.make_front_mouth(K, (TARGET_NAME,), y=8.3, colour=(108, 52, 56, 255), wide=.85),
    extra=((lambda: _hat(True), "hat"),))
X.neck = R.make_neck(K, SKIN_SHADE, 4.6)
X.upper_arm = lambda near: [(0., 1., 5.7, 5.0, ROBE if near else ROBE_DARK)]
X.forearm = lambda near: [(0., 1., 5.0, 6.5, ROBE if near else ROBE_DARK),
                          (.76, .88, 6.25, 6.4, GOLD), (.88, 1., 6.4, 6.5, TEAL_DARK)]
X.thigh = lambda near: [(0., 1., 6., 4.9, ROBE_DARK)]
X.shin = lambda near: [(0., .55, 4.9, 4.5, ROBE_DARK), (.5, 1., 5.1, 4.5, BOOT if near else BOOT_DARK)]
X.hand = R.make_hand(K, SKIN, SKIN_SHADE, SKIN_DEEP, size=.97)
X.shoe = R.make_shoe(K, BOOT, BOOT_DARK, BUILD.ankle_up, long=1.08)
X.front_shoe = R.make_front_shoe(K, BOOT, BOOT_DARK, BUILD.ankle_up)
X.front_span = (8.5, 5.1)
X.articulated_arms = True


# ---- Staff and die --------------------------------------------------------

STAFF_TIP = 43.


def _staff(held):
    # The grip is at the origin. In the held view, the fist covers the gap.
    def shape(d):
        if held:
            K.stroke(d, [K.at(-39, 0), K.at(-3, 0)], WHITE, 2.8)
            K.stroke(d, [K.at(3, 0), K.at(33, 0)], WHITE, 2.8)
        else:
            K.stroke(d, [K.at(-39, 0), K.at(33, 0)], WHITE, 2.8)
        K.stroke(d, [K.at(29, 0), K.at(35, -7), K.at(43, -11), K.at(51, -7)], WHITE, 2.5)
        K.stroke(d, [K.at(29, 0), K.at(35, 7), K.at(43, 11), K.at(51, 7)], WHITE, 2.5)
        oval(d, 52, -7, 1.8, 1.8, WHITE)
        oval(d, 52, 7, 1.8, 1.8, WHITE)
        K.stroke(d, [K.at(-39, 0), K.at(-35.5, 0)], WHITE, 3.3)

    def detail(d):
        line(d, [(-36, -.6), (-5, -.6)], GOLD_DARK, .55)
        line(d, [(5, -.6), (28, -.6)], GOLD_DARK, .55)
        for pos in (-37, -10, 10, 28):
            poly(d, [(pos-1.5, -2.2), (pos+1.5, -2.2), (pos+1.5, 2.2), (pos-1.5, 2.2)], GOLD)
        for sign in (-1, 1):
            K.stroke(d, [K.at(30, 0), K.at(35, 7*sign), K.at(43, 11*sign), K.at(51, 7*sign)], GOLD, 1.5)
            oval(d, 52, 7*sign, 1.8, 1.8, CREAM)

    return K.solid(("odds_staff", held), shape, WOOD, detail, outline=.9, rim=.22, shade=.3, shade_colour=WOOD_DARK)


def _die(face=5):
    # An ivory six-sided die. Pips have fixed face layouts.
    pips = {1: [(0,0)], 2: [(-2,-2),(2,2)], 3: [(-2,-2),(0,0),(2,2)],
            4: [(-2,-2),(2,-2),(-2,2),(2,2)], 5: [(-2,-2),(2,-2),(0,0),(-2,2),(2,2)],
            6: [(-2,-2.7),(2,-2.7),(-2,0),(2,0),(-2,2.7),(2,2.7)]}
    def shape(d):
        K.rrect(d, K.home[0]-5, K.home[1]-5, K.home[0]+5, K.home[1]+5, 1.1, WHITE)
    def detail(d):
        line(d, [(-3.7, 3.7), (3.7, 3.7), (3.7, -3.7)], GOLD_DARK, .75)
        for x, y in pips[face]:
            oval(d, x, y, .86, .86, INK)
    return K.solid(("odds_die", face), shape, CREAM, detail, outline=.9, rim=.3, shade=.25, shade_colour=GOLD_DARK)


HELD = {"idle", "walk", "talk", "interact", "cast", "attack_side", "block", "charge", "taunt", "fight_idle", "fight_walk"}


def _staff_angle(ctx):
    if ctx.anim == "cast":
        u = ctx.u
        return -76. + 54. * math.sin(math.pi * u)**2
    if ctx.anim == "attack_side":
        u = ctx.u
        return -76. + 105. * math.sin(math.pi * u)**2
    if ctx.anim == "charge":
        return -76. + 4. * math.sin(ctx.phase)
    if ctx.anim in ("walk", "fight_walk"):
        return -76. + 5.*math.sin(ctx.phase)
    return -76.


def _staff_parts(ctx):
    if ctx.anim not in HELD:
        # Both hands are available for traversal. Use the back strap.
        return []
    grip = ctx.near_grip
    direction = _staff_angle(ctx)
    p = grip.attach("staff", offset=(3.5, 0.), degrees=direction-grip.degrees)
    face = 5
    if ctx.anim in ("cast", "charge"):
        face = (5, 2, 4, 1, 6, 3)[ctx.i % 6]
    die = p.attach("staff_die", offset=(STAFF_TIP, 0.), degrees=-direction+16.+(360.*ctx.u if ctx.anim == "cast" else 0.))
    return [MountedStamp(_staff(True), p), MountedStamp(_die(face), die)]


def _stowed(ctx):
    if ctx.anim in HELD:
        return []
    at = ctx.trunk(-10., -12.)
    turn = ctx.lean - 112.
    if ctx.anim == "death":
        # The staff drops to a horizontal position as the wizard falls.
        t = min(1., max(0., (ctx.u-.35)/.4))
        at = (lerp(at[0], ctx.hip[0]-6., t), lerp(at[1], ctx.ground-14., t))
        turn = lerp(turn, -180., t)
        p = PartPlacement("staff", at, turn)
    else:
        p = PartPlacement("staff", at, turn, "torso")
    die = p.attach("staff_die", offset=(STAFF_TIP, 0.), degrees=106.)
    return [MountedStamp(_staff(False), p), MountedStamp(_die(), die)]


def _front_staff(ctx):
    p = PartPlacement("staff", (ctx.right_hand[0]+.7, ctx.right_hand[1]+3.), -76., "front_r_hand")
    return [MountedStamp(_staff(True), p), MountedStamp(_die(), p.attach("staff_die", offset=(STAFF_TIP, 0.), degrees=106.))]


def _chance_ray():
    def paint(d):
        line(d, [(0,0),(6,-1),(13,0)], GOLD, 1.1)
        poly(d, [(13,0),(16,-2),(19,0),(16,2)], CREAM, GOLD_DARK, .65)
    return K.piece(("odds_chance_ray",), paint)


def _spell(ctx):
    if ctx.anim != "cast" or not .35 <= ctx.u <= .88:
        return []
    staff = _staff_parts(ctx)[0].placement
    # Branches represent alternatives. Keep them near the staff head.
    tip = staff.point((55., 0.))
    angles = (-38., -9., 23.) if ctx.u < .65 else (-9.,)
    return [(_chance_ray(), tip, f"chance_{k}", angle) for k,angle in enumerate(angles)]


X.effects = _spell
X.layers['back'].append(_stowed)
X.layers['front'].append(_staff_parts)
X.front_effects = _front_staff
X.set_rest(na=(22., 15.), nh="fist", nht=-15., fa=(-2., 24.), fh="soft",
           nf=(-4.5, 0., 0.), ff=(5., 0., 0.))


@X.row
def idle(i, n):
    _, s, c = loop(i,n)
    return P(hip=(0., .25*s), head=(0., .25*s, 1.6*c), eyes="closed" if i==n-2 else "open")


@X.row
def walk(i, n):
    ph, s, c = loop(i,n)
    nf, ff = R.stride(ph, 8., 4.4)
    return P(hip=(0., .6*math.cos(2*ph)), lean=3., na=(21.+2*c, 16.+1.6*s),
             fa=(2.+7*c, 24.), nf=nf, ff=ff, hem=(1.8*abs(c), .8*abs(s)), head=(0.,0.,2*s))


@X.row
def talk(i, n):
    _, s, c = loop(i,n)
    return P(fa=(8.+5*c, 9.-6*max(0,s)), fh="open", head=(0.,0.,2.8*s),
             mouth=("open","smile","big","smile")[i%4], brows=1. if s>0. else 0.)


@X.row
def cast(i,n):
    windup = P(hip=(-2.,2.), lean=-8., na=(9.,3.), fa=(10.,8.), fh="open", brows=-1., eyes="open")
    release = P(hip=(3.,2.), lean=12., na=(23.,1.), fa=(-4.,12.), fh="open", brows=1.,
                mouth="open", nf=(-8.,0.,10.), ff=(9.,0.,0.), hem=(3.,1.))
    return X.keys(shot(i,n), [(0.,P()),(.28,windup),(.55,release),(.8,release),(1.,P())])


@X.row
def attack_side(i,n):
    windup = P(hip=(-2.,2.), lean=-12., na=(0.,4.), brows=-1.)
    strike = P(hip=(3.,3.), lean=15., na=(23.,8.), fa=(-8.,16.), brows=-1., mouth="grit",
               nf=(-9.,0.,12.), ff=(8.,0.,0.))
    return X.keys(shot(i,n), [(0.,P()),(.25,windup),(.53,strike),(.72,strike),(1.,P())])


@X.row
def charge(i,n):
    _, s, c = loop(i,n)
    return P(na=(22.,10.+s), fa=(12.,3.), fh="open", brows=-1., eyes="up", mouth="flat")


@X.row
def block(i,n):
    _, s, _ = loop(i,n)
    return P(hip=(-2.,3.+.4*s), lean=-7., na=(19.,8.), fa=(12.,17.), fh="fist", brows=-1., mouth="flat")


@X.row
def taunt(i,n):
    _, s, c = loop(i,n)
    return P(fa=(13.+3*s, 3.-7*max(0,c)), fh="open", head=(0.,0.,-5*c), brows=1., mouth="smile")


@X.row
def interact(i,n):
    return talk(i,n)


@X.row
def fight_idle(i,n):
    return block(i,n)


@X.row
def fight_walk(i,n):
    return walk(i,n)


@X.front_row
def front(i,n):
    _, s, c = loop(i,n)
    return R.FP(hip=(0.,.25*s), ra=(13.,14.), rh="fist", la=(1.,25.),
                eyes="closed" if i==n-2 else "open", head=(0.,0.,1.5*c))


@X.front_row
def front_talk(i,n):
    _, s, c = loop(i,n)
    return R.FP(ra=(13.,14.), rh="fist", la=(8.+3*c,12.-4*max(0,s)), lh="open",
                mouth=("open","smile","big","smile")[i%4], head=(0.,0.,2*s))


X.rows = [("idle",8,140),("walk",8,100),("run",8,78),("crouch",6,100),
          ("crouch_walk",8,95),("jump",6,90),("fall",6,95),("land_hard",7,84),
          ("hit",5,85),("death",8,100),("talk",8,110),("interact",8,100),
          ("attack_side",10,65),("cast",12,70),("charge",8,90),("block",6,90),
          ("taunt",8,105),("front",8,140),("front_talk",8,110)]
X.additional_tween_rows = ("idle", "cast", "charge", "attack_side", "talk", "front", "front_talk")

ACTOR_METADATA = {
    "actor": {"character_id": "npc_wizard_of_odds", "display_name": DISPLAY_NAME},
    "body": {"body_plan": "HumanoidBiped", "body_kind": "Standard", "mass_class": "Light",
             "traits": ["story", "humanoid", "mathematician", "magical"], "locomotion_hint": "Walk"},
    "capabilities": {"traversal": {"walk": True, "jump": True, "climb": True, "door_access": ["public"]},
                     "interactions": {"talk": True, "open_doors": ["public"]}},
    "brain": {"default_preset": "patrol_peaceful"}, "actions": {"default_preset": "peaceful"},
    "visual": {"default_pose": "idle", "portrait": {"animation": "idle", "frame": 0, "face_guide": {"center": {"x": 119., "y": 97.}, "size": {"w": 22., "h": 29.}, "source_size": {"w": 248., "h": 208.}}}},
    "tags": ["story", "humanoid", "mathematician", "magical"],
    "authoring_description": "A wizard whose magic concerns probability. His robe carries a density curve and Pascal's triangle, and his staff holds a suspended die.",
    "animation_bindings": {key: {"animation": row, "events": []} for key,row in {
        "default":"idle", "locomotion.walk":"walk", "locomotion.run":"run", "traversal.jump":"jump",
        "traversal.fall":"fall", "action.melee.primary":"attack_side", "action.ranged.primary":"cast",
        "action.defense.block":"block", "combat.hurt":"hit", "combat.death":"death",
        "interaction.talk":"talk", "interaction.use":"interact", "emote.taunt":"taunt"}.items()},
    "sockets": X.sockets(),
}
ROWS = X.rows
_render_frame = X.render_frame
render, main, render_canonical = R.entry_points(X, ACTOR_METADATA, DISPLAY_NAME)
TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
__getattr__ = round_preview(__package__, TARGET_NAME)


def render_portraits(out_dir, **opts):
    from ...authoring.portrait import FaceGuide, PortraitClip, render_framed_portrait, write_portrait_sheet

    guide = FaceGuide(119., 97., 22., 29., *X.frame)

    def frame(row, i):
        source = X.render_frame(row, i, 8, native=True)
        # Include the hat and shoulders above the robe.
        return render_framed_portrait(source, guide, view_width=76., center_y=91.)

    idle_frames = tuple(frame("idle", i) for i in range(8))
    talking = tuple(frame("talk", i) for i in range(8))
    return write_portrait_sheet(TARGET_NAME, {
        "default": PortraitClip.loop(idle_frames, 140),
        "portrait": PortraitClip.still(idle_frames[0]),
        "talking": PortraitClip.loop(talking, 110),
    }, out_dir, still_clip="portrait")


if __name__ == '__main__':
    raise SystemExit(main())
