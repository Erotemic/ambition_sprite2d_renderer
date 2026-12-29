"""Galwah Twist in four views: slick hair from a side parting, a long dark green coat with gold buttons, mauve trousers.

Units: pixels of his turnaround. His chin is (0, 0), +y is down, the floor is 702, and he faces +x in the three-quarter and side
views. Index 0 is his right side, which is near us; 1 is far.
``Shape`` holds what you change to change him, ``Face`` is what his face says, ``VIEWS`` says where his landmarks are,
``hair`` has his hair, and each ``draw_*`` makes one thing.
"""
import math
from dataclasses import dataclass, field

from .._cast.palette import register
from .._alice_v3.head import C, SHADE
from .._cast.drawing import INK, Pen, band, c, lerp, rounded, segment, smooth, way
from . import hair

# His colours are in the palette that the pen reads, with ``g_`` before the name.
register(g_skin='#fdbb87', g_skin_sh=None, g_hair='#3b2721', g_hair_lt='#54382d', g_hair_line='#1f1411', g_coat='#404936', g_coat_sh=None, g_trim='#a0a583', g_lining='#1d211d',
         g_shirt='#fce4be', g_shirt_sh=None, g_cloth='#a68182', g_cloth_sh=None, g_shoe='#503229', g_shoe_sh=None, g_shoe_lt=None, g_belt='#54342a', g_belt_sh=None,
         g_gold='#fccf1f', g_gold_sh=None, g_buckle='#e6b12f', g_white='#fdf9f2', g_iris='#4a2d22', g_pupil='#170f0e', g_lip='#5d3021', g_mouth='#6d2620', g_teeth='#fdf6ea')
SHADE.update({k: 1.0 for k in C if k.startswith('g_')})
LINE, HEAD, SMALL, FINE = 6.2, 4.8, 4.0, 2.4        # his outline, the lines of his head, the lines of small things, the marks
S = lambda *q: [c(*p) for p in q]                    # straight lines through points


@dataclass(frozen=True)
class Shape:
    shoulders: float = 0;  coat_length: float = 0;  coat_flare: float = 0  # added to the sheet, in pixels
    elbow: float = 19;     forearm: float = 18.5                          # half widths of the sleeve
    cuff: float = 25;      cuff_height: float = 50;  hand: float = 1.0
    thigh: float = 26;     knee: float = 23.5; calf: float = 20.5          # half widths of the trousers
    flare: float = 25.5;   hem: float = 24.5                                # where the trousers break over the shoe, and their end
    trim: float = 4.2;     button: float = 6.6
    floor: float = 702;    sole: float = 16


@dataclass(frozen=True)
class Face:
    """What his face says. 0 is at rest; + is up, wide or happy. ``frown`` + brings the inner ends of his brows down."""
    eyes: float = 1.0
    look: float = 0
    brow: float = 0
    frown: float = 0
    mouth: float = 0           # how far it is open
    smile: float = 0
    smirk: float = 1.2         # one corner of his mouth is higher
    teeth: bool = False


FACES = dict(calm={}, determined=dict(eyes=.85, frown=2, brow=-1, smile=-2, smirk=0), angry=dict(eyes=.8, frown=4, brow=-2, smile=-4, mouth=9, smirk=0, teeth=True), smug=dict(eyes=.62, brow=2, frown=-2, smile=2, smirk=5),
             happy=dict(eyes=.9, brow=4, frown=-8, smile=5, mouth=8, smirk=0, teeth=True), surprised=dict(eyes=1.25, brow=6, frown=-7, smile=-1, mouth=9, smirk=0), worried=dict(eyes=1.1, brow=0, frown=-12, smile=-3, smirk=0),
             pained=dict(eyes=.35, frown=3, brow=-1, mouth=7, smile=-4, smirk=2, teeth=True), asleep=dict(eyes=0, brow=1, frown=-6, smile=-1, smirk=0))


class ClothPen(Pen):
    """A pen that can bend what it draws (``cloth.bent``), for the skirt of the coat."""
    bend = None
    def _through(self, pts): return [self.bend(q) for q in pts] if self.bend else pts
    def shape(self, pts, fill, *shades, line=True): super().shape(self._through(pts), fill, *[(self._through(q), f) for q, f in shades], line=line)
    def mark(self, pts, colour=INK, width=None): super().mark(self._through(pts), colour, width)


@dataclass(frozen=True)
class Galwah:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    line: float = LINE
    fine: float = FINE
    duster: bool = True
    def pen(self): return ClothPen(self.line, self.fine)


mirror = lambda pts, m: [(2 * m - q[0], q[1]) + tuple(q[2:]) for q in pts]

# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# An arm: ``out`` is the side of its outer edge, ``cap`` how wide the armhole is on the outer and inner side, ``top`` its height.
# A leg: ``toe`` is how far the foot goes to the left and right on the floor, ``foot`` which picture of the shoe it has.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-80, 74), elbow=(-102, 187), wrist=(-109, 298), out=-1, cap=(19, 26), top=23), dict(shoulder=(82, 74), elbow=(98, 187), wrist=(107, 298), out=1, cap=(19, 26), top=23)), thumbs=(1, -1),
        legs=(dict(hip=(-26, 255), knee=(-56, 460), ankle=(-69, 640), toe=(-120, -44), foot='front'), dict(hip=(26, 255), knee=(41, 460), ankle=(50, 640), toe=(25, 106), foot='front')),
        waist=(2, 205), hips=(-55, 56), crotch=(2, 284), belt=(-55, 55), buckle=(6, 210.5, 14.5, 14), skull=(0, -62), rolls=(150, 210), sides=('left', 'right')),
    quarter=dict(
        arms=(dict(shoulder=(-88, 74), elbow=(-110, 188), wrist=(-99, 298), out=-1, cap=(23, 30), top=28), dict(shoulder=(41, 76), elbow=(52, 188), wrist=(80, 298), out=1, cap=(17, 26), top=20)), thumbs=(1, -1),
        legs=(dict(hip=(0, 255), knee=(-54, 460), ankle=(-77, 640), toe=(-107, -28), foot='front', heel_in=False), dict(hip=(31, 255), knee=(19, 460), ankle=(18, 640), toe=(-12, 106), foot='side')),
        waist=(4, 205), hips=(-50, 57), crotch=(24, 284), belt=(-51, 53), buckle=(28, 210.5, 14, 14), skull=(-24, -62), rolls=(165, 235), sides=('left', 'right')),
    side=dict(
        arms=(dict(shoulder=(-14, 76), elbow=(-21, 188), wrist=(3, 298), out=-1, cap=(34, 33), top=29), dict(shoulder=(-6, 76), elbow=(-13, 188), wrist=(9, 298), out=-1, cap=(32, 30), top=25)), thumbs=(0, 0),
        legs=(dict(hip=(-6, 255), knee=(-22, 460), ankle=(-28, 640), toe=(-65, 82), foot='side'), dict(hip=(-6, 255), knee=(-22, 460), ankle=(-28, 640), toe=(-65, 82), foot='side')),
        waist=(0, 205), hips=(-48, 46), crotch=None, belt=(-47, 48), buckle=None, skull=(-10, -62), rolls=(180, 330), sides=('left', 'right')),
    back=dict(
        arms=(dict(shoulder=(75, 74), elbow=(97, 188), wrist=(102, 300), out=1, cap=(19, 26), top=23), dict(shoulder=(-80, 74), elbow=(-104, 188), wrist=(-106, 300), out=-1, cap=(19, 26), top=23)), thumbs=(-1, 1),
        legs=(dict(hip=(26, 255), knee=(50, 460), ankle=(58, 640), toe=(33, 107), foot='back'), dict(hip=(-24, 255), knee=(-47, 460), ankle=(-52, 640), toe=(-102, -27), foot='back')),
        waist=(-1, 205), hips=(-55, 55), crotch=None, belt=(-55, 55), buckle=None, skull=(0, -62), rolls=(20, 340), sides=('left', 'right')))


def views(s):
    """The landmarks with the shoulders of this ``Shape``."""
    out = {}
    for name, v in VIEWS.items():
        shift = lambda J: 0 if name == 'side' else J['out'] * s.shoulders
        out[name] = dict(v, arms=tuple({k: (q[0] + shift(J), q[1]) if k in ('shoulder', 'elbow', 'wrist') else q for k, q in J.items()} for J in v['arms']))
    return out


def tailored(v, pts):
    """An outline of the coat with the ``shoulders``, ``coat_length`` and ``coat_flare`` of his ``Shape``."""
    s, m = v.s, v.waist[0]; out = []
    for x, y, *e in pts:
        o = 1 if x > m else -1; wide = 0 if v.name == 'side' else s.shoulders * max(0, min(1, (abs(x - m) - 40) / 30)) * max(0, min(1, (190 - y) / 60)); low = max(0, min(1, (y - 280) / 160))
        out.append((x + o * (wide + s.coat_flare * low * min(1, abs(x - m) / 80)), y + s.coat_length * low, *e))
    return out


def cloth(p, v, pts, fill, edges, *shades):
    """A piece of the coat: only its ``edges`` have ink, so two pieces join without a line."""
    ends = {q[i][:2] for q in edges for i in (0, -1)}; pts = [c(*q[:2]) if q[:2] in ends else q for q in pts]      # the ink stops at a corner, so the colour must also turn there
    p.shape(tailored(v, pts), fill, *[(tailored(v, q), f) for q, f in shades], line=False)
    for q in edges: p.mark(tailored(v, q), width=p.line)


def trimmed(p, v, pts, trim, width=LINE * .82):
    """A piece of the coat with a pale line inside the edge ``trim``."""
    pts, trim = tailored(v, pts), tailored(v, trim); d = smooth(pts); Pen.count += 1; k = f'gt{Pen.count}'
    p.shape(pts, 'g_coat', line=False); p.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">'); p.mark(trim, 'g_trim', width + 2 * v.s.trim); p.out.append('</g>')
    p.mark([*pts, pts[0]], width=width)


def draw_button(p, x, y, r, narrow=1.0):
    """A gold button: round, or narrow when it turns away from us."""
    p.disc(x, y, r * narrow + 2.4, r + 2.4, INK); p.disc(x, y, r * narrow, r, 'g_gold_sh'); p.disc(x - r * .08 * narrow, y - r * .16, r * .88 * narrow, r * .84, 'g_gold')

# ---- arms -------------------------------------------------------------------------------------------------------------------------
# Frame: (0, 0) is the joint and +y goes along the limb, ``n`` long.


def sleeve(v, i, n, raised=False):
    """The upper arm of the coat: (its outer edge, its inner edge, the armhole), each from its first to its last point.
    ``raised``: the shoulder is round, for an arm that is far from his side."""
    J = v.rest_arms[i]; o = J['out']; (a, b), t, w = J['cap'], J['top'], v.s.elbow; X = lambda x, y, *e: (o * x, y) + e; side = raised or v.name == 'side'
    if not v.a.duster:
        a, b = a + 4, b + 3
    outer = [X(a * .5, -t * .86), X(a * .86, -t * .62), X(a, 10), X(a * .86, 40), X(a * .8, 60), X(a * .45 + w * .45, n * .8)] if side else [X(a * .3, -t * 1.05), c(*X(a * .95, -t * .86)), X(a, 6), X(a * .82, 30), X(a * .94, 42), X(a * .72, 54), X(a * .4 + w * .5, n * .8)]
    outer += [X(w, n), X(w * .6, n + 14)]
    inner = [X(-w * .6, n + 14), X(-w, n), X(-w * .5 - b * .36, n * .74), X(-b, 48)]; hole = [X(-b, 48), X(-b * .92, 16), X(-b * .55, -t * .6), X(0, -t), X(a * .5, -t * .86)] if side else [X(-b, 48), X(-b * .84, 14), X(-b * .32, -t * .55), X(a * .3, -t * 1.05)]
    return outer, inner, hole


