"""Sybil in five views (``rear`` is the three-quarter view from behind): a round cloud of plum curls, gold rings, and a violet tunic with one gold stripe and gold cuffs.

Units: pixels of her turnaround. Her chin is near (0, 0), +y is down, the floor is 616, and she faces +x in the three-quarter and side
views. Index 0 is her right side, which is near us; 1 is far.
``Shape`` holds what you change to change her, ``Face`` is what her face says, ``VIEWS`` says where her landmarks are, and ``PUFFS`` has
each curl of her hair.
"""
import math
from dataclasses import dataclass, field

from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, c, smooth
from .._cast.cloth import BendPen
from .._cast.palette import register

# Jon, 2027-01-01: not purple. Her first colours are her look ``violet`` (``_cast/swaps.py``).
register(sy_tunic='#e2603a', sy_tunic_sh='#b84c34', sy_gold='#ffe08a', sy_gold_sh='#f0c16c', sy_cloth='#37363c', sy_cloth_sh='#29282e', sy_sole='#25242a', sy_skin='#a9674a', sy_skin_sh='#8a4f38', sy_nose='#6d3626',
         sy_hair='#3d2226', sy_hair_lt='#7c4038', sy_hair_sh='#271316', sy_brow='#22110f', sy_lip='#b23a6a', sy_lip_sh='#8b2951', sy_white='#fffaf0', sy_iris='#98591c', sy_pupil='#3a1a10',
         sy_shoe='#ffe08a', sy_shoe_sh='#f0c16c', sy_ring='#ffd23c', sy_ring_sh='#f0b32f',
         # Only her disguises have these (``wardrobe.py``).
         sy_shirt='#fbf4e6', sy_shirt_sh='#d8ccba', sy_vest='#6a3a78', sy_lapel='#c69a6c', sy_lining='#3a2a2a', sy_button='#ffd23c', sy_tie='#3f7a5a', sy_scarf='#b8323e', sy_scarf_sh='#8c2230',
         sy_hat='#96703e', sy_hat_sh='#74542c', sy_band='#54322a', sy_visor='#23233a', sy_frame='#f0804a', sy_gem='#9af0dc')
for k in [k for k in C if k.startswith('sy_')]: SHADE[k] = 1.0
LINE, HEAD, FINE = 5.8, 5.2, 2.6                     # her outline, the lines of her head, the marks
S = lambda *q: [c(*p) for p in q]
mirror = lambda pts, m=0: [(2 * m - q[0], q[1]) + tuple(q[2:]) for q in pts]
both = lambda left: left + mirror(left)[::-1]        # a closed shape from its left half, top to bottom


@dataclass(frozen=True)
class Shape:
    sleeve: float = 16.5;  cuff: float = 19.5;  hand: float = 1.1
    thigh: float = 33;     knee: float = 18.5;  calf: float = 23.5;  ankle: float = 19.5;  hem: float = 22
    floor: float = 616;    sole: float = 11


@dataclass(frozen=True)
class Face:
    """What her face says. 0 is at rest (a small, knowing smile); + is up, wide or happy."""
    eyes: float = 1.0
    look: float = 0
    brow: float = 0
    frown: float = 0
    mouth: float = 0
    smile: float = 0


FACES = dict(calm={}, smug=dict(eyes=.8, brow=3, frown=2, smile=4), happy=dict(eyes=.95, brow=4, frown=-3, smile=4, mouth=5), determined=dict(eyes=.85, frown=5, brow=-2, smile=-4), angry=dict(eyes=.85, frown=9, brow=-3, smile=-9, mouth=4),
             surprised=dict(eyes=1.25, brow=7, frown=-5, mouth=8, smile=-5), pained=dict(eyes=.35, frown=-7, mouth=5, smile=-9), worried=dict(eyes=1.05, frown=-9, brow=3, smile=-7), thinking=dict(eyes=.95, look=2.5, brow=3, frown=2, smile=-2),
             speak=dict(mouth=6, smile=1), asleep=dict(eyes=0, brow=1))


@dataclass(frozen=True)
class Outfit:
    """What she wears. The drawing of all but the tunic is in ``wardrobe.py``."""
    cut: str = "tunic"        # tunic, jacket, frock (a coat to the knee), long (a coat to the shin), suit (the wetsuit)
    hat: str = None           # fedora, cap
    glasses: bool = False
    scarf: bool = False
    tie: str = None           # bow, cravat
    moustache: bool = False
    circlet: bool = False
    rings: bool = True
    hair: float = 1.0         # how large her hair is


@dataclass(frozen=True)
class Sybil:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    outfit: Outfit = Outfit()
    tunic: bool = True         # False: she is in the dark undershirt that she has on under it
    line: float = LINE
    head_size: float = 1.0
    fine: float = FINE

    def pen(self): return BendPen(self.line, self.fine)


# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# ``wide``: how thick arms and legs are in this view. ``toe``: how far the foot goes to the left and right on the floor.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-59, 62), elbow=(-68, 148), wrist=(-97, 251), out=-1), dict(shoulder=(59, 62), elbow=(68, 148), wrist=(97, 251), out=1)),
        legs=(dict(hip=(-34, 236), knee=(-39, 385), ankle=(-43, 565), toe=(-78, -17), foot='front'), dict(hip=(34, 236), knee=(39, 385), ankle=(43, 565), toe=(17, 78), foot='front')),
        waist=(0, 155), hips=(-67, 67), neck=(-18, 18), wide=(.92, 1)),
    quarter=dict(
        arms=(dict(shoulder=(-74, 62), elbow=(-84, 150), wrist=(-99, 252), out=-1), dict(shoulder=(31, 66), elbow=(39, 150), wrist=(67, 249), out=1)),
        legs=(dict(hip=(-36, 236), knee=(-57, 385), ankle=(-73, 565), toe=(-100, -20), foot='side'), dict(hip=(24, 236), knee=(4, 385), ankle=(4, 565), toe=(-20, 69), foot='side')),
        waist=(0, 155), hips=(-72, 53), neck=(-37, 0), wide=(1.14, 1.03)),
    side=dict(
        arms=(dict(shoulder=(-40, 60), elbow=(-39, 150), wrist=(-37, 250), out=-1), dict(shoulder=(-30, 60), elbow=(-29, 150), wrist=(-27, 250), out=-1)),
        legs=(dict(hip=(-29, 236), knee=(-41, 385), ankle=(-50, 565), toe=(-81, 25), foot='side'), dict(hip=(-29, 236), knee=(-41, 385), ankle=(-50, 565), toe=(-81, 25), foot='side')),
        waist=(-22, 158), hips=(-72, 17), neck=(-50, -13), wide=(1.26, 1.2)),
    back=dict(
        arms=(dict(shoulder=(59, 62), elbow=(69, 148), wrist=(97, 253), out=1), dict(shoulder=(-59, 62), elbow=(-69, 148), wrist=(-97, 253), out=-1)),
        legs=(dict(hip=(34, 236), knee=(38, 385), ankle=(43, 565), toe=(16, 78), foot='back'), dict(hip=(-34, 236), knee=(-38, 385), ankle=(-43, 565), toe=(-78, -16), foot='back')),
        waist=(0, 157), hips=(-67, 67), neck=(-19, 19), wide=(.92, 1)),
    rear=dict(
        arms=(dict(shoulder=(41, 63), elbow=(42, 152), wrist=(61, 252), out=1), dict(shoulder=(-42, 64), elbow=(-38, 150), wrist=(-55, 250), out=-1)),
        legs=(dict(hip=(17, 236), knee=(13, 385), ankle=(12, 565), toe=(-14, 74), foot='side'), dict(hip=(-31, 236), knee=(-36, 385), ankle=(-38, 565), toe=(-64, -10), foot='back')),
        waist=(-3, 157), hips=(-62, 48), neck=(-19, 16), wide=(1.14, 1.04)))

# ---- arms -------------------------------------------------------------------------------------------------------------------------


def limb(n, widths, cap=14, end=0):
    """The outline of a limb along +y from (0, 0) to (0, n). ``widths``: (part of the length, half width)."""
    left = [(-w, n * t) for t, w in widths]; right = [(w, n * t) for t, w in widths[::-1]]; w0, w1 = widths[0][1], widths[-1][1]
    if end: tip = [(-w1 * .72, n + end * .72), (0, n + end), (w1 * .72, n + end * .72)]
    else: left[-1], right[0], tip = c(*left[-1]), c(*right[0]), []
    return left + tip + right + [(w0 * .72, -cap * .72), (0, -cap), (-w0 * .72, -cap * .72)]


def upper_arm(v, n): w = v.s.sleeve * v.wide[0]; return limb(n, ((0, w), (.4, w * .98), (1, w * .92)), 20, 14)
def forearm(v, n): w = v.s.sleeve * v.wide[0]; return limb(n, ((0, w * .92), (.45, w * 1.02), (1, w * .96)), 14)


def draw_upper(p, v, n): p.shape(upper_arm(v, n), *(('sy_tunic',) if v.a.tunic else ('sy_skin', (S((-60, -40), (60, -40), (60, n * .52), (-60, n * .52)), 'sy_cloth'))), line=False)


def draw_forearm(p, v, n, o):
    if not v.a.tunic: p.shape(forearm(v, n), 'sy_skin', line=False); return
    p.shape(forearm(v, n), 'sy_tunic', line=False); w = v.s.sleeve
    p.shape([c(-o * w * .7, -10), (-o * w * .1, 0), c(o * w * .45, 2), (-o * w * .1, 5)], 'sy_tunic_sh', line=False); p.shape([c(-o * w * .6, 4), (0, 10), c(o * w * .3, 9), (-o * w * .1, 14)], 'sy_tunic_sh', line=False)


def draw_cuff(p, v, n):
    """The wide gold cuff. Frame: the elbow is (0, 0) and the wrist is (0, n)."""
    w = v.s.cuff * (.4 + .6 * v.wide[0]); p.shape(rounded([(-w * .97, n - 32), (w * .97, n - 32), (w * .93, n + 2), (-w * .93, n + 2)], 4), 'sy_gold')

# ---- legs -------------------------------------------------------------------------------------------------------------------------


