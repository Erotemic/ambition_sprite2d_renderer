"""Monster: a great mound of fur in high-top sneakers.

Jon, 2026-12-23, for room 808017...000 of Hylbert's Hotel (the order of the
monster group): "a new Gossamer inspired character that we might want to use
elsewhere too. They can just be called monster." Ours is raspberry red, with two
small horns, an underbite and hands with claws. All of the body is one mass of
fur, broad at the top and narrow over the shoes, so the walk is in the shoes, the
sway and the arms.

The rows cover a resident and a fighter. No drop shadows.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.common_draw import Canvas
from ...authoring.rig import frame_phase as phase, smooth_track as track
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'monster'
DISPLAY_NAME = 'Monster'
FRAME_SIZE = (420, 410)
CX, GROUND = 200., 388.
ROWS = [('idle', 24, 80), ('walk', 24, 45), ('run', 20, 34), ('talk', 16, 80), ('notice', 12, 60), ('windup', 10, 55), ('attack_side', 12, 42),
        ('taunt', 24, 60), ('hit', 9, 60), ('death', 24, 55), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'death_idle'}
TRAITS = ['monster', 'furry', 'giant', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_monster', 'display_name': DISPLAY_NAME},
    'body': {'body_plan': 'Biped', 'body_kind': 'Wide', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}},
    'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'combat.melee': {'animation': 'attack_side', 'events': []},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
    'tags': TRAITS,
    'authoring_description': 'A great mound of raspberry-red fur in teal high-top sneakers, with two small horns, big eyes and an underbite.',
    'gameplay_description': 'A large, soft-hearted resident. The rows also have a swipe and a roar, for a fight.',
}

INK = '#3a0f1f'
FUR, FUR_LIT, FUR_MID, FUR_DARK = '#c93a4e', '#ec6a70', '#ab2a43', '#7d1a35'
HORN, HORN_SHADE, CLAW = '#f1e2bd', '#c9ad7c', '#f6ecd2'
SHOE, SHOE_SHADE, SOLE, LACE = '#2fa39c', '#1f746f', '#f6f1e4', '#fffdf6'
EYE, PUPIL, MOUTH, TONGUE, TOOTH = '#fffbe9', '#241019', '#4a0f22', '#d8566b', '#fff6dc'


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.    # how far the shoes go
    lean: float = 0.
    near: tuple = (0., 0.)  # the near arm: how high, how far forward (0 hangs)
    far: tuple = (0., 0.)
    mouth: float = 0.
    lids: float = 0.
    brow: float = 0.      # 1 worried, -1 cross
    squash: float = 0.
    bristle: float = 0.   # the fur stands out
    death: float = 0.


def pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    p = math.tau * (t % 1.)
    if anim == 'idle':
        return Pose(cycle=p, squash=.016 * math.sin(p), lids=track(t, [(0, 0), (.62, 0), (.68, 1), (.74, 0), (1, 0)]), brow=.35,
                    near=(.03 * math.sin(p), .04), far=(.03 * math.sin(p + 1), .04))
    if anim in ('walk', 'run'):
        m = 1. if anim == 'walk' else 1.7
        return Pose(cycle=p, stride=m, lean=.10 * m, squash=.022 * m * math.cos(2 * p), near=(.08 * m, .30 * m * math.sin(p)), far=(.08 * m, -.30 * m * math.sin(p)),
                    brow=.2, bristle=.12 * m)
    if anim == 'talk':
        return Pose(cycle=p, mouth=.22 + .3 * (.5 - .5 * math.cos(3 * p)), brow=.5, near=(.34 + .08 * math.sin(2 * p), .35), far=(.05, .05), squash=.014 * math.sin(2 * p))
    if anim == 'notice':
        k = track(t, [(0, 0), (.3, 1), (1, .7)])
        return Pose(cycle=p, squash=.07 * k, brow=k, bristle=.5 * k, near=(.25 * k, .1), far=(.25 * k, .1), mouth=.25 * k)
    if anim == 'windup':
        k = track(t, [(0, 0), (1, 1)])
        return Pose(cycle=.3 * p, lean=-.22 * k, squash=-.05 * k, brow=-k, near=(-.72 * k, 0.), far=(.35 * k, .35 * k), bristle=.4 * k, mouth=.35 * k)
    if anim == 'attack_side':
        k = track(t, [(0, 0), (.28, 1), (.55, 1), (1, 0)])
        up = track(t, [(0, -.72), (.28, .0), (.5, .16), (1, .02)])
        return Pose(lean=-.22 + .52 * k, squash=-.04 * k, brow=-1. + .6 * t, near=(up, 1.05 * k), far=(.35 * (1 - t), .35 - .4 * k), bristle=.4 * (1 - t), mouth=.8 * k)
    if anim == 'taunt':
        k = track(t, [(0, 0), (.22, 1), (.76, 1), (1, 0)])
        shake = math.sin(9 * math.tau * t) * k
        return Pose(cycle=p, squash=.09 * k, brow=-.8 * k, near=(-1.02 * k, .05 * shake), far=(1.10 * k, -.02 + .05 * shake), mouth=k, lean=.03 * shake, bristle=.8 * k)
    if anim == 'hit':
        k = math.sin(math.pi * t)
        return Pose(lean=-.26 * k, squash=-.06 * k, lids=k, brow=k, near=(.4 * k, -.2 * k), far=(.4 * k, .4 * k), mouth=.4 * k, bristle=.7 * k)
    if anim in ('death', 'death_idle'):
        d = 1. if anim == 'death_idle' else track(t, [(0, 0), (.15, .04), (.8, 1), (1, 1)])
        return Pose(cycle=0., death=d, lids=min(1., 2 * d), brow=.8, squash=-.46 * d, near=(-.27 * d, 0.), far=(.27 * d, 0.))
    raise ValueError(anim)


def _smooth(points, closed=True, n=8):
    m, out = len(points), []
    for i in range(m if closed else m - 1):
        q = [points[(i + k) % m] if closed else points[max(0, min(m - 1, i + k))] for k in (-1, 0, 1, 2)]
        for j in range(n):
            t = j / n
            out.append(tuple(.5 * (2 * q[1][a] + (q[2][a] - q[0][a]) * t + (2 * q[0][a] - 5 * q[1][a] + 4 * q[2][a] - q[3][a]) * t * t
                                   + (3 * q[1][a] - q[0][a] - 3 * q[2][a] + q[3][a]) * t ** 3) for a in (0, 1)))
    return out if closed else out + [points[-1]]


def _noise(k):
    """A steady value from 0 to 1 for each lock of fur."""
    return (math.sin(12.9898 * k + 4.1) * 43758.5453) % 1.


def _shag(points, depth, step=13., flow=0., seed=0):
    """A closed outline (clockwise on the screen) with locks of fur on it.
    Each lock leaves the edge, and hangs."""
    ring = _smooth(points)
    out, walked, k = [], 0., 0
    for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1]):
        walked += math.hypot(x1 - x0, y1 - y0)
        if walked < step:
            continue
        walked = 0.
        k += 1
        d = math.hypot(x1 - x0, y1 - y0) or 1.
        tx, ty = (x1 - x0) / d, (y1 - y0) / d
        nx, ny = ty, -tx
        size = depth * (.65 + .7 * _noise(k + seed))
        fall = .55 * size + 1.5 * math.sin(flow + .8 * k)
        # The lock leans along the edge where the edge goes down.
        along = .5 * step * (1 if ty > 0 else -1)
        out += [(x0 - .30 * step * tx, y0 - .30 * step * ty), (x0 + nx * size + along * tx, y0 + ny * size + fall)]
    return out


def _fur(c, points, depth, fill, seed=0, flow=0., step=13.):
    c.poly(_shag(points, depth, step, flow, seed), fill, INK, 2.2)


def _shoe(c, x, y, tilt, near):
    """A high-top sneaker. ``x``, ``y`` is the middle of its sole."""
    a = math.radians(tilt)
    ca, sa = math.cos(a), math.sin(a)
    at = lambda px, py: (x + px * ca - py * sa, y + px * sa + py * ca)
    pts = lambda *ps: [at(*p) for p in ps]
    c.poly(_smooth(pts((-22, -8), (-23, -30), (-18, -44), (4, -45), (8, -31), (26, -25), (40, -16), (41, -7)), n=5), SHOE if near else SHOE_SHADE, INK, 2.2)
    c.poly(_smooth(pts((24, -24), (38, -17), (41, -8), (25, -8)), n=4), SOLE, INK, 1.6)
    c.poly(_smooth(pts((-25, -10), (42, -10), (45, -4), (41, 1), (-23, 1), (-27, -4)), n=4), SOLE, INK, 2.)
    c.line(pts((-22, -4), (41, -4)), '#d2475a', 2.2)
    for k in range(3):
        c.line(pts((2 + 6 * k, -36 + 5.5 * k), (13 + 6 * k, -29 + 4.5 * k)), LACE, 2.4)
    c.oval(at(-9, -29), 6.2, 6.2, SOLE, INK, 1.4)
    c.oval(at(-9, -29), 2.2, 2.2, '#d2475a', None)


def _arm(c, shoulder, pose_of, near, flow):
    """A long shaggy arm: it hangs to the knee, and goes up in an arc. A height
    below 0 takes it up on the other side, away from where the body looks."""
    lift, ahead = pose_of
    side = 1 if near else .92
    upper = math.radians(96 - 118 * lift - 42 * ahead + (12 if near else -4))
    fore = math.radians(84 - 128 * lift - 88 * ahead)
    x, y = shoulder
    ex, ey = x + 62 * side * math.cos(upper), y + 62 * side * math.sin(upper)
    hx, hy = ex + 66 * side * math.cos(fore), ey + 66 * side * math.sin(fore)
    base, dark = (FUR, FUR_MID) if near else (FUR_MID, FUR_DARK)
    # The hand, before the cuff of fur: a dark palm and four claws.
    ux, uy = math.cos(fore), math.sin(fore)
    palm = (hx + 9 * ux, hy + 9 * uy)
    for k in (-1.5, -.5, .5, 1.5):
        turn = fore + .30 * k
        root = (palm[0] + 9 * math.cos(turn) - 5 * k * uy, palm[1] + 9 * math.sin(turn) + 5 * k * ux)
        tip = (root[0] + 19 * math.cos(turn), root[1] + 19 * math.sin(turn))
        wx, wy = -4.4 * math.sin(turn), 4.4 * math.cos(turn)
        c.poly([(root[0] + wx, root[1] + wy), tip, (root[0] - wx, root[1] - wy)], CLAW, INK, 1.7)
    c.oval(palm, 15, 14, dark, INK, 2.)
    line = _smooth([(x, y), (ex, ey), (hx, hy)], False, 10)
    left, right = [], []
    for k, (px, py) in enumerate(line):
        qx, qy = line[min(len(line) - 1, k + 1)]
        rx, ry = line[max(0, k - 1)]
        d = math.hypot(qx - rx, qy - ry) or 1.
        nx, ny = -(qy - ry) / d, (qx - rx) / d
        r = 21 - 3 * math.sin(math.pi * k / len(line)) + 3 * k / len(line)
        left.append((px - nx * r, py - ny * r)); right.append((px + nx * r, py + ny * r))
    outline = (left + right[::-1])[::4]
    _fur(c, outline, 9, base, seed=31 if near else 77, flow=flow, step=12.)
    for k in range(2, len(line) - 2, 4):
        px, py = line[k]
        c.line(_smooth([(px - 6, py - 5), (px - 3, py + 4), (px - 7, py + 11)], False, 4), dark, 2.4)
        c.line(_smooth([(px + 8, py - 3), (px + 8, py + 5), (px + 3, py + 11)], False, 4), FUR_LIT if near else dark, 1.9)
    return palm


#: The mass of fur, from the left of the crown, clockwise. It is broad at the
#: shoulders and narrow at the ankles.
BODY = [(-58, -286), (-20, -304), (26, -304), (62, -284), (86, -246), (96, -196), (88, -146), (72, -104), (58, -72), (44, -48), (6, -40), (-38, -46), (-60, -70),
        (-78, -100), (-94, -148), (-98, -200), (-86, -248)]


def _paint(c, q):
    hands = {}
    p, d = q.cycle, q.death
    tall = 1. + q.squash
    wide = 1. - .55 * q.squash + .12 * d
    bob = -5 * q.stride * abs(math.sin(p)) if q.stride else 0.

    def P(x, y):
        u = max(0., -y / 300.)
        sway = 230 * q.lean * u * u + (4 * math.sin(p) + 7 * q.stride * math.sin(p)) * u * (1 - d)
        return CX + x * wide + sway, GROUND + y * tall + bob * min(1., 4 * u)

    # The shoes. The one that comes forward is off the floor.
    for near, off in ((False, math.pi), (True, 0.)):
        s = math.sin(p + off)
        lift = max(0., math.cos(p + off)) * 15 * min(1.4, q.stride)
        x = (-30 if near else 26) + 27 * min(1.5, q.stride) * s
        spread = (-22 if near else 24) * d
        if not near:
            _arm(c, P(60, -206), q.far, False, p + 2)
            _shoe(c, CX + x + 8 + spread, GROUND - lift, -.9 * lift, False)
        else:
            _shoe(c, CX + x + spread, GROUND - lift, -.9 * lift, True)

    # The horns are behind the fur of the crown.
    for x, lean in ((-34, -9), (34, 9)):
        root, tip = P(x, -290), P(x + 2.4 * lean, -334)
        c.poly(_smooth([(root[0] - 12, root[1] + 6), (root[0] - 9, root[1] - 14), tip, (root[0] + 11, root[1] - 12), (root[0] + 12, root[1] + 6)], n=5), HORN, INK, 2.)
        c.line([(root[0] + 5, root[1] - 6), (tip[0] + 1, tip[1] + 9)], HORN_SHADE, 3.)

    depth = 13 + 9 * q.bristle
    _fur(c, [P(*a) for a in BODY], depth, FUR, seed=3, flow=p)
    # The dark side, away from the light, and under the chin.
    c.poly(_shag([P(*a) for a in ((56, -262), (80, -240), (88, -194), (80, -146), (62, -102), (44, -62), (26, -56), (40, -98), (54, -146), (62, -200))], 7, 12., p, 9), FUR_MID, None)
    # Locks of fur over the body, in rows.
    k = 0
    for row in range(7):
        y = -258 + 28 * row
        half = 84 - 1.6 * abs(row - 2) ** 1.9
        for col in range(-3, 4):
            k += 1
            x = half * (col + .5 * (row % 2) - .2) / 3.4 + 7 * (_noise(k) - .5)
            if abs(x) > half - 6 or (y < -172 and -34 < x < 66):
                continue  # the face
            w, h = 7 + 3 * _noise(k + 50), 15 + 7 * _noise(k + 90)
            sway = 2 * math.sin(p + .5 * k)
            c.line(_smooth([P(x - w, y), P(x - .2 * w + sway, y + .62 * h), P(x + sway, y + h)], False, 4), FUR_DARK if x > 24 else FUR_MID, 2.7)
            c.line(_smooth([P(x + w, y - 1), P(x + .5 * w + sway, y + .5 * h), P(x + sway, y + h)], False, 4), FUR_LIT if x < 30 else FUR_MID, 2.1)

    # The face: two big eyes under a fringe, and a wide mouth low in the fur.
    o = q.mouth
    low = -182
    mouth = [(-24, low - 8), (16, low - 2), (58, low - 10), (62, low - 2 + 6 * o), (42, low + 9 + 34 * o), (14, low + 12 + 40 * o), (-12, low + 8 + 32 * o), (-28, low + 4 * o)]
    if o > .08:
        c.poly(_smooth([P(*a) for a in mouth], n=6), MOUTH, INK, 2.2)
        c.poly(_smooth([P(-6, low + 8 + 26 * o), P(14, low + 4 + 20 * o), P(36, low + 8 + 26 * o), P(16, low + 10 + 36 * o)], n=5), TONGUE, None)
    else:
        c.line(_smooth([P(-26, low - 6), P(-6, low + 3), P(18, low + 5), P(42, low + 2), P(60, low - 8)], False), INK, 4.)
    for x, tall_tooth in ((-8, 17), (42, 19)):
        y = low + 5 + 26 * o
        c.poly([P(x - 7, y + 3), P(x - 2, y - tall_tooth), P(x + 7, y + 3)], TOOTH, INK, 1.7)
    for x, r in ((-8, 21), (40, 23)):
        ex, ey = P(x, -226)
        ry = r * (1.08 + .12 * max(0., q.squash) * 6)
        if q.lids > .7:
            c.oval((ex, ey), r, ry, FUR_MID, INK, 2.2)
            c.line(_smooth([(ex - r + 3, ey + 2), (ex, ey + 8), (ex + r - 3, ey + 2)], False), INK, 3.)
            continue
        c.oval((ex, ey), r, ry, EYE, INK, 2.4)
        c.oval((ex + 6, ey + 3), 8.4, 9.6, PUPIL, None)
        c.oval((ex + 9, ey - 1), 3., 3.4, '#ffffff', None)
        if q.lids > .15:
            c.poly([(ex - r, ey - ry), (ex + r, ey - ry), (ex + r, ey - ry + 2 * ry * q.lids), (ex - r, ey - ry + 2 * ry * q.lids)], FUR_MID, None)
    # The fringe is the brow: it lifts in the middle for worry, and drops for anger.
    b = q.brow
    for x, w, inner in ((-10, 27, 1), (41, 28, -1)):
        y = -250 - 4 * abs(b)
        rise = 9 * b * inner
        lock = [P(x - w, y - 9 + (rise if inner < 0 else -rise) * -1), P(x, y - 15), P(x + w, y - 9 - rise * (1 if inner > 0 else -1)),
                P(x + w - 2, y + 4 - rise * (1 if inner > 0 else -1)), P(x, y + 4), P(x - w + 2, y + 4 + (rise if inner > 0 else -rise))]
        _fur(c, lock, 7, FUR_MID, seed=int(100 + x), flow=p, step=8.)
    hands['hand_far'] = P(60, -120)
    hands['hand_near'] = _arm(c, P(-66, -204), q.near, True, p)
    return hands


def _render_frame(anim, i, n):
    c = Canvas(FRAME_SIZE)
    _paint(c, pose(anim, i, n))
    return c.finish()


def _body_metrics(w, h):
    return body_metrics_for_box((118, 82, 284, 389), w, h)


def render(out_dir: str | Path, **opts):
    del opts
    result = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=_render_frame, out_dir=Path(out_dir), frame_size=FRAME_SIZE,
                         auto_crop=False, actor_metadata=ACTOR_METADATA, body_metrics_fn=_body_metrics,
                         animation_key_map={a: a for a, _, _ in ROWS}, sits_on_ground=True)
    return [result[k] for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')]
