"""Oiler in four views: the wrapped cap, grey curls, pixel shades, an open blue coat, a brown apron and buckled shoes.

Units: pixels of his turnaround. His chin is (0, 0), +y is down, the floor is 693, and he faces +x in the three-quarter and side
views. Index 0 is his right side, which is near us; 1 is far. ``Shape`` holds what you change to change him.
His shades are the ones of the old picture joke: they are made of square pixels, not of curves (``draw_shades``).
"""
import math
from dataclasses import dataclass, field

from .._cast.palette import register
from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, Pen, c, smooth
from .._bob_v2.drawing import band, lerp, segment, way
from .._cast.cloth import BendPen

register(o_wrap='#fbe3c8', o_wrap_sh=None, o_line='#4a3a34', o_hair='#a69c9f', o_hair_sh=None, o_skin='#fdac60', o_skin_sh=None, o_coat='#34497f', o_coat_sh=None, o_gold='#fdb131', o_gold_sh=None,
         o_trim='#83502f', o_trim_sh=None, o_apron='#834a2b', o_apron_sh=None, o_belt='#5b3625', o_shirt='#fde6cd', o_shirt_sh=None, o_cloth='#503529', o_cloth_sh=None, o_shoe='#553a2e', o_shoe_sh=None, o_sole='#4c3938', o_mouth='#3a1d18', o_shade='#0b0b10')
for k in [k for k in C if k.startswith('o_') and k.endswith('_sh')]: SHADE[k] = 1.0
LINE, FINE = 6.2, 3.0
THIN = 3.8                     # the line of what is small and inside his outline: the collar, the cravat, the edges of the coat
S = lambda *q: [c(*p) for p in q]
flip = lambda pts, m: [(2 * m - q[0], q[1]) + tuple(q[2:]) for q in pts]


@dataclass(frozen=True)
class Shape:
    sleeve: float = 27;  roll: float = 32;  forearm: float = 16;  wrist: float = 12.5;  hand: float = 1.6
    hip: float = 33;     knee: float = 31;  hem: float = 34       # straight trousers that break over the shoe
    floor: float = 693;  sole: float = 14
    face: float = 1.13             # how wide his face is. 1 is the sheet


@dataclass(frozen=True)
class Face:
    """What his face says. His eyes do not show: the brows, the mouth and the tilt of the shades do it."""
    brow: float = 0
    frown: float = 0
    mouth: float = 0
    smile: float = 0
    shades: float = 0        # the shades slip down his nose
    eyes: float = 1.0


FACES = dict(calm={}, happy=dict(brow=3, smile=4, mouth=5), determined=dict(frown=5, smile=-3), angry=dict(frown=8, smile=-8, mouth=3), surprised=dict(brow=7, mouth=7, smile=-4, shades=5), pained=dict(frown=-5, smile=-9, mouth=5),
             worried=dict(frown=-6, brow=3, smile=-6), thinking=dict(brow=4, smile=-2, shades=3), asleep=dict(smile=-2, shades=4))


@dataclass(frozen=True)
class Oiler:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    line: float = LINE
    head_size: float = 1.08         # how much larger than on the sheet the head is, so that the cast agrees
    fine: float = FINE

    def pen(self): return BendPen(self.line, self.fine)