def thigh(v, n): s, k = v.s, v.wide[1]; return limb(n, ((0, s.thigh * k), (.3, s.thigh * .87 * k), (.65, s.thigh * .74 * k), (1, s.knee * k)), 16, 16)
def shin(v, n): s, k = v.s, v.wide[1]; return limb(n, ((0, s.knee * k), (.28, s.calf * k), (.75, s.ankle * k), (1.03, s.hem * k)), 16)


def draw_shin(p, v, n, o):
    """The lower trouser leg with its folds. ``o``: the way of the outside of the leg."""
    w = v.s.knee; fold = lambda *q: ([(o * x, y) + tuple(e) for x, y, *e in q], 'sy_cloth_sh')
    p.shape(shin(v, n), 'sy_cloth', fold((w * .75, 12, 1), (w * .35, 14), (-w * .3, -6, 1), (w * .3, 2)), fold((-w * .9, -2, 1), (-w * .5, 10), (-w * .15, 26, 1), (-w * .55, 18)), fold((w * .9, n - 26, 1), (w * .4, n - 32), (0, n - 58, 1), (w * .3, n - 46)), line=False)


def draw_shoe(p, v, i, pitch=0):
    """A gold shoe on a dark sole, as she stands."""
    J = v.rest_legs[i]; x, y = J['ankle']; x0, x1 = J['toe']; f = v.s.floor; t = f - v.s.sole
    if J['foot'] == 'side':
        w = (x1 - x0) / 115; heel = x0 + 50 * w
        p.shape([c(x - 26 * v.wide[1] + 2, y - 6), (x0 + 1, t - 24), c(x0 + 1, t + 2), c(x1 - 1, t + 2), (x1 - 4, t - 9), (x1 - 22 * w, t - 19), (x1 - 40 * w, t - 28), c(x + 24, y - 6)], 'sy_shoe', ([c(x0 - 5, t - 34), (x0 + 30 * w, t - 14), (x1 - 40 * w, t - 7), c(x1 + 5, t - 8), c(x1 + 5, t + 9), c(x0 - 5, t + 9)], 'sy_shoe_sh'))
        p.mark([(x0 + 38 * w, t - 26), (x1 - 46 * w, t - 14), (x1 - 26 * w, t - 17)], 'sy_shoe_sh', FINE)
        p.shape([c(x0 - 1, t), c(x1 + 1, t), (x1, f - 5), c(x1 - 6, f), c(heel + 5, f), c(heel, f - 3), c(heel - 6, f), c(x0 + 2, f)], 'sy_sole'); return
    p.shape([c(x - 25, y - 6), (x0 + 7, t - 24), (x0 + 2, t - 9), c(x0 + 2, t + 2), c(x1 - 2, t + 2), (x1 - 2, t - 9), (x1 - 7, t - 24), c(x + 25, y - 6)], 'sy_shoe', (S((x0 - 5, t - 10), (x1 + 5, t - 10), (x1 + 5, t + 8), (x0 - 5, t + 8)), 'sy_shoe_sh'))
    if J['foot'] == 'front': p.mark([(x0 + 13, t - 16), ((x0 + x1) / 2, t - 11), (x1 - 13, t - 16)], 'sy_shoe_sh', FINE)
    p.shape(rounded([(x0, t - 1), (x1, t - 1), (x1, f), (x0, f)], 8), 'sy_sole')


def draw_hips(p, v, ink=False):
    x0, x1 = v.hips; m = (v.rest_legs[0]['hip'][0] + v.rest_legs[1]['hip'][0]) / 2
    p.shape([c(x0 + 18, 196), (x0 + 5, 216), (x0, 240), (x0 + 5, 254), (m, 256), (x1 - 5, 254), (x1, 240), (x1 - 5, 216), c(x1 - 18, 196)], 'sy_cloth', line=ink)

# ---- tunic ------------------------------------------------------------------------------------------------------------------------


CHEST = dict(
    front=both([c(-30, 27), (-54, 34), (-63, 44), (-58, 64), (-54, 85), (-45, 106), (-37, 126), c(-35, 151)]),
    quarter=[c(-48, 25), (-72, 33), (-88, 48), (-76, 78), (-55, 98), (-44, 114), (-37, 132), c(-36, 151), c(37, 151), (37, 134), (41, 114), (50, 96), (54, 79), (50, 64), (42, 51), (30, 40), c(9, 30)],
    side=[c(-59, 27), (-70, 45), (-74, 68), (-70, 90), (-62, 108), (-58, 130), c(-57, 153), c(14, 155), (13, 132), (15, 112), (22, 95), (28, 80), (23, 64), (10, 50), c(-9, 35)],
    back=both([c(-31, 26), (-56, 34), (-64, 44), (-60, 64), (-53, 86), (-43, 106), (-36, 128), c(-34, 152)]),
    rear=[c(-28, 27), (-50, 36), (-62, 52), (-56, 74), (-44, 96), (-33, 118), (-30, 136), c(-30, 153), c(26, 154), (26, 122), (34, 92), (56, 64), (47, 41), c(27, 28), (0, 31)])
BEHIND = ('back', 'rear')
SPINE = dict(back=[(0, 46), (-1, 100), (0, 152)], rear=[(-19, 44), (-18, 90), (-11, 130), (-10, 152)])


