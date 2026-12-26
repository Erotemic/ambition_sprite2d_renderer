"""Iomal Otto Underfoot: an octopus, a former official, and a pawnbroker's clerk.

He wears the suit of his old office, worn at the elbows, and a tie that nobody
asked him to wear. Two arms go through the sleeves and hold the political news
in front of him. Four more come out under the jacket and do the work of the
shop: one stamps tickets, one rubs a ring, one holds his tea and one makes his
points for him. The last two are his legs, in the trousers.

Each arm is one curve with a taper and suckers, sampled from its own motion,
so no arm is a copy of another. No drop shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.common_draw import Canvas
from ...authoring.rig import add, clamp, frame_phase, lerp, rotate_point as rot, smooth_track as track, smoothstep as smooth
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'iomal_underfoot'
FRAME_SIZE = (300, 256)
GROUND, CX = 238., 146.
ROWS = [('idle', 36, 85), ('walk', 16, 75), ('talk', 24, 80), ('notice', 10, 70), ('hit', 8, 70), ('death', 20, 85), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'talk'}

INK = '#2b1f30'
SKIN, SKIN_D, SKIN_L, PALE = '#b0566a', '#7f3a56', '#d98a8c', '#f0bfa8'
SUIT, SUIT_D, SUIT_L, PATCH = '#5d5a52', '#403d3e', '#7c776a', '#8a6242'
VEST, SHIRT, SHIRT_D = '#6e4a58', '#efe6d2', '#c9bda6'
TIE, TIE_D = '#3f6a86', '#294860'
GOLD, GOLD_L = '#d6a748', '#f7dd92'
PAPER, PAPER_D, TYPE = '#ece4d0', '#cabfa6', '#6a6266'


def curve(points, n=None):
    """A smooth line through the points; closed when the last is the first.
    ``n`` gives that number of points at equal steps along it."""
    p = list(points)
    closed = math.dist(p[0], p[-1]) < 1e-6
    ring = [p[-2], *p, p[1]] if closed else [p[0], *p, p[-1]]
    out = []
    for a, b, c, d in zip(ring, ring[1:], ring[2:], ring[3:]):
        for k in range(8):
            u = k/8
            out.append(tuple(.5*(2*b[j]+(c[j]-a[j])*u+(2*a[j]-5*b[j]+4*c[j]-d[j])*u*u+(3*b[j]-a[j]-3*c[j]+d[j])*u**3) for j in (0, 1)))
    out.append(p[-1])
    if n is None:
        return out
    steps = [0.]
    for a, b in zip(out, out[1:]):
        steps.append(steps[-1]+math.dist(a, b))
    way, j = [], 0
    for i in range(n):
        at = steps[-1]*i/(n-1)
        while j < len(out)-2 and steps[j+1] < at:
            j += 1
        u = clamp((at-steps[j])/((steps[j+1]-steps[j]) or 1.))
        way.append(tuple(lerp(out[j][k], out[j+1][k], u) for k in (0, 1)))
    return way


class Draw(Canvas):
    def __init__(self):
        super().__init__(FRAME_SIZE, 3, oval_samples=48)

    def shape(self, p, c, edge=INK, w=2.):
        self.poly(curve(p), c, edge, w)

    def tentacle(self, points, w0, w1, *, far=False, side=1, suckers=True):
        """A tapered arm along a curve, with suckers on one side of it."""
        way = curve(points, 26)
        n = len(way)
        skin, light = (SKIN_D, SKIN) if far else (SKIN, SKIN_L)
        rim = [[], [], []]
        for i, (x, y) in enumerate(way):
            a, b = way[max(0, i-1)], way[min(n-1, i+1)]
            dx, dy = b[0]-a[0], b[1]-a[1]
            m = math.hypot(dx, dy) or 1.
            r = lerp(w0, w1, (i/(n-1))**.85)/2
            nx, ny = -dy/m, dx/m
            rim[0].append((x+nx*r, y+ny*r)); rim[1].append((x-nx*r, y-ny*r)); rim[2].append((x, y, nx, ny, r))
        tip = way[-1]
        self.poly(rim[0]+[tip]+rim[1][::-1], skin, INK, 1.9)
        self.oval(tip, w1/2, w1/2, skin, INK, 1.2)
        self.oval(tip, w1/2-.6, w1/2-.6, skin, None)
        # The pale side, and the light along the other.
        under = [(x+side*nx*r*.86, y+side*ny*r*.86) for x, y, nx, ny, r in rim[2]]
        middle = [(x+side*nx*r*.30, y+side*ny*r*.30) for x, y, nx, ny, r in rim[2]]
        self.poly(under+middle[::-1], SKIN if far else PALE, None)
        self.line([(x-side*nx*r*.45, y-side*ny*r*.45) for x, y, nx, ny, r in rim[2][3:-6]], light, 1.5)
        if suckers:
            for i in range(4, n-3, 3):
                x, y, nx, ny, r = rim[2][i]
                q = max(.9, r*.30)
                self.oval((x+side*nx*r*.60, y+side*ny*r*.60), q, q, SKIN_D if far else SKIN_L, INK, .7)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    bob: float = 0.
    lean: float = 0.
    nod: float = 0.
    lid: float = .42
    brow: float = 0.
    look: float = 0.
    stamp: float = 0.
    talk: float = 0.
    turn_page: float = 0.
    shock: float = 0.
    fall: float = 0.


def pose(row, i, n):
    t = frame_phase(i, n, row in LOOPS)
    w = math.tau*t
    if row == 'idle':
        blink = 1. if .545 < t < .60 else 0.
        return Pose(t, bob=1.2*math.sin(w), nod=1.5*math.sin(w+.8), lid=max(.42, blink), look=math.sin(w)*.8,
                    stamp=track(t, [(0, 0), (.10, 1), (.16, -.25), (.22, 0), (.56, 0), (.66, 1), (.72, -.25), (.78, 0), (1, 0)]),
                    turn_page=track(t, [(0, 0), (.80, 0), (.90, 1), (1, 0)]), brow=.3*math.sin(w))
    if row == 'walk':
        return Pose(t, move=1., bob=2.*abs(math.sin(w)), lean=4., nod=-2.)
    if row == 'talk':
        return Pose(t, bob=1.2*math.sin(2*w), nod=4*math.sin(w), lid=.30, brow=.6+.4*math.sin(2*w), talk=1., look=1.)
    if row == 'notice':
        return Pose(t, nod=-6*math.sin(math.pi*t*.6), lid=.1, brow=1., look=1., shock=.35*math.sin(math.pi*t))
    if row == 'hit':
        return Pose(t, nod=-12*math.sin(math.pi*t), lean=-10*math.sin(math.pi*t), lid=.0, brow=1., shock=math.sin(math.pi*t))
    return Pose(1., fall=1. if row == 'death_idle' else smooth(t/.80), lid=1., shock=0.)


def newspaper(d, at, tilt, page):
    P = lambda x, y: add(at, rot((x, y), tilt))
    q = lambda pts, c, e=INK, w=1.4: d.poly([P(*v) for v in pts], c, e, w)
    # The back of it is to the viewer: the half that he reads is on his side.
    q([(2, -27), (23, -31), (25, 22), (3, 27)], PAPER_D)
    q([(3, -26), (-19, -29), (-20, 23), (3, 27)], PAPER)
    d.line([P(-15, -22), P(-1, -20)], TYPE, 3.4)
    q([(-15, -15), (-6, -14), (-6, -3), (-15, -4)], '#a69c98', TYPE, .8)
    for y in (-13, -9, -5):
        d.line([P(-3, y), P(1, y+.4)], TYPE, 1.)
    for y in (2, 6, 10, 14, 18):
        d.line([P(-16, y), P(-9, y+.5)], TYPE, 1.); d.line([P(-6, y+.6), P(1, y+1)], TYPE, 1.)
    for y in (-22, -17, -12, -7, -2, 3, 8, 13):
        d.line([P(7, y), P(20, y-2.4)], '#9b9186', 1.)
    if page > .02:
        x = lerp(20, -16, page)
        q([(3, -26), (x, -31-8*math.sin(math.pi*page)), (x, 22-8*math.sin(math.pi*page)), (3, 27)], '#f7f0de')


def cup(d, at, t):
    x, y = at
    d.poly([(x-7, y-7), (x+7, y-7), (x+5, y+5), (x-5, y+5)], SHIRT, INK, 1.4)
    d.line([(x-6, y-3), (x+6, y-3)], TIE, 1.8)
    d.line([(x+7, y-5), (x+11, y-3), (x+10, y+1), (x+6, y+2)], INK, 1.5)
    # The steam of the tea is two lines that rise and go.
    for k in (0, .5):
        u = (t*2+k) % 1.
        d.line([(x-2+4*k+1.6*math.sin(math.tau*(u+j/4)), y-10-14*u-3*j) for j in range(3)], '#e9e2e6', 1.5*(1-u)+.2)


def head(d, q, at, deg):
    P = lambda x, y: add(at, rot((x, y), deg))
    sh = lambda pts, c, e=INK, w=2.1: d.shape([P(*v) for v in pts], c, e, w)
    sag = 1.5*math.sin(math.tau*q.t+1.2)+6*q.shock
    # The mantle: a large soft bag that hangs to the back.
    sh([(18, -18), (22, -42), (4, -74+sag), (-34, -84+sag), (-66, -66+sag), (-70, -38+sag), (-52, -14), (-28, 2), (-8, 6), (14, 2), (18, -18)], SKIN)
    sh([(-20, -2), (-44, -8), (-66, -30+sag), (-66, -54+sag), (-60, -34+sag), (-42, -14), (-22, -8), (-8, 0), (-20, -2)], SKIN_D, None)
    sh([(-44, -66+sag), (-28, -76+sag), (-8, -72+sag), (6, -56), (-6, -62+sag), (-26, -68+sag), (-44, -66+sag)], SKIN_L, None)
    for x, y, r in ((-46, -44, 3.2), (-34, -54, 2.2), (-31, -36, 2.6), (-18, -48, 1.8), (-50, -30, 2.)):
        d.oval(P(x, y+sag*.7), r, r*.8, SKIN_D, None)
    # Old folds over the brow.
    for y in (-35, -30):
        d.line(curve([P(-10, y), P(2, y-4), P(15, y+1)], 9), SKIN_D, 1.4)
    # The face, and the bags under the eyes of a man who does not sleep well.
    sh([(-20, -18), (-12, -30), (6, -31), (22, -26), (29, -12), (27, 4), (16, 14), (-4, 15), (-18, 8), (-24, -4), (-20, -18)], SKIN)
    sh([(-16, 6), (-4, 11), (14, 10), (25, 0), (17, 13), (-3, 15), (-17, 8), (-16, 6)], SKIN_D, None)
    for x, r in ((21, 6.2), (3, 7.6)):
        eye = P(x, -13)
        d.oval(eye, r, r*.94, '#f5e6b8', INK, 1.6)
        d.oval(add(eye, (1.4*q.look+.8, .8)), r*.62, r*.26, INK, None)
        if q.lid > 0:
            top = P(x, -13-r*(1-q.lid)*.98)
            d.poly([P(x-r-.6, -13-r-1.4), P(x+r+.6, -13-r-1.4), add(top, (r+.4, r*.10)), add(top, (-r-.4, -r*.06))] if q.lid < .95 else
                   [P(x+r*1.05*math.cos(a), -13+r*math.sin(a)) for a in [math.tau*k/18 for k in range(18)]], SKIN, None)
            d.line([add(top, (-r-.4, -r*.06)), add(top, (r+.4, r*.10))], INK, 1.8)
        d.line(curve([P(x-r*.8, -13+r+2.2), P(x, -13+r+4.4), P(x+r*.8, -13+r+2.2)], 7), SKIN_D, 1.6)
        # The brow is a crease: it goes up to be right.
        d.line(curve([P(x-r-1, -23-2*q.brow), P(x, -27-4*q.brow), P(x+r+1, -23-3*q.brow)], 7), INK, 2.5)
    # Half glasses, low, for the news.
    if q.fall < .3:
        for x, r in ((22, 5.4), (4, 6.6)):
            pts = [P(x-r, -4)]+[P(x+r*math.cos(a), -4+r*.80*math.sin(a)) for a in [math.pi*(1-k/9) for k in range(10)]]
            d.line(pts+[pts[0]], GOLD, 1.6)
        d.line([P(10.4, -4), P(16.8, -4)], GOLD, 1.6); d.line([P(-2.6, -4), P(-15, -9)], GOLD, 1.4)
    # The siphon is his mouth, and it has an opinion.
    o = 1.+.55*q.talk*max(0., math.sin(math.tau*q.t*5))+.5*q.shock
    d.oval(P(17, 7.5), 6.4, 4.6*o, SKIN_L, INK, 1.6, deg+12); d.oval(P(18.6, 7.8), 3.4, 2.4*o, SKIN_D, INK, 1., deg+12)


def render_frame(row, i, n):
    q = pose(row, i, n)
    d = Draw()
    w = math.tau*q.t
    f = q.fall
    hip = CX-4, GROUND-62+q.bob+44*f
    lean = q.lean+f*8
    B = lambda x, y: add(hip, rot((x, y), lean))

    def leg(s, far):
        phase = w+(math.pi if far else 0)
        x = CX-4+s+q.move*20*math.sin(phase)
        lift = q.move*8*max(0., math.cos(phase))
        root, foot = B(s*.8, 2), (x+f*s*1.4, GROUND-13-lift+7*f)
        knee = ((root[0]+foot[0])/2+4+10*f, (root[1]+foot[1])/2)
        c = SUIT_D if far else SUIT
        # The arm that stands comes out of the trouser and rolls up at its end.
        roll = 5*math.sin(phase+1.)
        d.tentacle([add(foot, (-1, -4)), add(foot, (1, 9+lift*.4)), add(foot, (14, 10+lift*.5)), add(foot, (25, 9+lift*.5)), add(foot, (26, -1+roll*.3)), add(foot, (17, 1))], 14, 4.4, far=far, side=1)
        d.poly([add(root, (-11, 0)), add(knee, (-10, 0)), add(foot, (-9, -1)), add(foot, (9, -1)), add(knee, (9, 0)), add(root, (11, 0))], c, INK, 2.)
        d.line([add(root, (3, 4)), add(knee, (3, 0)), add(foot, (2, -3))], SUIT_L if not far else SUIT, 1.3)
        d.line([add(foot, (-9, -5)), add(foot, (9, -5))], SUIT_D, 1.6)

    # Behind him: the tea, and the arm that makes the points.
    tea = B(-47+2*math.sin(w), -44+2.5*math.sin(w+.6)-6*q.talk*0) if f < .2 else B(-50, 4)
    d.tentacle([B(-16, -18), B(-34, -2), B(-58, -8), add(tea, (-10, 14)), add(tea, (2, 7)), add(tea, (6, 1))], 13, 4.6, far=True, side=-1)
    if f < .2:
        cup(d, tea, q.t)
        d.tentacle([add(tea, (-9, 4)), add(tea, (-3, 8)), add(tea, (6, 5))], 5.2, 3.6, far=True, side=1, suckers=False)
    lift = q.talk*(.5+.5*math.sin(2*w))+q.shock
    point = B(48+6*lift, -56-26*lift) if f < .2 else B(62, 8)
    d.tentacle([B(14, -20), B(38, -4), B(60, -22-8*lift), B(58, -48-20*lift), point, add(point, (-9, -4))], 13, 4., far=True, side=1)

    paper = B(50, -46+1.2*math.sin(w)+(10*q.talk)) if f < .2 else (CX+82, GROUND-14)

    def sleeve(s, y):
        """An arm that goes through the jacket."""
        far = s > 0
        grip = add(paper, (20, 10) if far else (-14, 16)) if f < .2 else B(s*1.7, 2)
        cuff = add(B(s, y), rot((22 if far else 26, 28), lean*.5)) if f < .2 else B(s*1.4, -8)
        c = SUIT_D if far else SUIT
        d.tentacle([add(cuff, (-3, -3)), add(cuff, (10, 8)), add(grip, (-4, 11)), add(grip, (2, 1)), add(grip, (6, -5))], 11, 4.6, far=far, side=1)
        elbow = add(B(s, y), (1 if far else -5, 26))
        d.tentacle([add(cuff, (-3, -1)), add(cuff, (4, 4))], 11, 9, far=far, suckers=False)
        d.line([B(s, y), elbow, cuff], INK, 22.); d.line([B(s, y), elbow, cuff], c, 18.4)
        if not far:
            d.oval(add(elbow, (-3, -1)), 5.8, 7.4, PATCH, SUIT_D, 1.2)
            d.line([add(B(s, y), (-5, 3)), add(elbow, (-6, -9))], SUIT_L, 1.4)
        a = math.degrees(math.atan2(cuff[1]-elbow[1], cuff[0]-elbow[0]))
        K = lambda x, yy: add(cuff, rot((x, yy), a))
        d.poly([K(-2, -9), K(4, -8.4), K(4, 8.4), K(-2, 9)], SHIRT, INK, 1.4)

    leg(-9, True)
    leg(9, False)
    sleeve(20, -57)
    # The jacket.
    T = lambda pts, c, e=INK, wd=2.: d.poly([B(*v) for v in pts], c, e, wd)
    d.shape([B(*v) for v in ((-12, -72), (-28, -68), (-36, -48), (-32, -20), (-34, 4), (-30, 16), (-10, 17), (4, 14), (22, 17), (31, 12), (29, -14), (33, -42), (27, -64), (12, -72), (-12, -72))], SUIT)
    d.shape([B(*v) for v in ((-26, -60), (-34, -44), (-30, -20), (-32, 4), (-28, 14), (-14, 14), (-20, -4), (-20, -30), (-26, -60))], SUIT_D, None)
    T([(-6, -72), (16, -72), (22, -56), (13, -8), (4, -8), (-8, -52)], VEST)
    T([(-4, -73), (15, -73), (18, -60), (8, -34), (-5, -56)], SHIRT)
    T([(3, -68), (11, -67), (12, -60), (8, -56), (3, -59)], TIE)
    # The tie is straight. It is the only thing here that is.
    T([(4, -57), (11, -56), (14, -28), (9, -20), (4, -27)], TIE, INK, 1.4)
    for y in (-50, -42, -34):
        d.line([B(4.6, y+4), B(12, y)], TIE_D, 2.)
    d.oval(B(8, -40), 1.9, 1.9, GOLD_L, INK, .8)
    T([(-10, -73), (-20, -62), (-15, -52), (-9, -53), (-12, -46), (6, -6), (-2, -40), (-7, -62)], SUIT_L)
    T([(16, -73), (26, -62), (22, -52), (16, -54), (19, -46), (6, -6), (12, -38), (17, -60)], SUIT_L)
    d.line([B(6, -6), B(5, 14)], INK, 1.7)
    for y in (-3, 6):
        d.oval(B(9, y), 2.1, 2.1, SUIT_D, INK, 1.)
    # A seam that he mended himself, and the place of a badge that he gave back.
    d.line([B(-22, 4), B(-14, 6)], PATCH, 1.6)
    for x in (-21, -18, -15):
        d.line([B(x, 2.8), B(x+1, 7.6)], SHIRT_D, .9)
    T([(20, -40), (28, -41), (28, -34), (20, -33)], SUIT_D, None)
    # Collar, then the head on it.
    neck = B(3, -80)
    T([(-9, -70), (-6, -80), (14, -80), (18, -70), (5, -64)], SHIRT, INK, 1.6)
    head(d, q, add(neck, (0, 38*f)), lean+q.nod+f*22)
    # The news, and the near arm that holds it.
    newspaper(d, paper, -4+1.5*math.sin(w)+f*76, q.turn_page)
    sleeve(-26, -56)
    if f < .2:
        d.tentacle([add(paper, (-20, 22)), add(paper, (-14, 15)), add(paper, (-8, 11))], 6., 3.4, suckers=False)
    # In front: the stamp, and the ring that he rubs.
    down = q.stamp
    hand = B(-40+8*q.talk, 4-26*max(0., down)+4*min(0., down)*-1) if f < .2 else B(-56, 12)
    d.tentacle([B(-24, -14), B(-52, -22), B(-62, 6-12*down), add(hand, (-14, 12)), add(hand, (-4, 2)), add(hand, (1, -6))], 14, 5., side=-1)
    if f < .2:
        x, y = hand
        d.poly([(x-3, y-10), (x+3, y-10), (x+3, y+2), (x-3, y+2)], PATCH, INK, 1.4); d.oval((x, y-11), 4.8, 3.8, PATCH, INK, 1.4)
        d.poly([(x-9, y+2), (x+9, y+2), (x+9, y+8), (x-9, y+8)], '#9c5a3a', INK, 1.4)
        d.tentacle([add(hand, (-7, -1)), add(hand, (0, 1)), add(hand, (6, -4))], 5.4, 3.4, suckers=False, side=-1)
    rub = 4.*math.sin(w*4)*(1-q.talk*.6)
    ring = B(24+3*q.talk, 0) if f < .2 else B(48, 14)
    d.tentacle([B(16, -10), B(44, -8), B(54, 10), B(42, 18), add(ring, (8+rub, 9)), add(ring, (2+rub*.7, 3))], 14, 4.8, side=1)
    if f < .2:
        d.oval(ring, 5.6, 5.6, None, GOLD, 3.); d.oval(ring, 5.6, 5.6, None, INK, .8)
        d.poly([add(ring, v) for v in ((-3, -6), (0, -11), (3, -6), (0, -3))], '#9fe0e4', INK, 1.)
        if .30 < q.t < .42 and not q.talk:
            g = math.sin(math.pi*(q.t-.30)/.12)
            for a in (0, 90):
                u = rot((8*g, 0), a+20); d.line([add(ring, (-u[0], -9-u[1])), add(ring, (u[0], -9+u[1]))], '#ffffff', 1.6)
    return d.finish()


TRAITS = ['octopus', 'clerk', 'business', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_iomal_underfoot', 'display_name': 'Iomal Otto Underfoot'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Standard', 'mass_class': 'Medium', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': 'An octopus in a worn formal suit and a tie. Two arms hold a newspaper; four others stamp tickets, rub a ring, hold tea and point.',
    'gameplay_description': 'He keeps the counter of the pawn shop in the Write-Off and calls each customer a client. He does not fight.',
    'animation_bindings': {k: {'animation': r, 'events': []} for k, r in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('interaction.talk', 'talk'), ('combat.notice', 'notice'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
}


def render(out_dir, **opts):
    from ...authoring.sheet_build import build_sheet
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE, auto_crop=False,
                      actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box((112, 34, 172, GROUND), w, h),
                      animation_key_map={r: r for r, _, _ in ROWS}, sits_on_ground=True)
    return [out[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
