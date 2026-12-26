"""The Footnote: a giant scholarly foot that interrupts to add a point.

One bare foot in a tweed trouser cuff, with a mortarboard on top. Its face is
on the instep: half-moon glasses, white brows and a moustache over the toes.
It has an asterisk on its heel. It drums its toes while it waits, hops to go
anywhere, and stamps. It throws daggers, because a dagger is the mark of the
second footnote. On defeat it falls on its heel and gets a toe tag.

The solids and the ink are those of the metal elementals (``_precious_metals``).
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np

from ...authoring.rig import add, lerp, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, bar, blend, capsule, carve, ellipsoid, planes
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, mix, publish, scene, star, track

TARGET_NAME = 'the_footnote'
FRAME_SIZE = (340, 330)
CX, GROUND = 160., 296.
BODY_BOX = (100, 148, 246, 298)
YAW = 42.
WINDUP, ACTIVE, RECOVERY = .72, .16, .80
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
#: When the dagger leaves, in the throw.
THROW_S, THROW_AT = 1.0, .52
ROWS = [('idle', 32, 70), ('walk', 20, 42), ('run', 14, 40), ('turnaround', 13, 40), ('notice', 10, 60), ('talk', 16, 80),
        ('windup', 18, 40), ('attack_side', 42, 40), ('dagger_throw', 25, 40), ('hit', 8, 60), ('death', 40, 60), ('death_idle', 1, 200)]
#: The strokes of light are close to the light tone, so a toe has no white spots.
SKIN = Tones(shadow=(178, 104, 96), base=(232, 164, 138), light=(252, 208, 178), stroke=(253, 216, 188))
TWEED = Tones(shadow=(74, 58, 54), base=(122, 98, 78), light=(160, 132, 102), stroke=(206, 182, 146))
CLOTH = Tones(shadow=(28, 26, 44), base=(52, 48, 76), light=(86, 80, 118), stroke=(150, 144, 186))
HAIR = Tones(shadow=(168, 166, 184), base=(226, 224, 232), light=(248, 247, 250), stroke=(255, 255, 255))
#: Only a deep fold has a line, so the skin is one shape and the toes are apart.
INK = Ink(edge=(42, 22, 34), crease=1.7, simplify=5.0, stroke=.26, fold=.30, gap=90., wobble=.6)
GOLD, NAIL, BLUE = (238, 186, 72), (255, 238, 222), (58, 78, 150)
ANKLE = (0, -6, -24)
#: The five toes: the x of the root and of the tip, the z of the tip, and the
#: size. The big toe is on the near side, and it is the longest. The others stay
#: far forward, so that each one shows past the one before it.
TOES = ((-16.5, -20.5, 82., 12.8), (-3.4, -3.0, 79., 8.8), (7.4, 9.6, 76., 8.2), (17.0, 20.8, 71., 7.6), (25.4, 30.6, 64., 7.0))
#: The joint of the toes.
BALL = (0, 50, 46)


def toe_space(bend, y, z):
    """The place of a point before the toes bent up by `bend` degrees."""
    c, q = math.cos(math.radians(bend)), math.sin(math.radians(bend))
    dy, dz = y-BALL[1], z-BALL[2]
    return BALL[1]+dz*q+dy*c, BALL[2]+dz*c-dy*q


def toes(bend, x, y, z):
    """Five toes. Each has a thin neck and a round pad, so there is a notch
    between the pads and the ball. They touch and do not melt together."""
    y, z = toe_space(bend, y, z)
    d = None
    for rx, tx, tz, r in TOES:
        ty = FLOOR-r
        toe = capsule(x, y, z, (rx, 48.5, 46), (lerp(rx, tx, .75), ty-r*.22, tz-r*1.1), r*.92, r*.74)
        toe = blend(toe, ellipsoid(x, y, z, (tx, ty, tz-r*.25), (r, r*.98, r*1.15)), 5)
        d = toe if d is None else np.minimum(d, toe)
    return np.maximum(d, y-FLOOR)


def foot(look, x, y, z):
    """One solid from the leg to the toes. `look` is the lid and the bend of
    the toes. The heel goes out behind the tendon, and the sole is off the
    floor between the heel and the ball."""
    d = capsule(x, y, z, (0, -52, -24), (0, 6, -22), 17.5, 16)
    d = blend(d, ellipsoid(x, y, z, (0, 43, -37), (17.5, 19.5, 20)), 15)
    d = blend(d, capsule(x, y, z, (0, 10, -18), (-3, 38, 32), 17.5, 14), 16)
    d = blend(d, capsule(x, y, z, (1, 39, -26), (0, 45, 30), 17.5, 14.5), 14)
    # The outer side gets wide slowly, so the ball has no edge before the heel.
    d = blend(d, capsule(x, y, z, (3, 42, -34), (15, 44, 26), 15.5, 15), 16)
    d = blend(d, ellipsoid(x, y, z, (2, 48, 39), (30, 14.5, 19)), 18)
    # The ankle bones.
    d = blend(d, ellipsoid(np.abs(x), y, z, (13.5, 14, -22), (6, 7, 7)), 9)
    d = carve(d, ellipsoid(x, y, z, (-20, 74, 1), (44, 17, 20)), 10)
    return blend(np.maximum(d, y-FLOOR), toes(look[1], x, y, z), 5)


def foot_marks(look, x, y, z, rgb):
    lid, bend = look
    X = np.abs(x)
    front = z > -25
    # The half-moon glasses and the eyes over them, on the shin.
    eyes(rgb, front, x, y+16, (7.9, 5.), (6.6, 7.6), (255, 252, 240), lid, slope=-.06, cover=-3.4, pupil=.40, look=.6)
    u, v = np.hypot((X-8.2)/1.0, y+12.5), y+12.5
    rim = front & (np.abs(u-7.6) < 1.5) & (v > -1.)
    mix(rgb, rim | (front & (np.abs(v+.6) < 1.1) & (X < 15.8)), DARK)
    mix(rgb, (front & (np.abs(u-7.6) < .85) & (v > -.8)) | (front & (np.abs(v+.6) < .55) & (X < 15.5)), GOLD)
    # The asterisk, on both sides of the heel.
    a, r = np.arctan2(y-41, z+35), np.hypot(y-41, z+35)
    ray = np.abs(((a/(math.pi/3)+.5) % 1.)-.5)*r*math.pi/3
    mix(rgb, (X > 8) & (r < 8.2) & (ray < 1.35), BLUE)
    return toe_marks(bend, x, y, z, rgb)


def toe_marks(bend, x, y, z, rgb, nail=NAIL, skin=SKIN):
    """The nail on the top of each tip."""
    y, z = toe_space(bend, y, z)
    for rx, tx, tz, r in TOES:
        a = np.degrees(np.arctan2(FLOOR-r-y, z-tz+r*.35))
        n = ((x-tx)/(r*.62))**2+((a-50)/34)**2
        top = (a > 0) & (a < 100) & (z > tz-r*1.6)
        mix(rgb, top & (n < 1.5), skin.shadow)
        mix(rgb, top & (n < 1.), nail)
    return rgb


#: The clothes are drawn round the leg at this height over their own numbers.
LEG = 10.


def cuff(x, y, z):
    y = y+LEG
    d = bar(x, y, z, (0, -62, -27), (0, -31, -26), 21, 23.5, round_=4)
    return np.minimum(d, bar(x, y, z, (0, -38, -26), (0, -28, -26), 25.5, 25.5, round_=3))


def cuff_marks(x, y, z, rgb):
    y = y+LEG
    a = np.arctan2(x, z+26)*24
    mix(rgb, np.abs((a+60) % 14-7) < .9, TWEED.shadow)
    mix(rgb, np.abs((y+90) % 12-6) < .8, TWEED.shadow)
    mix(rgb, (np.abs((a+67) % 28-14) < .7) | (np.abs((y+94) % 24-12) < .7), (176, 84, 66))
    return rgb


def cap(x, y, z):
    y = y+LEG
    c, s = math.cos(.46), math.sin(.46)
    u, w = c*x+s*(z+27), -s*x+c*(z+27)
    board = planes(u, y+79, w, (((1, 0, 0), 30), ((-1, 0, 0), 30), ((0, 0, 1), 30), ((0, 0, -1), 30), ((0, 1, 0), 2.6), ((0, -1, 0), 2.6)), 2)
    return np.minimum(board, bar(x, y, z, (0, -78, -27), (0, -60, -27), 20, 21.5, round_=2))


def tassel(x, y, z):
    y = y+LEG
    d = capsule(x, y, z, (0, -83, -27), (-25, -81, -12), 1.7)
    d = np.minimum(d, capsule(x, y, z, (-25, -81, -12), (-27, -62, -10), 1.6))
    return np.minimum(np.minimum(d, bar(x, y, z, (-27, -64, -10), (-27, -50, -10), 2.6, 4.6, round_=1)), ellipsoid(x, y, z, (0, -84, -27), (3.6, 2.6, 3.6)))


def moustache(x, y, z):
    X = np.abs(x)
    d = capsule(X, y, z, (2.5, 5, -4), (11, 7.5, -9), 5.2, 4.4)
    return blend(d, capsule(X, y, z, (11, 7.5, -9), (20, 16, -16), 4.2, 1.5), 3)


def hair_marks(x, y, z, rgb):
    X = np.abs(x)
    mix(rgb, (np.abs((X*.9+y*.55) % 4.6-2.3) < .5), HAIR.shadow)
    return rgb


def brows(x, y, z):
    X = np.abs(x)
    d = capsule(X, y, z, (3.0, -22.5, -7), (12, -26.5, -11), 2.9, 2.3)
    return blend(d, capsule(X, y, z, (12, -26.5, -11), (17, -31, -16), 2.1, .8), 2)


BONES = {
    'foot': Bone((0, 40, -30), None, foot, (-40, -104, 112, 38), foot_marks, varies=True),
    'moustache': Bone((0, 4, -6), 'foot', moustache, (-32, -16, 32, 22), hair_marks, layer=44, tones=HAIR),
    'brows': Bone((0, -25, -9), 'foot', brows, (-26, -16, 26, 14), hair_marks, layer=42, tones=HAIR),
    'cuff': Bone((0, -46, -26), 'foot', cuff, (-34, -36, 34, 18), cuff_marks, layer=8, tones=TWEED),
    'cap': Bone((0, -72, -27), 'cuff', cap, (-48, -36, 48, 16), layer=9, tones=CLOTH),
    'tassel': Bone((0, -93, -27), 'cap', tassel, (-40, -14, 40, 44), layer=30, tones=Tones(shadow=(150, 100, 30), base=GOLD, light=(255, 222, 130), stroke=(255, 246, 206))),
}
PUPPET = Puppet(TARGET_NAME, SKIN, INK, BONES, home=YAW, center=CX, ground=GROUND, box=BODY_BOX, sink=4, tilt=5.)
HOP, BOUND = Gait(stride=44., stance=.40, lift=20.), Gait(stride=70., stance=.32, lift=30.)


@dataclass(frozen=True)
class Pose:
    #: How far the foot is over the floor, and how far it leans on its heel (+) or its toes (-).
    up: float = 0.
    lean: float = 0.
    ahead: float = 0.
    #: The toes: up (+) or curled (-), in degrees.
    toe: float = 0.
    cap: float = 0.
    swing: float = 0.
    brow: float = 0.
    lip: float = 0.
    lid: int = 0
    dust: float = 0.
    tag: float = 0.


def hop(t, high, lean):
    """One hop: it rolls on to its toes, goes up, and lands on its heel."""
    air = max(0., min(1., (t-.26)/.52))
    up = high*math.sin(math.pi*air)
    tip = track(t, [(0, 0), (.14, .35), (.26, -1), (.50, -.3), (.76, .85), (.88, .2), (1, 0)])
    return Pose(up=up, lean=lean*tip, toe=track(t, [(0, 0), (.14, 8), (.26, 34), (.42, -16), (.74, 26), (.84, 0), (1, 0)]),
                cap=track(t, [(0, 0), (.22, 5), (.40, -7), (.80, -9), (.90, 7), (1, 0)]), swing=30*math.sin(math.tau*t-.8),
                brow=-3*math.sin(math.pi*air), dust=max(0., 1-(t-.78)/.2) if t > .78 else 0.)


def pose(row, i, n):
    t = clock(row, i, n)
    if row == 'idle':
        # It drums its toes, stops to look at you over its glasses, and starts again.
        drum = max(0., math.sin(math.tau*t*5))*(1. if t < .5 else 0.)
        look = track(t, [(0, 0), (.54, 0), (.64, 1), (.86, 1), (.96, 0), (1, 0)])
        return Pose(toe=24*drum, brow=-3.2*look, lean=-2.5*look, cap=-3*look, swing=7*math.sin(math.tau*t), lid=1 if .74 < t < .79 else 0)
    if row == 'walk':
        return hop(t, 20, 12)
    if row == 'run':
        return hop(t, 30, 17)
    if row == 'talk':
        w = math.tau*t
        return Pose(toe=10+9*math.sin(w*3), lip=2.4*abs(math.sin(w*3)), brow=-2.5+2*math.sin(w), lean=2.5*math.sin(w), cap=3*math.sin(w+1), swing=14*math.sin(w))
    if row == 'notice':
        return Pose(toe=track(t, [(0, 0), (.3, 30), (1, 12)]), brow=track(t, [(0, 0), (.3, -7), (1, -4)]), up=7*math.sin(math.pi*min(1., t/.6)), cap=-9*math.sin(math.pi*t), lid=-1, swing=25*math.sin(math.pi*t))
    if row in ('windup', 'attack_side'):
        s = i*.040/TOTAL
        u = s/A
        # Back on its heel with the sole up, a hang, and flat on the floor.
        return Pose(up=track(s, [(0, 0), (.55*A, 8), (.82*A, 46), (.93*A, 48), (A, 0), (1, 0)]) if u < 1 else 0.,
                    lean=track(s, [(0, 0), (.20*A, -5), (.55*A, 30), (.90*A, 34), (A, 0), (B+.05, 0), (B+.16, 5), (1, 0)]),
                    ahead=track(s, [(0, 0), (.6*A, -6), (A, 30), (B+.10, 30), (1, 0)]),
                    toe=track(s, [(0, 0), (.4*A, 32), (.9*A, 36), (A, -6), (B+.04, 22), (B+.14, 0), (1, 0)]),
                    cap=track(s, [(0, 0), (.6*A, 12), (.9*A, -4), (A, -22), (B+.10, 14), (B+.22, -5), (1, 0)]),
                    swing=track(s, [(0, 0), (.6*A, 30), (A, -70), (B+.12, 50), (B+.28, -18), (1, 0)]),
                    brow=track(s, [(0, 0), (.4*A, 4), (A, 5), (1, 0)]), lid=-1 if u < 1.25 else 1 if u < 1.5 else 0,
                    dust=0. if s < A else max(0., 1-(s-A)/.30))
    if row == 'dagger_throw':
        u = i*.040/THROW_S
        # The dagger is between its first two toes. A kick sends it.
        return Pose(lean=track(u, [(0, 0), (.34, -9), (THROW_AT-.04, 6), (THROW_AT+.05, 32), (.72, 20), (1, 0)]),
                    up=track(u, [(0, 0), (.36, 0), (THROW_AT, 9), (.70, 0), (1, 0)]),
                    toe=track(u, [(0, 0), (.30, -18), (THROW_AT-.05, -22), (THROW_AT+.05, 38), (.76, 10), (1, 0)]),
                    cap=track(u, [(0, 0), (.36, -5), (.60, 13), (1, 0)]), swing=40*math.sin(math.pi*u*1.4)*(1-u), brow=4*math.sin(math.pi*u), lid=0)
    if row == 'hit':
        k = math.sin(math.pi*t)
        return Pose(lean=15*k, up=5*k, toe=30*k, cap=-16*k, swing=45*k, brow=-6*k, lid=1)
    return Pose()


def dagger(c, at, angle, name='dagger', size=1.):
    """The mark of the second footnote, in steel."""
    with c.part(name, at=at, degrees=angle, key=('dagger', size)):
        k = size
        q = lambda pts: [(x*k, y*k) for x, y in pts]
        c.poly(q([(-6, -3.4), (24, -2.6), (34, 0), (24, 2.6), (-6, 3.4)]), '#dfe5f0', '#2a1622', 1.8)
        c.poly(q([(-5, .3), (31, .3), (24, 2.2), (-5, 2.8)]), '#9aa6c2', None)
        c.poly(q([(-9, -10), (-4, -10), (-4, 10), (-9, 10)]), '#eeba48', '#2a1622', 1.6)
        c.poly(q([(-22, -3), (-9, -3), (-9, 3), (-22, 3)]), '#5a3c34', '#2a1622', 1.6)
        c.oval((-24*k, 0), 4.2*k, 4.2*k, '#eeba48', '#2a1622', 1.5)


def standing(p, yaw=YAW, *, held=None, puppet=None, module=None):
    """One pose of a foot. Another foot gives its own puppet and module
    (`something_bad`), with the bones that it has."""
    puppet = puppet or PUPPET
    BONES = puppet.bones
    c = scene(module or sys.modules[__name__])
    view = puppet.view(yaw)
    bx, by = puppet.base(view)
    turn = view.turn
    # The lean is about the heel or the toes, so the sole stays on the floor.
    pivot = view.project(0, FLOOR, -46 if p.lean > 0 else 74)
    joint = view.project(*BONES['foot'].at)
    arm = joint[0]-pivot[0], joint[1]-pivot[1]
    deg = -p.lean*(1 if turn >= 0 else -1)
    spun = rotate_point(arm, deg)
    at = (bx+pivot[0]+spun[0]+turn*p.ahead, by+pivot[1]+spun[1]-p.up)
    # Toes that curl under push the foot up: they do not go into the floor.
    at = at[0], at[1]-max(0., 30*math.sin(math.radians(-p.toe)))
    world = {'foot': (at, deg)}
    sign = 1 if turn >= 0 else -1

    def ride(name, extra=0., shift=(0., 0.)):
        if name not in BONES:
            return
        parent = BONES[name].parent
        (px, py), pd = world[parent]
        a, b = view.project(*BONES[name].at), view.project(*BONES[parent].at)
        off = rotate_point((a[0]-b[0]+shift[0], a[1]-b[1]+shift[1]), pd)
        world[name] = ((px+off[0], py+off[1]), pd+extra*sign)
    # The joint of the toes, for what they hold. The solid of the foot bends
    # its own toes, in steps of three degrees.
    bend = 3*round(p.toe/3)
    a, b = view.project(*BALL), view.project(*BONES['foot'].at)
    off = rotate_point((a[0]-b[0], a[1]-b[1]), deg)
    joint = (at[0]+off[0], at[1]+off[1]), deg-bend*sign
    ride('moustache', 0., (0., -p.lip))
    ride('brows', 0., (0., p.brow))
    ride('cuff', p.cap*.25)
    ride('cap', p.cap)
    ride('tassel', p.swing)
    varied = [name for name, bone in BONES.items() if bone.varies]
    puppet.paint(c, view, world, variants={name: (p.lid, bend) for name in varied})
    if held is not None:
        (tx, ty), td = joint
        a, b = view.project(-10, 44, 80), view.project(*BALL)
        off = rotate_point((a[0]-b[0], a[1]-b[1]), td)
        dagger(c, (tx+off[0], ty+off[1]), td+held*sign if turn >= 0 else 180+td-held)
    if p.dust:
        puffs(c, (at[0]+turn*24, 0), p.dust, 34, GROUND)
        if p.dust > .7 and p.ahead and p.lean < 40:
            star(c, 'blow', (at[0]+turn*92, GROUND-16), 60*(p.dust-.45), '#fff6ce', 9)
    if p.tag:
        toe_tag(c, joint, view, p.tag)
    return c


def toe_tag(c, joint, view, k):
    """A label on a string round the big toe."""
    (tx, ty), td = joint
    a, b = view.project(-18, 48, 66), view.project(*BALL)
    off = rotate_point((a[0]-b[0], a[1]-b[1]), td)
    at = (tx+off[0], ty+off[1])
    with c.part('tag', at=at, degrees=lerp(-60, 0, smoothstep(k)), key=('tag',)):
        c.line([(0, 0), (3, 12)], '#2a1622', 1.6)
        c.poly([(-9, 16), (-3, 11), (9, 11), (15, 16), (15, 38), (-9, 38)], '#f6ead0', '#2a1622', 1.8)
        c.oval((3, 15.5), 1.7, 1.7, '#2a1622', None)
        # It is a footnote to the end.
        for d in (0, 60, 120):
            u, v = 5.2*math.cos(math.radians(d)), 5.2*math.sin(math.radians(d))
            c.line([(3-u, 27-v), (3+u, 27+v)], '#3a4e96', 2.0)


def dying(t, **who):
    """It rises to make one more point, goes over on its heel and lies there."""
    up = track(t, [(0, 0), (.12, 10), (.22, 0), (1, 0)])
    lean = track(t, [(0, 0), (.12, 14), (.24, -8), (.36, 26), (.50, 82), (.56, 74), (.62, 80), (1, 80)])
    still = smoothstep((t-.62)/.1)
    twitch = 12*math.sin(t*70)*(1-still) if .5 < t < .72 else 0.
    return standing(Pose(up=up, lean=lean, ahead=track(t, [(0, 0), (.24, 0), (.50, 62), (1, 62)]), toe=track(t, [(0, 0), (.12, 34), (.36, 10), (.52, 40), (1, 12)])+twitch,
                         cap=track(t, [(0, 0), (.2, -18), (.46, 26), (.60, -6), (1, 0)]), swing=track(t, [(0, 0), (.3, 50), (.55, -80), (.7, -60), (1, -66)]),
                         brow=-5 if t < .5 else 0., lid=-1 if t < .34 else 2 if t < .74 else 1,
                         dust=max(0., 1-(t-.50)/.22) if t > .50 else 0., tag=smoothstep((t-.76)/.16)), **who)


def render_frame(row, i, n):
    if row in ('death', 'death_idle'):
        return dying(1. if row == 'death_idle' else clock(row, i, n)).finish()
    held = None
    if row == 'dagger_throw' and .14 < i*.040/THROW_S < THROW_AT:
        held = -8.
    return standing(pose(row, i, n), turn_yaw(YAW, i, n) if row == 'turnaround' else YAW, held=held).finish()


TRAITS = ['business', 'scholar', 'foot', 'peaceful']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'The Footnote'},
    'body': {'body_plan': 'Foot', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Hop', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'bare_hands'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': 'A giant bare foot in a tweed cuff and a mortarboard, with half-moon glasses and a white moustache on its instep.',
    'gameplay_description': 'It corrects people. Provoked, it hops, stamps flat, and kicks daggers from between its toes. It gets a toe tag on defeat.',
    'animation_bindings': {
        **{key: {'animation': row, 'events': []} for key, row in (
            ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'), ('locomotion.turnaround', 'turnaround'),
            ('interaction.talk', 'talk'), ('combat.notice', 'notice'), ('combat.windup', 'windup'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': A, 'event': 'hitbox_active_start', 'source': 'the_footnote.stamp'}, {'t': B, 'event': 'hitbox_active_end', 'source': 'the_footnote.stamp'}]}}}


def render(out_dir, **opts):
    return publish(PUPPET, ROWS, render_frame, out_dir, ACTOR_METADATA, frame_size=FRAME_SIZE, gaits={'walk': HOP, 'run': BOUND})


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