def _shirt(n):
    """The outline of the chest, with a scooped neck, that goes on down to the hips."""
    x0, x1 = VIEWS[n]['hips']; q = CHEST[n]; low = max(y for _, y, *_ in q); k = next(i for i, m in enumerate(q) if m[1] > 145)
    return [m for m in q[:k]] + [(x0 + 24, 156), (x0 + 12, 186), c(x0 + 6, 222), c(x1 - 6, 222), (x1 - 12, 186), (x1 - 24 + (6 if n == 'side' else 0), 156)] + [m for m in q[k:] if m[1] <= 145]


#: The gold stripe, and where its colour is darker, under her bust.
STRIPE = dict(front=both([c(-15, 28), (-19, 52), (-21, 74), (-18, 100), (-14, 124), c(-13, 153)]),
              quarter=[c(-13, 28), (0, 50), (8, 67), (9, 85), (6, 105), (7, 128), c(8, 153), c(31, 153), (31, 130), (33, 113), (39, 96), (43, 79), (38, 62), (25, 45), c(9, 28)],
              side=[c(-14, 32), (3, 53), (14, 68), (17, 83), (10, 103), (7, 126), c(7, 156), c(30, 156), c(40, 80), c(4, 32)])
UNDER = dict(front=[c(-80, 74), (-54, 85), (-34, 89), (-18, 85), (0, 84), (18, 85), (34, 89), (54, 85), c(80, 74), c(80, 160), c(-80, 160)], quarter=[c(-90, 76), (-48, 84), (-22, 90), (4, 86), (26, 83), (46, 86), c(60, 78), c(60, 160), c(-90, 160)],
             side=[c(-20, 82), (-4, 90), (14, 87), c(36, 80), c(36, 160), c(-20, 160)])
#: The shadow of her bust on the stripe.
SHADOW = dict(front=[c(-20.5, 84), (0, 81), c(20.5, 84), c(17.6, 103), (0, 106), c(-17.6, 103)], quarter=[c(9, 84), (26, 81), c(43.5, 84), c(35.5, 104), (20, 106), c(6.2, 104)], side=[c(16, 84), (24, 82), c(45, 80), c(45, 106), c(9, 104)])
#: Her undershirt: all of her body from the neck to the hips.
SHIRT = {n: _shirt(n) for n in CHEST}
#: The points of ``STRIPE`` that are its two edges.
SIDES = dict(front=((0, 6), (6, 12)), quarter=((0, 7), (7, 14)), side=((0, 7),))


def draw_chest(p, v):
    n = v.name
    if not v.a.tunic: p.shape(SHIRT[n], 'sy_cloth'); return
    if n in BEHIND: p.shape(CHEST[n], 'sy_tunic'); p.mark(SPINE[n], 'sy_tunic_sh', FINE); return
    p.shape(CHEST[n], 'sy_tunic', (UNDER[n], 'sy_tunic_sh'), (STRIPE[n], 'sy_gold'), ([q for q in SHADOW[n]], 'sy_gold_sh'))
    for a, b in SIDES[n]: p.mark([tuple(q[:2]) for q in STRIPE[n][a:b]], INK, p.line * .75)


#: Where a sleeve that hangs has no line: the cloth goes on from the chest to it.
SHOULDER = dict(front=[(-70, 49), (-62, 43), (-54, 43), (-51, 52), (-53, 62), (-66, 66), (-73, 58)], back=[(70, 49), (62, 43), (54, 43), (51, 52), (53, 62), (66, 66), (73, 58)])
#: The inner edges of the near sleeve as it hangs, and the seam of its shoulder.
CREASE = dict(quarter=([(-53, 67), (-54, 88), (-59, 112)],), side=([(-18, 72), (-17, 104), (-20, 140)], [(-61, 72), (-61, 104), (-60, 140)]), rear=([(20, 70), (21, 104), (23, 142)],))
SEAMS = dict(quarter=[(-66, 37), (-55, 46), (-51, 62)], side=[(-58, 50), (-40, 41), (-22, 52)], rear=[(40, 40), (25, 47), (20, 64)])


def draw_shoulder(p, v, i):
    """From the front and from behind, a sleeve that hangs is behind the chest."""
    q = SHOULDER[v.name]; p.shape(q if i == 0 else mirror(q), 'sy_tunic', line=False)


def draw_creases(p, v):
    for q in CREASE[v.name]: p.mark(q, INK, p.line)
    p.mark(SEAMS[v.name], 'sy_tunic_sh', FINE)


COLLAR = dict(front=both([c(0, 9), c(-26, 5), (-28, 16), c(-31, 27), (-16, 31), c(0, 32)]), quarter=[c(-47, 4), (-20, 10), c(6, 9), (7, 20), c(10, 30), (-4, 32), (-24, 31), c(-49, 25), (-48, 14)],
              side=[c(-58, 8), (-34, 11), c(-11, 17), (-10, 26), c(-8, 36), (-34, 33), c(-60, 27)], back=both([c(0, 9), c(-24, 6), (-26, 16), c(-31, 26), (-16, 30), c(0, 31)]), rear=[c(-26, 6), (0, 9), c(23, 12), (24, 20), c(27, 28), (0, 30), c(-29, 27), (-27, 16)])
