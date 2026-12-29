"""Fia in four views and three forms: a wild ponytail, a red headband, a long tan coat, gloves and fold-over boots.

Units: pixels of her turnaround. Her chin is (0, 0), +y is down, the floor is ``Shape.floor``, and she faces +x in the three-quarter and side
views. Index 0 is her right side, which is near us; 1 is far.
``Shape`` holds what you change to change her, ``Face`` is what her face says, ``VIEWS`` says where her landmarks are, and each
``draw_*`` makes one thing. ``FORMS`` turns her into mid or void: a palette, and which small extra pieces she has.
What flies off her (``draw_diamonds``, ``draw_bits``) is separate from her body.
"""
import functools
import math
from dataclasses import dataclass, field

from .._cast.palette import register
from .._alice_v3 import hands
from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, Pen, c, smooth
from .._bob_v2.drawing import band, fold, lerp, segment, way

# Her colours are in the palette that the pen reads, with ``f_`` before the name.
register(f_ink=INK, f_hair_ink=INK, f_seam='#5e351f', f_coat='#dc9959', f_coat_sh=None, f_lining='#76462d', f_shirt='#f6d3a9', f_shirt_sh=None, f_shirt_line='#a57c5a',
         f_skin='#f1a468', f_skin_sh=None, f_hair='#683d2a', f_hair_sh=None, f_band='#be4943', f_band_sh=None, f_cloth='#463f3f', f_cloth_sh=None,
         f_boot='#754a37', f_boot_sh=None, f_boot_line='#3d241d', f_cuff='#82523c', f_cuff_sh=None, f_sole='#633f30', f_glove='#6c4430', f_glove_sh=None,
         f_belt='#653f2f', f_belt_sh=None, f_gold='#e4a858', f_gold_sh=None, f_iris='#653a28', f_pupil='#241510', f_white='#fdf6ec', f_lash=INK, f_brow='#1f1316', f_lip='#9a5038', f_mouth='#74281f',
         f_streak='#f3f3f5', f_streak_sh=None, f_arm='#0b0b10', f_glow='#ffffff')
for k in [k for k in C if k.startswith('f_') and k.endswith('_sh')]: SHADE[k] = 1.0
LINE, HEAD, FINE, GLOW = 6.2, 4.6, 3.0, 3.4         # her outline, the lines of her head, the marks, the white line of the black forms
S = lambda *q: [c(*p) for p in q]                    # straight lines through points


@dataclass(frozen=True)
class Shape:
    rolled: float = .74                                                                   # the sleeve is rolled up to here on the upper arm: the elbow is bare
    sleeve: float = 1.08; cuff: float = 1.06                                              # scale of the sleeve and of the rolled cuff
    forearm: float = 20.5; wrist: float = 13;  hand: float = 1.0;  fist: float = 1.3
    hip: float = 30;      knee: float = 28.5;  puff: float = 42;  hem: float = 31           # trousers: they puff out under the knee
    shaft: float = 22;    boot_cuff: float = 33; boot_cuff_side: float = 37
    floor: float = 646;   sole: float = 18


@dataclass(frozen=True)
class Face:
    """What her face says. 0 is at rest (a stern look); + is up, wide or happy."""
    eyes: float = 1.0
    look: float = 0
    brow: float = 0
    frown: float = 0
    mouth: float = 0
    smile: float = 0


FACES = dict(calm={}, smug=dict(eyes=.7, brow=2, frown=1, smile=4), happy=dict(eyes=.95, brow=5, frown=-8, smile=5, mouth=4), determined=dict(eyes=.85, frown=2, brow=-1, smile=-2), angry=dict(eyes=.9, frown=4, brow=-2, smile=-4, mouth=3),
             surprised=dict(eyes=1.4, brow=9, frown=-8, mouth=6), pained=dict(eyes=.35, frown=-10, brow=1, mouth=4, smile=-5), worried=dict(eyes=1.15, frown=-15, brow=3, smile=-4),
             thinking=dict(eyes=.95, look=3, brow=4, frown=-6, smile=-1), asleep=dict(eyes=0, brow=2, frown=-9))


@dataclass(frozen=True)
class Form:
    """One of her forms. ``ink`` False: her lines are white on black. ``pupils`` False: her eyes glow."""
    palette: dict = field(default_factory=dict)
    ink: bool = True
    pupils: bool = True
    streak: bool = False       # a white lock in the fringe
    black_arm: bool = False    # her right hand and forearm have turned
    broken: bool = False       # cracks, and square bites out of her left side


_VOID, _GLOW = '#08080b', '#ffffff'
_PALE = ('f_hair', 'f_streak', 'f_streak_sh', 'f_white')
_LINES = ('f_ink', 'f_seam', 'f_boot_line', 'f_shirt_line')
FORMS = dict(base=Form(), mid=Form(streak=True, black_arm=True), powered=Form(pupils=False, streak=True, black_arm=True, palette=dict(f_white=_GLOW)),
             void=Form(ink=False, pupils=False, broken=True, palette={**{k: _VOID for k in C if k.startswith('f_')}, **{k: _GLOW for k in _PALE + _LINES}, 'f_hair_sh': '#d9d9e2', 'f_glow': _GLOW}))


@dataclass(frozen=True)
class Fia:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    form: str = 'base'
    coat: bool = True
    line: float = LINE
    head_size: float = 1.13        # how much larger than on the sheet the head is, so that the cast agrees
    fine: float = FINE

    def pen(self): return FormPen(self)


class FormPen(Pen):
    """The pen with the colours of one form. What is black in that form gets a white line inside a black edge."""
    def __init__(self, a): super().__init__(a.line, a.fine); self.form = FORMS[a.form]; self.join = 'round'; self.bend = None
    def through(self, pts): return [self.bend(q) for q in pts] if self.bend else pts
    def tone(self, k): return self.form.palette.get(k, C.get(k, k))
    def edge(self, pts, fill='f_coat', closed=True, under=False):
        """The outline of a thing that has the colour ``fill``. ``under``: it is twice as wide, for a fill that then goes over it."""
        d = smooth(pts, closed); dark = self.tone(fill) in (_VOID, C['f_arm']); rim = lambda k, w: self.out.append(f'<path d="{d}" fill="none" stroke="{k}" stroke-width="{w * (1 + under)}" stroke-linejoin="{self.join}" stroke-miterlimit="7"/>')
        rim(self.tone('f_hair_ink'), self.line + (GLOW if dark and not under else 0))
        if dark: rim(_GLOW, GLOW if self.form.broken else GLOW * .7)
    def shape(self, pts, fill, *shades, line=True):
        pts = self.through(pts); shades = [(self.through(q), f) for q, f in shades]; d = smooth(pts); Pen.count += 1; k = f'k{Pen.count}'; self.out.append(f'<path d="{d}" fill="{self.tone(fill)}"/>')
        if shades: self.out.append(f'<clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">' + ''.join(f'<path d="{smooth(q)}" fill="{self.tone(f)}"/>' for q, f in shades) + '</g>')
        if line: self.edge(pts, fill)
    def mark(self, pts, colour='f_ink', width=None): self.out.append(f'<path d="{smooth(self.through(pts), False)}" fill="none" stroke="{self.tone(colour)}" stroke-width="{width or self.fine}"/>')
    def disc(self, x, y, rx, ry, fill, line=0): self.out.append(f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="{self.tone(fill)}"' + (f' stroke="{self.tone("f_ink")}" stroke-width="{line}"' if line else '') + '/>')
    def spike(self, pts, colour, width):
        """A fold: it is wide at its first point and goes to a sharp point at its last."""
        a, b = [], []
        for k, (x, y) in enumerate(pts):
            i, j = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]; n = math.dist(i, j); w = width * .5 * (1 - k / (len(pts) - 1)); u, t = (j[1] - i[1]) / n * w, (j[0] - i[0]) / n * w
            a.append((x - u, y + t)); b.append((x + u, y - t))
        self.shape([c(*a[0]), *a[1:-1], c(*a[-1]), *b[-2:0:-1], c(*b[0])], colour, line=False)
    def wedge(self, pts, colour, width):
        """A line that is thick in the middle and thin at its ends: a crease, or a gap in the hair."""
        a, b = [], []
        for k, (x, y) in enumerate(pts):
            i, j = pts[max(0, k - 1)], pts[min(len(pts) - 1, k + 1)]; n = math.dist(i, j); w = width * .5 * math.sin(math.pi * min(.96, (k + .1) / (len(pts) - .8))); u, t = (j[1] - i[1]) / n * w, (j[0] - i[0]) / n * w
            a.append((x - u, y + t)); b.append((x + u, y - t))
        self.shape([c(*a[0]), *a[1:-1], c(*a[-1]), *b[::-1][1:-1]], colour, line=False)


def lines(width, join='round'):
    """For a ``draw_*``: the outlines in it have this width, and pointed ends if ``join`` is 'miter'."""
    def wrap(draw):
        @functools.wraps(draw)
        def go(p, *a):
            old = p.line, p.join; p.line, p.join = width, join
            try: draw(p, *a)
            finally: p.line, p.join = old
        return go
    return wrap