_coat = [(-30, 6), (-52, 24), (-82, 40), (-72, 90), (-60, 150), (-64, 196), (-80, 280), (-99, 390), c(-113, 474), (-80, 483), c(-43, 486), (-40, 330), (-31, 200), (-28, 60), c(-24, 20)]
_edge = [c(-26, 4), (-46, 22), (-50, 36), c(-38, 47), (-46, 58), (-46, 200), (-52, 330), c(-58, 480), c(-42, 486), (-40, 330), (-31, 200), (-29, 60), c(-24, 24)]
VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-76, 62), elbow=(-91, 184), wrist=(-107, 272)), dict(shoulder=(63, 62), elbow=(79, 184), wrist=(95, 272))), thumbs=(1, -1), rolls=(150, 210), sides=('left', 'right'),
        legs=(dict(hip=(-43, 330), knee=(-51, 500), ankle=(-56, 632), toe=(-108, -26)), dict(hip=(26, 330), knee=(33, 500), ankle=(38, 632), toe=(8, 92))),
        coats=(_coat, flip(_coat, -7)), edges=(_edge, flip(_edge, -7)), hems=([(-120, 465), (-82, 474), (-40, 477)], [(26, 477), (70, 474), (108, 465)]), diamonds=((-73, 438, 9), (59, 438, 8)), behind=[(-28, 18), (14, 18), (53, 48), (39, 180), c(84, 466), (-7, 472), c(-98, 466), (-53, 180), (-67, 48)],
        apron=[c(-58, 92), c(46, 92), (40, 198), (57, 284), c(69, 458), (-6, 463), c(-81, 458), (-69, 284), (-52, 198)],
        seams=([(-60, 142), (48, 142)], [(-58, 226), (-6, 246), (46, 226)], [(-70, 322), (-6, 334), (58, 322)]),
        belt=(-52, 40, 173, 203), buckle=(2, 188, 17, 17),
        neck=(-24, 12), cravat=(-1, 41, 0), shoes=(-65, 48)),
    quarter=dict(
        arms=(dict(shoulder=(-66, 66), elbow=(-82, 184), wrist=(-83, 272)), dict(shoulder=(54, 66), elbow=(74, 180), wrist=(80, 268))), thumbs=(1, -1), rolls=(165, 235), sides=('left', 'right'),
        legs=(dict(hip=(-50, 330), knee=(-56, 500), ankle=(-66, 632), toe=(-104, -4)), dict(hip=(20, 330), knee=(21, 500), ankle=(20, 632), toe=(-11, 112))),
        coats=([(-34, 4), (-48, 22), (-84, 40), (-78, 100), (-54, 160), (-54, 200), (-66, 262), (-92, 360), c(-115, 468), (-66, 481), c(-3, 486), (3, 330), (8, 200), (5, 90), c(-10, 44), c(-20, 20)],
               [(29, 22), (50, 34), (62, 56), (70, 150), (80, 300), c(96, 474), c(72, 481), (62, 330), (55, 180), (50, 80), c(40, 44)]),
        edges=([c(-30, 2), (-46, 20), (-30, 38), c(-14, 48), (-18, 56), (-10, 110), (-10, 250), c(-14, 482), c(-3, 486), (3, 330), (8, 200), (5, 90), c(-8, 44), c(-22, 18)], [(19, 17), (39, 26), c(48, 41), (54, 90), (60, 200), (66, 330), c(80, 480), c(72, 481), (62, 330), (55, 180), (48, 82), c(29, 49), (32, 39)]),
        hems=([(-124, 460), (-66, 472), (2, 477)], [(68, 472), (100, 465)]), diamonds=((-31, 437, 11), (83, 432, 4)), behind=[(-31, 18), (22, 18), (54, 44), (60, 180), c(87, 465), (-8, 472), c(-98, 458), (-44, 180), (-65, 50)],
        apron=[c(5, 90), c(50, 90), (56, 200), c(65, 456), (34, 459), c(1, 458), (8, 200)], seams=([(6, 138), (53, 138)], [(9, 226), (34, 242), (56, 226)], [(6, 318), (36, 330), (62, 318)]), belt=(-47, 56, 173, 203), buckle=(42, 187, 13, 17),
        neck=(-26, 14), cravat=(17, 40, 8), shoes=(-50, 52)),
    side=dict(
        arms=(dict(shoulder=(-36, 78), elbow=(-37, 186), wrist=(-32, 270)), dict(shoulder=(-14, 78), elbow=(-12, 186), wrist=(-4, 268))), thumbs=(1, 1), rolls=(180, 330), sides=('left', 'right'),
        legs=(dict(hip=(-26, 330), knee=(-30, 500), ankle=(-37, 632), toe=(-78, 67)), dict(hip=(-24, 330), knee=(-27, 500), ankle=(-33, 632), toe=(-74, 71))),
        coats=([(-38, 8), (-52, 32), (-66, 70), (-68, 110), (-58, 160), (-56, 206), (-68, 270), (-84, 370), c(-97, 474), (-30, 485), c(37, 483), (36, 300), (31, 130), (14, 60), c(0, 40), c(-20, 14)],),
        edges=([c(-38, 8), c(-46, 24), (-18, 40), c(6, 50), (18, 110), (21, 220), c(20, 484), c(37, 483), (36, 300), (31, 130), c(14, 56), c(-2, 34)],), hems=([(-104, 464), (-30, 476), (42, 474)],), diamonds=((2, 437, 11),), behind=None,
        apron=[c(4, 90), c(41, 90), (47, 160), (51, 230), (56, 300), (59, 370), c(63, 448), c(-14, 455), (-11, 370), (-10, 300), (-8, 220)], seams=([(-8, 312), (24, 322), (55, 316)],), belt=(-46, 49, 173, 203), buckle=(47, 186, 6, 17), neck=(-28, 12), cravat=(20, 40, 14), shoes=(0,)),
    back=dict(
        arms=(dict(shoulder=(70, 62), elbow=(93, 184), wrist=(106, 272)), dict(shoulder=(-74, 62), elbow=(-94, 184), wrist=(-108, 272))), thumbs=(-1, 1), rolls=(20, 340), sides=('left', 'right'),
        legs=(dict(hip=(36, 330), knee=(40, 500), ankle=(43, 632), toe=(12, 94)), dict(hip=(-42, 330), knee=(-48, 500), ankle=(-54, 632), toe=(-104, -25))),
        coats=([c(-34, 18), (-78, 40), (-68, 100), (-56, 160), (-56, 204), (-78, 300), (-94, 390), c(-109, 476), (0, 489), c(104, 476), (90, 390), (73, 300), (51, 204), (51, 160), (64, 100), (77, 40), c(35, 18)],), edges=(), hems=([(-115, 466), (0, 479), (110, 466)],),
        diamonds=((-67, 437, 10), (64, 437, 10)), behind=None, apron=None, seams=(), belt=(-46, 44, 173, 203), buckle=None, neck=(-18, 15), cravat=None, shoes=()))

