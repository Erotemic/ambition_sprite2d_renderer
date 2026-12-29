"""General Earl in four views: a huge peaked cap, a bulb nose, clenched teeth, and a dress tunic full of medals.

Units: pixels of his turnaround. His chin is (0, 0), +y is down, the floor is 373, and he faces +x in the three-quarter and side
views. Index 0 is his right side, which is near us; 1 is far. ``Shape`` and ``Face`` hold what you change to change him: "bigger nose"
is ``Shape.nose``, "angrier brows" is ``Face.frown``. ``VIEWS`` says where things are on his body, ``HEADS`` where they are on his head.

Local frames: an upper arm, a forearm and a hand hang along +y from their joint; a leg runs along +x, as in ``segment``.
``o`` is the side of the limb that is away from the body: -1 or 1.
"""
import math
from dataclasses import dataclass, field

from .._cast.palette import register
from .._alice_v3.head import C, SHADE, OnFace, mix
from .._cast import marks
from .._cast.drawing import INK, Pen, c, rounded, segment, smooth, way

register(ge_ink=INK, ge_blue='#1f2d66', ge_blue_sh=None, ge_blue_lt=None, ge_gold='#fdca2b', ge_gold_sh=None, ge_gold_lt='#fff3b8', ge_skin='#ffb988', ge_skin_sh=None, ge_nose='#ffa680', ge_nose_sh=None,
         ge_nose_lt='#ffeadd', ge_hair='#b1a5a1', ge_hair_sh=None, ge_hair_lt='#d0c5c1', ge_cream='#fbe3b9', ge_cream_sh=None, ge_black='#2f2c30', ge_black_sh=None, ge_shine='#ffffff', ge_grey='#8f9099', ge_teeth='#fffdf6',
         ge_teeth_sh=None, ge_mouth='#4a1218', ge_tongue='#d9574f', ge_red='#da2f33', ge_sky='#3f8fe0', ge_sky_lt='#a9d8ff', ge_silver='#dfe3ea', ge_silver_sh=None, ge_white='#ffffff')
for k in [k for k in C if k.startswith('ge_')]: SHADE[k] = 1.0
LINE, FINE = 7.0, 3.0
S = lambda *q: [c(*p) for p in q]
#: What the sheet's faces of the ribbons and medals become at a small size: (ground, stripe) in rows, and the four medal ribbons.
RIBBONS = ((('#d8343a', '#fdca2b'), ('#4470bd', '#fdca2b'), ('#f4f1ea', '#e8923a'), ('#4470bd', None), ('#d8343a', '#f4f1ea')),
           (('#d8343a', None), ('#f4f1ea', None), ('#ee7a34', None), ('#f4f1ea', None), ('#4470bd', '#d8343a')),
           (('#4470bd', '#fdca2b'), ('#7fa6de', None), ('#f4f1ea', '#4470bd'), ('#d8343a', None), ('#7fa6de', '#d8343a')))
MEDALS = (('#d8343a', '#fdca2b'), ('#8d3f94', '#fdca2b'), ('#3868b4', '#fdca2b'), ('#d8343a', '#fdca2b'))
SHADE.update({q: 1.0 for pair in MEDALS for q in pair})


@dataclass(frozen=True)
class Shape:
    cap: float = 1.0;        cap_height: float = 1.0      # how wide the crown of the cap is, and how high over its band
    peak: float = 1.0                                     # how far the black peak comes down
    nose: float = 1.0;       eye: float = 1.0;  pupil: float = 7.4;  brow: float = 7.2   # brow: half of its thickness
    ear: float = 1.0;        teeth: int = 6               # the teeth in a row, from the front
    upper_arm: float = 35;   elbow: float = 32.5;  cuff: float = 32;  stripes: int = 3;  hand: float = 1.12
    epaulette: float = 1.0;  fringe: float = 37           # the length of the gold fringe
    sash: float = 17;        stud: float = 9.4;  button: float = 9.6
    belt: float = 14;        flare: float = 1.0           # belt: half of its height. flare: how wide the hem of the tunic is
    leg: float = 18.5;       boot: float = 1.0            # boot: how high its toe is
    floor: float = 373;      sole: float = 12


@dataclass(frozen=True)
class Face:
    """What his face says. The default is his normal face: angry."""
    brow: float = 0          # both brows go up
    frown: float = 19        # the inner ends go down. Less than 0: worried
    lift: float = 0          # the near brow alone goes up
    eyes: float = 1.0        # how big the eyes are. 0: closed
    lid: float = 0           # how much of the eye the upper lid covers
    pupil: float = 1.0
    look: tuple = (0, 0)
    mouth: float = 25        # half of the height of the mouth. 0: a line
    wide: float = 1.0
    drop: float = 0          # the mouth goes down
    smile: float = 0         # the corners go up
    smirk: float = 0         # the near corner alone goes up
    bite: bool = True        # the teeth are together. False: the mouth is open
    red: float = 0           # his face goes red
    cap: float = 0           # the cap jumps


FACES = dict(calm=dict(frown=5, brow=-2, lid=.25, mouth=0, wide=.52, drop=20, smile=-3), angry={}, furious=dict(frown=24, brow=-1, pupil=.62, mouth=28, wide=1.08, smile=-5, red=.34, cap=3),
             shouting=dict(frown=22, pupil=.8, mouth=30, wide=.94, drop=3, bite=False, red=.16, cap=5), smug=dict(frown=6, lift=7, lid=.42, mouth=0, wide=.72, drop=19, smile=5, smirk=9),
             worried=dict(frown=-15, brow=-9, cap=6, pupil=.8, look=(0, 2), mouth=9, wide=.62, drop=15, smile=-6), surprised=dict(frown=-4, brow=5, eyes=1.12, pupil=.6, mouth=15, wide=.3, drop=14, bite=False, cap=19),
             pained=dict(frown=-14, brow=-11, cap=2, lid=.34, look=(0, 5), mouth=17, wide=.86, drop=7, smile=-7), asleep=dict(frown=3, brow=-7, eyes=0, mouth=6, wide=.24, drop=18, bite=False))


@dataclass(frozen=True)
class Earl:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    line: float = LINE
    fine: float = FINE


# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# epaulettes: (x, y, half width, how far the fringe goes out on the left, on the right). sash: its middle line, from the shoulder to the hip.
# A row of things is (x of the first, x of the last), and ``squeeze`` is how narrow round things are as he turns.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-135, 45), elbow=(-165, 118), wrist=(-138, 186)), dict(shoulder=(125, 45), elbow=(154, 118), wrist=(128, 186))), out=(-1, 1), girth=(1, 1), hand_look='front',
        legs=(dict(hip=(-42, 208), knee=(-42, 272), ankle=(-41, 334), toe=(-93, -12)), dict(hip=(34, 208), knee=(34, 272), ankle=(33, 334), toe=(5, 90))), boot_out=(-1, 1), leg_girth=1,
        torso=[c(-74, 4), (-120, 22), (-126, 70), (-121, 115), c(-109, 176), c(99, 176), (111, 115), (116, 70), (110, 22), c(66, 4)], skirt=[c(-108, 172), c(-131, 257), (0, 272), c(118, 257), c(98, 172)], waist=(-5, 176),
        epaulettes=((-127, 5, 41, 14, -4), (115, 5, 38, -4, 14)), sash=((-97, 17), (5, 97), (106, 179)), studs=(.20, .42, .64, .85), placket=[(-11, 26), (-11, 160)], buttons=((4, 48), (4, 137)), low_buttons=((4, 213), (4, 250)), squeeze=1,
        belt=(-109, 99), buckle=(3, 27), keeper=(-60, 10), ribbons=(-102, -27, 66), medals=((-93, 9.6), (-73, 9.6), (-53, 9.6), (-33, 9.6)), stars=((38, 84), ((48, 82, 18), (84, 88, 18))), orders=((-61, 28), (55, 25))),
    quarter=dict(
        arms=(dict(shoulder=(-152, 45), elbow=(-185, 118), wrist=(-150, 185)), dict(shoulder=(78, 47), elbow=(99, 118), wrist=(91, 184))), out=(-1, 1), girth=(1.08, .74), hand_look='front',
        legs=(dict(hip=(-86, 208), knee=(-87, 272), ankle=(-89, 334), toe=(-126, -53)), dict(hip=(-13, 208), knee=(-16, 272), ankle=(-22, 334), toe=(-44, 45))), boot_out=(1, 1), leg_girth=1,
        torso=[c(-118, 2), (-148, 28), (-150, 80), (-144, 120), c(-138, 176), c(64, 176), (75, 125), (77, 80), (66, 34), c(26, 4)], skirt=[c(-138, 172), c(-181, 254), (-50, 272), c(72, 258), c(62, 172)], waist=(-40, 176),
        epaulettes=((-149, 5, 45, 16, 8), (67, 7, 28, -12, 17)), sash=((-112, 23), (-2, 82), (70, 182)), studs=(.24, .48, .72, .91), placket=[(-20, 30), (-12, 90), (-10, 160)], buttons=((-2, 48), (5, 137)), low_buttons=((5, 213), (5, 250)), squeeze=.9,
        belt=(-138, 64), buckle=(5, 22), keeper=(-57, 10), ribbons=(-109, -26, 66), medals=((-96, 9.8), (-75, 9.8), (-54, 9.8), (-33, 9.8)), stars=((20, 57), ((35, 79, 11), (58, 86, 11))), orders=((-57, 28), (43, 18))),
    side=dict(
        arms=(dict(shoulder=(-107, 45), elbow=(-126, 118), wrist=(-95, 186)), dict(shoulder=(-60, 47), elbow=(-79, 118), wrist=(-48, 186))), out=(-1, -1), girth=(1.2, 1.1), hand_look='side',
        legs=(dict(hip=(-68, 208), knee=(-71, 272), ankle=(-74, 334), toe=(-107, -1)), dict(hip=(-68, 208), knee=(-71, 272), ankle=(-74, 334), toe=(-107, -1))), boot_out=(1, 1), leg_girth=1.16,
        torso=[c(-118, 2), (-142, 34), (-146, 90), (-142, 130), c(-136, 176), c(54, 176), (55, 140), (50, 98), (34, 58), c(8, 20)], skirt=[c(-138, 172), c(-165, 255), (-60, 273), c(49, 262), (52, 215), c(52, 172)], waist=(-45, 176),
        epaulettes=((-107, 5, 44, 13, 13), None), sash=((-58, 28), (6, 62), (53, 143)), studs=(.24, .60, .92), placket=None, buttons=((21, 47), (41, 137)), low_buttons=((42, 212), (42, 248)), squeeze=.55,
        belt=(-139, 55), buckle=(40, 15), keeper=(-4, 9), ribbons=(-47, 13, 64), medals=((-32, 9), (-13, 8.2), (3, 7), (16, 6)), stars=None, orders=((-3, 26),)),
    back=dict(
        arms=(dict(shoulder=(122, 46), elbow=(156, 118), wrist=(139, 186)), dict(shoulder=(-132, 46), elbow=(-165, 118), wrist=(-149, 186))), out=(1, -1), girth=(1, 1), hand_look='back',
        legs=(dict(hip=(33, 208), knee=(33, 272), ankle=(31, 334), toe=(4, 85)), dict(hip=(-44, 208), knee=(-44, 272), ankle=(-43, 334), toe=(-103, -13))), boot_out=(1, -1), leg_girth=1,
        torso=[c(-74, 0), (-118, 22), (-120, 80), (-115, 125), c(-106, 176), c(97, 176), (105, 125), (110, 80), (108, 22), c(70, 0)], skirt=[c(-105, 172), c(-131, 257), (0, 272), c(116, 257), c(95, 172)], waist=(-5, 176),
        epaulettes=((117, 5, 38, -4, 14), (-124, 5, 42, 13, -4)), sash=((92, 18), (-12, 96), (-116, 180)), studs=(.18, .39, .60, .81), placket=None, buttons=(), low_buttons=(), squeeze=1,
        belt=(-107, 97), buckle=None, keeper=None, ribbons=None, medals=(), stars=None, orders=()))

# face: the outline of the skin. eyes: (x, y, half width, half height, the side of the nose). An arc is its start, a point in its middle and its end.
# collar: each piece is the top edge, then the front edge, then the bottom edge back to the start.
def _locks(notches, lows):
    """A row of round locks of hair: the notches between them, and how low each lock hangs."""
    q = []
    for (a, y), (b, z), low in zip(notches, notches[1:], lows):
        q.append(c(a, y)); q += [((a + b) / 2 - (b - a) / 2 * math.cos(math.pi * k), y + (z - y) * k + (low - (y + z) / 2) * math.sin(math.pi * k)) for k in (.12, .3, .5, .7, .88)]
    return q + [c(*notches[-1])]