mirror = lambda pts, m: [(2 * m - q[0], q[1]) + tuple(q[2:]) for q in pts]
way = way; fold = fold; segment = segment            # the scripts that pose her read these from here

# ---- landmarks --------------------------------------------------------------------------------------------------------------------
# An arm: ``out`` is the side of its outer edge, ``cap`` how wide the armhole is on the outer and inner side.
# A leg: ``toe`` is how far the foot goes to the left and right on the floor, ``foot`` which picture of the boot it has.

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-68, 56), elbow=(-89, 148), wrist=(-115, 240), out=-1, cap=(18, 17)), dict(shoulder=(71, 56), elbow=(91, 148), wrist=(116, 240), out=1, cap=(18, 17))), thumbs=(1, -1),
        legs=(dict(hip=(-30, 200), knee=(-52, 420), ankle=(-81, 620), toe=(-125, -56), foot='front'), dict(hip=(27, 200), knee=(45, 420), ankle=(62, 620), toe=(35, 105), foot='front')),
        waist=(2, 168), hips=(-42, 44), crotch=(0, 250), fly=((5, 190), (5, 226), (14, 220), (15, 190)), belt=(-38, 44, 160, 182), buckle=(14, 170, 18, 17), neck=(-18, 18), ponytail=(-30, -118, 1, 1), tails=(-42, -28)),
    quarter=dict(
        arms=(dict(shoulder=(-80, 52), elbow=(-99, 144), wrist=(-122, 238), out=-1, cap=(20, 32)), dict(shoulder=(40, 58), elbow=(55, 150), wrist=(87, 240), out=1, cap=(15, 17))), thumbs=(1, -1),
        legs=(dict(hip=(-16, 200), knee=(-56, 420), ankle=(-94, 620), toe=(-135, -50), foot='front'), dict(hip=(32, 200), knee=(33, 420), ankle=(27, 620), toe=(0, 113), foot='side')),
        waist=(8, 172), hips=(-34, 54), crotch=(20, 262), fly=((29, 196), (27, 232), (36, 228), (39, 196)), belt=(-32, 60, 164, 188), buckle=(39, 175, 17.5, 17.5), neck=(-39, -1), ponytail=(-70, -115, 1, 1.03), tails=(-62, -36)),
    side=dict(
        arms=(dict(shoulder=(-24, 56), elbow=(-34, 148), wrist=(-32, 240), out=-1, cap=(28, 30)), dict(shoulder=(-6, 58), elbow=(-6, 148), wrist=(4, 240), out=-1, cap=(28, 30))), thumbs=(0, 0),
        legs=(dict(hip=(-2, 200), knee=(-34, 420), ankle=(-52, 620), toe=(-88, 45), foot='side'), dict(hip=(-2, 200), knee=(-34, 420), ankle=(-52, 620), toe=(-88, 45), foot='side')),
        waist=(4, 168), hips=(-40, 47), crotch=None, fly=None, belt=(-34, 46, 160, 181), buckle=(48, 172, 6, 16), neck=(-26, 11), ponytail=(-63, -115, 1.05, 1.13), tails=(-46, -33)),
    back=dict(
        arms=(dict(shoulder=(70, 56), elbow=(91, 150), wrist=(110, 246), out=1, cap=(18, 20)), dict(shoulder=(-69, 56), elbow=(-91, 148), wrist=(-114, 244), out=-1, cap=(18, 20))), thumbs=(-1, 1),
        legs=(dict(hip=(28, 200), knee=(46, 420), ankle=(57, 620), toe=(30, 97), foot='back'), dict(hip=(-30, 200), knee=(-52, 420), ankle=(-72, 620), toe=(-113, -47), foot='back')),
        waist=(0, 165), hips=(-38, 38), crotch=None, fly=None, belt=(-43, 41, 156, 175), buckle=None, neck=(-25, 26), ponytail=(0, -118, 1, 1), tails=(1, -26)))

#: How long her legs are, of what the sheet draws: with the legs of the sheet she is a head taller than the rest of the cast.
LEGS = .88


def _shorter(J):
    """A leg with ``LEGS`` of its length. The foot keeps its size."""
    (x, y), at = J['hip'], lambda q: (J['hip'][0] + (q[0] - J['hip'][0]) * LEGS, J['hip'][1] + (q[1] - J['hip'][1]) * LEGS); a = at(J['ankle']); d = a[0] - J['ankle'][0]
    return dict(J, knee=at(J['knee']), ankle=a, toe=tuple(t + d for t in J['toe']))


for _v in VIEWS.values(): _v['legs'] = tuple(map(_shorter, _v['legs']))


# ---- arms -------------------------------------------------------------------------------------------------------------------------


def draw_sleeve(p, v, i, n):
    """The short puffed sleeve. Frame: (0, 0) is the shoulder and +y goes to the elbow, ``n`` away. The armhole is only a seam."""
    J, k = v.arms[i], v.s.sleeve; o = J['out']; a, b = J['cap']; X = lambda x, y, *e: (o * x * k, y) + e
    outer = [X(3, -23), X(13, -17), X(a, 2), X(a - 2, n * .42), c(*X(24, n * .58)), c(*X(16, n * .76))]; inner = [c(*X(-27, n * .78)), X(-28, n * .52), X(-b, n * .24)]; top = [X(-b * .9, -3), X(-b * .3, -19), X(16, -14)] if v.name == 'side' else [X(-b * .85, -2), X(-b * .4, -15), X(2, -21)] if b > 25 else [X(-b * .55, 3), X(2, -19)]; outer = outer[2 if v.name == 'side' else 0:]
    if not v.a.coat:
        p.shape([X(0, -25), X(19, -16), X(24, 5), X(24, n * .6), X(18, n * .8),
                 X(-22, n * .8), X(-27, n * .45), X(-26, 0), X(-18, -18)], "f_shirt")
        return
    p.shape(outer + inner + top, 'f_coat', ([c(*X(40, n * .6)), X(16, n * .66), X(-4, n * .61), X(-22, n * .7), c(*X(-28, n * .52)), c(*X(-40, n)), c(*X(40, n))], 'f_coat_sh'), line=False)
    p.spike([X(a - 1, n * .42), X(6, n * .33), X(-6, n * .22)], 'f_coat_sh', 9); p.spike([X(-25, n * .72), X(-20, n * .54), X(-12, n * .36)], 'f_coat_sh', 13)
    p.mark([inner[1], inner[2], *top, outer[0]], 'f_seam', FINE * 1.2); p.edge(outer, closed=False); p.edge(inner[:2], closed=False)


def draw_cuff(p, v, i, n):
    """The rolled end of the sleeve. Same frame as the sleeve; the forearm comes out from under it."""
    k = v.s.cuff; o = v.arms[i]['out']; X = lambda x, y, *e: (o * x * k, n + y) + e
    p.shape([c(*X(26, -20)), X(6, -30), X(-16, -26), X(-30, -16), X(-32, -10), c(*X(-26, -3)), X(-27, 6), c(*X(-24, 11)), X(-14, 3), X(0, -1), X(12, 3), c(*X(17, 12)), X(26, 6), X(27, 0), c(*X(23, -8)), X(27, -14)], 'f_shirt',
            ([c(*X(-40, 14)), X(-20, -2), X(0, -7), X(16, -3), c(*X(40, 10)), c(*X(40, 30)), c(*X(-40, 30))], 'f_shirt_sh'))
    p.wedge([X(8, -17), X(-8, -17), X(-20, -9), X(-24, 0)], 'f_shirt_sh', 6)


def upper_arm(s, n):
    """The bare arm under the sleeve, down to the round elbow. Frame: that of the sleeve, with the elbow ``n`` away."""
    f = s.forearm - 3
    r = f * .7
    return [(-r, 0), (-f, n * .4), (-f, n * .8), (-f + 1, n + 3), (-f * .6, n + f * .8), (0, n + f), (f * .6, n + f * .8), (f - 1, n + 3), (f, n * .8), (f, n * .4), (r, 0), (0, -r)]


def forearm(s, n):
    """Frame: (0, 0) is the elbow and +y goes to the wrist, ``n`` away."""
    f, w = s.forearm, s.wrist; r = f - 3; return [c(-w - 1, n + 4), (-w - 3, n * .8), (-f - .5, n * .42), (-f + 2, n * .14), (-r, -2), (-r * .6, -r * .8), (0, -r), (r * .6, -r * .8), (r, -2), (f - 2, n * .14), (f + .5, n * .42), (w + 3, n * .8), c(w + 1, n + 4)]


def draw_upper_arm(p, v, i, n):
    """The skin and the shadow of the cuff on it."""
    m = n * v.s.rolled; p.shape(upper_arm(v.s, n), 'f_skin', (S((-40, -20), (40, -20), (40, m + 20), (0, m + 14), (-40, m + 20)), 'f_skin_sh'), line=False)


