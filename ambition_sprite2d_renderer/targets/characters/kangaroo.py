"""Red kangaroo with paired hind-leg hops and tail-supported slow gait."""
from __future__ import annotations

import math
from dataclasses import dataclass

from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track, smoothstep
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ._quadruped_contours import articulated, sweep
from ._heavy_quadruped import Anatomy, Coat, LegPose, blend, projection, shape, line
from ._small_mammals import SmallMammalArt, MammalPose, rows
from . import _art_cast_kit as K

TARGET_NAME = 'kangaroo'


def make_metadata(name: str, label: str, traits: list[str], desc: str):
    meta = K.enemy_metadata(
        name,
        label,
        'Quadruped',
        'Standard',
        'Medium',
        'Walk',
        ['animal', 'marsupial', 'macropod', *traits],
        desc,
    )
    meta['tags'] = ['animal', 'marsupial', 'macropod', *traits]
    for row in ('run', 'jump', 'fall', 'land'):
        meta['animation_bindings']['locomotion.' + row] = {'animation': row, 'events': []}
    meta['animation_bindings']['action.melee.primary'] = {'animation': 'attack_side', 'events': []}
    return meta


RED_COAT = Coat('#aa7a57', '#d7b08b', '#80583f', '#8b6550', '#b99274', '#4a382e')
RED_ANATOMY = Anatomy(
    69., -6., 13., 14.,
    (33., 36.), (23., 26.),
    (21., 10., 5.), (7., 5., 3.), 6.,
    Gait(29., .70, 15., 'cosine'), Gait(38., .36, 22., 'cosine'),
    RED_COAT, (145, 57, 263, 247),
)
META = make_metadata(
    TARGET_NAME,
    'Red Kangaroo',
    [],
    'A red kangaroo with tall ears, powerful hind legs, and a muscular supporting tail.',
)


@dataclass(frozen=True)
class KangarooPose(MammalPose):
    slow: float = 0.
    hop: float = 0.
    kick: float = 0.
    tail_support: float = 0.


