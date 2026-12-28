"""Oiler at full power, in four views: his own head on a huge bare body, a wide belt and ragged trousers.

Units: pixels of his turnaround. His chin is (0, 0), +y is down, the floor is 688, and he faces +x in the three-quarter and side
views. Index 0 is his right side, which is near us; 1 is far. ``Shape`` holds what you change to change him: "smaller biceps" is
``Shape.bicep``. ``VIEWS`` says where his joints and muscles are in each view. The head, cap and pixel shades are those of ``_oiler_v2``.

Local frames: an upper arm, forearm and fist hang along +y from their joint; a thigh and shin run along +x from their joint, as in
``segment``. ``o`` is the side of the limb that is away from the body: -1 or 1.
"""
import math
from dataclasses import dataclass, field
from types import SimpleNamespace

from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, c, smooth
from .._bob_v2.drawing import lerp, segment, way
from .._oiler_v2 import drawing as base
from .._oiler_v2.drawing import FACES, FINE, LINE, Face

C.update(ob_trousers='#5b392f', ob_trousers_sh='#3d2627', ob_belt='#4f3226', ob_belt_sh='#38221e', ob_loop='#61402f', ob_skin_sh='#b0643a')
for k in [k for k in C if k.startswith('ob_') and k.endswith('_sh')]: SHADE[k] = 1.0
S = lambda *q: [c(*p) for p in q]
__all__ = ['FACES', 'Face', 'way', 'lerp', 'segment']


@dataclass(frozen=True)
class Shape:
    """Half widths, where nothing else is said. ``VIEWS`` multiplies the limbs by ``girth`` as he turns."""
    shoulder: float = 47;  bicep: float = 52;  forearm: float = 51;  wrist: float = 29;  fist: float = 1.0
    pec: float = 1.0       # how low the chest hangs
    hip: float = 56;       thigh: float = 63;  knee: float = 51;     calf: float = 65;   shin: float = 31
    hem: float = 1.0       # how long the rags of the trousers are
    head: float = .9
    floor: float = 688;    sole: float = 15


@dataclass(frozen=True)
class OilerBuff:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    line: float = LINE
    fine: float = FINE


# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# body: his outline from the neck down. chest: the collar bones, the breast bone, the low corners of the pecs. abs: (middle, half width on
# the left, on the right) at the top and at the belt.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-140, 84), elbow=(-157, 194), wrist=(-181, 300)), dict(shoulder=(122, 84), elbow=(139, 194), wrist=(163, 300))), out=(-1, 1), girth=(1, 1), fist_look='front', joined=True,
        legs=(dict(hip=(-59, 322), knee=(-87, 465), ankle=(-110, 602), toe=(-178, -75)), dict(hip=(51, 322), knee=(71, 465), ankle=(88, 602), toe=(46, 159))), leg_out=(1, -1), stout=(1, .97), knees=((8, 1.0), (-22, .9)),
        body=[c(-42, -6), (-62, 12), (-112, 36), (-140, 90), (-112, 130), (-105, 165), (-100, 195), (-84, 218), c(-80, 240), c(74, 240), (77, 218), (90, 195), (95, 165), (100, 130), (126, 90), (100, 36), (54, 12), c(36, -6)],
        chest=dict(collar=((-76, 42), (4, 56), (70, 42)), bone=((3, 64), (5, 90), (4, 108)), low=((-100, 128), (-60, 131), (62, 131), (94, 124))), abs=((4, 54, 49), (4, 42, 42)), ribs=(((-94, 152), (-80, 152), (-68, 144)), ((-92, 173), (-78, 172), (-66, 163)), ((-86, 194), (-74, 192), (-64, 183)), ((87, 152), (78, 152), (68, 144)), ((85, 173), (76, 172), (65, 163)), ((80, 194), (72, 192), (63, 183))),
        neck=(-41, 35), cords=(((-27, 0), (-18, 22), (-6, 44)), ((21, 0), (14, 24), (8, 42))),
        hips=[c(-86, 258), (-102, 305), (-116, 340), (-62, 364), c(-4, 394), (56, 364), (107, 340), (93, 305), c(77, 258)], belt=(-90, 79), loops=(-54, 54), buckle=(4, 26), fly=((-3, 278), (-3, 344), 19), pockets=(((-64, 270), (-74, 290), (-100, 304)), ((61, 270), (70, 290), (92, 302))), fork=(-3, 346),),
    quarter=dict(
        arms=(dict(shoulder=(-120, 86), elbow=(-136, 194), wrist=(-122, 300)), dict(shoulder=(62, 84), elbow=(82, 194), wrist=(114, 300))), out=(-1, 1), girth=(1.28, 1.0), fist_look='front', joined=False,
        legs=(dict(hip=(-58, 322), knee=(-84, 465), ankle=(-119, 602), toe=(-168, -50)), dict(hip=(37, 322), knee=(29, 465), ankle=(21, 602), toe=(-24, 117))), leg_out=(1, -1), stout=(1.05, .84), knees=((-14, 1.15), (-26, .8)),
        body=[c(-68, -6), (-96, 12), (-128, 40), (-118, 100), (-92, 140), (-84, 180), (-78, 214), c(-78, 240), c(56, 240), (60, 206), (68, 172), (73, 138), (82, 104), (76, 66), (56, 40), (26, 24), c(4, 8)],
        chest=dict(collar=((-46, 37), (8, 54), (40, 42)), bone=((9, 52), (30, 78), (32, 112)), low=((-76, 118), (-34, 132), (72, 134), (84, 116))), abs=((35, 48, 28), (30, 40, 26)), ribs=(((-66, 156), (-48, 158), (-32, 150)), ((-64, 178), (-46, 179), (-30, 170)), ((-58, 200), (-42, 200), (-26, 190))),
        neck=(-62, 4), cords=(((-38, -8), (-22, 20), (-5, 44)),),
        hips=[c(-78, 258), (-100, 300), (-122, 340), (-60, 366), c(4, 396), (46, 370), (78, 340), (70, 305), c(60, 258)], belt=(-84, 62), loops=(-26, 57), buckle=(28, 21), fly=((22, 278), (12, 348), 15), pockets=(((-40, 270), (-50, 292), (-72, 300)),), fork=(11, 350),),
    side=dict(
        arms=(dict(shoulder=(-55, 88), elbow=(-58, 196), wrist=(-20, 304)), dict(shoulder=(-46, 88), elbow=(-46, 196), wrist=(-8, 304))), out=(-1, -1), girth=(1.42, 1.42), fist_look='side', joined=False,
        legs=(dict(hip=(-20, 322), knee=(-29, 465), ankle=(-52, 602), toe=(-98, 57)), dict(hip=(-20, 322), knee=(-29, 465), ankle=(-52, 602), toe=(-98, 57))), leg_out=(1, 1), stout=(1.2, 1.2), knees=((-34, 1.15), (-34, 1.15)),
        body=[c(-64, -4), (-96, 16), (-124, 60), (-128, 110), (-112, 160), (-90, 210), c(-84, 240), c(62, 240), (64, 206), (73, 188), (74, 160), (72, 140), (82, 118), (72, 82), (48, 54), c(24, 42), (16, 22), c(20, -4)],
        chest=dict(collar=((-4, 37), (10, 40), (24, 43)), bone=None, low=((-6, 116), (30, 134), (60, 136), (76, 128))), abs=None, ribs=(((46, 162), (58, 158), (73, 152)), ((44, 192), (58, 197), (70, 197)), ((56, 218), (66, 216)), ((12, 160), (24, 160), (34, 151)), ((10, 182), (22, 182), (33, 172)), ((8, 204), (20, 204), (31, 194))),
        neck=(-58, 18), cords=(((-4, -18), (4, 12), (18, 38)),),
        hips=[c(-82, 258), (-90, 300), (-95, 345), (-60, 390), (20, 390), (63, 345), (64, 300), c(62, 258)], belt=(-88, 60), loops=(34,), buckle=(62, 7), fly=None, pockets=(((22, 270), (16, 284), (8, 292)),), fork=None,),
    back=dict(
        arms=(dict(shoulder=(134, 84), elbow=(152, 194), wrist=(176, 300)), dict(shoulder=(-140, 84), elbow=(-157, 194), wrist=(-181, 300))), out=(1, -1), girth=(1, 1), fist_look='back', joined=True,
        legs=(dict(hip=(56, 322), knee=(77, 465), ankle=(94, 602), toe=(54, 158)), dict(hip=(-59, 322), knee=(-84, 465), ankle=(-106, 602), toe=(-175, -70))), leg_out=(-1, 1), stout=(1, 1), knees=((24, .85), (24, .85)),
        body=[c(-42, -6), (-62, 12), (-112, 36), (-140, 90), (-116, 130), (-112, 165), (-104, 192), (-84, 212), c(-79, 240), c(79, 240), (84, 212), (104, 192), (112, 165), (116, 130), (140, 90), (112, 36), (62, 12), c(42, -6)],
        chest=None, abs=None, ribs=(), neck=(-41, 41), cords=(),
        hips=[c(-86, 258), (-102, 305), (-116, 340), (-62, 364), c(-1, 394), (58, 364), (113, 340), (99, 305), c(86, 258)], belt=(-90, 88), loops=(-50, 50), buckle=None, fly=None, pockets=(((-63, 270), (-74, 290), (-98, 303)), ((63, 270), (74, 290), (97, 303))), fork=(0, 342),))