def draw_forearm(p, v, i, n):
    pts = forearm(v.s, n); p.shape(pts, 'f_skin', line=False)
    if FORMS[v.a.form].black_arm and i == 0: draw_black_forearm(p, v, i, n, pts)


def draw_black_forearm(p, v, i, n, outline):
    """The part of the forearm that has turned: a stepped edge, and one loose block above it. Same frame as the forearm."""
    o = v.arms[i]['out']; X = lambda x, y: (o * x, n * y); Pen.count += 1; k = f'k{Pen.count}'; p.out.append(f'<clipPath id="{k}"><path d="{smooth(outline)}"/></clipPath><g clip-path="url(#{k})">')
    p.shape(S(X(40, .68), X(14, .68), X(14, .62), X(-1, .57), X(-1, .44), X(-10, .40), X(-10, .32), X(-40, .24), X(-40, 1.3), X(40, 1.3)), 'f_arm', line=False)
    p.shape(S(X(40, .33), X(9, .24), X(9, .36), X(14, .38), X(14, .44), X(40, .48)), 'f_arm', line=False)
    p.out.append('</g>')


def draw_hand(p, v, i):
    """Her gloved hand at rest. Frame: (0, 0) is the wrist and it hangs along +y. The black hand has no glove cuff.
    Seen from the side (``thumb`` 0) it is the back of the hand with four fingers."""
    o, k = v.thumbs[i], v.s.hand; black = FORMS[v.a.form].black_arm and i == 0; skin, sh, line = ('f_arm', 'f_arm', 'f_glow') if black else ('f_glove', 'f_glove_sh', 'f_ink'); y0 = -8 if black else 18; w = 15.5 if black else 16; back = v.name == 'back'
    X = lambda x, y, *e: ((o or 1) * x * k, y * k) + e
    if not o:
        pts = [c(*X(-w, y0)), X(-20, 42), X(-21, 62), X(-17, 82), X(-11, 92), c(*X(-7, 91)), X(1, 99), c(*X(5, 98)), X(11, 101), c(*X(16, 97)), X(24, 92), X(28, 76), X(28, 52), X(22, 36), c(*X(w, y0))]; p.shape(pts, skin, line=False); black or bare(p, pts, [X(-40, 66), X(-9, 70), X(12, 72), X(40, 64)], 'f_skin'); p.edge(pts[1:-1] if black else pts, skin, closed=False)
        for x, y in ((-9, 88), (3, 96), (14, 94)): p.mark([X(x, 64), X(x + 1, y)], line, FINE * 1.2)
    else:
        pts = [c(*X(-w, y0)), X(-22, 42), X(-24, 62), X(-17, 80), X(-4, 94), X(8, 102), X(15, 98), X(14, 88), X(9, 74), X(10, 52), c(*X(w, y0))]; p.shape(pts, sh if back else skin, ([c(*X(-40, 60)), X(-14, 76), X(2, 90), c(*X(16, 90)), c(*X(16, 120)), c(*X(-40, 120))], sh), line=False); black or bare(p, pts, [X(-40, 64), X(-16, 68), X(0, 72), X(20, 70)], 'f_skin_sh' if back else 'f_skin'); p.edge(pts[1:-1] if black else pts, skin, closed=False)
        p.mark([X(-15, 66), X(-10, 80), X(0, 91)], line, FINE); p.mark([X(-6, 64), X(-2, 76), X(6, 88)], line, FINE)
        thumb = [c(*X(7, 30)), X(17, 38), X(22, 54), X(23, 70), X(17, 78), X(10, 72), X(7, 58), c(*X(5, 44))]; p.shape(thumb, skin if not back else sh, line=False); black or bare(p, thumb, [X(0, 60), X(14, 58), X(30, 55)], 'f_skin_sh' if back else 'f_skin'); p.edge([X(14, 26), X(20, 42), X(23, 60), X(21, 74), X(15, 77), X(9, 70), X(6, 54)], skin, closed=False)
    if not black: draw_glove_cuff(p, k, o or 1)


def bare(p, outline, hem, glove):
    """The fingers come out of the glove: skin under the line ``hem`` in ``outline``, with the edge of the glove on it."""
    Pen.count += 1; k = f'k{Pen.count}'; low = [c(x, y) for x, y in hem]; x0, x1 = low[0][0], low[-1][0]
    p.out.append(f'<clipPath id="{k}"><path d="{smooth(outline)}"/></clipPath><g clip-path="url(#{k})">'); p.shape(low + [c(x1, 130), c(x0, 130)], glove, line=False); p.mark(hem, 'f_ink', FINE); p.out.append('</g>')


def draw_glove_cuff(p, k=1.0, o=1):
    """The loose end of the glove over the wrist. Same frame as the hand."""
    X = lambda x, y, *e: (o * x * k, y * k) + e
    p.shape([X(-20, -8), X(-2, -11), X(16, -7), X(17, 0), X(15, 12), X(17, 20), X(12, 25), X(-3, 22), X(-19, 27), X(-23, 21), X(-20, 12), X(-22, -1)], 'f_glove')
    p.mark([X(-18, 15), X(-3, 11), X(14, 14)], 'f_boot_line', FINE * .8)


def draw_fist(p, v, i, roll, side, shape):
    """A closed hand. Frame: (0, 0) is the wrist and it points along +x. A black hand has white lines, and in the void form a white edge."""
    black = p.form.black_arm and i == 0 or not p.form.ink; n = len(p.out); hands.draw(p, (-4, 0), 0, roll, side, shape, v.s.fist, 'f_arm' if black else 'f_glove', None if black else 'f_skin')
    if black:
        made = p.out[n:]; outer = [q for q in made if f'stroke-width="{p.line * 2}"' in q]; inner = [q.replace(INK, _GLOW) for q in made if q not in outer]
        p.out[n:] = outer + inner if p.form.ink else [q.replace(f'stroke-width="{p.line * 2}"', f'stroke-width="{p.line * 2 + GLOW}"') for q in outer] + [q.replace(INK, _GLOW).replace(f'stroke-width="{p.line * 2}"', f'stroke-width="{GLOW * 1.8:g}"') for q in outer] + inner
    if not black or not p.form.ink: p.out.append('<g transform="rotate(-90) translate(0 -14)">'); draw_glove_cuff(p, v.s.hand, v.arms[i]['out']); p.out.append('</g>')

# ---- legs -------------------------------------------------------------------------------------------------------------------------


def leg_widths(s, first, wide=1.0):
    """The widths of the thigh and of the shin, for ``segment``. ``first``: the outside is on the left of the limb."""
    h, k = s.hip * wide, s.knee * wide; outer, inner = (h - 8, h, k, k + 2, s.puff * (wide + 1) / 2, s.puff - 7, s.hem), (h - 6, h, k - 3, k - 5, s.puff * wide - 17, s.puff * wide - 20, s.hem - 9)
    a, b = (outer, inner) if first else (inner, outer); return list(zip((0, .5, 1), a[:3], b[:3])), list(zip((0, .3, .62, .85, 1), a[2:], b[2:]))


def shin_folds(n, o):
    """The shades on the shin of the trousers, in the frame of ``segment``. ``o``: 1 if the outside is on the left of the limb."""
    q = lambda *pts: [(u, o * t) + tuple(e) for u, t, *e in pts]
    return (q((2, 40, 1), (10, 16), (30, -8, 1), (8, -44, 1), (-10, -40, 1), (2, 0)), q((n * .98, 24, 1), (n * .78, 4), (n * .52, -22, 1), (n * .72, -8), (n * .99, 12, 1)), q((n * .84, -40, 1), (n * .9, -14), (n * 1.02, 8, 1), (n * 1.2, 0, 1), (n * 1.2, -40, 1)))


