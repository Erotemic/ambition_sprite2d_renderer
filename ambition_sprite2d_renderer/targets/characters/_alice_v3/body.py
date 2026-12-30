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
from . import face as F, hands, head as H
from .head import C, INK, Pen, c, smooth

@dataclass(frozen=True)
class Shape:
    bust: float = 1.0        # 0 is flat, 1 is as designed
    waist: float = 0         # + is wider, on each side
    hip: float = 0           # + is wider, on each side
    coat_length: float = 0   # + is longer
    sleeve: float = 12.5       # half width at the shoulder
    elbow: float = 9.5
    hand_size: float = .8
    wrist: float = 8.4
    cuff: float = 13.8;  cuff_length: float = 30
    thigh: float = 20;   knee: float = 11.5;  calf: float = 14.5
    shaft: float = 14.5; fold: float = 20.5;  fold_top: float = 316;  fold_height: float = 25
    floor: float = 412;  sole: float = 8.5

@dataclass(frozen=True)
class Alice:
    face: F.Face = field(default_factory=F.Face)
    hair: H.Hair = field(default_factory=H.Hair)
    shape: Shape = field(default_factory=Shape)
    line: float = 3.6
    fine: float = 2.2

mirror = lambda d: {k: (-x, y) for k, (x, y) in d.items()}
_arm = dict(shoulder=(-39, 43), elbow=(-52, 98), wrist=(-70, 162), finger=(-76, 212))
_leg = dict(hip=(-23, 182), knee=(-27, 264), ankle=(-37, 377), heel=(-27, 0), toe=(-60, 0))
_edge = dict(neck=(-19, 14), shoulder=(-36, 27), armpit=(-33.5, 48), bust=(-36.3, 63), under=(-30.5, 82), waist=(-26, 99), hip=(-43, 146), hem_side=(-61, 203), hem_front=(-15, 218))
_lapel = dict(top=(-16, 6), low=(-26, 19), collar_tip=(-31, 31), notch=(-19, 35), tip=(-27, 42), belly=(-13, 58), point=(0, 75), inner_low=(-7, 48), inner_top=(-12.5, 24))
VIEWS = {
    'front': dict(
        hand_roll=(118, 242), hand_side=('left', 'right'),
        neck=0, head=0, thumb=(1, -1), arms=(_arm, mirror(_arm)), legs=(_leg, mirror(_leg)), edges=(_edge, mirror(_edge)), lapels=(_lapel, mirror(_lapel)),
        breasts=((-17.5, 60, 18.5), (17.5, 60, 18.5)), split=(0, 131), buttons=((8, 101), (8, 123)), crotch=(0, 206),
        strap=((40, 12), (-24, 143), 0), bag=(-41, 140, 23.5, -4)),
    'quarter': dict(
        hand_roll=(150, 262), hand_side=('left', 'right'),
        neck=7, head=1.5, thumb=(1, -1),
        arms=(dict(shoulder=(-34, 43), elbow=(-36, 98), wrist=(-50, 162), finger=(-52, 213)), dict(shoulder=(37, 43), elbow=(46, 98), wrist=(66, 162), finger=(73, 212))),
        legs=(dict(hip=(-16, 182), knee=(-23, 264), ankle=(-37, 377), heel=(-52, 0), toe=(-4, 0)), dict(hip=(28, 182), knee=(24, 264), ankle=(21, 377), heel=(5, 0), toe=(68, 0))),
        edges=(dict(neck=(-20, 16), shoulder=(-28, 24), armpit=(-21, 50), bust=(-22, 62), under=(-19, 80), waist=(-13, 99), hip=(-31, 143), hem_side=(-45, 203), hem_front=(12, 220)),
               dict(neck=(30, 19), shoulder=(43, 27), armpit=(47.5, 45), bust=(52, 60), under=(43, 81), waist=(40, 99), hip=(53, 146), hem_side=(61, 197), hem_front=(38, 216))),
        lapels=(dict(top=(-9, 5), low=(-19, 16), collar_tip=(-18, 30), notch=(-4, 34), tip=(-9, 41), belly=(15, 54), point=(28, 74), inner_low=(17, 43), inner_top=(2, 23)),
                dict(top=(22.5, 9), low=(33, 20), collar_tip=(41, 31), notch=(37, 34), tip=(43, 40), belly=(38, 54), point=(29.5, 70), inner_low=(31, 50), inner_top=(26, 27))),
        breasts=((2, 61, 18.5), (37, 61, 16.5)), split=(28, 131), buttons=((33, 101), (35, 123)), crotch=(5, 210),
        strap=((52, 32), (-1, 143), 4.5), bag=(-18, 140, 24, 0)),
    'back': dict(
        hand_roll=(222, 138), hand_side=('left', 'right'),
        neck=0, head=0, thumb=(-1, 1), arms=(mirror(_arm), _arm), legs=(mirror(_leg), _leg), edges=(_edge, mirror(_edge)), lapels=(None, None),
        breasts=(), split=(0, 131), buttons=(), crotch=(0, 206), strap=((-39, 12), (39, 143), 0), bag=(46, 141, 14, -10)),
    'side': dict(
        hand_roll=(165, 330), hand_side=('left', 'right'),
        neck=7.5, head=8, thumb=(1, 1),
        arms=(dict(shoulder=(-9, 43), elbow=(-12, 98), wrist=(-26, 162), finger=(-28, 213)), dict(shoulder=(7, 45), elbow=(6, 98), wrist=(-4, 160), finger=(-6, 211))),
        legs=(dict(hip=(1, 182), knee=(2, 264), ankle=(-14, 377), heel=(-31, 0), toe=(34, 0)), dict(hip=(8, 182), knee=(8, 264), ankle=(-12, 377), heel=(-28, 0), toe=(27, 0))),
        edges=(dict(neck=(-14, 16), shoulder=(-21, 28), armpit=(-25, 45), bust=(-24, 62), under=(-21, 82), waist=(-18, 99), hip=(-31, 148), hem_side=(-28, 205), hem_front=(24, 219)),
               dict(neck=(22, 22), shoulder=(31, 35), armpit=(39, 46), bust=(43.5, 60), under=(35, 82), waist=(32, 99), hip=(36, 146), hem_side=(48, 203), hem_front=(37, 206))),
        lapels=(dict(top=(-8, 5), low=(-14, 16), collar_tip=(8, 29), notch=(18, 33), tip=(16, 40), belly=(32, 50), point=(39, 74), inner_low=(39, 48), inner_top=(14, 21)), None),
        breasts=((26, 60, 17.5),), split=(34, 131), buttons=((33.5, 101), (35, 123)), crotch=(4, 210),
        strap=((41, 72), (13, 143), 1.5), bag=(3, 140, 23, 0))}

