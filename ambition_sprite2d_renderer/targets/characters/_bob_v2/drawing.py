"""Bob: the clean base sprite, in four views. What he equips (``items.py``) is NOT here: it goes in layers on top.

Units: pixels of his turnaround. The bottom of the beard is (0, 0), +y is down, the floor is 667, and he faces +x in the
three-quarter and side views. Index 0 is his right side (the satchel side), which is near us; 1 is far.
``Shape`` holds what you change to change him. ``VIEWS`` says where his landmarks are. Each ``draw_*`` makes one thing.
"""
import math
from dataclasses import dataclass, field

from .._alice_v3 import hands
from .._alice_v3.body import rounded
from .._alice_v3.head import C, INK, SHADE, Pen, c, smooth

# His colours are in the palette that the pen reads, with ``b_`` before the name.
C.update(b_hair='#5c382b', b_hair_sh='#3f251f', b_beard='#3c2520', b_beard_sh='#291816', b_skin='#d98540', b_skin_sh='#b96a2e', b_lip='#e09a5c', b_mouth='#5b1d1c',
         b_strap='#eb9d23', b_strap_sh='#c47a14', b_lens='#6fd3fb', b_lens_sh='#35b8f0', b_lens_lt='#d8f6ff', b_scarf='#fde3ba', b_scarf_sh='#f0c795', b_zig='#3f5bae',
         b_shirt='#2f468f', b_shirt_sh='#25366f', b_roll='#949fe0', b_roll_sh='#7680c6', b_vest='#f0a02f', b_vest_sh='#d58620', b_belt='#5c3626', b_belt_sh='#45271b', b_gold='#f3a91e',
         b_bag='#814a29', b_bag_sh='#66381f', b_glove='#7c4626', b_glove_sh='#61351c', b_cloth='#705566', b_cloth_sh='#4e3a4a', b_boot='#a2592a', b_boot_sh='#83441f', b_boot_lt='#bf6d35', b_sole='#4a3339')
for k in [k for k in C if k.startswith('b_') and k.endswith(('_sh', '_lt'))]: SHADE[k] = 1.0
LINE, FINE = 6.4, 3.4


@dataclass(frozen=True)
class Shape:
    sleeve: float = 38;  roll: float = 41;  forearm: float = 30;  wrist: float = 25;  glove_cuff: float = 30;  hand: float = 1.95
    hip: float = 47;     knee: float = 37;  puff: float = 49;     hem: float = 38      # the trousers pinch at the knee and puff out below it
    boot_cuff: float = 44; shaft: float = 32
    floor: float = 667;  sole: float = 20


@dataclass(frozen=True)
class Face:
    """What his face says. 0 is at rest; + is up, wide or happy."""
    eyes: float = 1.0        # how open: 0 is closed
    look: float = 0          # where the iris goes, + is forward
    brow: float = 0          # the brows go up
    frown: float = 0         # the inner ends of the brows go down (+, angry) or up (-, worried)
    mouth: float = 0         # how open
    smile: float = 0         # the corners go up


FACES = dict(calm={}, happy=dict(eyes=.85, brow=3, smile=4, mouth=3), determined=dict(eyes=.8, frown=5, brow=-2), angry=dict(eyes=.85, frown=9, brow=-3, mouth=6),
             surprised=dict(eyes=1.25, brow=9, mouth=9), pained=dict(eyes=.28, frown=-6, brow=-1, mouth=5, smile=-3), worried=dict(eyes=1.05, frown=-7, brow=4, smile=-2),
             thinking=dict(eyes=.85, look=2.5, brow=4, frown=-2), asleep=dict(eyes=0, brow=1), strain=dict(eyes=.4, frown=7, brow=-3, mouth=4, smile=-2))


@dataclass(frozen=True)
class Bob:
    face: Face = field(default_factory=Face)
    shape: Shape = field(default_factory=Shape)
    line: float = LINE
    fine: float = FINE


def way(a, b): return math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
def lerp(a, b, k): return a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k


def limb(joints, stations, start=True, end=True):
    """The outline of a limb along its joints. A station is (how far along, from 0 to 1 for each segment; width on the left; on the right)."""
    left, right = [], []
    for u, a, b in stations:
        i = min(int(u), len(joints) - 2); p, q = joints[i], joints[i + 1]; x, y = lerp(p, q, u - i); n = math.dist(p, q); nx, ny = -(q[1] - p[1]) / n, (q[0] - p[0]) / n
        if 0 < i and u == i:                       # at a joint: between the two directions
            o = joints[i - 1]; m = math.dist(o, p); nx, ny = nx - (p[1] - o[1]) / m, ny + (p[0] - o[0]) / m; k = math.hypot(nx, ny); nx, ny = nx / k, ny / k
        left.append((x + nx * a, y + ny * a)); right.append((x - nx * b, y - ny * b))
    pts = left + right[::-1]; n = len(left)
    for on, ks in ((start, (0, -1)), (end, (n - 1, n))):
        if on:
            for k in ks: pts[k] = c(*pts[k])
    return pts


def band(p, at, angle, half, height, fill, sh, *, r=7, marks=()):
    """A turned-back cuff: a rounded box across a limb. ``angle`` is the way of the limb."""
    g = math.radians(angle); P = lambda along, across: (at[0] + along * math.cos(g) - across * math.sin(g), at[1] + along * math.sin(g) + across * math.cos(g)); h, w = height / 2, half
    pts = rounded([P(-h, -w), P(-h, w), P(h, w + 1.5), P(h, -w - 1.5)], r)
    p.shape(pts, fill, ([c(*P(h * .35, -w * 2)), P(h * .5, 0), c(*P(h * .35, w * 2)), c(*P(h * 3, w * 2)), c(*P(h * 3, -w * 2))], sh))
    for m in marks: p.mark([P(*q) for q in m], sh, FINE)


# ---- landmarks --------------------------------------------------------------------------------------------------------------------

