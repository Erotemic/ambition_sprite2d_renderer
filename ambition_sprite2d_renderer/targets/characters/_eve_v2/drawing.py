"""Eve in four views: hood, curls, the cloak in three layers, a tunic, full trousers and fold-over boots.

Units: pixels of her turnaround. Her chin is (0, 0), +y is down, the floor is 680, and she faces +x in the three-quarter and side
views. Index 0 is her right side (the pouch side), which is near us; 1 is far.
``Shape`` holds what you change to change her, ``VIEWS`` says where her landmarks are, and each ``draw_*`` makes one thing.
The cloak has three layers, from the back: ``CLOAK`` (the long one, behind her), ``WRAP`` (it goes over the arms) and ``CAPELET``.
"""
import math
from dataclasses import dataclass, field

from .._alice_v3.head import C, INK, SHADE, Pen, c, smooth
from .._alice_v3.body import rounded
from .._bob_v2.drawing import band, fold, lerp, segment, way

# Her colours are in the palette that the pen reads, with ``e_`` before the name.
C.update(e_cloak='#935fa5', e_cloak_lt='#ba8bd6', e_cloak_pk='#d39de6', e_cloak_cy='#9adbe9', e_cloak_sh='#4c2f69', e_gold='#fdcb62', e_star='#fbd23c', e_star_sh='#eeb02c',
         e_tunic='#78406f', e_tunic_sh='#5b3157', e_tunic_hem='#a75f9c', e_cuff='#b488c6', e_cuff_sh='#9068a6', e_button='#b173b3', e_cloth='#63375d', e_cloth_sh='#361d3a',
         e_hair='#84452f', e_hair_sh='#47221d', e_skin='#fdb984', e_skin_sh='#e08f66', e_nose='#8f4a2c', e_belt='#7a4731', e_belt_sh='#5c3324', e_boot='#93563a', e_boot_sh='#7a4530', e_sole='#4d2e37',
         e_iris='#1b78d0', e_iris_lt='#3db4ee', e_mouth='#7c2f2a')
for k in [k for k in C if k.startswith('e_') and k.endswith(('_sh', '_lt', '_pk', '_cy', '_hem'))]: SHADE[k] = 1.0
LINE, FINE, TRIM, CURL = 6.4, 3.4, 7.0, 4.4
S = lambda *q: [c(*p) for p in q]                    # straight lines through points


@dataclass(frozen=True)
class Shape:
    sleeve: float = 29;  cuff: float = 30;  forearm: float = 17;  wrist: float = 13.5;  hand: float = 1.55
    hip: float = 46;     knee: float = 35;  puff: float = 45;     hem: float = 31           # full trousers, gathered at the boot
    boot_cuff: float = 37; shaft: float = 26
    floor: float = 680;  sole: float = 19


@dataclass(frozen=True)
class Face:
    """What her face says. 0 is at rest; + is up, wide or happy."""
    eyes: float = 1.0
    look: float = 0
    brow: float = 0
    frown: float = 0
    mouth: float = 0
    smile: float = 0


FACES = dict(calm={}, happy=dict(eyes=.9, brow=4, smile=4, mouth=5), determined=dict(eyes=.76, frown=9, brow=-4, smile=-5), angry=dict(eyes=.74, frown=15, brow=-6, mouth=4, smile=-13), surprised=dict(eyes=1.25, brow=8, mouth=8, smile=-12),
             pained=dict(eyes=0, frown=9, brow=-6, mouth=6, smile=-13), worried=dict(eyes=1.05, frown=-10, brow=1, smile=-11), thinking=dict(eyes=.9, look=3, brow=4, smile=-1), sly=dict(eyes=.6, look=2, brow=2, frown=3, smile=3), asleep=dict(eyes=0, brow=1))


@dataclass(frozen=True)
class Eve:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    hood: bool = True        # False: the hood is down, on her shoulders
    cloak: bool = True         # False: no cloak, no capelet and no hood
    line: float = LINE
    fine: float = FINE

    def pen(self): return ClothPen(self)


class ClothPen(Pen):
    """The pen, with a ``bend`` for cloth: while it is set, each point of a shape goes through it."""
    PIECE = 46                                       # a longer straight edge gets points between its ends, so it can bend

    def __init__(self, a): super().__init__(a.line, a.fine); self.bend = None

    def through(self, pts, closed=True):
        if not self.bend: return pts
        out = []
        for k, a in enumerate(pts):
            out.append(self.bend(a)); b = pts[(k + 1) % len(pts)]
            if len(a) > 2 and len(b) > 2 and (closed or k < len(pts) - 1):
                n = int(math.dist(a[:2], b[:2]) // self.PIECE); out += [self.bend(lerp(a, b, i / (n + 1))) for i in range(1, n + 1)]
        return out

    def shape(self, pts, fill, *shades, line=True): super().shape(self.through(pts), fill, *[(self.through(q), k) for q, k in shades], line=line)
    def mark(self, pts, colour=INK, width=None): super().mark(self.through(pts, False), colour, width)


mirror = lambda m: lambda q: (2 * m - q[0], q[1]) + tuple(q[2:])
flip = lambda pts, m: [mirror(m)(q) for q in pts]

# ---- landmarks --------------------------------------------------------------------------------------------------------------------

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-74, 100), elbow=(-92, 186), wrist=(-110, 274)), dict(shoulder=(66, 100), elbow=(84, 186), wrist=(102, 274))), thumbs=(1, -1), rolls=(150, 210), sides=('left', 'right'),
        legs=(dict(hip=(-44, 296), knee=(-52, 428), ankle=(-60, 612), toe=(-110, -23)), dict(hip=(36, 296), knee=(44, 428), ankle=(52, 612), toe=(14, 104))),
        bodice=((-80, 68), (-72, 126), (-62, 176), (60, 176), (66, 126), (72, 68)), placket=(-4, 21), buttons=((8, 112), (8, 146)), belt=(-65, 63, 173, 198), buckle=(4, 186, 19, 17),
        pouch=((-63, 199), (-24, 202), (-38, 270), (-86, 267)), clasp=(-60, 233), star=(1, 56, 1.0), neck=(-15, 15), hips=(-86, 80)),
    quarter=dict(
        arms=(dict(shoulder=(-88, 100), elbow=(-91, 186), wrist=(-97, 274)), dict(shoulder=(40, 112), elbow=(57, 186), wrist=(76, 274))), thumbs=(1, -1), rolls=(165, 235), sides=('left', 'right'),
        legs=(dict(hip=(-54, 296), knee=(-74, 428), ankle=(-96, 612), toe=(-135, -24)), dict(hip=(18, 296), knee=(6, 428), ankle=(-8, 612), toe=(-40, 83))),
        bodice=((-92, 68), (-82, 126), (-69, 176), (38, 176), (38, 150), (47, 116), (44, 68)), placket=(8, 27), buttons=((18, 112), (15, 146)), belt=(-72, 40, 173, 198), buckle=(12, 186, 16, 17),
        pouch=((-56, 199), (-15, 202), (-28, 270), (-79, 267)), clasp=(-50, 233), star=(7, 57, 1.0), neck=(-28, -2), hips=(-103, 62)),
    side=dict(
        arms=(dict(shoulder=(-47, 104), elbow=(-44, 188), wrist=(-36, 274)), dict(shoulder=(-14, 106), elbow=(-12, 188), wrist=(-2, 272))), thumbs=(1, 1), rolls=(180, 330), sides=('left', 'right'),
        legs=(dict(hip=(-22, 296), knee=(-34, 428), ankle=(-66, 612), toe=(-109, 38)), dict(hip=(-21, 296), knee=(-31, 428), ankle=(-62, 612), toe=(-105, 42))),
        bodice=((-74, 70), (-68, 126), (-58, 176), (24, 176), (23, 148), (32, 108), (22, 72)), placket=None, buttons=(), belt=(-58, 28, 173, 198), buckle=(23, 186, 8.5, 17),
        pouch=((-20, 199), (15, 199), (17, 270), (-19, 270)), clasp=(-2, 233), star=(17, 58, .74), neck=(-24, 8), hips=(-66, 26)),
    back=dict(
        arms=(dict(shoulder=(72, 104), elbow=(92, 186), wrist=(106, 274)), dict(shoulder=(-66, 104), elbow=(-92, 186), wrist=(-108, 274))), thumbs=(-1, 1), rolls=(20, 340), sides=('left', 'right'),
        legs=(dict(hip=(38, 296), knee=(46, 428), ankle=(50, 612), toe=(21, 111)), dict(hip=(-42, 296), knee=(-50, 428), ankle=(-58, 612), toe=(-114, -23))),
        bodice=((-74, 70), (-68, 126), (-60, 176), (60, 176), (68, 126), (76, 70)), placket=None, buttons=(), belt=(-55, 56, 173, 198), buckle=None, pouch=None, clasp=None, star=None, neck=(-15, 15), hips=(-84, 82)))