def forearm(v, n):
    w, f = v.s.elbow, v.s.forearm; return [(-w, 0), (-w * .62, -14), (w * .62, -14), (w, 0), (f + 1, n * .4), c(f, n - 26), c(-f, n - 26), (-f - 1, n * .4)]


def draw_sleeve(p, v, i, n, raised=False):
    J = v.rest_arms[i]; o, w = J['out'], v.s.elbow; X = lambda x, y, *e: (o * x, y) + e; outer, inner, hole = sleeve(v, i, n, raised); a = J['cap'][0]
    if not v.a.duster:
        p.shape(outer + inner + hole[1:-1], "g_shirt", line=False)
        return
    p.shape(outer + inner + hole[1:-1], 'g_coat', ([c(*X(a + 9, 14)), c(*X(-a * .4, 40)), c(*X(a + 9, 37))], 'g_coat_sh'), ([c(*X(-60, 56)), c(*X(-J['cap'][1], 54)), X(-w * (1.1 if v.name == 'side' else .62), n * .72), c(*X(w * .15, n * .97)), X(-w * .4, n * .93), c(*X(-60, n + 20))], 'g_coat_sh'), line=False)
    if not raised and v.name != 'side': p.mark(hole, width=FINE * 1.3)      # only a seam: his shoulder goes on into the coat


def draw_forearm(p, v, i, n): p.shape(forearm(v, n), "g_coat" if v.a.duster else "g_shirt", line=False)


def draw_cuff(p, v, i, n):
    """The big turned-back cuff, with two gold buttons on its outer side."""
    s, o = v.s, v.rest_arms[i]['out']
    if not v.a.duster:
        band(p, (0, n - 14), 90, s.forearm + 2, 32, "g_shirt", "g_shirt_sh", r=5)
        draw_button(p, o * 9, n - 14, 4)
        return
    h = s.cuff_height; band(p, (0, n - h / 2 + 3), 90, s.cuff, h, 'g_coat', 'g_coat_sh', r=5)
    p.mark([(-s.cuff + 5, n - h + 9), (0, n - h + 6), (s.cuff - 5, n - h + 9)], 'g_trim', FINE)
    for y in (.3, .68): draw_button(p, o * s.cuff * .56, n + 3 - h * (1 - y), s.button * .86, .86)


def draw_hand(p, v, i):
    """His bare hand at rest: half closed, with the thumb apart. From the side (``thumb`` 0) it is the back of the hand."""
    o, k = v.thumbs[i], v.s.hand; X = lambda x, y, *e: ((o or 1) * x * k, y * k) + e
    if not o:
        p.shape([c(*X(-13, -8)), X(-14, 18), X(-11, 38), X(-17, 56), X(-10, 64), X(-3, 68), X(4, 75), X(12, 77), X(21, 75), X(27, 66), X(29, 46), X(27, 30), c(*X(15, -8))], 'g_skin', ([c(*X(-20, -10)), c(*X(20, -10)), c(*X(20, 3)), c(*X(-20, 8))], 'g_skin_sh'))
        for x, y, z in ((-1, 42, 66), (9, 42, 73), (19, 40, 73)): p.mark([X(x, y), X(x - 1, y + 12), X(x - 6, z)], width=FINE * 1.2)
        return
    back = v.name == 'back'
    p.shape([c(*X(-13, -8)), X(-15, 18), X(-17, 40), X(-9, 58), X(4, 68), X(15, 74), X(20, 70), X(14, 60), X(8, 50), c(*X(7, 25)), X(12, 44), X(17, 51), X(23, 49), X(25, 38), X(22, 18), c(*X(13, -8))], 'g_skin',
            ([c(*X(-30, 38)), X(-9, 50), c(*X(18, 64)), c(*X(18, 90)), c(*X(-30, 90))], 'g_skin_sh') if not back else ([c(*X(40, -10)), c(*X(4, -10)), X(2, 14), X(-5, 34), X(-2, 52), c(*X(12, 66)), c(*X(40, 60))], 'g_skin_sh'))
    p.mark([X(-11, 42), X(-4, 54), X(10, 66)], width=FINE)
    if v.name == 'quarter' and i == 0: p.mark([X(-2, 38), X(3, 52), X(13, 63)], width=FINE)

# ---- legs -------------------------------------------------------------------------------------------------------------------------
# Frame of the thigh and the shin: x goes along the limb, and +y is the left of the screen when he stands.


def thigh(v, n):
    k = 1.24 if v.name == 'side' else 1; h, w = v.s.thigh * k, v.s.knee * k; return segment(n, ((0, h, h), (.5, h, h), (1, w, w)), 14, 14)


def shin(v, n, bend=0):
    """The lower trouser leg: straight, then it breaks over the shoe. Its end turns with the ankle, by ``bend`` degrees."""
    g = math.radians(max(-34, min(34, bend * .8))); E = lambda x, y, *e: (n + (x - n) * math.cos(g) - y * math.sin(g), (x - n) * math.sin(g) + y * math.cos(g), *e)
    k = 1.24 if v.name == 'side' else 1; s = v.s; w = s.knee * k; edge = [(0, w), (n * .3, w), (n * .74, s.calf * (k * .5 + .75) if k > 1 else s.calf), (n * .85, s.flare * k), (n * .94, s.flare * k - 5)]; h = s.hem * k
    return [(x, y) + tuple(e) for x, y, *e in edge] + [E(n + 14, h, 1), E(n + 9, 0), E(n + 14, -h, 1)] + [(x, -y) + tuple(e) for x, y, *e in edge[::-1]] + [(-12, -w * .62), (-12, w * .62)]


def draw_thigh(p, v, i, n):
    p.shape(thigh(v, n), 'g_cloth', line=False); p.mark([(n * .45, 0), (n, 0)], 'g_cloth_sh', FINE * .7)