VIEWS = dict(
    front=dict(
        arms=(dict(shoulder=(-100, 66), elbow=(-122, 162), wrist=(-148, 252)), dict(shoulder=(82, 66), elbow=(104, 162), wrist=(128, 252))),
        thumbs=(1, -1), rolls=(150, 210), sides=('left', 'right'),
        legs=(dict(hip=(-52, 238), knee=(-57, 392), ankle=(-68, 590), toe=(-124, -31)), dict(hip=(36, 238), knee=(42, 392), ankle=(54, 590), toe=(17, 110))),
        body=((-84, 22), (-79, 66), (-78, 120), (-82, 206), (75, 206), (68, 120), (69, 66), (74, 22)), placket=(-26, 28), buttons=((7, 142), (7, 180)),
        belt=(-82, 75, 206, 238), buckle=(14, 222, 21, 17), fly=(-3, 292), pelvis=((-98, 236), (78, 236)),
        strap=((62, 28), (-70, 212)), bag=((-97, 200), (-42, 203), (-48, 297), (-116, 291)), bag_flap=(-90, 246)),
    quarter=dict(
        arms=(dict(shoulder=(-100, 68), elbow=(-104, 164), wrist=(-110, 254)), dict(shoulder=(62, 74), elbow=(76, 160), wrist=(92, 250))),
        thumbs=(1, -1), rolls=(165, 235), sides=('left', 'right'),
        legs=(dict(hip=(-52, 238), knee=(-66, 392), ankle=(-92, 590), toe=(-136, -12)), dict(hip=(26, 238), knee=(18, 392), ankle=(12, 590), toe=(-20, 108))),
        body=((-86, 24), (-66, 60), (-62, 120), (-76, 206), (61, 206), (56, 120), (56, 70), (52, 26)), placket=(8, 44), buttons=((31, 142), (32, 180)),
        belt=(-74, 62, 206, 238), buckle=(37, 221, 16, 16), fly=(12, 284), pelvis=((-96, 236), (66, 236)),
        strap=((46, 44), (-44, 208)), bag=((-81, 199), (-10, 201), (-18, 297), (-88, 289)), bag_flap=(-62, 246)),
    side=dict(
        arms=(dict(shoulder=(-42, 70), elbow=(-44, 164), wrist=(-32, 254)), dict(shoulder=(-14, 72), elbow=(-14, 164), wrist=(-2, 252))),
        thumbs=(1, 1), rolls=(180, 330), sides=('left', 'right'),
        legs=(dict(hip=(-19, 238), knee=(-36, 392), ankle=(-58, 590), toe=(-100, 56)), dict(hip=(-18, 238), knee=(-32, 392), ankle=(-53, 590), toe=(-95, 61))),
        body=((-88, 14), (-90, 80), (-88, 130), (-78, 206), (48, 206), (46, 130), (42, 76), (30, 14)), placket=None, buttons=(),
        belt=(-78, 50, 206, 238), buckle=(44, 222, 4, 15), fly=None, hips=1.24, pelvis=((-74, 236), (36, 236)),
        strap=((31, 60), (2, 208)), bag=((-98, 204), (24, 203), (20, 298), (-95, 294)), bag_flap=(-2, 250)),
    back=dict(
        arms=(dict(shoulder=(92, 66), elbow=(114, 162), wrist=(134, 252)), dict(shoulder=(-108, 66), elbow=(-128, 162), wrist=(-146, 252))),
        thumbs=(-1, 1), rolls=(20, 340), sides=('left', 'right'),
        legs=(dict(hip=(42, 238), knee=(46, 392), ankle=(58, 590), toe=(24, 122)), dict(hip=(-52, 238), knee=(-56, 392), ankle=(-66, 590), toe=(-130, -32))),
        body=((-92, 20), (-80, 66), (-74, 120), (-74, 206), (76, 206), (78, 120), (84, 66), (88, 20)), placket=None, buttons=(),
        belt=(-86, 86, 206, 238), buckle=None, fly=(-6, 296), pelvis=((-94, 236), (86, 236)),
        strap=((-52, 34), (44, 212)), bag=((37, 226), (97, 226), (97, 297), (35, 304)), bag_flap=(76, 264)))

# ---- limbs -------------------------------------------------------------------------------------------------------------------------


def segment(n, stations, start=None, end=None):
    """One segment of a limb along +x, from 0 to ``n``. A station is (how far along; width on the left; on the right).
    ``start`` and ``end`` are how far a round cap goes past the joint."""
    left = [(u * n, a) for u, a, _ in stations]; right = [(u * n, -b) for u, _, b in stations]
    cap = lambda x, a, b, o: [(x + o * math.cos(g), (a if g > 0 else b) * math.sin(g)) for g in (.9, .35, -.35, -.9)]
    return left + (cap(n, stations[-1][1], stations[-1][2], end) if end else []) + right[::-1] + (cap(0, stations[0][1], stations[0][2], -start)[::-1] if start else [])


def leg_widths(s, wide, first):
    """The widths of the thigh and of the shin, as measured on the sheet: the outside puffs out more than the inside.
    ``first``: the outside is on the left of the limb."""
    h = s.hip * wide; m = s.hip * (.96 + (wide - 1) * .4); k = s.knee
    outer, inner = (h, m, 44, k + 1, k + 4, s.puff, s.puff - 6, s.hem + 1), (h, m, 43, k, k + 3, s.puff - 6, s.puff - 10, s.hem - 2)
    a, b = (outer, inner) if first else (inner, outer)
    return list(zip((0, .45, .8, 1), a[:4], b[:4])), list(zip((0, .22, .52, .8, 1), a[3:], b[3:]))


def fold(at, o, y, k):
    """A fold of the cloth: it comes from the inside of the leg."""
    X = lambda n: o * (30 - n * k); q = lambda x, dy: (at + y + dy, -x)
    return [c(*q(X(0), 0)), q(X(18), 20 * k), q(X(36), 27 * k), c(*q(X(58), 24 * k)), q(X(40), 35 * k), q(X(18), 33 * k)]