# ---- cloth ------------------------------------------------------------------------------------------------------------------------


def cloth(p, outline, cells=(), trims=(), fill='e_cloak', trim=TRIM, line=True, gold='e_gold'):
    """A piece of the cloak: its colour, the coloured cells woven in it, and the gold trim, all inside its outline."""
    through = getattr(p, 'through', lambda pts, closed=True: pts)
    Pen.count += 1; k = f'k{Pen.count}'; d = smooth(through(outline)); p.out.append(f'<path d="{d}" fill="{C[fill]}"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})">')
    for pts, colour in cells: p.shape(pts, colour, line=False)
    for t in trims: p.out.append(f'<path d="{smooth(through(t, False), False)}" fill="none" stroke="{C[gold]}" stroke-width="{trim}" stroke-linejoin="miter"/>')
    p.out.append('</g>')
    if line: p.out.append(f'<path d="{d}" fill="none" stroke="{INK}" stroke-width="{LINE}"/>')


def both(piece, m):
    """The same piece on her other side, about the line x = ``m``."""
    out, cells, trims = piece; return flip(out, m), [(flip(q, m), k) for q, k in cells], [flip(t, m) for t in trims]


_wing = (S((-60, 40), (-92, 56), (-112, 110), (-137, 200), (-163, 310), (-187, 430), (-150, 471), (-153, 500), (-98, 535), (-10, 516), (-10, 40)),
         [(S((-168, 318), (-133, 370), (-190, 414)), 'e_cloak_pk'), (S((-190, 422), (-124, 374), (-146, 470)), 'e_cloak_cy'), (S((-154, 492), (-60, 392), (-60, 540), (-98, 535)), 'e_cloak_lt'), (S((-137, 200), (-120, 240), (-160, 300), (-170, 290)), 'e_cloak_lt')],
         [S((-120, 238), (-162, 304)), S((-100, 330), (-134, 372), (-187, 418)), S((-184, 428), (-147, 466), (-149, 495), (-98, 529), (-20, 505), (-10, 512)), S((-150, 492), (-70, 398))])
_fwrap = (S((-2, 66), (-60, 114)) + [(-104, 150), (-126, 180), c(-136, 208), (-137, 190), (-128, 152)] + S((-112, 112), (-98, 96)),
          [(S((-112, 112), (-100, 112), (-96, 142), (-130, 190)), 'e_cloak_lt'), (S((-92, 140), (-56, 96), (-66, 124)), 'e_cloak_lt')],
          [[c(-2, 71), (-55, 109), (-100, 144), (-122, 172), c(-133, 206)], S((-104, 108), (-98, 142)), S((-56, 92), (-67, 120))])
_fcape = (S((-6, 40), (-70, 30)) + [(-94, 44), (-105, 74), c(-122, 103), (-114, 111), c(-101, 114)] + S((-58, 88), (-6, 62)),
          [(S((-122, 108), (-58, 87), (-6, 66), (-6, 90), (-100, 120)), 'e_cloak_sh')], [S((-118, 102), (-60, 80), (-8, 58)), [c(-97, 53), (-72, 46), c(-16, 56)], S((-99, 92), (-88, 78), (-76, 86)), S((-62, 80), (-51, 64), (-42, 73))])

CLOAK = dict(
    front=[_wing, both(_wing, -10)],
    quarter=[(S((-60, 40), (-98, 56), (-126, 110), (-153, 240), (-179, 344), (-171, 374), (-191, 463), (-153, 494), (-156, 518), (-116, 536), (-50, 508), (18, 524), (63, 493), (65, 476), (99, 446), (88, 392), (79, 345), (60, 320), (40, 230), (50, 100), (40, 52)),
              [(S((-150, 200), (-128, 200), (-130, 268), (-182, 336)), 'e_cloak_lt'), (S((-174, 360), (-157, 356), (-148, 406), (-196, 460)), 'e_cloak_pk'), (S((-190, 462), (-148, 410), (-100, 352), (-100, 380), (-150, 486)), 'e_cloak_lt'),
               (S((60, 404), (92, 440), (60, 466)), 'e_cloak_cy'), (S((66, 400), (86, 366), (98, 436)), 'e_cloak_pk'), (S((-60, 220), (40, 220), (62, 330), (52, 430), (16, 492), (-48, 478), (-96, 352)), 'e_cloak_sh')],
              [S((-124, 190), (-133, 266)), S((-100, 246), (-155, 302), (-178, 342)), S((-160, 352), (-147, 406)),
               S((-90, 350), (-147, 408), (-187, 461), (-148, 490), (-151, 514), (-112, 530), (-50, 502), (16, 518), (57, 489), (58, 471), (94, 441), (63, 403), (79, 366), (74, 340))])],
    side=[(S((-40, 44), (-86, 52), (-106, 130), (-131, 250), (-151, 340), (-166, 430), (-179, 506), (-130, 549), (-118, 529), (-98, 526), (-90, 470)),
           [(S((-110, 440), (-90, 540), (-150, 540), (-176, 500)), 'e_cloak'), (S((-120, 510), (-90, 500), (-90, 540), (-120, 540)), 'e_cloak_sh')], [S((-60, 430), (-138, 460), (-173, 494), (-173, 504), (-130, 543), (-120, 520))]),
          (S((-40, 44), (-86, 52), (-106, 130), (-131, 250), (-151, 340), (-166, 430), (-179, 506), (-172, 496), (-138, 466), (-69, 440), (-75, 300), (-80, 190)),
           [(S((-160, 400), (-141, 462), (-184, 500)), 'e_cloak_cy'), (S((-140, 270), (-76, 208), (-72, 298), (-158, 384)), 'e_cloak_lt'), (S((-68, 366), (-64, 434), (-134, 458)), 'e_cloak_pk')],
           [S((-70, 208), (-128, 264), (-136, 292)), S((-68, 294), (-130, 350), (-158, 392)), S((-66, 358), (-108, 408), (-140, 460)), S((-62, 432), (-130, 458), (-176, 494))])],
    back=[(S((-84, 70), (-112, 108), (-136, 200), (-162, 310), (-181, 430), (-138, 474), (-143, 500), (-96, 534), (-62, 508), (0, 528), (62, 508), (96, 534), (140, 498), (134, 474), (176, 430), (158, 310), (133, 200), (114, 108), (86, 70)),
           [(S((-150, 210), (-54, 196), (-28, 282), (-128, 372), (-170, 330)), 'e_cloak_lt'), (S((150, 210), (58, 196), (36, 280), (124, 372), (168, 330)), 'e_cloak_lt'), (S((-22, 300), (5, 346), (30, 300), (78, 458), (0, 402), (-78, 458)), 'e_cloak_lt'),
            (S((-190, 422), (-127, 372), (-136, 474)), 'e_cloak_cy'), (S((190, 422), (123, 372), (132, 474)), 'e_cloak_cy'), (S((-127, 380), (-78, 460), (-141, 498)), 'e_cloak_pk'), (S((123, 380), (80, 458), (138, 496)), 'e_cloak_pk')],
           [S((-46, 100), (-55, 194), (-28, 281), (5, 345), (38, 278), (60, 196), (50, 100)), S((-28, 281), (-127, 374), (-186, 422)), S((37, 279), (123, 374), (182, 422)), S((-127, 374), (-78, 460)), S((123, 374), (80, 457)),
            S((-180, 428), (-134, 470), (-138, 497), (0, 402), (135, 495), (130, 470), (176, 428)), S((-139, 498), (-95, 528), (-61, 502), (0, 522), (61, 502), (95, 528), (136, 497))])])