HEADS = dict(
    front=dict(
        neck=(0, -10), face=[c(-82, -160), (-86, -110), (-87, -50), (-82, -18), (-52, 6), (0, 13), (48, 6), (78, -18), (84, -50), (82, -110), c(78, -160)],
        ears=((-97, -71, 17, 20), (91, -71, 17, 20)), ear_line=None, eyes=((-26, -107, 20, 20, 1), (27, -107, 19, 20, -1)), nose=(4, -66, 40, 30), mouth=(-1, -41, 66), columns=1,
        hair=([c(-76, -146), (-77, -115), (-87, -80), c(-88, -79), c(-95, -90), (-104, -91), c(-113, -85), (-114, -101), (-102, -119), c(-92, -146)], [c(70, -146), (71, -115), (81, -80), c(82, -79), c(89, -90), (98, -91), c(107, -85), (108, -101), (96, -119), c(86, -146)]),
        hair_low=None, crown=[(-139, -190), (-122, -236), (-70, -275), (-2, -287), (62, -276), (108, -238), (128, -192), (114, -160), c(88, -141), c(-98, -141), (-124, -160)], tilt=0, band=[c(-98, -160), (-50, -191), (-2, -200), (46, -191), c(91, -160), c(89, -126), c(72, -138), (-3, -152), c(-80, -138), c(-97, -126)],
        laurel=((-84, -163), (-2, -182), (80, -163)), cord=((-80, -147), (-2, -163), (75, -147)), peak=[c(-73, -145), (-40, -155), (-2, -158), (36, -155), c(68, -145), (44, -130), (-2, -125), (-48, -130)], shine=((-50, -147), (0, -134), (56, -147)), knobs=((-94, -153, 12, 14), (87, -153, 11, 14)), badge=(4, -235, 30),
        collar=(([c(-87, -24), (-62, -7), c(-17, 4)], c(-7, 32), [(-48, 24), c(-80, 9)]), ([c(80, -24), (56, -7), c(16, 4)], c(6, 32), [(42, 24), c(73, 9)])), sprigs=(((-64, 7), (-44, 15), (-24, 21)), ((62, 7), (42, 15), (22, 21)))),
    quarter=dict(
        neck=(-50, -10), face=[c(-112, -160), (-130, -110), (-131, -60), (-126, -30), (-90, -8), (-12, 13), (22, 6), (40, -14), (44, -45), (40, -80), (37, -115), c(30, -160)],
        ears=((-125, -70, 18, 20),), ear_line=((-120, -51), (-114, -86)), eyes=((-22, -105, 20, 20, 1), (24, -106, 13, 17, -1)), nose=(43, -73, 39, 31), mouth=(-17, -41, 50), columns=.8,
        hair=([c(-107, -146), (-101, -112), c(-114, -80), c(-116, -86), (-127, -90), (-141, -80), (-144, -66), c(-135, -46), (-147, -50), c(-155, -56), (-167, -72), (-164, -96), (-148, -115), c(-148, -140)],),
        hair_low=[(-170, -76), (-160, -78), c(-156, -66), (-150, -70), (-143, -52), c(-130, -40), c(-180, -40)], crown=[(-196, -170), (-181, -204), (-140, -240), (-88, -269), (-22, -286), (26, -277), (53, -250), (55, -218), c(36, -184), (-40, -165), c(-140, -130), (-176, -138), (-192, -152)], tilt=-15,
        band=[c(-156, -148), (-130, -170), (-60, -193), (0, -200), c(36, -191), c(34, -156), (-40, -150), (-100, -138), c(-152, -108)],
        laurel=((-110, -160), (-46, -182), (32, -180)), cord=((-113, -142), (-44, -160), (31, -164)), peak=[c(-78, -145), (-40, -156), (0, -161), c(34, -159), (58, -148), (69, -137), (56, -130), (10, -128), (-40, -132)], shine=((-46, -148), (-12, -137), (34, -137)), knobs=((-128, -153, 14, 14),), badge=(9, -234, 28),
        collar=(([c(-131, -30), (-85, -12), c(-20, 4)], c(-14, 32), [(-60, 22), c(-128, 0)]), ([c(31, -4), c(4, 5)], c(-4, 32), [(14, 30), c(34, 22)])), sprigs=(((-68, 6), (-50, 14), (-30, 21)), ((26, 9), (18, 15), (9, 22)))),
    side=dict(
        neck=(-50, -10), face=[c(-130, -150), (-134, -90), (-126, -30), (-60, -4), c(6, 14), (24, 4), (33, -14), c(29, -20), c(31, -62), (22, -88), (25, -112), c(28, -160), c(-60, -160)],
        ears=((-95, -69, 17, 19),), ear_line=((-87, -49), (-82, -82)), eyes=((5, -107, 17, 21, 1),), nose=(55, -74, 37, 30), mouth=(8, -41, 39), columns=.62,
        hair=([c(-78, -146), (-67, -110), c(-81, -79), c(-85, -84), (-96, -89), (-108, -82), (-113, -68), *_locks(((-109, -50), (-125, -43), (-147, -47), (-165, -64)), (-41, -32, -42)), (-169, -78), (-160, -98), (-147, -112), c(-140, -140)],),
        hair_low=_locks(((-170, -72), (-147, -70), (-126, -70), (-110, -78)), (-57, -57, -58)) + [c(-108, -78), c(-100, -78), c(-100, -20), c(-180, -20)], crown=[(-195, -152), (-180, -190), (-140, -230), (-90, -263), (-40, -283), (2, -285), (28, -266), (35, -236), c(20, -192), (-60, -165), c(-150, -114), (-176, -120), (-191, -134)], tilt=-24,
        band=[c(-158, -122), (-120, -154), (-60, -180), (0, -198), c(19, -198), c(18, -162), (-50, -148), (-105, -128), c(-151, -100)],
        laurel=((-78, -157), (-34, -178), (16, -188)), cord=((-80, -145), (-36, -159), (13, -167)), peak=[c(-50, -146), (-15, -159), c(14, -163), (46, -150), (61, -137), (50, -130), (10, -130), (-25, -136)], shine=((-23, -150), (8, -140), (44, -138)), knobs=((-98, -153, 15, 15),), badge=(14, -236, 17),
        collar=(([c(-134, -28), (-70, -16), c(9, 4)], c(11, 33), [(-50, 22), c(-134, 2)]),), sprigs=(((-36, 6), (-20, 14), (-3, 20)),)),
    back=dict(
        neck=(0, -10), face=[c(-88, -120), (-88, -80), (-83, -40), c(-76, -10), c(74, -10), (81, -40), (86, -80), c(86, -120)],
        ears=((-101, -87, 13, 21), (98, -87, 13, 21)), ear_line=None, eyes=(), nose=None, mouth=None, columns=0,
        hair=([c(-88, -122), (-98, -92)] + _locks(((-97, -70), (-73, -58), (-45, -52), (-15, -47), (18, -47), (48, -52), (74, -58), (95, -70)), (-50, -39, -32, -28, -32, -39, -50)) + [(96, -92), c(86, -122)],),
        hair_low=_locks(((-100, -80), (-71, -73), (-45, -64), (-15, -58), (18, -58), (48, -64), (73, -73), (98, -80)), (-65, -52, -44, -40, -44, -52, -65)) + [c(110, -74), c(110, 0), c(-110, 0)],
        crown=[(-134, -200), (-118, -244), (-68, -277), (-2, -288), (66, -277), (114, -244), (131, -198), (112, -157), (62, -130), (-2, -121), (-66, -130), (-116, -157)], tilt=0,
        band=[c(-103, -150), c(-95, -118), (-50, -101), (-2, -97), (46, -101), c(93, -118), c(101, -150)], laurel=((-80, -128), (-2, -109), (78, -128)), cord=None, peak=None, shine=None, knobs=((-92, -135, 9, 13), (91, -135, 9, 13)), badge=None,
        collar=(([c(-82, -26), (0, -15), c(78, -26)], None, [c(76, 6), (0, 19), c(-78, 6)]),), sprigs=()))

# ---- helpers ----------------------------------------------------------------------------------------------------------------------


def ell(x, y, rx, ry, g=0, n=10):
    a, b = math.cos(math.radians(g)), math.sin(math.radians(g))
    return [(x + rx * math.cos(t) * a - ry * math.sin(t) * b, y + rx * math.cos(t) * b + ry * math.sin(t) * a) for t in (math.tau * i / n for i in range(n))]


def on_arc(arc, t):
    """The point at ``t`` (0 to 1) of the arc through three points, and its way in degrees."""
    (a, m, b) = arc; k = [2 * m[i] - (a[i] + b[i]) / 2 for i in (0, 1)]; u = 1 - t
    q = [u * u * a[i] + 2 * u * t * k[i] + t * t * b[i] for i in (0, 1)]; d = [u * (k[i] - a[i]) + t * (b[i] - k[i]) for i in (0, 1)]
    return q, math.degrees(math.atan2(d[1], d[0]))


