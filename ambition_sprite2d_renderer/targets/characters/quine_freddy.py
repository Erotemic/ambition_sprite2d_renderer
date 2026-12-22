"""Freddy, the singer of Quine: a mercury elemental with a stage presence.

He has the liquid metal of ``mercury_elemental`` (its reflections and its
beads) and a drawing of his own. A puddle pours upward into a narrow stem, a
broad chest and a head with a swept-back wave. The arms are tendrils: one
coils round half a microphone stand, the other goes up on the long notes. He
wears a short yellow stage jacket, open over the metal of the chest.

The motion is authored, not a fluid simulation. No drop shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.common_draw import Canvas
from ...authoring.rig import frame_phase as phase, smooth_track as track
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from .mercury_elemental import EDGE, WHITE, _bead, _chrome

TARGET_NAME = 'quine_freddy'
DISPLAY_NAME = 'Freddy'
FRAME_SIZE = (300, 330)
CX, GROUND = 140., 304.
ROWS = [('idle', 24, 70), ('walk', 24, 48), ('run', 24, 35), ('talk', 16, 80),
        ('band_vocals', 32, 85), ('hit', 9, 60), ('death', 24, 50), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'band_vocals', 'death_idle'}
TRAITS = ['science', 'elemental', 'mercury', 'liquid_metal', 'musician', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_quine_freddy', 'display_name': DISPLAY_NAME},
    'body': {'body_plan': 'Crawler', 'body_kind': 'Standard', 'mass_class': 'Heavy',
             'locomotion_hint': 'Slither', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
    'tags': TRAITS,
    'authoring_description': 'The singer of Quine, the house band of QED-TV in Eureka. A mercury elemental in a short yellow stage jacket. He pours himself out of a puddle and sings into a microphone on half a stand.',
    'gameplay_description': 'A peaceful musician. He slides along the floor and sings in the evening set.',
}

COAT, COAT_LIT, COAT_SHADE, LINING, TRIM = '#f2c230', '#ffe588', '#cf9620', '#7d5613', '#b8323a'
FACE, FACE_SHADE, FACE_DARK = '#c6d1d8', '#93a2ae', '#66747f'
MOUTH, TONGUE = '#2a1c26', '#b9525c'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    moving: float = 0.
    lean: float = 0.
    mouth: float = 0.     # 0 a smile, 1 wide open
    sing: float = 0.      # the microphone is in use
    reach: float = 0.     # the free arm goes up
    lids: float = 0.      # 1 closed
    hurt: float = 0.
    death: float = 0.


def pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    p = math.tau * (t % 1.)
    if anim == 'idle':
        return Pose(cycle=p, lids=track(t, [(0, 0), (.80, 0), (.86, 1), (.92, 0), (1, 0)]))
    if anim in ('walk', 'run'):
        m = .65 if anim == 'walk' else 1.
        return Pose(cycle=p, moving=m, lean=.5 * m)
    if anim == 'talk':
        return Pose(cycle=p, mouth=.18 + .32 * (.5 - .5 * math.cos(3 * p)) * (.7 + .3 * math.sin(p)), reach=.12 + .10 * math.sin(p))
    if anim == 'band_vocals':
        # Two bars: a phrase close to the microphone, then the long note.
        note = track(t, [(0, 0), (.42, .05), (.56, 1), (.84, 1), (1, 0)])
        words = .30 + .28 * abs(math.sin(4 * p))
        return Pose(cycle=p, sing=1., reach=note, mouth=words * (1 - note) + note, lean=-.55 * note + .16 * math.sin(4 * p) * (1 - note),
                    lids=note)
    if anim == 'hit':
        return Pose(cycle=p, hurt=math.sin(math.pi * t), lids=math.sin(math.pi * t))
    if anim in ('death', 'death_idle'):
        d = 1. if anim == 'death_idle' else track(t, [(0, 0), (.12, .02), (.78, 1), (1, 1)])
        return Pose(death=d, lids=min(1., 3 * d))
    raise ValueError(anim)


def _smooth(points, closed=True, n=8):
    """A Catmull-Rom curve through ``points``."""
    m, out = len(points), []
    for i in range(m if closed else m - 1):
        q = [points[(i + k) % m] if closed else points[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * q[1][a] + (q[2][a] - q[0][a]) * t + (2 * q[0][a] - 5 * q[1][a] + 4 * q[2][a] - q[3][a]) * t * t
                                   + (3 * q[1][a] - q[0][a] - 3 * q[2][a] + q[3][a]) * t ** 3) for a in (0, 1)))
    return out if closed else out + [points[-1]]


def _mix(a, b, t):
    return [(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t) for (x0, y0), (x1, y1) in zip(a, b)]


def _limb(c, path, r0, r1, base, lit, shade):
    """A round limb along ``path``, lit from the upper left. Disc by disc, so
    a tight bend has no break in its outline or its shading."""
    line = _smooth(path, closed=False, n=12)
    size = [r0 + (r1 - r0) * i / (len(line) - 1) for i in range(len(line))]
    for dx, dy, k, extra, color in ((0, 0, 1., 1.6, EDGE), (0, 0, 1., 0., shade), (-.10, -.14, .82, 0., base), (-.34, -.40, .24, 0., lit)):
        for (x, y), r in zip(line, size):
            c.oval((x + dx * r, y + dy * r), r * k + extra, r * k + extra, color, None)
    return line


def _sleeve(c, path):
    """A jacket sleeve with a red-piped cuff; the hand is drawn after it."""
    line = _limb(c, path, 12.6, 9.6, COAT, COAT_LIT, COAT_SHADE)
    # Two folds at the elbow.
    m = len(line) // 2
    for k in (-3, 3):
        (x0, y0), (x1, y1) = line[m + k - 1], line[m + k + 1]
        d = math.hypot(x1 - x0, y1 - y0) or 1.
        nx, ny = -(y1 - y0) / d, (x1 - x0) / d
        x, y = line[m + k]
        c.line([(x + nx * 9, y + ny * 9), (x + nx * 2, y + ny * 2)], LINING, 1.3)
    (x0, y0), (x1, y1) = line[-4], line[-1]
    d = math.hypot(x1 - x0, y1 - y0) or 1.
    nx, ny = -(y1 - y0) / d, (x1 - x0) / d
    c.line([(x1 + nx * 10, y1 + ny * 10), (x1 - nx * 10, y1 - ny * 10)], EDGE, 6.4)
    c.line([(x1 + nx * 9.4, y1 + ny * 9.4), (x1 - nx * 9.4, y1 - ny * 9.4)], TRIM, 3.6)
    return line


def _metal(c, path, r0, r1):
    return _limb(c, path, r0, r1, '#b9c6cf', WHITE, '#6a7884')


def _microphone(c, foot, top):
    """Half a stand from ``foot`` to the head of the microphone at ``top``."""
    dx, dy = top[0] - foot[0], top[1] - foot[1]
    d = math.hypot(dx, dy)
    ux, uy = dx / d, dy / d
    at = lambda s, w=0.: (foot[0] + ux * s - uy * w, foot[1] + uy * s + ux * w)
    c.line([at(0), at(d - 20)], EDGE, 6.2)
    c.line([at(1), at(d - 20)], '#c9ced6', 3.4)
    c.line([at(2, -.9), at(d - 22, -.9)], WHITE, 1.)
    c.poly([at(d - 34, 2.8), at(d - 9, 5.2), at(d - 9, -5.2), at(d - 34, -2.8)], '#30343d', EDGE, 1.5)
    c.line([at(d - 31, -1.2), at(d - 11, -2.8)], '#747c8a', 1.3)
    c.oval(at(d), 9.2, 9.2, '#8d95a1', EDGE, 1.7)
    for w in (-4., 0., 4.):
        c.line([at(d - 6.6, w), at(d + 6.6, w)], '#5b636f', .9)
        c.line([at(d + w, -6.6), at(d + w, 6.6)], '#5b636f', .9)
    c.oval(at(d + 2.6, -3.4), 2.6, 1.8, WHITE, None)


#: The streams of the hair, back to front: root, direction (degrees, 180 is
#: straight back, less is downward), length, root radius and phase. The first
#: group hangs behind the head. The second starts at the brow and pours over
#: the crown.
BACK_LOCKS = (
    ((-10, -216), 128, 74, 13.0, 2.2),
    ((-12, -228), 146, 92, 15.0, 1.2),
)
CROWN_LOCKS = (
    ((14, -240), 178, 118, 15.0, .5),
    ((26, -251), 186, 132, 17.0, 5.8),
)


def _lock_line(q, root, direction, length, phase):
    """The middle of a stream. A wave runs from the root to the tip, once in
    each cycle, and it grows on the way, so the hair pours."""
    lift = 14 * q.moving + 9 * q.reach * q.sing + 8 * q.hurt
    x, y = root
    out, steps = [(x, y)], 16
    for i in range(1, steps + 1):
        s = i / steps
        ripple = 34 * s * math.sin(q.cycle - 4.2 * s + phase)
        fall = 44 * s * (1 - .8 * min(1., q.moving + q.reach * q.sing))
        a = math.radians(direction - fall + lift * s + ripple)
        x += math.cos(a) * length / steps
        y += math.sin(a) * length / steps
        out.append((x, y))
    return out


def _locks(c, P, q, locks, first=0):
    """Streams of dark metal, with light that runs along them and drops that
    leave the tips."""
    for k, (root, direction, length, radius, phase) in enumerate(locks, first):
        line = _lock_line(q, root, direction, length, phase)
        n = len(line) - 1
        left, right = [], []
        for i, (x, y) in enumerate(line):
            s = i / n
            x0, y0 = line[max(0, i - 1)]
            x1, y1 = line[min(n, i + 1)]
            d = math.hypot(x1 - x0, y1 - y0) or 1.
            nx, ny = -(y1 - y0) / d, (x1 - x0) / d
            # Beads travel down the stream: it swells where one passes.
            swell = 1 + .16 * math.sin(2 * q.cycle - 9 * s + phase) * s
            r = (radius * (1 - s ** 1.5) ** .9 * (.72 + .28 * min(1., 4 * s)) + 1.) * swell
            left.append((x + nx * r, y + ny * r))
            right.append((x - nx * r, y - ny * r))
        outline = [P(*a) for a in left + right[::-1]]
        _chrome(c, _smooth(outline, n=3), q.cycle + .8 + .5 * k, shade=.62, shift=.30, glint=False)
        # A steady rim of light, and one bright glint that runs to the tip.
        rim = [P(*((x0 * .62 + x1 * .38), (y0 * .62 + y1 * .38))) for (x0, y0), (x1, y1) in zip(right, left)]
        c.line(_smooth(rim[1:-3], False, 3), '#9fb0bb', 1.5)
        head = (q.cycle / math.tau + k * .37) % 1.
        lo, hi = int(max(0., head - .16) * n), int(min(1., head + .16) * n)
        if hi - lo >= 2:
            c.line(_smooth(rim[lo:hi + 1], False, 4), WHITE, 1.2 + 1.8 * math.sin(math.pi * head))
        # Every other stream sheds a drop at its tip.
        if k % 2:
            f = (q.cycle / math.tau + k / 4) % 1.
            grow = min(1., f / .3) * min(1., (1 - f) / .2)
            tx, ty = line[-1]
            fall = max(0., f - .3) / .7
            if grow > .15:
                _bead(c, P(tx - 5 * fall, ty + 2 + 58 * fall * fall), 3.4 * grow, (3.4 + 1.6 * fall) * grow, q.cycle + k)


def _hair(c, P, q):
    """The crest rises over the brow, and the crown's streams pour out of it."""
    wave = 1.6 * math.sin(q.cycle + 1.)
    skull = [(37, -221), (47, -236), (45, -254), (30, -266 + wave), (8, -267 + wave), (-14, -258), (-28, -242), (-34, -222), (-30, -205), (-24, -203),
             (-21, -214), (-14, -227), (3, -235), (21, -234)]
    _chrome(c, _smooth([P(*a) for a in skull]), q.cycle + .8, shade=.62, shift=.30, glint=False)
    _locks(c, P, q, CROWN_LOCKS, first=len(BACK_LOCKS))
    # The roll at the brow covers where the streams begin.
    roll = [(35, -220), (47, -234), (48, -250), (37, -264 + wave), (19, -266 + wave), (12, -256), (22, -246), (26, -234)]
    _chrome(c, _smooth([P(*a) for a in roll]), q.cycle + 1.6, shade=.66, shift=.30, glint=False)
    c.line(_smooth([P(42, -238), P(42, -250), P(33, -258 + wave), P(21, -259 + wave)], False), WHITE, 2.8)
    c.line(_smooth([P(36, -234), P(36, -246), P(27, -251)], False), '#8c9aa6', 1.8)


