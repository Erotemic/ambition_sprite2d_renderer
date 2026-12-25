"""Public-facing civilian robots, drawn from the side.

Usher is a concierge in a cap and tails, Index a tall clerk with a tablet,
Crema a stout barista with a boiler on the back, and Caliper a fitter in a
hard hat. The four share a jointed biped rig, not Scout's art. A turn is a
cut-out turn (`_side_view`).
Objective descriptions are character concepts, not implemented AI policies.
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

INK = '#252b3d'
JOINT = '#42485b'
RIM = '#78869a'
FACE = '#192b3e'
FRAME_SIZE = (144, 164)
GROUND = 153.
YAW = 42.
TURN_YAWS = (42., 31.5, 21., 10.5, 0., -10.5, -21., -31.5, -42.)
BASE_ROWS = [('idle', 8, 145), ('walk', 12, 90), ('talk', 8, 115),
             ('interact', 10, 110), ATTACK_ROW, ('hit', 5, 85), ('death', 7, 125),
             ('turnaround', len(TURN_YAWS), 50)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored', n, ms) for row, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'talk'}
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in LOOPS]


@dataclass(frozen=True)
class Civilian:
    target: str
    name: str
    role: str
    objective: str
    shell: str
    shadow: str
    gleam: str
    accent: str
    eye: str
    leg: float
    arm: float
    style: str

    @property
    def context(self):
        return SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


ROBOTS = (
    Civilian('robot_usher', 'Usher', 'Concierge',
             'Guide visitors to their requested destination and make authorized arrangements.',
             '#eee6cf', '#b8a98e', '#fff9e9', '#3b8f88', '#a1ffe1',
             40., 35., 'concierge'),
    Civilian('robot_index', 'Index', 'Administrative analyst',
             'Maintain accurate records and produce requested analyses.',
             '#c2cced', '#808fbc', '#edf3ff', '#6a61a9', '#adf2ff',
             46., 36., 'analyst'),
    Civilian('robot_crema', 'Crema', 'Barista',
             'Prepare requested refreshments safely and deliver the correct order.',
             '#f2c7a0', '#c5816e', '#fff0d2', '#b85b50', '#ffe0a3',
             31., 31., 'barista'),
    Civilian('robot_caliper', 'Caliper', 'Service technician',
             'Diagnose and repair assigned machinery within operating specifications.',
             '#a7c8bc', '#648e87', '#e6f6db', '#cf843c', '#dcffd1',
             40., 38., 'technician'),
)


def lit(color, power):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{round(x*(.26+.74*power)):02x}' for x in rgb)


def dim(color, factor):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{round(x*factor):02x}' for x in rgb)


def far_side(r):
    """The colours of what is on the far side of the body."""
    return replace(r, shell=r.shadow, shadow=dim(r.shadow, .8), gleam=r.shadow, accent=dim(r.accent, .72))


def eye(c, r, x, y, w, h, power, blink, square=False):
    lamp = lit(r.eye, power)
    if blink or power < .14:
        c.spline_line([(x-w, y), (x, y+1.6), (x+w, y)], lamp, 1.6, steps=5)
        return
    if square:
        c.poly([(x-w, y-h), (x+w, y-h), (x+w, y+h), (x-w, y+h)], lamp, None)
    else:
        c.oval((x, y), w, h, lamp, None)
    if power > .5:
        c.disk((x-w*.25, y-h*.4), w*.42, '#ffffff', None)


def mouth(c, r, points, talking, power):
    x, y = points[len(points)//2]
    if talking > .1:
        c.oval((x, y), 1.8, .7+1.9*talking, lit(r.eye, power), None)
    else:
        c.spline_line(points, lit(r.eye, power), 1.3, steps=5)


# Heads: the origin is the middle of the head.

def usher_head(c, r, blink, talking, power):
    ink(c, [(-15, 1), (-13, -9), (-3, -13), (9, -11), (15, -3), (15, 5), (10, 12), (0, 14), (-10, 11)], r.shell, (
        fill([(-20, 4), (0, 7), (20, 4), (20, 20), (-20, 20)], r.shadow),
    ), INK, 1.7)
    ink(c, [(2, -6), (12, -7), (16, -1), (15, 6), (8, 9), (1, 6), (0, 0)], FACE, w=1.4)
    eye(c, r, 9.5, -.8, 2.5, 3.7, power, blink)
    mouth(c, r, [(7, 5), (10, 6.2), (13, 4.4)], talking, power)
    c.disk((-6, 1), 4.2, r.gleam, INK, 1.3); c.disk((-6, 1), 1.9, r.accent, None)
    # A bellhop's cap, a little forward, with a gold band and a button.
    ink(c, [(-11, -8), (-9, -20), (-1, -22), (9, -20), (11, -8), (0, -6.5)], r.accent, (
        fill([(-14, -26), (-4, -26), (-5, -4), (-14, -4)], dim(r.accent, .75)),
        stroke([(1, -18.5), (6, -17.5)], '#8fd9cb', 1.8),
    ), INK, 1.6)
    c.spline_line([(-10.5, -9.5), (0, -8), (10.8, -9.5)], INK, 4.4, steps=5)
    c.spline_line([(-10.5, -9.5), (0, -8), (10.8, -9.5)], '#f3c75f', 2.5, steps=5)
    c.disk((0, -22), 2., '#f3c75f', INK, 1.)


def index_head(c, r, blink, talking, power):
    ink(c, [(-10, 6), (-13, -6), (-9, -17), (1, -20), (10, -14), (13, -3), (12, 8), (6, 17), (-2, 18), (-8, 13)], r.shell, (
        fill([(-18, 6), (0, 9), (18, 5), (18, 24), (-18, 24)], r.shadow),
        stroke([(-6, -13), (1, -16), (6, -13)], r.gleam, 1.9),
    ), INK, 1.7)
    ink(c, [(1, -7), (10, -8), (14, -2), (13, 5), (6, 7), (0, 4)], FACE, w=1.4)
    eye(c, r, 8, -1.4, 2.5, 2.9, power, blink, square=True)
    mouth(c, r, [(6, 11), (9, 11.3), (11, 10.8)], talking, power) if talking > .1 else c.line([(6, 11.5), (11, 11)], INK, 1.3)
    # Reading glasses: a square frame, with an arm to the ear.
    c.line([(2.5, -5.5), (13.5, -6), (13.5, 3.5), (3, 3.5), (2.5, -5.5)], r.gleam, 1.5)
    c.line([(2.5, -3), (-6, -2)], r.gleam, 1.5)
    c.disk((-6, -1), 3.2, r.accent, INK, 1.2)
    # A crest swept to the back, as hair that is always in order.
    ink(c, [(8, -17), (0, -23), (-10, -20), (-17, -10), (-15, -4), (-10, -13), (-1, -17.5)], r.accent, (
        stroke([(3, -19.5), (-5, -19), (-12, -13)], dim(r.gleam, .85), 1.4),), INK, 1.5)


def crema_head(c, r, blink, talking, power):
    ink(c, [(-16, 2), (-15, -9), (-6, -16), (6, -16), (15, -8), (17, 2), (13, 11), (3, 15), (-9, 13)], r.shell, (
        fill([(-22, 5), (0, 8), (22, 5), (22, 22), (-22, 22)], r.shadow),
        stroke([(-9, -10), (-2, -13), (6, -12.5)], r.gleam, 2.),
    ), INK, 1.8)
    ink(c, [(2, -8), (12, -8.5), (17, -1), (15, 7), (7, 9.5), (0, 5), (-1, -2)], FACE, w=1.4)
    eye(c, r, 9.5, -2, 2.9, 4., power, blink)
    mouth(c, r, [(6.5, 4.6), (10, 6.4), (13.5, 4)], talking, power)
    c.oval((3.5, 3.6), 2.2, 1.3, r.accent, None)
    # A headband with a coffee bean, tied at the back.
    c.spline_line([(-14.5, -7), (-3, -10.5), (13, -9.5)], INK, 6., steps=6)
    c.spline_line([(-14.5, -7), (-3, -10.5), (13, -9.5)], r.accent, 3.8, steps=6)
    ink(c, [(-14, -7), (-21, -12), (-23, -6), (-17, -4), (-21, 1), (-15, 2)], r.accent, w=1.3)
    c.oval((6, -10.8), 3.4, 2.4, '#6b4034', INK, 1., -12)
    c.line([(3.8, -10.2), (8.2, -11.4)], '#e8c9a0', .9)


def caliper_head(c, r, blink, talking, power):
    ink(c, [(-14, 1), (-13, -8), (-2, -13), (9, -11), (14, -3), (15, 6), (12, 12), (3, 13), (-9, 10)], r.shell, (
        fill([(-20, 4), (0, 6), (20, 3), (20, 20), (-20, 20)], r.shadow),
    ), INK, 1.7)
    # A heavy jaw plate, with a bolt.
    ink(c, [(-6, 6), (3, 8), (14, 6.5), (14, 11), (9, 15), (-1, 14), (-7, 11)], RIM, w=1.4)
    c.disk((-2, 10), 1.5, r.gleam, INK, .9)
    if talking > .1:
        c.oval((9, 7.6), 3., .6+1.5*talking, FACE, None)
    ink(c, [(0, -5), (11, -6), (15, -1), (14, 4), (6, 5.5), (-1, 2)], FACE, w=1.4)
    eye(c, r, 8.5, -.4, 3.3, 2.1, power, blink, square=True)
    c.disk((-7, 0), 4.2, JOINT, INK, 1.2); c.disk((-7, 0), 1.9, r.accent, None)
    # A hard hat with a brim before and a lamp on it.
    ink(c, [(-15, -6), (-13, -15), (-3, -20), (8, -17), (13, -8), (0, -5.5)], r.accent, (
        fill([(-18, -9), (0, -8), (16, -11), (16, 0), (-18, 0)], dim(r.accent, .78)),
        stroke([(-9, -14), (-2, -17), (5, -15)], '#ffd59a', 2.),
    ), INK, 1.7)
    c.spline_line([(-16, -5.4), (0, -5.2), (21, -7)], INK, 4.4, steps=6)
    c.spline_line([(-15, -5.4), (0, -5.2), (20, -7)], r.accent, 2.4, steps=6)
    c.disk((11.5, -13), 3.6, JOINT, INK, 1.2); c.disk((12.5, -13), 2., lit('#fff0b0', power), None)


# Bodies: the origin is the middle of the hips, and the body stands on it.

def usher_body(c, r):
    # The tails of the coat hang behind.
    ink(c, [(-9, -20), (3, -18), (2, 0), (-7, 15), (-13, 13), (-12, -4)], dim(r.accent, .78), w=1.6)
    ink(c, [(-8, -43), (2, -45), (9, -39), (13, -28), (10, -14), (7, -1), (-6, -1), (-9, -14), (-11, -31)], r.shell, (
        fill([(-16, -12), (16, -12), (16, 4), (-16, 4)], r.shadow),
    ), INK, 1.7)
    ink(c, [(-9, -43), (0, -45), (4, -40), (7, -28), (2, -14), (-1, -3), (-7, -3), (-10, -16), (-12, -31)], r.accent, (
        fill([(-16, -46), (-7, -46), (-5, -24), (-6, 0), (-16, 0)], dim(r.accent, .78)),
        stroke([(1, -40), (4, -29)], '#8fd9cb', 1.8),
    ), INK, 1.6)
    for y in (-30, -23, -16):
        c.disk((8.6-(y+30)*-.12, y), 1.5, '#f3c75f', INK, .8)
    # A bow tie.
    c.poly([(5, -44), (11, -47), (12, -39), (6, -41)], '#d6455a', INK, 1.2)


def index_body(c, r):
    ink(c, [(-6, -46), (2, -47), (8, -41), (10, -31), (7, -18), (7, -1), (-6, -1), (-6, -18), (-9, -32)], r.shell, (
        fill([(-14, -14), (14, -14), (14, 4), (-14, 4)], r.shadow),
        stroke([(-5, -41), (-6, -31)], r.gleam, 1.6),
    ), INK, 1.7)
    # A long waistcoat with a pen in its pocket.
    ink(c, [(-5, -44), (3, -45), (6, -34), (9, -24), (8, -8), (1, -5), (-7, -8), (-7, -20), (-9, -32)], r.accent, (
        fill([(-14, -46), (-4, -46), (-3, -24), (-3, 0), (-14, 0)], dim(r.accent, .78)),
    ), INK, 1.5)
    c.spline_line([(3, -45), (6, -35), (8.6, -25)], r.gleam, 1.7, steps=5)
    c.poly([(1, -31), (6.5, -31), (6.5, -28.6), (1, -28.6)], r.gleam, INK, .9)
    c.line([(3.2, -31), (3.2, -36)], '#f3c75f', 1.8)


def crema_body(c, r):
    ink(c, [(-9, -41), (3, -43), (12, -37), (18, -24), (17, -9), (9, 1), (-9, 1), (-15, -9), (-15, -27)], r.shell, (
        fill([(-22, -10), (0, -8), (24, -12), (24, 6), (-22, 6)], r.shadow),
        stroke([(-6, -37), (2, -39), (8, -35)], r.gleam, 2.),
    ), INK, 1.8)
    # An apron over the belly, its strap and its pocket.
    ink(c, [(5, -38), (12, -36), (18.6, -24), (18, -8), (12, 5), (1, 5), (-1, -8), (0, -23)], r.accent, (
        fill([(-4, -9), (22, -12), (22, 9), (-4, 9)], dim(r.accent, .8)),
    ), INK, 1.6)
    c.spline_line([(0, -22), (-8, -20), (-15, -21)], INK, 4., steps=5)
    c.spline_line([(0, -22), (-8, -20), (-15, -21)], r.accent, 2.2, steps=5)
    c.poly([(5, -17), (14, -17.5), (13.5, -8), (5.5, -7.5)], '#fff0d2', INK, 1.2)


def crema_boiler(c, r, work):
    """The coffee boiler on the back, with a gauge, a tap and a steam pipe."""
    ink(c, [(-9, -17), (-4, -20), (6, -20), (9, -16), (9, 13), (5, 17), (-5, 17), (-9, 13)], '#c98f55', (
        fill([(-12, -22), (-4, -22), (-4, 20), (-12, 20)], '#99663a'),
        stroke([(3, -15), (3, 11)], '#f2cf9a', 2.),
    ), INK, 1.7)
    for y in (-11, 11):
        c.line([(-9, y), (9, y)], INK, 3.4); c.line([(-8, y), (8, y)], '#e6b67a', 1.6)
    c.disk((-1, 0), 5., '#fff0d2', INK, 1.4)
    turn = -.9+2.2*work
    c.line([(-1, 0), (-1+3.4*math.sin(turn), -3.4*math.cos(turn))], '#c0392f', 1.4)
    c.spline_line([(-2, -20), (-2, -26), (-7, -27)], INK, 4.4, steps=5)
    c.spline_line([(-2, -20), (-2, -26), (-7, -27)], '#e6b67a', 2.4, steps=5)
    if work > .2:
        for k, (x, y) in enumerate([(-11, -29), (-14, -34), (-11, -39)]):
            c.disk((x, y), (3.4-.5*k)*work, '#f4f1ea', None)


def caliper_body(c, r):
    ink(c, [(-10, -43), (3, -45), (12, -38), (15, -27), (10, -14), (9, -1), (-8, -1), (-9, -14), (-14, -30)], r.shell, (
        fill([(-20, -14), (20, -15), (20, 4), (-20, 4)], r.shadow),
        stroke([(-8, -39), (1, -41), (7, -37)], r.gleam, 2.),
    ), INK, 1.8)
    ink(c, [(3, -41), (11, -36), (15.4, -27), (11, -18), (3, -20), (0, -31)], r.accent, (
        fill([(-2, -27), (20, -28), (20, -14), (-2, -14)], dim(r.accent, .78)),), INK, 1.5)
    for y in (-34, -28.5, -23):
        c.line([(6, y), (11, y+.4)], INK, 1.5)
    # The tool belt.
    c.poly([(-10, -8), (11, -9), (11, -3), (-10, -2)], '#7a5138', INK, 1.4)
    c.poly([(8, -10), (13, -10), (13, -2), (8, -2)], '#f3c75f', INK, 1.2)
    ink(c, [(-9, -4), (0, -4), (0, 9), (-4, 11), (-9, 9)], '#96653f', (
        stroke([(-7, 0), (-2, 0)], '#c9935f', 1.4),), INK, 1.4)
    for x, col in ((-7, '#d6455a'), (-3, '#b3c6c5')):
        c.line([(x, -4), (x-.6, -13)], INK, 3.6); c.line([(x, -4), (x-.6, -12.4)], col, 1.8)


ART = {
    'concierge': SimpleNamespace(head=usher_head, body=usher_body, neck=(1, -44), up=14, shoulder=(-2, -36), limb=(4.0, 3.5)),
    'analyst': SimpleNamespace(head=index_head, body=index_body, neck=(0, -46), up=19, shoulder=(-1, -39), limb=(3.1, 2.8)),
    'barista': SimpleNamespace(head=crema_head, body=crema_body, neck=(2, -42), up=15, shoulder=(-1, -32), limb=(4.1, 3.7)),
    'technician': SimpleNamespace(head=caliper_head, body=caliper_body, neck=(2, -44), up=14, shoulder=(-2, -36), limb=(4.7, 4.6)),
}


def sleeve(c, r, length, width, *, cuff=None):
    """One limb shell, with a joint at its root and a cuff at its end."""
    w = width
    c.line([(0, 0), (0, length)], INK, w*1.1)
    ink(c, [(-w*.9, 1), (0, -w*.7), (w*.9, 1), (w, length*.35), (w*.72, length*.88), (-w*.72, length*.88), (-w, length*.35)],
        r.shell, (
            fill([(-w*1.6, 0), (-w*.15, 0), (-w*.15, length), (-w*1.6, length)], r.shadow),
            stroke([(w*.42, length*.14), (w*.42, length*.62)], r.gleam, 1.3),
        ), INK, 1.5)
    if cuff:
        c.poly([(-w*.95, length*.66), (w*.95, length*.66), (w*.85, length*.86), (-w*.85, length*.86)], cuff, INK, 1.1)


def shoe(c, r):
    ink(c, [(-7, 5), (-7.5, -2), (-3, -5), (4, -4), (11, 0), (12.5, 5)], r.shell, (
        fill([(-10, 1), (4, 1.5), (16, 3), (16, 9), (-10, 9)], r.shadow),), INK, 1.5)
    c.line([(-7.4, 5), (12.6, 5)], INK, 3.2); c.line([(-6.4, 5), (11.6, 5)], r.accent, 1.5)


def hand_art(c, r, opened):
    # A mitten with a thumb. Open, it is a flat palm turned up.
    glove = '#ffffff' if r.style == 'concierge' and r.shell != r.shadow else r.shell
    if opened:
        ink(c, [(-3.6, -3), (3, -4), (5, 1), (5, 7), (2, 11), (-1.5, 10), (-3.8, 4)], glove, w=1.4)
        ink(c, [(3, -1), (8, 0), (9, 3.5), (5, 4.5)], glove, w=1.3)
    else:
        ink(c, [(-4, -3), (3, -4), (5, 0), (4.6, 5), (1, 7.5), (-3.6, 5.5)], glove, w=1.4)
        c.line([(1, 2), (4, 2.4)], INK, 1.1)


def gear_art(c, r, work):
    if r.style == 'analyst':
        # A tablet, seen nearly from its edge, with the page lit.
        c.poly([(-6, -11), (6, -13), (9, 6), (-3, 8)], JOINT, INK, 1.6)
        c.poly([(-4, -9), (4.6, -10.4), (7, 4), (-1.6, 5.4)], '#a8d8ea', None)
        c.spline_line([(-1, 2), (1, -2), (3, 0), (4, -6)], '#304d80', 1.5, steps=4)
    elif r.style == 'barista':
        c.oval((8, -2), 4., 4.4, None, INK, 2.6); c.oval((8, -2), 4., 4.4, None, '#fff0d2', 1.2)
        ink(c, [(-7, -8), (7, -8), (6, 2), (3, 6), (-3, 6), (-6, 2)], '#fff0d2', (
            fill([(-9, -1), (9, -1), (9, 2.4), (-9, 2.4)], r.accent),), INK, 1.5)
        c.oval((0, -8), 7, 1.9, '#724d42', INK, 1.2)
        if work > .25:
            for x in (-2.5, 2.5):
                c.spline_line([(x, -11), (x-2, -15), (x+1, -19)], '#ffffff', 1.6, steps=5)
    else:
        c.poly([(-2, 0), (2, 0), (2, 13), (6, 17), (5, 24), (2, 21.5), (2, 18.5), (-2, 18.5), (-2, 21.5), (-5, 24),
                (-6, 17), (-2, 13)], '#c5d6d4', INK, 1.4)


def metadata(r):
    return {'actor':{'character_id':'npc_'+r.target,'display_name':r.name},
            'body':{'body_plan':'HumanoidBiped','body_kind':'Standard','mass_class':'Medium',
                    'locomotion_hint':'Walk','traits':['machine','civilian_robot',r.style]},
            'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':['townsfolk','machine','peaceful','civilian_robot'],
            'authoring_description':f'{r.role} robot. Proposed objective: {r.objective}',
            'actions':{'default_preset':defense_preset(r.target,'civilian_robot')},
            'animation_bindings':{'action.melee.primary':melee_binding(r.target), **{key:{'animation':row,'events':[]} for key,row in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.turnaround','turnaround'),
                ('interaction.talk','talk'),('interaction.use','interact'),('combat.hurt','hit'),('combat.death','death'))}}}


def track_parents(r):
    """The joint tree of one robot: only the parts that it draws."""
    out = {'neck': 'torso', 'head': 'neck'}
    for label in ('left', 'right'):
        out.update({label+'_shoulder': 'torso', label+'_upper_arm': 'torso', label+'_forearm': label+'_upper_arm',
                    label+'_hand': label+'_forearm', label+'_thigh': 'torso', label+'_shin': label+'_thigh',
                    label+'_foot': label+'_shin'})
    if r.style != 'concierge':
        out['equipment'] = 'right_hand'
    if r.style == 'barista':
        out['boiler'] = 'torso'
    return out


def view_frame(r, row='idle', i=0, n=8, yaw=0.):
    t = i/max(1, n if row in LOOPS else n-1)
    a = math.tau*t
    strike = strike_pose(row, t)
    walk = row == 'walk'; talk = row == 'talk'
    work = math.sin(math.pi*t)**2 if row == 'interact' else 0.
    gesture = work if work else (.27+.24*math.sin(a)) if talk else 0.
    hit = math.sin(math.pi*t) if row == 'hit' else 0.
    dead = t*t*(3-2*t) if row == 'death' else 0.
    power = max(0., 1-.72*hit-dead)
    blink = (row == 'idle' and i == 5) or hit > .5 or dead > .65
    bob = -1.8*abs(math.sin(a)) if walk else .7*math.sin(a) if row == 'idle' else 0.
    lean = (3 if walk else 0.)-10*hit+17*dead+9*strike.extension-5*strike.windup+3*work
    art = ART[r.style]
    facing, width = paper_turn(yaw, YAW)
    turn = facing*max(.3, width); head_turn = facing*max(.55, width)
    c = SideScene(r.context, subpixel=True)
    hips = (FRAME_SIZE[0]/2-3*facing, GROUND-r.leg-7+bob+8*dead)
    rad = math.radians(lean)

    def P(x, y):
        """A point of the body on the screen."""
        return (hips[0]+turn*(x*math.cos(rad)-y*math.sin(rad)), hips[1]+x*math.sin(rad)+y*math.cos(rad))

    def part(name, at, key, draw, *, angle=0., wide=None):
        c.turn = turn if wide is None else wide
        with c.part(name, at=at, key=(key, round(c.turn, 3)), degrees=angle*facing):
            if not c.cached:
                draw(c)

    def chain(root, target, lengths, side):
        """A chain in the plane of the side view, in unturned units from the hips."""
        joint, end = two_bone_ik_points((0., 0.), (target[0]-root[0], target[1]-root[1]), *lengths,
                                        bend=side, fold_margin=.35, extension_margin=.6)
        return tuple((hips[0]+turn*(root[0]+p[0]), root[1]+p[1]) for p in ((0., 0.), joint, end))

    def leg(near):
        label = 'right' if near else 'left'
        look = r if near else far_side(r)
        b = a+(0. if near else math.pi)
        step = math.sin(b) if walk else 0.
        # A foot goes back while it is down and forward while it is up.
        lift = 8*max(0., math.cos(b)) if walk else 0.
        hip = (-1.5 if near else 2., hips[1]-1)
        ankle = ((-5 if near else 5)*(1-abs(step))+12*step+4*dead*(1 if near else -1), GROUND-5-lift)
        lengths = (r.leg*.53, r.leg*.53)
        p, q, s = chain(hip, ankle, lengths, 1.)
        upper, lower = art.limb
        c.turn = facing
        limb(c, label+'_shin', q, s, lengths[1], ('shin', near, facing), lambda c: sleeve(c, look, lengths[1], lower+.3))
        limb(c, label+'_thigh', p, q, lengths[0], ('thigh', near, facing), lambda c: sleeve(c, look, lengths[0], upper+.6))
        part(label+'_foot', s, ('shoe', near), lambda c: shoe(c, look), angle=-22*max(0., -step)*bool(lift))

    def arm(near):
        label = 'right' if near else 'left'
        look = r if near else far_side(r)
        holds = near and r.style != 'concierge'
        swing = 8*math.sin(a+(math.pi if near else 0.)) if walk else 0.
        g = gesture if near else .35*gesture
        # Usher keeps the far hand behind the back. A hand that holds
        # something stays up in front.
        up = {'analyst': .42, 'barista': .40, 'technician': .10}.get(r.style, 0.) if holds else 0.
        x = 4+swing*(.35 if up > .2 else 1.)+r.arm*(.52*up+.62*g*(1-.4*up))
        y = r.arm*(.97-.62*up-.42*g*(1-up))-abs(swing)*.12
        if r.style == 'concierge' and not near and not walk:
            x, y = -9, r.arm*.78
        striking = row == ATTACK_ROW[0] and near is (r.style == 'concierge')
        if striking:
            # The free hand strikes, not the one with the cup or the tablet.
            x = 4+r.arm*(.88*strike.extension-.36*strike.windup)
            y = r.arm*(.97-.78*strike.extension-.5*strike.windup)
        sx, sy = art.shoulder[0]+(0 if near else 4), art.shoulder[1]
        root = P(sx, sy); root = ((root[0]-hips[0])/turn, root[1])
        lengths = (r.arm*.53, r.arm*.53)
        p, q, s = chain(root, (root[0]+x, root[1]+y), lengths, -1.)
        aim = math.degrees(math.atan2(-(s[0]-q[0]), s[1]-q[1]))*facing
        opened = r.style == 'concierge' and near and g > .16

        def hold():
            if holds:
                at, angle = {'analyst': ((4, -4), 6-10*work), 'barista': ((5, -3), 0.),
                             'technician': ((0, 0), aim*.8)}[r.style]
                part('equipment', (s[0]+turn*at[0], s[1]+at[1]), ('gear', round(work, 2)),
                     lambda c: gear_art(c, r, work), angle=angle)
        c.turn = facing
        upper, lower = art.limb
        if not (holds and r.style == 'technician'):
            hold()
        limb(c, label+'_upper_arm', p, q, lengths[0], ('upper', near, facing),
             lambda c: sleeve(c, replace(look, shell=look.accent, shadow=dim(look.accent, .78), gleam=look.accent)
                              if r.style == 'concierge' else look, lengths[0], upper))
        limb(c, label+'_forearm', q, s, lengths[1], ('forearm', near, facing),
             lambda c: sleeve(c, look, lengths[1], lower, cuff=look.accent if r.style != 'analyst' else None))
        if holds and r.style == 'technician':
            hold()
        part(label+'_hand', s, ('hand', near, opened), lambda c: hand_art(c, look, opened), angle=aim)
        part(label+'_shoulder', p, ('shoulder', near),
             lambda c: (c.disk((0, 0), upper+1.4, look.shell if r.style != 'concierge' else look.accent, INK, 1.5),
                        c.disk((0, 0), 1.8, look.gleam, INK, .9)))

    arm(False)
    leg(False); leg(True)
    if r.style == 'barista':
        part('boiler', P(-21, -20), ('boiler', round(work, 2)), lambda c: crema_boiler(c, r, work), angle=lean)
    nod = lean*.4+(4*math.sin(2*a) if talk else 0.)+5*work+15*dead-6*hit+(1.2*math.sin(a) if row == 'idle' else 0.)
    part('neck', P(*art.neck), 'neck', lambda c: (c.poly([(-4, 5), (4, 5), (3.6, -7), (-3.6, -7)], JOINT, INK, 1.4),
                                                  c.line([(-3.4, -2), (3.4, -2)], RIM, 1.3)), angle=lean)
    part('torso', P(0, 0), 'torso', lambda c: art.body(c, r), angle=lean)
    talking = abs(math.sin(2*a)) if talk else 0.
    part('head', P(art.neck[0]+2+2*work, art.neck[1]-art.up+3*dead), ('head', blink, round(power, 3), round(talking, 3)),
         lambda c: art.head(c, r, blink, talking, power), angle=nod, wide=head_turn)
    arm(True)
    return c.finish(ground_lock=True)


def _render_frame(r,row,i,n):
    source=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if row in MIRROR_OF else i] if source=='turnaround' else (-YAW if row in MIRROR_OF else YAW)
    return view_frame(r,source,i,n,yaw)


def render_robot(r,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    def frame(row,i,n):return _render_frame(r,row,i,n)
    box=view_frame(r,yaw=YAW).getbbox()
    parents=track_parents(r)
    outputs=build_sheet(target=r.target,rows=ROWS,render_fn=frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata(r),sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),
        animation_key_map={row:row for row,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=TWEENS)
    parts=publish_rig_flipbook(r.target,ROWS,frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=parents)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


def _target(r):
    def render(out_dir,**opts):return render_robot(r,out_dir,**opts)
    return {'render':render,'actor_metadata':metadata(r)}


TARGETS={r.target:_target(r) for r in ROBOTS}