def draw_boot(p, v, i, pitch=0):
    """The boot of leg ``i`` as she stands, in the frame of the view. ``pitch`` turns the foot at the ankle; the shaft stays with the shin."""
    s, J = v.s, v.rest_legs[i]; K, A = J['knee'], J['ankle']; x0, x1 = J['toe']; f, w, x, y = s.floor, s.shaft, *A; top = f - s.sole; t = lerp(K, A, .7); kind = J['foot']
    g = math.radians(pitch); F = lambda q: (x + (q[0] - x) * math.cos(g) - (q[1] - y) * math.sin(g), y + (q[0] - x) * math.sin(g) + (q[1] - y) * math.cos(g)) + tuple(q[2:]); T = lambda pts: [F(q) for q in pts]
    p.shape([c(t[0] - w, t[1]), c(x - w, y + 2), c(x + w, y + 2), c(t[0] + w, t[1])], 'f_boot', (S((t[0] - 40, t[1]), (t[0] + 40, t[1]), (t[0] + 40, t[1] + 16), (t[0] - 40, t[1] + 16)), 'f_boot_sh'))
    m = lambda q, colour='f_boot_line', width=FINE: p.mark(T(q), colour, width)
    if kind == 'side':
        foot = [c(x - w, y - 4), (x - w - 8, y + 9), c(x - w - 2, y + 20), (x0 + 3, y + 42), c(x0 + 3, top + 2), c(x1 - 3, top + 6), (x1 - 5, top - 10), (x1 - 22, top - 19), (x + w + 38, top - 23), (x + w + 18, top - 32), c(x + w + 5, y + 15), (x + w + 9, y + 6), c(x + w, y - 4)]
        p.shape(T(foot), 'f_boot'); m([(x - w - 4, y + 18), (x - 2, y + 30), (x + 14, y + 22), (x + w + 4, y + 15)], width=FINE * 1.3); m([(x - w, y), (x, y + 6), (x + w, y - 3)]); m([(x, y + 6), (x - 4, y + 14), (x + 1, y + 24)]); m([(x - 2, y + 30), (x + 5, y + 42), (x + 7, top)])
        m([(x + w + 10, top + 2), (x + w + 14, top - 12), (x + w + 32, top - 22)])
        sole = [c(x0, top - 2), (x + 8, top), (x + 32, top + 6), c(x1, top + 5), (x1 + 1, f - 5), c(x1 - 3, f), c(x + 42, f), (x + 28, f - 5), c(x + 12, f - 8), c(x + 9, f), c(x0 + 2, f), (x0, f - 5)]
    else:
        o = -1 if x - x0 > x1 - x else 1; far, near = (x0, x1) if o < 0 else (x1, x0); u = 1 if kind == 'front' else -1
        foot = [c(x + o * w, y - 2), (x + o * (w + 6), y + 10), c(x + o * (w + 1), y + 21), (far - o * 13, top - 20), (far - o * 4, top - 11), c(far - o * 3, top + 2), c(near + o * 3, top + 2), (near + o * 3, top - 20), c(x - o * (w - 1), y + 21), (x - o * (w + 5), y + 10), c(x - o * w, y - 2)]
        p.shape(T(foot), 'f_boot'); m([(x - w, y + 1), (x, y - 5), (x + w, y + 1)]); m([(x - w, y + 21), (x, y + 11), (x + w, y + 21)], width=FINE * 1.3)
        if u > 0: mid = (x0 + x1) / 2; m([(x0 + 7, top - 7), (x0 + 20, top - 18), (mid + 2, top - 22), (x1 - 16, top - 16), (x1 - 5, top - 5)], width=FINE * 1.3)
        else: m([(x + o * (w - 2), y + 22), (x + o * (w + 4), top - 20), (x + o * (w + 3), top)])
        sole = [c(x0, top), c(x1, top), (x1 + 1, f - 5), c(x1 - 2, f), c(x0 + 2, f), (x0 - 1, f - 5)]
    p.shape(T(sole), 'f_sole')
    side = v.name == 'side'; band(p, lerp(K, A, .645), 90 + (way(K, A) - 90) * .35, s.boot_cuff_side if side else s.boot_cuff, 38, 'f_cuff', 'f_cuff_sh', r=6)

# ---- body -------------------------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False):
    """The top of the trousers. ``ink``: with its outline, before the legs; then again without it, over them."""
    x0, x1 = v.hips; p.shape([c(x0 + 6, 154), (x0, 200), (x0 + 6, 232), v.crotch or ((x0 + x1) / 2, 252), (x1 - 6, 232), (x1, 200), c(x1 - 6, 154)], 'f_cloth', line=ink)
    if ink: return
    if v.fly: p.mark([c(*q) for q in v.fly], width=FINE * .8)


SHIRT = dict(
    front=[c(-24, 14), c(2, 56), c(26, 14), (65, 40), (55, 85), (42, 136),
           c(39, 162), c(-35, 162), (-39, 136), (-54, 84), (-67, 40)],
    quarter=[c(-39, 14), c(16, 53), c(4, 26), (24, 40), (42, 58), (50, 78),
             (49, 100), (44, 130), c(50, 164), c(-31, 164), (-34, 134), (-56, 87), (-74, 43)],
    side=[c(10, 26), c(22, 36), c(35, 47), (50, 62), (57, 80), (53, 102), (48, 124),
          c(46, 137), (50, 148), c(45, 160), c(-32, 160), (-39, 115), (-45, 72), (-32, 35), (-18, 19)],
    back=[(-21, 20), (-63, 43), (-50, 87), c(-38, 158), c(38, 158), (50, 87), (63, 43), (21, 20)])
PLACKET = dict(front=([(4, 58), (6, 80), (4, 118), (8, 138), (6, 152)], ((1, 65), (-1, 99), (-1, 129))), quarter=([(20, 57), (32, 78), (30, 120), (33, 142), (31, 156)], ((21, 63), (28, 82), (26, 102), (25, 132))))


@lines(HEAD)
def draw_shirt(p, v):
    p.shape(SHIRT[v.name], 'f_shirt', (S((-60, 83), (80, 83), (80, 96), (-60, 101)), 'f_shirt_sh'))
    if v.name in PLACKET:
        line, buttons = PLACKET[v.name]; p.mark(line, 'f_shirt_line', FINE * .8)
        for x, y in buttons: p.disc(x, y, 2.6, 3, 'f_shirt_line')
    if v.name == 'front': p.mark([(-20, 42), (-8, 50), (0, 57)], 'f_shirt_line', FINE * .8); p.mark([(24, 42), (12, 50), (4, 57)], 'f_shirt_line', FINE * .8)


NECK = dict(front=S((-18, -30), (-18, 18), (2, 54), (20, 18), (18, -30)), quarter=S((-39, -34), (-39, 14), (-20, 28), (15, 51), (2, 26), (-1, 16), (-1, -14)), side=S((-20, -34), (-26, 0), (-27, 22), (8, 24), (13, -4), (14, -20)), back=S((-26, -30), (-26, 20), (26, 20), (26, -30)))
NECK_SHADE = dict(front=[c(-30, -30), c(-30, 2), (2, 13), c(30, 2), c(30, -30)], quarter=[c(-36, -32), (-20, -4), c(0, 12), c(20, 0), c(0, -40)], side=[c(-8, -30), (4, -12), c(11, 6), c(30, -10), c(10, -40)], back=S((-40, -40), (40, -40), (40, 30), (-40, 30)))


@lines(HEAD)
def draw_neck(p, v): p.shape(NECK[v.name], 'f_skin', (NECK_SHADE[v.name], 'f_skin_sh'))


def draw_belt(p, v):
    """The strap. The buckle is separate: it lies over the coat."""
    x0, x1, y0, y1 = v.belt; p.shape(S((x0, y0), (x1, y0), (x1 + (2 if v.name == 'back' else 0), y1), (x0 - (2 if v.name == 'back' else 0), y1)), 'f_belt')


def draw_buckle(p, v):
    if not v.buckle: return
    x, y, w, h = v.buckle; box = lambda i: [(x - w + i, y - h + i), (x + w - i, y - h + i), (x + w - i, y + h - i), (x - w + i, y + h - i)]; p.shape(rounded(box(0), 4), 'f_gold')
    if w > 9: p.shape(S(*box(7)), 'f_belt', line=False); p.mark([*S(*box(7)), c(*box(7)[0])], width=FINE); p.mark([(x + w - 11, y), (x + w - 6, y)], 'f_gold' if p.form.ink else 'f_ink', FINE)
    else: p.mark([(x + 1, y - h * .6), (x + 1, y + h * .6)], width=FINE * .8)

# ---- coat -------------------------------------------------------------------------------------------------------------------------
# From the back: the lining (``draw_coat_back``), the skirts below the waist and the chests above it, near and far.

COAT_BACK = dict(front=[c(-36, 184), c(38, 184), (90, 320), c(118, 446), c(75, 466), (15, 469), (-32, 469), c(-105, 470), (-128, 462), c(-147, 449)], quarter=[c(-30, 184), c(48, 184), (72, 300), c(92, 459), (60, 465), (-38, 476), c(-116, 481), (-142, 471), c(-163, 455)],
                 side=[c(-30, 170), c(38, 176), (48, 260), (54, 360), c(60, 456), c(40, 460), (-20, 470), c(-83, 478), (-112, 474), c(-135, 463)], back=S((-12, 176), (12, 176), (30, 340), (28, 468), (-30, 468), (-30, 340)))
SKIRT = dict(
    front=([c(-19, 157), c(-44, 157), (-50, 178), (-66, 206), (-92, 276), c(-147, 449), (-108, 458), c(-62, 470), (-42, 330), (-24, 200)], [c(32, 157), c(47, 157), (54, 178), (70, 206), (94, 276), c(129, 446), (102, 460), c(69, 470), (52, 330), (36, 200)]),
    quarter=([c(6, 159), c(-36, 161), (-44, 181), (-64, 208), (-94, 274), c(-163, 455), (-140, 444), (-110, 441), (-75, 446), c(-43, 458), (-22, 310), (2, 200)], [c(52, 172), c(60, 178), (74, 250), (95, 345), c(119, 455), (106, 468), c(86, 480), (75, 360), (64, 280), (54, 210)]),
    side=([c(31, 158), c(-32, 158), (-40, 186), (-56, 222), (-90, 312), c(-135, 463), (-108, 467), (-78, 464), (-45, 457), (-20, 456), (5, 460), c(47, 474), (46, 330), (40, 215), (36, 186)], None),
    back=([c(0, 172), c(43, 174), (62, 208), (90, 296), c(130, 455), (85, 473), c(9, 486), (4, 410), c(0, 352)], [c(0, 172), c(-44, 174), (-63, 208), (-92, 296), c(-134, 462), (-88, 476), c(-16, 486), (-9, 410), c(0, 352)]))