def _moustache(c, P, q):
    """A great handlebar of dark metal. It lifts with the mouth, and its tips
    curl and sway."""
    up = 1.5 + 2.6 * q.mouth
    sway = 1.3 * math.sin(q.cycle + .6)
    for side, reach, high in ((-1, 27., 5.5), (1, 21., 5.5)):
        x = lambda a: 25 + side * a
        y = lambda b: -198 - up * .35 - b
        top = [(x(-1), y(3)), (x(6), y(5.4)), (x(14), y(2.4)), (x(.72 * reach), y(-1)), (x(.93 * reach), y(3 + .4 * up)), (x(reach), y(high + up + sway))]
        low = [(x(.99 * reach + 2.4), y(.5 * high + up)), (x(.9 * reach + 1), y(-4)), (x(.66 * reach), y(-7.6)), (x(10), y(-7.4)), (x(3), y(-4)), (x(-1), y(-2.4))]
        shape = _smooth([P(*a) for a in top + low], n=6)
        c.poly(shape, '#2f3841', EDGE, 1.6)
        c.line(_smooth([P(x(3), y(2.6)), P(x(9), y(2.4)), P(x(.62 * reach), y(-2.6)), P(x(.88 * reach), y(-1.4))], False), '#c3ced5', 1.5)


def draw_loose_microphone(size):
    """The microphone and its half stand, laid flat."""
    c = Canvas(size)
    _microphone(c, (8, size[1] / 2), (size[0] - 14, size[1] / 2))
    return c.finish()