@dataclass(frozen=True)
class Pose:
    """Angles are degrees on the screen: 90 is straight down, 0 is forward. None keeps the standing pose.
    ``arms`` and ``legs`` are (near, far). An arm is (upper, lower), a leg is (thigh, shin, foot) with foot 0 flat."""
    lean: float = 0;  head: float = 0;  root: tuple = (0, 0);  grounded: bool = True
    arms: tuple = (None, None);  legs: tuple = (None, None)
    feet: tuple = None       # (near, far) as (x from the hip, pitch): both feet are put on the floor, root[1] is how far the hips go down
    stance: tuple = None     # (near, far) as (x of the ankle on the floor from the middle of her hips as she stands, pitch, height off the floor): the feet stay when the hips move
    shrug: float = 0         # her shoulders lift when her arms go up over her head
    elbow: float = 1         # the near elbow: 1 down and in, -1 out to the side, as when the hand is over her head
    rear_hand: tuple = None  # where the near hand holds the pole, from her hips. The near hand drives the pole, the far hand guides it
    hands: tuple = ('relaxed', 'relaxed');  rolls: tuple = (None, None);  hand_angles: tuple = (None, None)
    pole: tuple = None       # (angle, how much is behind the near fist)
    stowed: bool = False
    seated: bool = False
    sleeping: bool = False
    look_back: bool = False
    far_grip: float = None   # the far hand holds the pole this far in front of the near fist
    letter: bool = False
    tails: float = 0         # the coat streams back

STEP = 4                       # the coat swings in steps of this many degrees, so that frames share its picture
POLE = 440                     # a bo is about as long as she is tall (512 units with her hair)
turn = lambda p, o, g: (o[0] + (p[0] - o[0]) * math.cos(g) - (p[1] - o[1]) * math.sin(g), o[1] + (p[0] - o[0]) * math.sin(g) + (p[1] - o[1]) * math.cos(g))
way = lambda a, b: math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
far_along = lambda p, g, l: (p[0] + l * math.cos(math.radians(g)), p[1] + l * math.sin(math.radians(g)))

def reach(a, target, l1, l2, bend):
    """The elbow of an arm from a that reaches for the target. ``bend`` 1 and -1 are the two sides; between them the elbow points at us."""
    d = min(math.dist(a, target), (l1 + l2) * .999); g = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))); t = math.atan2(target[1] - a[1], target[0] - a[0]); u, w = l1 * math.cos(g), l1 * math.sin(g) * bend; e = (a[0] + u * math.cos(t) - w * math.sin(t), a[1] + u * math.sin(t) + w * math.cos(t)); return e, (a[0] + d * math.cos(t), a[1] + d * math.sin(t))