def ribbon(arc, w0, w1=None, n=5):
    """A strip along an arc. ``w0`` and ``w1`` are half its width at the two ends."""
    w1 = w0 if w1 is None else w1; one, two = [], []
    for i in range(n + 1):
        t = i / n; (x, y), g = on_arc(arc, t); w = w0 + (w1 - w0) * t; a, b = -math.sin(math.radians(g)) * w, math.cos(math.radians(g)) * w; q = c if i in (0, n) else (lambda x, y: (x, y)); one.append(q(x - a, y - b)); two.append(q(x + a, y + b))
    return one + two[::-1]


def bead(p, x, y, rx, ry=None, line=4.0, g=0):
    """A round gold button, with one hard shade and one light."""
    ry = ry or rx; p.shape(ell(x, y, rx, ry, g), 'ge_gold_sh', (ell(x, y - ry * .3, rx * 1.02, ry * .98, g), 'ge_gold'), line=False); p.out.append(f'<path d="{smooth(ell(x, y, rx, ry, g))}" fill="none" stroke="{INK}" stroke-width="{line}"/>')
    p.disc(round(x - rx * .1, 2), round(y - ry * .4, 2), round(rx * .36, 2), round(ry * .24, 2), 'ge_gold_lt')


def leaves(p, arc, n, size, line=1.8):
    """Laurel: ``n`` pairs of gold leaves along an arc."""
    for i in range(n):
        (x, y), g = on_arc(arc, (i + .35) / n)
        for o in (-1, 1):
            t = math.radians(g + o * 32); P = lambda a, b: (x + size * (a * math.cos(t) - b * math.sin(t)), y + size * (a * math.sin(t) + b * math.cos(t)))
            pts = [c(*P(-.25, 0)), P(.42, -.37), c(*P(1.15, 0)), P(.42, .37)]; p.shape(pts, 'ge_gold', line=False); p.mark(pts + pts[:1], width=line)


def star(x, y, r, points, squeeze=1.0, inner=.52, turn=-90):
    return [c(x + squeeze * r * k * math.cos(t), y + r * k * math.sin(t)) for i in range(points * 2) for t, k in ((math.radians(turn + 180 * i / points), 1 if i % 2 == 0 else inner),)]


# ---- arms -------------------------------------------------------------------------------------------------------------------------


def upper_arm_outline(s, n, girth): w, e = s.upper_arm * girth, s.elbow * girth; return [(-y, x) for x, y in segment(n, [(0, w * .86, w * .86), (.4, w, w), (1, e, e)], 26, e * .7)]


def forearm_outline(s, n, girth): e, w = s.elbow * girth, s.cuff * girth; q = segment(n, [(0, e, e), (.4, e, e), (1, w, w)], e * .7); return [(-y, x, True) if x == n else (-y, x) for x, y in q]


def draw_upper_arm(p, s, n, o, girth):
    """The blue sleeve, from the shoulder at (0, 0) to the elbow at (0, n), with a light along the outside."""
    w = s.upper_arm * girth; p.shape(upper_arm_outline(s, n, girth), 'ge_blue', ([c(o * w * .9, 0), (o * w * .78, n * .4), c(o * w * .82, n * .95), c(o * w * 1.3, n * .95), c(o * w * 1.3, 0)], 'ge_blue_lt'), line=False)


def draw_crease(p, s, n, o, girth):
    e = s.elbow * girth; p.mark([(-o * e * 1.0, n - 10), (-o * e * .72, n - 4), (-o * e * .40, n - 6)], width=FINE * 1.3)


def draw_forearm(p, s, n, o, girth):
    """The lower sleeve, with ``Shape.stripes`` gold stripes round the cuff. Its end is open: the hand goes under it."""
    e = s.elbow * girth; pitch, h = 15.5, 9.5; q = forearm_outline(s, n, girth)
    band = lambda y: ([c(-e * 1.3, y), (0, y + 5), c(e * 1.3, y), c(e * 1.3, y + h), (0, y + h + 5), c(-e * 1.3, y + h)], 'ge_gold')
    p.shape(q, 'ge_blue', *[band(n - 8 - h - pitch * i) for i in range(s.stripes)], line=False)


def draw_hand(p, s, o, look, hold='rest'):
    """A fat bare hand, hanging from the wrist at (0, 0). ``hold`` 'point' is the open hand. ``look``: 'front' shows the thumb, 'side' the back of the hand, 'back' the curled fingers."""
    P = lambda x, y: (-o * x * s.hand, y * s.hand); Q = lambda *q: [P(*k) if len(k) == 2 else c(*P(*k[:2])) for k in q]; shade = lambda y: (Q((-60, y, 1), (-20, y + 9), (12, y + 9), (60, y - 12, 1), (60, 130, 1), (-60, 130, 1)), 'ge_skin_sh')
    if hold == 'point':
        p.shape(Q((-24, -8, 1), (-27, 18), (-24, 44), (-20, 62), (-11, 66), (-6, 72), (3, 75), (9, 80), (17, 81), (21, 74), (20, 46), (22, 38, 1), (33, 46), (42, 43), (42, 33), (32, 18), (24, -8, 1)), 'ge_skin', (Q((-60, 10, 1), (-19, 16), (-16, 60), (-14, 90, 1), (-60, 90, 1)), 'ge_skin_sh'))
        for x, y in ((-10, 63), (4, 72)): p.mark(Q((x, y), (x - 1, y - 14), (x + 1, y - 28)))
        return
    if look == 'back':
        p.shape(Q((-26, -8, 1), (-31, 16), (-26, 40), (-10, 51), (4, 47, 1), (18, 46), (27, 37, 1), (35, 24), (34, 4), (24, -10, 1)), 'ge_skin', shade(36))
        p.mark(Q((-12, 30), (0, 20), (3, 4)), width=FINE * 1.2); p.mark(Q((4, 48), (6, 34), (-2, 25)), width=FINE * 1.2); p.mark(Q((1, 19), (14, 20), (27, 10)), width=FINE * 1.2); p.mark(Q((27, 37), (24, 28), (16, 21)), width=FINE * 1.2); return
    low = ((-14, 52), (-6, 49, 1), (4, 52), (12, 46, 1)) if look == 'front' else ((-20, 50), (-11, 48, 1), (-2, 54), (7, 48, 1), (16, 49), (22, 40, 1))
    p.shape(Q((-26, -8, 1), (-33, 12), (-31, 36), *low, (26, 38), (29, 28), (26, 22, 1), (37, 22), (41, 8), (35, -8), (24, -14, 1)), 'ge_skin', shade(37))
    p.mark(Q((26, 23), (19, 17), (17, 8)), width=FINE * 1.3)
    for x, y in [k[:2] for k in low if len(k) == 3][:2]: p.mark(Q((x, y), (x - 5, y - 11)), width=FINE)       # two fingers are enough: he is small on the screen