# ---- limbs ------------------------------------------------------------------------------------------------------------------------


def leg_widths(s, first, slim=False):
    """``slim``: from the side the coat hides the hips, and they must not come out behind it when it swings."""
    h, k, m = s.hip, s.knee, s.hem; t = h - 13 if slim else h; return [(0, t, t), (.5, h - (6 if slim else 1), h - 1), (1, k, k)], [(0, k, k), (.55, k, k), (.84, m + (1 if first else 0), m), (1, m - 6, m - 6)]   # the shin ends at ``HEM`` of its length


HEM = .94


def draw_shoe(p, v, i, pitch=0):
    """The shoe of leg ``i`` as he stands: a wide buckle over the front, and a sole with a heel."""
    s, J = v.s, v.rest_legs[i]; A = J['ankle']; x0, x1 = J['toe']; f = s.floor; top = f - s.sole; x, y = A; w = s.hem - 7; g = math.radians(pitch); side = v.name in ('quarter', 'side')
    F = lambda q: (x + (q[0] - x) * math.cos(g) - (q[1] - y) * math.sin(g), y + (q[0] - x) * math.sin(g) + (q[1] - y) * math.cos(g)) + tuple(q[2:]); T = lambda q: list(map(F, q))
    if side: pts, cap = [c(x - w, y - 8), (x - w - 3, y + 16), c(x0 + 2, top + 3), c(x1 - 2, top + 3), (x1 - 1, top - 13), (x1 - 11, top - 27), (x1 - 30, top - 34), (x + w + 14, top - 35), c(x + w, y - 8)], [(x + 18, top - 2), (x + 24, top - 20), (x + 42, top - 32)]
    else:
        o = -1 if abs(x0 - x) > abs(x1 - x) else 1; out = x0 if o < 0 else x1; inn = x1 if o < 0 else x0
        pts = [c(x - o * w, y - 8), (inn - o * 1, top - 26), c(inn, top + 3), c(out, top + 3), (out - o * 1, top - 16), (out - o * 12, top - 34), c(x + o * (w - 2), y - 8)]; cap = [(x - o * 14, top), (x - o * 8, top - 22), (x + o * 14, top - 34)]
    p.shape(T(pts), 'o_shoe', (T([c(x0 - 9, top - 7), c(x1 + 9, top - 7), c(x1 + 9, top + 9), c(x0 - 9, top + 9)]), 'o_shoe_sh')); p.mark(T(cap), width=FINE)
    p.shape(T(rounded([(x0 - 1, top), (x1 + 2, top), (x1 + 1, f), (x0, f)], 6)), 'o_sole')
    if side: p.shape(T([c(x + 2, f + 3), c(x + 3, f - 6), c(x + 18, f + 3)]), INK, line=False)
    if v.name != 'back':
        b = v.shoes[min(i, len(v.shoes) - 1)] + (4 if i and v.name == 'side' else 0); t = math.radians(28 if side else 0); q = lambda u, w_: F((b + u * math.cos(t) - w_ * math.sin(t), y + 5 + u * math.sin(t) + w_ * math.cos(t))); k = 1 if side else .95
        p.shape(rounded([q(-19 * k, -11), q(16 * k, -11), q(20 * k, 12), q(-20 * k, 12)], 3), 'o_gold'); p.shape([c(*q(-9, -3)), c(*q(8, -3)), c(*q(10, 5)), c(*q(-10, 5))], 'o_shoe', line=False)
        p.mark([q(-9, -3), q(8, -3), q(10, 5), q(-10, 5), q(-9, -3)], width=FINE)