class Placed:
    """The landmarks of one view, with her ``Shape`` and a ``Pose`` on them."""
    def __init__(self, a, view, pose=None):
        v = VIEWS[view]; s = a.shape; self.a, self.s, self.view = a, s, view; self.body_paths, self.shoulder_lines = [], []; self.__dict__.update(v); self.edges = []
        for side, e in zip((-1, 1), v['edges']):
            e = dict(e); flat = (e['armpit'][0] + e['under'][0]) / 2; keep = view == 'side' and side < 0
            if not keep: e['bust'] = (flat + (e['bust'][0] - flat) * s.bust, e['bust'][1])
            for n, k in (('waist', s.waist), ('hip', s.hip), ('hem_side', s.hip)): e[n] = (e[n][0] + side * k, e[n][1])
            for n in ('hem_side', 'hem_front'): e[n] = (e[n][0], e[n][1] + s.coat_length)
            self.edges.append(e)
        self.rest_arms, self.rest_legs = v['arms'], v['legs']; self.pose = pose or Pose(); self.trunk = ''; self.pole_at = None; self.hand_way = [None, None]
        if pose: self.take(pose)
    def take(self, q):
        """Move the joints. The hips carry the legs and the trunk; the trunk carries the arms and the head."""
        s = self.s; pivot = (self.crotch[0], 172); lean = math.radians(q.lean); dx, dy = q.root; move = lambda p: (turn(p, pivot, lean)[0] + dx, turn(p, pivot, lean)[1] + dy); legs, arms = [], []
        for J, g in zip(self.rest_legs, q.legs):
            J = dict(J); g = g or (way(J['hip'], J['knee']), way(J['knee'], J['ankle']), 0); hip = (J['hip'][0] + dx, J['hip'][1] + dy); knee = far_along(hip, g[0], math.dist(J['hip'], J['knee'])); legs.append(dict(J, hip=hip, knee=knee, ankle=far_along(knee, g[1], math.dist(J['knee'], J['ankle'])), pitch=g[2]))
        if q.stance:
            goal = []
            for J, R, (x, g, up) in zip(legs, self.rest_legs, q.stance):       # a foot turns on its toe
                a, h = R['ankle'], math.radians(g); toe = (R['toe'][0] - a[0], s.floor - a[1]); t = turn(toe, (0, 0), h); goal.append((self.crotch[0] + x + toe[0] - t[0], s.floor - max(t[1], turn((R['heel'][0] - a[0], toe[1]), (0, 0), h)[1]) - up)); J['pitch'] = g
            drop = 0
            for J, R, w in zip(legs, self.rest_legs, goal):                     # the hips go down until both feet reach
                l = (math.dist(R['hip'], R['knee']) + math.dist(R['knee'], R['ankle'])) * .985; drop = max(drop, w[1] - math.sqrt(max(1, l * l - (w[0] - J['hip'][0]) ** 2)) - J['hip'][1])
            dy += drop
            for J, R, w in zip(legs, self.rest_legs, goal):
                J['hip'] = (J['hip'][0], J['hip'][1] + drop); J['knee'], J['ankle'] = reach(J['hip'], w, math.dist(R['hip'], R['knee']), math.dist(R['knee'], R['ankle']), -1)
        elif q.feet:
            for J, R, (x, g) in zip(legs, self.rest_legs, q.feet):
                h, a = math.radians(g), R['ankle']; low = max(turn((R[k][0] - a[0], s.floor - a[1]), (0, 0), h)[1] for k in ('heel', 'toe')); J['pitch'] = g
                J['knee'], J['ankle'] = reach(J['hip'], (J['hip'][0] + x, s.floor - low), math.dist(R['hip'], R['knee']), math.dist(R['knee'], R['ankle']), -1)
        elif q.grounded:                                   # the lower foot stands on the floor
            low = max(max(turn((J['ankle'][0] + (R[k][0] - R['ankle'][0]), J['ankle'][1] + s.floor - R['ankle'][1]), J['ankle'], math.radians(J['pitch']))[1] for k in ('heel', 'toe')) for J, R in zip(legs, self.rest_legs)); up = s.floor - low; dy += up
            for J in legs:
                for k in ('hip', 'knee', 'ankle'): J[k] = (J[k][0], J[k][1] + up)
        for i, (J, g) in enumerate(zip(self.rest_arms, q.arms)):
            if J is None: arms.append(None); continue
            S = move(J['shoulder']); S = (S[0], S[1] - q.shrug); g = g or (way(J['shoulder'], J['elbow']) + q.lean * .3, way(J['elbow'], J['wrist']) + q.lean * .3); E = far_along(S, g[0], math.dist(J['shoulder'], J['elbow'])); W = far_along(E, g[1], math.dist(J['elbow'], J['wrist'])); arms.append(dict(shoulder=S, elbow=E, wrist=W))
        if q.rear_hand:
            J = self.rest_arms[0]; l1, l2 = math.dist(J['shoulder'], J['elbow']), math.dist(J['elbow'], J['wrist']); S = arms[0]['shoulder']; E, W = reach(S, (pivot[0] + dx + q.rear_hand[0], pivot[1] + dy + q.rear_hand[1]), l1, l2 + 17, q.elbow); arms[0] = dict(shoulder=S, elbow=E, wrist=far_along(E, way(E, W), l2))
        grip = lambda J, l=17: far_along(J['wrist'], way(J['elbow'], J['wrist']), l)
        if q.sleeping:
            self.pole_at = ((dx, s.floor - 6), 0, POLE / 2)
        elif q.stowed:
            angle = -78 if q.seated else -62 + q.lean
            rear = -abs(self.strap[0][0]) + 16
            if q.seated:
                rear -= 36 * (1 - q.root[1] / 69)
            at = move((rear, self.strap[0][1]))
            tail = POLE * 2 / 3
            if q.seated:
                tail = min(370, (s.floor - 20 - at[1]) / -math.sin(math.radians(angle)))
            self.pole_at = (at, angle, tail)
        elif q.pole:
            self.pole_at = (grip(arms[0]), q.pole[0], q.pole[1])
            if q.far_grip is not None and arms[1]:
                grip_at = q.far_grip
                J = self.rest_arms[1]; l1, l2 = math.dist(J['shoulder'], J['elbow']), math.dist(J['elbow'], J['wrist'])
                while grip_at > 20 and math.dist(arms[1]['shoulder'], far_along(self.pole_at[0], q.pole[0], grip_at)) > (l1 + l2 + 17) * .985: grip_at -= 2      # the far hand slides on the pole, it never leaves it
                while math.dist(arms[1]['shoulder'], far_along(self.pole_at[0], q.pole[0], grip_at)) < abs(l1 - l2 - 17) * 1.12 and grip_at < 150: grip_at += 2
                grip_at = self.clear_of_her(move, q.pole[0], grip_at)
                t = far_along(self.pole_at[0], q.pole[0], grip_at); self.far_grip_at = t; E, W = reach(arms[1]['shoulder'], t, l1, l2 + 17, 1); arms[1] = dict(shoulder=arms[1]['shoulder'], elbow=E, wrist=far_along(E, way(E, W), l2))
        for i, J in enumerate(arms):
                if J: g = q.hand_angles[i] if q.hand_angles[i] is not None else way(J['elbow'], J['wrist']); J['finger'] = far_along(J['wrist'], g, 50)
        self.hand_roll = tuple(b if a is None else a for a, b in zip(q.rolls, self.hand_roll))
        # each front of the coat follows its leg, hangs when she leans, and streams back when she is fast
        for i, e in enumerate(self.edges):
            swing = way(legs[i]['hip'], legs[i]['knee']) - way(self.rest_legs[i]['hip'], self.rest_legs[i]['knee'])
            turned = q.lean if abs(q.lean) > 45 else 0; hang = max(-14, min(14, q.lean)) if turned else q.lean      # lying or rolling, the coat goes with her
            swing = max(-26, min(26, (swing - turned + 180) % 360 - 180)); near_side = self.view == 'side'
            for n, k in (('hip', .12), ('hem_side', .3 if near_side else .5), ('hem_front', .42 if near_side else .55)): e[n] = turn(e[n], (e['waist'][0] * .5 + self.crotch[0] * .5, 125), math.radians(STEP * round((swing * k - hang * (.5 if n != 'hip' else .15) + q.tails * (1 if n != 'hip' else .25)) / STEP)))
        self.legs, self.arms = tuple(legs), tuple(arms); self.trunk = f'translate({dx:.2f} {dy:.2f}) rotate({q.lean:.2f} {pivot[0]:.2f} {pivot[1]:.2f})'
        self.trunk_point = pivot, (pivot[0] + dx, pivot[1] + dy)
        n = turn((self.neck, 6), pivot, lean); self.head_point = (self.neck, 6), (n[0] + dx, n[1] + dy); self.head_at = f'translate({n[0] + dx - self.neck:.2f} {n[1] + dy - 6:.2f}) rotate({q.head:.2f} {self.neck:.2f} 6)'

    def clear_of_her(self, move, angle, grip):
        """How far along the pole the far hand must be, so that it is past the front of her coat."""
        e = self.edges[1]; line = [move(e[n]) for n in ('shoulder', 'armpit', 'bust', 'under', 'waist', 'hip', 'hem_side')]
        def front(y):
            for a, b in zip(line, line[1:]):
                if min(a[1], b[1]) <= y <= max(a[1], b[1]) and a[1] != b[1]: return a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        while grip < 220:
            x, y = far_along(self.pole_at[0], angle, grip); f = [front(y + k) for k in (-12, 0, 12)]; f = [k for k in f if k is not None]
            if not f or x > max(f) + 19: break
            grip += 2
        return grip