def draw_epaulette(p, v, i):
    """The gold shoulder piece of side ``i`` as he stands: the fringe, the ring and the button on top."""
    x, y, w, left, right = v.epaulettes[i]; s = v.s; w *= s.epaulette; top, low = y + 8, y + 12 + s.fringe; n = max(4, round(w / 8.4)); X = lambda k, a: x - w * .92 - left * a + (w * 1.84 + (left + right) * a) * k
    skirt = [c(X(0, 0), top), c(X(0, 1), low - 5)]
    for j in range(n): skirt += [(X((j + .2) / n, 1), low + 1), (X((j + .8) / n, 1), low + 1), c(X((j + 1) / n, 1), low - 5)]
    skirt[-1] = c(X(1, 1), low - 5); p.shape(skirt + [c(X(1, 0), top)], 'ge_gold', (S((X(0, 0) - 9, top), (X(1, 0) + 9, top), (X(1, 0) + 9, y + 19), (X(0, 0) - 9, y + 19)), 'ge_gold_sh'))
    for j in range(1, n): p.mark([(X(j / n, .1), top + 6), (X(j / n, 1), low - 4)], width=FINE * 1.35)
    p.shape(ell(x, y, w, 14.5), 'ge_gold', (ell(x, y - 26, w * 1.25, 30), 'ge_gold'), ([c(x - w - 5, y + 3), (x, y + 13), c(x + w + 5, y + 3), c(x + w, y + 30), c(x - w, y + 30)], 'ge_gold_sh')); p.disc(x, y - 6, round(w * .66, 2), 9.5, INK); p.disc(x, y - 8, round(w * .5, 2), 5, 'ge_gold')


# ---- legs -------------------------------------------------------------------------------------------------------------------------


def thigh_outline(s, n, girth): w = s.leg * girth; return segment(n, [(0, w * 1.1, w * 1.1), (.3, w * 1.08, w * 1.08), (.7, w * 1.05, w * 1.05), (1, w * 1.02, w * 1.02)], 12, 12)


def shin_outline(s, n, girth): w = s.leg * girth; return segment(n + 6, [(0, w * 1.02, w * 1.02), (.3, w * .99, w * .99), (.7, w * .95, w * .95), (1, w * .92, w * .92)], 12)


def draw_boot(p, v, i, pitch=0):
    """The round shiny boot of leg ``i``, where he stands."""
    s, (x0, x1), A, o = v.s, v.rest_legs[i]['toe'], v.rest_legs[i]['ankle'], v.boot_out[i]; f, top = s.floor, s.floor - s.sole; w = s.leg * v.leg_girth; toe, heel = (x1, x0) if o > 0 else (x0, x1); L = abs(toe - heel); H = 27 * s.boot; T = lambda k: toe - o * L * k
    upper = [c(heel, top), (heel + o * 1, top - H * .55), c(A[0] - o * w * .92, top - H), c(A[0] - o * w * .5, top - H - 2), (T(.40), top - H - 2), (T(.13), top - H * .74), (T(.015), top - H * .3), c(toe, top)]
    p.shape(rounded([(x0, top - 3), (x1, top - 3), (x1, f - LINE / 2), (x0, f - LINE / 2)], 5), 'ge_black'); a = heel + o * L * .27; p.shape([c(a - o * 4, f + 1), c(a - o * 4, f - 7), (a + o * 4, f - 6), c(a + o * 10, f + 1)], INK, line=False)
    p.shape(upper, 'ge_black', ([c(heel - o * 9, top - 7), c(toe + o * 9, top - 7), c(toe + o * 9, top + 9), c(heel - o * 9, top + 9)], 'ge_black_sh'))
    if v.name == 'back': p.disc(round(T(.27), 2), top - 17, 9.5, 3.6, 'ge_shine'); return
    p.out.append(f'<path d="{smooth(ell(T(.36), top - 15.5, 12.5, 4.6, 5 * o))}" fill="#ffffff"/><path d="{smooth(ell(T(.60), top - 21, 4.6, 2.2, -8 * o))}" fill="#ffffff"/>')


# ---- tunic ------------------------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False):
    """The waistband stays on the hips when the tunic lifts."""
    left, right = v.belt
    middle = sum(leg["hip"][0] for leg in v.rest_legs) / 2
    p.shape([c(left + 9, 163), (left + 7, 199), (left + 21, 222),
             (middle, 233), (right - 21, 222), (right - 7, 199),
             c(right - 9, 163)], "ge_black", line=ink)


def draw_torso(p, v):
    """The blue tunic from the shoulders to the belt."""
    x = [q[0] for q in v.torso]; p.shape(v.torso, 'ge_blue')
    if v.placket: p.mark(v.placket, width=FINE)
    for x, y in v.buttons: bead(p, x, y, v.s.button * v.squeeze, v.s.button, g=-20 if v.name == 'side' and y < 90 else 0)


def hem(v, x, y, up):
    """Where a point of the skirt goes when a thigh pushes it up. ``up`` is (at the back, at the front), from 0 to 1."""
    m = v.waist[0]; one, two = min(q[0] for q in v.skirt), max(q[0] for q in v.skirt); k = up[1] * (x - m) / (two - m) if x > m else up[0] * (m - x) / (m - one); low = max(0, (y - 190) / 72); return x + math.copysign(14, x - m) * k * low, y - 58 * k * low


def draw_skirt(p, v, up=(0, 0)):
    """The tunic under the belt. It swings about the waist, and a high thigh pushes its hem up."""
    k = v.s.flare; m = v.waist[0]; pts = [(m + (q[0] - m) * (k if q[1] > 200 else 1),) + tuple(q[1:]) for q in v.skirt]; soft = []
    for i, q in enumerate(pts):                     # the corners of the hem are a little round
        if len(q) < 3 or q[1] < 200: soft.append(q); continue
        a, b = [(q[0] + (r[0] - q[0]) * 8 / math.dist(q[:2], r[:2]), q[1] + (r[1] - q[1]) * 8 / math.dist(q[:2], r[:2])) for r in (pts[i - 1], pts[i + 1])]; soft += [c(*a), ((a[0] + b[0]) / 4 + q[0] / 2, (a[1] + b[1]) / 4 + q[1] / 2), c(*b)]
    pts = [hem(v, *q[:2], up) + tuple(q[2:]) for q in soft]
    p.shape(pts, 'ge_blue', (S((-300, 186), (300, 186), (300, 200), (-300, 200)), 'ge_blue_sh'))
    if v.low_buttons and v.placket: x = v.placket[-1][0]; p.mark([(x, 190), hem(v, x, 268, up)], width=FINE)
    for x, y in v.low_buttons: x, y = hem(v, x, y, up); bead(p, x, y, v.s.button * v.squeeze, v.s.button)


def draw_belt(p, v):
    (x0, x1), h, y = v.belt, v.s.belt, 176; p.shape(rounded([(x0, y - h), (x1, y - h), (x1, y + h), (x0, y + h)], 3), 'ge_black')


def draw_belt_keeper(p, v):
    if not v.keeper: return
    (x, w), y = v.keeper, 176
    for o in (-1, 1): p.shape(S((x + o * w, y - 10), (x + o * (w - 4), y - 10), (x + o * (w - 4), y + 11), (x + o * w, y + 11)), 'ge_gold', line=False)
    p.shape(S((x, y - 10), (x + 3, y - 2), (x + 4, y + 11), (x - 4, y + 11), (x - 3, y - 2)), 'ge_gold', line=False)