def draw_boot(p, v, i, pitch=0):
    """The boot of leg ``i`` as he stands. ``pitch`` turns the foot at the ankle; the shaft stays with the shin."""
    s, J = v.s, v.rest_legs[i]; K, A = J['knee'], J['ankle']; x0, x1 = J['toe']; f, w = s.floor, s.shaft; top = f - s.sole; t = lerp(K, A, .74); mid = (x0 + x1) / 2
    g = math.radians(pitch); F = lambda q: (A[0] + (q[0] - A[0]) * math.cos(g) - (q[1] - A[1]) * math.sin(g), A[1] + (q[0] - A[0]) * math.sin(g) + (q[1] - A[1]) * math.cos(g)) + tuple(q[2:])
    toe_side = v.name in ('quarter', 'side')
    if toe_side:
        pts = [(A[0] - w + 1, A[1] + 8), (x0 + 5, top - 24), c(x0 + 4, top + 4), c(x1 - 3, top + 4), (x1 - 4, top - 24), (x1 - 22, top - 40), (A[0] + w + 26, top - 42), (A[0] + w + 4, top - 58)]
        toe = [c(A[0] - 2, top + 6), (A[0] + 8, top - 22), (A[0] + 34, top - 40), c(x1 - 10, top - 46), c(x1 + 9, top + 6)]
    elif v.name == 'front':
        pts = [(A[0] - w + 1, A[1] + 6), (x0 + 6, top - 34), (x0 + 2, top - 12), c(x0 + 3, top + 4), c(x1 - 3, top + 4), (x1 - 2, top - 12), (x1 - 6, top - 34), (A[0] + w - 1, A[1] + 6)]
        toe = [c(x0, top + 6), (x0 + 12, top - 30), (mid, top - 44), (x1 - 12, top - 30), c(x1, top + 6)]
    else:
        pts = [(A[0] - w + 1, A[1] + 8), (x0 + 6, top - 26), c(x0 + 3, top + 4), c(x1 - 3, top + 4), (x1 - 6, top - 26), (A[0] + w - 1, A[1] + 8)]
        toe = [c(A[0] - w, t[1] - 5), c(A[0] - w, f), c(A[0] + w * .9, f), c(A[0] + w * .9, t[1] - 5)]
    p.shape([c(t[0] - w, t[1]), *map(F, pts), c(t[0] + w, t[1])], 'b_boot_sh', (list(map(F, toe)), 'b_boot'))
    m = lambda q, *a, **k: p.mark(list(map(F, q)), *a, **k)
    if toe_side:
        m([(A[0] - 2, top), (A[0] + 8, top - 20), (A[0] + 30, top - 34), (x1 - 34, top - 38)], width=FINE)
        m([(A[0] + w * .3, top - 62), (A[0] - 14, top - 54), (A[0] - 12, top - 40), (A[0] + 14, top - 44), (A[0] + w - 1, top - 54)], width=FINE)
    elif v.name == 'front':
        m([(x0 + 5, top - 4), *toe[1:4], (x1 - 5, top - 4)], width=FINE); m([(A[0] - w + 3, top - 42), (A[0], top - 62), (A[0] + w - 3, top - 42)], width=FINE)
    else: m([(A[0] - w * .7, top), (A[0] - w * .4, top - 34), (A[0] + w * .1, top - 42), (A[0] + w * .6, top - 32), (A[0] + w * .8, top)], 'b_boot_sh', FINE)
    p.shape(list(map(F, [c(x0 - 2, top), c(x1 + 2, top), (x1 + 2.5, f - 6), c(x1 - 2, f), c(x0 + 2, f), (x0 - 2.5, f - 6)])), 'b_sole')
    band(p, lerp(K, A, .67), way(K, A), s.boot_cuff, 40, 'b_boot', 'b_boot_sh')


def draw_glove(p, thumb_side, size):
    """The hand at rest, hanging from (0, 0): one drawn shape with a big thumb and three thick fingers."""
    k = size / 1.95; P = lambda x, y: (thumb_side * x * k, y * k)
    thumb = [c(*P(8, 14)), P(24, 26), P(33, 48), P(33, 66), P(24, 71), P(16, 58), c(*P(8, 48))]
    palm = [c(*P(-22, 6)), P(-29, 34), P(-29, 62), P(-20, 88), P(-6, 106), P(8, 109), P(14, 100), P(10, 84), P(14, 66), P(16, 40), c(*P(20, 6))]
    p.shape(palm, 'b_glove', ([c(*P(-40, 0)), c(*P(-24, 0)), P(-20, 40), P(-14, 74), c(*P(2, 116)), c(*P(-40, 116))], 'b_glove_sh')); p.shape(thumb, 'b_glove')
    p.shape([c(*P(2, 14)), c(*P(12, 12)), P(20, 28), c(*P(12, 48)), c(*P(4, 44))], 'b_glove', line=False)
    p.mark([P(-13, 62), P(-9, 80), P(0, 98)], width=FINE); p.mark([P(0, 60), P(3, 78), P(9, 92)], width=FINE)


def draw_forearm(p, s, n):
    """The bare forearm and the cuff of the glove, hanging from the elbow at (0, 0)."""
    f, w = s.forearm, s.wrist; pts = [(-f * .72, -22), (0, -f), (f * .72, -22), (f, 0), (f, n * .4), c(w, n), c(-w, n), (-f - 1, n * .4), (-f, 0)]
    p.shape(pts, 'b_skin', ([c(-60, -40), c(60, -40), c(60, 24), (0, 30), c(-60, 24)], 'b_skin_sh')); band(p, (0, n * 1.02), 90, s.glove_cuff, 33, 'b_glove', 'b_glove_sh')


def draw_sleeve(p, s, n):
    """The upper arm in its sleeve, hanging from the shoulder at (0, 0)."""
    w = s.sleeve; p.shape([(-w * .72, -28), (0, -43), (w * .74, -28), (w, 6), (w - 1, n * .5), c(w + 1, n - 8), c(-w - 1, n - 8), (-w + 1, n * .5), (-w, 6)], 'b_shirt',
                          ([c(w * .5, n), (w * .62, n * .55), (w * .45, 0), c(w * 2, -30), c(w * 2, n)], 'b_shirt_sh'))