class OnTrunk:
    """What is drawn inside moves with the trunk."""
    def __init__(self, p, v): self.p, self.v = p, v
    def __enter__(self): self.v.trunk and self.p.out.append(f'<g transform="{self.v.trunk}">')
    def __exit__(self, *_): self.v.trunk and self.p.out.append('</g>')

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
    s, J, R = v.s, v.legs[i], v.rest_legs[i]; far = i == 1 and v.view not in ('front', 'back'); cloth, boot = ('trousers_far', 'boot_far') if far else ('trousers', 'boot'); h, k, a = J['hip'], J['knee'], J['ankle']
    if v.view in ('front', 'back'): th, cf = ((s.thigh, s.thigh * .8), (s.calf * 1.2, s.calf * .9)); th, cf = (th, cf) if i == 0 else (th[::-1], cf[::-1])
    else: th, cf = (s.thigh * .82, s.thigh * .95), (s.calf * 1.32, s.calf * .84)            # the front of the thigh, the back of the calf
    ink_then_fill(p, [(bar(h, k, s.thigh, s.knee, th, .42), cloth), (bar(k, (k[0] + (a[0] - k[0]) * .56, k[1] + (a[1] - k[1]) * .56), s.knee, s.calf * .9, cf, .55), cloth)])
    draw_boot(p, v, i)

