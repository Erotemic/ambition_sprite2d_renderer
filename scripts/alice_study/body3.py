"""Alice's body and clothes in three views.

Units: her head is 100 high, the chin is (0, 0), +y is down, and she faces +x in the
three-quarter and side views. "Near" is her right side, which has the satchel.

``Shape`` holds what you change to change her: bust, waist, hips, lengths, line.
``VIEWS`` says where her landmarks are in each view. The names are the same in each
view, so "lower the waist" or "move the lapel tip" is a change to one name.
Each ``draw_*`` function makes one thing from landmarks and shape.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import alice_head as H
from alice_head import C, INK, Pen, c, smooth

@dataclass(frozen=True)
class Shape:
    bust: float = 1.0        # 0 is flat, 1 is as designed
    waist: float = 0         # + is wider, on each side
    hip: float = 0           # + is wider, on each side
    coat_length: float = 0   # + is longer
    sleeve: float = 12.5       # half width at the shoulder
    elbow: float = 9.5
    wrist: float = 8.4
    cuff: float = 13.8;  cuff_length: float = 30
    thigh: float = 20;   knee: float = 11.5;  calf: float = 14.5
    shaft: float = 14.5; fold: float = 20.5;  fold_top: float = 316;  fold_height: float = 25
    floor: float = 412;  sole: float = 8.5

@dataclass(frozen=True)
class Alice:
    face: H.Face = field(default_factory=H.Face)
    hair: H.Hair = field(default_factory=H.Hair)
    shape: Shape = field(default_factory=Shape)
    line: float = 3.6
    fine: float = 2.2

mirror = lambda d: {k: (-x, y) for k, (x, y) in d.items()}
_arm = dict(shoulder=(-42, 43), elbow=(-56, 98), wrist=(-73, 162), finger=(-79, 212))
_leg = dict(hip=(-23, 182), knee=(-27, 264), ankle=(-37, 377), heel=(-27, 0), toe=(-60, 0))
_edge = dict(neck=(-19, 14), shoulder=(-36, 27), armpit=(-33.5, 48), bust=(-36.3, 63), under=(-30.5, 82), waist=(-26, 99), hip=(-43, 146), hem_side=(-61, 203), hem_front=(-15, 218))
_lapel = dict(top=(-16, 6), low=(-26, 19), collar_tip=(-31, 31), notch=(-19, 35), tip=(-27, 42), belly=(-13, 58), point=(0, 75), inner_low=(-7, 48), inner_top=(-12.5, 24))
VIEWS = {
    'front': dict(
        neck=0, head=0, thumb=(1, -1), arms=(_arm, mirror(_arm)), legs=(_leg, mirror(_leg)), edges=(_edge, mirror(_edge)), lapels=(_lapel, mirror(_lapel)),
        breasts=((-17.5, 60, 18.5), (17.5, 60, 18.5)), split=(0, 131), buttons=((8, 101), (8, 123)), crotch=(0, 206),
        strap=((40, 12), (-24, 143), 0), bag=(-41, 140, 23.5, -4)),
    'quarter': dict(
        neck=7, head=1.5, thumb=(1, -1),
        arms=(dict(shoulder=(-35, 43), elbow=(-39, 98), wrist=(-52, 162), finger=(-54, 213)), dict(shoulder=(38, 43), elbow=(49, 98), wrist=(68, 162), finger=(75, 212))),
        legs=(dict(hip=(-16, 182), knee=(-23, 264), ankle=(-37, 377), heel=(-52, 0), toe=(-4, 0)), dict(hip=(28, 182), knee=(24, 264), ankle=(21, 377), heel=(5, 0), toe=(68, 0))),
        edges=(dict(neck=(-20, 16), shoulder=(-28, 24), armpit=(-21, 50), bust=(-22, 62), under=(-19, 80), waist=(-13, 99), hip=(-31, 143), hem_side=(-45, 203), hem_front=(12, 220)),
               dict(neck=(30, 19), shoulder=(43, 27), armpit=(47.5, 45), bust=(52, 60), under=(43, 81), waist=(40, 99), hip=(53, 146), hem_side=(61, 197), hem_front=(38, 216))),
        lapels=(dict(top=(-9, 5), low=(-19, 16), collar_tip=(-18, 30), notch=(-4, 34), tip=(-9, 41), belly=(15, 54), point=(28, 74), inner_low=(17, 43), inner_top=(2, 23)),
                dict(top=(22.5, 9), low=(33, 20), collar_tip=(41, 31), notch=(37, 34), tip=(43, 40), belly=(38, 54), point=(29.5, 70), inner_low=(31, 50), inner_top=(26, 27))),
        breasts=((2, 61, 18.5), (37, 61, 16.5)), split=(28, 131), buttons=((33, 101), (35, 123)), crotch=(5, 210),
        strap=((52, 32), (-1, 143), 4.5), bag=(-18, 140, 24, 0)),
    'back': dict(
        neck=0, head=0, thumb=(-1, 1), arms=(mirror(_arm), _arm), legs=(mirror(_leg), _leg), edges=(_edge, mirror(_edge)), lapels=(None, None),
        breasts=(), split=(0, 131), buttons=(), crotch=(0, 206), strap=((-39, 12), (39, 143), 0), bag=(46, 141, 14, -10)),
    'side': dict(
        neck=7.5, head=8, thumb=(1, 1),
        arms=(dict(shoulder=(-9, 43), elbow=(-12, 98), wrist=(-26, 162), finger=(-28, 213)), None),
        legs=(dict(hip=(1, 182), knee=(2, 264), ankle=(-14, 377), heel=(-31, 0), toe=(34, 0)), dict(hip=(8, 182), knee=(8, 264), ankle=(-12, 377), heel=(-28, 0), toe=(27, 0))),
        edges=(dict(neck=(-14, 16), shoulder=(-21, 28), armpit=(-25, 45), bust=(-24, 62), under=(-21, 82), waist=(-18, 99), hip=(-31, 148), hem_side=(-26, 205), hem_front=(23, 219)),
               dict(neck=(22, 22), shoulder=(31, 35), armpit=(39, 46), bust=(43.5, 60), under=(35, 82), waist=(32, 99), hip=(36, 146), hem_side=(45, 203), hem_front=(35, 206))),
        lapels=(dict(top=(-8, 5), low=(-14, 16), collar_tip=(8, 29), notch=(18, 33), tip=(16, 40), belly=(32, 50), point=(39, 74), inner_low=(39, 48), inner_top=(14, 21)), None),
        breasts=((26, 60, 17.5),), split=(34, 131), buttons=((33.5, 101), (35, 123)), crotch=(4, 210),
        strap=((41, 72), (13, 143), 1.5), bag=(3, 140, 23, 0))}

class Placed:
    """The landmarks of one view, with her ``Shape`` on them."""
    def __init__(self, a, view):
        v = VIEWS[view]; s = a.shape; self.a, self.s, self.view = a, s, view; self.body_paths, self.shoulder_lines = [], []; self.__dict__.update(v); self.edges = []
        for side, e in zip((-1, 1), v['edges']):
            e = dict(e); flat = (e['armpit'][0] + e['under'][0]) / 2; keep = view == 'side' and side < 0
            if not keep: e['bust'] = (flat + (e['bust'][0] - flat) * s.bust, e['bust'][1])
            for n, k in (('waist', s.waist), ('hip', s.hip), ('hem_side', s.hip)): e[n] = (e[n][0] + side * k, e[n][1])
            for n in ('hem_side', 'hem_front'): e[n] = (e[n][0], e[n][1] + s.coat_length)
            self.edges.append(e)

# ---- limbs ------------------------------------------------------------------

def bar(p, q, a, b, mid=None, bulge=.5):
    """A limb segment from p to q: a round cap of radius a, sides that go smoothly through ``mid``, a round cap of radius b.
    ``mid`` is the half width at ``bulge``: one, or (left, right) as the limb hangs."""
    dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy); ux, uy = dx / n, dy / n; l, r = mid if isinstance(mid, tuple) else ((mid,) * 2 if mid else ((a + b) / 2,) * 2)
    f = lambda s, w: (p[0] + ux * s - uy * w, p[1] + uy * s + ux * w)
    def width(t, m):                          # a parabola through the three widths
        u, h = t, bulge; return a * (u - h) * (u - 1) / h + m * u * (u - 1) / (h * (h - 1)) + b * u * (u - h) / (1 - h)
    ts = (.12, .3, .5, .7, .88); cap = [math.radians(g) for g in (45, 90, 135)]
    return ([f(-a * math.sin(g), -a * math.cos(g)) for g in cap] + [f(0, a)] + [f(n * t, width(t, l)) for t in ts] + [f(n, b)]
            + [f(n + b * math.sin(g), b * math.cos(g)) for g in cap] + [f(n, -b)] + [f(n * t, -width(t, r)) for t in ts[::-1]] + [f(0, -a)])

def rounded(corners, radius):
    """A polygon with round corners."""
    out = []; n = len(corners)
    for i, b in enumerate(corners):
        a, d = corners[i - 1], corners[(i + 1) % n]; to = lambda q, k: (b[0] + (q[0] - b[0]) * k / math.hypot(q[0] - b[0], q[1] - b[1]), b[1] + (q[1] - b[1]) * k / math.hypot(q[0] - b[0], q[1] - b[1]))
        e, g = to(a, radius), to(d, radius); out += [to(a, radius * 1.4), e, ((e[0] + g[0]) / 4 + b[0] / 2, (e[1] + g[1]) / 4 + b[1] / 2), g, to(d, radius * 1.4)]
    return out

def ink_then_fill(p, shapes):
    """Several shapes as one: the line is only round all of them."""
    for pts, _ in shapes: p.out.append(f'<path d="{smooth(pts)}" fill="{INK}" stroke="{INK}" stroke-width="{p.line * 2}"/>')
    for pts, fill in shapes: p.shape(pts, fill, line=False)

def draw_leg(p, v, i):
    s, J = v.s, v.legs[i]; far = i == 1 and v.view not in ('front', 'back'); cloth, boot = ('trousers_sh', 'boot_sh') if far else ('trousers', 'boot'); h, k, a = J['hip'], J['knee'], J['ankle']
    if v.view in ('front', 'back'): th, cf = ((s.thigh, s.thigh * .8), (s.calf * 1.2, s.calf * .9)); th, cf = (th, cf) if i == 0 else (th[::-1], cf[::-1])
    else: th, cf = (s.thigh * .82, s.thigh * .95), (s.calf * 1.32, s.calf * .84)            # the front of the thigh, the back of the calf
    ink_then_fill(p, [(bar(h, k, s.thigh, s.knee, th, .42), cloth), (bar(k, (k[0] + (a[0] - k[0]) * .56, k[1] + (a[1] - k[1]) * .56), s.knee, s.calf * .9, cf, .55), cloth)])
    along = lambda y: k[0] + (a[0] - k[0]) * (y - k[1]) / (a[1] - k[1]); w, t, floor, top = s.shaft, s.fold_top, s.floor, s.floor - s.sole
    heel, toe = J['heel'][0], J['toe'][0]; o = 1 if toe > heel else -1; f0 = t + s.fold_height; ax = along(a[1])
    back = [(along(f0) - o * w, f0 - 2), (ax - o * w * .86, a[1] - 6), (heel, top - 12), (heel - o * .5, top + 2)]
    front = [(toe, top + 2), (toe - o * 1.5, top - 8), (toe - (toe - ax) * .38, top - 17), (ax + o * w * .92, a[1] - 7), (along(f0) + o * w, f0 - 2)]
    pts = [c(*back[0]), back[1], back[2], c(*back[3]), c(*front[0]), front[1], front[2], front[3], c(*front[4])]
    p.shape(pts, boot, ([c(along(f0) + 6, f0 - 4), (ax + 5, a[1] - 14), (ax + 9, a[1] - 2), c(ax + 24, a[1] + 8), c(ax + 60, f0)], 'boot_sh') if o > 0 else ([c(along(f0) + 5, f0 - 4), (ax + 6, a[1] - 6), c(heel - 4, top + 4), c(heel + 9, top + 4), c(heel + 12, f0)], 'boot_sh'))
    p.mark([(ax + o * w * .1, a[1] - 1), (ax + o * w * .55, a[1] - 3), (ax + o * w * .85, a[1] - 1)], 'boot_sh' if not far else INK, v.a.fine)
    l, r = min(heel, toe) - 1.5, max(heel, toe) + 1.5; p.shape([c(l, top), c(r, top), (r + .8, floor - 3), c(r - 2, floor), c(l + 2, floor), (l - .8, floor - 3)], 'sole')
    m, w = along(t + 12), s.fold; p.shape([c(m - w * .95, t), (m, t + 2.5), c(m + w * .95, t), (m + w * 1.02, t + 13), c(m + w * .97, f0), (m, f0 + 2.5), c(m - w * .97, f0), (m - w * 1.02, t + 13)], boot, ([c(m + 9, t - 4), c(m + 10, f0 + 6), c(m + 40, f0 + 6), c(m + 40, t - 4)], 'boot_sh'))
    x = along(352) + (o * 9 if v.view in ('front', 'back') else (-1 if i == 0 else 9)); half = 6.5 if (i == 0 or v.view == 'side') else 4.5
    if not (v.view == 'side' and i): p.shape([c(x - half, 345), c(x + half, 345), c(x + half, 359), c(x - half, 359)], 'gold'); p.shape([c(x - half * .4, 349), c(x + half * .4, 349), c(x + half * .4, 355), c(x - half * .4, 355)], 'boot_sh', line=False)

def draw_hand(p, v, i):
    """Relaxed: a palm, four fingers that hang together, and a thumb toward ``v.thumb``."""
    J, w = v.arms[i], v.s.wrist; (x, y), (fx, fy) = J['wrist'], J['finger']; t = v.thumb[i]; L = fy - y
    P = lambda k, d: (x + (fx - x) * d + t * w * k, y + L * d); r = w * .31
    fingers = [(-.8, .9, .58), (-.3, 1.02, .55), (.2, 1.06, .53), (.66, .98, .54)]       # across the palm, how far down the tip is, where it leaves the palm
    palm = [P(-.72, -.12), P(.72, -.12), P(.86, .1), P(.98, .3), P(.92, .56), P(.4, .68), P(-.5, .68), P(-1.05, .56), P(-1.02, .3), P(-.88, .1)]
    shapes = [(palm, 'skin'), (bar(P(.62, .2), P(1.38, .5), r * 1.15, r * 1.05), 'skin'), (bar(P(1.38, .5), P(1.3, .72), r * 1.05, r * .85), 'skin')]
    shapes += [(bar(P(k, base - .08), P(k * .72 + .34, tip - .05), r, r * .86), 'skin') for k, tip, base in fingers]
    ink_then_fill(p, shapes)
    for (k, tip, base), (k2, tip2, _) in zip(fingers, fingers[1:]): m = (k + k2) / 2; p.mark([P(m, base + .08), P(m * .72 + .34, min(tip, tip2) - .03)], width=v.a.fine * .8)

def cuff(p, v, i):
    s, J = v.s, v.arms[i]; E, W = J['elbow'], J['wrist']; dx, dy = W[0] - E[0], W[1] - E[1]; n = math.hypot(dx, dy); u = dx / n, dy / n; l, g = s.cuff_length, s.cuff
    q = lambda k, w: (W[0] + u[0] * k - u[1] * w, W[1] + u[1] * k + u[0] * w); far = i and v.view == 'quarter'
    p.shape([c(*q(-l + 2, g * .9)), c(*q(2, g)), q(4.5, 0), c(*q(2, -g)), c(*q(-l + 2, -g * .9)), q(-l - 1, 0)], 'cuff_sh' if far else 'cuff', ([q(-l - 4, -g * .4), q(9, -g * .35), c(*q(9, -g * 2)), c(*q(-l - 4, -g * 2))], 'cuff_sh'))
    return q(-l * .6, 0)

def draw_arm(p, v, i):
    s, J = v.s, v.arms[i]; S, E = J['shoulder'], J['elbow']; col = 'coat'
    draw_hand(p, v, i); end = cuff(Pen(1, 1), v, i); ink_then_fill(p, [(bar(S, E, s.sleeve, s.elbow, s.sleeve * .94), col), (bar(E, end, s.elbow, s.elbow * 1.05), col)]); cuff(p, v, i)
    t = v.thumb[i] if v.view != 'front' else (-1 if i else 1); p.mark([(E[0] - t * 5, E[1]), (E[0] + t * 5, E[1] + 4)], 'coat_sh' if col == 'coat' else INK, v.a.fine)

def draw_shoulder(p, v, i):
    """The coat over the top of the sleeve: one slope from the collar, and no line until the armpit."""
    e, S, w = v.edges[i], v.arms[i]['shoulder'], v.s.sleeve; o = 1 if i else -1; n = e['neck']; col = 'coat'
    ring = lambda g, k: (S[0] + o * (w + k) * math.cos(math.radians(g)), S[1] - (w + k) * math.sin(math.radians(g)))       # on the round top of the sleeve
    top = lambda k: [(n[0], n[1] - k), ((n[0] * .55 + S[0] * .45), (n[1] * .55 + (S[1] - w) * .45) - k), ring(78, k), ring(52, k), ring(26, k)]
    t = top(0); p.shape([c(n[0] - o * 4, n[1] + 6), c(*n), *t[1:4], c(*t[4]), c(S[0] + o * w * .7, S[1] + 6), c(S[0] - o * w * .72, S[1] + (10 if i and v.view == 'quarter' else 6))], col, line=False)
    p.mark(top(v.a.line / 2), width=v.a.line); v.body_paths.append(smooth([c(n[0] - o * 4, n[1] + 6), c(*n), *t[1:4], c(*t[4]), c(S[0] + o * w * .7, S[1] + 6), c(S[0] - o * w * .72, S[1] + 6)])); v.shoulder_lines.append(top(v.a.line / 2))

def draw_shoulder_back(p, v, i):
    """From the back her right arm is on the right."""
    q = Placed(v.a, 'front'); draw_shoulder(p, q, 1 - i); v.body_paths += q.body_paths; v.shoulder_lines += q.shoulder_lines

# ---- trunk ------------------------------------------------------------------

def draw_pelvis(p, v):
    """Hips and crotch: one mass that both legs come out of. It shows in the opening of the coat."""
    L, R = v.edges; x, y = v.crotch; hl, hr = L['hip'][0] + 4, R['hip'][0] - 4; f = (x + v.split[0]) / 2
    p.shape([c(L['waist'][0] + 4, 130), (hl, 160), (hl + 1, 185), (x - 14, y + 3), (x, y - 3), (x + 14, y + 3), (hr - 1, 185), (hr, 160), c(R['waist'][0] - 4, 130)], 'trousers', ([c(f + 6, 120), (f + 9, 170), c(x + 6, y + 6), c(200, y), c(200, 120)], 'trousers_sh'), line=False)
    p.mark([(v.split[0], 140), (f + 2, 180), (x, y - 3)], width=v.a.fine)
    for o in (-1, 1): p.mark([(x, y - 3), (x + o * 8, y - 9), (x + o * 15, y - 19)], width=v.a.fine)

def draw_coat(p, v):
    L, R = v.edges; sx, sy = v.split; side = v.view == 'side'
    run = lambda e: [c(*e['neck']), e['shoulder'], e['armpit'], e['bust'], e['under'], e['waist'], ((e['waist'][0] * .45 + e['hip'][0] * .55), (e['waist'][1] + e['hip'][1]) / 2), e['hip'], c(*e['hem_side'])]
    dark = ([c(R['under'][0] - 1, 78), (R['under'][0] - 6, 84), (R['waist'][0] - 7, 99), (R['hip'][0] - 10, 146), c(R['hem_side'][0] - 12, 240), c(300, 260), c(300, 40)], 'coat_sh')
    lining = lambda e, o: p.shape([c(sx, sy), c(e['hip'][0], 146), c(e['hem_side'][0] - o * 3, e['hem_side'][1] - 6), c(sx, e['hem_side'][1] - 8)], 'lining')
    if side:
        p.shape([c(R['waist'][0] - 2, 112), (R['hip'][0] + 3, 150), (R['hem_side'][0], R['hem_side'][1] - 8), c(R['hem_side'][0] - 5, R['hem_side'][1] + 8), c(*R['hem_front']), (sx - 1, 160)], 'coat_sh')
        pts = run(L) + [((L['hem_side'][0] + L['hem_front'][0]) / 2, (L['hem_side'][1] + L['hem_front'][1]) / 2 + 3), c(*L['hem_front']), (sx - 4, 172), c(sx, sy)] + [R['waist'], R['under'], R['bust'], R['armpit'], R['shoulder'], c(*R['neck'])]; p.shape(pts, 'coat'); v.body_paths.append(smooth(pts))
    else:
        near = [((L['hem_side'][0] + L['hem_front'][0]) / 2, (L['hem_side'][1] + L['hem_front'][1]) / 2 + 3), c(*L['hem_front']), ((sx * .55 + L['hem_front'][0] * .45), 178), c(sx, sy)]
        far = [((sx * .55 + R['hem_front'][0] * .45), 178), c(*R['hem_front']), ((R['hem_side'][0] + R['hem_front'][0]) / 2, (R['hem_side'][1] + R['hem_front'][1]) / 2 + 2)]
        pts = run(L) + near + far + run(R)[::-1]; p.shape(pts, 'coat', dark); v.body_paths.append(smooth(pts)); p.mark([(sx, 74), (sx, 100), (sx, sy)], width=v.a.line * .8)

def draw_coat_back(p, v):
    """The back: a seam down the middle, a seam at the waist, a vent below it, and the turned-down collar."""
    L, R = v.edges; run = lambda e: [c(*e['neck']), e['shoulder'], e['armpit'], (e['armpit'][0] * .98, 62), e['under'], e['waist'], ((e['waist'][0] * .45 + e['hip'][0] * .55), (e['waist'][1] + e['hip'][1]) / 2), e['hip'], c(*e['hem_side'])]
    hem = v.s.coat_length; pts = run(L) + [(-35, 214 + hem), c(-9, 219 + hem), (-3, 180), c(0, 158), (3, 180), c(9, 219 + hem), (35, 214 + hem)] + run(R)[::-1]; p.shape(pts, 'coat'); v.body_paths.append(smooth(pts))
    p.mark([(0, 24), (0, 90), (0, 158)], width=v.a.line * .7); y = v.edges[0]['waist'][1] + 4; w = abs(L['waist'][0]) - 1; p.mark([(-w, y - 1), (0, y + 2), (w, y - 1)], width=v.a.line * .7)
    for o in (-1, 1): p.mark([(o * 33, 52), (o * 29, 72), (o * 19, 98)], 'coat_sh', v.a.fine)
def draw_collar_back(p, v):
    p.shape([c(-16, 9), (0, 7), c(16, 9), c(25, 23), (0, 20), c(-25, 23)], 'lapel', ([c(-30, 18), (0, 16), c(30, 18), c(30, 30), c(-30, 30)], 'lapel_sh'))

def draw_bust(p, v):
    """The outline of the coat has the shape. Inside it there is only one soft fold under each breast."""
    for i, (x, y, r) in enumerate(v.breasts):
        if v.s.bust <= 0 or (i and v.view == 'quarter'): continue
        o = 1 if i else -1; low = y + r * 1.05; p.mark([(x + o * r * .62, low - 2.6), (x + o * r * .2, low - .4), (x - o * r * .3, low - .8)], 'coat_sh', v.a.fine * .9)

NECK = 14               # half width of her neck. The shirt collar goes round it.
def draw_neck(p, v):
    m = v.neck; w = NECK; p.shape([c(m - w, -14), c(m - w, 10), (m, 15), c(m + w, 10), c(m + w, -14)], 'skin', ([c(m - w - 3, -8), (m, 6), c(m + w + 3, 3), c(m + w + 3, -20), c(m - w - 3, -20)], 'skin_sh'))

def draw_shirt(p, v):
    """The shirt in the V of the coat, and its collar: a band that goes round the neck and sits inside the lapels."""
    near = v.lapels[0]; far = v.lapels[1] or dict(point=near['point'], inner_low=v.edges[1]['armpit'], inner_top=(24, 24), top=(22, 12)); m, w = v.neck, NECK + .6; tilt = 3 if v.view == 'side' else 0
    p.shape([c(m - w, 14), c(m + w, 14 + tilt), far['inner_top'], far['inner_low'], c(*near['point']), near['inner_low'], near['inner_top']], 'knit', ([c(m + 7, 10), (m + 9, 40), c(near['point'][0] + 1, 78), c(120, 78), c(120, 0)], 'knit_sh'))
    p.shape([c(m - w, 7 - tilt), (m - w * .55, 10.6 - tilt * .5), (m, 12), (m + w * .55, 10.8 + tilt * .6), c(m + w, 7.4 + tilt), c(m + w, 20 + tilt), (m + w * .55, 23.6 + tilt * .6), (m, 25), (m - w * .55, 23.4 - tilt * .5), c(m - w, 19.6 - tilt)], 'knit', ([c(m + 6, 5), c(m + 7, 32), c(m + 40, 32), c(m + 40, 5)], 'knit_sh'))

def draw_lapel(p, v, i):
    q = v.lapels[i]; n = lambda k: c(*q[k]); o = 1 if i else -1
    p.shape([n('top'), q['inner_top'], q['inner_low'], n('point'), q['belly'], n('tip'), n('notch'), n('collar_tip'), n('low')], 'lapel',
            ([n('top'), q['inner_top'], q['inner_low'], n('point'), (q['inner_low'][0] + o * 4, q['inner_low'][1] + 5), (q['inner_top'][0] + o * 4.5, q['inner_top'][1] + 4)], 'lapel_sh'))

def draw_buttons(p, v):
    for x, y in v.buttons: p.disc(x, y, 5 if v.view != 'side' else 3.6, 6, 'gold', v.a.line * .8)

def draw_strap(p, v):
    """It comes over (or round) the edge of her body, lies on the coat, and goes in behind the flap of the satchel.
    ``v.strap`` is (a place past the edge, the satchel end, how much it bends over her chest)."""
    q = Pen(p.line, p.fine); a, b, bend = v.strap; band(q, a, b, 5, bend)
    if v.view == 'front': band(q, (-47, 116), (-35, 143), 4.5, 0)         # the other end, from behind her hip
    Pen.count += 1; k = f'k{Pen.count}'; p.out.append(f'<clipPath id="{k}">' + ''.join(f'<path d="{d}"/>' for d in v.body_paths) + f'</clipPath><g clip-path="url(#{k})">{"".join(q.out)}</g>')
    for line in v.shoulder_lines: p.mark(line, width=v.a.line)

def band(p, a, b, w, bend):
    """A flat strap of half width w. ``bend`` moves its middle to the right of the line from a to b."""
    n = math.hypot(b[0] - a[0], b[1] - a[1]); i, j = (b[1] - a[1]) / n, -(b[0] - a[0]) / n
    f = lambda t, k: (a[0] + (b[0] - a[0]) * t + i * (k * w + bend * 4 * t * (1 - t)), a[1] + (b[1] - a[1]) * t + j * (k * w + bend * 4 * t * (1 - t))); ts = (0, .25, .5, .75, 1); o = 1 if i > 0 else -1
    side = lambda k: [f(t, k) for t in ts]; e = side(-1) + side(1)[::-1]; e = [c(*q) if m in (0, 4, 5, 9) else q for m, q in enumerate(e)]
    s = side(.45) + side(3)[::-1]; p.shape(e, 'leather', ([c(*q) if m in (0, 4, 5, 9) else q for m, q in enumerate(s)], 'leather_sh'))

def draw_satchel(p, v):
    """Flat against her hip and under her cuff. The strap goes in behind the flap."""
    x, y, w, lean = v.bag; h = 53; t = math.radians(lean); P = lambda i, j: (x + i * math.cos(t) - j * math.sin(t), y + i * math.sin(t) + j * math.cos(t)); K = lambda i, j: c(*P(i, j))
    p.shape(rounded([P(-w * .95, 12), P(w + 1, 12), P(w * .97, h + 5.5), P(-w * .9, h + 5.5)], 8), 'coat_sh', line=False)
    body, flap = [P(-w * .97, 0), P(w * .97, 0), P(w, h), P(-w, h)], [P(-w * .97, 0), P(w * .8, 0), P(w * .62, h * .54), P(-w, h * .54)]
    p.shape(rounded(body, 7), 'leather', ([K(w * .66, -4), K(w * .66, h * .7), K(w * .45, h + 5), K(w * 2, h + 5), K(w * 2, -4)], 'leather_sh'))
    p.shape(rounded(flap, 6.5), 'leather')
    if v.view != 'back': p.shape(rounded([P(-6.5, h * .43), P(6, h * .43), P(6, h * .67), P(-6.5, h * .67)], 1.8), 'gold')

def draw_head(p, v):
    h = H.Alice(face=v.a.face, hair=v.a.hair, line=v.a.line * .198, fine=v.a.fine * .198); f = dict(front=H.draw_head_front, quarter=H.draw_head, side=H.draw_head_side, back=H.draw_head_back)[v.view]
    p.out.append(f'<g id="head" transform="translate({v.head} 0)">{"".join(f(h))}</g>')

def figure(a, view):
    v = Placed(a, view); p = Pen(a.line, a.fine); side = view == 'side'
    if view == 'back':
        draw_leg(p, v, 1); draw_leg(p, v, 0); draw_pelvis(p, v); draw_arm(p, v, 1); draw_arm(p, v, 0); draw_neck(p, v); draw_coat_back(p, v)
        for i in (0, 1): draw_shoulder_back(p, v, i)
        draw_strap(p, v); draw_collar_back(p, v); draw_satchel(p, v); draw_hand(p, v, 0); cuff(p, v, 0); draw_head(p, v); return ''.join(p.out)
    draw_leg(p, v, 1); draw_leg(p, v, 0); draw_pelvis(p, v)
    if not side: draw_arm(p, v, 1)
    if view == 'front': draw_arm(p, v, 0)
    draw_coat(p, v); draw_bust(p, v); draw_neck(p, v); draw_shirt(p, v)
    if not side: draw_shoulder(p, v, 1)
    if view == 'quarter': draw_arm(p, v, 0)
    if not side: draw_shoulder(p, v, 0)
    draw_strap(p, v)
    if not side: draw_lapel(p, v, 1)
    draw_lapel(p, v, 0); draw_buttons(p, v)
    draw_satchel(p, v)
    if side: draw_arm(p, v, 0)
    else: draw_hand(p, v, 0); cuff(p, v, 0)
    draw_head(p, v); return ''.join(p.out)

if __name__ == '__main__':
    import sys
    from PIL import Image, ImageDraw, ImageFont
    from alice import picture
    r = Image.open('turnaround.webp').convert('RGB'); k = 1.78; box = (-100, -106, 200, 528); s = 1.72; W, HH = round(200 * s), round(528 * s); font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
    o = Image.new('RGB', (8 * (W + 6) + 6, HH + 50), (48, 52, 66)); d = ImageDraw.Draw(o); x = 6
    for name, cx in (('front', 275), ('quarter', 597), ('side', 935), ('back', 1271)):
        crop = r.crop((round(cx - 100 * k), round(203 - 106 * k), round(cx + 100 * k), round(203 + 422 * k))).resize((W, HH), Image.LANCZOS)
        for t, m in (('Reference', crop), ('Mine', picture(figure(Alice(), name), box, s, '#d9dbe2'))): o.paste(m.resize((W, HH)), (x, 44)); d.text((x + 6, 8), t, font=font, fill='white'); x += W + 6
    o.save(sys.argv[1])