def draw_roll(p, s, n):
    """The rolled end of the sleeve, over the elbow."""
    band(p, (0, n * .87), 90, s.roll, 42, 'b_roll', 'b_roll_sh', r=9, marks=([(-4, -18), (-1, 0), (-3, 20)],))


# ---- body --------------------------------------------------------------------------------------------------------------------------


def draw_pelvis(p, v, ink=False, standing=True):
    """``ink`` is the line round it, which goes behind the legs. The marks of the crotch show only as he stands."""
    (x0, y), (x1, _) = v.pelvis; m = v.fly[0] if v.fly else (x0 + x1) / 2
    if not standing:
        p.shape([c(x0 + 3, y - 14), (x0 + 2, y + 14), (x0 + 16, y + 38), (m, y + 47), (x1 - 16, y + 38), (x1 - 2, y + 14), c(x1 - 3, y - 14)], 'b_cloth', line=ink); return
    p.shape([c(x0 + 3, y - 14), (x0 + 1, y + 22), c(x0 + 2, y + 50), (m, y + 58), c(x1 - 2, y + 50), (x1 - 1, y + 22), c(x1 - 3, y - 14)], 'b_cloth', line=ink)
    if ink or not standing: return
    if v.name == 'quarter':
        fx, fy = v.fly; p.shape([c(fx + 30, fy - 22), (fx + 10, fy - 6), (fx - 12, fy + 2), c(fx - 21, fy + 26), (fx - 9, fy + 10), (fx + 14, fy - 1)], INK, line=False)
        p.mark([(fx + 22, y), (fx + 21, fy - 20)], 'b_cloth_sh', FINE)
    elif v.fly:
        fx, fy = v.fly; p.shape([c(fx - 24, fy - 12), (fx, fy - 4), c(fx + 34, fy - 15), (fx + 12, fy + 3), c(fx + 1, fy + 22), (fx - 8, fy + 3)], INK, line=False)
        if v.name != 'back': p.mark([(fx + 3, y), (fx + 2, fy - 6)], 'b_cloth_sh', FINE); p.mark([(fx + 16, y), (fx + 16, fy - 26), (fx + 6, fy - 12)], 'b_cloth_sh', FINE)


def draw_torso(p, v):
    b = v.body; pts = [c(*b[0]), b[1], b[2], c(*b[3]), c(*b[4]), b[5], b[6], c(*b[7])]
    p.shape(pts, 'b_vest', ([c(b[4][0] - 12, 210), (b[5][0] - 12, 120), (b[6][0] - 14, 60), c(b[7][0] - 10, 10), c(b[7][0] + 40, 10), c(b[4][0] + 40, 210)], 'b_vest_sh'))
    if v.placket:
        l, r = v.placket; p.shape([c(l + 2, 30), (l, 120), c(l + 7, 209), c(r - 1, 209), (r + 2, 120), c(r + 4, 30)], 'b_shirt', ([c(r - 9, 20), c(r - 9, 215), c(r + 20, 215), c(r + 20, 20)], 'b_shirt_sh'))
        for x, y in v.buttons: p.disc(x, y, 6.5, 6.5, 'b_roll_sh', FINE)
    elif v.name == 'back':
        p.mark([(-6, 40), (-3, 120), (-6, 200)], 'b_vest_sh', FINE); p.mark([(-62, 60), (-58, 120)], 'b_vest_sh', FINE)


def draw_belt(p, v):
    x0, x1, y0, y1 = v.belt; p.shape([c(x0, y0), ((x0 + x1) / 2, y0 + 3), c(x1, y0), c(x1 + 1, y1), ((x0 + x1) / 2, y1 + 3), c(x0 - 1, y1)], 'b_belt', ([c(x0 - 9, y1 - 9), ((x0 + x1) / 2, y1 - 6), c(x1 + 9, y1 - 9), c(x1 + 9, y1 + 9), c(x0 - 9, y1 + 9)], 'b_belt_sh'))
    if v.buckle:
        x, y, w, h = v.buckle; box = lambda w, h: [c(x - w, y - h), c(x + w, y - h), c(x + w, y + h), c(x - w, y + h)]; p.shape(rounded([(x - w, y - h), (x + w, y - h), (x + w, y + h), (x - w, y + h)], 4), 'b_gold')
        if w > 8: p.shape(box(w - 9, h - 8), 'b_belt')


def draw_strap(p, v):
    (x0, y0), (x1, y1) = v.strap; g = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(g) * 11.5, math.cos(g) * 11.5
    p.shape([c(x0 - nx, y0 - ny), c(x1 - nx, y1 - ny), c(x1 + nx, y1 + ny), c(x0 + nx, y0 + ny)], 'b_bag')


def draw_bag(p, v):
    a, b, d, e = v.bag; quad = lambda t0, t1, u0=0, u1=1: [lerp(lerp(a, b, u), lerp(e, d, u), t) for u, t in ((u0, t0), (u1, t0), (u1, t1), (u0, t1))]
    p.shape(rounded(quad(0, 1), 9), 'b_bag', ([c(*q) for q in quad(-.1, 1.1, .8, 1.2)], 'b_bag_sh'))
    p.shape(rounded(quad(0, .5), 9), 'b_bag', ([c(*q) for q in quad(-.1, .7, .8, 1.2)], 'b_bag_sh'))
    x, y = v.bag_flap; g = math.atan2(e[1] - a[1], e[0] - a[0]) - math.pi / 2; P = lambda u, w: (x + u * math.cos(g) - w * math.sin(g), y + u * math.sin(g) + w * math.cos(g)); p.shape(rounded([P(-9, -11), P(9, -11), P(9, 12), P(-9, 12)], 3), 'b_gold')


def zigzag(p, a, b, n, h):
    """The mark woven in the scarf, along a line that sags."""
    out = []
    for k in range(2 * n + 1):
        u = k / (2 * n); x, y = lerp(a, b, u); y += 4 * a[2] * u * (1 - u); out.append(c(x, y + (h if k % 2 == 0 else -h)))
    p.mark(out, 'b_scarf', FINE * 1.15)