#: In the void form her left skirt has square bites out of its lower corner.
BITTEN = dict(
    front=S((32, 157), (47, 157), (54, 178), (70, 206), (106, 350), (84, 364), (84, 392), (58, 402), (56, 424), (74, 420), (74, 446), (58, 462), (52, 330), (36, 200)), quarter=S((52, 172), (60, 178), (74, 250), (96, 350), (80, 364), (80, 392), (64, 402), (64, 280), (54, 210)),
    side=S((31, 158), (-32, 158), (-40, 186), (-56, 222), (-90, 312), (-135, 463), (-78, 464), (-20, 456), (-4, 458), (-4, 434), (-14, 440), (-6, 412), (20, 404), (22, 380), (46, 372), (40, 215), (36, 186)),
    back=S((0, 172), (-44, 174), (-63, 208), (-104, 344), (-82, 366), (-82, 396), (-50, 414), (-50, 440), (-72, 440), (-70, 478), (-16, 486), (-9, 410), (0, 352)))
BITTEN_BACK = dict(front=S((-36, 184), (38, 184), (50, 380), (40, 400), (40, 469), (-105, 470), (-147, 449)), quarter=S((-30, 184), (48, 184), (66, 380), (50, 400), (50, 466), (-116, 481), (-163, 455)), side=S((-30, 170), (38, 176), (46, 372), (-10, 400), (-10, 466), (-83, 478), (-135, 463)), back=COAT_BACK['back'])
#: The crease in each skirt, and the seam of its waistband.
CREASE = dict(front=([(-68, 336), (-84, 390), (-97, 452)], [(75, 334), (90, 390), (104, 446)]), quarter=([(-63, 330), (-82, 380), (-104, 432)], None), side=([(-38, 336), (-50, 390), (-64, 454)], None), back=([(71, 320), (84, 390), (98, 468)], [(-71, 320), (-86, 390), (-102, 468)]))
WAIST = dict(front=([(-49, 178), (-20, 177)], [(37, 179), (54, 179)]), quarter=([(-43, 181), (-20, 178), (4, 180)], None), side=([(-38, 178), (10, 177), (34, 180)], None), back=(None, None))
CRACKS = dict(front=([(-62, 336), (-72, 376), (-104, 396), (-114, 440)],), quarter=([(-22, 318), (-52, 336), (-66, 380), (-106, 402), (-122, 442)],), side=([(40, 318), (22, 332), (18, 360), (-10, 374), (-16, 402), (-54, 422), (-66, 452)],), back=([(-84, 310), (-54, 328), (-50, 366), (-26, 384), (-22, 414), (-8, 424)],))
POCKET = dict(front=(((-73, 212), (-39, 213), (-46, 239), (-83, 238), (-57, 291), (-92, 289)), ((50, 212), (72, 211), (83, 237), (57, 239), (92, 290), (67, 291))), quarter=(((-67, 211), (-17, 214), (-25, 241), (-79, 239), (-39, 293), (-90, 291)), None),
              side=(((-14, 212), (30, 212), (30, 239), (-14, 240), (28, 291), (-14, 291)), None), back=(((46, 213), (68, 211), (81, 237), (51, 240), (90, 289), (63, 291)), ((-44, 213), (-68, 211), (-81, 237), (-51, 240), (-91, 289), (-62, 291))))


def draw_coat_back(p, v): p.shape((BITTEN_BACK if p.form.broken else COAT_BACK)[v.name], 'f_lining')


def draw_coat_skirt(p, v, i):
    """The coat below the waist: the half on side ``i``, with its pocket. It turns about ``v.waist``."""
    left = i == (0 if v.name == 'side' else 1); pts = BITTEN[v.name] if p.form.broken and left else SKIRT[v.name][i]
    if not pts: return
    p.shape(pts, 'f_coat')
    if v.name == 'back' and p.form.ink: p.shape(S((-5, 178), (5, 178), (5, 342), (-5, 342)), 'f_coat', line=False); p.mark([(0, 176), (0, 346)], 'f_seam', FINE)
    if CREASE[v.name][i] and not (p.form.broken and left):      # the crease stays on the cloth when the cloth bends
        Pen.count += 1; k = f'k{Pen.count}'; p.out.append(f'<clipPath id="{k}"><path d="{smooth(p.through(pts))}"/></clipPath><g clip-path="url(#{k})">'); p.spike(CREASE[v.name][i][::-1], 'f_coat_sh' if p.form.ink else 'f_seam', 6); p.out.append('</g>')
    if WAIST[v.name][i]: p.mark(WAIST[v.name][i], 'f_seam', FINE * 1.2)
    if p.form.broken and i == 0 or left:
        for q in CRACKS[v.name] if p.form.broken and (left or v.name in ('front', 'quarter')) else (): p.mark(S(*q), width=FINE)
    draw_pocket(p, v, i)


@lines(HEAD)
def draw_pocket(p, v, i):
    q = POCKET[v.name][i]
    if not q: return
    a, b, d, e, f, g = q; p.shape(rounded([lerp(e, d, .1), lerp(e, d, .9), f, g], 4), 'f_coat'); p.shape(S(e, d, (d[0], d[1] + 6), (e[0], e[1] + 6)), 'f_coat_sh', line=False); p.shape(rounded([a, b, d, e], 5), 'f_coat')


CHEST = dict(
    front=([c(-19, 4), (-34, 24), (-60, 31), (-78, 38), (-66, 80), c(-50, 110), c(-40, 138), (-46, 148), c(-40, 158), c(-19, 157), (-21, 100), (-23, 40)], [c(20, 4), (36, 24), (62, 31), (80, 38), (68, 80), c(53, 110), c(44, 138), (50, 148), c(45, 158), c(31, 157), c(27, 138), (31, 100), (29, 50)]),
    quarter=([c(-40, 8), (-54, 22), (-78, 32), (-66, 80), c(-57, 104), (-46, 122), c(-36, 139), (-45, 150), c(-36, 161), c(5, 158), (8, 124), (9, 90), (4, 70), c(-20, 34)], [c(24, 34), (48, 42), (57, 58), (62, 80), (58, 100), (62, 128), c(56, 168), c(48, 166), (44, 130), (50, 90), (46, 60)]),
    side=([c(-34, 22), (-48, 46), (-53, 72), (-50, 110), (-44, 136), c(-36, 160), c(31, 158), (35, 122), (43, 86), (36, 64), c(17, 38)], None),
    back=([c(0, 24), c(43, 25), (62, 31), (80, 38), (64, 80), c(48, 112), c(35, 140), (41, 150), c(35, 158), c(0, 158)], [c(0, 24), c(-43, 25), (-62, 31), (-80, 38), (-64, 80), c(-47, 112), c(-35, 140), (-41, 150), c(-37, 158), c(0, 158)]))
CHEST_SHADE = dict(front=([c(-60, 96), (-46, 100), c(-33, 134), c(-44, 160), c(-70, 130)], [c(62, 96), (52, 104), c(39, 134), c(52, 160), c(76, 130)]), quarter=([c(-62, 92), (-40, 98), c(-27, 124), c(-38, 142), c(-70, 120)], None), side=([c(0, 90), (12, 92), c(4, 120), c(-20, 150), c(-20, 90)], None),
                   back=([c(60, 94), (44, 104), c(27, 136), c(34, 146), c(70, 130)], [c(-60, 94), (-43, 104), c(-29, 136), c(-36, 146), c(-70, 130)]))
CHEST_FOLD = dict(front=((), ()), quarter=(([(-38, 142), (-30, 130), (-19, 116)], [(-42, 152), (-28, 148), (-13, 140)], [(-50, 96), (-38, 84), (-34, 64)]), ()), side=(([(-4, 148), (8, 142), (18, 132)], [(8, 90), (15, 80), (17, 66)]), ()), back=(([(38, 114), (32, 100), (27, 86)],), ([(-38, 114), (-32, 100), (-27, 86)],)))


def draw_coat_chest(p, v, i):
    """The coat above the waist: the half on side ``i``."""
    pts, name = CHEST[v.name][i], v.name
    if not pts: return
    old, p.line = p.line, HEAD if name == 'quarter' and i else p.line      # little of the far half shows
    p.shape(pts, 'f_coat', *([(CHEST_SHADE[name][i], 'f_coat_sh')] if CHEST_SHADE[name][i] else ())); p.line = old
    for q in CHEST_FOLD[name][i] if p.form.ink else (): p.spike(q, 'f_coat_sh', 12)
    if name == 'back' and p.form.ink: p.shape(S((-4, 28), (4, 28), (4, 155), (-4, 155)), 'f_coat', line=False); p.wedge([(-24, 142), (0, 139), (30, 135)], 'f_coat_sh', 7)
    if name == 'back': p.mark([(0, 40), (0, 154)], 'f_seam', FINE)