#: The rags at the end of a trouser leg, from the outside to the inside: (how far along the shin, how far across). Long rags and notches in turn.
HEM = ((.62, 1.0), (.55, .80), (.93, .86), (.77, .50), (.57, .10), (.82, -.06), (.62, -.34), (.91, -.62), (.63, -.78), (.73, -.96))
#: The head of the thin man on this neck: how far it moves sideways in each view.
HEAD = dict(front=2, quarter=-20, side=5, back=-3)

# ---- arms -------------------------------------------------------------------------------------------------------------------------


def upper_arm_outline(s, n, o, girth=1.0):
    """The biceps and triceps, without the shoulder ball. Its ink goes behind the forearm, so the point of the elbow has a line."""
    X = lambda k: o * k * s.bicep * girth
    return [(X(.6), 6), (X(.96), 36), (X(1.0), 66), (X(.9), n - 16), (X(.72), n + 2), (X(.3), n + 12), (X(-.2), n + 14), (X(-.5), n + 8), (X(-.86), n - 16), (X(-1), 66), (X(-.94), 36), (X(-.6), 6)]


def draw_upper_arm(p, s, n, o, girth=1.0, joined=False):
    """The shoulder ball and the biceps, from the shoulder at (0, 0) to the elbow at (0, n). ``joined``: the ball runs into the chest."""
    b, d = s.bicep * girth, s.shoulder * girth; X = lambda k: o * k * b; D = lambda x, y: (o * x * d, y * s.shoulder * (1 + (girth - 1) * .15))
    p.shape(upper_arm_outline(s, n, o, girth), 'o_skin',
            ([(X(-.7), 24), (X(-.62), 62), (X(-.38), n - 20), c(X(.1), n - 12), c(X(-.2), n + 14), c(X(-.2), n + 40), c(X(-1.6), n + 40), c(X(-1.6), 10)], 'ob_skin_sh'), ([c(X(1.2), 44), (X(.9), 68), c(X(.5), n - 40), (X(.68), n - 24), c(X(.88), n - 15), c(X(1.2), n - 12)], 'ob_skin_sh'), line=False)
    p.mark([(X(.6), 6), (X(.96), 36), (X(1.0), 66), (X(.9), n - 16)], width=LINE); p.mark([(X(-.6), 6), (X(-.94), 36), (X(-1), 66), (X(-.86), n - 16), (X(-.5), n + 8), (X(-.24), n + 13)], width=LINE)
    p.mark([(X(-.24), n + 13), (X(-.05), n + 6), (X(.12), n - 12)]); p.mark([(X(.9), n - 16), (X(.68), n - 24), (X(.5), n - 40)])
    ball = [c(*D(.93, .56)), (*D(1.02, .02),), D(.78, -.66), D(.1, -1), D(-.62, -.82), D(-1, -.1), c(*D(-.86, .58)), D(-.45, .60), c(*D(-.02, .86)), D(.45, .66)]
    p.shape(ball, 'o_skin', ([c(*D(1.2, 0)), D(.86, .28), D(.4, .5), D(-.4, .46), D(-.8, .28), c(*D(-1.2, 0)), c(*D(-1.2, 1.2)), c(*D(1.2, 1.2))], 'ob_skin_sh'), line=False)
    if joined: p.mark([D(.93, .56), D(1.02, .02), D(.78, -.66), D(.1, -1), D(-.34, -.95)], width=LINE); p.mark([D(-.86, .58), D(-.62, .28), D(-.44, -.1)])
    else: p.mark([D(.93, .56), D(1.02, .02), D(.78, -.66), D(.1, -1), D(-.62, -.82), D(-1, -.1), D(-.86, .58)], width=LINE)
    p.mark([D(.93, .56), D(.45, .66), c(*D(-.02, .86)), D(-.45, .60), D(-.86, .58)]); p.mark([D(-.02, .86), D(.02, .62), D(.0, .42)]); p.mark([D(.28, -.3), D(.0, -.62), D(-.3, -.76)], 'ob_skin_sh')


