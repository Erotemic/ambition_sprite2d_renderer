"""Civic robot dogs, drawn from the side.

Each dog is a drawn profile: a silhouette of its own for the body, the head and
the ears, over a shared four-contact gait. The far pair of legs is darker and a
little behind. A dog that turns is drawn narrower and then faces the other way,
as a cut-out does; it has no front view.

Bolt is a stocky working dog with one big lens, Fetch is a puppy with a soft
ear, and Trek is a tall rescue dog with a pack.
Only the authored visuals and objectives are supplied here, not AI or physics.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ._civic_nonhuman_rig import INK, DARK, SIZE, GROUND, YAW, context, paint, phase, target
from ._side_view import SideScene, fill, ink, lens, limb, paper_turn, stroke


@dataclass(frozen=True)
class RobotDog:
    target: str
    name: str
    role: str
    objective: str
    style: str
    shell: str
    shadow: str
    light: str
    accent: str
    lamp: str
    half_length: float
    half_width: float
    half_height: float
    height: float
    stride: float
    upper_width: float
    lower_width: float
    mass: str
    booties: bool = False


ROBOTS = (
    RobotDog('robot_bolt', 'Bolt', 'Inspection quadruped',
             'Inspect assigned equipment and report detected faults.', 'inspection',
             '#f0c341', '#c08a2b', '#fff0a0', '#ef8a2c', '#9ff3f0',
             34, 14, 13, 43, 10, 18, 10.5, 'Medium'),
    RobotDog('robot_fetch', 'Fetch', 'Companion dog',
             'Accompany the assigned companion and respond to approved requests.', 'pet',
             '#f1eee0', '#b3bfba', '#ffffff', '#3fa79f', '#a4ffe0',
             23, 12, 12, 29, 6.5, 14.5, 9.0, 'Light'),
    RobotDog('robot_trek', 'Trek', 'Search and rescue walker',
             'Locate people needing assistance and relay their positions to responders.', 'rescue',
             '#e08a52', '#a65a3f', '#ffd7a0', '#f2e6c4', '#c5f4fd',
             37, 15, 14, 52, 11.5, 19, 11.5, 'Heavy'),
)

# Lateral, down, forward. A lateral-sequence walk with 75% stance gives three
# supports, not a running trot.
LEGS = (('right_hind', -1, -1, 0.), ('right_front', -1, 1, .25),
        ('left_hind', 1, -1, .5), ('left_front', 1, 1, .75))
# Where the far pair stands, so that a dog at rest shows four legs.
FAR = (7., -2.5)


def leg_pose(r, index, t, walking, bob=0., collapse=0., *, paw_strike=0., paw_windup=0.):
    name, side, front, offset = LEGS[index]
    w, l = r.half_width, r.half_length
    root = (side * w * .5, r.half_height * .25, front * l * .70)
    stride, lift, _ = sample_step(t + offset, 0., r.stride, r.stride * .68,
                                  stance=.75) if walking else (0., 0., 0.)
    goal = (side * w * .5,
            r.height - bob - collapse * r.height * .48 - lift,
            front * (l * .74 + 3 * collapse) + stride)
    if front > 0 and (paw_strike or paw_windup):
        goal = (goal[0], goal[1] - 17*paw_strike - 12*paw_windup, goal[2] + 24*paw_strike - 5*paw_windup)
    length = (r.height * .515, r.height * .515)
    # A hind knee bends forward and an elbow bends back.
    knee, tip = two_bone_ik_spatial(root, goal, *length, (side * .02, 0., -front), extension_margin=.4)
    return name, root, knee, tip, length


def far_side(r):
    """The colours of what is on the far side of the body."""
    return replace(r, shell=r.shadow, light=r.shadow, accent=DARK)


def body_art(c, r):
    if r.style == 'inspection':
        # Deep chest, tucked waist, square rump: a working dog in armour.
        ink(c, [(-38, -4), (-33, -14), (-16, -15), (4, -14), (22, -18), (36, -15), (41, -4), (37, 9),
                (24, 14), (8, 9), (-10, 4), (-27, 8), (-37, 5)], r.shell, (
            fill([(-40, 0), (-20, -2), (6, 1), (26, 5), (44, -2), (40, 18), (-40, 14)], r.shadow),
            stroke([(-32, -11), (-14, -12), (6, -11), (22, -15), (33, -12)], r.light, 2.2),
        ), INK, 2.)
        # Warning stripes over the ribs.
        for x in (-12, -4, 4):
            c.poly([(x, -9), (x + 4, -9), (x, 2), (x - 4, 2)], INK, None)
        c.spline_line([(-24, -14), (-22, -21), (-6, -21), (-4, -14)], INK, 4.6, steps=5)
        c.spline_line([(-24, -14), (-22, -21), (-6, -21), (-4, -14)], DARK, 2.4, steps=5)
    elif r.style == 'pet':
        ink(c, [(-26, -2), (-22, -11), (-8, -11), (8, -12), (22, -11), (27, -1), (23, 10), (10, 12),
                (-6, 7), (-18, 9), (-26, 6)], r.shell, (
            fill([(-28, 4), (-8, 2), (10, 7), (28, 3), (26, 16), (-28, 14)], r.shadow),
        ), INK, 1.8)
        # A little coat, buttoned at the chest.
        ink(c, [(-19, -12), (-6, -13), (9, -14), (15, -8), (13, 3), (2, 5), (-11, 1), (-20, -3)], r.accent, (
            fill([(-22, -2), (-6, 0), (14, 1), (12, 8), (-20, 6)], '#2d7f7c'),
            stroke([(-16, -9), (-4, -10), (9, -10)], '#8fd9cb', 1.6),
        ), INK, 1.4)
        c.disk((-3, -4), 2.6, '#ffd46a', INK, .9)
    else:
        ink(c, [(-42, -3), (-36, -15), (-16, -16), (6, -16), (26, -19), (40, -15), (44, -3), (39, 10),
                (24, 15), (4, 9), (-16, 6), (-32, 10), (-41, 6)], r.shell, (
            fill([(-44, 2), (-16, 0), (8, 3), (28, 7), (48, 0), (42, 19), (-44, 16)], r.shadow),
            stroke([(-34, -12), (22, -14), (37, -12)], r.light, 2.2),
        ), INK, 2.)
        # The pack, a bedroll on it and the strap that holds both.
        ink(c, [(-32, -14), (-31, -32), (-22, -36), (-4, -35), (4, -28), (4, -14)], '#7f9a78', (
            fill([(-34, -20), (6, -20), (6, -10), (-34, -10)], '#5d775d'),
            stroke([(-27, -31), (-12, -32), (0, -28)], '#bccda4', 1.8),
        ), INK, 1.8)
        c.poly([(-24, -26), (-8, -26), (-8, -18), (-24, -18)], '#94ad88', INK, 1.1)
        ink(c, [(-36, -36), (-32, -43), (0, -43), (4, -37), (0, -32), (-32, -32)], r.accent, (
            fill([(-38, -36), (6, -36), (4, -30), (-36, -30)], '#c9b88e'),
        ), INK, 1.5)
        for x in (-24, -8):
            c.line([(x, -43), (x, -32)], '#8c4a36', 2.4)
        c.spline_line([(-1, -15), (3, -4), (0, 8)], INK, 5., steps=5)
        c.spline_line([(-1, -15), (3, -4), (0, 8)], r.accent, 3., steps=5)


def head_art(c, r, blink, power, talking):
    lit = power > .18
    gape = 5. * talking
    if r.style == 'inspection':
        ink(c, [(2, 5), (22, 3 + gape*.7), (22, 7 + gape), (12, 10 + gape), (0, 10)], DARK, w=1.5)
        ink(c, [(-13, -4), (-10, -14), (0, -18), (10, -15), (15, -8), (25, -6), (28, 0), (25, 5), (10, 7),
                (-4, 9), (-12, 6)], r.shell, (
            fill([(-16, 3), (-2, 4), (10, 2), (30, 1), (28, 12), (-16, 14)], r.shadow),
            stroke([(-7, -13), (1, -15), (8, -12)], r.light, 2.2),
        ), INK, 2.)
        ink(c, [(22, -7), (28, -6), (30, -2), (26, 1), (22, -2)], DARK, w=1.3)
        lens(c, (3, -5), 7.6, r, blink=blink, lit=lit)
        # A brow plate gives him his keen look.
        ink(c, [(-7, -13), (3, -15.5), (13, -10), (11, -7.5), (2, -11), (-7, -10)], r.shadow, w=1.3)
    elif r.style == 'pet':
        ink(c, [(4, 6), (17, 5 + gape*.7), (16, 9 + gape), (6, 11 + gape*.6)], '#d5707a' if talking > .2 else r.shadow, w=1.3)
        ink(c, [(-13, -3), (-11, -13), (-1, -18), (9, -14), (12, -6), (20, -3), (22, 3), (17, 8), (4, 10),
                (-8, 10), (-13, 5)], r.shell, (
            fill([(-16, 5), (0, 6), (24, 4), (20, 14), (-14, 14)], r.shadow),
        ), INK, 1.8)
        ink(c, [(16, -5), (22, -5), (24, -1), (20, 2), (16, -1)], DARK, w=1.2)
        c.disk((20, -3.6), .9, '#ffffff', None)
        lens(c, (3, -4), 6.4, r, blink=blink, lit=lit)
        c.oval((9, 4), 2.8, 1.6, '#f4a9a0', None)
    else:
        ink(c, [(4, 6), (24, 5 + gape*.7), (23, 9 + gape), (8, 12 + gape*.7)], DARK, w=1.5)
        ink(c, [(-13, -4), (-11, -14), (0, -18), (10, -14), (14, -8), (27, -7), (30, 0), (28, 9), (17, 11),
                (6, 9), (-6, 10), (-13, 5)], r.shell, (
            # Pale jowls and a pale blaze, as a rescue dog has.
            fill([(12, -9), (32, -9), (32, 14), (13, 14), (10, 2)], r.accent),
            fill([(-16, 4), (0, 5), (10, 4), (9, 14), (-16, 14)], r.shadow),
            fill([(13, 6), (32, 4), (32, 14), (13, 14)], '#cdbb95'),
            stroke([(-6, -14), (2, -15), (8, -12)], r.light, 2.2),
        ), INK, 2.)
        ink(c, [(24, -8), (30, -7), (32, -3), (28, 0), (24, -3)], DARK, w=1.3)
        lens(c, (3, -5), 6.6, r, blink=blink, lit=lit)
        ink(c, [(-5, -13), (4, -14.5), (11, -9), (9, -7.5), (2, -11), (-5, -10)], r.shadow, w=1.2)


def ear_art(c, r):
    if r.style == 'inspection':
        # Upright, stiff and pointed.
        ink(c, [(-6, 3), (-8, -8), (-5, -19), (2, -10), (6, 2)], r.shell, (
            fill([(-3, 2), (-5, -7), (-4, -13), (1, -7), (2, 2)], DARK),
        ), INK, 1.6)
    elif r.style == 'pet':
        # Soft: it stands, and its tip folds over.
        ink(c, [(-5, 3), (-7, -5), (-4, -12), (2, -13), (8, -8), (9, -1), (6, 1), (3, -5), (3, 3)], r.accent, (
            fill([(2, -14), (11, -9), (10, 2), (5, 2), (3, -6)], '#2d7f7c'),
        ), INK, 1.5)
    else:
        # Long and hanging.
        ink(c, [(-3, -4), (5, -3), (7, 6), (4, 17), (-4, 18), (-8, 8)], r.shadow, (
            stroke([(-3, 1), (-4, 10)], r.shell, 2.),
        ), INK, 1.6)


def paw_art(c, r):
    shell, sole = ('#c93651', '#ffcb67') if r.booties else (r.shell, DARK)
    k = {'pet': .82, 'inspection': 1., 'rescue': 1.12}[r.style]
    def at(points):
        return [(x*k, y*k) for x, y in points]
    ink(c, at([(-6, 1), (-5, -6), (1, -7), (8, -4), (12, 1), (11, 4), (-5, 4)]), shell, (
        fill(at([(-8, 1), (14, 1), (14, 6), (-8, 6)]), sole),
    ), INK, 1.5)
    for x in (5, 8.5):
        c.line(at([(x, -2.5), (x + .6, .6)]), INK, 1.)


def upper_art(c, r, length, width, hind):
    """The thigh or the shoulder: one plate, broad where it meets the body."""
    w = width * (.5 if hind else .42)
    c.line([(0, 0), (0, length)], INK, width*.46)
    ink(c, [(-w, 0), (-w*.75, -w*.8), (w*.2, -w), (w*.95, -w*.45), (w, length*.22), (w*.55, length*.62),
            (w*.28, length*.95), (-w*.30, length*.95), (-w*.62, length*.55)], r.shell, (
        fill([(-w*1.2, length*.1), (-w*.2, length*.35), (-w*.05, length), (-w*1.2, length)], r.shadow),
        stroke([(w*.05, -w*.68), (w*.62, -w*.25), (w*.62, length*.2)], r.light, 1.6),
    ), INK, 1.7)
    c.disk((0, 0), w*.40, DARK, INK, 1.)
    c.disk((0, 0), w*.21, r.accent, None)


def lower_art(c, r, length, width):
    w = width * .5
    c.line([(0, 0), (0, length)], INK, width*.62)
    c.line([(0, 0), (0, length)], DARK, width*.36)
    ink(c, [(-w*.85, length*.02), (w*.85, length*.02), (w*.74, length*.50), (w*.5, length*.78),
            (-w*.5, length*.78), (-w*.7, length*.45)], r.shell, (
        fill([(-w*1.2, 0), (-w*.15, length*.1), (-w*.1, length), (-w*1.2, length)], r.shadow),
    ), INK, 1.5)
    c.disk((0, 0), w*.80, DARK, INK, 1.1)
    c.disk((0, 0), w*.36, r.accent, None)


def view_frame(r, row='idle', i=0, n=12, yaw=45.):
    t = phase(row, i, n); a = math.tau*t
    strike = strike_pose(row, t)
    pet = math.sin(math.pi*t)**2 if row == 'petted' else 0.
    walk = row == 'walk'; work = math.sin(math.pi*t)**2 if row == 'interact' else 0.
    hurt = math.sin(math.pi*t) if row == 'hit' else 0.
    dead = t*t*(3-2*t) if row == 'death' else 0.
    bob = -1.1*math.cos(4*a) if walk else .6*math.sin(a) if row == 'idle' else 0.
    # The cut-out turn: narrow at the middle, with the head a little wider.
    facing, width = paper_turn(yaw, YAW)
    turn = facing*max(.24, width); head_turn = facing*max(.55, width)
    c = SideScene(context(r), subpixel=True)
    cy = GROUND-r.height-5+bob+dead*r.height*.48
    l, h = r.half_length, r.half_height
    middle = SIZE[0]/2 - facing*4*width

    def P(x, y):
        return (middle+turn*x, cy+y)

    def part(name, at, key, art, *, angle=0., wide=None):
        c.turn = turn if wide is None else wide
        paint(c, name, at, (key, round(c.turn, 3)), art, angle=angle*facing)

    paw_out = r.style == 'rescue'
    near_side = -1 if facing > 0 else 1

    def draw_leg(index):
        name, side, front, _ = LEGS[index]
        near = side == near_side
        # Only the near paw strikes.
        name, root, knee, tip, lengths = leg_pose(
            r, index, t, walk, bob, dead,
            paw_strike=strike.extension if paw_out and near else 0.,
            paw_windup=strike.windup if paw_out and near else 0.)
        look = r if near else far_side(r)
        ox, oy = (0., 0.) if near else FAR
        p, q, s = (P(z+ox, y+oy) for _, y, z in (root, knee, tip))
        c.turn = facing
        side_key = (near, facing)
        limb(c, name+'_lower', q, s, lengths[1], ('lower', side_key),
             lambda c: lower_art(c, look, lengths[1], r.lower_width))
        limb(c, name+'_upper', p, q, lengths[0], ('upper', front, side_key),
             lambda c: upper_art(c, look, lengths[0], r.upper_width, front < 0))
        part(name+'_paw', s, ('paw', near), lambda c: paw_art(c, look))

    far = [j for j, leg in enumerate(LEGS) if leg[1] != near_side]
    near = [j for j, leg in enumerate(LEGS) if leg[1] == near_side]
    for j in far:
        draw_leg(j)

    # The tail: a stub with a lamp, a wagging plume or a flag of a tail.
    wag = math.sin(a*(4 if row == 'petted' else 2))
    lean = {'inspection': -34, 'pet': -30, 'rescue': -52}[r.style]
    lean += (10+16*pet+8*work)*wag*(1. if r.style == 'pet' else .5) - 60*dead - 14*strike.windup

    def tail_art(c):
        if r.style == 'inspection':
            c.line([(0, 0), (0, -17)], INK, 5.)
            c.line([(0, 0), (0, -17)], DARK, 2.6)
            c.disk((0, -19), 4., r.accent if dead < .82 else r.shadow, INK, 1.3)
        else:
            big = 1.25 if r.style == 'rescue' else 1.
            ink(c, [(x*big, y*big) for x, y in
                    [(-3.5, 1), (-6, -9), (-2, -20), (5, -25), (4, -16), (5, -7), (3.5, 1)]], r.shell, (
                fill([(-8*big, 2), (-2*big, -8*big), (-1*big, -20*big), (-8*big, -20*big)], r.shadow),
            ), INK, 1.6)
    part('tail', P(-l*1.02, -h*.45), 'tail'+str(dead < .82), tail_art, angle=lean)
    # Inspection: a guarded nose shove. Companion: a muzzle thrust. Rescue: a
    # planted three-foot brace while the near front paw pushes a threat away.
    forward, up = {'inspection': (l+8, -h-13), 'pet': (l+3, -h-16), 'rescue': (l+7, -h-18)}[r.style]
    reach = {'inspection': 11, 'pet': 14, 'rescue': 3}[r.style]
    head = (forward + reach*strike.extension - 6*strike.windup + 2*work - 5*hurt,
            up + 8*work + 5*pet + 14*dead + 3*strike.windup + 5*strike.extension
            + (.8*math.sin(a+.8) if row in ('idle', 'talk') else 1.2*math.sin(4*a) if walk else 0.))
    nod = 10*work + 5*pet + 18*dead - 12*hurt + 8*strike.extension - 7*strike.windup
    nod += 3*math.sin(2*a) if row == 'talk' else 0.
    root = P(l*.70, -h*.10); s = P(head[0]-5, head[1]+3)
    span = 27.

    def neck_art(c):
        w = {'inspection': 9.5, 'pet': 7.5, 'rescue': 10.5}[r.style]
        ink(c, [(-w*1.5, -3), (w*1.35, -3), (w*.85, span), (-w*.85, span)], DARK, (
            stroke([(-w, span*.42), (w, span*.42)], r.shadow, 1.6),
            stroke([(-w, span*.54), (w, span*.54)], r.shadow, 1.6),
        ), INK, 1.7)
        # The collar.
        band = '#d6455a' if r.style != 'rescue' else '#5d775d'
        ink(c, [(-w*1.05, span*.64), (w*1.05, span*.64), (w*.98, span*.84), (-w*.98, span*.84)], band, w=1.2)
    c.turn = facing
    limb(c, 'neck', root, s, span, ('neck', facing), neck_art)

    part('body', P(0, 0), 'body', lambda c: body_art(c, r))
    for j in near:
        draw_leg(j)

    def ear(name, dx, look):
        flick = 4*math.sin(a) if row == 'talk' else 2*math.sin(a) if row == 'idle' else 3*math.sin(4*a) if walk else 0.
        hang = -1 if r.style == 'rescue' else 1
        spot = {'inspection': (-6, -13), 'pet': (-6, -13), 'rescue': (-7, -10)}[r.style]
        # The ear is on the head: it goes where the head nods.
        q = math.radians(nod)
        x, y = spot[0]+dx, spot[1]
        x, y = x*math.cos(q)-y*math.sin(q), x*math.sin(q)+y*math.cos(q)
        at = (P(head[0], head[1])[0]+head_turn*x, cy+head[1]+y)
        part(name, at, name, lambda c: ear_art(c, look),
             angle=nod+hang*(flick-26*pet-22*strike.extension-30*dead-18*hurt)+12*strike.windup, wide=head_turn)
    ear('far_ear', 7, far_side(r))
    blink = row == 'idle' and i in (5, 6) or hurt > .65 or pet > .28
    talking = abs(math.sin(2*a)) if row == 'talk' else .8*strike.extension
    part('head', P(*head), ('head', blink, dead < .82, round(talking, 3)),
         lambda c: head_art(c, r, blink, 1-dead, talking), angle=nod, wide=head_turn)
    ear('near_ear', 0, r)
    return c.finish(ground_lock=True)


PARENTS = {'tail': 'body', 'neck': 'body', 'head': 'neck', 'near_ear': 'head', 'far_ear': 'head'}
for name, *_ in LEGS:
    PARENTS.update({name+'_upper': 'body', name+'_lower': name+'_upper', name+'_paw': name+'_lower'})


TARGETS = {r.target: target(r, view_frame, PARENTS, family='robot_dog',
                            body={'body_plan': 'Quadruped', 'body_kind': 'Standard',
                                  'mass_class': r.mass, 'locomotion_hint': 'Walk'},
                            extra_rows=(('petted', 20, 100),)) for base in ROBOTS
           for r in (base, replace(base, target=base.target+"_booties", booties=True))}
