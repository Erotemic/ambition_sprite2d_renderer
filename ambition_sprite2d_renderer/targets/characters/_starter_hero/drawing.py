"""The starter hero: a traveller in a short hooded tunic, with cream sleeves, dark trousers and brown boots.

Nobody of Ambition's cast is in this drawing. The hood gives a silhouette that shows which way the hero faces, and the sleeves are
lighter than the tunic, so an arm that crosses the body stays readable at 50 pixels.

Units: his chin is (0, 0), +y is down, the floor is ``Shape.floor``, and he faces +x. There is one view, three-quarter. Index 0 is
the near side. ``Shape``, ``Face`` and ``COLOURS`` hold what you change to change him; the ``draw_*`` functions read only those.

Local frames, as in ``_cast``: an upper arm, a forearm and a hand hang along +y from their joint; a thigh and a shin run along +x.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

from .._alice_v3.head import C, SHADE, OnFace
from .._cast.drawing import INK, Pen, c, rounded, segment, smooth

COLOURS = dict(
    tunic="#f2694a", tunic_sh="#cf4a37", tunic_lt="#ff9470",
    trim="#ffd98a",
    sleeve="#f8ecd4", sleeve_sh="#dcc6a2",
    trousers="#40507a", trousers_sh="#303d60",
    boot="#8a5534", boot_sh="#6b3f27", sole="#3d2a26",
    belt="#5b3a2c", brass="#ffcf5a",
    skin="#dfa375", skin_sh="#c1805a",
    hair="#43302f", inside="#8f2f31",
    white="#ffffff", steel="#dfe8f0", steel_sh="#a9b9c9", grip="#6b3f27",
)
C.update({f"sh_{k}": v for k, v in COLOURS.items()})
SHADE.update({f"sh_{k}": 1.0 for k in COLOURS})


@dataclass(frozen=True)
class Shape:
    floor: float = 372
    # the hood
    hood: float = 1.0              # + is a larger hood
    tip: float = 58                # how far the point of the hood goes back
    # the head
    eye: float = 1.0               # the size of the eyes
    eye_y: float = -43             # + is lower
    nose: float = 6                # how far the nose comes out
    # the arms: half widths
    shoulder: float = 19;  elbow: float = 16;  cuff: float = 17.5;  hand: float = 1.0
    # the legs: half widths
    thigh: float = 23;  knee: float = 18.5;  ankle: float = 16
    boot_top: float = 40           # how high the boot is above the floor of the foot
    toe: float = 27                # how high the toe of the boot is
    sole: float = 9
    belt: float = 9                # half its height
    trim: float = 10               # how high the light edge of the cloth is
    # the sword
    blade: float = 128;  blade_width: float = 11


@dataclass(frozen=True)
class Face:
    """What the face says. The default is calm."""
    brow: float = 0                # the brows go up
    frown: float = 0               # their inner ends go down
    eyes: float = 1.0              # how open the eyes are. 0 is shut
    mouth: float = 0               # how open the mouth is
    smile: float = 2               # the corners go up. Less than 0: down
    wide: float = 9                # half the width of the mouth


FACES = dict(
    calm=dict(),
    set=dict(frown=5, brow=1, smile=-1),
    effort=dict(frown=8, brow=2, mouth=7, smile=0, wide=8),
    lifted=dict(brow=4, mouth=4, smile=3),
    hurt=dict(frown=-6, brow=3, eyes=.12, mouth=8, smile=-3, wide=9),
    out=dict(brow=-1, eyes=0, smile=-2, wide=7),
)


@dataclass(frozen=True)
class Hero:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    sheathed: bool = True          # the sword is in the scabbard
    line: float = 7.0
    fine: float = 4.0


#: ``toe`` is how far the heel and the toe are from the middle of the body, on the floor.
VIEWS = dict(quarter=dict(
    arms=(dict(shoulder=(-37, 45), elbow=(-52, 98), wrist=(-41, 148)), dict(shoulder=(33, 46), elbow=(46, 97), wrist=(50, 146))),
    legs=(dict(hip=(-19, 192), knee=(-19, 264), ankle=(-25, 336), toe=(-49, 18)), dict(hip=(17, 192), knee=(22, 263), ankle=(20, 334), toe=(-3, 63))),
    waist=(0, 150),
))
#: With both hands on a wall or an edge he is turned to it: his two shoulders are over each other.
VIEWS["side"] = dict(VIEWS["quarter"], arms=(dict(shoulder=(6, 46), elbow=(-6, 98), wrist=(4, 148)), dict(shoulder=(24, 45), elbow=(34, 96), wrist=(40, 145))))
#: A swing leaves at most this much of its path in the air, in degrees.
SMEAR = 95
NECK = (-4, 2)


# ---- the head --------------------------------------------------------------------------------------------------------------------

FACE = [c(-22, -84), (-26, -52), (-20, -22), (-4, -4), (14, 2), (32, -4), (44, -20), (49, -44), (47, -66), c(42, -86)]


def draw_tip(p, s):
    """The point of the hood. It swings about the back of the head."""
    n = s.tip
    p.shape([c(-20, -112), (-48, -104), (-52 - n * .55, -84), c(-50 - n, -50), (-58 - n * .3, -56), (-52, -44), c(-28, -40)], "sh_tunic",
            ([c(-20, -70), (-50, -72), (-60 - n * .6, -62), c(-60 - n, -40), c(-20, -20)], "sh_tunic_sh"))


def draw_hood_back(p, s):
    """The inside of the hood, behind the face."""
    k = s.hood
    p.shape([(52 * k, -64), (44 * k, -100), (14, -116 * k), (-24, -100), (-34, -56), (-22, -14), (10, 8), (40, -2), (52 * k, -30)], "sh_inside")


def draw_face(p, s, f):
    p.shape(FACE, "sh_skin", ([c(-30, -90), c(-26, -40), (-16, -34), (-8, -58), c(8, -72), c(50, -72), c(50, -92)], "sh_skin_sh"), line=False)
    with OnFace(p, FACE):
        y = s.eye_y
        for x, w, near in ((8, 6.6, 1), (35, 5.4, -1)):
            w, h = w * s.eye, 11.5 * s.eye * f.eyes
            if f.eyes < .3: p.mark([(x - w - 2, y - 1), (x, y + 3), (x + w + 2, y - 1)], width=p.fine)
            else:
                p.disc(x, y, w, h, INK); p.disc(x + 1.8, y - h * .42, 2.3, 3.0, "sh_white")
            inner, outer = y - 19 - f.brow + f.frown, y - 20 - f.brow - f.frown * .4; a, b = (x - 9, outer), (x + 9, inner)
            if near < 0: a, b = (x - 8, inner), (x + 7, outer)
            p.mark([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 2.5), b], "sh_hair", width=p.fine * 1.35)
        p.mark([(24, y + 7), (24 + s.nose, y + 15), (23, y + 17)], "sh_skin_sh", width=p.fine)
        my, x, w = y + 28, 21, f.wide
        if f.mouth: p.shape([(x - w, my - f.smile * .5), (x, my - 1.5), (x + w * .9, my - f.smile * .5), (x + w * .5, my + f.mouth), (x - w * .5, my + f.mouth)], "sh_inside", line=False)
        p.mark([(x - w, my - f.smile), (x, my + f.smile * .7), (x + w * .9, my - f.smile)], width=p.fine)


def draw_fringe(p, s):
    """Dark hair that shows under the edge of the hood."""
    p.shape([c(-30, -96), c(-27, -56), (-20, -52), c(-17, -66), (-4, -64), c(2, -76), (14, -67), c(22, -78), (34, -70), c(44, -80), (52, -66), c(54, -96)], "sh_hair", line=False)


def draw_hood(p, s):
    """The hood round the face: a ring that is open under the chin, where the cowl covers it. Its light edge is the trim of the cloth."""
    k, t = s.hood, s.trim * .8
    outer = [c(10, 26), (-22, 14), (-46, -6), (-58 * k, -40), (-56 * k, -78), (-34, -108 * k), (4, -121 * k), (42, -113 * k), (66 * k, -86), (71 * k, -48), (62, -12), (42, 10), c(12, 26)]
    seam = lambda e: [(38 - e * .5, 2 + e), (49 + e * .4, -18), (53 + e * .5, -46), (49 + e * .5, -76 - e * .3), (36, -97 - e), (10, -98 - e), (-14 - e * .8, -84 - e * .5), (-23 - e, -54), (-19 - e, -22), (-4 - e * .3, -2 + e)]
    whole = outer + [c(14, 8), *seam(0), c(12, 8)]
    p.shape(whole, "sh_tunic",
            ([c(20, 40), (-14, 8), (-40, -20), (-44, -44), c(-90, -40), c(-70, 40)], "sh_tunic_sh"),
            ([(-32, -96), (-4, -115), (24, -112), (4, -107), (-20, -92)], "sh_tunic_lt"), line=False)
    p.shape([c(16, 8), *seam(0), c(12, 8), c(12, 8 + t), *reversed(seam(t)), c(16, 8 + t)], "sh_trim", line=False)
    for q in (seam(0), seam(t)): p.mark(q, width=p.fine)
    p.mark(outer, width=p.line)


# ---- the body --------------------------------------------------------------------------------------------------------------------


def draw_torso(p, s):
    p.shape([c(-38, 18), (-49, 44), (-44, 96), c(-37, 152), c(39, 152), (45, 100), (47, 50), c(34, 18)], "sh_tunic",
            ([c(-60, 10), c(-30, 60), (-27, 110), c(-20, 160), c(-60, 160)], "sh_tunic_sh"))


def draw_skirt(p, s, near, far):
    """The tunic below the belt. ``near`` and ``far`` are how far the two knees push its edge, forward is +."""
    a, b, t = near * 26, far * 26, s.trim
    hem = [c(50 + max(b, 0) + max(a, 0) * .5, 214 - abs(b) * .5), (24 + (a + b) * .4, 223), (-14 + a * .6, 224), c(-50 + min(a, 0) + min(b, 0) * .5, 214 - abs(min(a, b, 0)) * .5)]
    p.shape([c(-37, 146), *reversed(hem), c(39, 146)], "sh_tunic", ([c(-60, 140), c(-20, 150), (-24, 190), c(-26 + a * .4, 240), c(-110, 240)], "sh_tunic_sh"),
            (hem + [(q[0] * 1.02, q[1] - t) + ((True,) if len(q) > 2 else ()) for q in reversed(hem)], "sh_trim"))
    p.mark([(q[0] * .98, q[1] - t) for q in hem], width=p.fine * .8)


def draw_belt(p, s):
    h = s.belt; y = 150
    p.shape([c(-40, y - h), (0, y - h + 4), c(42, y - h), c(43, y + h), (0, y + h + 4), c(-41, y + h)], "sh_belt")
    p.shape(rounded([(6, y - h - 1), (28, y - h - 2), (29, y + h + 5), (7, y + h + 6)], 4), "sh_brass")


def draw_cowl(p, s):
    """The part of the hood that lies on the shoulders."""
    low = [c(50, 40), (28, 58), (-4, 62), (-34, 58), c(-59, 40)]; t = s.trim
    p.shape([c(-36, 2), (-52, 18), *reversed(low), (45, 18), c(30, 0), (18, 10), (-8, 14)], "sh_tunic",
            ([c(-70, 0), c(-40, 18), (-30, 34), c(-26, 70), c(-70, 70)], "sh_tunic_sh"),
            (low + [(q[0], q[1] - t) + ((True,) if len(q) > 2 else ()) for q in reversed(low)], "sh_trim"))
    p.mark([(q[0], q[1] - t) for q in low], width=p.fine * .8)


# ---- the limbs --------------------------------------------------------------------------------------------------------------------


def upper_arm(s, n): return [(-y, x) for x, y in segment(n, [(0, s.shoulder, s.shoulder), (1, s.elbow, s.elbow)], 12, s.elbow * .8)]


def forearm(s, n): return [(-y, x, True) if x == n else (-y, x) for x, y in segment(n, [(0, s.elbow, s.elbow), (.5, s.elbow, s.elbow), (1, s.cuff, s.cuff)], s.elbow * .8)]


def draw_upper_arm(p, s, n):
    p.shape(upper_arm(s, n), "sh_sleeve", ([c(-40, 0), c(-s.elbow * .35, 14), (-s.elbow * .3, n), c(-40, n + 20)], "sh_sleeve_sh"), line=False)


def draw_forearm(p, s, n):
    p.shape(forearm(s, n), "sh_sleeve", ([c(-40, -20), (-s.elbow * .3, 0), c(-s.cuff * .35, n + 4), c(-40, n + 4)], "sh_sleeve_sh"), line=False)
    p.mark([(-s.cuff, n - 11), (0, n - 8), (s.cuff, n - 11)], width=p.fine * .8)


def draw_hand(p, s, hold):
    """A bare hand that hangs from the wrist. ``fist``: the fingers are round something, and their knuckles show. ``open``: a flat hand."""
    k = s.hand; P = lambda *q: [(c if len(z) > 2 else lambda *w: w)(z[0] * k, z[1] * k) for z in q]
    if hold == "open":
        p.shape(P((-13, -6, 1), (-16, 12), (-13, 32), (-4, 42), (8, 40), (13, 26), (14, 18, 1), (23, 22), (26, 14), (18, 2), (13, -6, 1)), "sh_skin", (P((-30, -10, 1), (-7, 10), (-6, 50, 1), (-30, 50, 1)), "sh_skin_sh")); return
    p.shape(P((-13, -6, 1), (-19, 8), (-18, 24), (-6, 33), (10, 31), (19, 20), (18, 5), (13, -6, 1)), "sh_skin", (P((-30, -10, 1), (-8, 6), (-5, 40, 1), (-30, 40, 1)), "sh_skin_sh"))
    if hold == "fist":
        for y in (10, 18): p.mark(P((4, y), (17, y - 1)), width=p.fine * .8)
    else: p.mark(P((12, 6), (6, 14), (9, 22)), width=p.fine * .8)


def thigh(s, n): return segment(n, [(0, s.thigh, s.thigh), (.5, s.thigh - 1, s.thigh - 1), (1, s.knee, s.knee)], 14, s.knee * .8)


def shin(s, n): return segment(n, [(0, s.knee, s.knee), (.3, s.knee, s.knee), (.6, s.knee - 1, s.knee - 1), (1, s.ankle, s.ankle)], s.knee * .8)


def draw_boot(p, v, i, pitch=0):
    """The boot of leg ``i``, where he stands. It has a turned top and a dark sole."""
    s, J = v.s, v.rest_legs[i]; A = J["ankle"]; h, t = J["toe"]; f = s.floor; top = f - s.boot_top - 16; w = s.ankle + 4; x = A[0]
    p.shape([c(x - w, top + 6), (h, f - 26), c(h - 1, f - s.sole), c(t - 2, f - s.sole), (t - 1, f - s.toe * .8), (t - 14, f - s.toe - 3), (x + w - 2, f - s.toe - 10), c(x + w, top + 6)], "sh_boot",
            ([c(h - 20, top), c(x - w * .3, top), (x - w * .35, f - 30), c(x + 4, f), c(h - 20, f)], "sh_boot_sh"))
    p.shape(rounded([(h - 3, f - s.sole - 1), (t + 1, f - s.sole - 1), (t + 1, f - p.line / 2), (h - 3, f - p.line / 2)], 4), "sh_sole")
    p.shape(rounded([(x - w - 4, top - 5), (x + w + 4, top - 5), (x + w + 3, top + 10), (x - w - 3, top + 10)], 5), "sh_boot", ([c(x - 60, top - 20), c(x - w * .3, top - 20), c(x - w * .3, top + 30), c(x - 60, top + 30)], "sh_boot_sh"))


# ---- the sword --------------------------------------------------------------------------------------------------------------------


def draw_sword(p, s):
    """A plain short sword along +x. The middle of the fist is at (0, 0)."""
    n, w = s.blade, s.blade_width
    p.shape([c(18, -w), c(n - 20, -w), (n - 6, -w * .5), c(n + 8, 0), (n - 6, w * .5), c(n - 20, w), c(18, w)], "sh_steel", ([c(0, 0), c(n + 20, 0), c(n + 20, 40), c(0, 40)], "sh_steel_sh"))
    p.shape(rounded([(-22, -6), (16, -6), (16, 6), (-22, 6)], 3), "sh_grip"); p.disc(-25, 0, 8, 8, "sh_brass", p.line * .8)
    p.shape(rounded([(13, -23), (23, -23), (23, 23), (13, 23)], 4), "sh_brass")


def draw_scabbard(p, s, full):
    """The scabbard hangs from the belt behind him, with the hilt in it when he does not hold the sword."""
    n = 98
    if full:
        p.shape(rounded([(-26, -6), (0, -6), (0, 6), (-26, 6)], 3), "sh_grip"); p.disc(-29, 0, 8, 8, "sh_brass", p.line * .8); p.shape(rounded([(-8, -20), (2, -20), (2, 20), (-8, 20)], 4), "sh_brass")
    p.shape([c(0, -12), c(n - 12, -10), (n, 0), c(n - 12, 10), c(0, 12)], "sh_belt", ([c(n - 26, -30), c(n + 10, -30), c(n + 10, 30), c(n - 26, 30)], "sh_brass"), ([c(0, -30), c(9, -30), c(9, 30), c(0, 30)], "sh_brass"))


def draw_smear(p, s, sweep):
    """The path of the blade in one swing: a flat crescent, from ``sweep[0]`` to ``sweep[1]`` degrees about the fist. It ends at the blade."""
    a, b = sweep; r = s.blade * 1.02; at = lambda g, q: (q * math.cos(math.radians(g)), q * math.sin(math.radians(g))); n = 9
    out = [at(a + (b - a) * i / n, r) for i in range(n + 1)]; back = [at(b + (a - b) * i / n, r * (.42 + .56 * (i / n) ** .8)) for i in range(n + 1)]
    p.shape([c(*out[0]), *out[1:-1], c(*out[-1]), c(*back[0]), *back[1:-1]], "sh_white", line=False)
    mid = [at(b + (a - b) * i / n, r * (.72 + .27 * (i / n) ** .8)) for i in range(n + 1)]
    p.shape([c(*out[0]), *out[1:-1], c(*out[-1]), c(*mid[0]), *mid[1:-1]], "sh_trim", line=False)


__all__ = ["COLOURS", "FACES", "Face", "Hero", "NECK", "Pen", "Shape", "VIEWS"]