def tail_top(v):
    """Where the loose end of the scarf hangs from. None: it does not show."""
    return dict(quarter=(-124, 40), side=(-96, 34), back=(52, 20)).get(v.name)


def draw_scarf_tail(p, v, bend=0):
    """``bend`` is how many degrees its end has turned from its top."""
    top, foot, w0, w1 = dict(quarter=((-124, 40), (-150, 236), 18, 26), side=((-96, 34), (-116, 236), 20, 26), back=((52, 20), (62, 196), 24, 36))[v.name]
    long, hang = math.dist(top, foot), way(top, foot); steps = 24
    spine = [top]
    for k in range(32):
        a = math.radians(hang + bend * (k + .5) / steps); spine.append((spine[-1][0] + long / steps * math.cos(a), spine[-1][1] + long / steps * math.sin(a)))
    def g(k, o, across=0):
        x = max(0, min(31.99, k * steps)); q = lerp(spine[int(x)], spine[int(x) + 1], x - int(x)); a = math.radians(hang - 90 + bend * k); w = o * (w0 + (w1 - w0) * min(1, k)) + across
        return q[0] + w * math.cos(a), q[1] + w * math.sin(a)
    n = 4; tips = []
    for k in range(n):
        a, b = 1 - 2 * k / n, 1 - 2 * (k + 1) / n; tips += [c(*g(1, a)), g(1.15, a, -1), g(1.185, (a + b) / 2), g(1.15, b, 2), c(*g(1.04, b, 1))]
    p.shape([c(*g(0, -1)), g(.5, -1.04), c(*g(1, -1)), *tips[::-1], c(*g(1, 1)), g(.5, 1.04), c(*g(0, 1))], 'b_scarf', ([c(*g(0, .45)), g(.5, .5), c(*g(1.3, .5)), c(*g(1.3, 2)), c(*g(0, 2))], 'b_scarf_sh'))
    a, b = .76 if v.name != 'back' else .78, .95; l, r = g(a, -1), g(a, 1)
    p.shape([c(l[0], l[1]), c(r[0], r[1] + 3), c(g(b, 1)[0], g(b, 1)[1] + 4), c(*g(b, -1))], 'b_zig', line=False); m = (a + b) / 2; zigzag(p, (*g(m, -.96), 0), g(m, .96), 3, 6)
    p.mark([g(a, -1), (g(a, 1)[0], g(a, 1)[1] + 3)], width=FINE); p.mark([g(b, -1), (g(b, 1)[0], g(b, 1)[1] + 4)], width=FINE); p.mark([c(*g(0, -1)), g(.5, -1.04), c(*g(1, -1))], width=LINE); p.mark([c(*g(0, 1)), g(.5, 1.04), c(*g(1, 1))], width=LINE)


def draw_scarf(p, v):
    """Two rolls round the neck: the lower one has the woven band."""
    n = v.name
    low, band_, zig, high = dict(
        front=([(-108, 24), (-100, 4), (-74, -8), (-40, 8), (0, 24), (40, 10), (70, -8), (84, 8), (76, 26), (44, 50), (4, 63), (-36, 54), (-72, 30), (-94, 18)],
               [c(-88, 4), (-44, 30), (4, 40), (46, 28), c(74, 6), c(70, 26), (42, 48), (4, 59), (-36, 51), c(-76, 24)], ((-76, 14, 34), (62, 16), 6, 6),
               [(-84, 2), (-76, -10), c(-48, -22), (-34, -2), (0, 12), (32, 0), c(44, -20), (70, -8), (76, 2), (46, 24), (4, 35), (-42, 24)]),
        quarter=([(-150, 60), (-144, 34), (-114, 8), (-74, -2), (-20, 14), (24, 32), (46, 14), (54, 34), (42, 56), (18, 61), (-24, 46), (-60, 20), (-98, 22), (-126, 46), (-136, 66)],
                 [c(-82, 6), (-30, 24), (18, 40), c(50, 30), c(46, 50), (18, 57), (-22, 43), c(-62, 16)], ((-64, 12, 4), (44, 42), 5, 6),
                 [(-112, 6), (-98, -12), (-64, -22), c(-50, -22), (-22, -4), (14, 8), c(36, -6), (50, 10), (44, 26), (16, 34), (-32, 18), (-76, 2)]),
        side=([(-134, 64), (-126, 32), (-92, 6), (-50, -2), (-10, 8), (34, 28), (47, 50), (40, 64), (18, 54), (-8, 32), (-44, 18), (-82, 28), (-106, 54), (-116, 72)],
              [c(-24, 4), (8, 16), c(40, 34), c(42, 58), (16, 46), c(-6, 28)], ((-12, 14, 0), (40, 47), 4, 6),
              [(-104, 12), (-94, -10), (-70, -26), (-46, -28), c(-22, -20), (2, -8), (24, 8), (36, 26), (14, 20), (-12, 6), (-46, -4), (-80, 4)]),
        back=([(-98, 20), (-88, 2), (-60, 0), (-20, 10), (30, 6), (66, -2), (86, 8), (88, 22), (64, 30), (30, 38), (-10, 40), (-46, 34), (-78, 22)], None, None,
              [(-80, 2), (-62, -14), (-34, -23), (0, -25), (34, -22), (62, -10), (78, 4), (44, 10), (0, 12), (-44, 10)]))[n]
    p.shape(low, 'b_scarf', ([(low[k][0], low[k][1] + 4) for k in (0,)] + [c(-150, 70), c(110, 90), c(110, 40), (30, 52 if n != 'back' else 32), (-40, 44 if n == 'front' else 34)], 'b_scarf_sh'))
    if band_: p.shape(band_, 'b_zig', line=False); a, b, k, h = zig; zigzag(p, a, b, k, h); p.shape(low, 'none')
    p.shape(high, 'b_scarf', ([c(high[0][0] - 9, 40), (high[0][0] + 24, 2), (0, 26 if n == 'front' else 16), c(110, 20), c(110, 70)], 'b_scarf_sh'))


# ---- head --------------------------------------------------------------------------------------------------------------------------