def draw_hand(p, thumb_side, size):
    """A long thin hand, hanging from (0, 0)."""
    k = size / 1.6; P = lambda x, y: (thumb_side * x * k, y * k)
    p.shape([c(*P(-12, -6)), P(-18, 16), P(-21, 36), P(-18, 54), P(-8, 70), P(4, 84), P(12, 86), P(13, 78), P(8, 62), P(9, 46), P(14, 26), c(*P(12, -6))], 'o_skin', ([c(*P(-40, 36)), P(-15, 54), P(0, 76), c(*P(14, 100)), c(*P(-40, 100))], 'o_skin_sh'))
    p.mark([P(-11, 44), P(-5, 62), P(6, 80)], width=FINE); p.mark([P(-1, 44), P(4, 60), P(9, 74)], width=FINE)
    p.shape([c(*P(4, 12)), P(18, 18), P(23, 34), P(25, 52), P(20, 59), P(14, 54), P(11, 38), c(*P(3, 30))], 'o_skin', line=False); p.mark([P(12, 6), P(19, 19), P(23, 34), P(25, 52), P(20, 59), P(14, 54), P(11, 38)], width=LINE)


def draw_forearm(p, s, n):
    """The elbow fits inside the shirt cuff."""
    f, w = s.forearm, s.wrist; p.shape([c(-w, n + 2), (-f, n * .4), (-f, 0), (-f * .7, -12), (0, -f), (f * .7, -12), (f, 0), (f, n * .4), c(w, n + 2)], 'o_skin', (S((-40, -40), (40, -40), (40, 27), (-40, 23)), 'o_skin_sh'))
    p.shape(S((-w + 3, n - 8), (w - 3, n - 8), (w - 3, n + 10), (-w + 3, n + 10)), 'o_skin', line=False)


def draw_sleeve(p, s, n):
    w = s.sleeve; p.shape([(-w * .72, -21), (0, -31), (w * .74, -21), (w, 6), (w, n * .5), c(w + 2, n * .7), c(-w - 2, n * .7), (-w - 1, n * .5), (-w, 6)], 'o_coat', ([c(w * .45, n), (w * .5, n * .5), (w * .7, 4), c(w * 2, -10), c(w * 2, n)], 'o_coat_sh'))
    p.mark([(-w * .5, n * .52), (0, n * .57), (w * .4, n * .52)], 'o_coat_sh', FINE)


def draw_roll(p, s, n):
    """The turned-up sleeve: a gold band and the roll of the coat under it."""
    band(p, (0, n), 90, 22, 2 * s.forearm + LINE, "o_shirt", "o_shirt_sh", r=5)
    band(p, (0, n * .92), 90, s.roll, 25, 'o_coat', 'o_coat_sh', r=10); band(p, (0, n * .755), 90, s.roll - 2, 25, 'o_gold', 'o_gold_sh', r=6)


# ---- body -------------------------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False):
    a, b = v.rest_legs[0]['hip'][0], v.rest_legs[1]['hip'][0]; w = v.s.hip - (15 if v.name == 'quarter' else 0); l, r = min(a, b) - w, max(a, b) + w
    p.shape([c(l + 12, 250), (l, 310), (l + 6, 352), ((l + r) / 2, 372), (r - 6, 352), (r, 300), c(r - 12, 250)], 'o_cloth', line=ink)


def draw_coat_behind(p, v):
    if v.behind: p.shape(v.behind, 'o_coat_sh')


SHIRT = dict(
    front=[(-24, 18), (-69, 48), (-58, 112), (-51, 183), c(-57, 264), c(42, 264),
           (39, 183), (48, 112), (56, 48), (12, 18)],
    quarter=[(-26, 18), (-69, 48), (-60, 106), (-46, 183), c(-54, 264), c(46, 264),
             (49, 183), (46, 100), (40, 52), (14, 18)],
    side=[(-28, 18), (-55, 65), (-56, 112), (-45, 183), c(-49, 264), c(39, 264),
          (43, 183), (38, 97), (28, 55), (12, 18)],
    back=[(-18, 12), (-67, 48), (-52, 120), (-45, 183), c(-52, 264), c(46, 264),
          (43, 183), (48, 120), (64, 48), (15, 12)])


def draw_shirt(p, v):
    """The shirt extends under the coat and apron to the top of the trousers."""
    p.shape(SHIRT[v.name], 'o_apron')


def draw_front(p, v):
    """The apron extends under the belt."""
    if not v.apron: return
    a = v.apron
    if v.name == "front":
        p.shape(S((-39, 24), (-26, 18), (-35, 96), (-49, 96)), "o_belt")
        p.shape(S((14, 18), (27, 24), (37, 96), (23, 96)), "o_belt")
    p.shape(a, "o_apron")
    Pen.count += 1; j = f'k{Pen.count}'; p.out.append(f'<clipPath id="{j}"><path d="{smooth(p.through(a))}"/></clipPath><g clip-path="url(#{j})">')
    for q in v.seams: p.mark(q, width=FINE)
    p.out.append('</g>')