WRAP = dict(
    front=[_fwrap, both(_fwrap, -6)],
    quarter=[([c(8, 66), (-28, 109), (-80, 137), (-124, 168), (-148, 194), c(-153, 243), (-159, 214), (-156, 178)] + S((-136, 116), (-120, 98)),
              [([c(-160, 206), (-122, 168), (-112, 176), (-128, 200), c(-150, 246)], 'e_cloak_sh'), (S((-136, 118), (-95, 110), (-122, 160), (-160, 196)), 'e_cloak_lt'), (S((-95, 116), (-82, 134), (-116, 152)), 'e_cloak_pk')],
              [[c(6, 68), (-28, 103), (-80, 130), (-124, 161), (-148, 188), c(-155, 214)], S((-122, 158), (-95, 110), (-78, 134), (-52, 92))]),
             ([c(10, 66), (40, 98), (54, 128), c(59, 166), (65, 158), (62, 118)] + S((56, 98), (28, 66)), [], [[c(12, 72), (40, 101), (53, 128), c(59, 160)]])],
    side=[([c(20, 66), (12, 100), (-18, 132), (-60, 158), (-98, 188), (-122, 222), c(-126, 254), (-132, 240), (-126, 198)] + S((-108, 128), (-86, 100)),
           [([c(-134, 236), (-100, 194), (-86, 188), (-100, 214), c(-124, 258)], 'e_cloak_sh'), (S((-106, 126), (-92, 176), (-140, 236)), 'e_cloak_lt'), (S((-88, 172), (-46, 104), (-56, 152)), 'e_cloak_lt')],
           [[c(16, 70), (6, 102), (-24, 131), (-90, 174), (-117, 204), c(-129, 240)], S((-100, 120), (-92, 176)), S((-42, 98), (-57, 150)), S((-6, 90), (-13, 118))])],
    back=[])

CAPELET = dict(
    front=[_fcape, both(_fcape, -2)],
    quarter=[([c(2, 44), (-34, 30), (-72, 23), (-100, 36), (-116, 58), (-126, 82), c(-144, 104), (-140, 112), c(-128, 119)] + S((-80, 96), (-40, 86), (2, 68)),
              [(S((-146, 110), (-80, 93), (-40, 84), (2, 70), (2, 100), (-130, 126)), 'e_cloak_sh')], [S((-142, 103), (-95, 90), (-45, 78), (0, 62)), [c(-118, 56), (-96, 42), (-70, 40), (-42, 46), c(-8, 58)], S((-108, 92), (-94, 75), (-80, 86)), S((-62, 82), (-47, 67), (-36, 76))]),
             ([c(14, 40), c(36, 34), (52, 46), (56, 66), c(67, 101), (64, 108), c(57, 110)] + S((14, 66),), [], [[c(18, 57), (44, 49), c(58, 56)], S((16, 60), (66, 102))])],
    side=[([c(12, 48), (-30, 34), (-62, 23), (-92, 34), (-104, 62), (-112, 86), c(-131, 124), (-127, 133), c(-112, 139)] + S((-88, 118), (-40, 98), (12, 72)),
           [(S((-134, 130), (-88, 115), (-40, 96), (12, 74), (12, 110), (-112, 146)), 'e_cloak_sh')], [S((-130, 124), (-90, 108), (-40, 90), (10, 66)), [c(-106, 68), (-82, 50), (-55, 44), (-28, 48), c(8, 60)], S((-90, 104), (-74, 82), (-57, 95)), S((-44, 90), (-30, 72), (-16, 80))])],
    back=[(S((-72, 26),) + [(-95, 50), c(-118, 101)] + S((-98, 114), (-68, 118), (5, 162), (76, 118), (100, 114)) + [c(120, 100), (96, 50), c(76, 26)], [(S((-122, 108), (-68, 116), (5, 158), (76, 116), (122, 106), (100, 130), (5, 175), (-100, 130)), 'e_cloak_sh')],
           [S((-116, 97), (-70, 110), (5, 152), (80, 111), (117, 97)), [c(-90, 48), (-66, 51), c(5, 92), (70, 52), c(92, 48)], S((-108, 94), (-79, 78), (-64, 110), (-33, 96), (-4, 144)), S((14, 144), (42, 95), (72, 110), (85, 80), (112, 96))])])

# ---- limbs ------------------------------------------------------------------------------------------------------------------------


def leg_widths(s, first):
    """The widths of the thigh and of the shin (``first``: the outside is on the left of the limb). They puff out under the knee."""
    k = s.knee; outer, inner = (s.hip, s.hip - 2, 38, k, k + 2, s.puff + 3, s.puff - 4, s.hem), (s.hip - 2, s.hip - 6, 36, k - 1, k, s.puff - 3, s.puff - 9, s.hem - 2)
    a, b = (outer, inner) if first else (inner, outer); return list(zip((0, .45, .8, 1), a[:4], b[:4])), list(zip((0, .2, .5, .82, 1), a[3:], b[3:]))


def leg_shapes(s, first, l1, l2):
    """The outlines of the thigh and of the shin of her trousers. The shin ends inside the boot."""
    thigh, shin = leg_widths(s, first); return segment(l1, thigh, 30, 24), segment(l2 * .55, shin, 24)


def shin_folds(l2, o):
    """The two folds under the knee. ``o``: the side of the shin that they start from."""
    return fold(-14, o, 0, 1.15), fold(l2 * .55 * .6, o, -14, 1.45)