BAND = dict(front=[c(-40, 0), c(40, 0), c(40, 13), (0, 17), c(-40, 13)], quarter=[c(-60, -4), c(20, 0), c(20, 17), (-20, 18), c(-60, 11)], side=[c(-70, 0), c(0, 6), c(0, 24), (-34, 18), c(-70, 14)], back=[c(-40, 0), c(40, 0), c(40, 13), (0, 16), c(-40, 13)], rear=[c(-40, -4), c(40, 4), c(40, 19), (0, 16), c(-40, 11)])
PANEL = dict(front=S((-15, 4), (15, 4), (15, 40), (-15, 40)), quarter=S((-17, 4), (20, 4), (20, 40), (-16, 40)), side=S((-18, 8), (0, 8), (0, 42), (-17, 42)))


def draw_collar(p, v):
    p.shape(COLLAR[v.name], 'sy_tunic_sh', (BAND[v.name], 'sy_gold'), *([(PANEL[v.name], 'sy_gold')] if v.name in PANEL else []))
    x = {'front': (-15, 15), 'quarter': (-17,), 'side': (-18,)}.get(v.name, ())
    for a in x: p.mark([(a, 16), (a + (1 if v.name != 'front' else 0), 31)], INK, FINE)


def draw_neck(p, v):
    x0, x1 = v.neck; top = -8 if v.name in ('quarter', 'side') else -40; m = 0 if v.a.tunic else 13; p.shape([c(x0, top), c(x1, -36), (x1, 8), (x1 + m * .3, 22), c(x1 + m, 38), c(x0 - m, 38), (x0 - m * .3, 22), (x0, 8)], 'sy_skin', *([([c(x0 - 5, -40), c(x1 + 5, -40), c(x1 + 5, 6), ((x0 + x1) / 2 + 6, 5), c(x0 - 5, -10)], 'sy_skin_sh')] if v.name not in BEHIND else []))


PEPLUM = dict(front=both([c(-35, 158), (-50, 184), (-61, 206), c(-71, 232), (-36, 238), (0, 241)]), quarter=[c(-37, 158), (-54, 184), (-66, 206), c(-75, 232), (-36, 238), (10, 241), c(63, 236), (53, 204), c(37, 158)],
              side=[c(-57, 160), (-70, 194), c(-86, 240), (-40, 244), c(26, 246), (22, 212), c(14, 162)], back=both([c(-34, 158), (-52, 190), c(-71, 236), (-40, 246), (0, 250)]), rear=[c(-31, 158), (-47, 190), (-57, 212), c(-67, 238), (-30, 245), (4, 246), c(48, 240), (40, 202), c(26, 159)])
SEAM = dict(front=[(-1, 186), (-2, 212), (-2, 238)], quarter=[(4, 184), (3, 212), (3, 238)], side=None, back=[(0, 186), (-1, 216), (0, 248)], rear=[(-12, 166), (-20, 205), (-26, 244)])


def draw_peplum(p, v):
    p.shape(PEPLUM[v.name], 'sy_tunic' if v.name in BEHIND else 'sy_tunic_sh')
    if SEAM[v.name]: p.mark(SEAM[v.name], 'sy_cloth', FINE)


def draw_belt(p, v):
    if v.name in BEHIND: p.shape([c(-34, 149), (0, 152), c(34, 149), c(35, 160), (0, 163), c(-35, 160)] if v.name == 'back' else [c(-31, 149), (0, 153), c(25, 152), c(26, 162), (0, 163), c(-32, 159)], 'sy_gold'); return
    q, a, b = dict(front=([c(-36, 148), (0, 150), c(36, 148), c(38, 160), (0, 163), c(-38, 160)], -17, 17), quarter=([c(-36, 148), (0, 151), c(37, 149), c(38, 160), (0, 163), c(-38, 159)], 4, 34), side=([c(-58, 152), (-20, 154), c(14, 155), c(15, 166), (-20, 165), c(-59, 163)], 0, 30))[v.name]
    p.shape(q, 'sy_tunic_sh', (S((a, 140), (b, 140), (b, 175), (a, 175)), 'sy_gold'))
    for x in (a, b): x < q[2][0] and p.mark([(x, 151), (x, 162)], INK, FINE)

# ---- hair -------------------------------------------------------------------------------------------------------------------------
# A curl is (x, y, radius, light): light 2 has a bright top, 1 is plain, 0 is in the shade. ``EDGE`` makes the outline of the hair,
# ``INNER`` lies on it. ``CORE``: the mass between the curls. ``CAP``: the hair over her forehead, in front of her face.