def draw_belt(p, v):
    """The belt goes around the shirt. The coat covers its ends."""
    left, right, top, bottom = v.belt
    p.shape(rounded([(left, top), (right, top), (right + 1, bottom), (left - 1, bottom)], 5), 'o_belt')
    if not v.buckle:
        return
    x, y, w, h = v.buckle; p.shape(rounded([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], 4), 'o_gold')
    if w > 8: p.shape(S((x - w + 8, y - h + 8), (x + w - 8, y - h + 8), (x + w - 8, y + h - 8), (x - w + 8, y + h - 8)), 'o_belt'); p.mark([(x - w + 5, y), (x + 1, y)], 'o_gold', FINE * 1.5)


def draw_collar(p, v):
    """The points of the shirt collar and the cravat with its knot."""
    if not v.cravat: return
    x, y, t = v.cravat; x0, x1 = v.neck; side = v.name == 'side'; turned = v.name in ('quarter', 'side'); keep, p.line = p.line, THIN
    p.shape([c(x0 - 2, 4), c(x0 - 5, 40), c(x - 6, y + 42), c(x + 10, y + 42), c(x1 + (3 if side else 9), 36), *([c(x1 + 1, 16)] if turned else [c(x1 + 4, 4), c(x, y - 12)])], 'o_shirt', (S((x0 - 9, 34), (x - 8, y + 4), (x + 30, y + 2), (x + 30, y + 60), (x0 - 9, y + 60)), 'o_shirt_sh'))
    if not side: p.shape([c(x0 - 1, 3), c(x - 3, y - 7), (x - 10, y + 5), c(x0 - 3, 40)], 'o_shirt'); p.shape([c(x1 + 1, 15) if turned else c(x1 + 2, 3), c(x + 4, y - 7), (x + 12, y + 5), c(x1 + 7, 38)], 'o_shirt')
    q = lambda u, w: (x + u + t * w / 45, y + w)
    p.shape([c(*q(-4, 6)), q(-13, 28), c(*q(-17, 38)), c(*q(-9, 49)), c(*q(0, 45)), c(*q(9, 49)), c(*q(17, 38)), q(12, 26), c(*q(5, 6))] if not side else [c(*q(-3, 4)), q(-2, 24), c(*q(2, 46)), c(*q(12, 40)), q(16, 24), c(*q(6, 4))], 'o_shirt', ([c(*q(1, 0)), c(*q(2, 60)), c(*q(30, 60)), c(*q(30, 0))], 'o_shirt_sh'))
    p.mark([q(0, 10), q(0, 42)], 'o_line', FINE * .8); p.disc(x, y, 8, 8.5, 'o_shirt', THIN); p.line = keep


def draw_coat(p, v, i=None):
    for k, pts in enumerate(v.coats):
        if i is not None and k != i: continue
        far = k == 1; p.shape(pts, 'o_coat'); Pen.count += 1; j = f'k{Pen.count}'; d = smooth(p.through(pts)); p.out.append(f'<clipPath id="{j}"><path d="{d}"/></clipPath><g clip-path="url(#{j})"><path d="{smooth(p.through(v.hems[k]), False)}" fill="none" stroke="{C["o_gold"]}" stroke-width="17"/></g><path d="{d}" fill="none" stroke="{INK}" stroke-width="{LINE}"/>')
        if k < len(v.edges):
            e = v.edges[k]; Pen.count += 1; j2 = f'k{Pen.count}'; de = smooth(p.through(e)); p.out.append(f'<path d="{de}" fill="{C["o_trim"]}"/><clipPath id="{j2}"><path d="{de}"/></clipPath><g clip-path="url(#{j2})"><path d="{smooth(p.through(v.hems[k]), False)}" fill="none" stroke="{C["o_gold"]}" stroke-width="17"/></g><path d="{de}" fill="none" stroke="{INK}" stroke-width="{THIN}"/>')
    for k, (x, y, w) in enumerate(v.diamonds):
        if v.name in ('front', 'quarter') and i is not None and k != i: continue
        p.mark([c(x, y - 19), c(x + w, y), c(x, y + 19), c(x - w, y), c(x, y - 19), c(x + w, y)], 'o_gold', 5)
    if v.name == 'back': p.mark([(0, 22), (0, 484)], width=FINE); p.mark([(-32, 180), (0, 184), (28, 180)], width=FINE); p.mark([(-32, 197), (0, 202), (32, 194)], width=FINE); p.shape([c(-18, 6), (-28, 10), c(-37, 24), (0, 19), c(37, 24), (28, 10), c(18, 6)], 'o_trim')