def draw_buckle(p, v):
    if not v.buckle: return
    (x, w), y, h = v.buckle, 174, 21; box = lambda a, b: rounded([(x - a, y - b), (x + a, y - b), (x + a, y + b), (x - a, y + b)], 4)
    p.shape(box(w, h), 'ge_gold', (S((x - w - 5, y + h - 7), (x + w + 5, y + h - 7), (x + w + 5, y + h + 9), (x - w - 5, y + h + 9)), 'ge_gold_sh')); q = w - 11 if w > 15 else w - 8; p.shape(box(q, h - 10), 'ge_black', line=False); p.mark(box(q, h - 10) + box(q, h - 10)[:1], width=FINE * 1.3)


def draw_sash(p, v):
    """The cream sash from his right shoulder to his left hip, with gold studs."""
    w = v.s.sash; thin = .5 if v.name == 'side' else 1; q = ribbon(v.sash, w, w * thin); o = 1 if v.name == 'back' else -1; half = [(x + o * w * 1.0, y + w * 1.42) + tuple(r) for x, y, *r in q]
    with OnFace(p, [(x, y + 14 if y == 176 else y) + tuple(r) for x, y, *r in v.torso]): p.shape(q, 'ge_cream', (half, 'ge_cream_sh'))
    for i, t in enumerate(v.studs): (x, y), g = on_arc(v.sash, t); k = 1 - (1 - thin) * t; bead(p, x, y, v.s.stud * (1 if thin == 1 else .55 + .45 * k), v.s.stud, g=0 if thin == 1 else -20)


def draw_ribbons(p, v):
    """The block of ribbons: three rows of flat colours on a dark ground."""
    if not v.ribbons: return
    x0, x1, y = v.ribbons; n = 5 if v.name != 'side' else 4; w, h = (x1 - x0) / n, 14.5; p.out.append(f'<rect x="{x0 - 2.5:g}" y="{y - 2.5:g}" width="{x1 - x0 + 3:g}" height="{h * 3 + 3:g}" fill="{INK}"/>')
    for r, row in enumerate(RIBBONS):
        for k, (ground, stripe) in enumerate(row[:n]):
            X, Y = x0 + k * w, y + r * h; p.out.append(f'<rect x="{X:g}" y="{Y:g}" width="{w - 2.4:.2f}" height="{h - 2.4:g}" fill="{ground}"/>')
            if stripe: p.out.append(f'<rect x="{X + (w - 2.4) * .34:.2f}" y="{Y:g}" width="{(w - 2.4) * .32:.2f}" height="{h - 2.4:g}" fill="{stripe}"/>')


def draw_ribbon_drop(p, x, y, w, h, ground, stripe):
    q = [c(x - w, y), c(x + w, y), c(x + w, y + h * .72), c(x, y + h), c(x - w, y + h * .72)]; p.shape(q, ground, ([c(x - w * .34, y - 5), c(x + w * .34, y - 5), c(x + w * .34, y + h + 5), c(x - w * .34, y + h + 5)], stripe), line=False); p.mark(q + q[:1], width=FINE)


def draw_medals(p, v):
    """Four round gold medals, each on its ribbon."""
    for (x, r), (ground, stripe) in zip(v.medals, MEDALS): draw_ribbon_drop(p, x, 112, r * .92, 17, ground, stripe)
    for x, r in v.medals: bead(p, x, 142, r, 10, 3.4)


def draw_star_medals(p, v):
    """Two gold stars on short ribbons, on his left breast."""
    if not v.stars: return
    (x0, x1), stars = v.stars; y = 42; w = (x1 - x0) / 5; p.out.append(f'<rect x="{x0 - 3:g}" y="{y - 3}" width="{x1 - x0 + 6:g}" height="25" fill="{INK}"/>')
    for k, colour in enumerate(('#3868c8', '#d8343a', '#3868c8', '#f4f1ea', '#d8343a')): p.out.append(f'<rect x="{x0 + k * w:.2f}" y="{y}" width="{w - (1.6 if k == 2 else 0):.2f}" height="19" fill="{colour}"/>')
    for x, y, r in stars: q = star(x, y + 1, 19, 5, r / 19); p.shape(q, 'ge_gold', line=False); p.mark(q + q[:1], width=FINE * 1.35); p.disc(x, y + 1, round(r * .24, 2), 4.8, 'ge_red')


def draw_order(p, v, i, up=(0, 0)):
    """The big star on the skirt of the tunic: 0 is gold with a red stone, 1 is silver with a blue stone."""
    if i >= len(v.orders): return
    x, r = v.orders[i]; R = (28, 26)[i]; k = r / R; x, y = (round(q, 2) for q in hem(v, x, 224, up)); fill, low, gem, light = (('ge_gold', 'ge_gold_sh', 'ge_red', None), ('ge_silver', 'ge_silver_sh', 'ge_sky', 'ge_sky_lt'))[i]
    q = star(x, y, R, 8, k, .60); p.shape(q, fill, line=False); 
    for j in range(8): a = [math.radians(45 * j - 90 + d) for d in (0, 22.5)]; p.shape(S((x, y), (x + k * R * math.cos(a[0]), y + R * math.sin(a[0])), (x + k * R * .6 * math.cos(a[1]), y + R * .6 * math.sin(a[1]))), low, line=False) if j % 8 in (2, 3, 4, 5) else None
    p.out.append(f'<path d="{smooth(q + q[:1], False)}" fill="none" stroke="{INK}" stroke-width="4.2"/>'); p.disc(x, y, round(10 * k, 2), 10, fill, FINE); p.disc(x, y, round(6.6 * k, 2), 6.6, gem)
    if light: p.disc(round(x - 1.5 * k, 2), y - 2, round(2.8 * k, 2), 2.4, light)


def draw_collar_back(p, v):
    """What shows behind his jaw, inside the collar, when his head turns."""
    H = HEADS[v.name]; pts = [q for top, _, low in H['collar'] for q in top + low]; x0, x1 = min(q[0] for q in pts) + 3, max(q[0] for q in pts) - 3
    p.shape([c(x0, -22), ((x0 + x1) / 2, -30), c(x1, -22 if v.name != 'quarter' else -4), c(x1, 14 if v.name != 'back' else 0), ((x0 + x1) / 2, 28 if v.name != 'back' else 10), c(x0, 6 if v.name != 'back' else 0)], 'ge_blue_sh')
    if v.name != 'back': a, b = {'front': (-40, 38), 'quarter': (-70, 26), 'side': (-60, 10)}[v.name]; p.shape(S((a, -30), (b, -30), (b, 10), (a, 12)), 'ge_skin_sh', line=False)


def draw_collar(p, v):
    """The stiff collar: gold along its edge, and a sprig of gold leaves on each side. It stands in front of his jaw."""
    H = HEADS[v.name]
    for (top, front, low), sprig in zip(H['collar'], list(H['sprigs']) + [None]):
        q = top + ([front] if front else []) + low; edge = top + ([front] if front else []); d = FINE * 5.4
        Pen.count += 1; k = Pen.count; p.shape(q, 'ge_blue', line=False); p.out.append(f'<clipPath id="k{k}"><path d="{smooth(q)}"/></clipPath><g clip-path="url(#k{k})"><path d="{smooth(edge, False)}" fill="none" stroke="{INK}" stroke-width="{d + 4:g}"/><path d="{smooth(edge, False)}" fill="none" stroke="{C["ge_gold"]}" stroke-width="{d:g}"/></g><path d="{smooth(q)}" fill="none" stroke="{INK}" stroke-width="{p.line}"/>')
        if sprig: leaves(p, sprig, 3 if abs(sprig[0][0] - sprig[2][0]) < 25 else 4, 11.5, 1.2)


