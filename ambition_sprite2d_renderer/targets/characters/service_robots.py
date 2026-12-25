"""Civilian service robots, drawn from the side.

Tally is a shop till that walks, Dispatch a courier with a crate on the back,
Patch a rolling tool chest and Sweep a street sweeper. Each has a silhouette
of its own. A turn is a cut-out turn (`_side_view`).

These are manufactured machines, not variants of Scout. A role's objective
is authoring intent; this module publishes art, not an AI policy.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from types import SimpleNamespace

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._robot_defense import ATTACK_ROW, defense_preset, melee_binding, strike_pose
from ._side_view import SideScene, fill, ink, limb, paper_turn, stroke

INK = '#222b3a'
DARK = '#303946'
STEEL = '#728396'
LIGHT = '#b4c5d3'
GLASS = '#172c3c'
FRAME_SIZE = (128, 144)
GROUND = 136.
YAW = 48.
TURN_YAWS = (48., 36., 24., 12., 0., -12., -24., -36., -48.)
ROWS_BASE = [('idle', 6, 150), ('walk', 10, 95), ('talk', 6, 120),
             ('interact', 8, 115), ATTACK_ROW, ('hit', 4, 85), ('death', 6, 140),
             ('turnaround', len(TURN_YAWS), 50)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in ROWS_BASE}
ROWS = ROWS_BASE + [(row+'~mirrored', n, ms) for row, n, ms in ROWS_BASE]
LOOPS = {'idle', 'walk', 'talk'}
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in LOOPS]


@dataclass(frozen=True)
class Robot:
    target: str
    name: str
    role: str
    objective: str
    paint: str
    shade: str
    highlight: str
    lamp: str
    body: tuple[float, float, float]
    head: tuple[float, float, float]
    base: str
    feature: str

    @property
    def context(self):
        return SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


ROBOTS = (
    Robot('robot_tally', 'Tally', 'Shopkeeper', 'Complete accurate, authorized transactions and maintain stock records.',
          '#d4b795', '#92775c', '#fff0cb', '#a8f4a5', (45, 34, 33), (41, 24, 29), 'feet', 'register'),
    Robot('robot_dispatch', 'Dispatch', 'Courier', 'Deliver assigned consignments to their designated recipients.',
          '#df8b36', '#94532b', '#ffca72', '#a6f1f8', (33, 45, 31), (27, 22, 24), 'feet', 'parcel'),
    Robot('robot_patch', 'Patch', 'Maintenance', 'Restore designated equipment to operational tolerances.',
          '#6f9d75', '#41684f', '#b9d7a5', '#ffc75d', (43, 32, 34), (30, 29, 30), 'tracks', 'repair'),
    Robot('robot_sweep', 'Sweep', 'Sanitation', 'Remove debris from assigned public surfaces and deposit it at collection points.',
          '#57aab5', '#326a80', '#b2e5e3', '#f9da85', (54, 32, 40), (40, 16, 29), 'wheels', 'brush'),
)


def tint(color, factor):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{max(0,min(255,round(x*factor))):02x}' for x in rgb)


def far_side(r):
    """The colours of what is on the far side of the body."""
    return replace(r, paint=r.shade, shade=tint(r.shade, .8), highlight=r.shade)


def plate(c, r, outline, marks=(), *, color=None, w=1.7):
    """A shell in the paint of the robot, with its lower part in shade."""
    ink(c, outline, color or r.paint, marks, INK, w)


def eye(c, r, x, y, w, h, power, blink):
    """A lit eye on a dark visor, taller than wide."""
    if blink:
        c.line([(x-w, y+h*.2), (x+w, y+h*.2)], tint(r.lamp, .3+.7*power), 1.6)
        return
    c.oval((x, y), w, h, tint(r.lamp, .25+.75*power), None)
    if power > .4:
        c.disk((x-w*.25, y-h*.35), w*.42, '#ffffff', None)


# ── Tally: a shop till that walks, with a screen for a head ───────────────
def tally_body(c, r):
    # The front slopes as a till does, and the keys are on the slope.
    plate(c, r, [(-19, -18), (-6, -19), (6, -17), (15, -4), (21, 1), (21, 16), (14, 18), (-16, 18), (-20, 12)], (
        fill([(-24, 5), (0, 7), (26, 4), (26, 24), (-24, 24)], r.shade),
        stroke([(-15, -15), (-5, -16), (3, -14)], r.highlight, 2.2),
    ))
    for k, (x, y) in enumerate([(6, -13), (9.5, -8), (13, -3)]):
        c.disk((x, y), 2.5, ('#e6665c', '#fff0cb', '#8fd08a')[k], INK, 1.)
    c.poly([(-13, -9), (1, -9), (1, 0), (-13, 0)], GLASS, INK, 1.2)
    for x in (-10, -6, -2):
        c.line([(x, -6.5), (x, -2.5)], '#afdfbc', 1.5)


def tally_drawer(c, r):
    c.poly([(-15, -4), (13, -4), (13, 5), (-15, 5)], '#805553', INK, 1.4)
    c.line([(-11, -4), (11, -4)], '#f0cf6a', 2.)
    c.poly([(11, -5.5), (16, -5.5), (16, 6.5), (11, 6.5)], '#b77b68', INK, 1.4)
    c.disk((17, .5), 1.8, LIGHT, INK, .9)


def tally_head(c, r, power, blink, gape):
    # A deep old monitor: the tube goes back and the glass bulges in front.
    plate(c, r, [(-20, -4), (-17, -9), (-6, -13), (9, -14), (14, -11), (14, 9), (10, 12), (-7, 11), (-17, 7), (-20, 3)], (
        fill([(-24, 2), (-4, 4), (18, 4), (18, 16), (-24, 16)], r.shade),
        stroke([(-14, -7), (-4, -10.5), (7, -11.5)], r.highlight, 2.2),
    ))
    for x in (-14, -11, -8):
        c.line([(x, -2), (x, 3)], INK, 1.3)
    ink(c, [(4, -11), (14, -11), (18, -6), (19, 0), (18, 6), (14, 10), (4, 9), (2, -1)], GLASS, w=1.5)
    eye(c, r, 11.5, -2.5, 2.9, 4.6, power, blink)
    c.line([(9, 5.5), (15, 5.5-gape)], tint(r.lamp, .3+.7*power), 1.5)


# ── Dispatch: a slim courier with a cap, and a parcel crate on the back ───
def dispatch_body(c, r):
    plate(c, r, [(-11, -23), (4, -24), (12, -18), (14, -4), (11, 14), (6, 21), (-9, 21), (-13, 10), (-13, -14)], (
        fill([(-18, 2), (0, 6), (18, 1), (18, 26), (-18, 26)], r.shade),
        stroke([(-7, -20), (3, -21), (9, -16)], r.highlight, 2.2),
    ))
    # The strap of the crate, with a buckle.
    c.spline_line([(-9, -21), (3, -8), (9, 9)], INK, 5.4, steps=6)
    c.spline_line([(-9, -21), (3, -8), (9, 9)], '#5b4436', 3.2, steps=6)
    c.poly([(1, -10), (6, -8), (4, -3), (-1, -5)], '#ffd46a', INK, 1.)


def dispatch_crate(c, r, work):
    c.poly([(-17, -20), (3, -20), (3, 14), (-17, 14)], '#c98f55', INK, 1.7)
    c.poly([(-17, 2), (3, 2), (3, 14), (-17, 14)], '#a56f3e', None)
    c.line([(-17, 14), (3, 14), (3, -20), (-17, -20), (-17, 14)], INK, 1.7)
    c.poly([(-13, -13), (-2, -13), (-2, -5), (-13, -5)], '#fff3d4', INK, 1.1)
    c.line([(-13, -13), (-7.5, -8.5), (-2, -13)], '#c0563f', 1.4)
    # The lid lifts when a parcel comes out.
    dy = -15*work
    if work > .15:
        c.poly([(-12, -20), (-2, -20), (-2, -20+dy*.8), (-12, -20+dy*.8)], '#ffeac0', INK, 1.2)
    c.line([(3, -20.5), (-18, -20.5+dy)], INK, 5.)
    c.line([(3, -20.5), (-18, -20.5+dy)], '#e0ab6c', 2.6)


def dispatch_head(c, r, power, blink, gape):
    plate(c, r, [(-12, -7), (-7, -12), (4, -12), (11, -7), (13, 1), (11, 9), (3, 12), (-8, 11), (-13, 4)], (
        fill([(-18, 4), (0, 6), (18, 3), (18, 17), (-18, 17)], r.shade),
    ))
    ink(c, [(-1, -5), (9, -6), (13, -1), (12, 5), (5, 7), (-2, 4)], GLASS, w=1.4)
    eye(c, r, 7, 0, 2.5, 3.9, power, blink)
    c.line([(6, 9.4), (10.5, 8.8-gape)], INK, 1.4)
    # A courier's cap with its peak to the front.
    ink(c, [(-13, -6), (-12, -14), (-3, -18), (7, -16), (11, -9), (1, -8)], '#3c5a86', (
        stroke([(-8, -13.5), (-2, -15.5), (4, -14)], '#7fa3cf', 2.),), INK, 1.6)
    ink(c, [(5, -10), (13, -10), (21, -6), (12, -6)], '#2b4369', w=1.4)


# ── Patch: a rolling tool chest with one big lens ─────────────────────────
def patch_body(c, r):
    plate(c, r, [(-21, -13), (-15, -17), (13, -17), (20, -12), (21, 10), (15, 15), (-16, 15), (-21, 10)], (
        fill([(-26, 3), (0, 5), (26, 2), (26, 20), (-26, 20)], r.shade),
        stroke([(-14, -14), (10, -14)], r.highlight, 2.2),
    ))
    for y in (-10, -3, 4):
        c.poly([(-16, y), (3, y), (3, y+5.5), (-16, y+5.5)], '#8fb48c', INK, 1.1)
        c.line([(-9, y+2.7), (-4, y+2.7)], INK, 1.8)
    # A hex nut for an emblem.
    c.poly([(11+6.4*math.cos(k*math.tau/6), -2+6.4*math.sin(k*math.tau/6)) for k in range(6)], '#d9dcc0', INK, 1.3)
    c.disk((11, -2), 2.7, DARK, INK, 1.)


def patch_head(c, r, power, blink, gape):
    plate(c, r, [(-14, 0), (-11, -11), (0, -15), (10, -11), (13, -2), (11, 9), (1, 13), (-10, 10)], (
        fill([(-18, 4), (0, 7), (18, 3), (18, 18), (-18, 18)], r.shade),
        stroke([(-8, -9), (-1, -12), (5, -10.5)], r.highlight, 2.2),
    ))
    # The lens is a barrel that points where he looks.
    c.poly([(4, -8), (15, -7), (15, 7), (4, 8)], STEEL, INK, 1.5)
    c.line([(6, -4.5), (13, -4)], LIGHT, 1.6)
    c.poly([(14, -9), (19, -8), (19, 8), (14, 9)], DARK, INK, 1.5)
    c.oval((19, 0), 3.2, 6.6, GLASS, INK, 1.2)
    eye(c, r, 19.4, 0, 2.1, 4.8, power, blink)
    # Goggles strap and an ear bolt.
    c.disk((-3, 0), 3.8, STEEL, INK, 1.2); c.line([(-5, 1.6), (-1, -1.6)], INK, 1.2)


# ── Sweep: a street sweeper with a hopper behind and a brush before ───────
def sweep_body(c, r):
    plate(c, r, [(-29, -8), (-25, -17), (-6, -17), (2, -9), (18, -8), (27, -1), (28, 10), (20, 14), (-24, 14), (-29, 8)], (
        fill([(-34, 3), (0, 5), (34, 2), (34, 20), (-34, 20)], r.shade),
        stroke([(-22, -13.5), (-8, -13.5)], r.highlight, 2.2),
    ))
    # What it picked up, behind glass.
    ink(c, [(-24, -9), (-20, -13), (-8, -12), (-4, -4), (-8, 2), (-22, 2)], '#8fd0d2', w=1.4)
    for x, y, col in [(-19, -1, '#b7a27d'), (-14, 0, '#416575'), (-9, -1, '#c96f58'), (-16, -5, '#7f9a5d')]:
        c.disk((x, y), 2.5, col, INK, .8)
    for k in range(4):
        c.poly([(4+6*k, 7), (7+6*k, 7), (4+6*k, 12), (1+6*k, 12)], '#f9da85', None)


def sweep_head(c, r, power, blink, gape):
    plate(c, r, [(-12, 7), (-13, -5), (-7, -10), (8, -10), (14, -4), (16, 6), (10, 9), (-8, 9)], (
        fill([(-18, 3), (20, 3), (20, 14), (-18, 14)], r.shade),
        stroke([(-7, -7.5), (5, -7.5)], r.highlight, 2.),
    ))
    ink(c, [(0, -6), (9, -6), (14, -1), (14, 4), (5, 5), (-1, 2)], GLASS, w=1.4)
    eye(c, r, 8.5, -.6, 2.7, 3.7, power, blink)


def brush_art(c, turn):
    """The round brush, seen from the side: a hub and a skirt of bristles."""
    c.poly([(-12, 3), (-6, -4), (6, -4), (12, 3), (13, 8), (-13, 8)], '#c4a860', INK, 1.4)
    for k in range(7):
        x = -12+((k+turn*7) % 7)*24/7
        c.line([(x*.62, -2), (x, 7)], '#7f6a43', 1.4)
    c.poly([(-6, -7), (6, -7), (7, -3), (-7, -3)], STEEL, INK, 1.3)


ART = {
    'register': SimpleNamespace(body=tally_body, head=tally_head, shoulder=(-3, -9), neck=(-1, -18), up=17),
    'parcel': SimpleNamespace(body=dispatch_body, head=dispatch_head, shoulder=(-1, -15), neck=(1, -23), up=16),
    'repair': SimpleNamespace(body=patch_body, head=patch_head, shoulder=(-1, -9), neck=(1, -16), up=18),
    'brush': SimpleNamespace(body=sweep_body, head=sweep_head, shoulder=None, neck=(12, -9), up=8),
}


def wheel(c, r, radius, turn):
    c.disk((0, 0), radius, DARK, INK, 1.7)
    c.disk((0, 0), radius*.62, r.paint, INK, 1.2)
    for k in range(3):
        a = math.tau*(k/3+turn)
        c.line([(0, 0), (radius*.56*math.cos(a), radius*.56*math.sin(a))], INK, 1.5)
    c.disk((0, 0), radius*.2, LIGHT, INK, .9)


def track(c, r, turn):
    """A rubber track round two wheels, with treads that move."""
    ink(c, [(-20, -6), (-16, -9), (16, -9), (20, -6), (21, 2), (16, 9), (-16, 9), (-21, 2)], DARK, w=1.7)
    for k in range(9):
        x = -18+((k+turn*9) % 9)*4
        c.line([(x, 6.4), (x, 9.2)], LIGHT, 1.4)
        c.line([(-x, -9.2), (-x, -6.6)], LIGHT, 1.4)
    for x in (-12, 0, 12):
        c.disk((x, 0), 5., r.paint, INK, 1.2)
        c.disk((x, 0), 1.7, LIGHT, INK, .8)


def rod(c, length, width, color, shade):
    ink(c, [(-width, 0), (0, -width), (width, 0), (width*.8, length), (0, length+width*.7), (-width*.8, length)], color, (
        fill([(-width*1.4, 0), (-width*.2, 0), (-width*.2, length*1.3), (-width*1.4, length*1.3)], shade),
    ), INK, 1.5)


def shoe(c, r):
    ink(c, [(-7, 4), (-7, -3), (-2, -5), (6, -3), (12, 1), (12, 4)], r.paint, (
        fill([(-10, 1), (16, 1), (16, 8), (-10, 8)], r.shade),), INK, 1.6)
    c.line([(-7, 4.2), (12, 4.2)], INK, 2.2)


def hand_art(c, r, tool):
    if tool == 'spanner':
        c.poly([(-2, 0), (2, 0), (2, 10), (5, 14), (4, 20), (1.6, 18), (1.6, 15), (-1.6, 15), (-1.6, 18), (-4, 20),
                (-5, 14), (-2, 10)], LIGHT, INK, 1.2)
    elif tool == 'letter':
        c.poly([(-3, 2), (12, 2), (12, 12), (-3, 12)], '#fff3d4', INK, 1.2)
        c.line([(-3, 2), (4.5, 8), (12, 2)], '#c0563f', 1.4)
    ink(c, [(-4, -3), (3, -4), (5, 2), (3, 7), (-3, 7), (-5, 2)], STEEL, w=1.4)
    c.line([(0, 2), (0, 6.5)], INK, 1.2)


def metadata(r):
    return {'actor': {'character_id': 'npc_'+r.target, 'display_name': r.name},
            'body': {'body_plan': 'Biped' if r.base=='feet' else 'Wheeled',
                     'body_kind': 'Standard', 'mass_class': 'Small', 'locomotion_hint': 'Walk',
                     'traits': ['machine','service_robot',r.feature]},
            'visual': {'default_pose': 'idle', 'portrait': {'animation':'idle','frame':0}},
            'tags':['townsfolk','machine','peaceful','service_robot'],
            'authoring_description':f'{r.role} robot. Proposed objective: {r.objective}',
            'actions':{'default_preset':defense_preset(r.target,'service_robot')},
            'animation_bindings':{'action.melee.primary':melee_binding(r.target), **{key:{'animation':row,'events':[]} for key,row in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.turnaround','turnaround'),
                ('interaction.talk','talk'),('interaction.use','interact'),('combat.hurt','hit'),('combat.death','death'))}}}


def track_parents(r):
    """The joint tree of one robot: only the parts that it draws."""
    out = {'head': 'torso'}
    if r.feature != 'brush':
        out['neck'] = 'torso'
    out.update({'register': {'till': 'torso', 'paper': 'head'}, 'parcel': {'cargo_door': 'torso', 'beacon': 'head'},
                'brush': {'beacon': 'head', 'brush_left': 'torso', 'brush_right': 'torso'}, 'repair': {}}[r.feature])
    for label in ('left', 'right'):
        if ART[r.feature].shoulder is not None:
            out.update({label+'_shoulder': 'torso', label+'_upper_arm': 'torso',
                        label+'_forearm': label+'_upper_arm', label+'_hand': label+'_forearm'})
        if r.base == 'feet':
            out.update({label+'_thigh': 'torso', label+'_shin': label+'_thigh', label+'_foot': label+'_shin'})
        else:
            out[label+'_wheel'] = 'torso'
        if r.base == 'wheels':
            out[label+'_front_wheel'] = 'torso'
    return out


def view_frame(r, row='idle', i=0, n=6, yaw=0.):
    t = i/max(1, n if row in LOOPS else n-1)
    a = math.tau*t
    strike = strike_pose(row, t)
    gesture = math.sin(math.pi*t)**2 if row in ('interact', 'talk') else 0.
    work = gesture if row == 'interact' else 0.
    hit = math.sin(math.pi*t) if row == 'hit' else 0.
    dead = t*t*(3-2*t) if row == 'death' else 0.
    walk = row == 'walk'
    art = ART[r.feature]
    feet = r.base == 'feet'
    bob = .7*math.sin(a) if row == 'idle' else -1.6*abs(math.sin(a)) if walk and feet else .5*math.sin(4*a) if walk else 0.
    lean = 2 if walk else 0.
    lean += -8*hit+13*dead+10*strike.extension-5*strike.windup+2*work
    power = max(0., 1-.75*hit-dead)
    blink = (row == 'idle' and i == 4) or hit > .5 or dead > .7
    facing, width = paper_turn(yaw, YAW)
    turn = facing*max(.3, width); head_turn = facing*max(.55, width)
    c = SideScene(r.context, subpixel=True)
    # The body is between its hips and its neck, and leans about its hips.
    hips = 17 if r.feature != 'parcel' else 20
    hips = hips if r.base != 'wheels' else 13
    rise = 32. if feet else 13.
    floor = (62.-(6 if r.feature == 'brush' else 0)*facing, GROUND-rise+bob+7*dead)
    rad = math.radians(lean)

    def P(x, y):
        """A point of the body on the screen."""
        y -= hips
        return (floor[0]+turn*(x*math.cos(rad)-y*math.sin(rad)), floor[1]+x*math.sin(rad)+y*math.cos(rad))

    def part(name, at, key, draw, *, angle=0., wide=None):
        c.turn = turn if wide is None else wide
        with c.part(name, at=at, key=(key, round(c.turn, 3)), degrees=angle*facing):
            if not c.cached:
                draw(c)

    def bend(root, target, lengths, side):
        """A chain in the plane of the side view, in unturned units."""
        x, y = root
        joint_, end = two_bone_ik_points((0., 0.), (target[0]-x, target[1]-y), *lengths,
                                         bend=side, fold_margin=.4, extension_margin=.6)
        return tuple((floor[0]+turn*(x+p[0]), y+p[1]) for p in ((0., 0.), joint_, end))

    def leg(near):
        label = 'right' if near else 'left'
        look = r if near else far_side(r)
        b = a+(0. if near else math.pi)
        step = math.sin(b) if walk else 0.
        # A foot goes back while it is down and forward while it is up.
        lift = 7*max(0., math.cos(b)) if walk else 0.
        # The far foot stands a little ahead, so that both show at rest.
        hip = (-4 if near else 1, floor[1]-2)
        ankle = ((-7 if near else 4)*(1-abs(step))+11*step-1+3*dead*(1 if near else -1), GROUND-6-lift)
        p, q, s = bend(hip, ankle, (15., 15.), 1.)
        c.turn = facing
        limb(c, label+'_shin', q, s, 15., ('shin', near, facing), lambda c: rod(c, 14, 3.6, STEEL, DARK))
        limb(c, label+'_thigh', p, q, 15., ('thigh', near, facing), lambda c: rod(c, 14, 5., look.shade, DARK))
        part(label+'_foot', s, ('shoe', near), lambda c: shoe(c, look), angle=-24*max(0., -step)*bool(lift))

    def base(near):
        if feet:
            return leg(near)
        label = 'right' if near else 'left'
        look = r if near else far_side(r)
        at = (floor[0]+turn*(0 if near else 6), GROUND-9-(0 if near else 2))
        spin = t if walk else 0.
        if r.base == 'tracks':
            part(label+'_wheel', at, ('track', near, round(spin, 3)), lambda c: track(c, look, spin))
        else:
            part(label+'_wheel', (at[0]-turn*15, at[1]), ('wheel', near, round(spin, 3)), lambda c: wheel(c, look, 9.5, spin))
            part(label+'_front_wheel', (at[0]+turn*10, at[1]+2.5), ('front', near, round(spin, 3)), lambda c: wheel(c, look, 7, spin))

    def arm(near):
        if art.shoulder is None:
            return
        label = 'right' if near else 'left'
        look = r if near else far_side(r)
        g = gesture if near else 0.
        swing = 7*math.sin(a+(math.pi if near else 0.)) if walk else 0.
        rest = 24-7*(r.feature == 'parcel' and near)
        x, y = 5+swing+13*g, rest-13*g-abs(swing)*.15
        if near:
            x += 21*strike.extension-13*strike.windup
            y += -16*strike.extension-9*strike.windup
        sx, sy = art.shoulder[0]+(0 if near else 6), art.shoulder[1]
        root = P(sx, sy)
        root = ((root[0]-floor[0])/turn, root[1])
        p, q, s = bend(root, (root[0]+x, root[1]+y), (13., 14.), -1.)
        tool = {'repair': 'spanner', 'parcel': 'letter'}.get(r.feature) if near else None
        c.turn = facing
        aim = math.degrees(math.atan2(-(s[0]-q[0]), s[1]-q[1]))*facing
        part(label+'_hand', s, ('hand', near, tool), lambda c: hand_art(c, look, tool), angle=aim*(.6 if tool else 1.))
        c.turn = facing
        limb(c, label+'_forearm', q, s, 14., ('forearm', near, facing), lambda c: rod(c, 12, 4., look.paint, look.shade))
        limb(c, label+'_upper_arm', p, q, 13., ('upper', near, facing), lambda c: rod(c, 12, 4.2, look.shade, tint(look.shade, .8)))
        part(label+'_shoulder', p, ('shoulder', near), lambda c: (c.disk((0, 0), 5.4, look.paint, INK, 1.5), c.disk((0, 0), 2., STEEL, INK, .9)))

    base(False); arm(False)
    if r.feature == 'parcel':
        part('cargo_door', P(-13, -1), ('crate', round(work, 3)), lambda c: dispatch_crate(c, r, work), angle=lean)
    if r.feature == 'register':
        part('till', P(3+13*work, 11), 'till', lambda c: tally_drawer(c, r), angle=lean)
    if r.feature == 'brush':
        reach = 11*strike.extension-4*strike.windup+3*work
        spin = (2*t) % 1 if walk or work or row == ATTACK_ROW[0] else 0.
        def far_brush(c): brush_art(c, spin)
        part('brush_left', (floor[0]+turn*(34+reach), GROUND-10), ('brush', round(spin, 3)), far_brush)
        part('brush_right', (floor[0]+turn*(26+reach), GROUND-7.5), ('brush', round(spin, 3)), far_brush)
    if not feet:
        base(True)
    neck = P(*art.neck)
    nod = lean*.35+(3*math.sin(2*a) if row == 'talk' else 0.)+7*work+16*dead
    if r.feature != 'brush':
        part('neck', neck, 'neck', lambda c: (c.poly([(-5, 4), (5, 4), (4.5, -8), (-4.5, -8)], DARK, INK, 1.5),
                                             c.line([(-4.5, -3), (4.5, -3)], STEEL, 1.4)), angle=lean)
    if feet:
        base(True)
    part('torso', P(0, 0), 'torso', lambda c: art.body(c, r), angle=lean)
    head = P(art.neck[0]+(2 if r.feature != 'brush' else 0)+2*work, art.neck[1]-art.up+3*dead)
    q = math.radians(nod)

    def on_head(x, y):
        return (head[0]+head_turn*(x*math.cos(q)-y*math.sin(q)), head[1]+x*math.sin(q)+y*math.cos(q))
    if r.feature == 'register':
        # The receipt comes out of the top of the head and curls over.
        def paper(c):
            k = 9+9*work
            ink(c, [(-5, 2), (-6, -k*.7), (-9, -k), (-3, -k-3), (3, -k*.7), (4, 2)], '#fff3d4', w=1.3)
            for y in (-3, -6):
                c.line([(-3, y), (2, y)], '#ad9072', 1.1)
        part('paper', on_head(-1, -11), ('paper', round(work, 3)), paper, angle=nod, wide=head_turn)
    if r.feature in ('parcel', 'brush'):
        def beacon(c):
            c.poly([(-4, 1), (4, 1), (3, -4), (-3, -4)], STEEL, INK, 1.2)
            c.oval((0, -6), 4., 4.4, tint(r.lamp, .35+.65*power), INK, 1.3)
        part('beacon', on_head(-3, -15 if r.feature == 'parcel' else -9), ('beacon', round(power, 3)), beacon,
             angle=nod, wide=head_turn)
    gape = 3*abs(math.sin(2*a)) if row == 'talk' else 0.
    part('head', head, ('head', round(power, 3), blink, round(gape, 3)),
         lambda c: art.head(c, r, power, blink, gape), angle=nod, wide=head_turn)
    arm(True)
    return c.finish(ground_lock=True)


def _render_frame(r,row,i,n):
    source=MIRROR_OF.get(row,row)
    if source=='turnaround': yaw=TURN_YAWS[n-1-i if row in MIRROR_OF else i]
    else: yaw=-YAW if row in MIRROR_OF else YAW
    return view_frame(r,source,i,n,yaw)


def render_robot(r,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    def frame(row,i,n): return _render_frame(r,row,i,n)
    # Mechanical bounding box measured from the same idle art, not every gesture.
    box=view_frame(r,yaw=YAW).getbbox()
    parents=track_parents(r)
    outputs=build_sheet(target=r.target,rows=ROWS,render_fn=frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata(r),sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),
        animation_key_map={row:row for row,_,_ in ROWS_BASE},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=TWEENS)
    parts=publish_rig_flipbook(r.target,ROWS,frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=parents)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


def _target(r):
    def render(out_dir,**opts): return render_robot(r,out_dir,**opts)
    return {'render':render,'actor_metadata':metadata(r)}


TARGETS={r.target:_target(r) for r in ROBOTS}