EDGE = dict(
    front=[(-34, -20, 16, 0), (34, -20, 16, 0), (-55, -38, 18, 0), (54, -38, 17, 0), (-66, -62, 20, 2), (64, -62, 18, 0), (-67, -90, 20, 2), (65, -91, 19, 1), (-57, -115, 20, 2), (54, -117, 18, 2), (-34, -135, 23, 2), (32, -136, 22, 2), (0, -145, 24, 2)],
    quarter=[(-44, -27, 15, 0), (-62, -21, 16, 0), (-82, -34, 19, 0), (28, -43, 14, 0), (-102, -56, 19, 2), (33, -66, 17, 0), (-106, -84, 19, 2), (34, -92, 18, 1), (-93, -115, 22, 2), (24, -117, 18, 2), (-68, -138, 21, 2), (0, -136, 21, 2), (-34, -146, 23, 2)],
    side=[(-36, -28, 14, 0), (-58, -20, 17, 0), (-80, -26, 18, 0), (-99, -42, 19, 0), (-111, -70, 20, 2), (24, -96, 16, 0), (-106, -103, 22, 2), (20, -118, 17, 2), (-86, -128, 19, 2), (-62, -139, 22, 2), (-2, -135, 21, 2), (-32, -146, 22, 2)],
    back=[(-24, -26, 19, 0), (22, -26, 19, 0), (0, -24, 17, 0), (-54, -38, 18, 0), (56, -38, 18, 0), (-66, -60, 20, 1), (66, -60, 20, 0), (-70, -88, 20, 2), (70, -88, 20, 1), (-60, -116, 20, 2), (60, -114, 19, 2), (-31, -137, 22, 2), (38, -137, 20, 2), (4, -146, 23, 2)],
    rear=[(-42, -26, 18, 0), (-18, -22, 17, 0), (6, -25, 17, 0), (26, -36, 15, 0), (43, -51, 14, 0), (-64, -42, 18, 0), (-77, -66, 18, 2), (47, -73, 17, 1), (-74, -93, 19, 2), (56, -97, 18, 1), (-60, -121, 21, 2), (51, -118, 18, 1), (-34, -137, 21, 2), (32, -136, 20, 2), (-5, -145, 23, 2)])
INNER = dict(
    front=[(-52, -100, 13, 2), (44, -112, 14, 2), (-28, -121, 14, 2), (5, -130, 17, 2)],
    quarter=[(-80, -38, 11, 1), (-88, -68, 13, 2), (-62, -96, 14, 2), (-82, -92, 14, 2), (-42, -112, 13, 1), (-62, -122, 16, 2), (-24, -131, 16, 2)],
    side=[(-64, -32, 13, 1), (-88, -56, 13, 2), (-67, -62, 12, 2), (-52, -86, 16, 1), (-82, -91, 17, 2), (-44, -98, 15, 2), (-60, -118, 17, 2), (6, -113, 12, 1), (-26, -126, 16, 2)],
    back=[(0, -44, 18, 1), (-34, -50, 14, 1), (34, -60, 17, 1), (12, -80, 19, 1), (-46, -73, 13, 2), (48, -86, 18, 1), (-18, -80, 17, 2), (46, -100, 17, 2), (-46, -106, 13, 2), (-9, -112, 20, 2), (24, -124, 16, 2)],
    rear=[(-56, -46, 13, 1), (-28, -47, 17, 1), (3, -55, 13, 1), (25, -70, 14, 1), (-61, -72, 14, 2), (-36, -81, 17, 2), (-4, -85, 18, 2), (-51, -109, 14, 2), (24, -108, 20, 2), (-20, -117, 18, 2)])
CORE = dict(front=(0, -84, 62, 54), quarter=(-36, -86, 64, 56), side=(-44, -86, 62, 56), back=(0, -84, 62, 56), rear=(-10, -84, 60, 55))
CAP = dict(
    front=[c(-35, -72), (-29, -92), (-17, -97), (-6, -102), (12, -102), (24, -98), (33, -89), c(37, -72), (44, -90), (38, -120), (0, -130), (-38, -120), (-43, -90)],
    quarter=[c(-37, -53), (-39, -72), (-31, -89), (-18, -102), (-5, -104), (6, -107), (20, -100), (30, -88), c(34, -72), (42, -92), (32, -122), (-8, -132), (-46, -118), (-58, -80), (-50, -60)],
    side=[c(-21, -49), (-20, -66), (-12, -84), (-3, -98), (8, -101), (20, -96), (26, -86), c(29, -76), (38, -94), (26, -122), (-12, -130), (-44, -112), (-48, -76), (-36, -62)])
circle = lambda x, y, r, n=10: [(x + r * math.cos(k * math.tau / n), y + r * math.sin(k * math.tau / n)) for k in range(n)]


def draw_curl(p, x, y, r, light, gap=1.1):
    """One round curl, with a dark gap round it. The light comes from the upper left."""
    if light: p.shape(circle(x, y, r * gap), 'sy_hair_sh', line=False)
    if light == 2: p.shape(circle(x, y, r * .93), 'sy_hair', (circle(x - r * .12, y - r * .2, r * .74), 'sy_hair_lt'), (circle(x + r * .2, y + r * .36, r * .86), 'sy_hair'), line=False)
    elif light: p.shape(circle(x, y, r * .9), 'sy_hair', line=False)


def curls(v, table):
    """The curls of her hair. A hat hides the upper ones."""
    return [q for q in table[v.name] if not v.a.outfit.hat or q[1] > -98]


def sized(draw):
    """Draws hair in the size that the outfit gives it, about the middle of her face."""
    def go(p, v):
        k = v.a.outfit.hair
        if k == 1: draw(p, v); return
        x, y = CORE[v.name][0], -62; p.out.append(f'<g transform="translate({x * (1 - k):.2f} {y * (1 - k):.2f}) scale({k:g})">'); draw(p, v); p.out.append('</g>')
    return go