def draw_boot(p, v, i):
    """The boot is given standing, then its shaft is moved with the shin and its foot with the ankle."""
    s, J, R = v.s, v.legs[i], v.rest_legs[i]; far = i == 1 and v.view not in ('front', 'back'); boot = 'boot_far' if far else 'boot'; k, a = J['knee'], J['ankle']
    K, A = R['knee'], R['ankle']; bend = math.radians(way(k, a) - way(K, A)); pitch = math.radians(J.get('pitch', 0))
    leg = lambda q: (lambda t: (t[0] + k[0] - K[0], t[1] + k[1] - K[1]) + tuple(q[2:]))(turn(q, K, bend)); foot = lambda q: (lambda t: (t[0] + a[0] - A[0], t[1] + a[1] - A[1]) + tuple(q[2:]))(turn(q, A, pitch))
    along = lambda y: K[0] + (A[0] - K[0]) * (y - K[1]) / (A[1] - K[1]); w, t, floor, top = s.shaft, s.fold_top, s.floor, s.floor - s.sole
    heel, toe = R['heel'][0], R['toe'][0]; o = 1 if toe > heel else -1; f0 = t + s.fold_height; ax = along(A[1])
    pts = [leg(c(along(f0) - o * w, f0 - 2)), leg((along(362) - o * w * .9, 362)), foot((heel, top - 12)), foot(c(heel - o * .5, top + 2)), foot(c(toe, top + 2)), foot((toe - o * 1.5, top - 8)), foot((toe - (toe - ax) * .38, top - 17)), leg((along(364) + o * w * .92, 364)), leg(c(along(f0) + o * w, f0 - 2))]
    p.shape(pts, boot, ([leg(c(along(f0) + 6, f0 - 4)), leg((ax + 5, A[1] - 14)), leg((ax + 9, A[1] - 2)), leg(c(ax + 24, A[1] + 8)), leg(c(ax + 60, f0))], 'boot_sh') if o > 0 else ([leg(c(along(f0) + 5, f0 - 4)), leg((ax + 6, A[1] - 6)), foot(c(heel - 4, top + 4)), foot(c(heel + 9, top + 4)), leg(c(heel + 12, f0))], 'boot_sh'))
    p.mark([foot((ax + o * w * .1, A[1] - 1)), foot((ax + o * w * .55, A[1] - 3)), foot((ax + o * w * .85, A[1] - 1))], 'boot_sh' if not far else INK, v.a.fine)
    l, r = min(heel, toe) - 1.5, max(heel, toe) + 1.5; p.shape([foot(q) for q in (c(l, top), c(r, top), (r + .8, floor - 3), c(r - 2, floor), c(l + 2, floor), (l - .8, floor - 3))], 'sole')
    m, w = along(t + 12), s.fold; p.shape([leg(q) for q in (c(m - w * .95, t), (m, t + 2.5), c(m + w * .95, t), (m + w * 1.02, t + 13), c(m + w * .97, f0), (m, f0 + 2.5), c(m - w * .97, f0), (m - w * 1.02, t + 13))], boot, ([leg(q) for q in (c(m + 9, t - 4), c(m + 10, f0 + 6), c(m + 40, f0 + 6), c(m + 40, t - 4))], 'boot_sh'))
    x = along(352) + (o * 9 if v.view in ('front', 'back') else (-1 if i == 0 else 9)); half = 6.5 if (i == 0 or v.view == 'side') else 4.5
    if not (v.view == 'side' and i): p.shape([leg(q) for q in (c(x - half, 345), c(x + half, 345), c(x + half, 359), c(x - half, 359))], 'gold'); p.shape([leg(q) for q in (c(x - half * .4, 349), c(x + half * .4, 349), c(x + half * .4, 355), c(x - half * .4, 355))], 'boot_sh', line=False)