def draw_boot(p, v, i, pitch=0):
    """The boot of leg ``i`` as she stands. ``pitch`` turns the foot at the ankle; the shaft stays with the shin."""
    s, J = v.s, v.rest_legs[i]; K, A = J['knee'], J['ankle']; x0, x1 = J['toe']; f, w = s.floor, s.shaft; top = f - s.sole; t = lerp(K, A, .72); x = A[0]
    g = math.radians(pitch); F = lambda q: (A[0] + (q[0] - A[0]) * math.cos(g) - (q[1] - A[1]) * math.sin(g), A[1] + (q[0] - A[0]) * math.sin(g) + (q[1] - A[1]) * math.cos(g)) + tuple(q[2:])
    side = v.name in ('quarter', 'side')
    if side:
        pts = [(x - w - 1, top - 58), (x - w - 8, top - 26), c(x0 + 3, top + 4), c(x1 - 4, top + 4), (x1 - 5, top - 18), (x1 - 20, top - 33), (x + w + 24, top - 37), (x + w + 6, top - 50)]
        toe = [c(x + 8, top + 6), (x + 18, top - 16), (x + 40, top - 28), (x1 - 26, top - 34), c(x1 + 8, top - 24), c(x1 + 8, top + 6)]
    elif v.name == 'front':
        pts = [(x - w - 1, top - 46), (x0 + 8, top - 26), c(x0 + 2, top + 4), c(x1 - 2, top + 4), (x1 - 8, top - 26), (x + w + 1, top - 46)]; toe = [c(x0, top + 6), (x0 + 12, top - 26), ((x0 + x1) / 2, top - 38), (x1 - 12, top - 26), c(x1, top + 6)]
    else:
        o = -1 if abs(x0 - x) > abs(x1 - x) else 1; far = x0 if o < 0 else x1; near = x1 if o < 0 else x0
        pts = [(x - w - 1, top - 56), (x0 + (4 if o < 0 else 2), top - 22), c(x0 + 2, top + 4), c(x1 - 2, top + 4), (x1 - (2 if o < 0 else 4), top - 22), (x + w + 1, top - 56)]; toe = [c(x - w + 1, top + 6), (x - w + 3, top - 28), (x, top - 46), (x + w - 3, top - 28), c(x + w - 1, top + 6)]
    p.shape([c(t[0] - w, t[1]), *map(F, pts), c(t[0] + w, t[1])], 'e_boot_sh', (list(map(F, toe)), 'e_boot')); m = lambda q, *a, **k: p.mark(list(map(F, q)), *a, **k)
    if side:
        m([(x + 10, top), (x + 20, top - 17), (x + 40, top - 28), (x1 - 34, top - 32)], width=FINE)
        m([(x + w + 2, top - 60), (x + 8, top - 52), (x - 2, top - 40), (x + 4, top - 32), (x + 16, top - 36), (x + w + 5, top - 42)], width=FINE * 1.25)
    elif v.name == 'front': m([(x0 + 12, top - 25), ((x0 + x1) / 2, top - 39), (x1 - 12, top - 25)], width=FINE * 1.2); m([(x - w, top - 48), (x, top - 62), (x + w, top - 48)], width=FINE * 1.2)
    else: m([(x - w + 2, top - 12), (x - w + 4, top - 30), (x, top - 46), (x + w - 4, top - 30), (x + w - 2, top - 12)], width=FINE)
    p.shape(list(map(F, [c(x0 - 1, top), c(x1 + 1, top), (x1 + 2, f - 6), c(x1 - 2, f), c(x0 + 2, f), (x0 - 2, f - 6)])), 'e_sole')
    u = lerp(K, A, .635); band(p, u, way(K, A), s.boot_cuff, 37, 'e_boot', 'e_boot_sh', r=9)


def draw_hand(p, thumb_side, size):
    """Her hand at rest, hanging from (0, 0): the fingers curl in a little and the thumb is in front of them."""
    k = size / 1.55; P = lambda x, y: (thumb_side * x * k, y * k)
    p.shape([c(*P(-13, -6)), P(-18, 14), P(-21, 34), P(-18, 50), P(-11, 64), P(-2, 75), P(6, 80), P(13, 78), P(13, 70), P(9, 60), P(10, 44), P(14, 24), c(*P(13, -6))], 'e_skin', ([c(*P(-40, 30)), P(-16, 50), P(-3, 68), c(*P(12, 92)), c(*P(-40, 92))], 'e_skin_sh'))
    p.mark([P(-10, 46), P(-5, 60), P(5, 72)], width=FINE * .9); p.mark([P(0, 46), P(3, 58), P(9, 66)], width=FINE * .9)
    p.shape([c(*P(5, 12)), P(18, 16), P(24, 30), P(26, 44), P(21, 51), P(15, 47), P(12, 36), c(*P(4, 30))], 'e_skin', line=False); p.mark([P(13, 6), P(19, 17), P(24, 30), P(26, 44), P(21, 51), P(15, 47), P(12, 36)], width=LINE)


def draw_forearm(p, s, n):
    f, w = s.forearm, s.wrist; p.shape([c(-w, n + 2), (-f - 1, n * .4), (-f, 0), (-f * .72, -13), (0, -f), (f * .72, -13), (f, 0), (f, n * .4), c(w, n + 2)], 'e_skin', (S((-40, -40), (40, -40), (40, 30), (-40, 24)), 'e_skin_sh'))
    p.shape(S((-w + 3.5, n - 8), (w - 3.5, n - 8), (w - 3.5, n + 10), (-w + 3.5, n + 10)), 'e_skin', line=False)


def draw_sleeve(p, s, n, raised=0):
    """``raised``: 1 when the arm is over her shoulder. The round top of the sleeve is then turned down, so it gets smaller."""
    w = s.sleeve; k = 1 - .8 * raised; p.shape([(-w * .72 * k, -22 * k), (0, -33 * k), (w * .74 * k, -22 * k), (w, 6), (w, n * .5), c(w - 1, n - 4), c(-w + 1, n - 4), (-w - 1, n * .5), (-w, 6)], 'e_tunic_sh'); p.mark([(-6, n * .56), (6, n * .66), (14, n * .8)], 'e_cloth_sh', FINE)


def draw_cuff(p, s, n):
    """The wide turned-up end of the sleeve."""
    band(p, (0, n + 9), 90, s.cuff, 36, 'e_cuff', 'e_cuff_sh', r=8)


# ---- body -------------------------------------------------------------------------------------------------------------------------


def draw_hips(p, v, ink=False, standing=True):
    x0, x1 = v.hips; m = (v.legs_rest_gap if hasattr(v, 'legs_rest_gap') else (v.rest_legs[0]['hip'][0] + v.rest_legs[1]['hip'][0]) / 2)
    p.shape([c(x0 + 14, 200), (x0 + 1, 280), (x0 + 8, 318), (m, 336), (x1 - 8, 318), (x1 - 1, 280), c(x1 - 14, 200)], 'e_cloth', line=ink)
    m = v.rest_legs[0]['hip'][0] + 45 if v.name == 'quarter' else m
    if not ink and standing and v.name != 'side': p.mark([(m, 290), (m - 1, 318), (m - (7 if v.name == 'quarter' else 1), 352)], width=LINE)


SKIRT = dict(
    front=[(S((-62, 190), (-72, 232), (-88, 303), (-46, 296), (7, 299), (8, 190)), S((-92, 295), (-46, 288), (3, 291), (3, 190))), (S((4, 190), (6, 287), (48, 291), (84, 300), (61, 190)), S((4, 280), (48, 284), (90, 293)))],
    quarter=[(S((-69, 190), (-76, 240), (-86, 302), (-32, 295), (9, 299), (11, 190)), S((-90, 294), (-32, 287), (5, 291), (6, 190))), (S((6, 190), (10, 286), (40, 288), (68, 281), (38, 190)), S((6, 279), (40, 281), (72, 273)))],
    side=[(S((-58, 190), (-70, 316), (-6, 299), (40, 291), (46, 284), (26, 190)), S((-74, 308), (-6, 291), (42, 282), (24, 190)))],
    back=[(S((-46, 190), (-84, 302), (-8, 298), (4, 294), (88, 298), (52, 190)), S((-88, 295), (4, 287), (92, 291)))])