# ---- head -------------------------------------------------------------------------------------------------------------------------


def skin(face):
    k = mix('ge_skin', 'ge_red', face.red); SHADE[k] = 1.0; return k


def draw_ear(p, H, s, face):
    """An ear behind the face. In quarter and side it is on the face, and ``draw_ear_front`` draws it."""
    for x, y, rx, ry in H['ears']: p.shape(ell(x, y, rx * s.ear, ry * s.ear), skin(face), (ell(x, y - 5, rx * s.ear, ry * s.ear), skin(face)))


def draw_ear_front(p, H, s, face):
    (x, y, rx, ry), (a, b) = H['ears'][0], H['ear_line']; rx, ry = rx * s.ear, ry * s.ear; p.shape(ell(x, y, rx, ry), skin(face), line=False)
    p.mark([a, (x - rx * .1, y + ry), (x - rx * .8, y + ry * .62), (x - rx, y - ry * .1), (x - rx * .6, y - ry * .8), (x + rx * .05, y - ry), b], width=LINE * .95)


def draw_hair(p, H):
    """Grey hair under the cap, with a row of round locks at its end."""
    for q in H['hair']:
        low = H['hair_low']; x = [k[0] for k in q]
        p.shape(q, 'ge_hair', *([(low, 'ge_hair_sh')] if low else [(S((min(x) - 9, -98), (max(x) + 9, -98), (max(x) + 9, -70), (min(x) - 9, -70)), 'ge_hair_sh')]))


def draw_eyes(p, H, s, face):
    for x, y, rx, ry, o in H['eyes']:
        k = face.eyes or 1; rx, ry = rx * s.eye * k, ry * s.eye * k; q = ell(x, y, rx, ry)
        if not face.eyes: p.shape(q, skin(face), line=False); p.mark([(x + rx * .95 * math.cos(t), y - 1 + ry * .5 * math.sin(t)) for t in (.1, .7, 1.2, 1.94, 2.44, 3.04)], width=LINE); continue
        r = s.pupil * face.pupil; px, py = x + o * rx * .34 + face.look[0], y + 1 + face.look[1]; low = y - ry + 2 * ry * face.lid
        p.shape(q, 'ge_white', (ell(px, py, r * min(1, rx / 17), r), 'ge_ink'), *([(S((x - 40, y - 40), (x + 40, y - 40), (x + 40, low), (x - 40, low)), 'ge_ink'), (S((x - 40, y - 40), (x + 40, y - 40), (x + 40, low - 5), (x - 40, low - 5)), skin(face))] if face.lid else []))


def draw_brows(p, H, s, face):
    """Heavy black brows, thick at the nose."""
    for i, (x, y, rx, ry, o) in enumerate(H['eyes']):
        y0 = y - 24 - face.brow - (face.lift if i == 0 else 0); f = face.frown; a, b = (x + o * rx * 1.16, y0 + f), (x - o * rx * 1.42, y0 - f * .18); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2); w = s.brow
        p.shape([c(a[0], a[1] - w * 1.25), (m[0], m[1] - w), c(b[0], b[1] - w * .7), c(b[0] + o * 2, b[1] + w * .7), (m[0], m[1] + w), c(a[0], a[1] + w)], INK, line=False)
    if face.frown > 14 and len(H['eyes']) > 1: (a, _, ra, _, _), (b, y, rb, _, _) = H['eyes']; m = (a + ra + b - rb) / 2; [p.mark([(m + d, y - 18), (m + d * .8, y - 6)], width=FINE) for d in (-3, 3)]


def draw_nose(p, H, s):
    x, y, rx, ry = H['nose']; k = s.nose; rx, ry = rx * k, ry * k; p.shape(ell(x, y, rx, ry), 'ge_nose_sh', (ell(x, y - 8 * k, rx * 1.03, ry), 'ge_nose')); p.out.append(f'<path d="{smooth(ell(x, y - ry * .55, 11 * k, 4.8 * k, 4))}" fill="{C["ge_nose_lt"]}"/>')


def mouth_outline(H, face):
    """A wide box with round corners. ``smile`` and ``smirk`` move its corners up."""
    x, y, w = H['mouth']; w *= face.wide; h = face.mouth; y += face.drop; bend = lambda u: (abs(u) ** 2 - .35) * face.smile + (face.smirk * max(0, -u) ** 1.5); e = .52 if face.bite else .72
    pts = [(math.copysign(abs(math.cos(t)) ** e, math.cos(t)), math.copysign(abs(math.sin(t)) ** e, math.sin(t))) for t in (math.tau * i / 16 for i in range(16))]
    return [(x + u * w, y + k * h * (1 - .1 * abs(u)) - bend(u)) for u, k in pts], bend


def draw_mouth(p, H, s, face):
    x, y, w = H['mouth']; w *= face.wide; y += face.drop; q, bend = mouth_outline(H, face); at = lambda u, k: (x + u * w, y + k - bend(u)); us = (-1, -.5, 0, .5, 1)
    if not face.mouth: p.mark([at(u, 0) for u in us], width=LINE * .95); p.mark([(x - w * .3, y + 11), (x, y + 12.5), (x + w * .3, y + 11)], 'ge_skin_sh', FINE * 1.4); return
    p.shape(q, 'ge_teeth' if face.bite else 'ge_mouth', line=False)
    with OnFace(p, q):
        n = max(2, round(s.teeth * H['columns'] * (min(1, face.wide) if face.bite else 1))); h = face.mouth
        if face.bite:
            p.shape([c(*at(-1.1, h * .72)), at(0, h * .78), c(*at(1.1, h * .72)), c(*at(1.1, h * 1.6)), c(*at(-1.1, h * 1.6))], 'ge_teeth_sh', line=False); p.mark([at(u * 1.05, 0) for u in us], width=4)
            for i in range(1, n): u = -1 + 2 * i / n; p.mark([at(u, -h * 1.3), at(u, h * 1.3)], width=4)
        elif h > 12:
            p.shape(ell(x + 2, y + h * .95, w * .6, h * .55), 'ge_tongue', line=False)
            if face.wide > .5:
                t = h * .42; p.shape([c(*at(-1.1, -h * 1.4)), c(*at(1.1, -h * 1.4)), c(*at(1.1, -h + t * 1.2)), at(0, -h + t * 1.35), c(*at(-1.1, -h + t * 1.2))], 'ge_teeth', line=False); p.mark([at(-1.1, -h + t * 1.2), at(0, -h + t * 1.35), at(1.1, -h + t * 1.2)], width=4)
                p.shape([c(*at(-1.1, h - t * .5)), at(0, h - t * .35), c(*at(1.1, h - t * .5)), c(*at(1.1, h * 1.5)), c(*at(-1.1, h * 1.5))], 'ge_teeth', line=False); p.mark([at(-1.1, h - t * .5), at(0, h - t * .35), at(1.1, h - t * .5)], width=4)
                for i in range(1, n): u = -1 + 2 * i / n; p.mark([at(u, -h * 1.3), at(u, -h + t * 1.3)], width=4); p.mark([at(u, h - t * .4), at(u, h * 1.3)], width=4)


