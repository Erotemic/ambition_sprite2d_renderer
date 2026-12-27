"""Alice's body and clothes, as one solid that is turned to each view.

Units: her head is 100 high, the chin is y = 0 and +y is down. ``x`` is to the
viewer's right when she faces the viewer. ``z`` is toward where she looks.
A view is a turn: 0 is the front, 40 is three quarter, 90 is the side.

The trunk is a stack of ``Section``s. ``on(y, around)`` is a point on its
surface: ``around`` is 0 at the middle of her front, negative toward her right
(the satchel side) and positive toward her left. Clothes are placed with it,
so a thing on her hip stays on her hip in each view.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, field
import alice_head as H
import heads as traced           # front and side heads: rough shapes, to be drawn from measures later
from alice_head import C, INK, Pen, c, smooth

@dataclass(frozen=True)
class Body:
    """Heights are from the chin. Widths are half widths."""
    neck: float = 13
    shoulder_y: float = 45;  shoulder: float = 43;  shoulder_z: float = -7
    bust_y: float = 62;      bust: float = 36;      bust_front: float = 46
    waist_y: float = 108;    waist: float = 27;     waist_front: float = 30
    hip_y: float = 165;      hip: float = 42;       leg_apart: float = 19
    knee_y: float = 285;     knee_apart: float = 29
    ankle_y: float = 418;    ankle_apart: float = 38
    floor_y: float = 448
    upper_arm: float = 65;   forearm: float = 71;   hand: float = 50
    arm_out: float = 10      # degrees of the upper arm from straight down
    elbow_out: float = 19    # and of the forearm
    sleeve: float = 13.5;     wrist: float = 11
    thigh: float = 20;       knee: float = 12.5;    calf: float = 16.5

@dataclass(frozen=True)
class Coat:
    collar_y: float = 12
    close_y: float = 82      # the point of the V
    buttons: tuple = (108, 132)
    hem_y: float = 236;  hem: float = 60;  hem_front: float = 48;  hem_back: float = -40
    open_angle: float = 20   # how far each front edge is from the middle at the hem
    lapel: float = 27        # how far the lapel goes toward the shoulder, in degrees
    cuff: float = 17;    cuff_length: float = 31

@dataclass(frozen=True)
class Boots:
    top_y: float = 342;  fold: float = 28;  fold_width: float = 20.5
    shaft: float = 14; toe: float = 52;   heel: float = 11;  toe_out: float = 24;  sole: float = 9

@dataclass(frozen=True)
class Satchel:
    around: float = -74; y: float = 150;  width: float = 26;  height: float = 57;  strap: float = 5.5

@dataclass(frozen=True)
class Alice:
    face: H.Face = field(default_factory=H.Face)
    hair: H.Hair = field(default_factory=H.Hair)
    body: Body = field(default_factory=Body)
    coat: Coat = field(default_factory=Coat)
    boots: Boots = field(default_factory=Boots)
    satchel: Satchel = field(default_factory=Satchel)
    line: float = 3.6
    fine: float = 2.2

class Turned:
    """Her solid seen from one side."""
    def __init__(self, a, turn):
        b, k = a.body, a.coat; self.a, self.turn = a, turn; t = math.radians(turn); self.cos, self.sin = math.cos(t), math.sin(t)
        # y, half width, front, back
        self.rows = [(0, b.neck, 24, -2), (k.collar_y, b.neck + 6, 27, -10), (b.shoulder_y - 16, b.shoulder * .8, 31, -22), (b.shoulder_y + 3, b.shoulder * .9, 38, -25), (b.bust_y, b.bust, b.bust_front, -22),
                     (b.waist_y, b.waist, b.waist_front, -20), (b.hip_y, b.hip + 2, b.waist_front + 7, -32), (k.hem_y, k.hem, k.hem_front, k.hem_back)]
    def at(self, x, z): return x * self.cos + z * self.sin
    def seen(self, around):
        """``around``, but not past the edge that is in view."""
        return max(-90 - self.turn, min(90 - self.turn, around))
    def section(self, y):
        r = self.rows; y = min(max(y, r[0][0]), r[-1][0]); i = next(i for i in range(len(r) - 1) if y <= r[i + 1][0]); p, q = r[i], r[i + 1]
        u = (y - p[0]) / (q[0] - p[0]); u = u * u * (3 - 2 * u); w, f, k = (p[j] + (q[j] - p[j]) * u for j in (1, 2, 3)); return w, (f + k) / 2, (f - k) / 2
    def on(self, y, around, off=0):
        w, mid, deep = self.section(y); g = math.radians(around); return self.at((w + off) * math.sin(g), mid + (deep + off) * math.cos(g)), y
    def edge(self, y, side):
        w, mid, deep = self.section(y); return self.at(0, mid) + side * math.hypot(w * self.cos, deep * self.sin), y

# ---- limbs ------------------------------------------------------------------

def bar(p, q, a, b, mid=None, bulge=.5):
    """A limb segment from p to q with half widths a and b, round at each end."""
    dx, dy = q[0] - p[0], q[1] - p[1]; n = math.hypot(dx, dy); ux, uy = dx / n, dy / n; vx, vy = -uy, ux; m = (a + b) / 2 if mid is None else mid
    f = lambda s, w: (p[0] + ux * s + vx * w, p[1] + uy * s + vy * w)
    return [f(-a * .9, 0), f(0, a), f(n * bulge, m), f(n, b), f(n + b * .9, 0), f(n, -b), f(n * bulge, -m), f(0, -a)]

def ink_then_fill(p, shapes):
    """Several shapes as one: the line is only round all of them."""
    for pts, _fill in shapes: p.out.append(f'<path d="{smooth(pts)}" fill="{INK}" stroke="{INK}" stroke-width="{p.line * 2}"/>')
    for pts, fill in shapes: p.shape(pts, fill, line=False)

def joints(v, side):
    """Screen places of the joints. side -1 is her right."""
    b = v.a.body; out, z = side, b.shoulder_z; J = {}
    J['shoulder'] = (b.shoulder * out, b.shoulder_y, z); s = math.sin(math.radians(b.arm_out)), math.cos(math.radians(b.arm_out)); e = math.sin(math.radians(b.elbow_out)), math.cos(math.radians(b.elbow_out))
    J['elbow'] = (out * (b.shoulder + s[0] * b.upper_arm), b.shoulder_y + s[1] * b.upper_arm, z - 6)
    J['wrist'] = (J['elbow'][0] + out * e[0] * b.forearm, J['elbow'][1] + e[1] * b.forearm, z - 8)
    J['finger'] = (J['wrist'][0] + out * e[0] * b.hand * .3, J['wrist'][1] + b.hand, z - 6)
    J['hip'] = (b.leg_apart * out, b.hip_y, 0); J['knee'] = (b.knee_apart * out, b.knee_y, 1); J['ankle'] = (b.ankle_apart * out, b.ankle_y, -9)
    return {n: (v.at(x, zz), y) for n, (x, y, zz) in J.items()}

def draw_leg(p, v, side, far):
    b, o = v.a.body, v.a.boots; J = joints(v, side); cloth, boot = ('trousers_sh', 'boot_sh') if far else ('trousers', 'boot')
    ink_then_fill(p, [(bar(J['hip'], J['knee'], b.thigh, b.knee), cloth), (bar(J['knee'], J['ankle'], b.knee, b.knee * .8, b.calf, .28), cloth)])
    along = lambda y: J['knee'][0] + (J['ankle'][0] - J['knee'][0]) * (y - b.knee_y) / (b.ankle_y - b.knee_y)
    # the foot: heel and toe are turned with her, both soles are on the floor
    x, y = J['ankle']; d = math.radians(v.turn + o.toe_out * side * (v.cos if v.turn < 80 else 0)); toe, heel = o.toe * math.sin(d), -o.heel * math.sin(d); f, s = b.floor_y, o.sole
    s_ = 1 if toe >= 0 else -1; T, K = x + toe + s_ * 9, x + heel - s_ * 10
    top = f - s
    p.shape([c(along(368) - o.shaft, 368), (along(395) - o.shaft * .94, 395), *([(K, top - 14), c(K, top + 2), c(T, top + 2), (T - 1, top - 10), (x + toe * .62 + 6, top - 19), (x + toe * .22 + o.shaft * .85, top - 29)] if s_ > 0 else [(x + toe * .22 - o.shaft * .85, top - 29), (x + toe * .62 - 6, top - 19), (T + 1, top - 10), c(T, top + 2), c(K, top + 2), (K, top - 14)]),
             (along(395) + o.shaft * .94, 395), c(along(368) + o.shaft, 368)], boot,
            ([c(along(360) + 5, 360), (along(395) + 5, 395), (x + 6, top + 8), c(x + 60, top + 8), c(x + 60, top - 40), c(along(395) + 30, 360)], 'boot_sh') if s_ < 0 or v.turn < 10 else ([c(along(360) + 7, 360), (along(395) + 7, 395), c(along(400) + 9, 412), c(along(395) + 30, 400), c(along(395) + 30, 360)], 'boot_sh'))
    lo, hi = min(T, K), max(T, K); p.shape([c(lo - 1, top), c(hi + 1, top), (hi + 1.5, f - 3), c(hi - 2, f), c(lo + 2, f), (lo - 1.5, f - 3)], 'sole')
    t, w = o.top_y, o.fold_width; m = along(t + o.fold / 2)
    p.shape([c(m - w * .94, t), (m, t + 3), c(m + w * .94, t), (m + w * 1.02, t + o.fold * .5), c(m + w, t + o.fold), (m, t + o.fold + 3), c(m - w, t + o.fold), (m - w * 1.02, t + o.fold * .5)], boot, ([c(m + 7, t - 4), c(m + 9, t + o.fold + 8), c(m + 40, t + o.fold + 8), c(m + 40, t - 4)], 'boot_sh'))
    x0 = along(384) + (side * 10 if v.turn < 10 else (8 if v.turn < 80 else 0)); p.shape([c(x0 - 6, 377), c(x0 + 6, 377), c(x0 + 6, 391), c(x0 - 6, 391)], 'gold'); p.shape([c(x0 - 2, 381), c(x0 + 2, 381), c(x0 + 2, 387), c(x0 - 2, 387)], 'boot_sh', line=False)

def draw_hand(p, v, side, far):
    """Relaxed: a palm, a thumb toward her front, and the fingers together."""
    J = joints(v, side); (x, y), (fx, fy) = J['wrist'], J['finger']; w = v.a.body.wrist; t = 1 if v.turn > 20 else -side; L = fy - y; skin = 'skin_sh' if far else 'skin'     # t: where the thumb is
    X = lambda k, d: x + (fx - x) * d + t * w * k; Y = lambda d: y + L * d
    p.shape([(X(.5, .1), Y(.12)), (X(1.3, .3), Y(.36)), (X(1.45, .6), Y(.66)), (X(1.05, .6), Y(.76)), (X(.6, .5), Y(.5))], skin)          # thumb
    p.shape([c(X(-.75, 0), y - 4), c(X(.75, 0), y - 4), (X(1, .3), Y(.34)), (X(.85, .65), Y(.68)), (X(.55, 1), Y(.96)), (X(.05, 1), Y(1)), (X(-.6, .95), Y(.9)), (X(-1, .5), Y(.5))], skin)
    p.shape([(X(.3, .1), Y(.16)), (X(1.1, .3), Y(.34)), (X(.9, .4), Y(.5)), (X(.2, .3), Y(.42))], skin, line=False)
    p.mark([(X(.1, .8), Y(.68)), (X(.12, 1), Y(.92))])

def draw_arm(p, v, side, far):
    """Sleeve, cuff and hand. The top of the sleeve and the shoulder of the coat are one shape."""
    b, k = v.a.body, v.a.coat; J = joints(v, side); col = 'coat_sh' if far else 'coat'; S, E, W = J['shoulder'], J['elbow'], J['wrist']
    draw_hand(p, v, side, far)
    dx, dy = W[0] - E[0], W[1] - E[1]; n = math.hypot(dx, dy); u = (dx / n, dy / n); q = lambda s, w: c(W[0] + u[0] * s - u[1] * w, W[1] + u[1] * s + u[0] * w); g, l = k.cuff, k.cuff_length
    ink_then_fill(p, [(bar(S, E, b.sleeve, b.sleeve * .86, b.sleeve * .98), col), (bar(E, q(-l * .7, 0)[:2], b.sleeve * .86, b.sleeve * .84), col)])
    p.shape([q(-l + 4, g * .92), q(4, g), q(4, -g), q(-l + 4, -g * .92)], 'cuff_sh' if far else 'cuff', ([q(-l, -g * .35), q(8, -g * .3), q(8, -g * 2), q(-l, -g * 2)], 'cuff_sh'))
    p.mark([(E[0] - 7, E[1] + 1), (E[0] + 3, E[1] + 4)], 'coat_sh', v.a.fine)

def draw_shoulder(p, v, side, far):
    """The slope from the collar to the sleeve. It covers the line between the coat and the sleeve, down to the armpit."""
    b = v.a.body; S = joints(v, side)['shoulder']; col = 'coat_sh' if far else 'coat'; n = v.on(20, v.seen(side * 84)); m = v.on(46, v.seen(side * 48)); w = b.sleeve; o = 1 if S[0] > n[0] else -1
    p.mark([n, ((n[0] + S[0]) / 2, (n[1] + S[1] - w) / 2 - 1.5), (S[0] + o * w * .25, S[1] - w - .8), (S[0] + o * w * .95, S[1] - w * .1)], width=v.a.line * 2)
    p.shape([c(*n), ((n[0] + S[0]) / 2, (n[1] + S[1] - w) / 2), (S[0] + o * w * .25, S[1] - w + .6), (S[0] + o * w * .92, S[1] - w * .1), c(S[0] + o * w * .6, S[1] + 9), c(S[0] - o * w * .55, S[1] + 9), c(*m)], col, line=False)

# ---- trunk ------------------------------------------------------------------

def outline(v, ys, inset=0):
    """Both edges of the trunk through the heights ``ys``."""
    return [(v.edge(y, -1)[0] + inset, y) for y in ys], [(v.edge(y, 1)[0] - inset, y) for y in ys]

def draw_lining(p, v):
    k = v.a.coat; L, R = outline(v, [150, 190, k.hem_y - 16], 3); p.shape([c(*L[0]), L[1], c(*L[2]), c(*R[2]), R[1], c(*R[0])], 'lining')

def draw_coat(p, v):
    """The coat body and its two front panels, open below the last button."""
    a, b, k = v.a, v.a.body, v.a.coat; ys = [b.shoulder_y - 14, b.shoulder_y + 8, b.bust_y, 84, b.waist_y, 134, b.hip_y, 200]; L, R = outline(v, ys); split = k.buttons[-1] + 8
    front = lambda y, s: v.on(y, s * k.open_angle * max(0, (y - split) / (k.hem_y - split)))
    hem = lambda s: (v.edge(k.hem_y - 15, s)[0], k.hem_y - 15)
    g = 58 - v.turn * .55
    neck = v.on(k.collar_y, -80), v.on(k.collar_y, 80)
    dark = lambda side: ([c(*v.on(56, g + 8)), v.on(84, g + 6), v.on(b.waist_y, g - 6), v.on(170, g + 2), c(*v.on(k.hem_y + 10, g + 8)), c(400, k.hem_y), c(400, 40)], 'coat_sh')
    if v.turn < 80:
        p.shape([c(*neck[0]), *L, c(*hem(-1)), (front(k.hem_y, -1)[0] - 22, k.hem_y - 3), c(*front(k.hem_y, -1)), front(190, -1), c(*front(split, 0)), front(190, 1), c(*front(k.hem_y, 1)), c(*hem(1)), *R[::-1], c(*neck[1])], 'coat', dark(1))
        p.mark([v.on(k.close_y, 0), v.on(b.waist_y, 0), v.on(split, 0)], width=a.fine)
    else:
        p.shape([c(*neck[0]), *L, c(*hem(-1)), (v.at(0, 0), k.hem_y - 4), c(v.at(0, 22), k.hem_y), (v.at(0, 28), 190), c(*v.edge(split, 1)), *R[4::-1], c(*neck[1])], 'coat')
    for s in (-1, 1):                                  # the fold under the bust
        if s * v.turn < 80 and not (s > 0 and v.turn > 60): p.mark([v.on(b.bust_y + 20, s * 52), v.on(b.bust_y + 26, s * 34), v.on(b.bust_y + 25, s * 18)], 'coat_sh', a.fine)

def draw_neck(p, v):
    b = v.a.body; L, R = v.at(0, 11) - b.neck, v.at(0, 11) + b.neck
    p.shape([c(L, -14), c(L, 16), (v.at(0, 11), 21), c(R, 16), c(R, -14)], 'skin', ([c(L - 3, -5), ((L + R) / 2, 9), c(R + 3, 6), c(R + 3, -20), c(L - 3, -20)], 'skin_sh'))

def draw_knit(p, v):
    k = v.a.coat; y = k.collar_y; e = lambda yy, s, i=0: (v.edge(yy, s)[0] - s * i, yy)
    p.shape([c(*e(y + 2, -1)), c(*e(y + 2, 1)), v.on(48, v.seen(26)), c(*v.on(k.close_y + 3, 0)), v.on(48, -26)], 'knit', ([c(*v.on(y, 18)), c(*v.on(k.close_y, 4)), c(400, 80), c(400, 0)], 'knit_sh'))
    mid = lambda yy: ((e(yy, -1)[0] + e(yy, 1)[0]) / 2, yy)
    p.shape([c(*e(y - 3, -1, 2)), mid(y + 5), c(*e(y - 3, 1, 2)), c(*e(y + 10, 1, 1)), mid(y + 19), c(*e(y + 10, -1, 1))], 'knit', ([c(mid(y)[0] + 8, y - 8), c(mid(y)[0] + 9, y + 30), c(400, 60), c(400, 0)], 'knit_sh'))

def draw_lapel(p, v, s):
    """From the back of the collar down to the point of the V, with a notch."""
    k = v.a.coat; y, g = k.collar_y, k.lapel; at = lambda yy, r, off=0: v.on(yy, v.seen(s * r), off); wide = 1 + .3 * v.sin; back = 84 + (v.turn * .62 if s < 0 else 0)
    inner = [c(*at(y - 3, back)), at(y + 9, back * .55), at(36, 22), at(58, 10), c(*at(k.close_y, 0))]
    outer = [at(64, g * .8), c(*at(45, (g + 24) * wide, 1)), c(*at(38, (g + 7) * wide, 1)), c(*at(33, (g + 36) * wide, 1)), at(y + 13 + 6 * v.sin, min(back, (g + 62) * wide), 1), c(*at(y + 6 + 10 * v.sin, back, 1))]
    p.shape(inner + outer, 'lapel', ([c(*at(y - 6, back)), at(y + 12, back * .55), at(37, 28), at(58, 14), c(*at(k.close_y, 3)), c(*at(k.close_y, -8)), c(*at(20, 8))], 'lapel_sh'))

def draw_buttons(p, v):
    for y in v.a.coat.buttons: x, y = v.on(y, 9); p.disc(x, y, 5 * max(.6, v.cos), 6, 'gold', v.a.line * .8)

def draw_strap(p, v):
    """Straight, from her left shoulder to the satchel on her right hip."""
    q = v.a.satchel; w = q.strap; (x0, y0), (x1, y1) = (v.on(24, v.seen(72), 1) if v.turn < 60 else v.on(76, -4, 1)), v.on(q.y + 3, q.around + 14, 4); n = math.hypot(x1 - x0, y1 - y0); a, b = (y1 - y0) / n * w, -(x1 - x0) / n * w
    sag = lambda t, k: (x0 + (x1 - x0) * t + a * k, y0 + (y1 - y0) * t + b * k + 2)
    p.shape([c(x0 - a, y0 - b), sag(.5, -1), c(x1 - a, y1 - b), c(x1 + a, y1 + b), sag(.5, 1), c(x0 + a, y0 + b)], 'leather', ([c(x0 + a * .3, y0 + b * .3), c(x1 + a * .3, y1 + b * .3), c(x1 + a * 3, y1 + b * 3), c(x0 + a * 3, y0 + b * 3)], 'leather_sh'))

def draw_satchel(p, v):
    q = v.a.satchel; x, y = v.on(q.y, q.around, 8); w, h = q.width, q.height
    p.shape([c(x - w, y), c(x + w, y - 1), (x + w * 1.06, y + h * .5), c(x + w * .96, y + h - 2), (x, y + h + 2), c(x - w, y + h - 3), (x - w * 1.08, y + h * .5)], 'leather', ([c(x + w * .62, y - 5), c(x + w * .7, y + h + 8), c(x + w * 2, y + h), c(x + w * 2, y - 5)], 'leather_sh'))
    p.shape([c(x - w, y - 1), c(x + w, y - 2), (x + w * .98, y + h * .4), (x + w * .6, y + h * .57), (x - w * .6, y + h * .55), (x - w * 1.03, y + h * .4)], 'leather'); p.shape([c(x - 7, y + h * .46), c(x + 6, y + h * .46), c(x + 6, y + h * .7), c(x - 7, y + h * .7)], 'gold')

def draw_head(p, v):
    if 20 < v.turn < 60: out, move, k = H.draw_head(H.Alice(face=v.a.face, hair=v.a.hair, line=v.a.line * .198, fine=v.a.fine * .198)), f'translate({v.at(0, 10) - 5:.2f} 0)', 1
    else:
        name = 'front' if v.turn < 20 else 'side'; mid = 367 if name == 'front' else 1628 - 8 * 4.11; g = getattr(traced, name)()
        out = [q for q in g if not q.startswith(('<g id="coat"', '<g id="knit"', '<g id="neck"', '<g id="lapel'))]; out = [q.replace('stroke-width="9"', f'stroke-width="{v.a.line * 4.11 * .8:.1f}"') for q in out]; k = 1 / 4.11; move = f'scale({k:.4f}) translate({-mid} -431)'
    p.out.append(f'<g id="head" transform="{move}">{"".join(out)}</g>')

def figure(a, turn):
    v = Turned(a, turn); p = Pen(a.line, a.fine); near, far = -1, 1; side = turn > 60; front = turn < 20
    draw_lining(p, v)
    draw_leg(p, v, far, not front); draw_leg(p, v, near, False)
    if not front: draw_arm(p, v, far, True)
    if front: draw_arm(p, v, far, False); draw_arm(p, v, near, False)
    draw_coat(p, v)
    if front: draw_shoulder(p, v, far, False); draw_shoulder(p, v, near, False)
    elif not side: draw_shoulder(p, v, far, True)
    draw_neck(p, v); draw_knit(p, v)
    if not side: draw_lapel(p, v, 1)
    if side: draw_lapel(p, v, -1); draw_buttons(p, v); draw_strap(p, v); draw_satchel(p, v); draw_arm(p, v, near, False)
    elif front: draw_lapel(p, v, -1); draw_buttons(p, v); draw_strap(p, v); draw_satchel(p, v)
    else: draw_buttons(p, v); draw_arm(p, v, near, False); draw_shoulder(p, v, near, False); draw_lapel(p, v, -1); draw_strap(p, v); draw_satchel(p, v)
    draw_head(p, v); return ''.join(p.out)

if __name__ == '__main__':
    import sys
    from PIL import Image, ImageDraw, ImageFont
    from alice import picture
    r = Image.open('sheet2.webp').convert('RGB'); h = 1.55; box = (-105, -108, 210, 566); s = 1.6; font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 24)
    crop = lambda cx: r.crop((round(cx - 105 * h), round(213 - 108 * h), round(cx + 105 * h), round(213 + 458 * h))).resize((336, 906), Image.LANCZOS)
    side = crop(478 - 8 * h); ImageDraw.Draw(side).rectangle((0, 330, 38, 560), fill=(217, 219, 226)); ImageDraw.Draw(side).rectangle((292, 330, 336, 560), fill=(217, 219, 226))
    ims = [('Your sheet', crop(209))] + [(n, picture(figure(Alice(), t), box, s, '#d9dbe2')) for n, t in (('New: front', 0), ('New: 3/4', 40), ('New: side', 90))] + [('Your sheet', side)]
    o = Image.new('RGB', (346 * 5 + 10, 960), (48, 52, 66)); d = ImageDraw.Draw(o)
    for i, (n, m) in enumerate(ims): o.paste(m, (10 + i * 346, 44)); d.text((16 + i * 346, 8), n, font=font, fill='white')
    o.save(sys.argv[1])