@sized
def draw_mane(p, v):
    n = v.name; x, y, a, b = CORE[n]; w = HEAD; edge, inner = curls(v, EDGE), curls(v, INNER)
    if v.a.outfit.hat: y, b = y + 14, 40
    for q in edge: p.out.append(f'<circle cx="{q[0]}" cy="{q[1]}" r="{q[2] + w * .85:g}" fill="{INK}"/>')
    p.shape([(x + a * math.cos(k * math.tau / 12), y + b * math.sin(k * math.tau / 12)) for k in range(12)], 'sy_hair_sh', line=False)
    for q in edge: p.shape(circle(*q[:3]), 'sy_hair_sh', line=False)
    for q in edge: draw_curl(p, *q, gap=1)
    for q in inner: draw_curl(p, *q)


@sized
def draw_cap(p, v):
    """The hair in front of her face, with the curls that lie on it."""
    if v.name in BEHIND: return
    p.shape(CAP[v.name], 'sy_hair_sh', line=False)
    if v.a.outfit.hat: return
    for q in [q for q in EDGE[v.name] + INNER[v.name] if q[1] < -108 and abs(q[0] - {'front': 0, 'quarter': -4, 'side': -4}[v.name]) < 48]: draw_curl(p, *q, gap=1 if q in EDGE[v.name] else 1.1)

# ---- head -------------------------------------------------------------------------------------------------------------------------


#: Her head as it is without hair.
FACE = dict(front=[(-37, -78), (-36, -56), (-32, -34), (-22, -15), (-9, -4), (1, -2), (11, -4), (24, -15), (34, -34), (38, -56), (39, -78), (28, -108), (1, -120), (-26, -108)],
            quarter=[(-46, -86), (-44, -56), (-36, -32), (-26, -19), (-9, -9), (7, -5), (19, -9), (28, -23), (34, -41), (35, -60), (35, -80), (26, -100), (6, -114), (-22, -112)],
            side=[(-36, -90), (-6, -112), (14, -108), (25, -94), (31, -80), (30, -64), (33, -53), (39, -45), (38, -38), c(32, -36), (36, -31), c(33, -26), (35, -20), c(30, -15), (28, -7), (20, -1), (4, -2), (-10, -7), (-26, -17), (-36, -44)])
EARS = dict(front=((-42, -49, 6.5, 12), (44, -49, 6.5, 12)), quarter=((-49, -50, 9.5, 13.5),), side=((-33, -48, 10, 14),))
#: The gold rings: the centre and the radius. The first ones hang behind her face.
RINGS = dict(front=(((-40, -20, 13), (40, -20, 13)), ()), quarter=(((25, -18, 11.5),), ((-44, -23, 14),)), side=((), ((-28, -19, 14.5),)), back=(((-38, -14, 13), (37, -13, 13)), ()), rear=((), ((32, -20, 13.5),)))


def head_line(draw):
    def go(p, *a):
        old, p.line = p.line, HEAD
        try: draw(p, *a)
        finally: p.line = old
    return go


def draw_rings(p, v, front):
    if not v.a.outfit.rings: return
    for x, y, r in RINGS[v.name][front]:
        ring = lambda w, colour: p.out.append(f'<circle cx="{x}" cy="{y}" r="{r * .74:.2f}" fill="none" stroke="{colour}" stroke-width="{w:.2f}"/>')
        ring(r * .52 + p.line * 1.2, INK); ring(r * .52, C['sy_ring']); p.mark([(x - r * .6, y + r * .5), (x, y + r * .78), (x + r * .6, y + r * .5)], 'sy_ring_sh', r * .16)


def draw_ears(p, v):
    for x, y, w, h in EARS.get(v.name, ()):
        p.shape([(x - w, y - h * .35), (x - w * .2, y - h), (x + w * .9, y - h * .5), (x + w * .8, y + h * .5), (x + w * .1, y + h), (x - w * .7, y + h * .5)], 'sy_skin')
        if v.name != 'front': p.mark([(x - w * .4, y - h * .35), (x + w * .15, y - h * .55), (x + w * .4, y - h * .05), (x + w * .15, y + h * .4)], 'sy_nose', FINE * 1.3)


def draw_eye(p, x, y, w, h, ix, r, f, wing):
    """One eye. ``wing``: -1 or 1, the side where her eyeliner goes out; 0 for none."""
    h *= f.eyes
    if h < 1.8:
        p.mark([(x - w - 2 * (wing < 0), y + 1), (x, y + 4), (x + w + 2 * (wing > 0), y + 1)], INK, FINE * 1.8); return
    lid = [(x - w * .55, y - h * .52), (x + w * .05, y - h * .74), (x + w * .6, y - h * .5)]
    p.shape([c(x - w, y - h * .05)] + lid + [c(x + w, y - h * .05), (x + w * .6, y + h * .72), (x, y + h), (x - w * .6, y + h * .72)], 'sy_white', (circle(ix + f.look, y - h * .1, r), 'sy_iris'), (circle(ix + f.look, y - h * .12, r * .6), 'sy_pupil'), (circle(ix + f.look - r * .42, y - r * .5, r * .3, 6), 'sy_white'), line=False)
    a, b = (c(x - w - 8, y - h * .62), c(x + w + 1, y + 1)) if wing < 0 else (c(x - w - 1, y + 1), c(x + w + 8, y - h * .62)) if wing > 0 else (c(x - w - 1, y + 1), c(x + w + 2, y))
    p.shape([a, (x - w * .55, y - h * 1.02), (x + w * .05, y - h * 1.3), (x + w * .62, y - h * 1.02), b] + lid[::-1], INK, line=False); p.mark([(x - w * .6, y - h * 1.5), (x, y - h * 1.78), (x + w * .6, y - h * 1.5)], 'sy_skin_sh', FINE * .6)