#: Each half of the collar: (its outline, which of its edges is drawn, the line of the lapel).
COLLAR = dict(
    front=(([c(-19, 3), (-34, 8), c(-46, 15), c(-34, 36), c(-24, 48), c(-20, 18)], [c(-20, 18), c(-19, 3), (-34, 8), c(-46, 15), c(-42, 26), c(-34, 36)], S((-34, 41), (-54, 50), (-24, 110))),
           ([c(20, 3), (34, 8), c(48, 15), c(37, 36), c(27, 48), c(22, 18)], [c(22, 18), c(20, 3), (34, 8), c(48, 15), c(44, 26), c(37, 36)], S((38, 41), (58, 50), (31, 112)))),
    quarter=(([c(-51, 3), (-36, 5), c(-20, 13), c(-20, 37), c(-28, 40), c(-51, 22)], [c(-51, 22), c(-51, 3), (-36, 5), c(-20, 13), c(-20, 36)], [c(-22, 41), c(-41, 48), (-10, 78), (2, 108)]), None),
    side=(([c(-34, 3), (-10, 8), c(18, 21), c(17, 42), (-8, 28), c(-34, 24)], [c(-34, 24), c(-34, 3), (-10, 8), c(18, 21), c(17, 40)], [c(16, 47), c(11, 52), (26, 72), (33, 90), (31, 114)]), None),
    back=(([c(-1, 6), (26, 5), c(43, 14), c(43, 25), c(-1, 23)],) * 2 + (None,), ([c(1, 6), (-26, 5), c(-46, 14), c(-42, 25), c(1, 23)],) * 2 + (None,)))
FAR_COLLAR = [c(-2, 8), (14, 13), c(28, 21), c(26, 40), c(14, 34), c(0, 20)]    # the inside of the far half, in the three-quarter view


def draw_collar(p, v, i):
    """The stand-up collar and the lapel on side ``i``. The far half in the three-quarter view goes behind her neck."""
    if v.name == 'quarter' and i == 1: p.shape(FAR_COLLAR, 'f_coat', (S((-4, 0), (20, 14), (22, 40), (-4, 40)), 'f_coat_sh')); return
    q = COLLAR[v.name][i]
    if not q: return
    pts, edge, lapel = q; p.shape(pts, 'f_coat', line=False)
    if v.name == 'quarter': p.mark([(-50, 22), (-38, 29), (-28, 38)], 'f_seam', FINE * 1.2)
    if v.name == 'side': p.mark([(-34, 25), (-8, 30), c(16, 46)], 'f_seam', FINE * 1.4)
    p.edge(edge, closed=False)
    if lapel: p.mark(lapel, width=LINE * .7 if v.name != 'side' else FINE * 1.3)

# ---- hair -------------------------------------------------------------------------------------------------------------------------

#: The locks of the ponytail, from the back. The frame of each: (0, 0) is where the tail is tied. A lock is (outline, shade).
LOCKS = [
    ([c(-38, 112), (-46, 90), (-45, 66), (-32, 40), (-18, 24), c(4, -4), c(16, 20), c(12, 84)], [c(-60, -10), c(30, -10), c(30, 130), c(-60, 130)]),
    ([c(-63, 126), (-78, 110), (-85, 86), (-80, 63), (-62, 43), (-45, 23), (-28, 6), c(-4, -2), c(-10, 40), (-35, 63), (-55, 80), (-65, 103)], [c(-63, 130), (-73, 96), (-66, 64), (-42, 32), c(-12, 8), c(10, 50), (-20, 90)]),
    ([c(-100, 34), (-92, 40), (-84, 36), (-81, 23), (-75, 3), (-58, -12), (-32, -18), (-10, -12), c(2, 6), (-20, 14), (-46, 28), (-65, 43), (-78, 51), (-91, 48)], [c(-90, 52), (-66, 34), (-44, 12), c(-6, 2), c(0, 30), (-50, 60)]),
    ([c(-90, 15), (-87, -7), (-68, -28), (-30, -40), (-5, -34), (8, -18), c(12, -2), c(-10, 2), (-30, -15), (-55, -13), (-75, -4)], [c(-90, 16), (-74, -12), (-50, -20), (-26, -18), c(6, -4), c(0, 12), (-50, 6)]),
    ([c(-67, -38), (-45, -55), (-18, -62), (10, -54), (24, -40), (28, -22), c(26, 0), c(8, 0), (0, -26), (-20, -41), (-42, -45), (-55, -43)], [c(-68, -36), (-36, -50), (-10, -44), (8, -28), c(18, 0), c(0, 2), (-20, -30)]),
    ([c(9, -64), (28, -58), (43, -40), (47, -24), c(43, -4), c(26, -2), (28, -24), (24, -46)], None)]
#: From behind it is one big shape with gaps between its locks.
BUSH = [c(21, -64), (0, -59), (-19, -44), (-25, -27), (-18, -10), c(-3, -1), (-9, 25), (-4, 53), (6, 78), (20, 100), c(28, 134), (45, 122), (54, 104), c(56, 94), (62, 114), c(55, 133), (76, 120), (89, 98), (91, 80), c(88, 70), (105, 74), c(125, 66), (112, 61), (107, 50), (108, 33), (104, 16),
        c(97, 5), (112, 14), c(120, 30), (120, 8), (110, -17), (88, -32), c(57, -40), (80, -45), c(97, -39), (80, -55), (50, -62), (22, -54), c(5, -45), (11, -56)]
BUSH_SHADE = [[c(22, -8), (55, -4), (80, 18), (86, 46), (96, 62), c(120, 66), (100, 74), c(84, 68), (80, 34), (56, 6)], [c(6, 16), (36, 40), (54, 62), (56, 92), c(60, 130), (72, 104), (66, 66), (40, 40)], [c(12, 72), (34, 96), c(30, 132), c(10, 110)]]
BUSH_GAPS = [([(5, -45), (-1, -36), (-3, -24)], 6), ([(62, -40), (30, -32), (12, -16), (3, -4)], 6), ([(22, -7), (50, 2), (72, 22), (84, 52), (90, 72)], 6), ([(6, 14), (32, 40), (50, 66), (57, 96)], 7), ([(78, -4), (90, 2), (100, 10)], 6), ([(-1, 14), (-6, 44), (2, 74), (12, 92)], 7)]


@lines(HEAD, 'miter')
def draw_ponytail(p, v):
    """The wild tail. Frame of the view; it swings about ``v.ponytail[:2]``, where it is tied."""
    x, y, sx, sy = v.ponytail; F = lambda pts: [(x + q[0] * sx, y + q[1] * (sy if q[1] > 0 else 1)) + tuple(q[2:]) for q in pts]
    if v.name == 'back':
        p.shape(F(BUSH), 'f_hair', *[(F(q), 'f_hair_sh') for q in BUSH_SHADE])
        for q, w in BUSH_GAPS: p.wedge(F(q), 'f_hair_ink', w)
        return
    for pts, shade in LOCKS: p.shape(F(pts), 'f_hair', *([(F(shade), 'f_hair_sh')] if shade else ()))


#: The two tails of the headband: (outline, shade), the far one first.
TAILS = dict(
    front=(([c(-40, -28), (-50, -2), c(-61, 26), (-50, 22), c(-38, 25), (-32, 5), c(-32, -22)], True), ([c(-46, -28), (-60, -15), (-78, 4), c(-92, 29), (-76, 22), c(-61, 21), (-52, 0), c(-38, -26)], False)),
    quarter=(([c(-58, -34), (-72, -5), c(-85, 25), (-72, 20), c(-60, 22), (-53, 0), c(-50, -24)], True), ([c(-64, -37), (-85, -25), (-108, -5), (-119, 14), c(-126, 34), (-111, 26), c(-100, 32), (-90, 10), (-74, -12), c(-58, -32)], False)),
    side=(([c(-46, -32), (-62, -2), (-71, 22), c(-75, 44), (-62, 34), c(-49, 31), (-42, 0), c(-38, -26)], True), ([c(-49, -34), (-72, -18), (-94, 8), c(-110, 40), (-94, 31), c(-78, 30), (-66, 8), c(-44, -30)], False)),
    back=(([c(-8, -28), (-20, -8), (-28, 16), c(-32, 48), (-18, 39), c(-3, 35), (-1, 6), c(-2, -18)], False), ([c(4, -18), (6, 10), c(9, 64), (23, 52), c(35, 38), (30, 10), (21, -10), c(10, -28)], False)))


