"""Civic robot dogs, drawn from the side.

Each dog is a drawn profile: a silhouette of its own for the body, the head and
the ears, over a shared four-contact gait. The far pair of legs is darker and a
little behind. Each joint follows its own side through the front view.

Bolt and Trek are walking machines: a flat slab of a body, hip motors, four
knees that all bend back, thin shins and ball feet, and a camera for a head.
Bolt carries his camera low in front; Trek has it on a long neck, and a pack.
Fetch is a puppy, with a dog's head, ears and paws.
Only the authored visuals and objectives are supplied here, not AI or physics.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ._robot_defense import strike_pose
from ...authoring.rig import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ._civic_nonhuman_rig import INK, DARK, SIZE, GROUND, YAW, context, paint, phase, target
from ._side_view import SideScene, fill, ink, lens, limb, stroke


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
             38, 14, 10, 46, 18, 15, 6.0, 'Medium'),
    RobotDog('robot_fetch', 'Fetch', 'Companion dog',
             'Accompany the assigned companion and respond to approved requests.', 'pet',
             '#f1eee0', '#b3bfba', '#ffffff', '#3fa79f', '#a4ffe0',
             23, 12, 12, 29, 12, 14.5, 9.0, 'Light'),
    RobotDog('robot_trek', 'Trek', 'Search and rescue walker',
             'Locate people needing assistance and relay their positions to responders.', 'rescue',
             '#e08a52', '#a65a3f', '#ffd7a0', '#f2e6c4', '#c5f4fd',
             38, 15, 11, 58, 20, 16, 6.6, 'Heavy'),
)

# Lateral, down, forward. A lateral-sequence walk with 75% stance gives three
# supports, not a running trot.
LEGS = (('right_hind', -1, -1, 0.), ('right_front', -1, 1, .25),
        ('left_hind', 1, -1, .5), ('left_front', 1, 1, .75))
# Where the far pair stands, so that a dog at rest shows four legs.
FAR = (7., -2.5)
STANCE = .75
TROT_STANCE = .25


def trot_distance(r):
    return 3.2 * r.height


def leg_pose(r, index, t, walking, bob=0., collapse=0., *, trot=False, paw_strike=0., paw_windup=0.):
    name, side, front, offset = LEGS[index]
    w, l = r.half_width, r.half_length
    dog = r.style == 'pet'
    root = (side * w * .5, r.half_height * .25, front * l * .70)
    if trot:
        # Diagonal pairs share a contact. Both pairs lift before the next step.
        offset = 0. if side == front else .5
        reach = trot_distance(r) * TROT_STANCE * .5
        stride, lift, _ = sample_step(t + offset, 0., reach, 1., stance=TROT_STANCE)
        lift = r.height * .36 * math.sqrt(max(0., lift))
    else:
        stride, lift, _ = sample_step(t + offset, 0., r.stride, r.stride * .68,
                                      stance=STANCE) if walking else (0., 0., 0.)
    goal = (side * w * .5,
            r.height - bob - collapse * r.height * .48 - lift,
            front * (l * (.74 if dog else .70) + 3 * collapse) + stride - (0 if dog else 1.5))
    if front > 0 and (paw_strike or paw_windup):
        goal = (goal[0], goal[1] - 17*paw_strike - 12*paw_windup, goal[2] + 24*paw_strike - 5*paw_windup)
    # A dog's hind knee bends forward and its elbow bends back. On a walking
    # machine every knee bends back.
    length = (r.height * .53,) * 2 if dog else (r.height * .55,) * 2
    knee, tip = two_bone_ik_spatial(root, goal, *length, (side * .02, 0., -front if dog else -1.),
                                    extension_margin=.4)
    return name, root, knee, tip, length


def far_side(r):
    """The colours of what is on the far side of the body."""
    return replace(r, shell=r.shadow, light=r.shadow, accent=DARK)


def slab(c, r, l):
    """The body of a walking machine: a long flat box, dark along its side and
    at both ends, under a painted cover."""
    ink(c, [(-l, -5), (-l+4, -9), (0, -9.5), (l-4, -9), (l, -5), (l+1, 3), (l-3, 8), (0, 9), (-l+3, 8), (-l-1, 3)], DARK, (
        stroke([(-l+8, 5), (l-8, 5)], '#5d6c75', 1.4),
    ), INK, 2.)
    ink(c, [(-l+3, -5), (-l+6, -10.5), (0, -11), (l-9, -10.5), (l-4, -5), (l-7, 1), (0, 1.8), (-l+6, 1)], r.shell, (
        fill([(-l, -2.2), (l, -2.2), (l, 5), (-l, 5)], r.shadow),
        stroke([(-l+9, -8.2), (0, -8.7), (l-12, -8.2)], r.light, 1.9),
    ), INK, 1.7)


def body_art(c, r):
    if r.style == 'inspection':
        slab(c, r, 40)
        # Warning stripes between the hips, and a carry rail.
        for x in (-7, 0, 7):
            c.poly([(x, -7.5), (x + 3.4, -7.5), (x + .4, -1.5), (x - 3, -1.5)], INK, None)
        for w, col in ((4.8, INK), (2.4, DARK)):
            c.spline_line([(-15, -10), (-13, -16.5), (9, -16.5), (11, -10)], col, w, steps=5)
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
        slab(c, r, 41)
        # The pack, a bedroll on it and the straps that hold both.
        ink(c, [(-35, -10), (-35, -25), (-29, -29), (-6, -29), (0, -23), (0, -10)], '#7f9a78', (
            fill([(-38, -16), (4, -16), (4, -6), (-38, -6)], '#5d775d'),
            stroke([(-30, -25.5), (-16, -26), (-5, -24)], '#bccda4', 1.8),
        ), INK, 1.8)
        c.poly([(-26, -21), (-11, -21), (-11, -14), (-26, -14)], '#94ad88', INK, 1.1)
        ink(c, [(-38, -30), (-34, -37), (-3, -37), (1, -31), (-3, -26), (-34, -26)], r.accent, (
            fill([(-40, -30.5), (4, -30.5), (2, -24), (-38, -24)], '#c9b88e'),
        ), INK, 1.5)
        for x in (-27, -10):
            c.line([(x, -37), (x, -26)], '#8c4a36', 2.4)


def camera_art(c, r, blink, lit, talking):
    """A camera for a head: a dark pod with a painted hood, a big lens on its
    side, a second one in front and a row of lights that moves as it talks."""
    k = 1.12 if r.style == 'rescue' else 1.
    def at(points):
        return [(x*k, y*k) for x, y in points]
    # The front lens and its barrel.
    c.poly(at([(10, -6), (17, -5.5), (17, 5), (10, 6)]), DARK, INK, 1.5)
    c.oval((17*k, -.2), 2.8*k, 5.2*k, '#17242c', INK, 1.3)
    c.oval((17.5*k, -.6), 1.5*k, 3.1*k, r.lamp if lit else DARK, None)
    ink(c, at([(-13, -5), (-9, -9), (7, -9.5), (12, -6), (12.5, 5), (8, 9), (-8, 9), (-13, 5)]), DARK, w=1.8)
    # The hood, with a peak over the front lens.
    ink(c, at([(-14, -3), (-12, -10), (-2, -12.5), (9, -12), (19, -8.5), (17, -6), (10, -6.5), (2, -5), (-8, -1)]), r.shell, (
        fill(at([(-16, -4.5), (-4, -6), (8, -8), (22, -7), (14, 2), (-16, 3)]), r.shadow),
        stroke(at([(-9, -9), (0, -10.6), (8, -10.2)]), r.light, 1.9),
    ), INK, 1.7)
    lens(c, (0, .2), 6.6*k, r, blink=blink, lit=lit, lid=DARK, lash=r.lamp)
    for n in range(3):
        on = lit and talking*3.2 > n
        c.disk((9.2*k, (5.2-n*3.2)*k), 1.25, r.lamp if on or (lit and n == 0) else '#26343c', None)


def head_art(c, r, blink, power, talking):
    lit = power > .18
    gape = 5. * talking
    if r.style != 'pet':
        camera_art(c, r, blink, lit, talking)
    else:
        ink(c, [(4, 6), (17, 5 + gape*.7), (16, 9 + gape), (6, 11 + gape*.6)], '#d5707a' if talking > .2 else r.shadow, w=1.3)
        ink(c, [(-13, -3), (-11, -13), (-1, -18), (9, -14), (12, -6), (20, -3), (22, 3), (17, 8), (4, 10),
                (-8, 10), (-13, 5)], r.shell, (
            fill([(-16, 5), (0, 6), (24, 4), (20, 14), (-14, 14)], r.shadow),
        ), INK, 1.8)
        ink(c, [(16, -5), (22, -5), (24, -1), (20, 2), (16, -1)], DARK, w=1.2)
        c.disk((20, -3.6), .9, '#ffffff', None)
        lens(c, (3, -4), 6.4, r, blink=blink, lit=lit)
        c.oval((9, 4), 2.8, 1.6, '#f4a9a0', None)


def ear_art(c, r):
    # Soft: it stands, and its tip folds over.
    ink(c, [(-5, 3), (-7, -5), (-4, -12), (2, -13), (8, -8), (9, -1), (6, 1), (3, -5), (3, 3)], r.accent, (
        fill([(2, -14), (11, -9), (10, 2), (5, 2), (3, -6)], '#2d7f7c'),
    ), INK, 1.5)


def paw_art(c, r):
    if r.style != 'pet' and not r.booties:
        # A ball of rubber.
        ink(c, [(-4.6, -1), (-2.5, -5), (2.5, -5), (4.6, -1), (4, 3.4), (-4, 3.4)], '#2f3a42', (
            stroke([(-2, -2.6), (1.5, -2.8)], '#6b7a83', 1.3),), INK, 1.5)
        return
    shell, sole = ('#c93651', '#ffcb67') if r.booties else (r.shell, DARK)
    k = {'pet': .82, 'inspection': .8, 'rescue': .88}[r.style]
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


def motor_leg_art(c, r, length, width):
    """The thigh of a walking machine: a hip motor and a painted strut."""
    w = width*.5
    ink(c, [(-w*.75, -w*.4), (w*.75, -w*.4), (w*.72, length*.45), (w*.42, length), (-w*.42, length), (-w*.72, length*.45)],
        r.shell, (
            fill([(-w*1.4, 0), (-w*.12, 0), (-w*.05, length*1.1), (-w*1.4, length*1.1)], r.shadow),
            stroke([(w*.34, length*.34), (w*.18, length*.78)], r.light, 1.5),
        ), INK, 1.7)
    c.disk((0, 0), w*1.12, DARK, INK, 1.7)
    c.disk((0, 0), w*.66, '#5d6c75', INK, 1.)
    c.disk((0, 0), w*.30, r.accent, None)


def shin_art(c, r, length, width):
    """A thin dark tube from the knee to the ball foot."""
    w = width*.5
    ink(c, [(-w*1.05, -1), (w*1.05, -1), (w*.8, length*.4), (w*.62, length), (-w*.62, length), (-w*.8, length*.4)], DARK, (
        stroke([(w*.12, length*.2), (w*.06, length*.8)], '#6b7a83', 1.3),
    ), INK, 1.5)
    c.disk((0, 0), w*1.45, DARK, INK, 1.4)
    c.disk((0, 0), w*.62, r.accent, None)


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


def project_joint(point, turn, front):
    """The lateral axis comes into view as the long axis turns away."""
    lateral, y, z = point
    far = (1 + math.copysign(1., lateral)*turn) * .5
    depth = 1 - turn*turn
    x = turn * (z + far*FAR[0]) + lateral * depth * (2 if front else 1.4)
    return x, y + far*FAR[1]*turn*turn - (0 if front else 4*depth)


def rescue_pack(c, r):
    ink(c, [(-15, -10), (-15, -25), (-11, -29), (11, -29), (15, -25), (15, -10)], '#7f9a78', (
        fill([(-16,-17), (16,-17), (16,-9), (-16,-9)], '#5d775d'),
    ), INK, 1.8)
    ink(c, [(-18,-31), (-14,-37), (14,-37), (18,-31), (14,-26), (-14,-26)], r.accent, (
        fill([(-18,-31), (18,-31), (15,-26), (-15,-26)], '#c9b88e'),
    ), INK, 1.5)
    for x in (-10,10):
        c.line([(x,-37), (x,-26)], '#8c4a36', 2.4)


def chest(c, r):
    w, h = r.half_width + 3, r.half_height
    ink(c, [(-w,-h*.6), (-w*.6,-h), (w*.6,-h), (w,-h*.6), (w,h*.5),
            (w*.65,h), (-w*.65,h), (-w,h*.5)], r.shell, (
        fill([(-w,0), (w,0), (w*.65,h), (-w*.65,h)], r.shadow),
        stroke([(-w*.7,-h*.5), (w*.7,-h*.5)], r.light, 2),
    ), INK, 2)
    for x in (-6, 0, 6):
        c.line([(x-1, 3), (x+1, 6)], DARK, 2)


def face(c, r):
    if r.style == 'pet':
        c.oval((0, 0), 16, 14, r.shell, INK, 2)
        c.oval((0, 1), 13.5, 9, DARK, INK, 1)
        for x in (-7, 7):
            c.oval((x, -1), 2, 3.6, r.lamp, None)
        c.oval((0, 8), 8, 5, r.light, INK, 1.5)
        c.oval((0, 6), 4, 2.5, DARK, None)
    else:
        ink(c, [(-16,-6),(-11,-11),(11,-11),(16,-6),(16,7),(10,10),(-10,10),(-16,7)],
            r.shell, (fill([(-16,-4),(16,-4),(16,6),(-16,6)], DARK),), INK, 2)
        lens(c, (0,0), 7.5, r, blink=False)
        for x in (-11,11):
            c.disk((x,0), 1.6, r.lamp, None)


def view_frame(r, row='idle', i=0, n=12, yaw=45.):
    t = phase(row, i, n); a = math.tau*t
    strike = strike_pose(row, t)
    pet = math.sin(math.pi*t)**2 if row == 'petted' else 0.
    trot = row == 'run'
    walk = row == 'walk'; work = math.sin(math.pi*t)**2 if row == 'interact' else 0.
    hurt = math.sin(math.pi*t) if row == 'hit' else 0.
    dead = t*t*(3-2*t) if row == 'death' else 0.
    bob = -1.1*math.cos(4*a) if walk else .6*math.sin(a) if row == 'idle' else 0.
    if trot:
        bob = r.height * (.035 + .055 * math.cos(2*a - math.tau*TROT_STANCE))
    turn = yaw / YAW
    facing, width = math.copysign(1., turn), abs(turn)
    onward = width <= .17
    head_turn = facing * max(.65, width)
    thickness = facing * (.72 + .28*width)
    c = SideScene(context(r), subpixel=True)
    cy = GROUND-r.height-5+bob+dead*r.height*.48
    l, h = r.half_length, r.half_height
    middle = SIZE[0]/2 - facing*4*width

    def P(x, y):
        return (middle+turn*x, cy+y)

    def part(name, at, key, art, *, angle=0., wide=None):
        c.turn = thickness if wide is None else wide
        paint(c, name, at, (key, round(c.turn, 3)), art, angle=angle*facing)

    paw_out = r.style == 'rescue'
    dog = r.style == 'pet'
    near_side = -1 if facing > 0 else 1

    def draw_leg(index):
        name, side, front, _ = LEGS[index]
        near = front > 0 if onward else side == near_side
        # Only the near paw strikes.
        name, root, knee, tip, lengths = leg_pose(
            r, index, t, walk, bob, dead, trot=trot,
            paw_strike=strike.extension if paw_out and near else 0.,
            paw_windup=strike.windup if paw_out and near else 0.)
        look = r if near else far_side(r)
        def project(point):
            dx, dy = project_joint(point, turn, front > 0)
            return middle + dx, cy + dy
        p, q, s = map(project, (root, knee, tip))
        c.turn = thickness
        side_key = (near, round(thickness, 3))
        limb(c, name+'_lower', q, s, lengths[1], ('lower', side_key),
             lambda c: (lower_art if dog else shin_art)(c, look, lengths[1], r.lower_width))
        limb(c, name+'_upper', p, q, lengths[0], ('upper', front, side_key),
             lambda c: upper_art(c, look, lengths[0], r.upper_width, front < 0) if dog
             else motor_leg_art(c, look, lengths[0], r.upper_width))
        part(name+'_paw', s, ('paw', near), lambda c: paw_art(c, look))

    far = [j for j, leg in enumerate(LEGS) if (leg[2] < 0 if onward else leg[1] != near_side)]
    near = [j for j, leg in enumerate(LEGS) if j not in far]
    for j in far:
        draw_leg(j)

    if dog:
        wag = math.sin(a*(4 if row == 'petted' else 2))
        lean = -30 + (10+16*pet+8*work)*wag - 60*dead - 14*strike.windup

        def tail_art(c):
            ink(c, [(-3.5, 1), (-6, -9), (-2, -20), (5, -25), (4, -16), (5, -7), (3.5, 1)], r.shell, (
                fill([(-8, 2), (-2, -8), (-1, -20), (-8, -20)], r.shadow),
            ), INK, 1.6)
        part('tail', P(-l*1.02, -h*.45), 'tail', tail_art, angle=lean*width)
    # Inspection: a guarded nose shove. Companion: a muzzle thrust. Rescue: a
    # planted three-foot brace while the near front paw pushes a threat away.
    forward, up = {'inspection': (l+13, -6), 'pet': (l+3, -h-16), 'rescue': (l+7, -h-25)}[r.style]
    reach = {'inspection': 11, 'pet': 14, 'rescue': 3}[r.style]
    head = (forward + reach*strike.extension - 6*strike.windup + 2*work - 5*hurt,
            up + 8*work + 5*pet + 14*dead + 3*strike.windup + 5*strike.extension
            + (.8*math.sin(a+.8) if row in ('idle', 'talk') else 1.2*math.sin(4*a) if walk else 0.))
    nod = 10*work + 5*pet + 18*dead - 12*hurt + 8*strike.extension - 7*strike.windup
    nod += 3*math.sin(2*a) if row == 'talk' else 0.
    socket, back = {'inspection': ((l*.78, -2), -7), 'pet': ((l*.70, -h*.10), -5), 'rescue': ((l*.66, -h*.6), -5)}[r.style]
    root = P(*socket); s = P(head[0]+back, head[1]+(3 if dog else 1))
    span = {'inspection': 15., 'pet': 27., 'rescue': 30.}[r.style]

    def neck_art(c):
        if not dog:
            # An arm for the camera, with a motor at its root.
            w = 4.6 if r.style == 'rescue' else 5.4
            ink(c, [(-w, 0), (w, 0), (w*.8, span), (-w*.8, span)], DARK, (
                stroke([(w*.25, span*.2), (w*.2, span*.85)], '#6b7a83', 1.5),
            ), INK, 1.6)
            if r.style == 'rescue':
                ink(c, [(-w*1.25, span*.34), (w*1.25, span*.34), (w*1.1, span*.72), (-w*1.1, span*.72)], r.shell, (
                    fill([(-w*2, span*.3), (-w*.1, span*.3), (-w*.1, span*.8), (-w*2, span*.8)], r.shadow),
                ), INK, 1.4)
            c.disk((0, 0), w*1.45, DARK, INK, 1.6)
            c.disk((0, 0), w*.6, r.accent, None)
            return
        w = 7.5
        ink(c, [(-w*1.5, -3), (w*1.35, -3), (w*.85, span), (-w*.85, span)], DARK, (
            stroke([(-w, span*.42), (w, span*.42)], r.shadow, 1.6),
            stroke([(-w, span*.54), (w, span*.54)], r.shadow, 1.6),
        ), INK, 1.7)
        # The collar.
        ink(c, [(-w*1.05, span*.64), (w*1.05, span*.64), (w*.98, span*.84), (-w*.98, span*.84)], '#d6455a', w=1.2)
    if onward and r.style == 'rescue':
        part('pack', P(-18, 0), 'pack', lambda c: rescue_pack(c, r), wide=1.)
    c.turn = thickness
    limb(c, 'neck', root, s, span, ('neck', round(thickness, 3)), neck_art)

    if onward:
        part('body', P(0, 0), 'chest', lambda c: chest(c, r), wide=1.)
    else:
        part('body', P(0, 0), 'body', lambda c: body_art(c, r), wide=facing*max(.5, width))
    for j in near:
        draw_leg(j)

    def ear(name, dx, look):
        flick = 4*math.sin(a) if row == 'talk' else 2*math.sin(a) if row == 'idle' else 3*math.sin(4*a) if walk else 0.
        spot = (-6, -13)
        # The ear is on the head: it goes where the head nods.
        q = math.radians(nod)
        x, y = spot[0]+dx, spot[1]
        x, y = x*math.cos(q)-y*math.sin(q), x*math.sin(q)+y*math.cos(q)
        at = (P(head[0], head[1])[0]+head_turn*x, cy+head[1]+y)
        part(name, at, name, lambda c: ear_art(c, look),
             angle=nod+flick-26*pet-22*strike.extension-30*dead-18*hurt+12*strike.windup, wide=head_turn)
    if onward:
        if dog:
            for side, name in ((-1, 'far_ear'), (1, 'near_ear')):
                part(name, (P(*head)[0]+side*12, cy+head[1]-10), name, lambda c: ear_art(c, r), wide=-side)
        part('head', P(*head), 'face', lambda c: face(c, r), wide=1.)
        return c.finish(ground_lock=True)
    if dog:
        ear('far_ear', 7, far_side(r))
    blink = row == 'idle' and i in (5, 6) or hurt > .65 or pet > .28
    talking = abs(math.sin(2*a)) if row == 'talk' else .8*strike.extension
    part('head', P(*head), ('head', blink, dead < .82, round(talking, 3)),
         lambda c: head_art(c, r, blink, 1-dead, talking), angle=nod, wide=head_turn)
    if dog:
        ear('near_ear', 0, r)
    # Both pairs of paws leave the ground during the trot.
    return c.finish(ground_lock=not trot)


PARENTS = {'neck': 'body', 'head': 'neck'}
for name, *_ in LEGS:
    PARENTS.update({name+'_upper': 'body', name+'_lower': name+'_upper', name+'_paw': name+'_lower'})

# What only the puppy has.
DOG_PARENTS = {**PARENTS, 'tail': 'body', 'near_ear': 'head', 'far_ear': 'head'}


TARGETS = {r.target: target(r, view_frame, DOG_PARENTS if r.style == 'pet' else PARENTS, family='robot_dog',
                            body={'body_plan': 'Quadruped', 'body_kind': 'Standard',
                                  'mass_class': r.mass, 'locomotion_hint': 'Walk'},
                            gait_cycle_px={row+suffix: distance for suffix in ('', '~mirrored')
                                           for row, distance in [('walk', 2*r.stride/STANCE), ('run', trot_distance(r))]},
                            extra_rows=(('petted', 20, 100), ('run', 20, 30))) for base in ROBOTS
           for r in (base, replace(base, target=base.target+"_booties", booties=True))}