def draw_features(p, v):
    f = v.a.face; n = v.name

    def brow(a, m, b, o):
        """``o`` 1: the nose is at the side of ``b``."""
        k = f.frown; a, m, b = (a[0], a[1] - f.brow + (0 if o > 0 else k)), (m[0], m[1] - f.brow + k * .3), (b[0], b[1] - f.brow + (k if o > 0 else 0))
        t, u = (.8, 2.7) if o > 0 else (2.7, .8); q = lambda a, b, e: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + e); p.shape([c(a[0], a[1] - t), q(a, m, -3.8), (m[0], m[1] - 3), q(m, b, -3.6), c(b[0], b[1] - u), c(b[0], b[1] + u), q(m, b, 1.6), (m[0], m[1] + 3), q(a, m, 1.8), c(a[0], a[1] + t)], 'sy_brow', line=False)

    def mouth(a, m, b, low):
        a, b, m = (a[0], a[1] - f.smile * .6), (b[0], b[1] - f.smile * .6), (m[0], m[1] + f.smile * .15); d = low - m[1]; k = max(f.mouth, 0); w = b[0] - a[0]; u, z = a[0] + w * .07, b[0] - w * .07
        p.shape([c(u, a[1] + 1.5), (m[0] - w * .13, m[1] - 5), (m[0], m[1] - 3.4), (m[0] + w * .13, m[1] - 5), c(z, b[1] + 1.5), (m[0] + w * .27, m[1] + d * .72 + k), (m[0], low + k * 1.1), (m[0] - w * .27, m[1] + d * .72 + k)], 'sy_lip', line=False)
        if k > 1: p.shape([c(u + 2, a[1] + 2), (m[0], m[1]), c(z - 2, b[1] + 2), (m[0] + w * .17, m[1] + k), (m[0], m[1] + k * 1.3), (m[0] - w * .17, m[1] + k)], 'sy_pupil', line=False)
        else: p.mark([a, ((a[0] + m[0]) / 2, (a[1] + m[1]) / 2 + 1), m, ((b[0] + m[0]) / 2, (b[1] + m[1]) / 2 + 1), b], 'sy_brow', FINE)
    if n == 'front':
        draw_eye(p, -18, -58, 12, 9.6, -17, 6.8, f, -1); draw_eye(p, 20, -58, 12, 9.6, 19, 6.8, f, 1); brow((-33, -73), (-20, -79), (-6, -75), 1); brow((8, -75), (22, -79), (36, -73), -1)
        p.mark([(-6, -40.5), (-3, -37.5), (1, -36.8), (5, -37.5), (8, -40.5)], 'sy_nose', FINE * 1.3); mouth((-15, -30), (1, -26.5), (17, -30), -17)
    elif n == 'quarter':
        draw_eye(p, -8, -58, 12, 9.6, -6, 6.8, f, -1); draw_eye(p, 24, -58.5, 7, 9, 23, 5.4, f, 0); brow((-26, -78), (-10, -84), (5, -80), 1); brow((18, -78), (25, -83), (32, -80), -1)
        p.mark([(22.5, -49), (24.5, -46), (20, -41.5), (13, -41), (9, -43)], 'sy_nose', FINE * 1.2); mouth((-4, -34), (11, -28.5), (24, -32), -22)
    else:
        draw_eye(p, 13, -57, 9.5, 9.8, 17.5, 5.6, f, -1); brow((-2, -75), (12, -81), (26, -76), 1); p.mark([(26, -38), (30, -36)], 'sy_nose', FINE * 1.3); mouth((13, -30), (24, -26.5), (34, -28), -17)


#: What shows of her cheek from behind, under her hair.
CHEEK = [(16, -66), (52, -66), (58, -52), (62, -42), (58, -26), (49, -14), (38, -6), (22, -4), (12, -20)]


@head_line
def draw_cheek(p, v): p.shape(CHEEK, 'sy_skin')


@head_line
def draw_back_rings(p, v): draw_rings(p, v, 0)


@head_line
def draw_head(p, v):
    """Her whole head, without hair."""
    if v.name == 'front': draw_ears(p, v); draw_rings(p, v, 0)
    if v.name in FACE: p.shape(FACE[v.name], 'sy_skin'); draw_features(p, v)


@head_line
def draw_front_hair(p, v): draw_cap(p, v)


@head_line
def draw_near_ear(p, v):
    """The ear and the ring that lie over her hair."""
    if v.name != 'front': draw_ears(p, v)
    draw_rings(p, v, 1)