def forearm_sides(s, n, o, girth=1.0):
    """The two sides of the forearm, each with half of the round end at the elbow: wrist to elbow, and elbow to wrist."""
    f, w = s.forearm * girth, s.wrist * (1 + (girth - 1) * .4)
    a = [c(o * w, n + 12), (o * w * 1.12, n - 12), (o * f * .97, n * .55), (o * f, n * .28), (o * f * .84, 0), (o * f * .5, -26), (0, -35)]
    b = [(-o * f * .5, -26), (-o * f * .84, 0), (-o * f * .96, n * .28), (-o * f * .9, n * .55), (-o * w * 1.1, n - 14), c(-o * w * .96, n + 4)]
    return a, b


def draw_forearm(p, s, n, o, girth=1.0, bent=False):
    """From the elbow at (0, 0) to the wrist at (0, n). Its end is open: the fist goes under it. ``bent``: it lies over the upper arm,
    and has no line across the elbow."""
    f, w = s.forearm * girth, s.wrist * (1 + (girth - 1) * .4); a, b = forearm_sides(s, n, o, girth)
    p.shape(a + b, 'o_skin', ([(-o * f * .62, -10), (-o * f * .68, n * .3), (-o * f * .55, n * .55), (-o * w * .55, n - 22), c(-o * w * .95, n + 2), c(-o * f * 2, n + 2), c(-o * f * 2, -10)], 'ob_skin_sh'), line=False)
    for q in ((a[:5], b[1:]) if bent else (a + b,)): p.mark(q, width=LINE)
    p.mark([(o * f * .62, 10), (o * f * .52, n * .3), (o * f * .30, n * .5)]); p.mark([(o * f * .12, 14), (-o * f * .04, n * .28), (-o * f * .1, n * .46)])


def draw_fist(p, s, o, look='front'):
    """A closed hand, hanging from the wrist at (0, 0). ``front``: the thumb side; ``side``: the back of the hand and four knuckles;
    ``back``: the curled fingers."""
    P = lambda x, y: (-o * x * s.fist, y * s.fist)
    if look == 'side':
        p.shape([c(*P(-34, -8)), P(-35, 20), P(-32, 44), P(-24, 58), P(-14, 68), P(0, 73), c(*P(6, 69)), P(18, 72), c(*P(25, 66)), P(36, 68), c(*P(44, 60)), P(56, 58), P(61, 44), P(64, 26), P(57, 8), P(44, -4), c(*P(26, -12))], 'o_skin',
                ([c(*P(-60, 48)), P(-24, 50), P(-4, 62), P(20, 58), P(44, 48), P(56, 38), c(*P(80, 30)), c(*P(80, 100)), c(*P(-60, 100))], 'ob_skin_sh'))
        for x, y in ((6, 69), (25, 66), (44, 60)): p.mark([P(x, y), P(x - 3, y - 6), P(x - 5, y - 13)])
        p.mark([P(52, 12), P(53, 26), P(59, 40)]); return
    p.shape([c(*P(-29, -10)), P(-29, 16), P(-24, 52), P(-14, 65), P(6, 72), P(30, 68), P(43, 60), c(*P(46, 48)), P(55, 36), P(56, 16), P(44, 2), c(*P(26, -10))], 'o_skin',
            ([c(*P(-60, 50)), P(-20, 54), P(4, 60), P(26, 54), P(38, 42), P(50, 30), c(*P(80, 20)), c(*P(80, 90)), c(*P(-60, 90))], 'ob_skin_sh'))
    if look == 'front': p.mark([P(46, 48), P(42, 34), P(33, 30), P(29, 38)]); p.mark([P(36, 26), P(31, 30), P(26, 42)]); p.mark([P(4, 54), P(16, 62), P(34, 66)])
    else:
        p.mark([P(12, 14), P(14, 26), P(8, 34)]); p.mark([P(12, 32), P(28, 35), P(42, 28)]); p.mark([P(-8, 50), P(4, 44), P(14, 48), P(18, 60), P(12, 70)]); p.mark([P(16, 38), P(26, 42), P(31, 54), P(28, 67)]); p.mark([P(2, 45), P(3, 52), P(-1, 58)])


# ---- legs -------------------------------------------------------------------------------------------------------------------------