#: The hair, clockwise from the lower left. A lock is (belly points, tip, valley after it).
LOCKS = dict(
    front=((-52, -30), [([(-72, -34), (-76, -46)], None, (-72, -50)), ([(-90, -54)], (-102, -73), (-84, -77)), ([(-106, -86), (-113, -104)], (-109, -118), (-84, -114)), ([(-101, -128), (-103, -144)], (-96, -157), (-72, -148)),
                       ([(-80, -164), (-76, -182)], (-61, -191), (-44, -180)), ([(-42, -196), (-24, -210)], (-8, -205), (8, -187)), ([(28, -191), (46, -182)], None, (50, -168)), ([(66, -162), (74, -146), (72, -130)], None, (68, -122)),
                       ([(72, -112)], (77, -119), (82, -104)), ([(80, -92)], None, (70, -85)), ([(79, -74), (72, -58)], None, (62, -56)), ([(66, -44), (58, -32)], None, (46, -30))]),
    quarter=((-64, -26), [([(-78, -28)], None, (-84, -32)), ([(-96, -32)], (-102, -42), (-92, -46)), ([(-116, -50)], (-130, -65), (-108, -75)), ([(-130, -84), (-143, -104)], (-140, -116), (-116, -114)), ([(-130, -128), (-132, -146)], (-120, -158), (-100, -150)),
                         ([(-108, -166), (-104, -184)], (-93, -190), (-64, -182)), ([(-60, -198), (-40, -210)], (-25, -205), (-6, -187)), ([(12, -191), (28, -182)], None, (32, -170)), ([(44, -160), (48, -146)], None, (42, -138)), ([(50, -124), (46, -110)], None, (40, -100))]),
    side=((-52, -30), [([(-70, -30)], (-93, -40), (-86, -44)), ([(-104, -46)], (-122, -63), (-100, -74)), ([(-122, -80), (-139, -100)], (-137, -117), (-108, -113)), ([(-124, -126), (-128, -144)], (-119, -159), (-92, -152)),
                      ([(-103, -166), (-100, -184)], (-89, -192), (-60, -182)), ([(-54, -198), (-30, -207)], (-12, -200), (6, -183)), ([(26, -186), (42, -176)], None, (48, -160)), ([(52, -148)], None, (44, -138))]),
    back=((-46, -26), [([(-58, -30)], None, (-60, -38)), ([(-76, -50)], (-79, -62), (-70, -73)), ([(-88, -82), (-95, -100)], (-92, -109), (-78, -110)), ([(-89, -122), (-89, -138)], (-81, -147), (-72, -146)), ([(-79, -160), (-72, -180)], (-58, -188), (-34, -178)),
                      ([(-28, -196), (0, -206)], (22, -192), (18, -189)), ([(38, -180)], None, (44, -164)), ([(60, -164)], (66, -178), (78, -160)), ([(80, -142)], None, (70, -128)), ([(88, -124)], (96, -130), (99, -112)), ([(90, -92)], None, (74, -84)),
                      ([(80, -82)], (88, -76), (80, -58)), ([(66, -48)], None, (50, -46)), ([(54, -38)], None, (40, -26))]))


#: How strong the hooks of his curls are. 0 is a smooth head of hair.
HOOK = .05


def draw_hair(p, v):
    start, locks = LOCKS[v.name]; pts = [c(*start)]; mid = dict(front=(-8, -110), quarter=(-40, -112), side=(-36, -114), back=(2, -110))[v.name]
    # the line is thick, so a hook is cut deeper and its tip is longer than it looks
    locks = [(b, lerp(mid, t, 1 + HOOK * .55) if t else None, lerp(w, mid, HOOK * 1.7) if t else w) for b, t, w in locks]
    for belly, tip, valley in locks:
        pts += belly
        if tip:                                              # the inside of the hook: from the tip it goes back toward the belly, then across
            dx, dy = valley[0] - tip[0], valley[1] - tip[1]; back = math.copysign(1, belly[-1][0] - tip[0]); pts.append(c(*tip))
            if tip[0] > mid[0] + 30: pts.append((lerp(tip, valley, .5)[0] + 4, lerp(tip, valley, .5)[1]))          # on this side the inside of the hook comes before the tip
            elif dy < 5: pts.append((tip[0] + dx * .5, max(tip[1], valley[1]) + 3))                                # a small low curl
            else: pts += [(tip[0] + back * 3.5, tip[1] + max(9, dy * .62)), (tip[0] + dx * .38, max(valley[1], tip[1] + 14) + 3.5)]
        pts.append(c(*valley))
    p.shape(pts, 'b_hair', ([c(-150, 0), c(-150, -44), (-80, -52), (-30, -44), (30, -46), c(110, -56), c(110, 0)], 'b_hair_sh'))
    for belly, tip, valley in locks:                                                       # the crease that each lock comes from
        if tip and v.name != 'back' and valley[1] > -170 and valley[0] < 30: x, y = valley; p.mark([c(x, y), (x + 14, y - 1), (x + 34, y - 9)], 'b_hair_sh', LINE)
    if v.name == 'back':
        for x, y, w, h in ((-34, -58, 30, 26), (18, -52, 34, 28), (52, -78, 30, 26), (-52, -92, 34, 30), (2, -86, 38, 32), (44, -120, 40, 34), (-26, -128, 40, 34), (12, -158, 38, 30)):
            p.shape([c(x - w, y - h * .5), (x - w * .5, y + h * .2), (x + w * .1, y + h * .42), c(x + w, y - h * .1), (x + w * .3, y + h * .12), (x - w * .3, y - h * .12)], 'b_hair_sh', line=False)


def draw_face(p, v):
    out = dict(front=[c(-48, -128), (-47, -100), (-44, -70), c(-40, -40), c(40, -40), (42, -70), (44, -100), c(44, -128), (30, -140), (0, -146), (-30, -142)],
               quarter=[c(-44, -124), (-46, -104), (-42, -84), c(-36, -40), c(36, -40), (36, -74), (39, -96), (36, -108), c(38, -126), (24, -140), (0, -146), (-24, -140)],
               side=[c(8, -122), (2, -100), (6, -80), c(14, -40), c(60, -52), (62, -66), c(62, -71), (69, -76), (68, -82), (58, -94), (47, -106), (50, -116), (48, -126), c(42, -142), (24, -140)])[v.name]
    p.shape(out, 'b_skin', ([c(-60, -150), c(-60, -128), (0, -134), c(60, -128), c(60, -150)], 'b_skin_sh'))