@lines(HEAD, 'miter')
def draw_tails(p, v):
    """The tails of the headband. Frame of the view; they swing about the knot, ``v.tails``."""
    x, y = v.tails
    for pts, dark in TAILS[v.name]: p.shape(pts, 'f_band', *([(S((x - 30, y - 10), (x + 30, y - 10), (x + 20, y + 40), (x - 30, y + 26)), 'f_band_sh')] if dark else ()))
    if v.name == 'back': p.wedge([(-6, -16), (-9, -8), (-9, 0)], 'f_band_sh', 5); p.wedge([(7, -16), (10, -8), (13, 0)], 'f_band_sh', 5); p.shape([(x - 8, y - 5), (x, y - 7), (x + 8, y - 5), (x + 7, y + 4), (x, y + 8), (x - 7, y + 4)], 'f_band')


#: The hair at the back of her neck.
NAPE = dict(front=([c(-42, -40), (-38, -14), c(-34, 10), (-27, -6), c(-26, -24)], [c(28, -20), (30, -8), c(32, 0), (38, -14), c(40, -34)]), quarter=([c(-64, -44), (-54, -26), c(-46, -13), c(-37, -13), c(-34, -40)],), side=([c(-44, -36), (-34, -20), c(-24, -13), (-19, -16), c(-14, -34)],), back=([c(-42, -34), (-36, -16), c(-27, -5), c(-18, -14), (0, -10), c(24, -12), c(30, -40)],))
#: The hair on her skull.
CAP = dict(front=[(-54, -56), (-57, -76), (-52, -100), (-36, -122), (-16, -133), (2, -138), (24, -134), (42, -119), (52, -99), (58, -80), (59, -68), (53, -52), c(0, -44)],
           quarter=[(-62, -40), (-75, -58), (-81, -80), (-76, -102), (-62, -120), (-42, -131), (-22, -135), (0, -131), (20, -121), (34, -106), (47, -90), (52, -72), (47, -56), c(39, -46), c(-20, -40)],
           side=[(-50, -36), (-62, -55), (-67, -78), (-62, -102), (-48, -120), (-28, -132), (-8, -135), (14, -130), (36, -118), (50, -102), (50, -80), c(20, -44), c(-20, -30)],
           back=[(-20, -134), (-40, -122), (-52, -104), (-57, -82), (-52, -58), (-42, -38), c(-34, -22), (0, -14), c(30, -20), (40, -60), (20, -120)])
FACE = dict(front=[c(-38, -84), (-40, -50), (-38, -38), (-32, -23), (-19, -9.5), (-7, -2), (2, 0), (11, -2), (23, -9.5), (36, -23), (41, -38), (42, -50), c(42, -96), c(0, -110)],
            quarter=[c(-40, -66), c(-38, -28), (-22, -13), (-2, -4), (13, 0), (20, -4), (32, -23), (36, -38), (38, -55), c(38, -92), c(0, -104)],
            side=[c(0, -72), c(-6, -30), (8, -13), (22, -5), (36, 0), (42, -3), (46, -13), (48, -19), (50, -25), c(50, -29), (55, -32), (57, -37), (51, -44), (48, -50), (49, -58), c(51, -70), c(50, -92), c(20, -100)])
EAR = dict(front=([(-38, -54), (-49, -54), (-53, -45), (-49, -33), c(-36, -27)], [(42, -54), (51, -54), (55, -45), (51, -33), c(38, -27)]), quarter=([(-49, -57), (-54, -47), (-50, -35), (-42, -29), c(-35, -30), c(-34, -48), (-41, -57)],), side=([(-14, -57), (-20, -48), (-17, -36), (-9, -29), c(-2, -30), (-3, -46), (-7, -56)],), back=([(-50, -53), (-56, -46), (-53, -34), (-46, -26), c(-36, -26), c(-46, -46)],))
EAR_FOLD = dict(front=([(-49, -46), (-43, -40), (-40, -34)], [(51, -46), (45, -40), (42, -34)]), quarter=([(-50, -50), (-42, -50), (-45, -42), (-40, -36)],), side=([(-15, -50), (-9, -52), (-10, -43), (-6, -37)],), back=())
#: The fringe: the side with the long sweep, then the lock on the other side.
FRINGE = dict(
    front=([c(-57, -72), (-46, -94), (-24, -110), (2, -115), c(28, -110), c(26, -96), (20, -81), (10, -72), c(-5, -66), (3, -76), c(9, -89), (-10, -76), c(-39, -67), (-40, -52), c(-38, -37), (-46, -46), (-54, -60)], [c(24, -112), c(26, -96), (36, -80), (41, -62), c(39, -34), (47, -50), (57, -60), (59, -74), (54, -88), (42, -104)]),
    quarter=([c(-60, -57), (-48, -80), (-28, -98), (0, -111), (22, -112), c(35, -104), c(36, -95), (32, -82), (24, -74), c(9, -69), (18, -80), c(24, -94), (8, -82), (-10, -73), c(-27, -67), (-29, -52), c(-21, -36), (-34, -43), c(-41, -58)], [c(30, -104), (42, -96), (50, -84), (54, -69), (50, -56), c(42, -46), (41, -32), c(34, -12), c(22, -28), c(22, -90)]),
    side=([c(-30, -60), (-14, -82), (8, -100), (30, -110), (44, -109), c(52, -100), c(51, -92), (46, -81), (30, -72), c(9, -67), (6, -52), c(12, -38), (-1, -44), c(-7, -58)], [c(50, -100), (62, -88), (64, -76), (60, -66), c(51, -59), (53, -72)]))
FRINGE_SHADE = dict(front=[c(-60, -60), (-40, -72), (-10, -82), c(9, -94), c(8, -60), c(-60, -30)], quarter=[c(-64, -52), (-26, -72), (4, -86), c(24, -99), c(20, -60), c(-40, -30)], side=[c(-32, -56), (6, -73), (30, -80), c(52, -94), c(50, -60), c(-10, -30)])
STREAK = dict(front=[c(-57, -60), (-44, -72), (-30, -88), (-8, -101), (14, -105), (31, -100), c(33, -90), (24, -76), (12, -70), c(-5, -66), (3, -76), c(9, -89), (-10, -76), c(-34, -67), (-48, -60)],
              quarter=[c(-54, -58), (-40, -72), (-20, -88), (4, -100), (24, -104), c(36, -98), (32, -82), (24, -74), c(9, -69), (18, -80), c(24, -94), (8, -82), (-10, -73), c(-27, -67), (-42, -60)],
              side=[c(-20, -60), (-2, -76), (20, -94), (38, -102), c(52, -99), c(51, -92), (46, -81), (30, -72), c(9, -67), (-4, -61)])
FRINGE_GAP = dict(front=[(-38, -68), (-32, -80), (-22, -94)], quarter=[(-27, -67), (-16, -80), (-6, -93)], side=[(10, -68), (22, -80), (32, -94)])
#: The headband: along its upper edge, then back along its lower edge.
BAND = dict(front=([c(-57, -76), (-49, -102), (-27, -120), (2, -129), (28, -122), (45, -107), c(54, -91)], [c(51, -88), (40, -101), (24, -109), (2, -113), (-24, -108), (-45, -93), c(-56, -72)]),
            quarter=([c(-67, -42), (-70, -62), (-62, -84), (-45, -106), (-20, -121), (0, -127), (14, -125), c(34, -107)], [c(33, -107), (18, -112), (-5, -109), (-30, -96), (-48, -79), (-58, -61), c(-61, -39)]),
            side=([c(-49, -38), (-49, -55), (-40, -80), (-22, -103), (0, -120), (18, -128), (28, -126), c(45, -112)], [c(44, -110), (30, -110), (10, -101), (-12, -85), (-30, -64), (-39, -46), c(-42, -31)]),
            back=([c(-42, -117), (-53, -100), (-53, -78), (-45, -55), (-30, -38), (-14, -27), c(-4, -24)], [c(-4, -33), (-22, -44), (-36, -62), (-43, -85), c(-41, -116)]))
BAND_SHADE = dict(front=None, quarter=S((-80, -66), (-52, -62), (-50, -30), (-80, -30)), side=S((-60, -58), (-30, -52), (-34, -20), (-60, -20)), back=S((-70, -62), (-36, -62), (10, -30), (0, 0), (-60, -30)))


@lines(HEAD, 'miter')
def draw_nape(p, v):
    for q in NAPE[v.name]: p.shape(q, 'f_hair_sh' if p.form.ink else 'f_hair')


@lines(HEAD)
def draw_cap(p, v):
    if v.name == 'back': p.shape([(-44, -88), (-59, -78), (-61, -68), (-55, -54), c(-40, -40)], 'f_hair_sh' if p.form.ink else 'f_hair')
    p.shape(CAP[v.name], 'f_hair')
    if v.name == 'back':
        for q, w in (([(-20, -118), (-36, -104), (-40, -80), (-32, -60)], 5), ([(-10, -108), (-24, -86), (-24, -60), (-14, -40)], 6)): p.wedge(q, 'f_hair_ink', w)


@lines(HEAD)
def draw_ears(p, v):
    for q, f in zip(EAR[v.name], EAR_FOLD[v.name] or (None, None)):
        p.shape(q, 'f_skin')
        if f: p.mark(f, 'f_skin_sh', FINE)