def draw_skirt(p, v, k):
    """One panel of the tunic below the belt: 0 is on her near side."""
    if k < len(SKIRT[v.name]): pts, hem = SKIRT[v.name][k]; cloth(p, pts, trims=[hem], fill='e_tunic', trim=8, gold='e_tunic_hem')


def draw_tunic(p, v):
    draw_skirt(p, v, 1); draw_skirt(p, v, 0); draw_bodice(p, v)


def draw_bodice(p, v):
    """All of her chest, from one side to the other. An arm that hangs covers its sides, and an arm that goes up shows them."""
    b = v.bodice; n = len(b); x0, x1 = v.neck; pts = [c(*q) if k in (2, 3) else q for k, q in enumerate(b)] + [c(x1 + 12, 42), c(x0 - 12, 42)]       # her shoulders go down from her neck
    p.shape(pts, 'e_tunic', (S((b[0][0] - 9, 60), (b[1][0] + 7, 120), (b[2][0] + 5, 180), (-90, 190), (-90, 60)), 'e_tunic_sh'))
    if v.placket:
        for x in v.placket: p.mark([(x, 78), (x, 176)], width=FINE)
        for x, y in v.buttons: p.disc(x, y, 6.5, 7, 'e_button', FINE)


def draw_belt(p, v):
    x0, x1, y0, y1 = v.belt; p.shape(S((x0, y0), (x1, y0), (x1 + 1, y1), (x0 - 1, y1)), 'e_belt', (S((x0 - 9, y1 - 8), (x1 + 9, y1 - 8), (x1 + 9, y1 + 9), (x0 - 9, y1 + 9)), 'e_belt_sh'))
    if v.buckle:
        x, y, w, h = v.buckle; p.shape(rounded([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], 5), 'e_gold'); i = w - 9
        if i > 3: p.shape(S((x - i, y - h + 9), (x + i, y - h + 9), (x + i, y + h - 9), (x - i, y + h - 9)), 'e_belt')


def draw_pouch(p, v):
    if not v.pouch: return
    a, b, d, e = v.pouch; quad = lambda t0, t1, u0=0, u1=1: [lerp(lerp(a, b, u), lerp(e, d, u), t) for u, t in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))]
    p.shape(rounded(quad(0, 1), 9), 'e_boot', (S(*quad(-.1, 1.1, .82, 1.2)), 'e_boot_sh')); p.shape(rounded(quad(0, .5), 9), 'e_boot', (S(*quad(-.1, .7, .82, 1.2)), 'e_boot_sh')); x, y = v.clasp; p.shape(rounded([(x - 9, y - 9), (x + 9, y - 9), (x + 8, y + 9), (x - 10, y + 9)], 3), 'e_gold')


def draw_star(p, v):
    """The clasp of the cloak: a star with eight rays, the upright ones longer."""
    if not v.star: return
    x, y, w = v.star; ray = lambda k: 28 if k % 4 == 0 else 25 if k % 2 == 0 else 21; at = lambda g, r: (x + r * math.sin(g) * w, y - r * math.cos(g)); pts = []
    for k in range(8): g = math.radians(45 * k + 3); pts += [c(*at(g, ray(k))), c(*at(g + math.radians(22.5), 11.5))]
    p.out.append(f'<path d="{smooth(pts)}" fill="{INK}" stroke="{INK}" stroke-width="{LINE * 1.9:.1f}" stroke-linejoin="miter" stroke-miterlimit="{3 if w > .9 else 1.6}"/>'); p.shape(pts, 'e_star', ([c(*at(math.radians(60), 40)), c(x, y), c(*at(math.radians(240), 40)), c(*at(math.radians(150), 60))], 'e_star_sh'), line=False)


def draw_collar(p, v):
    """The collar of the tunic: two dark points under her hair, open at the throat."""
    if v.name == 'back': return
    x0, x1 = v.neck; m = (x0 + x1) / 2; side = v.name == 'side'
    p.shape(S((x0 - 4, 8), (x1 + 4, 8), (x1 + 6, 70), (x0 - 6, 70)), 'e_tunic_sh', line=False)
    p.shape(S((x0, 0), (x1, 0), (x1, 20), (m + 1, 46), (x0, 20)), 'e_skin', line=False)
    if not side: p.shape([c(x0 - 1, 14), (x0 - 16, 20), c(x0 - 18, 48), c(m, 52)], 'e_cloak')
    p.shape([c(x1 + 1, 14), (x1 + 16, 20), c(x1 + 18, 48), c(m + 2, 52)] if not side else [c(x1 + 1, 16), (x1 + 6, 24), c(x1 + 6, 50), c(x0, 52)], 'e_cloak')


def draw_neck(p, v):
    if v.name == 'back': return
    x0, x1 = v.neck; m = (x0 + x1) / 2; p.shape(S((x0, -30), (x0, 18), (m, 40), (x1, 18), (x1, -30)), 'e_skin', (S((x0 - 5, -30), (x0 - 5, 9), (m, 14), (x1 + 5, 10), (x1 + 5, -30)), 'e_skin_sh'), line=False)
    p.mark([(x0, -10), (x0, 16)], width=CURL); p.mark([(x1, -10), (x1, 16)], width=CURL)


# ---- head -------------------------------------------------------------------------------------------------------------------------

#: The hair behind her face and neck.
HAIR_BACK = dict(
    front=[(0, -112), (-60, -86), (-96, -44), (-92, -12), (-112, 2), (-116, 18), (-104, 33), (-84, 34), c(-72, 30), (-56, 38), (-36, 42), (-26, 34), c(-20, 20), c(20, 20), (26, 32), (40, 38), (60, 32), c(70, 28), (84, 33), (96, 20), (94, 0), (84, -14), (92, -44), (70, -84)],
    quarter=[(0, -112), (-60, -80), (-112, -42), (-118, -8), (-136, 14), (-140, 32), (-126, 45), (-104, 40), c(-92, 28), (-60, 30), (-34, 44), (-18, 38), c(-10, 14), c(4, 10), (10, 34), (28, 38), (46, 32), (54, 18), (69, 6), (69, -10), c(56, -25), (62, -38), (58, -50), c(47, -57), (58, -72), (59, -88), (44, -104)],
    side=[(20, -112), (-30, -70), (-92, -18), (-104, 4), (-98, 20), (-76, 24), (-48, 20), (-26, 36), (-6, 46), (8, 44), (22, 42), (28, 28), (22, 14), c(6, 4), (0, -30), (20, -60)],
    back=[(-84, -14), (-103, 6), (-101, 24), (-82, 35), c(-72, 32), (-52, 37), c(-30, 30), c(30, 30), (46, 38), c(62, 32), (84, 37), (102, 26), c(98, 6), (109, -10), (104, -26), (90, -34)])
#: The whole front of her head, as it is with no hair on it: her hair and hood lie over it, and may move. Not only the skin that shows.
FACE = dict(
    front=[(-47, -92), (-48, -66), (-47, -44), (-41, -24), (-25, -7), (2, 1), (28, -7), (44, -24), (50, -44), (51, -66), (50, -92), (27, -112), (4, -119), (-20, -112)],
    quarter=[(-43, -92), (-41, -66), (-45, -42), (-38, -22), (-20, -6), (5, 1), (20, -3), (30, -20), (36, -44), (31, -63), (32, -90), (22, -111), (3, -122), (-20, -112)],
    side=[(-46, -80), (-40, -112), (-16, -130), (10, -126), c(24, -112), (29, -94), (28, -66), (33, -55), (41, -43), (38, -36), c(36, -31), (36, -22), (31, -6), (22, -1), (6, -4), (-18, -16), (-36, -32), (-42, -54)])