def draw_neck(p, v):
    x0, x1 = v.neck; b = v.name == 'back'; y = 14 if b else 30; p.shape(S((x0, -30), (x0, y - 14), ((x0 + x1) / 2, y), (x1, y - 14), (x1, -30)), 'o_skin', (S((x0 - 4, -30), (x0 - 4, 5), ((x0 + x1) / 2, 14), (x1 + 4, 8), (x1 + 4, -30)), 'o_skin_sh'), line=False)
    for x in (x0, x1): p.mark([(x, -24), (x, y - 14)], width=LINE)


# ---- head -------------------------------------------------------------------------------------------------------------------------

HAIR = dict(
    front=([(-60, -80), (-74, -62), (-74, -44), c(-66, -36), (-82, -36), (-79, -22), c(-68, -17), (-64, -6), c(-52, -5), (-42, -2), (-24, -6), c(-24, -60)], [(40, -90), (52, -84), (50, -72), (54, -56), c(45, -36), (54, -34), (52, -20), c(42, -15), (38, -6), (24, -4), c(16, -10), c(30, -60)]),
    quarter=([(-58, -78), (-68, -62), c(-69, -52), (-82, -54), (-82, -42), c(-70, -34), (-80, -28), (-74, -14), c(-60, -10), (-54, -3), c(-42, -4), (-34, -1), c(-26, -6), c(-26, -44)],),
    side=([(-60, -80), (-78, -60), c(-79, -42), (-92, -42), (-93, -26), c(-79, -18), (-76, -6), c(-60, -3), (-54, 3), c(-42, 1), (-32, 1), c(-20, -8), c(-14, -44), c(-30, -76)],),
    back=([c(-54, -82), (-52, -52), c(-53, -38), (-66, -37), (-63, -20), c(-50, -16), (-50, -4), (-34, 0), c(-28, -7), (-22, 2), (-6, 2), c(0, -6), (6, 2), (22, 2), c(28, -7), (36, 0), (50, -4), c(52, -16), (66, -20), (71, -38), c(58, -40), (56, -56), c(60, -82)],))
FACE = dict(front=[c(-44, -104), (-47, -66), (-42, -38), (-28, -13), (-2, 0), (20, -9), (34, -32), (39, -64), c(40, -104), (22, -118), (-22, -118)],
            quarter=[c(-26, -104), (-26, -62), (-29, -40), (-22, -22), (-2, -10), (24, -1), (38, -3), (48, -14), (53, -36), (55, -60), c(50, -100), (36, -118), (0, -116)],
            side=[c(-2, -104), (-4, -66), (-8, -34), (2, -16), (22, -6), (42, -1), (50, -10), (52, -26), c(55, -46), (64, -50), (67, -60), (58, -69), c(50, -77), (47, -96), c(38, -118), (14, -116)])
CAP = dict(
    front=([c(-62, -73), (-76, -88), (-79, -104), (-84, -118), (-80, -140), (-68, -159), (-50, -170), (-28, -176), (0, -184), (24, -176), (37, -161), (44, -143), (51, -124), (50, -107), c(41, -92), (33, -108), (18, -117), (0, -119), (-22, -114), (-45, -97)],
           [[(-79, -136), (-50, -157), (-20, -166), (8, -168), (36, -160)], [(-78, -110), (-52, -132), (-14, -148), (18, -152), (43, -138)], [(-68, -84), (-44, -112), (-14, -124), (18, -129), (46, -116)], [(-46, -158), (-32, -170), (-18, -176)]]),
    quarter=([c(-68, -62), (-80, -75), (-90, -90), (-91, -108), (-96, -125), (-89, -145), (-72, -161), (-50, -170), (-30, -176), (-5, -184), (20, -178), (35, -163), (46, -145), (52, -125), (51, -108), c(48, -97), (38, -113), (18, -118), (-5, -113), (-30, -95), (-52, -75)],
             [[(-90, -124), (-60, -150), (-20, -164), (14, -167), (34, -161)], [(-86, -98), (-52, -128), (-6, -146), (28, -152), (46, -140)], [(-79, -78), (-46, -106), (-4, -126), (36, -131), (50, -120)], [(-46, -160), (-30, -170), (-6, -175)]]),
    side=([c(-76, -52), (-92, -67), (-103, -84), (-104, -96), (-98, -110), (-99, -125), (-90, -142), (-77, -158), (-60, -169), (-38, -177), (-15, -185), (8, -178), (25, -165), (39, -151), (46, -136), (47, -124), c(42, -112), (34, -119), (12, -112), (-24, -87)],
          [[(-84, -141), (-50, -156), (-10, -170)], [(-96, -104), (-60, -128), (-14, -152), (20, -166)], [(-90, -76), (-50, -106), (0, -130), (36, -146)], [(-60, -78), (-30, -106), (6, -122), (40, -127)], [(-46, -160), (-24, -174), (0, -180)]]),
    back=([c(-54, -76), (-62, -92), (-62, -112), (-66, -130), (-58, -150), (-38, -168), (-20, -182), (0, -185), (20, -179), (48, -167), (66, -148), (74, -128), (72, -108), (69, -90), c(60, -74), (30, -65), (2, -62), (-28, -65)],
          [[(-36, -167), (-24, -154), (10, -146), (46, -152), (52, -160)], [(-60, -141), (-20, -124), (20, -120), (56, -128), (70, -138)], [(-60, -112), (-20, -92), (24, -86), (60, -96), (70, -112)], [(-22, -154), (0, -170), (24, -176)]]))