def draw_ear(p, x, y, face=1):
    """``face`` is the side to which the ear opens."""
    X = lambda k: x + k * face; p.shape([(X(10), y - 14), (X(0), y - 20), (X(-13), y - 12), (X(-14), y + 4), (X(-6), y + 18), (X(6), y + 19), (X(14), y + 2)], 'b_skin'); p.mark([(X(-7), y - 6), (X(0), y - 11), (X(7), y - 3), (X(3), y + 4), (X(8), y + 9)], 'b_skin_sh', FINE)


def one_eye(p, x, y, w, h, look=.0, iris=6.5, face=None):
    """A white with a heavy upper lid; ``look`` moves the iris."""
    if face:
        look += face.look
        if face.eyes < .15: p.mark([(x - w - 1, y + 1), (x - w * .4, y + 6), (x + w * .5, y + 6), (x + w + 1, y + 1)], width=FINE * 1.5); return
        y += h * (1 - min(1, face.eyes)) * .35; h *= face.eyes
    k = f'be{Pen.count}'; Pen.count += 1; d = smooth([c(x - w, y + 1), (x - w * .55, y - h * .5), (x + w * .1, y - h * .62), (x + w * .7, y - h * .46), c(x + w, y + 1), (x + w * .5, y + h * .82), (x - w * .3, y + h * .9)])
    p.out.append(f'<path d="{d}" fill="#fbf7ee"/><clipPath id="{k}"><path d="{d}"/></clipPath><g clip-path="url(#{k})"><ellipse cx="{x + look:.1f}" cy="{y - 1:.1f}" rx="{iris:.1f}" ry="{iris * 1.32:.1f}" fill="#54281a"/><ellipse cx="{x + look:.1f}" cy="{y - 1:.1f}" rx="{iris * .45:.1f}" ry="{iris * .6:.1f}" fill="{INK}"/></g>')
    p.mark([(x - w - 1, y + 1), (x - w * .55, y - h * .52), (x + w * .1, y - h * .64), (x + w * .7, y - h * .48), (x + w + 1, y + 1)], width=FINE * 1.3)


def one_brow(p, a, b, h):
    (x0, y0), (x1, y1) = a, b; p.shape([c(x0, y0 + h * .5), c(x0 + (x1 - x0) * .08, y0 - h * .35), ((x0 + x1) / 2, (y0 + y1) / 2 - h * .7), c(x1, y1 - h * .55), c(x1, y1 + h * .45), ((x0 + x1) / 2, (y0 + y1) / 2 + h * .2)], 'b_beard', line=False)


def draw_features(p, v):
    n = v.name; f = v.a.face
    draw_eye = lambda p, *q: one_eye(p, *q, face=f)
    # ``b`` is the inner end
    draw_brow = lambda p, a, b, h: one_brow(p, (a[0], a[1] - f.brow + f.frown * .45), (b[0], b[1] - f.brow + f.frown), h)
    if n == 'front':
        draw_eye(p, -23, -96, 14.5, 12.5, 2, 7.5); draw_eye(p, 24, -96, 14.5, 12.5, -3, 7.5); draw_brow(p, (-42, -112), (-9, -117), 14); draw_brow(p, (42, -112), (10, -117), 14)
        p.mark([(-13, -78), (-15, -70), (-4, -69)], width=FINE); p.mark([(12, -92), (12, -84), (18, -74), (14, -69), (6, -70)], width=FINE); p.mark([(-6, -69), (1, -66), (9, -69)], width=FINE)
    elif n == 'quarter':
        draw_eye(p, -13, -99, 14.5, 12.5, 5, 7.5); draw_eye(p, 25, -100, 7.5, 12.5, 0, 5.5); draw_brow(p, (-34, -113), (5, -120), 14); draw_brow(p, (37, -117), (20, -120), 13)
        p.shape([c(17, -92), (22, -86), (29, -78), (29, -72), c(18, -70), (4, -72), (6, -80), (12, -84)], 'b_skin', line=False); p.mark([(17, -94), (22, -86), (29, -79), (29, -73), (20, -71)], width=FINE); p.mark([(4, -80), (3, -73), (12, -72)], width=FINE)
    else:
        draw_eye(p, 31, -98, 10, 12, 5, 5.5); draw_brow(p, (17, -112), (46, -119), 14); p.mark([(43, -80), (44, -72), (56, -72), (64, -72)], width=FINE)