def draw_hand(p, v, i):
    """The hand hangs from the cuff. ``v.hand_roll`` turns it with her: from the front her palms face her thighs."""
    (x, y), (fx, fy) = v.arms[i]['wrist'], v.arms[i]['finger']; d = math.hypot(fx - x, fy - y)
    hands.draw(p, (x - (fx - x) / d * 3, y - (fy - y) / d * 3), math.degrees(math.atan2(fy - y, fx - x)), v.hand_roll[i], v.hand_side[i], v.pose.hands[i], v.s.hand_size)

def cuff(p, v, i):
    s, J = v.s, v.arms[i]; E, W = J['elbow'], J['wrist']; dx, dy = W[0] - E[0], W[1] - E[1]; n = math.hypot(dx, dy); u = dx / n, dy / n; l, g = s.cuff_length, s.cuff
    q = lambda k, w: (W[0] + u[0] * k - u[1] * w, W[1] + u[1] * k + u[0] * w); far = i and v.view == 'quarter'
    p.shape([c(*q(-l + 2, g * .9)), c(*q(2, g)), q(4.5, 0), c(*q(2, -g)), c(*q(-l + 2, -g * .9)), q(-l - 1, 0)], 'cuff_far' if far else 'cuff', ([q(-l - 4, -g * .4), q(9, -g * .35), c(*q(9, -g * 2)), c(*q(-l - 4, -g * 2))], 'cuff_sh'))
    return q(-l * .6, 0)

def draw_arm(p, v, i):
    s, J = v.s, v.arms[i]; S, E = J['shoulder'], J['elbow']; col = 'coat'
    draw_hand(p, v, i); end = cuff(Pen(1, 1), v, i); ink_then_fill(p, [(bar(S, E, s.sleeve, s.elbow, s.sleeve * .94), col), (bar(E, end, s.elbow, s.elbow * 1.05), col)]); cuff(p, v, i)
    t = v.thumb[i] if v.view != 'front' else (-1 if i else 1); p.mark([(E[0] - t * 5, E[1]), (E[0] + t * 5, E[1] + 4)], 'coat_sh' if col == 'coat' else INK, v.a.fine)

def draw_shoulder(p, v, i):
    """The coat over the top of the sleeve: one slope from the collar, and no line until the armpit."""
    e, S, w = v.edges[i], v.rest_arms[i]['shoulder'], v.s.sleeve; o = 1 if i else -1; n = e['neck']; col = 'coat'; up = v.pose.shrug; S = (S[0], S[1] - up)
    ring = lambda g, k: (S[0] + o * (w + k) * math.cos(math.radians(g)), S[1] - (w + k) * math.sin(math.radians(g)))       # on the round top of the sleeve
    top = lambda k: [(n[0], n[1] - k), ((n[0] * .55 + S[0] * .45), (n[1] * .55 + (S[1] - w) * .45) - k), ring(78, k), ring(52, k), ring(26, k)]
    if up > 4:                                           # the lifted shoulder: the side of the coat goes up into the sleeve
        q = e['armpit']; side = [(q[0], q[1] + 4), (q[0] + o * 1.5, q[1] - up * .5), (S[0] + o * w * .55, S[1] + w * .4)]
        p.shape([c(n[0] - o * 4, n[1] + 8), c(*n), c(S[0], S[1] - w * .8), c(*side[2]), side[1], c(*side[0]), c(q[0] - o * 14, q[1] + 4)], col, line=False)
        p.mark(side, width=v.a.line); p.mark([(n[0], n[1] - v.a.line / 2), ((n[0] + S[0]) / 2, (n[1] + S[1] - w) / 2 - v.a.line / 2), (S[0], S[1] - w - v.a.line / 2)][:3 if not i else 2], width=v.a.line); return
    t = top(0); p.shape([c(n[0] - o * 4, n[1] + 6), c(*n), *t[1:4], c(*t[4]), c(S[0] + o * w * (.7 - min(up, 30) * .034), S[1] + 6 + up), c(S[0] - o * w * .72, S[1] + up + (10 if i and v.view == 'quarter' else 6))], col, line=False)
    p.mark(top(v.a.line / 2), width=v.a.line); v.body_paths.append(smooth([c(n[0] - o * 4, n[1] + 6), c(*n), *t[1:4], c(*t[4]), c(S[0] + o * w * .7, S[1] + 6), c(S[0] - o * w * .72, S[1] + 6)])); v.shoulder_lines.append(top(v.a.line / 2))