def leg_widths(s, stout, o):
    """The widths of the thigh and of the trouser leg over the shin, for ``segment``. ``o`` 1: the outside is on the left."""
    h, t, k, m = (q * stout for q in (s.hip, s.thigh, s.knee, s.calf)); pair = lambda a, b: (a, b) if o > 0 else (b, a)
    return [(0, h, h), (.5, *pair(t, t * 1.0)), (1, k, k)], [(0, k, k), (.2, *pair(k * 1.04, k)), (.42, *pair(m, m * .92))]


def thigh_outline(s, n, stout, o): return segment(n, leg_widths(s, stout, o)[0], 30, 26)


def shin_outline(s, n, stout, o):
    """The trouser leg under the knee, down to its rags."""
    q = segment(n, leg_widths(s, stout, o)[1], 28); m = s.calf * stout; rags = [c(n * (.42 + (u - .42) * s.hem), o * k * m) for u, k in HEM]
    return q[:3] + (rags if o > 0 else rags[::-1]) + q[3:]


def draw_ankle(p, s, n, stout, o):
    """The bare leg under the rags. It goes behind the trouser leg and into the shoe."""
    w = s.shin * (1 + (stout - 1) * .4); p.shape(segment(n + 22, [(0, w, w), (.4, w * 1.35, w * 1.35), (.82, w, w), (1, w * .98, w * .98)]), 'o_skin', (S((n * .3, -99), (n * .3, 99), (n * .84, 99), (n * .70, 0), (n * .88, -20), (n * .74, -26), (n + 40, -w * .7), (n + 40, -99)), 'ob_skin_sh'))


def draw_thigh(p, s, n, stout, o):
    m = s.thigh * stout; p.shape(thigh_outline(s, n, stout, o), 'ob_trousers', ([c(n * .36, -o * m * 1.1), (n * .6, -o * m * .78), (n * .85, -o * m * .60), c(n * 1.3, -o * m * .62), c(n * 1.3, -o * m * 2), c(n * .36, -o * m * 2)], 'ob_trousers_sh'), line=False)


def draw_thigh_rag(p, s, n, stout, o):
    """The loose corner of cloth on the outside, over the knee. It moves with the thigh."""
    k = s.knee * stout; e = [c(n * .74, o * k * 1.17), (n * .9, o * k * 1.24), c(n * 1.07, o * k * 1.46), c(n * .99, o * k * .92), c(n * .90, o * k * .50)]
    p.shape(e, 'ob_trousers', line=False); p.mark(e[:4], width=LINE); p.mark(e[3:])


def draw_shin(p, s, n, stout, o):
    m = s.calf * stout; p.shape(shin_outline(s, n, stout, o), 'ob_trousers', ([(-10, -o * m * .62), (n * .3, -o * m * .74), (n * .6, -o * m * .66), c(n * 1.2, -o * m * .5), c(n * 1.2, -o * m * 2), c(-10, -o * m * 2)], 'ob_trousers_sh'), line=False)
    for u, k in ((.55, .80), (.63, -.78)): p.mark([(n * u, o * k * m), (n * (u - .14), o * k * .84 * m)])


def draw_knee_hole(p, s, y, size, o):
    """The torn hole with his knee in it, around the knee at (0, 0). It moves with the shin. ``y`` is where on the knee it is."""
    Q = lambda a, b: (a * size, y + o * b * size)
    hole = [c(*Q(-42, 0)), c(*Q(-22, 26)), Q(-6, 30), c(*Q(14, 36)), c(*Q(20, 28)), c(*Q(36, 24)), c(*Q(25, 8)), Q(22, -4), c(*Q(12, -16)), Q(-6, -12), c(*Q(-15, -14))]
    p.shape(hole, 'o_skin', ([c(*Q(-50, -40)), c(*Q(-10, -40)), Q(-10, -6), Q(-10, 12), Q(0, 22), c(*Q(26, 26)), c(*Q(26, 60)), c(*Q(-50, 60))], 'ob_skin_sh'), line=False)
    p.mark(hole + hole[:1], width=FINE * 1.4); p.mark([Q(8, 12), Q(12, 2), Q(8, -6)], 'ob_skin_sh')