def draw_beard(p, v):
    n = v.name
    out, tache, mouth, lines = dict(
        front=([c(-49, -84), (-44, -72), c(-37, -66), (-34, -52), (0, -46), (34, -52), c(38, -66), (43, -72), c(47, -84), (52, -56), (52, -34), (38, -12), (20, -1), (0, 2), (-22, -1), (-42, -14), (-55, -36), (-55, -58)],
               [(0, -64), (-16, -70), (-34, -62), c(-36, -52), (-18, -54), c(0, -58), (18, -54), c(38, -53), (36, -62), (18, -70)], [c(-24, -53), (0, -53), c(28, -53), (18, -43), (0, -42), (-14, -43)], ([(-30, -28), (-24, -14)], [(-14, -18), (-8, -4)], [(28, -28), (22, -14)], [(12, -16), (8, -4)])),
        quarter=([c(-52, -84), (-44, -74), c(-34, -70), (-22, -58), (10, -46), (34, -52), c(36, -74), (46, -70), (52, -54), (54, -34), (46, -12), (28, -2), (8, -4), (-14, -12), (-38, -24), (-54, -44), (-56, -62)],
                 [(18, -66), (4, -72), (-16, -64), c(-22, -56), (0, -55), c(20, -59), (32, -55), c(48, -56), (44, -68), (30, -72)], [c(-8, -53), (18, -54), c(35, -54), (32, -46), (14, -44), (0, -47)], ([(-34, -34), (-20, -20)], [(-12, -22), (-4, -8)], [(20, -18), (18, -6)], [(40, -26), (32, -12)])),
        side=([c(-4, -92), (4, -78), c(16, -70), (24, -58), (44, -50), c(58, -50), (62, -40), (65, -26), (60, -10), (44, -4), (24, -8), (4, -18), (-14, -34), (-18, -54), (-10, -74)],
              [(24, -62), (38, -72), (58, -70), (63, -64), c(60, -57), (46, -58), c(32, -54)], [c(38, -52), (56, -56), (57, -49), (48, -46)], ([(0, -40), (8, -24)], [(28, -22), (28, -10)], [(50, -30), (44, -14)])))[n]
    f = v.a.face; up = lambda q, k: (q[0], q[1] - k) + tuple(q[2:])
    mouth = [up(q, f.smile if j in (0, 2) else -f.mouth if j > 2 else 0) for j, q in enumerate(mouth)]
    p.shape(out, 'b_beard', ([c(-60, -20), (-20, -16), (30, -14), c(70, -30), c(70, 9), c(-60, 9)], 'b_beard_sh')); p.shape(mouth, 'b_lip', line=False)
    if f.mouth > 1: p.shape([*mouth[:3], *[up(q, f.mouth * .45 + 3) for q in mouth[3:]]], 'b_mouth', line=False)
    p.shape(tache, 'b_beard', line=False); p.mark([q[:2] for q in mouth[:3]], width=FINE); p.mark([q[:2] for q in tache[-3:] + tache[:3]] if n != 'side' else [q[:2] for q in tache[:4]], width=FINE)
    for a in lines: p.mark(a, 'b_beard_sh', FINE)


def draw_goggles(p, v):
    """On his forehead, over the hair. The strap goes round behind his ears."""
    n = v.name
    straps, lenses, bridge = dict(
        front=(([(-52, -142), (-66, -124), (-70, -98), (-62, -96), (-58, -118), (-44, -132)], [(50, -142), (62, -124), (64, -102), (58, -102), (54, -120), (42, -132)]), ((-33, -152, 25, 18, -18), (34, -152, 25, 18, 22)), (-6, -164, 6, -152)),
        quarter=(([(-48, -150), (-72, -128), (-88, -104), (-84, -92), (-74, -100), (-58, -120), (-40, -136)],), ((-32, -155, 27, 19, -14), (24, -160, 14, 21, -32)), (-4, -168, 6, -156)),
        side=(([(2, -158), (-28, -142), (-52, -116), (-60, -92), (-50, -84), (-40, -104), (-18, -124), (10, -138)],), ((26, -158, 24, 22, 14),), None))[n]
    for s in straps: p.shape([c(*s[0]), *s[1:-1], c(*s[-1])], 'b_strap', ([(s[-1][0] - 2, s[-1][1]), *[(x, y - 4) for x, y in s[-2:len(s) // 2 - 1:-1]], c(-110, -84), c(110 if s[0][0] > 0 else 0, -84)], 'b_strap_sh'))
    if bridge: x0, y0, x1, y1 = bridge; p.shape([c(x0, y0), c(x1, y0), c(x1, y1), c(x0, y1)], 'b_strap')
    for x, y, rx, ry, g in lenses:
        e = lambda k, o=0, m=0: [(x + (rx + k) * math.cos(t) * math.cos(math.radians(g)) - (ry + k) * math.sin(t) * math.sin(math.radians(g)) + o, y + (rx + k) * math.cos(t) * math.sin(math.radians(g)) + (ry + k) * math.sin(t) * math.cos(math.radians(g)) + m) for t in (j * math.pi / 4 for j in range(8))]
        p.shape(e(4), 'b_strap', (e(2, 0, 19), 'b_strap_sh')); fine = p.line; p.line = FINE * 1.3; p.shape(e(-4), 'b_lens', (e(-7, 2, 11), 'b_lens_sh'), (e(-8, -5, -12), 'b_lens_lt')); p.line = fine


def draw_neck(p, v):
    if v.name == 'back': return
    x0, x1, y = dict(front=(-40, 40, 14), quarter=(-58, 30, 14), side=(-56, 14, 8))[v.name]; p.shape([c(x0, -46 if v.name != 'side' else -72), c(x0 - 6, y), c(x1 + 4, y + 4), c(x1, -40)], 'b_skin', ([c(x0 + 16, -50), (x0 + 24, -20), c(x1, 6), c(x1 + 30, 6), c(x1 + 30, -50)], 'b_skin_sh'))
    if v.name != 'side': a = dict(front=((-46, -12), (40, -12)), quarter=((26, -8),))[v.name]; [p.shape([c(x, y), c(x + (20 if x < 0 else -14), y + 18), c(x - (0 if x < 0 else -4), y + 26)], 'b_shirt') for x, y in a]


def draw_head(p, v):
    n = v.name; draw_hair(p, v)
    if n == 'back': return
    if n == 'front': draw_ear(p, -63, -76, 1); draw_ear(p, 57, -76, -1)
    draw_face(p, v)
    if n == 'front':
        for o, x in ((1, -47), (-1, 44)): p.shape([c(x - 10 * o, -134), (x + 6 * o, -138), c(x + 1 * o, -120), (x + 2 * o, -92), c(x + 1 * o, -72), c(x - 8 * o, -84), (x - 12 * o, -104)], 'b_hair_sh', line=False)
    elif n == 'quarter': p.shape([c(-66, -112), (-54, -128), c(-38, -134), (-42, -112), (-45, -100), c(-40, -78), c(-56, -78)], 'b_hair_sh', line=False)
    else: p.shape([c(-46, -100), (-20, -122), c(14, -136), (8, -112), (2, -100), c(2, -76), c(-12, -78), (-22, -96)], 'b_hair_sh', line=False)
    draw_features(p, v); draw_beard(p, v)
    if n == 'quarter': draw_ear(p, -68, -77, 1)
    if n == 'side': draw_ear(p, -24, -76, 1)
    draw_goggles(p, v)