def _paint(c, q):
    """Draw one pose. Returns where the hands are, in frame pixels."""
    hands = {}
    p, flow, d, hurt = q.cycle, q.moving, q.death, q.hurt
    beat = math.sin(p)
    height = (1 + .018 * math.cos(p) + .05 * q.reach * q.sing - .05 * flow - .10 * hurt) * (1 - d)
    spread = 1 + .10 * flow + .06 * hurt + .30 * d

    def P(x, y):
        u = max(0., min(1., -y / 240.))
        sway = (30 * q.lean + 8 * flow - 14 * hurt) * u * u + (3.2 + 6 * flow) * math.sin(p + y * .022) * u * (1 - d)
        pool = (1 - u) ** 5 * (2.5 + 8 * flow) * math.sin(p - x * .03) * (1 - d)
        # Only the pool spreads; the chest and the head keep their shape.
        w = 1 + (spread - 1) * (1 - u) ** 3 + .25 * d
        return CX + x * w + sway + pool, GROUND + max(y, -20.) * (1 - .35 * d) + min(0., y + 20.) * height

    alive = d < .55
    if alive:
        _locks(c, P, q, BACK_LOCKS)
        # The far sleeve: at rest it hangs curled; on the note it goes up.
        rest = [P(38, -148), P(58, -136), P(66, -116), P(58, -100)]
        high = [P(36, -150), P(64, -156), P(80, -180), P(82, -208)]
        arm = _mix(rest, high, q.reach)
        hand = _mix([P(58, -99), P(50, -92), P(43, -96)], [P(82, -209), P(82, -220), P(80, -230)], q.reach)
        tip = _metal(c, hand, 7.4, 6.4)[-1]
        hands['hand_far'] = tip
        if q.reach > .3:
            # A hand forms when he needs one: a fist with one finger up.
            k = min(1., (q.reach - .3) / .5)
            finger = [(tip[0] - 3, tip[1] - 5), (tip[0] - 4, tip[1] - 16 * k), (tip[0] - 4, tip[1] - 27 * k)]
            _metal(c, finger, 4.4, 3.6)
            _metal(c, [(tip[0] - 1, tip[1]), (tip[0] + 1, tip[1] - 2)], 9. * k, 9. * k)
            for m in range(3):
                c.line([(tip[0] + 2, tip[1] - 6 + 4.4 * m), (tip[0] + 8, tip[1] - 5.4 + 4.4 * m)], '#5a6672', 1.2)
        _sleeve(c, arm)
        # The inside of the jacket's hem, behind the waist.
        c.poly(_smooth([P(-35, -98), P(-12, -104), P(12, -104), P(35, -98), P(24, -92), P(-24, -92)]), LINING, EDGE, 1.6)

    # The body: one mass from the puddle to the neck.
    body = [(-66, 0), (-82, -5), (-74, -15), (-44, -20), (-24, -34), (-15, -58), (-17, -84), (-30, -112), (-44, -138), (-43, -156), (-28, -167), (-13, -174),
            (-9, -186), (15, -186), (17, -175), (32, -167), (45, -155), (45, -137), (34, -112), (21, -84), (18, -58), (28, -34), (48, -20), (78, -15), (86, -5), (68, 0)]
    _chrome(c, _smooth([P(*a) for a in body]), p)
    if alive:
        # The turn of the chest, the waist and the rim of the pool.
        for pts, color, w in (([(-33, -146), (-30, -128), (-20, -108)], WHITE, 2.6), ([(37, -146), (34, -128), (25, -110)], '#6c7a87', 2.4),
                              ([(2, -150), (3, -136), (1, -122)], '#7b8995', 1.5), ([(-9, -92), (-8, -66), (-13, -44)], WHITE, 2.2),
                              ([(11, -88), (11, -62), (17, -42)], '#7b8995', 2.)):
            c.line(_smooth([P(*a) for a in pts], False), color, w)
    c.line(_smooth([P(-68, -8), P(-46, -13), P(-20, -8)], False), '#eef3ee', 2.1)
    c.line(_smooth([P(8, -9), P(40, -14), P(72, -7)], False), '#cdd7d9', 1.9)

    if alive:
        # The jacket: two fronts open over the chest.
        swing = 2.2 * math.sin(p + .5) + 5 * flow
        near = [P(-13, -173), P(-30, -167), P(-46, -156), P(-47, -138), P(-41, -116), P(-39 - swing, -94), P(-24 - swing, -90), P(-9 - .6 * swing, -93), P(-9, -118), P(-7, -146)]
        far = [P(17, -174), P(33, -167), P(47, -155), P(47, -137), P(39, -114), P(37 - .5 * swing, -95), P(26, -92), P(18, -95), P(17, -118), P(14, -146)]
        for front, fold in ((far, (30, -146, 28, -104)), (near, (-32, -138, -31, -102))):
            c.poly(_smooth(front, n=6), COAT, EDGE, 1.8)
            c.line(_smooth([P(fold[0], fold[1]), P(fold[0] - 3, .5 * (fold[1] + fold[3])), P(fold[2] - .6 * swing, fold[3])], False), COAT_SHADE, 3.4)
        c.line(_smooth([P(-40, -152), P(-41, -136), P(-36, -116)], False), COAT_LIT, 2.4)
        # Red piping on the edges and the hem.
        for edge in ([(-8, -146), (-10, -120), (-11, -97)], [(15, -146), (18, -120), (19, -98)]):
            c.line(_smooth([P(x, y) for x, y in edge], False), TRIM, 2.2)
        c.line(_smooth([P(-37 - swing, -97), P(-24 - swing, -93.5), P(-11 - .6 * swing, -96)], False), TRIM, 2.2)
        c.line(_smooth([P(19, -98), P(26, -95.5), P(36 - .5 * swing, -98)], False), TRIM, 2.2)
        # The collar stands up behind the jaw, with broad lapels.
        for lapel in ([(-15, -181), (-29, -170), (-25, -153), (-7, -141), (-8, -160)], [(19, -181), (32, -170), (31, -154), (14, -141), (13, -160)]):
            c.poly(_smooth([P(*a) for a in lapel], n=5), COAT_LIT if lapel[0][0] < 0 else COAT, EDGE, 1.6)

        # The head: a clear, bright face, so that the expression reads.
        jaw = 7 * q.mouth
        face = [(-6, -182), (-21, -190), (-28, -205), (-27, -222), (-18, -238), (6, -244), (28, -238), (36, -226), (38, -217), (46, -208), (39, -203),
                (37, -194 + .3 * jaw), (29, -182 + jaw), (13, -178 + jaw)]
        outline = _smooth([P(*a) for a in face])
        c.poly(outline, FACE, None)
        c.poly(_smooth([P(-28, -206), P(-21, -190), P(-6, -182), P(13, -178 + jaw), P(29, -182 + jaw), P(35, -190 + .4 * jaw), P(18, -186 + .8 * jaw), P(0, -190), P(-14, -200),
                        P(-20, -216)]), FACE_SHADE, None)
        c.line(_smooth([P(-20, -193), P(-4, -184.5), P(13, -181 + jaw), P(26, -184 + jaw)], False), FACE_DARK, 2.6)
        c.line(_smooth([P(-23, -209), P(-19, -198), P(-10, -190)], False), WHITE, 2.2)
        c.line(_smooth([P(36, -219), P(41, -211)], False), WHITE, 1.8)
        c.line(outline, EDGE, 1.8, closed=True)
        _hair(c, P, q)
        # Brows with intent, bright eyes, and a mouth that sings.
        lift = 3 * q.mouth + 2 * q.reach
        for x, w, tilt in ((3, 9, 2.6), (28, 7.5, -1.6)):
            c.line(_smooth([P(x - w, -221.5 - lift - tilt * .2), P(x, -227 - lift), P(x + w, -222 - lift + tilt * .2)], False), EDGE, 3.)
            if q.lids > .6:
                c.line(_smooth([P(x - w + 1, -214), P(x, -210.5), P(x + w - 1, -214)], False), EDGE, 2.6)
            else:
                h = 5.4 * (1 - q.lids)
                c.oval(P(x, -213.5), w - 2., h, EDGE, None)
                c.oval(P(x + 2, -214.9), 2.1, 2.1 * (1 - .5 * q.lids), WHITE, None)
        if q.mouth > .1:
            o = q.mouth
            mx, my = P(25, -187.5 + .6 * jaw)
            c.oval((mx, my), 6.5 + 4.5 * o, 2 + 8.4 * o, MOUTH, EDGE, 1.5)
            c.oval((mx, my + 4.6 * o), 4 + 2.6 * o, 1 + 2.8 * o, TONGUE, None)
            c.line([(mx - 5 - 2.4 * o, my - 1 - 5.4 * o), (mx + 5 + 2.4 * o, my - 1 - 5.4 * o)], WHITE, 1 + 1.7 * o)
        else:
            c.line(_smooth([P(17, -187.5), P(25, -185), P(32, -188)], False), EDGE, 2.4)
        _moustache(c, P, q)
        # The near arm: on the hip at rest, or coiled round the stand.
        if q.sing:
            top = P(45 + 3 * q.reach, -190 + 5 * q.mouth)
            foot = (top[0] + 6 + 16 * q.reach, top[1] + 128)
            _microphone(c, foot, top)
            grip = (top[0] + .34 * (foot[0] - top[0]), top[1] + .34 * (foot[1] - top[1]))
            hands['hand_near'] = grip
            _metal(c, [(grip[0] - 22, grip[1] + 11), (grip[0] - 10, grip[1] + 7), (grip[0] + 1, grip[1] + 3)], 7.4, 6.6)
            _sleeve(c, [P(-36, -147), P(-50, -126), P(-30, -112), (grip[0] - 36, grip[1] + 17), (grip[0] - 21, grip[1] + 11)])
            # Two turns round the stand.
            for k in (0, 1):
                y = grip[1] - 7 + 11 * k
                turn = _smooth([(grip[0] - 8, y + 5), (grip[0], y + 1), (grip[0] + 9, y - 3)], False)
                c.line(turn, EDGE, 11.4); c.line(turn, '#b9c6cf', 8.); c.line([(x, z + 1.6) for x, z in turn], '#5a6672', 2.2)
                c.line([(x, z - 1.8) for x, z in turn], WHITE, 1.8)
        else:
            _metal(c, [P(-42, -103), P(-32, -101), P(-24, -106)], 7.4, 6.4)
            hands['hand_near'] = P(-24, -106)
            _sleeve(c, [P(-38, -147), P(-60, -136), P(-65, -117), P(-43, -103)])

    # Drops leave the pool and come back to it.
    if d < 1:
        for j in range(4):
            f = (p / math.tau + j / 4) % 1.
            life = math.sin(math.pi * f) ** .8
            if life < .12:
                continue
            side = -1 if j % 2 == 0 else 1
            x = side * (62 + (17 + 14 * flow + 10 * hurt) * math.sin(math.pi * f))
            _bead(c, P(x, -10 - (20 + 14 * flow + 14 * q.reach) * 4 * f * (1 - f)), (3.4 + 1.2 * (j % 2)) * life, (3.4 + 1.2 * (j % 2)) * life, p + j)
    return hands
    if not alive:
        # The jacket is left on the pool, one sleeve out.
        y = GROUND - 11
        c.line(_smooth([(CX + 22, y - 4), (CX + 44, y - 8), (CX + 62, y + 1)], False), EDGE, 13.)
        c.line(_smooth([(CX + 22, y - 4), (CX + 44, y - 8), (CX + 61, y + .6)], False), COAT, 9.6)
        c.line([(CX + 60, y - 5), (CX + 63, y + 5)], TRIM, 3.)
        rise = 26 * max(0., 1 - (d - .55) / .3)
        c.poly(_smooth([(CX - 44, y + 3), (CX - 38, y - 9 - .4 * rise), (CX - 16, y - 13 - rise), (CX + 4, y - 9 - rise), (CX + 26, y - 14 - .4 * rise), (CX + 38, y - 3), (CX + 24, y + 5), (CX - 12, y + 3)]),
               COAT, EDGE, 1.8)
        c.line(_smooth([(CX - 30, y - 5), (CX - 8, y - 6), (CX + 6, y + 1)], False), COAT_SHADE, 2.6)
        c.line(_smooth([(CX - 34, y - 8 - .4 * rise), (CX - 18, y - 11 - .8 * rise), (CX - 6, y - 9 - .8 * rise)], False), COAT_LIT, 2.)
        c.line(_smooth([(CX - 40, y + 2), (CX - 14, y + 1), (CX + 22, y + 3)], False), TRIM, 2.)


def _render_frame(anim, i, n):
    c = Canvas(FRAME_SIZE)
    _paint(c, pose(anim, i, n))
    return c.finish()


def _body_metrics(w, h):
    # The box holds the body, without the pool's edges and the arms.
    return body_metrics_for_box((96, 50, 188, 305), w, h)


def _hand_points():
    """The hands in each frame of the rows that have them. The game asks a row
    for its near hand before it lets the body play an instrument there."""
    points = {}
    for anim, n, _ in ROWS:
        frames = [_paint(Canvas(FRAME_SIZE), pose(anim, i, n)) for i in range(n)]
        if all('hand_near' in hands for hands in frames):
            points[anim] = {name: [frame[name] for frame in frames] for name in ('hand_near', 'hand_far')}
    return points


def render(out_dir: str | Path, **opts):
    del opts
    result = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE,
                         auto_crop=False, actor_metadata=ACTOR_METADATA, body_metrics_fn=_body_metrics, body_points=_hand_points(),
                         animation_key_map={a: a for a, _, _ in ROWS}, sits_on_ground=True)
    return [result[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]