FACE_LINE = 4.0
#: Her ears, under her hair: (x, y, half width, half height).
EARS = dict(front=((-51, -64, 8, 13), (54, -64, 8, 13)), quarter=((-46, -65, 9, 14),), side=((-30, -66, 11, 15),))
HOOD = dict(
    front=([c(-104, -2), (-120, -14), (-124, -28), (-114, -50), c(-91, -89), (-92, -106), (-78, -131), (-45, -160), (-12, -173), (18, -165), (48, -142), (66, -118), (80, -82), (100, -52), (106, -28), c(93, -2), (80, -13), (93, -36), (84, -62), (52, -92), c(5, -121), (-45, -86), (-92, -53), (-112, -32), (-108, -14)],
           [[c(-106, -8), (-118, -32), (-96, -58), (-48, -92), c(5, -126), (54, -98), (87, -67), (100, -36), c(82, -15)], [c(-112, -52), (-88, -76), (-58, -112), (-28, -142), (2, -155), (28, -146), (52, -130), c(68, -90)], S((-88, -78), (-63, -82), (-56, -112)), S((-48, -120), (-21, -121), (-13, -150)), S((14, -152), (32, -122), (54, -130))], [[(-78, -112), (-86, -98), (-88, -88)]]),
    quarter=([c(-136, 12), (-152, 2), (-157, -14), c(-147, -42), (-160, -58), (-163, -74), (-150, -101), (-125, -131), (-95, -154), (-60, -168), (-28, -170), (2, -162), (26, -146), (41, -129), (43, -114), c(39, -106), (34, -119), (18, -128), (-5, -120), (-60, -82), (-114, -43), (-134, -20), (-139, -4)],
             [[c(38, -106), (36, -124), (18, -134), (-8, -126), (-62, -88), (-115, -50), (-140, -24), c(-146, 6)], [c(36, -132), (10, -150), (-14, -158), (-42, -145), (-62, -125), (-92, -88), (-126, -58), c(-154, -28)], S((-14, -158), (-23, -124), (-62, -127), (-67, -87), (-96, -86), (-113, -48))], [[(-110, -114), (-124, -78), (-144, -44)]]),
    side=([c(-86, 32), (-112, 32), (-148, 16), (-158, -4), c(-148, -31), (-168, -52), (-172, -70), (-156, -105), (-122, -144), (-85, -163), (-50, -167), (-10, -160), (34, -141), (45, -130), (46, -118), c(40, -107), (36, -128), (20, -128), (0, -109), (-40, -64), (-84, -25), (-102, 0), (-103, 16)],
          [[c(-18, -160), (-45, -124), (-70, -84), (-106, -34), (-130, 0), (-124, 14), c(-90, 30)], [c(44, -126), (30, -135), (14, -131), (-4, -114), (-28, -88), (-62, -50), c(-92, -26)], [c(-20, -152), (14, -145), c(42, -131)], S((10, -146), (3, -122), (-44, -122), (-27, -86), (-68, -84), (-63, -47), (-104, -34))], [[(-108, -112), (-124, -78), (-146, -34)]]),
    back=([(10, -172), (-16, -165), (-50, -142), (-71, -114), (-84, -76), (-99, -52), (-112, -24), (-112, 4), c(-104, 18), (-60, 34), c(4, 52), (68, 34), c(110, 18), (117, 2), (115, -26), (104, -56), (86, -94), (63, -136), (36, -162)],
          [S((-112, 10), (-60, 26), (4, 44), (68, 26), (118, 10)), S((-104, 14), (-84, -22), (-58, 28), (-30, -8), (4, 42), (36, -8), (66, 28), (92, -22), (110, 14))], [[(-38, -106), (-16, -66), (8, -42), (24, -35), (42, -43), (58, -68), (66, -94)]]))


#: The gaps between the curls, where it is dark.
GAPS = dict(front=([(-36, -80), (-70, -56), (-94, -34), (-94, -20), (-74, -36), (-50, -50)], [(-20, -4), (-30, 8), (-28, 22), (-18, 30), (-14, 10)], [(-70, 8), (-82, 14), (-84, 28), (-70, 28)], [(20, -4), (30, 4), (46, 0), (50, 12), (30, 22), (18, 26)], [(48, -84), (70, -66), (86, -40), (80, -26), (62, -46), (50, -60)]),
            quarter=([(-36, -88), (-74, -60), (-108, -38), (-108, -24), (-78, -40), (-50, -54)], [(-70, -2), (-88, 10), (-90, 26), (-70, 28), (-66, 10)], [(0, 2), (20, -4), (38, 0), (32, 14), (16, 20), (4, 22)], [(32, -90), (46, -76), (42, -58), (34, -50)]),
            side=([(0, -100), (-40, -56), (-84, -20), (-76, -14), (-50, -34), (-14, -66)], [(-60, -10), (-74, 0), (-70, 16), (-48, 12), (-44, 2)], [(0, -10), (8, 2), (6, 18), (0, 20)]), back=())


def draw_hair(p, v):
    if v.name == 'back' and v.a.hood: return                 # the hood covers it
    fine, p.line = p.line, LINE; p.shape((HAIR_BACK if v.a.hood else HAIR_FULL)[v.name], 'e_hair', *[(q, 'e_hair_sh') for q in GAPS[v.name]]); p.line = fine


def ribbon(spine):
    """The outline of a curl along its spine: points of (x, y, half width). The ends are round."""
    q = [spine[0]] + list(spine) + [spine[-1]]; fine = []
    for a, b, d, e in zip(q, q[1:], q[2:], q[3:]):
        for k in range(4):
            t = k / 4; fine.append(tuple(.5 * (2 * y + (z - x) * t + (2 * x - 5 * y + 4 * z - w) * t * t + (3 * y - x - 3 * z + w) * t ** 3) for x, y, z, w in zip(a, b, d, e)))
    fine.append(spine[-1]); left, right = [], []
    for k, (x, y, w) in enumerate(fine):
        a, b = fine[max(0, k - 1)], fine[min(len(fine) - 1, k + 1)]; n = math.dist(a[:2], b[:2]) or 1; nx, ny = -(b[1] - a[1]) / n, (b[0] - a[0]) / n; left.append((x + nx * w, y + ny * w)); right.append((x - nx * w, y - ny * w))
    (x, y, w), (u, z, _) = fine[-1], fine[-2]; n = math.dist((x, y), (u, z)) or 1; return left[::2] + [(x + (x - u) / n * w, y + (y - z) / n * w)] + right[::-2]


def curls(p, spines):
    fine, p.line = p.line, CURL
    for q in spines: p.shape(ribbon(q), 'e_hair', (ribbon([(x - 5, y + 5, w) for x, y, w in q]), 'e_hair'))
    p.line = fine


