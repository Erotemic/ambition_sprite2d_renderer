"""Mallory in four views: a red sweep of hair in a low ponytail, square glasses, and a long navy coat with gold edges.

Units: pixels of her turnaround. Her chin is (0, 0), +y is down, the floor is 696, and she faces +x in the three-quarter and side
views. Index 0 is her right side, which is near us; 1 is far.
All of her is drawn, also what her clothes and hair cover: her head without hair, her waistcoat without the coat, her hips.
``Shape`` holds what you change to change her, ``Face`` is what her face says, ``VIEWS`` says where her landmarks are.
"""
import math
from dataclasses import dataclass, field

from .._cast.palette import register
from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, c, smooth
from .._bob_v2.drawing import lerp, segment, way
from .._cast import marks
from .._cast.cloth import BendPen

register(ml_coat='#363560', ml_coat_sh=None, ml_lining='#17152f', ml_gold='#fbc846', ml_gold_sh=None, ml_vest='#762c3e', ml_vest_sh=None, ml_shirt='#fde9cf', ml_shirt_sh=None,
         ml_cloth='#573449', ml_cloth_sh=None, ml_boot='#5f3e59', ml_boot_sh=None, ml_glove='#5f3d55', ml_skin='#fbcca4', ml_skin_sh=None, ml_nose='#b0604a', ml_hair='#c43347', ml_hair_lt='#dd4b5a',
         ml_hair_sh='#82243a', ml_brow='#6b1c30', ml_lip='#8f2f3c', ml_lip_lt='#e98a80', ml_white='#fdf3e4', ml_iris='#2f8f6b', ml_pupil='#12382d', ml_glass=INK)
for k in [k for k in C if k.startswith('ml_')]: SHADE[k] = 1.0
LINE, HEAD, FINE = 6.4, 5.4, 2.8                     # her outline, the lines of her head, the marks
S = lambda *q: [c(*p) for p in q]
mirror = lambda pts, m=0: [(2 * m - q[0], q[1]) + tuple(q[2:]) for q in pts]


@dataclass(frozen=True)
class Shape:
    sleeve: float = 15.4;  cuff: float = 21;  hand: float = 1.32
    thigh: float = 25;     knee: float = 20;  boot: float = 18.5;  ankle: float = 17
    trim: float = 12.0                                # how wide the gold edge of the coat is
    floor: float = 696;    sole: float = 10


@dataclass(frozen=True)
class Face:
    """What her face says. 0 is at rest: a small knowing smile. + is up, wide or happy."""
    eyes: float = 1.0
    look: float = 0
    brow: float = 0
    frown: float = 0
    mouth: float = 0
    smile: float = 0


FACES = dict(calm={}, smug=dict(eyes=.7, brow=2, frown=3, smile=5), happy=dict(eyes=.9, brow=4, frown=-3, smile=5, mouth=5), determined=dict(eyes=.8, frown=5, brow=-2, smile=-3), angry=dict(eyes=.8, frown=9, brow=-3, smile=-7, mouth=4),
             surprised=dict(eyes=1.3, brow=7, frown=-5, mouth=8, smile=-5), pained=dict(eyes=.35, frown=-7, brow=0, mouth=5, smile=-7), worried=dict(eyes=1.1, frown=-9, brow=3, smile=-5), thinking=dict(eyes=.85, look=3, brow=3, frown=2, smile=0),
             speak=dict(mouth=6, smile=1), asleep=dict(eyes=0, brow=1))


@dataclass(frozen=True)
class Mallory:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    coat: bool = True          # False: she is in her waistcoat and shirt sleeves
    form: str = 'base'         # 'chaos' or 'gold': the outfits of ``forms``, and loose hair
    line: float = LINE
    head_size: float = 1.15         # how much larger than on the sheet the head is, so that the cast agrees
    fine: float = FINE

    def pen(self): return BendPen(self.line, self.fine)


# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# A leg: ``toe`` is how far the foot goes to the left and right on the floor, ``foot`` which picture of the boot it has.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-67, 66), elbow=(-77, 172), wrist=(-88, 285), out=-1), dict(shoulder=(67, 66), elbow=(77, 172), wrist=(88, 285), out=1)),
        legs=(dict(hip=(-30, 236), knee=(-35, 445), ankle=(-37, 612), toe=(-70, -11), foot='front'), dict(hip=(30, 236), knee=(35, 445), ankle=(37, 612), toe=(11, 70), foot='front')),
        waist=(0, 166), hips=(-60, 60), neck=(-16, 17), tie=(-46, -26), medal=marks.Seat(0, 46, edge=(0, 2.6))),
    quarter=dict(
        arms=(dict(shoulder=(-84, 66), elbow=(-97, 172), wrist=(-96, 285), out=-1), dict(shoulder=(21, 68), elbow=(26, 172), wrist=(50, 283), out=1)),
        legs=(dict(hip=(-34, 236), knee=(-50, 445), ankle=(-68, 612), toe=(-102, -6), foot='side'), dict(hip=(18, 236), knee=(-1, 445), ankle=(-11, 612), toe=(-40, 66), foot='side')),
        waist=(-8, 166), hips=(-66, 35), neck=(-55, -18), tie=(-84, -28), medal=marks.Seat(0, 47, across=(.88, -.17), down=(.16, .97), wrap=.08, edge=(-3.2, 2.6))),
    side=dict(
        arms=(dict(shoulder=(-36, 68), elbow=(-38, 174), wrist=(-24, 286), out=-1), dict(shoulder=(-24, 68), elbow=(-26, 174), wrist=(-12, 286), out=-1)),
        legs=(dict(hip=(-18, 236), knee=(-34, 445), ankle=(-43, 612), toe=(-81, 41), foot='side'), dict(hip=(-18, 236), knee=(-34, 445), ankle=(-43, 612), toe=(-81, 41), foot='side')),
        waist=(-15, 166), hips=(-64, 28), neck=(-43, -10), tie=(-77, -24), medal=None),
    back=dict(
        arms=(dict(shoulder=(67, 66), elbow=(78, 172), wrist=(90, 285), out=1), dict(shoulder=(-67, 66), elbow=(-78, 172), wrist=(-90, 285), out=-1)),
        legs=(dict(hip=(30, 236), knee=(40, 445), ankle=(43, 612), toe=(12, 78), foot='back'), dict(hip=(-30, 236), knee=(-42, 445), ankle=(-46, 612), toe=(-82, -15), foot='back')),
        waist=(0, 170), hips=(-60, 60), neck=(-18, 18), tie=(6, -18), medal=None))