#: The bald top of his head: (left end, top, right end). The cap hides it until it lifts.
DOME = dict(front=((-82, -156), (-2, -222), (78, -156)), quarter=((-142, -140), (-50, -220), (31, -156)), side=((-142, -140), (-58, -218), (28, -156)), back=((-90, -112), (-2, -212), (88, -112)))
#: What hair is left on it: where each one grows on the dome, from -1 to 1, and which way its tip goes.
LAST_HAIRS = ((-.22, -26, -20), (.0, 4, -30), (.2, 26, -16))


def draw_brows_over(p, H, s, face):
    Pen.count += 1; k = f'k{Pen.count}'; x = [q[0] for q in H['face']]
    p.out.append(f'<clipPath id="{k}"><path d="M{min(x) + LINE} -230H{max(x) - LINE * .5}V0H{min(x) + LINE}Z"/></clipPath><g clip-path="url(#{k})">'); draw_brows(p, H, s, face); p.out.append('</g>')


def draw_dome(p, v):
    (x0, y0), (m, top), (x1, y1) = DOME[v.name]; h = lambda y: top + (y0 - top) * y; k = skin(v.a.face)
    p.shape([c(x0, y0 + 30), (x0, y0), (x0 + (m - x0) * .16, h(.45)), (x0 + (m - x0) * .52, h(.1)), (m, top), (m + (x1 - m) * .48, h(.1)), (m + (x1 - m) * .84, h(.45)), (x1, y1), c(x1, y1 + 30)], k)
    p.shape([(m + 14, h(.2)), (m + 34, h(.17)), (m + 44, h(.32)), (m + 28, h(.34))], 'ge_white', line=False)
    for at, dx, dy in LAST_HAIRS:
        x = m + at * (x1 - x0) / 2; y = h(at * at * .55); p.mark([(x, y + 3), (x + dx * .35, y + dy * .75), (x + dx, y + dy)], width=LINE * .8)


def draw_head(p, v):
    """His head without the cap."""
    H, s, face = HEADS[v.name], v.s, v.a.face; k = skin(face); draw_dome(p, v)
    if not H['ear_line']: draw_ear(p, H, s, face)
    if v.name == 'back': p.shape(H['face'], k, (S((-120, -22), (120, -22), (120, 0), (-120, 0)), 'ge_skin_sh')); draw_hair(p, H); return
    p.shape(H['face'], k, *([([(x, y + 9 - face.cap) + tuple(r) for x, y, *r in H['peak']], 'ge_skin_sh')] if face.cap < 30 else []), line=False)   # the shadow of the peak
    with OnFace(p, H['face']): draw_eyes(p, H, s, face); draw_brows(p, H, s, face); draw_mouth(p, H, s, face)
    lo, hi = DOME[v.name][0][0], DOME[v.name][2][0]; lo = max(lo, H['face'][0][0]); p.shape(S((lo + LINE * .8, -166), (hi - LINE * .8, -166), (hi - LINE * .55, -147), (lo + LINE * .55, -147)), k, line=False); draw_brows_over(p, H, s, face)   # no line where the dome meets his forehead
    draw_hair(p, H)
    if H['ear_line']: draw_ear_front(p, H, s, face)
    draw_nose(p, H, s)


# ---- cap --------------------------------------------------------------------------------------------------------------------------


def draw_crown(p, H, s):
    """The big blue top, wider than his head: a light along its upper edge and a dark underside."""
    q = H['crown']; x = [k[0] for k in q]; y = [k[1] for k in q]; mx, my, base = (min(x) + max(x)) / 2, (min(y) + max(y)) / 2, max(y); size = lambda k: (mx + (k[0] - mx) * s.cap, base + (k[1] - base) * s.cap_height) + tuple(k[2:]); q = [size(k) for k in q]; mx, my = size((mx, my))
    core = [(mx + (k[0] - mx) * .965, my + (k[1] - my) * .81) + tuple(k[2:]) for k in q]; g = math.radians(H['tilt']); T = lambda a, b: c(mx + a * math.cos(g) - b * math.sin(g), my + 6 + a * math.sin(g) + b * math.cos(g))
    p.shape(q, 'ge_blue_lt', ([T(-300, 0), T(300, 0), T(300, 300), T(-300, 300)], 'ge_blue_sh'), (core, 'ge_blue'))


def draw_band(p, H, s):
    """The band of the cap, with the gold laurel and the gold cord."""
    p.shape(H['band'], 'ge_blue_sh'); w = 11
    p.shape(ribbon(H['laurel'], w), INK, line=False); a, m, b = H['laurel']
    if H['tilt']: leaves(p, H['laurel'], 7 if H['tilt'] > -20 else 5, 18)
    else: end = on_arc(H['laurel'], .5)[0]; q = on_arc(H['laurel'], .25)[0]; r = on_arc(H['laurel'], .75)[0]; back = H['cord'] is None; leaves(p, (a, q, end), 5, 14 if back else 17); leaves(p, (b, r, end), 5, 14 if back else 17)
    if H['cord']: q = ribbon(H['cord'], 4.4); p.shape(q, 'ge_gold', line=False); p.mark(q + q[:1], width=FINE)


def draw_badge(p, H, s):
    """The mark of the Gate Administration in a gold ring."""
    if not H['badge']: return
    x, y, rx = H['badge']; k = rx / 30; y += (1 - s.cap_height) * 90; p.disc(x, y, round(33 * k, 2), 33, 'ge_gold_sh', LINE); p.disc(x, y - 1.5, round(31 * k, 2), 31, 'ge_gold'); p.disc(x, y, round(23.5 * k, 2), 23.5, 'ge_blue', FINE * 1.6)
    marks.gate_administration(p, x, y + 2, 17.5, 'ge_gold', k)


def draw_peak(p, H, s):
    """The shiny black peak over his brows."""
    if not H['peak']: return
    q = H['peak']; top = -146; low = [(x, top + (y - top) * s.peak if y > top else y) + tuple(r) for x, y, *r in q]; p.shape(low, 'ge_black', ([(x, y + 15) + tuple(r) for x, y, *r in low], 'ge_black_sh'))
    a, m, b = H['shine']; one = [on_arc((a, m, b), t)[0] for t in (.25, .5, .75)]; two = [on_arc(((a[0] + 12, a[1] - 2), (m[0], m[1] - 3.5), b), t)[0] for t in (.75, .5, .25)]; p.shape([c(*a), *map(tuple, one), c(*b), *map(tuple, two), c(a[0] + 12, a[1] - 2)], 'ge_shine', line=False)


def draw_cap(p, v):
    """The whole cap. It is its own part, so it can lag behind his head or fly off. ``Face.cap`` lifts it."""
    H, s, up = HEADS[v.name], v.s, v.a.face.cap; knobs = lambda: [bead(p, *k, line=LINE * .9) for k in H['knobs']]
    if up: p.out.append(f'<g transform="translate(0 {-up:g})">')
    if v.name == 'back': draw_band(p, H, s); knobs(); draw_crown(p, H, s)
    else: draw_crown(p, H, s); draw_band(p, H, s); draw_badge(p, H, s); draw_peak(p, H, s); knobs()
    if up: p.out.append('</g>')