def draw_shoe(p, v, i, pitch=0):
    """The shoe of leg ``i`` as he stands, in his own space; ``pitch`` turns it about the ankle. The bare ankle goes into its top."""
    s, J = v.s, v.rest_legs[i]; x, y = J['ankle']; x0, x1 = J['toe']; f = s.floor; top = f - s.sole; g = math.radians(pitch); turned = v.name in ('quarter', 'side'); w = s.shin * (1.12 if v.name == 'side' else 1.0)
    F = lambda q: (x + (q[0] - x) * math.cos(g) - (q[1] - y) * math.sin(g), y + (q[0] - x) * math.sin(g) + (q[1] - y) * math.cos(g)) + tuple(q[2:]); T = lambda q: list(map(F, q))
    o = 1 if turned or abs(x1 - x) > abs(x0 - x) else -1; toe, heel = (x1, x0) if o > 0 else (x0, x1); X = lambda k: x + o * k; behind = v.name == 'back'
    p.shape(T([c(X(-w - 3), y + 16), (heel - o, top - 22), c(heel, top + 3), c(toe - o, top + 3), (toe + o * 1, top - 13), (toe - o * 9, top - 29), *([(toe - o * 28, top - 37), (X(w + 14), top - 38)] if turned else [(toe - o * 24, top - 38)]), c(X(w), y + 8), (x, y + 24)]), 'o_shoe',
            (T([c(heel - o * 20, top - 60), (heel + o * 16, top - 30), (heel + o * 22, top + 6), c(heel - o * 20, top + 6)]), 'o_shoe_sh'))
    p.shape(T(rounded([(x0 - 3, top - 1), (x1 + 3, top - 1), (x1 + 2, f), (x0 - 2, f)], 7)), 'o_sole'); a = heel + o * (44 if turned else 34); p.shape(T([c(a - o * 4, f + 3), c(a - o * 3, f - 6), c(a + o * 12, f + 3)]), INK, line=False)
    if behind: p.mark(T([(X(w - 4), y + 20), (X(w + 4), top - 24), (X(w - 2), top)])); return
    p.mark(T([(X(16 if turned else -4), top - 2), (X(21 if turned else 1), top - 20), (X(40 if turned else 18), top - 36)]))
    bx, by, t = X(24 if turned else 17), y + 31, math.radians(o * (30 if v.name == 'side' else 18 if turned else 8)); q = lambda u, k: F((bx + u * math.cos(t) - k * math.sin(t), by + u * math.sin(t) + k * math.cos(t)))
    p.shape(rounded([q(-24, -21), q(12, -21), q(17, -8), q(-26, -8)], 6), 'o_shoe'); p.shape(rounded([q(-25, -13), q(18, -13), q(26, 14), q(-20, 14)], 3), 'o_gold'); p.shape([c(*q(-13, -4)[:2]), c(*q(10, -4)[:2]), c(*q(14, 5)[:2]), c(*q(-10, 5)[:2])], 'o_shoe', line=False)
    p.mark([c(*q(*k)) for k in ((-13, -4), (10, -4), (14, 5), (-10, 5), (-13, -4))])


# ---- body -------------------------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False):
    """The seat of the trousers. With ``ink`` it is only the dark edge, which goes behind the thighs."""
    if ink: p.out.append(f'<path d="{smooth(v.hips)}" fill="{INK}" stroke="{INK}" stroke-width="{LINE * 2}"/>'); return
    p.shape(v.hips, 'ob_trousers', line=False)
    for q in v.pockets: p.mark(q)
    if v.fly: (a, b), (d, e), w = v.fly; p.mark([(a, b), (a, (b + e) / 2), (d, e)]); p.mark([(a + w, b), (a + w, b + 34), (a + w * .8, e - 16), (d, e)])
    if v.name == 'back': p.mark([(0, 268), (0, 342)]); p.shape([c(-66, 336), (-34, 342), (0, 330), (34, 342), c(66, 336), (36, 350), (0, 345), (-36, 350)], 'ob_trousers_sh', line=False); p.mark([(-66, 336), (-36, 350), c(0, 345), (36, 350), (66, 336)])
    if v.fork:                                     # the seam goes down between his legs, and two short folds leave it
        x, y = v.fork; p.mark([(x, y - 2), (min(v.hips, key=lambda q: -q[1])[0], 392)])
        if v.name != 'back': p.mark([(x - 30, y + 2), (x - 14, y + 9), (x, y + 8)], 'ob_trousers_sh', FINE * 1.5); p.mark([(x + 30, y + 2), (x + 14, y + 9), (x, y + 8)], 'ob_trousers_sh', FINE * 1.5)