def draw_shin(p, v, i, n, bend=0):
    """The shin with its folds: one at the knee, one above the break, one in the break."""
    o = -1 if (i == 0) == (v.name == 'back') else 1; q = lambda *pts: ([(n * u, o * t) + tuple(e) for u, t, *e in pts], 'g_cloth_sh')
    p.shape(shin(v, n, bend), 'g_cloth', q((-.05, -14, 1), (.08, -4), (.26, 22, 1), (.1, 10)), q((.52, 6, 1), (.68, 12), (.86, 40, 1), (.66, 30)), q((.84, -40, 1), (.80, -8), (.95, 24, 1), (.89, 0), (.97, -40, 1)), line=False)
    p.mark([(0, 0), (n * .6, 0), (n * .84, -1), (n * 1.04, 1)], 'g_cloth_sh', FINE * .7)


def draw_shoe(p, v, i, pitch=0):
    """A brown leather shoe with a heel, as he stands."""
    s, J = v.s, v.rest_legs[i]; x, y = J['ankle']; x0, x1 = J['toe']; f = s.floor; top = f - s.sole; w = s.calf; kind = J['foot']
    if kind == 'side':
        p.shape([c(x - w - 5, y - 4), (x - w - 9, y + 22), c(x0 + 3, top), c(x1 - 2, top), (x1 - 5, top - 13), (x1 - 24, top - 21), (x + w + 22, top - 25), c(x + w + 6, y - 2)], 'g_shoe', (S((x0 - 5, top - 9), (x0 + 60, top - 5), (x1 + 5, top - 3), (x1 + 5, top + 5), (x0 - 5, top + 5)), 'g_shoe_sh'))
        p.shape([c(x1 - 46, top - 13), (x1 - 34, top - 17), c(x1 - 16, top - 12), (x1 - 32, top - 9)], 'g_shoe_lt', line=False); p.mark([(x + w + 8, top - 14), (x + w + 16, top - 20), (x + w + 27, top - 23)], width=FINE)
        p.shape([c(x0, top - 1), c(x1, top - 1), (x1 + 1, f - 5), c(x1 - 4, f), (x0 + 66, f), c(x0 + 52, f - 6), c(x0 + 44, f - 6), c(x0 + 43, f), c(x0 + 1, f)], 'g_shoe', (S((x0 - 5, top + 8), (x1 + 5, top + 8), (x1 + 5, f + 5), (x0 - 5, f + 5)), 'g_shoe_sh')); return
    o = -1 if x - x0 > x1 - x else 1; far, near = (x0, x1) if o < 0 else (x1, x0)
    p.shape([c(x + o * w, y - 4), (x + o * (w + 5), y + 12), (far - o * 11, top - 20), (far - o * 3, top - 8), c(far - o * 3, top + 1), c(near + o * 2, top + 1), (near + o * 1, top - 20), c(x - o * w, y - 4)], 'g_shoe', (S((x0 - 5, top - 7), (x1 + 5, top - 7), (x1 + 5, top + 5), (x0 - 5, top + 5)), 'g_shoe_sh'))
    if kind == 'front':
        m = lerp((far, 0), (near, 0), .42)[0]; p.shape([c(m - 17, top - 15), (m, top - 19), c(m + 15, top - 15), (m, top - 11)], 'g_shoe_lt', line=False); p.mark([(m - 14, top - 23), (m + 2, top - 26), (m + 20, top - 20)], width=FINE)
        p.shape([c(far, top), c(near, top), (near, f - 5), c(near + o * 2, f - 2), c(near + o * 14, f - 2), c(near + o * 17, f), c(far - o * 2, f), (far + o * 1, f - 5)], 'g_shoe', (S((x0 - 5, top + 8), (x1 + 5, top + 8), (x1 + 5, f + 5), (x0 - 5, f + 5)), 'g_shoe_sh'))
    else:
        p.mark([(x, y + 6), (x + o * 1, top)], 'g_shoe_sh', FINE); p.shape([c(far, top), c(near, top), c(near, f), c(near + o * 52, f), c(near + o * 53, f - 5), c(far - o * 3, f - 5), (far, f - 8)], 'g_shoe', (S((near - 5, top - 5), (near + o * 50, top - 5), (near + o * 50, f + 5), (near - 5, f + 5)), 'g_shoe_sh'))


def draw_hips(p, v, ink=False):
    """The top of the trousers. ``ink``: with its outline, before the legs; then again without it, over them."""
    x0, x1 = v.hips; m = v.crotch[0] if v.crotch else (x0 + x1) / 2; p.shape([c(x0 + 8, 208), (x0, 245), (x0 + 6, 272), (m, 288), (x1 - 6, 272), (x1, 245), c(x1 - 8, 208)], 'g_cloth', line=ink)
    if ink or not v.crotch: return
    x, y = v.crotch
    p.mark([c(x, 222), c(x + 1, y + 2)], width=FINE); p.mark([(x + 12, 224), (x + 13, 250), (x + 2, y - 12)], width=FINE * .8)

# ---- shirt and belt ---------------------------------------------------------------------------------------------------------------

NECK = dict(front=S((-20, -24), (-22, 18), (1, 68), (23, 18), (21, -24)), quarter=S((-34, -34), (-39, 10), (-10, 32), (17, 68), (15, 30), (12, 12), (16, -14)), side=S((-8, -34), (-26, 4), (-22, 22), (24, 24), (20, 9), (25, -8), (22, -20)), back=S((-22, -34), (-24, 18), (22, 18), (22, -34)))
NECK_SHADE = dict(front=[c(-30, -20), c(-22, 0), (2, 14), c(24, 0), c(30, -20)], quarter=[c(-26, -26), (-8, 2), c(9, 18), c(30, 0), c(10, -30)], side=[c(4, -30), (10, -8), c(20, 12), c(40, 0), c(30, -30)], back=S((-40, -40), (40, -40), (40, 30), (-40, 30)))
# The top edge follows the neck. The two collar points cover its ends.
SHIRT = dict(
    front=[c(-26, 12), c(-10, 34), c(1, 68), c(12, 34), c(28, 12),
           (87, 51), (76, 112), (59, 170), c(54, 207), c(-54, 207), (-59, 170), (-76, 112), (-86, 51)],
    quarter=[c(-41, 7), c(-6, 32), c(17, 68), c(19, 37), c(23, 21), (57, 67), (58, 119),
             c(52, 207), c(-50, 207), (-59, 150), (-93, 56)],
    side=[c(15, 15), c(38, 37), (55, 95), c(47, 207), c(-46, 207), (-57, 91), (-47, 38), c(-27, 7)],
    back=[c(-25, 9), c(-35, 29), (-84, 54), (-72, 122), c(-54, 207), c(54, 207),
          (72, 122), (82, 54), c(34, 29), c(24, 9)])

