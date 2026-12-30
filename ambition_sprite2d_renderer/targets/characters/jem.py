"""Jem: a robot that Garrett built before Scout, who collects and studies rocks.

Jem is flat cartoon art from the shared pen (``authoring.toon_pen``). The
family likeness is the maintainer's choice (2026-12-27): the black visor with
two upright lights is Scout's, on an older, squarer head with a separate jaw
and a bent wire aerial. Scout has no objective module. Jem has one, so the
round socket in Jem's chest is filled and lit.

Every piece is drawn about its own pivot in small units: the floor is y = 0
and the crown of the head is near y = -94.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.surface_gait import Gait
from ...authoring.toon_pen import box, oval, path, poly
from ._garrett_robots import PLAY, PLAY_ROWS, PlayerMotion, GLASS, GLINT, INK, K, LIGHT, LIMB, RUST, W, Piece, Robot, capsule, heading, module, turn, turned, two_bones
from ._precious_metals import clock, track

TARGET_NAME = 'jem'
FRAME_SIZE = (400, 360)
CX, FLOOR = 190., 344.
BODY_BOX = (round(CX-17*K), round(FLOOR-94*K), round(CX+17*K), round(FLOOR))
ROWS = [('idle', 32, 90), ('walk', 24, 45), ('turnaround', 7, 70), ('talk', 20, 80), ('talk_happy', 20, 80), ('notice', 12, 60),
        ('inspect', 40, 90), ('hammer', 24, 60), ('celebrate', 24, 60), ('concerned', 24, 90), ('forlorn', 32, 100), ('hit', 8, 60),
        ('front', 32, 90), ('idle_back', 32, 90)]
ROWS.extend(PLAY_ROWS)
MOTION = PlayerMotion('hammer', 0., 20., 44., 19., 8., Gait(22., .15625, 11.), (-5., 5.))
STROLL = Gait(stride=17., stance=.60, lift=4.6, swing='smoothstep_sine')

METAL, METAL_D = (176, 204, 220), (112, 144, 172)
CANVAS, CANVAS_D, WOOD = (206, 160, 98), (160, 112, 70), (176, 116, 70)
QUARTZ, GARNET, OCHRE = (196, 160, 226), (196, 62, 88), (222, 178, 92)


@dataclass(frozen=True)
class Face:
    #: Where the lights look, and how far the top of each is shut.
    look: tuple[float, float] = (.5, 0.)
    lid: float = 0.
    #: Below 0 the outer ends of the lights drop.
    brow: float = 0.
    glad: bool = False
    #: The lit bars of the voice, 0 to 3.
    voice: int = 0


@dataclass(frozen=True)
class Pose:
    up: float = 0.
    lean: float = 0.
    nod: float = 0.
    aerial: float = 0.
    face: Face = Face()
    #: Each ankle (x, y, degrees of the boot) and each wrist, from the middle of the floor.
    near_foot: tuple[float, float, float] = (-6., -8., 0.)
    far_foot: tuple[float, float, float] = (8., -8., 0.)
    near_hand: tuple[float, float] = (-13., -26.)
    far_hand: tuple[float, float] = (17., -27.)
    #: What the far hand holds, in front of the body, and the angle of it.
    holds: str = ''
    angle: float = 0.
    sway: float = 0.


def mitt(p):
    p.shape('M -3,-5 L 5,-5.4 Q 10,-5 10,-1.6 L 6,-.6 L 10,.8 Q 10,5 5,5.4 L -3,5 Z', METAL, ink=W*.95, shade=(0, 2), lit=0, dark=METAL_D)


def fist(p):
    """The back of the hand, with the fingers round what it holds."""
    p.shape('M -3,-5 L 4,-5.6 Q 9.6,-5 9.4,0 Q 9.6,5 4,5.6 L -3,5 Z', METAL, ink=W*.95, shade=(0, 2), lit=0, dark=METAL_D)
    p.line('M 5.4,-3 L 5.8,3', 1.5)


def boot(p):
    p.shape('M -8,8 L -7,0 Q -6,-3 -2,-3 L 3,-3 Q 13,0 14,8 Z', METAL, ink=W, shade=(0, 2.6), lit=0, dark=METAL_D)


def boot_front(p):
    p.shape('M -8,8 L -7,-1 Q -6,-4 0,-4 Q 6,-4 7,-1 L 8,8 Z', METAL, ink=W, shade=(0, 2.6), lit=0, dark=METAL_D)


TRUNK = 'M -11,-24 L 11,-24 Q 15,-23 14,-17 L 11,-2 Q 10,2 5,2 L -5,2 Q -10,2 -11,-2 L -14,-17 Q -15,-23 -11,-24 Z'


def trunk(back=False, front=False):
    def draw(p):
        p.shape(box(-5, -28, 7 if not (front or back) else 5, -21, 2), LIMB, ink=W*.9, shade=0, lit=0)
        p.shape(TRUNK, METAL, ink=W, shade=(-3.4, 3), lit=0, dark=METAL_D)
        strap = 'M 12,-22 Q 2,-10 -13,-5' if not back else 'M -12,-22 Q -2,-10 13,-5'
        p.line(strap, 5)
        p.line(strap, 2.2, CANVAS_D)
        if back:
            p.line(box(-6, -17, 6, -8, 1.4), 1.6)
        else:
            module(p, 5 if not front else 0, -14.5)
    return draw


def stone(p, x, y, r, colour, turn=0.):
    pts = [(x+r*k*math.cos(math.radians(turn+a)), y+r*k*math.sin(math.radians(turn+a))) for a, k in ((0, 1.), (55, .92), (120, 1.), (185, .86), (240, 1.02), (300, .9))]
    p.shape(poly(pts), colour, ink=W*.85, shade=(r*.3, r*.3), lit=0)


def satchel(p):
    """Open at the top, because it is too full."""
    stone(p, -4, -1, 4.6, GARNET, 20)
    p.shape(poly([(-.4, 2), (1, -7), (4, -10), (6.4, -6), (6.6, 2)]), QUARTZ, ink=W*.85, shade=(1.6, 0), lit=0)
    p.shape('M -9,1 L 9,1 L 8.4,12 Q 8,14.6 5,14.6 L -5,14.6 Q -8,14.6 -8.4,12 Z', CANVAS, ink=W, shade=(-2.4, 2), lit=0, dark=CANVAS_D)
    p.line('M -8.6,5.4 L 8.6,5.4', 1.5, CANVAS_D)


def hammer(p):
    """A rock hammer, held at the middle of its handle: a square face and a pick."""
    p.line('M 0,9 L 0,-15', 3.4+2*W*.8)
    p.line('M 0,9 L 0,-15', 3.4, WOOD)
    p.shape('M 8,-20 L 8,-12.5 L 2.6,-13.6 L -4,-13.6 Q -9,-13 -14,-9 Q -10,-18 -3,-19 L 2.6,-19 Z', LIMB, ink=W*.9, shade=0, lit=0)


def specimen(p):
    p.shape(poly([(-5, 3), (-6, -4), (-2, -11), (2, -6), (5, -9), (7, -1), (4, 4)]), QUARTZ, ink=W*.9, shade=(2.4, 1.4), lit=0)
    p.line('M -2,-11 L -1,0 M 2,-6 L 1.4,1', 1.3)


def aerial(p):
    p.line('M 0,2 L 0,-9 L -7,-17', 2.6+W*1.4)
    p.line('M 0,2 L 0,-9 L -7,-17', 2.2, METAL_D)
    p.shape(oval(-7.5, -18, 3.6), RUST, ink=W*.9, shade=0, lit=0)


def lights(p, face, places):
    """The two eyes. Each is an upright bar of light, which a lid cuts."""
    for x, w, side in places:
        x, y, h = x+face.look[0]*2.6, -26.2+face.look[1]*4, 7.2
        if face.glad:
            x += -2.2 if side > 0 else -.6
            p.line(f'M {x-3.6},{y+2.6} Q {x-3},{y-4} {x},{y-4} Q {x+3},{y-4} {x+3.6},{y+2.6}', 2.8, LIGHT)
            continue
        top, q, key = y-h+2*h*face.lid, face.brow*4.4*side, p._key()
        p.out.append(f'<clipPath id="{key}"><path d="{poly([(x-9, top-q*2), (x+9, top+q*2), (x+9, y+20), (x-9, y+20)])}"/></clipPath><g clip-path="url(#{key})">')
        p.fill(box(x-w, y-h, x+w, y+h, w*.95), LIGHT)
        p.out.append('</g>')


def voice(p, x, n):
    for i in range(3):
        p.line(f'M {x+i*5},-6.4 L {x+i*5+2},-6.4', 2.4, LIGHT if i < n else INK)


def head(face):
    def draw(p):
        p.shape('M -21,-13 L 22,-13 L 20,-2 Q 19,1 15,1 L -14,1 Q -18,1 -19,-2 Z', METAL_D, ink=W, shade=(0, 2.4), lit=0)
        voice(p, 4, face.voice)
        p.shape('M -21,-43 L 20,-43 Q 27,-43 27,-36 L 25.5,-14 Q 25,-10 20,-10 L -21,-10 Q -25,-10 -25.5,-14 L -28,-36 Q -28,-43 -21,-43 Z', METAL, ink=W, shade=(-4, 3.4), lit=0, dark=METAL_D)
        p.shape(oval(-18, -25, 5), RUST, ink=W*.9, shade=0, lit=0)
        p.shape('M -5,-38 L 19,-38 Q 24.5,-38 24.2,-33 L 23,-18.5 Q 22.6,-14.5 18.5,-14.5 L -4,-14.5 Q -9,-14.5 -9.2,-19 L -9.8,-33 Q -9.8,-38 -5,-38 Z', GLASS, ink=W*.8, shade=0, lit=0)
        p.line('M -4.6,-34.6 L 2,-34.6', 1.5, GLINT)
        lights(p, face, ((4.6, 3.3, 1), (16, 2.7, -1)))
    return draw


def head_end(face=None):
    """The head from the front, or from behind without a face."""
    def draw(p):
        for x in (-28, 28):
            p.shape(box(min(x, x*.88), -31, max(x, x*.88), -20, 1.6), RUST, ink=W*.9, shade=0, lit=0)
        p.shape('M -20,-13 L 20,-13 L 18.6,-2 Q 18,1 14,1 L -14,1 Q -18,1 -18.6,-2 Z', METAL_D, ink=W, shade=(0, 2.4), lit=0)
        p.shape('M -19,-43 L 19,-43 Q 26,-43 25.6,-36 L 24.4,-14 Q 24,-10 19,-10 L -19,-10 Q -24,-10 -24.4,-14 L -25.6,-36 Q -26,-43 -19,-43 Z', METAL, ink=W, shade=(-4, 3.4), lit=0, dark=METAL_D)
        if face is None:
            p.line(box(-13, -36, 13, -17, 3), 1.7)
            for x, y in ((-9.6, -32.6), (9.6, -32.6), (-9.6, -20.4), (9.6, -20.4)):
                p.fill(oval(x, y, 1.3), INK)
            return
        voice(p, -6, face.voice)
        p.shape(box(-18.5, -38, 18.5, -14.5, 5), GLASS, ink=W*.8, shade=0, lit=0)
        p.line('M -13.4,-34.6 L -7,-34.6', 1.5, GLINT)
        lights(p, replace(face, look=(0., face.look[1])), ((-7, 3.2, 1), (7, 3.2, -1)))
    return draw


UPPER, FORE, THIGH, SHIN = 9.5, 10., 9., 9.4
PIECES = {
    'far_upper': Piece((-6, -6, 17, 6), capsule(UPPER, 4.6)), 'far_fore': Piece((-6, -6, 17, 6), capsule(FORE, 4.6)), 'far_hand': Piece((-7, -9, 14, 9), mitt),
    'far_thigh': Piece((-6, -6, 17, 6), capsule(THIGH, 5.2)), 'far_shin': Piece((-6, -6, 17, 6), capsule(SHIN, 5.2)), 'far_boot': Piece((-11, -7, 18, 12), boot),
    'near_thigh': Piece((-6, -6, 17, 6), capsule(THIGH, 5.2)), 'near_shin': Piece((-6, -6, 17, 6), capsule(SHIN, 5.2)), 'near_boot': Piece((-11, -7, 18, 12), boot),
    'trunk': Piece((-19, -32, 19, 6), trunk()), 'satchel': Piece((-14, -14, 14, 19), satchel), 'aerial': Piece((-15, -26, 6, 6), aerial),
    'near_upper': Piece((-6, -6, 17, 6), capsule(UPPER, 4.6)), 'near_fore': Piece((-6, -6, 17, 6), capsule(FORE, 4.6)),
    'near_hand': Piece((-7, -9, 14, 9), mitt), 'far_fist': Piece((-7, -9, 14, 9), fist),
    'hammer': Piece((-18, -25, 13, 15), hammer), 'specimen': Piece((-10, -15, 11, 8), specimen),
    'front_trunk': Piece((-19, -32, 19, 6), trunk(front=True)), 'back_trunk': Piece((-19, -32, 19, 6), trunk(back=True)), 'end_boot': Piece((-12, -8, 12, 12), boot_front),
}
HEAD_BOX, END_BOX = (-32, -48, 31, 5), (-34, -48, 34, 5)
#: The parts that a part moves with.
PARENTS = {'far_fore': 'far_upper', 'far_hand': 'far_fore', 'far_shin': 'far_thigh', 'near_shin': 'near_thigh', 'near_fore': 'near_upper',
           'near_hand': 'near_fore', 'far_fist': 'far_fore', 'hammer': 'far_fore', 'specimen': 'far_fore', 'satchel': 'trunk', 'aerial': 'head',
           'head': 'trunk', 'far_upper': 'trunk', 'near_upper': 'trunk'}


def side_view(p: Pose):
    """The parts of the figure in paint order: name, piece, place, degrees, key."""
    out = []
    hips = (0., -24-p.up)
    at = lambda x, y: tuple(u+v for u, v in zip(hips, turn(x, y, p.lean)))
    put = lambda name, place, degrees=0., piece=None, key=None: out.append((name, piece or PIECES[name], place, degrees, key))

    def arm(which, shoulder, hand):
        elbow, wrist = two_bones(shoulder, hand, UPPER, FORE, 1.)
        a = heading(elbow, wrist)
        put(which+'_upper', shoulder, heading(shoulder, elbow))
        put(which+'_fore', elbow, a)
        if which == 'near' or not p.holds:
            put(which+'_hand', wrist, a)
        return wrist, a

    def leg(which, x, foot):
        hip = at(x, 0)
        knee, ankle = two_bones(hip, foot[:2], THIGH, SHIN, -1.)
        put(which+'_thigh', hip, heading(hip, knee))
        put(which+'_shin', knee, heading(knee, ankle))
        put(which+'_boot', ankle, foot[2])
    wrist, a = arm('far', at(9, -20), p.far_hand)
    leg('far', 5, p.far_foot)
    put('trunk', hips, p.lean)
    leg('near', -5, p.near_foot)
    put('satchel', at(-15, -5), p.lean*.4+p.sway)
    neck = at(1, -26)
    tilt = p.lean*.4+p.nod
    put('aerial', tuple(u+v for u, v in zip(neck, turn(-10, -42, tilt))), tilt+p.aerial)
    put('head', neck, tilt, Piece(HEAD_BOX, head(p.face)), p.face)
    if p.holds:
        # A thing in the hand is in front of the face, and the hand is round it.
        put(p.holds, tuple(u+v for u, v in zip(wrist, turn(11 if p.holds == 'specimen' else 4, 0, a))), p.angle)
        put('far_fist', wrist, a)
    arm('near', at(-9, -19), p.near_hand)
    return out


def end_view(p: Pose, back=False):
    """Jem from the front or from behind, standing."""
    out, hips = [], (0., -24-p.up)
    for s, name in ((-1, 'left'), (1, 'right')):
        out.append((f'{name}_leg', Piece((-6, -6, 26, 6), capsule(16+p.up, 5.2)), (5.6*s, hips[1]), 90., p.up))
        out.append((f'{name}_boot', PIECES['end_boot'], (6.4*s, -8.), 0., None))
    out.append(('end_trunk', PIECES['back_trunk' if back else 'front_trunk'], hips, 0., back))
    out.append(('end_satchel', PIECES['satchel'], ((13 if back else -13), hips[1]-5), p.sway, None))
    out.append(('end_aerial', PIECES['aerial'], (-9., hips[1]-68), p.nod+p.aerial, None))
    out.append(('end_head', Piece(END_BOX, head_end(None if back else p.face)), (0., hips[1]-26), p.nod, (back, p.face)))
    for s, name in ((-1, 'left'), (1, 'right')):
        a, b = (13.*s, hips[1]-19), (17.*s, hips[1]-10)
        out.append((f'{name}_upper', Piece((-6, -6, 16, 6), capsule(9., 4.6)), a, heading(a, b), None))
        out.append((f'{name}_fore', Piece((-6, -6, 17, 6), capsule(9., 4.6)), b, 92., None))
        out.append((f'{name}_hand', PIECES['near_hand'], (17.*s, hips[1]-1), 90., None))
    return out


def turning(i):
    return turned(i, side_view(Pose()), end_view(Pose()), ('head', 'aerial', 'end_head', 'end_aerial'))


# The acting.

def pose(row, i, n) -> Pose:
    if row in PLAY:
        return MOTION.pose(Pose(), row, i, n)
    t = clock(row, i, n)
    w = math.tau*t
    calm = Pose(up=.5*math.sin(w), nod=.8*math.sin(w-.8), aerial=3*math.sin(w-1.4), sway=1.4*math.sin(w-1.), near_hand=(-13., -26-.4*math.sin(w-.5)), far_hand=(17., -27-.4*math.sin(w-.5)))
    blink = .92
    if row in ('idle', 'front', 'idle_back'):
        # Jem looks at the ground a lot: that is where the rocks are.
        down = track(t, [(0, 0), (.42, 0), (.52, 1), (.80, 1), (.90, 0), (1, 0)])
        shut = blink if .20 < t < .24 or .84 < t < .88 else 0.
        return replace(calm, nod=calm.nod+7*down, aerial=calm.aerial+6*down, face=Face((.5+.3*round(down), .9*round(down)), lid=shut))
    if row == 'walk':
        feet = []
        for phase, x in ((0., -2.), (.5, 3.)):
            dx, lift = STROLL.foot_offset(t, phase)
            feet.append((x+dx, -8.-lift, 0. if lift < .2 else 12*math.cos(math.pi*((t+phase) % 1.))))
        swing = 7*math.sin(w)
        return Pose(up=-.6+.9*math.sin(2*w), lean=4, nod=-1.4*math.sin(2*w-1.), aerial=-6+5*math.sin(2*w-1.6), sway=5*math.sin(2*w-1.4),
                    near_foot=feet[0], far_foot=feet[1], near_hand=(-10+swing, -27-abs(swing)*.25), far_hand=(15-swing, -28-abs(swing)*.25), face=Face((.8, .1)))
    if row in ('talk', 'talk_happy'):
        happy = row == 'talk_happy'
        words = (1, 3, 2, 0, 2, 3, 1, 0, 3, 2)
        k = .5+.5*math.sin(2*w)
        return replace(calm, nod=(-3 if happy else 0)+3*math.sin(2*w), up=calm.up+(1.4*k if happy else 0), aerial=8*math.sin(2*w-1.), far_hand=(21+3*k, -38-5*k),
                       near_hand=(-17-2*k, -31-6*k) if happy else calm.near_hand, face=Face((.6, -.1), glad=happy and t > .5, voice=words[int(t*len(words)) % len(words)]))
    if row == 'notice':
        k = track(t, [(0, 0), (.25, -1), (.6, 1.2), (1, 1)])
        return replace(calm, up=2*max(k, -.8), lean=5*k, nod=-4*k, aerial=26*k, far_hand=(18+3*k, -28-6*max(0., k)), face=Face((.5+.5*max(0., k), -.2*k)))
    if row == 'inspect':
        # A stone comes up to the glass. Jem looks at it, turns it, and is pleased.
        k = track(t, [(0, 0), (.14, 1), (.86, 1), (1, 0)])
        roll = track(t, [(0, 0), (.36, 0), (.48, 70), (.62, 70), (.74, 0), (1, 0)])
        face = Face((1., .1), glad=True) if .66 < t < .84 else Face((1., .3), lid=.34 if .2 < t < .62 else 0.)
        return replace(calm, nod=calm.nod+4*k, aerial=calm.aerial+10*k, holds='specimen', angle=roll, far_hand=(17+10*k, -27-22*k), face=face)
    if row == 'hammer':
        # Two small taps. A geologist does not smash.
        a = track(t, [(0, 0), (.20, 1), (.30, -.15), (.36, 0), (.54, 1), (.64, -.15), (.72, 0), (1, 0)])
        return replace(calm, lean=9-5*a, nod=8-3*a, up=-1.6+1.2*a, aerial=9*a, sway=4*a, holds='hammer', angle=92-72*a, far_hand=(27+2*a, -31-24*a), near_hand=(-15-2*a, -28.), face=Face((.9, .8), lid=.2))
    if row == 'celebrate':
        k = abs(math.sin(2*w))
        lift = 9*k
        return Pose(up=lift, nod=-6+4*math.sin(2*w), aerial=-20*k, sway=10*math.sin(2*w), holds='specimen', angle=10*math.sin(2*w), near_hand=(-32, -54-lift-4*k), far_hand=(29, -56-lift-4*k),
                    near_foot=(-7-2*k, -8-.7*lift, 14*k), far_foot=(9+2*k, -8-.7*lift, -8*k), face=Face(glad=True))
    if row == 'concerned':
        return replace(calm, lean=-3, nod=4+1.4*math.sin(w), aerial=-24+calm.aerial, near_hand=(-1., -33.), far_hand=(9., -33.), face=Face((.4+.4*(1 if t > .5 else -1), .2), lid=.12, brow=-.45))
    if row == 'forlorn':
        return replace(calm, up=-1+.4*math.sin(w), lean=6, nod=13+.8*math.sin(w), aerial=-50+calm.aerial, near_hand=(-4., -24.), far_hand=(12., -25.), face=Face((.3, .75), lid=blink if .55 < t < .72 else .27, brow=-.62))
    if row == 'hit':
        k = math.sin(math.pi*t)
        return replace(calm, lean=-12*k, nod=-9*k, up=-1.5*k, aerial=30*k, sway=12*k, near_hand=(-19*k-10*(1-k), -34.), far_hand=(20., -36.), face=Face((.2, 0.), lid=.5, brow=.4))
    return calm


def parts_of(row, i, n):
    if row == 'turnaround':
        return turning(i)
    p = pose(row, i, n)
    return end_view(p, row == 'idle_back') if row in ('front', 'idle_back') else side_view(p)


TRAITS = ['machine', 'robot', 'story', 'family', 'peaceful', 'geologist']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Jem'},
    'body': {'body_plan': 'Humanoid', 'body_kind': 'Standard', 'mass_class': 'Medium', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': "A robot that Garrett built before Scout: a square pale head with Scout's black visor, a separate jaw, a bent aerial, a lit objective module in the chest and a satchel too full of stones.",
    'gameplay_description': 'Jem looks at the ground, taps rocks with a small hammer, holds a stone up to the visor, and talks about it. Jem does not fight.',
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.turnaround', 'turnaround'), ('interaction.talk', 'talk'),
        ('combat.notice', 'notice'), ('combat.hurt', 'hit'))}}


PORTRAITS = {'default': ('idle', (0, 7, 19, 27)), 'speaking': ('talk', range(0, 20, 2)), 'glad': ('talk_happy', range(10, 20, 2)), 'pleased': ('inspect', (28,)),
             'studying': ('inspect', (14, 18, 22)), 'worried': ('concerned', (3, 15)), 'sad': ('forlorn', (2, 10, 20, 28))}


ROBOT = Robot(TARGET_NAME, ROWS, FRAME_SIZE, (CX, FLOOR), BODY_BOX, PARENTS, parts_of, ACTOR_METADATA, PORTRAITS, MOTION.gait, STROLL, window=(-40, -124, 86, 92))
render, render_portraits, render_frame, portrait = ROBOT.render, ROBOT.render_portraits, ROBOT.frame, ROBOT.portrait
TARGETS = ROBOT.targets()