_fl = [(0, -117, 2), (-28, -101, 7), (-46, -83, 10), (-56, -66, 13), (-69, -47, 13), (-74, -30, 12), (-57, -17, 12), (-41, -7, 12), (-37, 7, 11), (-52, 19, 12), (-52, 35, 9), (-39, 37, 5)]
_fo = [(-58, -84, 5), (-92, -60, 10), (-106, -36, 13), (-90, -16, 13), (-80, -2, 13), (-96, 12, 14), (-106, 27, 11), (-93, 33, 6)]
_fh = [(-78, -44, 5), (-88, -28, 11), *_fo[4:]]                       # with the hood up, the outer curl starts under its edge
_other = lambda q: [(4 - x, y + (2 if k % 2 else -2), w) for k, (x, y, w) in enumerate(q)]
#: The curls beside her face, from the parting down. Each is a ribbon.
LOCKS = dict(front=[_fl, _other(_fl)],
             quarter=[[(2, -119, 2), (-26, -103, 8), (-45, -84, 10), (-53, -66, 13), (-67, -47, 14), (-74, -30, 13), (-57, -16, 12), (-38, -7, 12), (-32, 7, 11), (-48, 20, 12), (-46, 37, 9), (-31, 38, 5)],
                      [(8, -121, 2), (32, -105, 8), (51, -88, 10), (48, -69, 9), (41, -54, 9), (56, -40, 10), (60, -24, 7)]],
             side=[[(22, -118, 2), (-2, -101, 8), (-20, -80, 13), (-26, -60, 15), (-41, -42, 15), (-48, -27, 14), (-33, -12, 13), (-15, -5, 12), (-8, 8, 11), (-25, 20, 12), (-20, 37, 9), (-5, 39, 5)], [(24, -115, 2), (41, -101, 7), (48, -84, 8), (40, -66, 4)]], back=[])
#: The curls behind those, at the ends of her hair.
ENDS = dict(front=[_fh, _other(_fh)],
            quarter=[[(-108, -44, 6), (-131, -20, 12), (-124, 4, 14), (-133, 22, 13), (-122, 39, 9), (-108, 36, 5)], [(-48, -82, 6), (-88, -60, 12), (-110, -34, 15), (-98, -10, 14), (-82, 3, 13), (-96, 20, 13), (-92, 37, 9), (-78, 36, 5)], [(42, -36, 7), (62, -18, 11), (54, 0, 12), (39, 11, 12), (45, 27, 10), (33, 37, 6), (22, 32, 4)]],
            side=[[(-52, -54, 6), (-86, -34, 13), (-96, -8, 14), (-78, 8, 13), (-86, 22, 9), (-70, 26, 6), (-58, 18, 5)], [(4, 2, 5), (17, 14, 9), (12, 30, 10), (20, 40, 6)]], back=[])
_cols = [(-98, -46, 1), (-72, -60, -1), (-40, -52, 1), (-6, -46, -1), (28, -52, 1), (62, -60, -1), (94, -46, 1)]
#: Without the hood: more curls from the crown.
CROWN = dict(front=[_fo, _other(_fo), [(-6, -126, 3), (-40, -118, 9), (-66, -96, 12), (-82, -68, 13), (-88, -44, 11)], [(10, -126, 3), (44, -118, 9), (70, -96, 12), (86, -68, 13), (92, -44, 11)]],
             quarter=[[(0, -128, 3), (-34, -124, 10), (-66, -106, 13), (-88, -78, 14), (-104, -48, 12)], [(-6, -122, 3), (-36, -106, 9), (-58, -82, 11), (-74, -56, 10)], [(10, -126, 2), (34, -114, 7), (52, -96, 8), (56, -78, 6)]],
             side=[[(16, -126, 3), (-16, -124, 10), (-50, -110, 14), (-74, -84, 15), (-90, -52, 13)], [(14, -120, 3), (-14, -106, 9), (-38, -82, 12), (-58, -54, 11)]],
             back=[[(4 + x * .25, -128 + abs(x) * .22, 2), (4 + x * .7, y - 26, 11), (x + 13 * o, y + 4, 15), (x - 11 * o, y + 30, 15), (x + 11 * o, y + 56, 14), (x - 6 * o, y + 76, 10), (x + 5 * o, y + 84, 5)] for x, y, o in sorted(_cols, key=lambda q: -abs(q[0]))])
HAIR_FULL = dict(
    front=[(5, -139), (-34, -137), (-66, -120), (-84, -92), c(-90, -78), (-110, -62), (-120, -38), c(-108, -14), (-120, 4), (-122, 24), (-106, 38), c(-86, 36), c(-68, 34), (-54, 44), (-36, 40), c(-20, 20), c(20, 20), (40, 40), (58, 44), c(72, 34), c(90, 36), (110, 38), (126, 24), (124, 4), c(112, -14), (124, -38), (114, -62), c(94, -78), (88, -92), (70, -120), (40, -137)],
    quarter=[(4, -138), (-34, -140), (-70, -127), (-94, -102), c(-104, -84), (-128, -62), (-140, -36), c(-140, -20), (-146, 2), c(-142, 14), (-146, 30), (-128, 46), c(-104, 42), (-64, 32), (-34, 42), (-18, 36), c(-10, 14), c(4, 10), (12, 34), (30, 38), (50, 28), (62, 8), (71, -8), (68, -26), (62, -40), c(54, -56), (64, -76), (62, -98), (46, -120), (26, -134)],
    side=[(26, -118), (12, -134), (-20, -143), (-58, -136), (-90, -112), (-107, -78), (-108, -48), (-104, -18), (-106, 6), (-94, 22), (-70, 26), (-44, 22), (-24, 40), (-4, 45), (8, 42), (22, 42), (27, 28), (22, 12), c(6, 4), (0, -30), (20, -60)],
    back=[(4, -142), (-38, -138), (-74, -116), (-96, -80), (-112, -44), (-120, -10), (-114, 18), (-96, 38), (-74, 32), (-52, 44), (-28, 36), (4, 48), (32, 36), (56, 44), (78, 32), (98, 38), (118, 18), (124, -10), (116, -44), (100, -80), (78, -116), (44, -138)])


def draw_curls(p, v):
    if v.name != 'back': curls(p, ENDS[v.name])


def draw_locks(p, v): curls(p, LOCKS.get(v.name, ()))


def draw_eye(p, x, y, w, h, look, rx, ry, face, wing):
    """A round white, a tall blue iris, and one thick lash line with a wing. ``wing`` is the side of its outer end."""
    look += face.look
    if face.eyes < .15: p.mark([(x - w, y + 2), (x - w * .3, y + 8), (x + w * .5, y + 8), (x + w, y + 2)], width=FINE * 1.6); return
    y += h * (1 - min(1, face.eyes)) * .3; h *= face.eyes; Pen.count += 1; k = f'ee{Pen.count}'; d = smooth([(x - w, y - 1), (x - w * .55, y - h * .8), (x + w * .1, y - h), (x + w * .72, y - h * .74), (x + w, y - 1), (x + w * .6, y + h * .8), (x, y + h), (x - w * .62, y + h * .74)])
    p.out.append(f'<path d="{d}" fill="#fffdf8"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})"><ellipse cx="{x + look:.1f}" cy="{y:.1f}" rx="{rx}" ry="{ry}" fill="{C["e_iris"]}"/><ellipse cx="{x + look:.1f}" cy="{y + ry * .5:.1f}" rx="{rx * .8:.1f}" ry="{ry * .5:.1f}" fill="{C["e_iris_lt"]}"/>'
                 f'<ellipse cx="{x + look + rx * .05:.1f}" cy="{y:.1f}" rx="{rx * .42:.1f}" ry="{ry * .46:.1f}" fill="{INK}"/><circle cx="{x + look + rx * .35:.1f}" cy="{y - ry * .42:.1f}" r="{rx * .26:.1f}" fill="#fff"/></g>')
    X = lambda u: x + u * w * wing; p.shape([c(X(1.42), y - h * .72), (X(1.12), y - h * .5), (X(1.02), y + h * .1), (X(.92), y - h * .5), (X(.45), y - h * .84), (X(-.35), y - h * .86), (X(-.95), y - h * .2), (X(-1.06), y - h * .5), (X(-.62), y - h * 1.22), (X(.2), y - h * 1.4), (X(.95), y - h * 1.08)], INK, line=False)
    p.mark([(X(.7), y - h * 1.6), (X(0), y - h * 1.82), (X(-.6), y - h * 1.6)], 'e_skin_sh', FINE * .7)