def draw_shoulder_back(p, v, i):
    """From the back her right arm is on the right."""
    q = Placed(v.a, 'front'); draw_shoulder(p, q, 1 - i); v.body_paths += q.body_paths; v.shoulder_lines += q.shoulder_lines

# ---- trunk ------------------------------------------------------------------

def draw_pelvis(p, v, ink=False):
    """Hips and crotch: one mass that both legs come out of. It shows in the opening of the coat."""
    L, R = v.edges; x, y = v.crotch; hl, hr = L['hip'][0] + 4, R['hip'][0] - 4; f = (x + v.split[0]) / 2
    p.shape([c(L['waist'][0] + 4, 130), (hl, 160), (hl + 1, 185), (x - 14, y + 3), (x, y - 3), (x + 14, y + 3), (hr - 1, 185), (hr, 160), c(R['waist'][0] - 4, 130)], 'trousers', ([c(f + 6, 120), (f + 9, 170), c(x + 6, y + 6), c(200, y), c(200, 120)], 'trousers_sh'), line=ink)
    if ink or v.view == "side":
        return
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

def draw_coat_behind(p, v):
    """The back of the coat, seen from inside through the front opening. It hides what is behind her."""
    L, R = v.edges; y = max(L['hem_side'][1], R['hem_side'][1]) - 6; p.shape([c(L['waist'][0] + 4, 118), (L['hip'][0] + 3, L['hip'][1]), c(L['hem_side'][0] + 3, L['hem_side'][1] - 6), ((L['hem_side'][0] + R['hem_side'][0]) / 2, y + 2), c(R['hem_side'][0] - 3, R['hem_side'][1] - 6), (R['hip'][0] - 3, R['hip'][1]), c(R['waist'][0] - 4, 118)], 'lining')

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

def draw_knit(p, v):
    """The hem overlaps the top of the trousers."""
    def edge(e):
        return [e["shoulder"], e["armpit"], e["bust"], e["under"], e["waist"], c(e["hip"][0], 148)]
    left, right = v.edges
    m = v.neck
    p.shape([c(m - NECK, 14), *edge(left), (m, 151), *reversed(edge(right)), c(m + NECK, 14)], "knit")
    draw_roll_neck(p, v)


def draw_shirt(p, v):
    """The shirt in the V of the coat, and its collar: a band that goes round the neck and sits inside the lapels."""
    near = v.lapels[0]; far = v.lapels[1] or dict(point=near['point'], inner_low=v.edges[1]['armpit'], inner_top=(24, 24), top=(22, 12)); m, w = v.neck, NECK + .6; tilt = 3 if v.view == 'side' else 0
    p.shape([c(m - w, 14), c(m + w, 14 + tilt), far['inner_top'], far['inner_low'], c(*near['point']), near['inner_low'], near['inner_top']], 'knit', ([c(m + 7, 10), (m + 9, 40), c(near['point'][0] + 1, 78), c(120, 78), c(120, 0)], 'knit_sh'))
    draw_roll_neck(p, v)


def draw_roll_neck(p, v):
    m, w = v.neck, NECK + .6
    tilt = 3 if v.view == "side" else 0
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

def draw_pole(p, v):
    """A striped staff with a gold head. It goes through the near fist."""
    (x, y), g, back = v.pole_at; n = 16; w = POLE / n; r = 4.2; q = Pen(p.line, p.fine)
    q.shape([c(-back, -r), c(POLE - back, -r), c(POLE - back, r), c(-back, r)], 'paper', *[([c(-back + i * w, -9), c(-back + (i + 1) * w, -9), c(-back + (i + 1) * w, 9), c(-back + i * w, 9)], 'red') for i in range(0, n, 2)])
    for e, o in ((POLE - back, 1), (-back, -1)): q.shape([c(e - o * 9, -5.6), c(e + o * 3, -5.6), c(e + o * 3, 5.6), c(e - o * 9, 5.6)], 'gold')
    e = POLE - back + 11; q.disc(e, 0, 10.5, 10.5, 'gold', p.line); q.disc(e, 0, 5.6, 5.6, 'gem', p.line * .8); q.shape([c(e + 9, -4), c(e + 18, 0), c(e + 9, 4)], 'gold')
    p.out.append(f'<g transform="translate({x:.2f} {y:.2f}) rotate({g:.2f})">{"".join(q.out)}</g>')

def draw_letter(p, v):
    J = v.arms[1]; x, y = far_along(J['wrist'], way(J['elbow'], J['wrist']), 34); q = Pen(p.line * .85, p.fine); q.shape([c(-17, -24), c(20, -24), c(20, 2), c(-17, 2)], 'paper'); q.mark([c(-17, -24), c(1.5, -9), c(20, -24)]); q.disc(1.5, -9, 4.4, 4.4, 'red')
    p.out.append(f'<g transform="translate({x:.2f} {y:.2f}) rotate(8)">{"".join(q.out)}</g>')