SHIRT_COLLAR = dict(
    front=(S((-25, 5), (-14, 19), (1, 68), (-17, 45), (-31, 57), (-38, 23)),
           S((27, 5), (16, 19), (1, 68), (19, 45), (33, 57), (40, 23))),
    quarter=(S((-40, 0), (-13, 15), (17, 68), (-6, 46), (-21, 56), (-45, 22)),
             S((11, 9), (27, 14), (37, 45), (24, 37), (17, 68), (12, 33))),
    side=(S((-27, 1), (19, 9), (41, 35), (35, 50), (16, 33), (-34, 24)),))
PLACKET = dict(front=([(1, 68), (-1, 120), (0, 172), (5, 184), (1, 200)], ((7, 90), (7, 130), (8, 172))), quarter=([(17, 68), (22, 120), (25, 170), (31, 184), (27, 200)], ((26, 90), (29, 130), (32, 170))))


def outlined(p, pts, fill, *shades, width=SMALL):
    p.shape(pts, fill, *shades, line=False); p.mark([*pts, pts[0]], width=width)


def draw_neck(p, v): outlined(p, NECK[v.name], 'g_skin', (NECK_SHADE[v.name], 'g_skin_sh'))


def draw_shirt(p, v):
    outline = SHIRT[v.name]
    if v.a.duster:
        # The coat holds the loose shirt against the body.
        outline = [(x * .84, max(y, 34) if abs(x) > 24 else y, *edge)
                   for x, y, *edge in outline]
    p.shape(outline, 'g_shirt', (S((-60, 188), (60, 186), (60, 210), (-60, 210)), 'g_shirt_sh'), line=not v.a.duster)
    if v.name == "back":
        p.mark([(-35, 29), (0, 26), (34, 29)], width=SMALL)
    if v.name in PLACKET:
        line, buttons = PLACKET[v.name]; p.mark(line, width=FINE)
        for x, y in buttons: p.disc(x, y, 2.8, 4.4, 'g_gold_sh'); p.disc(x - .4, y - .8, 1.9, 3, 'g_gold')
    for q in reversed(SHIRT_COLLAR.get(v.name, ())):
        outlined(p, q, "g_shirt")


def draw_belt(p, v):
    x0, x1 = v.belt; p.shape(S((x0, 199), (x1, 199), (x1, 222), (x0, 222)), 'g_belt', (S((x0, 213), (x1, 213), (x1, 230), (x0, 230)), 'g_belt_sh'))


def draw_buckle(p, v):
    if not v.buckle: return
    x, y, w, h = v.buckle; box = lambda i: S((x - w + i, y - h + i), (x + w - i, y - h + i), (x + w - i, y + h - i), (x - w + i, y + h - i)); outlined(p, rounded([q[:2] for q in box(0)], 2), 'g_buckle')
    outlined(p, box(6.5), 'g_belt', width=FINE); p.mark([(x - w + 6, y), (x - w + 10, y)], 'g_buckle', FINE)

# ---- coat -------------------------------------------------------------------------------------------------------------------------
# From the back: the lining (``draw_coat_back``), the two skirts below the waist, the two halves of the chest, the lapels, the collar.

COAT_BACK = dict(front=[c(-44, 214), c(46, 214), c(82, 320), c(108, 434), (60, 440), c(0, 440), (-60, 440), c(-116, 434), c(-86, 320)], quarter=[c(-44, 214), c(52, 214), c(70, 320), c(88, 438), (70, 448), c(52, 452), (0, 446), (-60, 446), c(-80, 452), c(-121, 431), c(-88, 320)],
                 side=[c(-40, 208), c(44, 208), (48, 320), c(52, 436), (0, 444), c(-82, 434), (-62, 320)], back=S((-50, 290), (50, 290), (56, 438), (-56, 438)))
#: Each half of the skirt: (its outer edge from the waist to the hem, its front or slit edge from the hem to the waist).
SKIRT = dict(
    front=(([(-57, 196), (-68, 238), (-92, 325), c(-118, 434), (-96, 446)], [c(-69, 452), (-54, 370), (-37, 290), (-25, 210), (-22, 194)]), ([(59, 196), (70, 238), (90, 325), c(111, 434), (92, 446)], [c(66, 451), (54, 370), (42, 290), (33, 210), (31, 194)])),
    quarter=(([(-54, 196), (-66, 238), (-94, 325), c(-122, 430), (-86, 440)], [c(-38, 446), (-26, 370), (-12, 290), (0, 215), (4, 194)]), ([(56, 196), (64, 238), (76, 325), c(90, 437), (82, 441)], [c(71, 443), (62, 360), (54, 280), (48, 215), (45, 194)])),
    side=(([(-47, 192), (-47, 238), (-68, 330), c(-86, 435), (-55, 446), (-15, 450), (25, 446)], [c(56, 438), (52, 330), (47, 240), (48, 194)]), None),
    back=(([(53, 196), (64, 240), (82, 325), c(100, 440), (60, 454)], [c(10, 464), (6, 400), c(1, 290)]), ([(-56, 196), (-67, 240), (-85, 325), c(-102, 440), (-62, 454)], [c(-10, 464), (-6, 400), c(-1, 290)])))