@lines(HEAD, 'miter')
def draw_far_lock(p, v):
    """The lock on the far side of her face."""
    n = v.name
    p.shape(FRINGE[n][1], 'f_hair', (mirror(FRINGE[n][1], (47 if n == 'front' else 52) + (0 if n == 'front' else 4)), 'f_hair') if p.form.ink else (FRINGE[n][1], 'f_hair'))


@lines(HEAD, 'miter')
def draw_fringe(p, v):
    n = v.name
    if n == 'back': return
    if n != 'quarter': draw_far_lock(p, v)
    p.shape(FRINGE[n][0], 'f_hair', (FRINGE_SHADE[n], 'f_hair_sh')) if p.form.ink else p.shape(FRINGE[n][0], 'f_hair')
    if p.form.streak: draw_streak(p, v)
    p.wedge(FRINGE_GAP[n], 'f_hair_ink', 3.6)


@lines(HEAD, 'miter')
def draw_streak(p, v):
    """The white lock that lies on her fringe in the mid form."""
    d = [(q[0], q[1] - 7) + tuple(q[2:]) for q in STREAK[v.name]]; p.shape(STREAK[v.name], 'f_streak_sh', (d, 'f_streak'))


@lines(HEAD)
def draw_headband(p, v):
    up, low = BAND[v.name]; p.shape(up + low, 'f_band', *([(BAND_SHADE[v.name], 'f_band_sh')] if BAND_SHADE[v.name] else ()))

# ---- face -------------------------------------------------------------------------------------------------------------------------

#: Eyes: (centre, half width, half height, side of the outer corner, where the iris is, half width of the iris). Brows: (outer end, inner end, thickness). Mouth: its two ends.
FEATURES = dict(
    front=dict(eyes=((-21, -51.5, 12, 5.8, -1, 1, 6.4), (24, -51.5, 12, 5.8, 1, -1, 6.4)), brows=(((-34, -67), (-5, -56), 5.6), ((40, -67), (10, -56), 5.6)), nose=[(-2, -31), (2, -28.5), (6, -31)], mouth=((-9, -20), (11, -20)), freckles=((-29, -38), (-24, -36), (-20, -40), (-16, -36), (19, -40), (24, -36), (28, -40), (32, -37))),
    quarter=dict(eyes=((-3, -52.5, 11.5, 6.8, -1, 2.5, 5.4), (29, -53, 6, 6.6, 1, -1, 3.8)), brows=(((-18, -67), (16, -58), 5.8), ((38, -66), (24, -57), 4.6)), nose=[c(24, -47), (25, -42), c(29.5, -36), c(25, -30.5), c(19, -31.5)], mouth=((5, -22), (22, -20.5)), freckles=((-14, -40), (-10, -37), (-5, -42), (0, -38), (18, -42))),
    side=dict(eyes=((33, -53, 8.5, 6.4, -1, 3, 4.2),), brows=(((21, -67), (47, -59), 5.6),), nose=[(47, -30), (51, -32)], mouth=((36, -22), (47, -20)), freckles=((24, -42), (30, -38), (36, -41), (27, -36))))


def draw_eye(p, eye, face):
    """A narrow eye under one thick lid. The inner corner is lower than the outer one."""
    x, y, w, h, o, ix, r = eye; X = lambda u, t: (x + o * u * w, y + t * h)
    if face.eyes < .15: p.mark([X(-1, .1), X(0, .75), X(1.1, -.1)], 'f_lash' if p.form.pupils else 'f_white', FINE * 1.3); return
    e = face.eyes; T = lambda t: .85 + (t - .85) * e; q = [c(*X(-1, T(.55))), X(-.55, T(-.45)), X(.1, T(-.85)), c(*X(1, T(-.7))), X(.72, T(.45)), X(.1, .95), X(-.55, T(.9))]
    Pen.count += 1; k = f'fe{Pen.count}'; p.shape(q, 'f_white', line=False)
    if p.form.pupils:
        p.out.append(f'<clipPath id="{k}"><path d="{smooth(q)}"/></clipPath><g clip-path="url(#{k})">'); p.disc(x + ix + face.look, y - .3, r, 6.4, 'f_iris'); p.disc(x + ix + face.look, y - 1, r * .5, 3.4, 'f_pupil'); p.out.append('</g>')
        p.mark([X(.6, T(.62)), X(.1, 1), X(-.5, T(.92))], 'f_skin_sh', 1.2)
    elif p.form.ink: p.mark([*q, q[0]], 'f_lash', FINE * .9)
    p.shape([c(*X(-1.08, T(.55))), X(-.75, T(-.65)), X(0, T(-1.3)), X(.8, T(-1.2)), c(*X(1.5, T(-1.2))), X(1.15, T(-.4)), c(*X(.98, T(.05))), X(.75, T(-.5)), X(0, T(-.72)), X(-.6, T(-.35))], 'f_lash', line=False)


def draw_brow(p, brow, face):
    (x0, y0), (x1, y1), h = brow; y0, y1 = y0 - face.brow + face.frown * -.15, y1 - face.brow + face.frown; X = lambda u, t: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * u + t * h)
    p.shape([c(*X(0, .3)), X(.22, -.62), X(.4, -.75), c(*X(1, -.6)), c(*X(.97, .62)), X(.45, .3), X(.2, .1)], 'f_brow', line=False)


def draw_mouth(p, ends, face):
    a, b = ends; g = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; s = face.smile * (.4 if face.mouth > 1 and face.smile < 0 else 1); a, b = (a[0] - max(s, 0) * .4, a[1] - s * .6), (b[0] + max(s, 0) * .2, b[1] - s * .6); m = (g[0], g[1] + s * .3)
    if face.mouth > 1: p.shape([c(*a), m, c(*b), (b[0] - 2, b[1] + face.mouth), (m[0], m[1] + face.mouth * 1.5), (a[0] + 2, a[1] + face.mouth)], 'f_mouth', line=False)
    p.mark([a, m, b], 'f_lip', FINE * .85)


@lines(HEAD)
def draw_face(p, v):
    """Her face. What is on it is cut to its outline, so no eye or brow can leave it."""
    if v.name == 'back': return
    n, pts, g, f = v.name, FACE[v.name], FEATURES[v.name], v.a.face; p.shape(pts, 'f_skin'); Pen.count += 1; k = f'ff{Pen.count}'; p.out.append(f'<clipPath id="{k}"><path d="{smooth(pts)}"/></clipPath><g clip-path="url(#{k})">')
    for x, y in g['freckles']: p.disc(x, y, 1.1, 1, 'f_skin_sh')
    for e in g['eyes']: draw_eye(p, e, f)
    for b in g['brows']: draw_brow(p, b, f)
    p.mark(g['nose'], 'f_lip', FINE * .8); draw_mouth(p, g['mouth'], f); p.out.append('</g>'); p.edge(pts, 'f_skin')


def draw_head(p, v):
    """All of the head but the ponytail, the tails of the headband and the nape, which go behind her."""
    if v.name == 'back': draw_ears(p, v); draw_cap(p, v); draw_headband(p, v); return
    draw_cap(p, v); front = v.name == 'front'
    if front: draw_ears(p, v)
    if v.name == 'quarter': draw_far_lock(p, v)              # it comes out from behind her face
    draw_face(p, v); draw_fringe(p, v)
    if not front: draw_ears(p, v)
    draw_headband(p, v)

# ---- what comes off her -------------------------------------------------------------------------------------------------------------

#: (x, y, size) from her wrist for the diamonds of the black arm, and in the frame of the view for the bits of the void form.
DIAMONDS = ((-24, -32, 9), (-23, -8, 6), (-38, 7, 6))
BITS = dict(front=((106, 30, 11), (110, 68, 9), (138, 180, 10), (142, 212, 7), (123, 377, 13), (98, 406, 10), (124, 430, 14)), quarter=((76, 32, 9), (80, 62, 8), (108, 176, 10), (112, 208, 6), (117, 376, 12), (92, 404, 10), (117, 425, 14)),
            side=((82, 394, 12), (52, 424, 13), (14, 446, 13), (50, 466, 14)), back=((-104, 38, 10), (-104, 76, 9), (-138, 182, 10), (-144, 214, 7), (-150, 376, 14), (-112, 394, 10), (-130, 422, 13)))


def draw_bit(p, x, y, r, colour='f_arm'): p.shape(S((x - r * .35, y - r * .6), (x + r, y - r), (x + r * .35, y + r * .6), (x - r, y + r)), colour, line=False)


def draw_diamonds(p, v, i=0):
    """Mid: the bits that come off her black forearm. Frame: her wrist, not turned."""
    if not p.form.black_arm: return
    for x, y, r in DIAMONDS: draw_bit(p, v.arms[i]['out'] * -x, y, r)


def draw_bits(p, v):
    """Void: the bits that break away from her left side. Frame of the view."""
    if not p.form.broken: return
    for x, y, r in BITS[v.name]: draw_bit(p, x, y, r)