#: One lens of the shades, a row for each line of pixels: (first pixel, last pixel + 1) from the outer edge to his nose.
#: The top is a thick bar, and only the bottom has steps. The other lens is its mirror image.
LENS = ((0, 12), (0, 12), (0, 12), (0, 11), (1, 11), (2, 10), (3, 9))
#: The lit pixels, (column, row) from the left of each lens.
GLINT = ((3, 2), (5, 2), (4, 3), (6, 3), (5, 4), (7, 4))


def draw_shades(p, v):
    """Square pixels only. A lens is 12 pixels wide; the far one has narrower pixels as his head turns."""
    if v.name == 'back': return
    h = 4.5; y = -87 + v.a.face.shades
    box = lambda x, r, w, n, fill, m=1: p.out.append(f'<rect x="{x:.2f}" y="{y + r * h:.2f}" width="{w * n + .2:.2f}" height="{h * m + (.6 if fill != "#f9fafb" else .2):.2f}" fill="{fill}"/>')

    def lens(x, w, right=False):
        for r, (a, b) in enumerate(LENS): box(x + (12 - b if right else a) * w, r, w, b - a, C['o_shade'])
        for a, r in GLINT: box(x + a * w, r, w, 1, '#f9fafb')

    def arm(x, end):                               # the arm of the shades goes back to his ear, and down a little
        n = 4; w = (x - end) / n
        for k in range(n): box(x - (k + 1) * w, .3 + k * .28, w, 1, C['o_shade'], 3 - k * .12)
    if v.name == 'front': w = 4.55 * (.5 + v.s.face / 2.26); m = wide(v, -1); lens(m - 12 * w, w); lens(m, w, True)
    elif v.name == 'quarter': arm(-19, -48); lens(-20, 4.25); lens(31, 3.4, True)
    else: arm(17, -30); lens(16, 3.75, True)


#: The line that his face gets wider from, and how much of the width goes there.
MIDDLE = dict(front=(-3, 1.0), quarter=(14, .8), side=(30, .35), back=(2, .5))


def wide(v, x):
    """``x`` on his face, with the width of the face."""
    m, k = MIDDLE[v.name]; return m + (x - m) * (1 + (v.s.face - 1) * k)


def draw_ear(p, x, y, o=1, w=1.0):
    X = lambda k: x + k * o * w; p.shape([(X(13), y - 6), (X(4), y - 18), (X(-9), y - 15), (X(-13), y - 1), (X(-7), y + 13), (X(6), y + 21), (X(14), y + 18)], 'o_skin'); p.mark([(X(-6), y - 6), (X(0), y - 10), (X(6), y - 2), (X(3), y + 5), (X(9), y + 10)], 'o_skin_sh', FINE * 1.3)


def draw_features(p, v):
    f = v.a.face; n = v.name; q = Pen(p.line, p.fine); out, p = p, q
    brow = lambda a, m, b, o: p.mark([(a[0], a[1] - f.brow + (f.frown if o > 0 else -f.frown * .3)), (m[0], m[1] - f.brow), (b[0], b[1] - f.brow + (f.frown if o < 0 else -f.frown * .3))], 'o_hair_sh', FINE * 1.35)

    def mouth(a, m, b):
        a, b, m = (a[0], a[1] - f.smile * .7), (b[0], b[1] - f.smile * .7), (m[0], m[1] + f.smile * .3)
        if f.mouth > 1: p.shape([c(*a), m, c(*b), (b[0] - 4, b[1] + f.mouth * 1.4), (m[0], m[1] + f.mouth * 1.8), (a[0] + 4, a[1] + f.mouth * 1.4)], 'o_mouth', line=False)
        p.mark([a, ((a[0] * 2 + m[0]) / 3, a[1] + (m[1] - a[1]) * .62), m, ((b[0] * 2 + m[0]) / 3, b[1] + (m[1] - b[1]) * .62), b], width=FINE * 1.2)
    if n == 'front': brow((-37, -93), (-24, -97), (-12, -93), -1); brow((12, -93), (24, -97), (34, -93), 1); p.mark([(8, -56), (12, -50), (7, -44), (0, -43), (-7, -48)], width=FINE * 1.2); mouth((-22, -36), (-2, -28), (20, -36)); p.mark([(-28, -40), (-30, -34), (-28, -29)], 'o_skin_sh', FINE * .8); p.mark([(-5, -20), (4, -20)], 'o_skin_sh', FINE * .8)
    elif n == 'quarter': brow((-9, -93), (4, -97), (18, -93), -1); brow((29, -92), (35, -96), (40, -94), 1); p.mark([(42, -58), (47, -51), (41, -45), (28, -47)], width=FINE * 1.2); mouth((8, -38), (26, -30), (45, -36)); p.mark([(4, -43), (0, -36), (1, -30)], 'o_skin_sh', FINE * .8); p.mark([(28, -23), (36, -23)], 'o_skin_sh', FINE * .8)
    else: brow((18, -92), (28, -98), (40, -96), -1); p.mark([(48, -50), (56, -49)], width=FINE); mouth((28, -39), (38, -32), (53, -31)); p.mark([(28, -45), (22, -38), (22, -31)], 'o_skin_sh', FINE * .8)
    m, k = MIDDLE[n]; k = 1 + (v.s.face - 1) * k * .5; out.out.append(f'<g transform="translate({m * (1 - k):.2f} 0) scale({k:.3f} 1)">{"".join(q.out)}</g>')