SKIRT_FOLD = dict(front=(None, None), quarter=([c(-70, 190), (-80, 250), (-88, 370), c(-97, 460), c(-77, 460), (-62, 350), (-43, 250), c(-38, 190)], None), side=([c(-41, 296), (-56, 370), c(-69, 460), c(-53, 460), (-52, 380)], None),
                  back=([c(61, 328), (72, 390), c(81, 470), c(65, 470), (63, 390)], [c(-62, 328), (-73, 390), c(-82, 470), c(-66, 470), (-64, 390)]))
#: Each half of the chest: (its front edge from the waist up, the shoulder, its outer edge down to the waist).
CHEST = dict(
    front=(([c(-27, 224), (-21, 180), (-17, 116), (-20, 82), c(-28, 44)], [c(-28, 30), c(-46, 32), c(-91, 51)], [(-88, 80), (-72, 112), (-64, 145), (-55, 184), (-57, 200), c(-62, 222)]),
           ([c(34, 224), (28, 180), (25, 116), (26, 82), c(32, 44)], [c(32, 30), c(48, 32), c(93, 51)], [(90, 80), (74, 112), (64, 145), (56, 184), (58, 200), c(63, 222)])),
    quarter=(([c(-1, 224), (4, 175), (9, 130), (6, 98), (-6, 64), c(-20, 37)], [(-38, 32), c(-60, 31), c(-101, 46)], [(-92, 90), (-68, 130), (-52, 178), (-54, 196), c(-62, 222)]),
             ([c(50, 224), (44, 180), (40, 122), (35, 76), c(22, 42)], [c(33, 41), (48, 49), (58, 57), (61, 72)], [(60, 96), (56, 130), (55, 180), (57, 200), c(61, 222)])),
    side=(([c(47, 224), (47, 202), (51, 185), (48, 165), (50, 132), (53, 102), (46, 76), (34, 55), c(17, 37)], [(-10, 30), c(-42, 30)], [(-58, 56), (-64, 85), (-58, 116), (-48, 152), (-49, 186), c(-45, 222)]), None),
    back=(([c(-1, 224), c(-1, 30)], [c(38, 31), c(88, 51)], [(86, 78), (69, 112), (59, 148), (51, 182), (53, 204), c(59, 224)]), ([c(1, 224), c(1, 30)], [c(-43, 31), c(-93, 51)], [(-90, 78), (-72, 112), (-62, 148), (-54, 182), (-56, 204), c(-62, 224)])))
CHEST_SHADE = dict(front=(None, None), quarter=([c(-49, 96), (-44, 150), (-38, 190), c(-44, 226), c(-90, 226), c(-90, 120), c(-64, 118)], None), side=(None, None),
                   back=([c(-2, 158), c(66, 104), c(80, 224), c(-2, 224)], [c(2, 158), c(-69, 104), c(-80, 224), c(2, 224)]))
#: The lapel: (outline, the edge with the pale line).
LAPEL = dict(front=([c(-28, 44), c(-68, 63), c(-16, 116), (-19, 82)], [c(-28, 44), c(-68, 63), c(-16, 116)]), quarter=([c(-20, 38), c(-59, 57), c(8, 111), (4, 88), (-8, 60)], [c(-20, 38), c(-59, 57), c(8, 111)]),
             far=([c(24, 43), c(53, 67), c(41, 114), (38, 86), (32, 62)], [c(24, 43), c(53, 67), c(41, 114)]), side=([c(4, 40), (20, 60), (38, 84), c(50, 105), (47, 78), (34, 55), c(17, 37)], [c(4, 40), (20, 60), (38, 84), c(50, 105)]))
#: The standing collar: (outline, the edge with the pale line).
COLLAR = dict(front=([c(-26, 2), c(-51, 14), c(-45, 32), c(-25, 50)], [c(-26, 2), c(-51, 14), c(-45, 32)]), quarter=([c(-69, 9), (-46, 5), c(-19, 9), c(-20, 37), (-38, 33), c(-61, 31)], [c(-69, 9), (-46, 5), c(-19, 9)]),
              far=([c(24, 12), c(44, 20), c(35, 43), c(20, 45)], None), side=([c(-48, 4), (-20, 2), (2, 6), c(21, 11), c(16, 38), (-12, 30), c(-43, 30)], [c(-48, 4), (-20, 2), (2, 6), c(21, 11)]),
              back=([c(-50, 11), (-26, 4), (-2, 1), (22, 4), c(45, 11), c(38, 32), (-2, 28), c(-44, 32)], [c(-50, 11), (-26, 4), (-2, 1), (22, 4), c(45, 11)]))
#: The two columns of buttons: (x, y, how narrow), near and far.
BUTTONS = dict(front=(((-34, 114, 1), (-34, 142, 1), (-35, 172, 1)), ((40, 114, 1), (40, 142, 1), (42, 172, 1))), quarter=(((-7, 114, 1), (-7, 142, 1), (-9, 172, 1)), ((48, 114, .62), (48, 142, .62), (51, 172, .62))), side=(((42, 114, .75), (40, 142, .75), (39, 172, .75)), ()), back=((), ()))


#: The inside of the collar, behind his neck.
COLLAR_INSIDE = dict(front=[c(-30, 1), (1, -7), c(32, 1), c(32, 54), c(-30, 54)], quarter=[c(-58, 7), (-14, -1), c(32, 14), c(24, 46), c(-46, 34)], side=[c(-44, 6), (-10, 1), c(24, 12), c(20, 40), c(-40, 32)])


def draw_collar_inside(p, v):
    if v.name in COLLAR_INSIDE: p.shape(COLLAR_INSIDE[v.name], 'g_lining', line=False)


def span(v, i):
    """From the left to the right edge of one half of the skirt at the hem, where the cloth is bent."""
    xs = [q[0] for side in SKIRT[v.name][i] for q in side]; return min(xs), max(xs)