def draw_head(p, v):
    h = H.Alice(face=v.a.face, hair=v.a.hair, line=v.a.line * .198, fine=v.a.fine * .198); f = dict(front=H.draw_head_front, quarter=H.draw_head, side=H.draw_head_side, back=H.draw_head_back)[v.view]
    p.out.append(f'<g id="head" transform="{getattr(v, "head_at", "")} translate({v.head} 0)">{"".join(f(h))}</g>')

def figure(a, view, pose=None):
    v = Placed(a, view, pose); p = Pen(a.line, a.fine); side = view == 'side'; near, far = v.arms; on = OnTrunk(p, v); front = view == 'front'
    if pose and view in ('quarter', 'side'): return posed(a, p, v, on)
    if pose:
        with on: draw_pelvis(p, v)
    draw_leg(p, v, 1); draw_leg(p, v, 0)
    if not pose: draw_pelvis(p, v)
    if view == 'back':
        draw_arm(p, v, 1); draw_arm(p, v, 0)
        with on:
            draw_neck(p, v); draw_coat_back(p, v)
            for i in (0, 1): draw_shoulder_back(p, v, i)
            draw_strap(p, v); draw_collar_back(p, v); draw_satchel(p, v)
        draw_hand(p, v, 0); cuff(p, v, 0); draw_head(p, v); return ''.join(p.out)
    if far and not side: draw_arm(p, v, 1)
    if front: draw_arm(p, v, 0)
    draw_coat(p, v); draw_bust(p, v); draw_neck(p, v); draw_shirt(p, v)
    if not side: draw_shoulder(p, v, 1)
    if view == 'quarter': draw_arm(p, v, 0)
    if not side: draw_shoulder(p, v, 0)
    draw_strap(p, v)
    if not side: draw_lapel(p, v, 1)
    draw_lapel(p, v, 0); draw_buttons(p, v); draw_satchel(p, v)
    if side: draw_head(p, v); draw_arm(p, v, 0)
    else: draw_hand(p, v, 0); cuff(p, v, 0); draw_head(p, v)
    return ''.join(p.out)

def posed(a, p, v, on):
    """A pose has ONE order, with no exceptions: her far arm is behind all of her, her near arm is in front of all of her.
    The pole is between them. The far hand closes round it past the front of her body (see ``clear_of_her``)."""
    side = v.view == 'side'; pole = v.pole_at is not None; two = pole and v.pose.far_grip is not None
    if v.arms[1]:
        if v.pose.letter: draw_letter(p, v)
        draw_arm(p, v, 1)
    with on: draw_coat_behind(p, v); draw_pelvis(p, v)
    draw_leg(p, v, 1); draw_leg(p, v, 0)
    with on:
        draw_coat(p, v); draw_bust(p, v); draw_neck(p, v); draw_shirt(p, v)
        if not side: draw_shoulder(p, v, 1); draw_shoulder(p, v, 0)
        draw_strap(p, v)
        if not side: draw_lapel(p, v, 1)
        draw_lapel(p, v, 0); draw_buttons(p, v); draw_satchel(p, v)
    if two: draw_pole(p, v); draw_hand(p, v, 1); draw_head(p, v)
    else:
        draw_head(p, v)
        if pole: draw_pole(p, v)
    draw_arm(p, v, 0)
    if not side: draw_shoulder_seam(p, v)
    return ''.join(p.out)

def draw_shoulder_seam(p, v):
    """The near sleeve grows out of the coat: no line between them at the top of the shoulder. It stays on the sleeve."""
    S, E, W = (v.arms[0][k] for k in ('shoulder', 'elbow', 'wrist')); W = far_along(W, way(E, W), 34); n = math.dist(E, W) ** 2; k = max(0, min(1, ((S[0] - E[0]) * (W[0] - E[0]) + (S[1] - E[1]) * (W[1] - E[1])) / n))
    if math.dist(S, (E[0] + (W[0] - E[0]) * k, E[1] + (W[1] - E[1]) * k)) < v.s.sleeve * 2.1 and k > .1: return      # her forearm is in front of the shoulder and covers the seam
    S, w, l = v.arms[0]['shoulder'], v.s.sleeve, v.a.line; g = math.radians(v.pose.lean); at = lambda x, y: (S[0] + x * math.cos(g) - y * math.sin(g), S[1] + x * math.sin(g) + y * math.cos(g))
    p.shape([at(-w * .3, -w + l * .5), at(w * .5, -w * .92 + l * .3), at(w + l, -w * .62), at(w + l, w * .05), at(w * .5, w * .4), at(-w * .4, w * .2)], 'coat', line=False)