def draw_torso(p, v):
    """His bare trunk, from the neck to the belt, with its muscles."""
    p.shape(v.body, 'o_skin'); s = v.s
    if v.name == 'back': return draw_back(p)
    a = v.chest; lift = lambda q: (q[0], q[1] + (s.pec - 1) * 80); lo = [lift(q) for q in a['low']]; bone = a['bone']; mid = lift(bone[-1]) if bone else None
    x0, x1 = min(q[0] for q in v.body), max(q[0] for q in v.body); left = [lo[0], lo[1]]; right = [lo[2], lo[3]]
    p.out.append(f'<clipPath id="trunk_{v.name}"><path d="{smooth(v.body)}"/></clipPath><g clip-path="url(#trunk_{v.name})">')
    p.shape([c(x0 - 9, 128), (lo[0][0] + 14, 140), (lo[1][0] + (0 if mid else -20), 170), (lo[1][0] - 14, 215), c(lo[1][0] - 10, 250), c(x0 - 9, 250)], 'ob_skin_sh', line=False)
    if v.name == 'front': p.shape([c(x1 + 9, 128), (80, 140), (70, 170), (76, 215), c(72, 250), c(x1 + 9, 250)], 'ob_skin_sh', line=False)
    if mid:
        for (e, f), k in ((left, 1), (right[::-1], -1)): p.shape([c(*mid), c(mid[0], mid[1] - 10), ((mid[0] + f[0]) / 2, (mid[1] + f[1]) / 2 - 14), (f[0], f[1] - 16), (e[0], e[1] - 20), c(*e), (f[0], f[1]), ((mid[0] + f[0]) / 2, f[1] - 7)], 'ob_skin_sh', line=False); p.mark([e, f, ((mid[0] + f[0]) / 2, f[1] - 7), (mid[0] - k * 5, mid[1] + 7), c(mid[0], mid[1])], width=FINE * 1.5)
        p.mark(bone); m = mid
    else: p.shape([c(lo[0][0], lo[0][1] - 14), (lo[1][0], lo[1][1] - 18), (lo[2][0], lo[2][1] - 18), c(90, 104), c(90, 128), (lo[2][0], lo[2][1]), (lo[1][0], lo[1][1]), c(*lo[0])], 'ob_skin_sh', line=False); p.mark(lo, width=FINE * 1.5)
    e, m, f = a['collar']; p.mark([e, ((e[0] * .4 + m[0] * .6), e[1] + 2), c(*m)] + ([((f[0] * .3 + m[0] * .7), f[1] + 4), f] if mid else [f]), width=FINE * 1.2)
    if v.abs: draw_abs(p, *v.abs)
    for q in v.ribs: p.mark(q)
    p.out.append('</g>')


def draw_abs(p, high, low, rows=(145, 192, 236)):
    """Two pairs of blocks. ``high`` and ``low`` are (middle, half width on the left, on the right)."""
    y0, y1, y2 = rows; m, l, r = high; n, a, b = low; k = (m + n) / 2
    for o, w, z in ((-1, l, a), (1, r, b)):
        X = lambda u: m + o * u * w; p.shape([c(k, y1 - 10), (X(.5), y1 - 14), (X(.92), y1 - 22), (X(.9), y1 - 6), (X(.5), y1), c(k, y1 - 3)], 'ob_skin_sh', line=False)
        p.mark([(m, y0 + 6), (X(.25), y0 - 1), (X(.6), y0 + 3), (X(1), y0 + 18), (X(.98), y0 + 34), (X(.82), y1 - 2), (X(.4), y1 + 1), (k, y1 - 6)]); p.mark([(X(.86), y1), (n + o * z * 1.06, y1 + 18), (n + o * z * .84, y2)])
    p.mark([(m, y0 + 6), (k, y1), (n, y2)]); p.mark([(n - 12, y1 + 22), (n, y1 + 25), (n + 12, y1 + 22)], 'ob_skin_sh', FINE * 1.4)