def draw_coat_back(p, v): p.shape(tailored(v, COAT_BACK[v.name]), 'g_lining')


def draw_coat_skirt(p, v, i):
    """One half of the long skirt. It swings about the waist and has no line at the top."""
    if not SKIRT[v.name][i]: return
    outer, front = SKIRT[v.name][i]; fold = SKIRT_FOLD[v.name][i]; top = [(0, 194)] if v.name == 'back' else []
    cloth(p, v, outer + front + [c(*q) for q in top], 'g_coat', [outer + front], *([(fold, 'g_coat_sh')] if fold else ()))
    if v.name == 'back': o = 1 if i == 0 else -1; p.mark([(0, 205), (0, 292)], width=FINE * 1.3); p.shape([c(o * 31, 212), c(o * 36, 212), c(o * 49, 296)], 'g_coat_sh', line=False)
    if v.name == 'side': p.shape([c(22, 378), c(13, 446), c(26, 445)], 'g_coat_sh', line=False)


def draw_coat_chest(p, v, i):
    """The coat above the waist: the half on side ``i``."""
    if not CHEST[v.name][i]: return
    front, shoulder, outer = CHEST[v.name][i]; shade = CHEST_SHADE[v.name][i]; back = v.name == 'back'
    cloth(p, v, front + shoulder + outer, 'g_coat', [shoulder + outer] if back else [front + shoulder + outer], *([(shade, 'g_coat_sh')] if shade else ()))
    if back: p.mark([(0, 48), (0, 200)], width=FINE * 1.2)


def draw_lapel(p, v, i):
    if v.name == 'back' or v.name == 'side' and i: return
    if v.name == 'front': q = LAPEL['front'] if i == 0 else [mirror(q, 2.5) for q in LAPEL['front']]
    else: q = LAPEL['far' if i else v.name]
    trimmed(p, v, *q)


def draw_collar(p, v, i):
    if i and v.name in ('side', 'back'): return
    if i and v.name == 'quarter': outlined(p, COLLAR['far'][0], 'g_coat', width=LINE * .82); return
    q = [mirror(q, 1) for q in COLLAR['front']] if i else COLLAR[v.name]; trimmed(p, v, *q)


def draw_buttons(p, v, i):
    for x, y, k in BUTTONS[v.name][i]: draw_button(p, x, y, v.s.button, k)


def draw_half_belt(p, v):
    """Behind: the strap at his waist, with two gold buttons."""
    if v.name != 'back': return
    box = rounded([(-42, 181), (40, 181), (45, 197), (40, 212), (-42, 212), (-47, 197)], 3); trimmed(p, v, box, [*box, box[0]])
    for x in (-29, 27): draw_button(p, x, 196, v.s.button)

# ---- face -------------------------------------------------------------------------------------------------------------------------

#: His face: along its contour, which has a line, then back along the hair, which has none.
FACE = dict(front=([c(41.5, -62), (40.5, -40), (35.2, -21), (24.5, -7), (12.5, 1.5), (1, 4), (-12.5, 1.5), (-24, -6.5), (-35.5, -20), (-41.5, -38), c(-43.5, -62)], [c(-41, -78), c(-36, -98), c(36, -98), c(41, -76)]),
            quarter=([c(47, -100), (50.8, -85), (51.8, -70), (50, -57), (49.4, -44), (48.3, -33), (45.7, -24), (40.4, -12), c(35, 1.5), (25, 3), (15, 2), (-4.5, -5), (-17, -11.5), (-24, -17.5), (-28, -24), c(-32.5, -36)], [c(-34, -60), c(-30, -92), c(-16, -104), c(40, -104)]),
            side=([c(41, -100), (53, -86), (58.5, -72), c(57, -60), (58.5, -52), (66, -44), (69.5, -39), (67.5, -35), c(62, -32), (62.5, -26), c(60, -21), (58.5, -9), (56.2, -1), c(52, 3.2), (42, 3), (30, 1), (17.5, -5), (5.2, -11.5), (0.5, -18), c(-2.5, -29)], [c(-5, -55), c(5, -74), c(24, -100)]))
EAR = dict(front=([(-41, -50), (-50, -53), (-56, -44), (-52, -33), c(-40, -27)], [(42, -50), (50, -53), (54, -44), (50, -33), c(40, -27)],), quarter=([(-32, -50), (-41, -57), (-52, -54), (-56, -44), (-50, -33), (-40, -28), c(-29, -32), c(-32, -44)],), side=([(-7, -50), (-13, -56), (-21, -52), (-23, -42), (-17, -31), (-7, -27), c(-1, -30), c(-4, -44)],))
EAR_FOLD = dict(front=([(-53, -46), (-48, -43), (-44, -34)], [(51, -46), (47, -43), (43, -34)],), quarter=([(-50, -47), (-43, -51), (-38, -45), (-40, -39), (-35, -35)],), side=([(-18, -46), (-13, -50), (-7, -45), (-10, -39), (-5, -35)],))
#: Eyes: (centre, half width, half height, side of the outer corner, where the iris is, half width of the iris). Brows: (outer end, peak, inner end, thickness). Mouth: its two ends, and which end smirks. Nose: its line and its shade.
FEATURES = dict(
    front=dict(eyes=((-22, -54.5, 12.6, 8.6, -1, 3, 6.2), (23, -54.5, 12.6, 8.6, 1, -3, 6.2)), brows=(((-42, -69), (-32, -78), (-7, -64), 9), ((42, -69), (31, -78.5), (9, -65.5), 9)), nose=([c(-5, -38), (-2, -35), (3, -34), (7, -37), c(4, -43)], [c(-5, -37), (-4, -32.5), (1, -30.5), (5, -32), c(7, -37), (3, -34.5), (-1, -34)]), mouth=((-17, -25), (18, -25), 1), lip=((-5, -15), (6, -15))),
    quarter=dict(eyes=((0, -56, 13, 8.8, -1, 3.4, 6.4), (40, -57.5, 7.6, 9, 1, -2.2, 4.7)), brows=(((-27, -69), (-15, -80.5), (17, -67), 9.5), ((52, -77), (45, -84.5), (31.5, -72), 8.5)), nose=([c(30, -53), (31, -47), (36.5, -41.5), (35, -35), c(29, -32.5)], [c(23, -34), (28, -36.5), c(35, -37), (32, -32), c(27, -31.5)]), mouth=((4, -27), (35, -25), 0), lip=((20, -16.5), (27, -16.5))),
    side=dict(eyes=((39, -56.5, 9.6, 8.8, -1, 4.8, 4.3),), brows=(((21, -73), (33, -83.5), (53.5, -72), 9.5),), nose=(None, [c(57, -35), (61, -37), c(69, -36.5), c(64, -30.5), c(60, -32)]), mouth=((38, -27), (60, -21.5), 0), lip=None))