def dense(pts, step=70):
    """The same outline with points between far ones, so that long edges can bend."""
    out = []
    for a, b in zip(pts, pts[1:] + pts[:1]):
        out.append(a); n = int(math.dist(a[:2], b[:2]) // step)
        out += [lerp(a, b, (k + 1) / (n + 1)) for k in range(n)]
    return out


def edge_bands(pts, w):
    """Bands of width ``w`` on the inside of an outline, one for each part of the edge: ``pts`` go with the inside on their right."""
    out = []
    for a, b in zip(pts, pts[1:]):
        n = math.dist(a[:2], b[:2]) or 1; u, t = (b[0] - a[0]) / n, (b[1] - a[1]) / n; e = w if n > 24 else 2
        P = lambda d, o: c(a[0] + u * d - t * o, a[1] + t * d + u * o); out.append([P(-e, -4), P(n + e, -4), P(n + e, w), P(-e, w)])
    return out

# ---- arms -------------------------------------------------------------------------------------------------------------------------


def limb(n, widths, cap=14, end=0):
    """The outline of a limb along +y from (0, 0) to (0, n). ``widths``: (part of the length, half width)."""
    left = [(-w, n * t) for t, w in widths]; right = [(w, n * t) for t, w in widths[::-1]]; w0, w1 = widths[0][1], widths[-1][1]
    if end: tip = [(-w1 * .72, n + end * .72), (0, n + end), (w1 * .72, n + end * .72)]
    else: left[-1], right[0], tip = c(*left[-1]), c(*right[0]), []
    return left + tip + right + [(w0 * .72, -cap * .72), (0, -cap), (-w0 * .72, -cap * .72)]


def upper_arm(s, n): w = s.sleeve; return limb(n, ((0, w * 1.02), (.3, w * 1.04), (.7, w * .95), (1, w * .93)), 20, 14)
def forearm(s, n): w = s.sleeve; return limb(n, ((0, w * .93), (.35, w), (1, w * .98)), 14)


def draw_elbow(p, s, n, o): p.mark([(o * s.sleeve * .8, n - 6), (o * s.sleeve * .2, n - 10), (-o * s.sleeve * .4, n - 4)], 'ml_coat_sh', FINE * 1.2)


def draw_cuff(p, s, n, o, coat=True):
    """The turned end of the sleeve: two gold bands and a button. Frame: the elbow is (0, 0) and the wrist is (0, n)."""
    w = s.cuff; box = rounded([(-w * .94, n - 42), (w * .94, n - 42), (w, n + 3), (-w, n + 3)], 5)
    if not coat:
        p.shape(box, "ml_shirt")
        p.disc(o * w * .45, n - 19, 4, 4, "ml_gold", FINE)
        return
    p.shape(box, 'ml_coat', (S((-40, n - 37), (40, n - 37), (40, n - 28), (-40, n - 28)), 'ml_gold'), (S((-40, n - 11), (40, n - 11), (40, n - 2), (-40, n - 2)), 'ml_gold')); p.disc(o * w * .5, n - 19.5, 4.4, 4.4, 'ml_gold')

# ---- legs -------------------------------------------------------------------------------------------------------------------------


def thigh(s, n): return limb(n, ((0, s.thigh), (.45, s.thigh * .97), (1, s.knee)), 16, 16)
def shin(s, n): return limb(n, ((0, s.knee), (.3, s.boot * 1.04), (.7, s.boot * .98), (1, s.ankle)), 16)


def draw_boot_top(p, s, n):
    """The trousers go into the boot a little under her knee."""
    p.shape(S((-60, -40), (60, -40), (60, 14), (-60, 14)), 'ml_cloth', line=False)


def draw_shin(p, s, n, form='base'):
    q = shin(s, n)
    if form != 'base': p.shape(q, 'mf_black', (S((-60, 44), (-s.boot * .45, 44), (-s.boot * .45, 300), (-60, 300)), 'mf_black_sh'), line=False); return
    p.shape(q, 'ml_boot', (S((-60, -40), (60, -40), (60, 13), (-60, 13)), 'ml_cloth'), line=False); p.mark([(-s.knee, 13), (0, 15), (s.knee, 13)], width=FINE * 1.1); p.mark([(-s.knee * .9, 38), (0, 41), (s.knee * .9, 38)], 'ml_boot_sh', FINE)


def draw_foot(p, v, i, pitch=0):
    """The boot from the ankle down, in the frame of the view."""
    leather, low = ('ml_boot', 'ml_boot_sh') if v.a.form == 'base' else ('mf_black', 'mf_black_sh')
    J = v.rest_legs[i]; x, y = J['ankle']; f = v.s.floor - y; (x0, x1), kind = J['toe'], J['foot']; a, b = x0 - x, x1 - x; at = lambda q: [(x + m[0], y + m[1]) + tuple(m[2:]) for m in q]; w = v.s.ankle
    if kind == 'side':
        k = b / 82; sole = f - v.s.sole
        p.shape(at([c(-w, -10), (-w * 1.4, 12), (a, 34), (a + 1, 52), c(a + 5, f), c(a + 33, f), (a + 35, f - 28), (12 * k, f - 13), c(26 * k, f), c(b - 2, f), (b, f - 12), (b - 14 * k, f - 27), (48 * k, 50), (32 * k, 26), c(w, -10)]), leather,
                (at(S((a - 5, sole - 12), (a + 38, sole - 24), (30 * k, sole + 2), (b + 5, sole + 2), (b + 5, f + 5), (a - 5, f + 5))), low)); p.mark(at([(a + 4, 36), (4 * k, 47), (22 * k, f - 16)]), low, FINE)
    else:
        toe = kind == 'front'
        p.shape(at([c(-w, -10), (-w - 3, 18), (a + 2, f - 26), (a, f - 8), c(a + 3, f), c(b - 3, f), (b, f - 8), (b - 2, f - 26), (w + 3, 18), c(w, -10)]), leather, (at(S((a - 5, f - 9), (b + 5, f - 9), (b + 5, f + 5), (a - 5, f + 5))), low))
        m = (a + b) / 2
        if toe: p.mark(at([(a + 8, f - 22), (m, f - 29), (b - 8, f - 22)]), low, FINE); p.mark(at([(-w, 4), (0, -4), (w, 4)]), low, FINE)
        else: p.shape(at(S((-17, f), (-16, f - 38), (16, f - 38), (17, f))), leather); p.mark(at([(-w, 4), (0, -4), (w, 4)]), low, FINE)
    if v.a.form != 'base' and v.name != 'back':        # the gold line goes on over the foot to the toe
        p.mark(at([(5, -8), (14, 18), (30, 40), (46, f - 32)] if kind == 'side' else [(0, -8), (0, 24), (0, f - 16)]), 'mf_gold', 5)

# ---- body under the coat ----------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False):
    tone, seam = ('ml_cloth', 'ml_cloth_sh') if v.a.form == 'base' else ('mf_black', 'mf_black_sh')
    x0, x1 = v.hips; m = (v.rest_legs[0]['hip'][0] + v.rest_legs[1]['hip'][0]) / 2
    p.shape([c(x0 + 16, 160), (x0 + 3, 205), (x0, 240), (x0 + 6, 268), (m, 282), (x1 - 6, 268), (x1, 240), (x1 - 3, 205), c(x1 - 16, 160)], tone, line=ink)
    if not ink and v.name != 'side': p.mark([(m, 214 if v.name != 'back' else 200), (m, 268)], seam, FINE); p.mark([(m - 22, 262), (m, 271), (m + 22, 262)], seam, FINE)


#: Her waistcoat, all round her chest.
VEST = dict(front=[(-65, 53), c(-20, 28), c(0, 69), c(20, 28), (65, 53), (70, 84), (54, 126), (41, 160), c(50, 206), c(20, 216), c(9, 220), c(0, 209), c(-9, 220), c(-20, 216), c(-52, 206), (-43, 160), (-54, 126), (-70, 84)],
            quarter=[(-84, 54), c(-47, 27), c(9, 70), c(3, 36), (26, 54), (38, 82), (33, 118), (28, 150), c(33, 204), c(23, 210), c(13, 220), c(3, 208), c(-8, 216), c(-58, 206), (-51, 160), (-66, 126), (-84, 84)],
            side=[(-57, 52), (-42, 28), (-13, 35), (10, 62), (32, 84), (36, 100), (28, 120), (22, 150), c(28, 212), c(-60, 206), (-53, 160), (-60, 126), (-64, 88)],
            back=[(-66, 53), (-18, 28), (18, 28), (66, 53), (66, 84), (50, 126), (41, 160), c(50, 206), c(-50, 206), (-41, 160), (-46, 126), (-66, 84)])
BUTTONS = dict(front=[(0, 116), (0, 143), (0, 170), (0, 197)], quarter=[(16, 112), (12, 141), (10, 168), (10, 194)], side=[], back=[])


def draw_vest(p, v):
    x = {'front': 0, 'quarter': 12}.get(v.name); p.shape(VEST[v.name], 'ml_vest', (S((-90, 40), (90, 40), (90, 92), (0, 108), (-90, 92)), 'ml_vest_sh'))
    if x is not None: p.mark([(x, 100), (x - (2 if v.name == 'quarter' else 0), 208)], 'ml_vest_sh', FINE)
    for a, b in BUTTONS[v.name]: p.disc(a, b, 5.8, 6.2, 'ml_gold'); p.mark([(a - 3, b + 5), (a + 2, b + 5.5), (a + 5, b + 2)], 'ml_gold_sh', FINE * .8)


CRAVAT = dict(front=S((-15, 50), (15, 50), (30, 83), (13, 85), (0, 102), (-12, 85), (-30, 83)), quarter=S((-7, 48), (12, 50), (33, 76), (24, 80), (19, 96), (1, 84), (-17, 81)), side=S((-4, 34), (10, 48), (18, 72), (8, 72), (-6, 56)))


def draw_neck(p, v):
    x0, x1 = v.neck; m = (x0 + x1) / 2; p.shape(S((x0, -34), (x1, -34), (x1, 34), (x0, 34)), 'ml_skin', (S((x0 - 5, -34), (x1 + 5, -34), (x1 + 5, 8), (m + 3, 13), (x0 - 5, -14)) if v.name != 'back' else S((x0, 60), (x1, 60), (x1, 61), (x0, 61)), 'ml_skin_sh'))


SHIRT_COLLAR = dict(
    front=S((-19, 17), (0, 23), (19, 17), (28, 43), (0, 74), (-28, 43)),
    quarter=S((-56, 14), (-33, 23), (-17, 14), (10, 35), (16, 71), (-12, 65), (-55, 37)),
    side=S((-45, 14), (-10, 16), (5, 36), (5, 60), (-48, 37)),
    back=S((-19, 15), (19, 15), (26, 36), (-26, 36)))


def draw_shirt_collar(p, v):
    p.shape(SHIRT_COLLAR[v.name], "ml_shirt")


def draw_cravat(p, v):
    if v.name not in CRAVAT: return
    q = CRAVAT[v.name]; under = [(v.medal.put(marks.ring(18.5), wall=2.2), 'ml_shirt_sh')] if v.medal else []       # the clasp stands off the cloth
    p.shape(q, 'ml_shirt', *under)
    if v.name != 'side':
        x = q[4][0] if v.name == 'front' else 4; p.mark([(x - 8, 62), (x - 11, 83)], 'ml_shirt_sh', FINE); p.mark([(x + 8, 62), (x + 12, 83)], 'ml_shirt_sh', FINE)


def draw_medal(p, v):
    """The gold clasp at her throat, with the mark of the Gate Administration."""
    if not v.medal: return
    marks.brooch(p, v.medal, 16.5, 'ml_gold', 'ml_gold_sh', 'ml_coat')

# ---- coat -------------------------------------------------------------------------------------------------------------------------
# From the back: the lining, the skirts under the waist, the chests over it, the lapels, the collar.
# ``front``: the points of an outline that have the gold edge. A half goes round from its front edge at the waist, down, along the hem and up.

LINING = dict(front=[c(-38, 172), c(38, 172), (74, 300), (96, 420), c(114, 510), (92, 526), (40, 535), (0, 537), (-44, 535), (-98, 527), c(-122, 512), (-102, 410), (-78, 290)],
              quarter=[c(-48, 172), c(32, 172), (56, 300), (68, 420), c(81, 510), (60, 524), (12, 534), (-44, 538), (-100, 535), (-136, 526), c(-153, 512), (-128, 410), (-92, 280)],
              side=[c(-50, 172), c(24, 172), (28, 300), (32, 420), c(36, 498), (0, 514), (-60, 524), (-104, 520), c(-132, 510), (-112, 400), (-84, 270)], back=[c(-40, 180), c(40, 180), (80, 300), (102, 420), c(122, 508), (60, 520), (0, 522), (-60, 520), c(-122, 508), (-102, 420), (-80, 300)])
_f = [c(-18, 158), (-20, 180), (-34, 250), (-52, 380), c(-68, 498), c(-122, 512), (-110, 440), (-92, 330), (-76, 240), (-58, 196), c(-42, 158)]
SKIRT = dict(front=(_f, mirror(_f)),
             quarter=([c(-4, 158), (-6, 180), (-20, 260), (-38, 380), c(-56, 498), c(-153, 512), (-136, 430), (-110, 320), (-88, 230), (-70, 194), c(-54, 158)], [c(22, 158), (24, 180), (34, 260), (46, 380), c(58, 500), c(81, 511), (74, 420), (62, 300), (46, 200), c(32, 158)]),
             side=([c(29, 158), (30, 180), (34, 260), (38, 380), c(42, 500), (6, 513), (-56, 522), (-102, 519), c(-134, 510), (-114, 400), (-88, 270), (-68, 200), c(-53, 158)], None),
             back=([c(0, 176), (0, 260), (0, 380), c(0, 527), (62, 524), c(124, 510), (110, 430), (92, 320), (72, 236), (54, 200), c(40, 176)], [c(0, 176), (0, 260), (0, 380), c(0, 527), (-62, 524), c(-124, 510), (-110, 430), (-92, 320), (-72, 236), (-54, 200), c(-40, 176)]))
#: How many points of a skirt are its front edge, and how many are its hem after that.
EDGES = dict(front=(5, 2), quarter=(5, 2), side=(5, 5), back=(0, 0))
FOLD = dict(front=((-86, 330), (-98, 420), (-100, 508)), quarter=((-84, 340), (-102, 420), (-112, 506)), side=((-62, 300), (-78, 400), (-90, 518)), back=((68, 350), (80, 430), (88, 520)))


def gold(edge, inside, w, colour='ml_gold'):
    """The gold on ``edge``: on the side where the point ``inside`` is."""
    a, b = edge[0], edge[-1]; right = (b[0] - a[0]) * (inside[1] - a[1]) - (b[1] - a[1]) * (inside[0] - a[0]) > 0; return [(q, colour) for q in edge_bands(edge if right else edge[::-1], w)]


def outline(p, pts, closing):
    """The line round a shape, but not from point ``closing`` to the next: there the cloth goes on."""
    k = closing + 1; q = [tuple(m) for m in (pts[k:] + pts[:k])]; q[0], q[-1] = c(*q[0][:2]), c(*q[-1][:2]); p.mark(dense_open(q), INK, p.line)


def dense_open(pts, step=70):
    out = []
    for a, b in zip(pts, pts[1:]): out.append(a); n = int(math.dist(a[:2], b[:2]) // step); out += [lerp(a, b, (k + 1) / (n + 1)) for k in range(n)]
    return out + [pts[-1]]


def draw_lining(p, v):
    q = LINING[v.name]; hem = [k for k in q if k[1] > 500]; p.shape(dense(q), 'ml_lining', *(gold(hem, (0, 300), v.s.trim * 1.1, 'ml_gold_sh') if v.name != 'back' else []))


def draw_skirt(p, v, i):
    """The coat below the waist: the half on side ``i``."""
    q = SKIRT[v.name][i]
    if not q: return
    w = v.s.trim; n, m = EDGES[v.name]; mid = (sum(k[0] for k in q) / len(q), 340)
    bands = gold(q[n - 1:n + m - 1], mid, w) + gold(q[:n], mid, w) if n else gold(q[3:6], mid, w)
    p.shape(dense(q), 'ml_coat', *bands, line=False); outline(p, q, len(q) - 1)
    f = FOLD[v.name]; f = mirror(f) if i and v.name in ('front', 'back') else f
    if not (i and v.name == 'quarter'): p.mark([(x, min(y, 500)) for x, y in f], 'ml_coat_sh', FINE * 1.3)
    if v.name == 'back' and i == 0: p.shape(S((-6, 170), (6, 170), (6, 512), (-6, 512)), 'ml_coat', line=False); p.mark([(0, 190), (0, 350), (0, 512)], 'ml_coat_sh', FINE)


_cf = [(-32, 34), (-66, 43), (-76, 60), (-66, 92), (-54, 126), (-45, 150), c(-43, 172), c(-18, 172), (-20, 140), c(-23, 113), c(-14, 58)]
CHEST = dict(front=(_cf, mirror(_cf)),
             quarter=([(-58, 32), (-88, 44), (-98, 62), (-86, 92), (-70, 126), (-57, 150), c(-55, 172), c(-4, 172), (-4, 140), c(-1, 112), c(-16, 58)], [(12, 44), (28, 50), (40, 72), (37, 106), (32, 136), c(33, 172), c(22, 172), (22, 142), c(27, 112), c(12, 58)]),
             side=([(-42, 34), (-60, 54), (-67, 88), (-60, 126), (-54, 150), c(-53, 172), c(29, 172), (29, 140), (36, 118), (42, 100), (34, 82), c(6, 62), c(8, 46), (-6, 36)], None),
             back=([(-34, 32), (-66, 43), (-76, 60), (-68, 90), (-53, 128), (-43, 156), c(-41, 184), c(41, 184), (43, 156), (53, 128), (68, 90), (76, 60), (66, 43), (34, 32), (0, 28)], None))
#: The gold front edge from the lapel to the waist, and the lapel: its outline, whose first three points have the edge.
FRONT = dict(front=([(-23, 112), (-20, 140), (-18, 172)], None), quarter=([(-1, 112), (-4, 140), (-4, 172)], [(27, 112), (22, 142), (22, 172)]), side=([(8, 46), (6, 62), (34, 82), (42, 100), (36, 118), (29, 140), (29, 172)], None))
_lp = S((-28, 48), (-58, 66), (-22, 116), (-8, 62)); LAPEL = dict(front=(_lp, mirror(_lp)), quarter=(S((-28, 49), (-55, 67), (0, 114), (-10, 60)), S((17, 52), (41, 74), (26, 116), (16, 66))))


def draw_chest(p, v, i):
    q = CHEST[v.name][i]
    if not q: return
    f = FRONT.get(v.name, (None, None)); f = mirror(f[0]) if v.name == 'front' and i else f[i]; mid = (sum(k[0] for k in q) / len(q), 110)
    p.shape(q, 'ml_coat', *(gold(f, mid, v.s.trim) if f else []), line=False); low = max(k[1] for k in q); outline(p, q, next(k for k in range(len(q)) if q[k][1] == low == q[(k + 1) % len(q)][1]))
    if v.name in ('front', 'quarter') and not (i and v.name == 'quarter'):
        o = -1 if not i else 1; x = {'front': 0, 'quarter': -14}[v.name]; p.mark([(x + o * 26, 122), (x + o * 40, 128), (x + o * 52, 118)], 'ml_coat_sh', FINE * 1.2)
    if v.name == 'back': p.mark([(0, 60), (0, 158)], 'ml_coat_sh', FINE); p.mark([(-70, 70), (-56, 110)], 'ml_coat_sh', FINE); p.mark([(70, 70), (56, 110)], 'ml_coat_sh', FINE)


def draw_tab(p, v):
    """The belt of the coat at her waist: from behind a strap with two buttons."""
    if v.name == 'back':
        p.shape(rounded([(-31, 162), (31, 162), (31, 181), (-31, 181)], 5), 'ml_coat'); [p.disc(x, 171.5, 5.4, 5.4, 'ml_gold') for x in (-19, 19)]
    else:
        for a, b in dict(front=((-43, -28), (28, 43)), quarter=((-56, -24),), side=((-14, 14),))[v.name]: p.shape(S((a, 156), (b, 156), (b, 171), (a, 171)), 'ml_coat_sh', line=False)


def draw_lapel(p, v, i):
    if v.name not in LAPEL: return
    q = LAPEL[v.name][i]; p.shape(q, 'ml_coat', *gold(q[:3], q[3], v.s.trim))


_cl = S((-35, 9), (-11, 9), (-15, 46), (-38, 46))
COLLAR = dict(front=((_cl, 3), (mirror(_cl), 3)), quarter=((S((-68, 34), (-66, 6), (-38, 7), (-24, 42), (-48, 46)), 4), (S((-9, 12), (-3, 15), (5, 42), (-6, 38)), 3)), side=((S((-52, 38), (-52, 8), (-28, 7), (-5, 14), (3, 45), (-22, 48)), 5), None), back=((S((-36, 38), (-34, 11), (0, 6), (34, 11), (36, 38)), 5), None))


def draw_collar(p, v, i):
    if not COLLAR[v.name][i]: return
    q, n = COLLAR[v.name][i]; e = q[1:n] if v.name != 'front' else q[:3]; mid = (sum(k[0] for k in q) / len(q), 36); p.shape(q, 'ml_coat', *gold(e, mid, v.s.trim * .85))


_ep = S((-36, 33), (-62, 40), (-74, 39), (-80, 47), (-62, 55), (-36, 46))
EPAULETTE = dict(front=(_ep, mirror(_ep)), quarter=(S((-50, 32), (-80, 38), (-94, 38), (-100, 47), (-80, 53), (-50, 45)), S((13, 40), (26, 45), (34, 46), (36, 54), (26, 56), (13, 51))), side=([c(-60, 58), (-53, 42), (-36, 33), (-19, 42), c(-10, 56), c(-20, 60), (-27, 50), (-36, 46), (-45, 51), c(-51, 62)], None), back=(mirror(_ep), _ep))


def draw_epaulette(p, v, i):
    if EPAULETTE[v.name][i]: p.shape(EPAULETTE[v.name][i], 'ml_gold')

# ---- head -------------------------------------------------------------------------------------------------------------------------

GROW = 1.05                                          # the line of the sheet lies all outside of the skin
#: Her head as it is without hair.
FACE = dict(front=[(2 + (x - 2) * GROW, y) for x, y in [(-38, -94), (-37, -66), (-35, -42), (-27, -20), (-10, -3), (2, 0), (14, -3), (32, -20), (39, -42), (41, -66), (42, -94), (28, -114), (3, -121), (-22, -113)]],
            quarter=[(-22 + (q[0] + 22) * GROW, *q[1:]) for q in [(-62, -92), (-58, -62), (-53, -36), (-36, -14), (-12, -4), c(-1, -4), (7, -18), (13, -36), (17, -52), (15, -62), (19, -78), (16, -98), (0, -114), (-22, -119), (-48, -112)]],
            side=[(-46, -84), (-36, -108), (-12, -119), c(10, -114), (21, -102), (24, -84), c(23, -66), (32, -58), c(41, -51), (36, -45), c(29, -41), (31, -34), c(27, -30), c(28, -25), (25, -12), (18, -4), (-6, -8), (-28, -22), (-40, -46)])
EARS = dict(front=((-44, -53, 7, 12), (47, -53, 7, 12)), quarter=((-68, -55, 9, 13),), side=((-46, -55, 9, 13),), back=((-46, -46, 7, 13), (47, -40, 7, 12)))
RINGS = dict(front=((-41, -39, 6), (42, -38, 6)), quarter=((-62, -40, 7.4),), side=((-38, -39, 7.6),), back=((-37, -35, 6), (46, -33, 6)))
HAIR = dict(
    front=[c(-44, -58), (-60, -62), (-73, -84), (-68, -108), (-54, -127), (-32, -137), (-14, -140), (6, -151), (30, -157), (50, -150), (58, -135), (57, -119), c(51, -109), (57, -94), (54, -76), c(45, -60), (42, -80), (39, -98), (30, -110), c(16, -114), (4, -106), (-12, -94), (-28, -83), c(-37, -66)],
    quarter=[c(-66, -26), (-90, -40), (-106, -58), (-115, -80), (-111, -104), (-96, -125), (-70, -136), (-42, -140), (-22, -150), (2, -157), (22, -152), (32, -138), (30, -121), c(19, -108), (23, -95), c(20, -78), (15, -98), c(-6, -116), (-20, -102), (-36, -89), (-50, -78), c(-56, -56), (-66, -68), (-78, -60), (-76, -44)],
    side=[c(-46, -24), (-76, -34), (-100, -52), (-115, -76), (-111, -102), (-95, -124), (-64, -136), (-28, -142), (-6, -152), (14, -157), (33, -151), (40, -135), (36, -117), c(24, -103), c(10, -114), (-4, -97), (-19, -79), c(-28, -55), (-40, -68), (-54, -60), (-52, -42)],
    back=[c(-26, -20), (-44, -46), (-59, -76), (-58, -100), (-48, -117), (-45, -138), (-31, -152), (-10, -157), (14, -151), (36, -134), (60, -122), (75, -101), (75, -80), (62, -52), (42, -30), c(28, -18), (4, -14)])
HAIR_SH = dict(front=[S((-80, -80), (-40, -78), (-30, -50), (-80, -50))[0:1] + [(-50, -79), (-36, -84), c(-30, -50), c(-80, -50)], [(22, -118), (30, -130), (44, -132), (48, -118), c(44, -104), c(30, -108)]],
               quarter=[[c(-120, -78), (-90, -76), (-62, -84), c(-44, -78), c(-50, -10), c(-120, -10)], [(0, -118), (10, -130), (22, -132), (25, -120), c(18, -106), c(6, -110)]],
               side=[[c(-120, -74), (-80, -72), (-44, -80), c(-20, -76), c(-30, -10), c(-120, -10)], [(8, -114), (18, -128), (30, -132), (32, -118), c(24, -102)]], back=[[c(-70, -66), (-20, -56), (20, -56), c(80, -70), c(80, 0), c(-70, 0)]])
STRANDS = dict(front=([(-62, -100), (-40, -122), (-14, -132), (16, -148)], [(-58, -84), (-30, -96), (0, -124), (36, -146)], [(-14, -100), (8, -122), (28, -134)]), quarter=([(-104, -102), (-78, -124), (-48, -130), (-22, -146)], [(-96, -84), (-56, -100), (-22, -126), (12, -148)], [(-40, -92), (-14, -114), (6, -132)]),
               side=([(-102, -96), (-74, -120), (-40, -130), (-22, -142)], [(-96, -80), (-54, -98), (-18, -122), (14, -148)], [(-36, -86), (-10, -104), (14, -130)]), back=([(-26, -136), (-14, -112), (20, -98), (44, -86), (42, -60)], [(-46, -112), (-30, -78), (-4, -34)], [(20, -128), (52, -106), (64, -82)]))
TAIL = dict(front=[c(-34, -16), c(-60, -28), (-85, 0), (-96, 34), (-88, 62), (-64, 80), c(-46, 84), (-54, 52), (-46, 12)], quarter=[c(-64, -18), c(-98, -30), (-126, 0), (-139, 36), (-131, 63), (-112, 80), c(-94, 85), (-94, 56), (-82, 16)],
            side=[c(-54, -14), c(-98, -26), (-122, 3), (-134, 38), (-128, 67), (-104, 91), c(-74, 96), (-80, 58), (-68, 16)], back=[c(-13, -14), c(27, -14), (42, 8), (45, 34), (35, 63), (18, 84), c(10, 106), (-12, 88), (-29, 52), (-26, 14)])
#: The gold ring round it: the middle line of the ring.
TIE = dict(front=((-62, -31), (-47, -31), (-33, -19)), quarter=((-104, -31), (-84, -31), (-65, -20)), side=((-100, -27), (-78, -27), (-56, -16)), back=((-15, -16), (6, -21), (28, -16)))


def head_line(draw):
    def go(p, *a):
        old, p.line = p.line, HEAD
        try: draw(p, *a)
        finally: p.line = old
    return go


@head_line
def draw_tail(p, v):
    q = TAIL[v.name]; x = [k[0] for k in q]; p.shape(q, 'ml_hair', ([c(18, -20), (30, 20), (24, 60), c(4, 112), c(60, 112), c(60, -20)], 'ml_hair_sh') if v.name == 'back' else ([(k[0], k[1]) for k in q[-3:]] + [(q[0][0] + 6, q[0][1]), c(max(x) + 8, 100), c((max(x) + min(x)) / 2 + 8, 110), ((max(x) + min(x)) / 2 + 2, 40), c(q[0][0] - 12, -14)], 'ml_hair_sh'))
    if v.name == 'back': p.mark([(-2, -6), (-12, 26), (-8, 62)], 'ml_hair_sh', FINE); return
    a, b = q[1], q[4]; p.mark([(a[0] + 8, a[1] + 8), ((a[0] + b[0]) / 2 + 16, 18), (b[0] + 12, b[1] - 14)], 'ml_hair_sh', FINE)


@head_line
def draw_tie(p, v): q = list(TIE[v.name]); p.mark(q, INK, 11 + p.line * 2); p.mark(q, 'ml_gold', 11); p.mark([(x, y + 3.6) for x, y in q], 'ml_gold_sh', 3)


def draw_ears(p, v):
    for x, y, w, h in EARS[v.name]: p.shape([(x - w, y - h * .4), (x, y - h), (x + w, y - h * .4), (x + w * .6, y + h * .6), (x, y + h), (x - w * .6, y + h * .6)], 'ml_skin'); p.mark([(x - w * .4, y - h * .4), (x + w * .2, y - h * .1), (x, y + h * .4)], 'ml_skin_sh', FINE)


def draw_rings(p, v):
    for x, y, r in RINGS[v.name]: p.disc(x, y, r, r, 'ml_gold', HEAD * .7); p.disc(x - r * .25, y - r * .3, r * .3, r * .3, 'ml_white')


def draw_eye(p, x, y, w, h, ix, r, f, rim=1):
    """One eye behind the glasses. ``ix``: where the iris is."""
    h = h * f.eyes
    if h < 1.6: p.mark([(x - w, y), (x, y + 3), (x + w, y)], INK, FINE * 1.2); return
    p.shape([c(x - w, y + 1), (x - w * .4, y - h), (x + w * .4, y - h), c(x + w, y + 1), (x + w * .4, y + h * .85), (x - w * .4, y + h * .85)], 'ml_white', ([(ix + f.look + r * math.cos(k * math.pi / 4), y + r * math.sin(k * math.pi / 4)) for k in range(8)], 'ml_iris'),
            ([(ix + f.look + r * .45 * math.cos(k * math.pi / 4), y + r * .45 * math.sin(k * math.pi / 4)) for k in range(8)], 'ml_pupil'), line=False); p.mark([(x - w - 1, y), (x - w * .4, y - h), (x + w * .4, y - h), (x + w + 1, y)], INK, FINE * 1.1)


def draw_features(p, v):
    f = v.a.face; n = v.name

    def brow(a, m, b, o):
        """``o`` 1: the nose is at the side of ``b``."""
        k = f.frown; a, m, b = (a[0], a[1] - f.brow + (0 if o > 0 else k)), (m[0], m[1] - f.brow + k * .3), (b[0], b[1] - f.brow + (k if o > 0 else 0)); p.shape([c(*a), (m[0], m[1] - 3.4), c(b[0], b[1] - 2.6), c(b[0] + .5, b[1] + 3), (m[0], m[1] + 3)] if o > 0 else [c(a[0], a[1] - 2.6), (m[0], m[1] - 3.4), c(*b), (m[0], m[1] + 3), c(a[0] - .5, a[1] + 3)], 'ml_brow', line=False)

    def mouth(a, m, b):
        a, b, m = (a[0], a[1] - f.smile * .6), (b[0], b[1] - f.smile * .6), (m[0], m[1] + f.smile * .2)
        if f.mouth > 1: p.shape([c(*a), m, c(*b), (b[0] - 3, b[1] + f.mouth), (m[0], m[1] + f.mouth * 1.5), (a[0] + 3, a[1] + f.mouth)], 'ml_lip', line=False)
        else: p.shape([(m[0] - 8, m[1] + 1), (m[0], m[1] + 2), (m[0] + 8, m[1] + 1), (m[0] + 5, m[1] + 5), (m[0] - 5, m[1] + 5)], 'ml_lip_lt', line=False)
        p.mark([a, ((a[0] + m[0]) / 2, (a[1] + m[1]) / 2 + 1), m, ((b[0] + m[0]) / 2, (b[1] + m[1]) / 2 + 1), b], 'ml_lip', FINE)
    if n == 'front':
        draw_eye(p, -20, -63.5, 14, 6.6, -19, 6.6, f); draw_eye(p, 26, -63.5, 14, 6.6, 24, 6.6, f); brow((-33, -80), (-17, -88), (-4, -80), 1); brow((11, -80), (28, -89), (43, -82), -1); p.mark([(-4, -40), (1, -36.5), (8, -40)], 'ml_nose', FINE); mouth((-14, -30), (2, -26), (18, -30))
    elif n == 'quarter':
        draw_eye(p, -27, -66, 14, 6.8, -27, 6.6, f); draw_eye(p, 9, -65, 6, 6.6, 10, 4.4, f); brow((-46, -84), (-27, -92), (-9, -83), 1); brow((5, -83), (12, -89), (18, -86), -1); p.mark([(-1, -43), (5, -40.5), (12, -45)], 'ml_nose', FINE); mouth((-20, -35), (-4, -29), (7, -32))
    else: draw_eye(p, 6, -66, 9, 6.6, 9, 4.8, f); brow((-11, -87), (3, -93), (19, -85), 1); p.mark([(27, -45), (31, -41.5)], 'ml_nose', FINE); mouth((9, -36), (18, -31), (27, -31))


GLASSES = dict(front=(S((-39, -73), (-3, -73), (-6, -54), (-35, -54)), S((10, -73), (47, -73), (43, -54), (13, -54))), quarter=(S((-45, -75), (-5, -74), (-9, -57), (-40, -58)), S((5, -73), (31, -74), (27, -55), (9, -56))), side=(S((-9, -74), (26, -74), (23, -56), (-3, -58)),))
ARMS = dict(front=([(-3, -67), (3, -69), (10, -67)], [(-39, -72), (-46, -68)], [(47, -72), (51, -68)]), quarter=([(-5, -68), (5, -68)], [(-45, -73), (-74, -67)]), side=([(-9, -73), (-46, -67)], [(26, -74), (24, -55)]))


def draw_glasses(p, v):
    if v.a.form != 'base':
        from . import forms
        forms.draw_glasses(p, v, v.a.form, GLASSES.get(v.name, ()), ARMS.get(v.name, ())); return
    for q in GLASSES.get(v.name, ()): p.mark([*q, q[0]], 'ml_glass', 5); p.mark([(q[0][0], q[0][1] - 1), (q[1][0], q[1][1] - 1)], 'ml_glass', 7)
    for q in ARMS.get(v.name, ()): p.mark(q, 'ml_glass', 6 if v.name != 'side' or q[0][0] < 0 else 7)


@head_line
def draw_head(p, v):
    if v.name == 'back': draw_ears(p, v); draw_rings(p, v)
    else:
        if v.name == 'front': draw_ears(p, v)
        shade = {'front': [c(-42, -122), c(46, -122), (30, -106), (4, -102), (-16, -86), c(-42, -72)], 'quarter': [c(-64, -122), c(20, -122), (0, -106), (-20, -92), (-46, -74), c(-64, -66)], 'side': [c(-50, -122), c(14, -118), (-2, -92), (-16, -74), c(-50, -60)]}[v.name]
        p.shape(FACE[v.name], 'ml_skin', (shade, 'ml_skin_sh')); draw_features(p, v)
        if v.name != 'front': draw_ears(p, v)
        draw_rings(p, v)
    hair, dark = ('ml_hair', 'ml_hair_sh') if v.a.form == 'base' else ('mf_hair', 'mf_hair_sh'); p.shape(HAIR[v.name], hair, *[(q, dark) for q in HAIR_SH[v.name]])
    for q in STRANDS[v.name]: p.mark(q, dark, FINE)
    if v.name == 'quarter' or v.name == 'side': draw_ears(p, v); draw_rings(p, v)
    draw_glasses(p, v)