def draw_back(p):
    """The muscles of his back: the shoulder blades, the sides and the line of the spine."""
    for o in (-1, 1):
        X = lambda x: o * x; p.shape([c(X(112), 134), (X(104), 142), (X(86), 168), (X(56), 168), c(X(40), 158), (X(52), 192), c(X(82), 214), (X(112), 180)], 'ob_skin_sh', line=False)
        p.shape([c(X(124), 108), (X(100), 128), (X(74), 130), c(X(46), 120), (X(66), 140), (X(90), 143), (X(112), 134)], 'ob_skin_sh', line=False); p.mark([(X(124), 110), (X(112), 134), (X(90), 143), (X(66), 140), (X(46), 128)], width=FINE * 1.3)
        p.shape([c(X(84), 206), (X(56), 216), (X(50), 226), c(X(56), 240), c(X(84), 240)], 'ob_skin_sh', line=False); p.shape([c(0, 150), (X(9), 176), (X(12), 204), c(X(7), 240), c(0, 240)], 'ob_skin_sh', line=False)
        p.mark([(X(100), 128), (X(76), 100), (X(66), 74)]); p.mark([(X(62), 44), (X(56), 78), (X(32), 112), (X(3), 152)]); p.mark([(X(56), 168), (X(40), 190), (X(30), 214)])
    p.mark([(0, 24), (0, 236)])


def draw_belt(p, v):
    x0, x1 = v.belt; y0, y1 = 234, 268; p.shape(rounded([(x0 + 3, y0), (x1 - 3, y0), (x1, y1), (x0, y1)], 5), 'ob_belt', (S((x0 - 9, y0 - 9), (x0 + 20, y0 - 9), (x0 + 16, y1 + 9), (x0 - 9, y1 + 9)), 'ob_belt_sh'))
    for x in v.loops: p.shape(rounded([(x - 8, y0 - 4), (x + 8, y0 - 4), (x + 8, y1 + 5), (x - 8, y1 + 5)], 4), 'ob_loop', line=False); p.mark([(x - 8, y0 - 3), (x - 8, y1 + 4), (x + 8, y1 + 4), (x + 8, y0 - 3), (x - 8, y0 - 3)] and [c(x - 8, y0 - 3), c(x - 8, y1 + 4), c(x + 8, y1 + 4), c(x + 8, y0 - 3), c(x - 8, y0 - 3)], width=FINE * 1.4)
    if not v.buckle: return
    x, w = v.buckle; y, h = 251, 24; p.shape(rounded([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], 5), 'o_gold')
    if w > 12: q = w * .62; p.shape(S((x - q, y - 14), (x + q, y - 14), (x + q, y + 14), (x - q, y + 14)), 'ob_belt', line=False); p.mark(S((x - q, y - 14), (x + q, y - 14), (x + q, y + 14), (x - q, y + 14), (x - q, y - 14)), width=FINE * 1.3); p.mark([(x - w + 5, y), (x - 3, y)], 'o_gold', FINE * 1.8)


def draw_neck(p, v):
    """The neck and its cords. It has no edge below, so it runs into the chest."""
    x0, x1 = v.neck; b = v.name == 'back'; m = (x0 + x1) / 2
    p.shape(S((x0, -40), (x0 - 2, 10), (m, 34), (x1 + 2, 10), (x1, -40)), 'o_skin', ([c(x0 - 6, -44), c(x0 - 6, 2), (m - 10, 12 if b else 16), (m + 10, 12 if b else 24), c(x1 + 6, 2 if v.name == 'front' else 12), c(x1 + 6, -44)], 'ob_skin_sh'), line=False)
    for x, o in ((x0, -1), (x1, 1)):
        if v.name == 'front' or b: p.mark([(x, -34), (x + o, 2), (x + o * 1, 6)], width=LINE)
        elif o < 0: p.mark([(x, -34), (x - 3, -4)], width=LINE)
        else: p.mark([(x, -34), (x, -4), (x - (3 if v.name == 'side' else 0), 20 if v.name == 'side' else 10)], width=LINE)
    for q in v.cords: p.mark(q)
    if v.name == 'front':
        for o, x in ((-1, -26), (1, 26)): p.shape([c(x, 26), (x - 2, 36), c(x + o * 2, 42), c(x + o * -5, 42)], 'ob_skin_sh', line=False); p.mark([(x + o * 14, 26), (x + o * 24, 36), (x + o * 32, 40)], 'ob_skin_sh')


# ---- head -------------------------------------------------------------------------------------------------------------------------


def draw_head(p, v):
    """The head of ``_oiler_v2``, at the size and place it has on this body. Its chin stays at y = 0; the width of its face is ``Shape.face`` of the thin form."""
    k = v.s.head; w = SimpleNamespace(stream=v.stream, name=v.name, a=v.a, s=base.Shape()); keep = p.line, p.fine; p.line, p.fine = LINE / k, FINE / k
    p.out.append(f'<g transform="translate({HEAD[v.name]} 0) scale({k})">'); base.draw_head(p, w); p.out.append('</g>'); p.line, p.fine = keep