def draw_eye(p, eye, face):
    """An eye under one thick lid. The lid lies on the edge of the white, so no skin shows between them."""
    x, y, w, h, o, ix, r = eye; X = lambda u, t: (x + o * u * w, y + t * h)
    if face.eyes < .15: p.mark([X(-.95, .35), X(0, .85), X(1.1, .1)], INK, FINE * 1.3); return
    T = lambda t: .9 + (t - .9) * face.eyes; upper = [X(-1, T(.35)), X(-.6, T(-.6)), X(.1, T(-.95)), X(.75, T(-.55)), X(1.05, T(.05))]; q = [c(*upper[0]), *upper[1:4], c(*upper[4]), X(.6, .75), X(0, .98), X(-.6, .85)]
    p.shape(q, 'g_white', line=False); Pen.count += 1; k = f'ge{Pen.count}'; p.out.append(f'<clipPath id="{k}"><path d="{smooth(q)}"/></clipPath><g clip-path="url(#{k})">')
    p.disc(x + ix + face.look, y + .4, r, h * .92, 'g_iris'); p.disc(x + ix + face.look, y + .4, r * .5, h * .46, 'g_pupil'); p.disc(x + ix + face.look + r * .32, y - h * .36, r * .26, h * .19, 'g_white'); p.out.append('</g>')
    a = [X(-1.1, T(.55)), X(-.72, T(-.8)), X(.05, T(-1.4)), X(.85, T(-1.05)), X(1.35, T(-.15))]; p.shape([c(*a[0]), *a[1:4], c(*a[4]), c(*X(1.02, T(.12))), X(.7, T(-.4)), X(.08, T(-.76)), X(-.55, T(-.42))], INK, line=False)


def draw_brow(p, brow, face):
    """A heavy brow: thin at the outer end, a peak, and a square inner end."""
    a, b, d, h = brow; lift = lambda q, k: (q[0], q[1] - face.brow + face.frown * k); a, b, d = lift(a, -.15), lift(b, .1), lift(d, 1); o = 1 if d[0] > a[0] else -1
    p.shape([c(*a), c(b[0], b[1]), c(d[0] + o, d[1] - h * .5), c(d[0] - o * .5, d[1] + h * .5), (b[0] + o * 2, b[1] + h * .95)], INK, line=False)


def draw_mouth(p, mouth, face):
    a, b, up = mouth; s = face.smile; lift = [face.smirk if up == j else 0 for j in (0, 1)]; a, b = (a[0], a[1] - s * .6 - lift[0]), (b[0], b[1] - s * .6 - lift[1]); m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 3.8 + s * .9 + sum(lift) * .15)
    if face.mouth > 1:
        k = .06; a, b = lerp(a, b, k), lerp(b, a, k); low = m[1] + face.mouth; q = [c(*a), m, c(*b), (b[0] * .75 + m[0] * .25, low - face.mouth * .25), (m[0], low), (a[0] * .75 + m[0] * .25, low - face.mouth * .25)]
        p.shape(q, 'g_mouth', *([([(a[0] - 3, a[1] - 6), (m[0], m[1] - 6), (b[0] + 3, b[1] - 6), (b[0] + 3, b[1] + 3), (m[0], m[1] + 3), (a[0] - 3, a[1] + 3)], 'g_teeth')] if face.teeth else ()), line=False); p.mark([*q, q[0]], 'g_lip', FINE * .8); return
    p.mark([a, m, b], 'g_lip', FINE * .9)


def draw_ears(p, v):
    for q, f in zip(EAR.get(v.name, ()), EAR_FOLD.get(v.name, ())): p.shape(q, 'g_skin', line=False); p.mark([*q, q[0]], width=HEAD); p.mark(f, 'g_skin_sh', FINE * 1.2)


def draw_face(p, v):
    """His face. What is on it is cut to its outline, so no eye or brow can leave it."""
    if v.name == 'back': return
    contour, hair = FACE[v.name]; pts, g, f = contour + hair, FEATURES[v.name], v.a.face; p.shape(pts, 'g_skin', line=False); Pen.count += 1; k = f'gf{Pen.count}'; p.out.append(f'<clipPath id="{k}"><path d="{smooth(pts)}"/></clipPath><g clip-path="url(#{k})">')
    line, shade = g['nose']; p.shape(shade, 'g_skin_sh', line=False)
    if line: p.mark(line, 'g_lip', FINE if v.name == 'front' else FINE * .8)
    if g['lip'] and f.mouth < 5: p.mark(g['lip'], 'g_skin_sh', FINE * .8)
    for e in g['eyes']: draw_eye(p, e, f)
    for b in g['brows']: draw_brow(p, b, f)
    draw_mouth(p, g['mouth'], f); p.out.append('</g>'); p.mark(contour, width=HEAD * .94)


def draw_head(p, v):
    """His face, his ears and the locks that lie in front."""
    if v.name == 'front': draw_ears(p, v); draw_face(p, v)
    else: draw_face(p, v)
    if v.name in ('quarter', 'side'): draw_ears(p, v)
    hair.draw_front(p, v, HEAD, FINE)