def blown(v, pts):
    """The curls where the air takes them: their tips go back, and up a little. The roots stay under the cap."""
    back = getattr(v, 'stream', 0); o = -1 if v.name in ('quarter', 'side') else 0
    if not back or not o: return pts
    def go(q): free = max(0, min(1, (-30 - q[0]) / 45)) * max(0, min(1, (q[1] + 85) / 70)); return (q[0] + o * back * .55 * free, q[1] - abs(back) * .35 * free) + tuple(q[2:])
    return [go(q) for q in pts]


def draw_hair(p, v):
    for q in HAIR[v.name]: q = blown(v, q); x = [a[0] for a in q]; p.shape(q, 'o_hair', ([c(min(x) - 9, -14), (sum(x) / len(x), -20), c(max(x) + 9, -14), c(max(x) + 9, 9), c(min(x) - 9, 9)], 'o_hair_sh'))
    if v.name == 'back':
        for x in (-34, -12, 12, 36): p.mark([(x, -58), (x + 2, -38), (x - 1, -18)], 'o_hair_sh', FINE)


def draw_cap(p, v):
    pts, lines = CAP[v.name]; x = [q[0] for q in pts]; a, b = min(x), max(x)
    low = dict(front=[c(a - 9, -122), (-66, -112), (-58, -92), (-30, -104), (0, -114), (30, -112), c(b + 9, -112), c(b + 9, -60), c(a - 9, -60)], quarter=[c(a - 9, -114), (-78, -106), (-58, -84), (-30, -102), (0, -118), (38, -116), c(b + 9, -112), c(b + 9, -50), c(a - 9, -50)],
               side=[c(a - 9, -100), (-86, -94), (-66, -72), (-30, -90), (10, -114), (36, -122), c(b + 9, -120), c(b + 9, -44), c(a - 9, -44)], back=[c(a - 9, -88), (-30, -76), (0, -72), (34, -76), c(b + 9, -92), c(b + 9, -50), c(a - 9, -50)])[v.name]
    p.shape(pts, 'o_wrap', (low, 'o_wrap_sh'))
    for q in lines: p.mark(q, 'o_line', FINE)


def draw_head(p, v):
    n = v.name; draw_hair(p, v)
    if n == 'back': draw_ear(p, -58, -56, 1, .55); draw_ear(p, 62, -58, -1, .55); draw_hair(p, v); draw_cap(p, v); return
    if n == 'front': draw_ear(p, wide(v, -58) + 1, -56); draw_ear(p, wide(v, 49) - 1, -57, -1, .7)
    p.shape([(wide(v, q[0]), q[1]) + tuple(q[2:]) for q in FACE[n]], 'o_skin', (S((-60, -130), (-60, -104), (10, -112), (70, -106), (70, -130)), 'o_skin_sh'))
    burn = dict(front=[[(-54, -92), (-44, -96), (-46, -70), (-45, -52), (-51, -48), (-53, -62)]], quarter=[[(-48, -80), (-26, -100), (-28, -74), (-23, -56), (-29, -47), (-36, -56), (-38, -72)]], side=[[(-30, -78), (0, -102), (-3, -76), (1, -56), (-6, -46), (-14, -54), (-16, -72)]])[n]
    for q in burn: p.shape([(wide(v, a), b) for a, b in q], 'o_hair')
    draw_features(p, v)
    if n != 'front': draw_ear(p, wide(v, -46 if n == 'quarter' else -28), -57)
    draw_cap(p, v); draw_shades(p, v)