def draw_features(p, v):
    f = v.a.face; n = v.name

    def brow(outer, inner, h):
        (x0, y0), (x1, y1) = (outer[0], outer[1] - f.brow + f.frown * .4), (inner[0], inner[1] - f.brow + f.frown); mx, my = (x0 + x1) / 2, (y0 + y1) / 2
        o = 1 if x1 > x0 else -1; p.shape([c(x0, y0 + h * .15), (x0 + (x1 - x0) * .35, y0 + (y1 - y0) * .35 - h * .62), (x1 - o * 4, y1 - h * .62), (x1, y1 - h * .3), (x1 - o * .5, y1 + h * .3), (x1 - o * 4, y1 + h * .42), (mx, my + h * .2)], 'e_hair_sh', line=False)

    def mouth(a, m, b):
        a, b = (a[0], a[1] - f.smile * .6), (b[0], b[1] - f.smile * .6); m = (m[0], m[1] + f.smile * .2)
        if f.mouth > 1: p.shape([c(*a), m, c(*b), (b[0] - 3, b[1] + f.mouth), (m[0], m[1] + f.mouth * 1.5), (a[0] + 3, a[1] + f.mouth)], 'e_mouth', line=False)
        p.mark([a, ((a[0] * 2 + m[0]) / 3, a[1] + (m[1] - a[1]) * .62), m, ((b[0] * 2 + m[0]) / 3, b[1] + (m[1] - b[1]) * .62), b], 'e_mouth', FINE)
    if n == 'front':
        draw_eye(p, -23, -60, 14, 11, 3, 8.4, 10.5, f, -1); draw_eye(p, 26, -60, 14, 11, -4, 8.4, 10.5, f, 1); brow((-28, -86), (-7, -90), 11); brow((40, -86), (12, -90), 11); p.mark([(9, -43), (9, -39), (5, -38)], 'e_nose', FINE * 1.1); mouth((-15, -31), (2, -25.5), (18, -31))
    elif n == 'quarter':
        draw_eye(p, -18, -63, 14, 11.5, 5, 7.6, 11, f, -1); draw_eye(p, 19, -63, 7.2, 11, -1, 5, 10.5, f, 1); brow((-30, -90), (-3, -95), 11); brow((28, -93), (13, -96), 10); p.mark([(18, -48), (21, -44), (15, -39.5)], 'e_nose', FINE * 1.1); mouth((-10, -33), (6, -27.5), (19, -31))
    else: draw_eye(p, 11, -62, 10.5, 11, 6, 4.8, 10.5, f, -1); brow((9, -92), (24, -97), 10); mouth((17, -31), (25, -25.5), (36, -25))


def with_line(width):
    """For a ``draw_*``: its outlines have this width."""
    def wrap(draw):
        def go(p, *a):
            old, p.line = p.line, width
            try: draw(p, *a)
            finally: p.line = old
        return go
    return wrap


def draw_ears(p, v):
    for x, y, w, h in EARS.get(v.name, ()): p.shape([(x - w, y - h * .3), (x, y - h), (x + w, y - h * .3), (x + w * .6, y + h * .6), (x, y + h), (x - w * .6, y + h * .6)], 'e_skin'); p.mark([(x - w * .4, y - h * .3), (x, y), (x - w * .1, y + h * .4)], 'e_skin_sh', FINE * .8)


@with_line(FACE_LINE)
def draw_face(p, v): p.shape(FACE[v.name], 'e_skin', (S((-60, -130), (-60, -100), (4, -111), (60, -100), (60, -130)), 'e_skin_sh')); draw_features(p, v)


#: The inside of the hood, behind her hair.
LINING = dict(front=[c(5, -118), (60, -88), (100, -50), (103, -28), c(90, -2), (60, 0), (-60, 0), c(-102, -2), (-118, -18), (-118, -40), (-70, -84)], quarter=[c(38, -106), (40, -124), (20, -134), (-20, -120), (-90, -70), (-150, -24), (-152, 0), c(-132, 14), (-90, 10), (0, -80), (24, -96)],
              side=[c(38, -106), (42, -124), (20, -132), (-20, -100), (-90, -30), (-110, 10), c(-84, 34), (-60, 20), (0, -80), (24, -112)], back=None)


def draw_lining(p, v):
    if LINING[v.name]: p.shape(LINING[v.name], 'e_cloak_sh')


#: The hood when it is down: a soft roll of cloth behind her neck, as (outline, trims, folds).
DOWN = dict(
    front=([(-66, 46), (-74, 26), (-58, 6), (-34, 0), (36, 0), (62, 6), (78, 26), (70, 46), c(34, 40), c(-28, 40)], [[(-64, 40), (-62, 20), (-40, 10), (0, 8), (44, 10), (66, 20), (68, 40)]], []),
    quarter=([c(-6, 44), (-40, 46), (-86, 58), (-124, 56), (-142, 36), (-134, 12), (-106, -2), (-60, 0), c(-20, 10)], [[(-10, 36), (-60, 42), (-104, 46), (-128, 32), (-118, 14)]], [[(-110, 8), (-84, 22), (-56, 24)]]),
    side=([c(4, 44), (-34, 38), (-74, 52), (-112, 66), (-140, 50), (-144, 22), (-120, 0), (-70, -4), c(-20, 14)], [[(0, 36), (-50, 34), (-98, 50), (-126, 38), (-124, 18)]], [[(-116, 12), (-88, 28), (-58, 24)]]),
    back=([(-62, 24), (-78, 44), (-70, 74), (-38, 102), (4, 114), (46, 102), (78, 74), (86, 44), (70, 24), (4, 14)], [[(-70, 40), (-60, 70), (-32, 92), (4, 102), (40, 92), (68, 70), (78, 40)]], [[(-44, 44), (-22, 66), (4, 74), (30, 66), (52, 44)]]))


def draw_hood_down(p, v):
    pts, trims, creases = DOWN[v.name]; cloth(p, pts, trims=trims)
    for q in creases: draw_crease(p, q)


def draw_crease(p, q):
    """A fold: a line that is thick in the middle and thin at its ends."""
    a, b = [], []
    for k, (x, y) in enumerate(q):
        i, j = q[max(0, k - 1)], q[min(len(q) - 1, k + 1)]; n = math.dist(i, j); w = LINE * .62 * math.sin(math.pi * min(.96, (k + .12) / (len(q) - .76))); a.append((x - (j[1] - i[1]) / n * w, y + (j[0] - i[0]) / n * w)); b.append((x + (j[1] - i[1]) / n * w, y - (j[0] - i[0]) / n * w))
    p.shape([c(*a[0]), *a[1:-1], c(*a[-1]), *b[::-1][1:-1]], INK, line=False)


def draw_hood(p, v):
    pts, trims, creases = HOOD[v.name]; cloth(p, pts, trims=trims)
    for q in creases: draw_crease(p, q)


def draw_head(p, v):
    if v.a.hood: draw_lining(p, v)
    draw_hair(p, v)
    if not v.a.hood: curls(p, CROWN[v.name][:1 if v.name in ('quarter', 'side') else None])
    draw_curls(p, v)
    if v.name != 'back': draw_neck(p, v); v.name != 'side' and draw_ears(p, v); draw_face(p, v); v.name == 'side' and draw_ears(p, v)
    if not v.a.hood and v.name in ('quarter', 'side'): curls(p, CROWN[v.name][1:])
    draw_locks(p, v)
    if v.a.hood: draw_hood(p, v)