class KangarooArt(SmallMammalArt):
    FRAME_SIZE = (380, 280)
    CENTER, GROUND = 205., 247.
    HEAD_AT = (21., 0., -83.)
    BASE_ROWS, MIRROR_OF, ROWS, TWEENS = rows([
        ('jump', 10, 50), ('fall', 8, 75), ('land', 10, 45), ('feed', 12, 95)
    ])
    PAW = '#735640'
    EAR = '#b7867a'
    BELLY = '#ead6b7'
    MUZZLE = '#d2b393'

    def leg_root_height(self, leg):
        if leg.kind == 'hind':
            return 0.
        else:
            return -48.

    def pose(self, row, i, n):
        t = frame_phase(i, n, row in ('idle', 'walk', 'run', 'fall', 'feed'))
        a = math.tau * t
        if row == 'idle':
            return KangarooPose(bob=.8 * math.sin(a), nod=2 * math.sin(a), ear=4 * math.sin(a * 2), eye='shut' if i == 9 else 'open')
        if row == 'turnaround':
            return KangarooPose()
        if row == 'walk':
            support = smooth_track(t, [(0, 0), (.16, 1), (.60, 1), (.73, 0), (1, 0)])
            return KangarooPose(
                phase=t, slow=1., tail_support=support,
                tilt=54 + 3.5 * math.sin(a), bob=31 + 2 * math.cos(a), nod=-14,
                tail=6 * math.sin(a), ear=4 * math.sin(a),
            )
        if row == 'run':
            k = smooth_track(t, [(0, 0), (.25, 0), (.52, 1), (.78, .8), (1, 0)])
            return KangarooPose(
                phase=t, hop=k, charge=True, tilt=16 + 8 * k,
                bob=11 - 15 * k, nod=-6, tail=11 + 16 * k, ear=-8 * k,
            )
        if row == 'jump':
            k = smoothstep(t)
            return KangarooPose(hop=k, tilt=14 + 15 * k, bob=10 - 15 * k, nod=-6, tail=14 + 14 * k)
        if row == 'fall':
            return KangarooPose(hop=.65 + .08 * math.sin(a), tilt=19, bob=-3, nod=-3, tail=28)
        if row == 'land':
            k = math.sin(math.pi * t)
            return KangarooPose(hop=.65 * (1 - t), tilt=15 + 15 * k, bob=18 * k, tail=20 * (1 - t), nod=-7 * k)
        if row == 'notice':
            k = math.sin(math.pi * t)
            return KangarooPose(nod=-8 * k, tilt=-4 * k, ear=-12 * k, eye='wide')
        if row == 'windup':
            return KangarooPose(tilt=-9, bob=9, kick=.16, tail_support=1., eye='narrow')
        if row == 'attack_side':
            k = math.sin(math.pi * t) ** 1.5
            return KangarooPose(kick=k, tilt=-15 * k, bob=7 * k, tail_support=k, eye='narrow', ear=12 * k)
        if row == 'hit':
            k = math.sin(math.pi * t)
            return KangarooPose(tilt=-14 * k, bob=7 * k, nod=9 * k, ear=22 * k, eye='shut')
        if row == 'death':
            k = smoothstep(t)
            return KangarooPose(tilt=75 * k, bob=40 * k, fold=k, nod=10 * k, tail=25 * k, eye='shut', fade=1 - max(0, t - .8) / .2)
        if row == 'feed':
            return KangarooPose(tilt=55, bob=34, nod=22 + 3 * math.sin(a * 3), slow=1., tail_support=1., feed=.5 + .5 * math.sin(a * 3))
        raise ValueError(row)

    def leg_pose(self, p, leg, yaw):
        P = projection(yaw)
        root = add((p.dx, p.bob), rot((leg.x, self.leg_root_height(leg)), p.tilt))
        floor = self.a.height - 6
        if leg.kind == 'hind':
            distal = (13., 7.)
            bend = -1.
            pitch = 0.
            target = (leg.x + 15, floor)
            if p.slow and p.phase is not None:
                x, lift = self.a.gait.foot_offset(p.phase, .42)
                target = (leg.x + 17 + x, floor - lift)
                pitch = -lift * .65
            if p.charge:
                x, lift = self.a.charge_gait.foot_offset(p.phase, 0.)
                target = (leg.x + 15 + x, floor - lift)
                pitch = -lift * .8
            elif p.hop:
                target = (leg.x + 15 - 7 * p.hop, floor - 29 * p.hop)
                pitch = -23 * p.hop
            if p.kick:
                target = (leg.x + 15 + 41 * p.kick, floor - 42 * p.kick)
                pitch = -27 * p.kick
            if p.fold:
                target = (leg.x + 15 + 23 * p.fold, floor - 3 * p.fold)
        else:
            distal = (2.8, 7.)
            bend = -1.
            pitch = -8.
            target = add((p.dx, p.bob), rot((25., -11. + 7 * p.hop), p.tilt))
            if p.slow:
                if p.phase is not None:
                    x, lift = self.a.gait.foot_offset(p.phase, 0.)
                else:
                    x, lift = (0., 0.)
                target = add((p.dx, p.bob), rot((24. + .45 * x, -10. + .20 * lift), p.tilt))
                pitch = -lift * .35
            if p.kick:
                target = add((p.dx, p.bob), rot((28., -17.), p.tilt))
            if p.fold:
                target = add((p.dx, p.bob), rot((21., -8.), p.tilt))
        knee, ankle, foot = articulated(root, target, leg.lengths, distal, bend, pitch)
        Q = lambda pt: add(self.rest_origin(yaw), P(pt[0], leg.z, pt[1]))
        return LegPose(Q(root), Q(knee), Q(ankle), Q(foot), Q(target), pitch * math.cos(math.radians(yaw)))

    def tail_geometry(self, p):
        base = add((p.dx, p.bob), rot((-24., 9.), p.tilt))
        floor = self.a.height - 1
        goal = (-112., floor - 4 - 32 * p.hop - 10 * bool(p.charge))
        if p.slow:
            goal = (-122 + 4 * math.sin(math.tau * (p.phase or 0)), floor - 2 - 7 * (1 - p.tail_support))
        if p.fold:
            goal = (-100., floor - 8)
        dy = goal[1] - base[1]
        span = math.sqrt(max(1., 110.5 ** 2 - dy ** 2))
        goal = (max(goal[0], base[0] - span), goal[1])
        joint, tip = two_bone_ik_points(base, goal, 52., 59., bend=-1., fold_margin=.1, extension_margin=.1)
        return base, joint, tip

    def draw_tail(self, c, p, yaw):
        co = self.a.coat
        P = projection(yaw)
        base, joint, tip = self.tail_geometry(p)
        at = add(self.rest_origin(yaw), P(base[0], 0., base[1]))
        pts = []
        azimuth = math.radians(10.)
        for q in (base, joint, tip):
            dx = q[0] - base[0]
            pts.append(sub(add(self.rest_origin(yaw), P(base[0] + dx * math.cos(azimuth), dx * math.sin(azimuth), q[1])), at))
        with c.part('tail', at=at, parent='torso', key=('tail', yaw, tuple(pts))):
            c.poly(sweep(pts, (13., 8.5, 2.1)), co.base, co.ink, 1.6)
            line(c, [add(pts[0], (0, -4)), add(pts[1], (0, -3)), pts[2]], co.light, 1.2)
            for t in (.22, .40, .62):
                x = pts[0][0] + t * (pts[1][0] - pts[0][0])
                y = pts[0][1] + t * (pts[1][1] - pts[0][1])
                line(c, [(x - 4, y - 1), (x, y), (x + 3, y + 1)], co.shade, .75)

    def draw_torso(self, c, p, yaw):
        co = self.a.coat
        B = lambda a, b: blend(a, b, yaw)
        with c.part('torso', at=self.origin(p, yaw), degrees=p.tilt, key=('body', yaw)):
            shape(c, B(
                [(-29, 14), (-34, 1), (-31, -20), (-22, -45), (-12, -63), (2, -74), (20, -76), (31, -66), (34, -50), (28, -31), (30, -7), (31, 10), (18, 23), (-1, 27), (-21, 24)],
                [(-24, 14), (-30, 1), (-27, -19), (-21, -42), (-13, -61), (0, -74), (13, -70), (21, -55), (25, -33), (26, -10), (25, 2), (24, 14), (13, 25), (0, 27), (-13, 25)]
            ), co.base, co.ink, 1.8)
            shape(c, B(
                [(-24, -6), (-22, -28), (-13, -47), (-1, -63), (15, -71), (21, -59), (12, -42), (2, -22), (0, 0), (-17, 10)],
                [(-22, -6), (-20, -24), (-14, -46), (-7, -64), (0, -70), (7, -64), (14, -46), (20, -24), (22, -6), (0, 6)]
            ), co.light)
            shape(c, B(
                [(20, -63), (25, -44), (22, -24), (25, -6), (24, 11), (13, 24), (-1, 23), (0, 5), (5, -19), (9, -42)],
                [(-10, -61), (10, -61), (17, -38), (20, -13), (19, 12), (10, 23), (0, 25), (-10, 23), (-19, 12), (-17, -38)]
            ), self.BELLY)
            line(c, B([(-17, -4), (-9, -10), (-1, -12), (7, -9)], [(-13, -4), (-6, -7), (0, -8), (6, -7)]), co.shade, 1.1)
            line(c, B([(-14, -17), (-7, -24), (0, -27), (6, -24)], [(-10, -18), (-5, -25), (0, -27), (5, -25)]), co.shade, .9)

    def ear_socket(self, s):
        return (-11., s * 11., -14.)

    def paint_ear(self, c, co):
        shape(c, [(-6, 5), (-10, -8), (-11, -22), (-7, -33), (0, -38), (8, -31), (10, -13), (6, 4)], co.base, co.ink, 1.3)
        shape(c, [(-3, 1), (-7, -12), (-7, -24), (-2, -31), (4, -27), (5, -12), (2, 0)], self.EAR)
        line(c, [(-6, -10), (-7, -22), (-3, -33)], co.light, 1.)

    def paint_head(self, c, B, p, yaw):
        co = self.a.coat
        shape(c, B(
            [(-20, -2), (-19, -15), (-10, -21), (3, -22), (14, -16), (21, -8), (33, -4), (40, 2), (39, 9), (30, 14), (15, 17), (0, 18), (-13, 11)],
            [(-17, -3), (-16, -15), (-9, -22), (0, -24), (9, -22), (16, -15), (18, -3), (18, 8), (12, 16), (0, 20), (-12, 16), (-18, 8), (-18, 1)]
        ), co.base, co.ink, 1.6)
        shape(c, B(
            [(-15, -9), (-9, -18), (5, -19), (15, -13), (7, -7), (-6, -5)],
            [(-13, -9), (-7, -18), (0, -20), (7, -18), (13, -9), (0, -6)]
        ), co.light)
        shape(c, B(
            [(5, 0), (19, -2), (35, 1), (40, 5), (33, 11), (16, 16), (1, 12)],
            [(-13, 4), (-7, -1), (7, -1), (13, 4), (11, 14), (0, 18), (-11, 14)]
        ), self.MUZZLE)
        self.eyes(c, B, p, yaw, side=(6, -8), front=10., r=3.5)
        self.snout(c, B, p, yaw, (36, 4), (0, 5), whiskers=False)

    def paint_paw(self, c, B, leg, col):
        co = self.a.coat
        if leg.kind == 'fore':
            shape(c, B(
                [(-7, -6), (-2, -9), (4, -8), (9, -4), (11, 1), (9, 5), (1, 6), (-7, 4)],
                [(-6, -5), (-4, -8), (4, -8), (6, -4), (7, 2), (5, 5), (-5, 5), (-7, 2)]
            ), col, co.ink, 1.1)
            for j in range(3):
                x, y = B([(5 + j * 1.6, 1 + j * .8)], [((j - 1) * 3.2, 2.4)])[0]
                line(c, [(x - 1, y - 2), (x, y + 1)], co.ink, .75)
                c.poly([(x - .8, y + 1), (x + .9, y + 1), (x + .7, y + 3)], '#ded2b9', co.ink, .55)
        else:
            shape(c, B(
                [(-13, -7), (-6, -10), (5, -6), (18, -5), (26, -1), (27, 3), (20, 6), (1, 6), (-12, 3)],
                [(-7, -6), (-4, -10), (4, -10), (8, -5), (9, 2), (7, 9), (0, 12), (-7, 9), (-9, 2)]
            ), col, co.ink, 1.25)
            for j in range(3):
                x, y = B([(18 + j * 2, -2 + j * 1.5)], [(-4 + 4 * j, 7)])[0]
                line(c, [(x - 3, y - 1), (x, y + 1)], co.ink, .8)
                c.poly([(x, y), (x + 2, y + 1), (x + 1, y + 3)], '#d1bda0', co.ink, .55)


ART = KangarooArt(TARGET_NAME, RED_ANATOMY, META)
ACTOR_METADATA = ART.ACTOR_METADATA
FRAME_SIZE = ART.FRAME_SIZE
ROWS = ART.ROWS
render = ART.render
_render_frame = ART.render_frame
TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
