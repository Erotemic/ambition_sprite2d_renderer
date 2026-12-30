"""Dill: a robot that Garrett built before Scout, who works in a pickle factory.

Dill and Jem have one maker, and must not look alike (the maintainer,
2026-12-27). Jem is small, pale and square. Dill is tall, green and round: a
barrel of a body, a domed head with one wide visor and round lights, and long
arms that reach the bottom of a vat. Dill's clothes are for work: a paper cap,
an apron and rubber gloves. The visor, the lights, the rust-coloured fittings
and the lit objective are Garrett's (``_garrett_robots``).

The floor is y = 0 and the top of the cap is near y = -122.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.surface_gait import Gait
from ...authoring.toon_pen import box, oval, path, poly
from ._garrett_robots import PLAY, PLAY_ROWS, PlayerMotion, GLASS, GLINT, INK, K, LIGHT, LIMB, RUST, W, Piece, Robot, capsule, heading, module, turn, turned, two_bones
from ._precious_metals import clock, track

TARGET_NAME = 'dill'
FRAME_SIZE = (440, 460)
CX, FLOOR = 205., 444.
BODY_BOX = (round(CX-20*K), round(FLOOR-116*K), round(CX+20*K), round(FLOOR))
ROWS = [('idle', 32, 90), ('walk', 28, 50), ('turnaround', 7, 70), ('talk', 20, 80), ('talk_happy', 20, 80), ('notice', 12, 60),
        ('inspect', 40, 90), ('stir', 32, 80), ('celebrate', 24, 60), ('concerned', 24, 90), ('forlorn', 32, 100), ('hit', 8, 60),
        ('front', 32, 90), ('idle_back', 32, 90)]
ROWS.extend(PLAY_ROWS)
MOTION = PlayerMotion('paddle', -180., 36., 59., 31., 9., Gait(21., .125, 11.), (-8., 7.))
STROLL = Gait(stride=20., stance=.62, lift=4.4, swing='smoothstep_sine')

GREEN, GREEN_D, BOOT, BOOT_D = (156, 188, 112), (100, 138, 84), (84, 104, 88), (58, 74, 68)
RUST_D = (170, 70, 48)
PAPER, PAPER_D, APRON, APRON_D = (252, 246, 230), (214, 200, 190), (246, 232, 204), (212, 184, 156)
JAR, JAR_L, PICKLE, WOOD = (188, 220, 190), (232, 246, 226), (96, 142, 62), (176, 116, 70)


@dataclass(frozen=True)
class Face:
    look: tuple[float, float] = (.5, 0.)
    lid: float = 0.
    brow: float = 0.
    glad: bool = False
    voice: int = 0


@dataclass(frozen=True)
class Pose:
    up: float = 0.
    lean: float = 0.
    nod: float = 0.
    aerial: float = 0.
    face: Face = Face()
    near_foot: tuple[float, float, float] = (-9., -9., 0.)
    far_foot: tuple[float, float, float] = (8., -9., 0.)
    near_hand: tuple[float, float] = (-20., -28.)
    far_hand: tuple[float, float] = (25., -29.)
    #: What the far hand holds, in front of the body, and the angle of it.
    holds: str = ''
    angle: float = 0.
    sway: float = 0.


def glove(p):
    """A rubber glove with a thumb and two broad fingers."""
    p.shape('M -5,-6.4 L 0,-5 L 7,-6.6 Q 13,-6.6 13,-2.6 Q 13,-.4 9,-.4 Q 14,.4 13,3.4 Q 12,6.6 6,6.2 L 0,5 L -5,6.4 Z', RUST, ink=W, shade=(0, 2.4), lit=0, dark=RUST_D)
    p.line('M 1.6,5.4 Q 5,9.4 8.6,8.6', 3.6+2*W*.8)
    p.line('M 1.6,5.4 Q 5,9.4 8.6,8.6', 3.6, RUST)


def gripping(p):
    """The back of the glove, with the fingers round what it holds."""
    p.shape('M -5,-6.4 L 0,-5 L 6,-6.8 Q 12.6,-6 12.4,0 Q 12.6,6 6,6.8 L 0,5 L -5,6.4 Z', RUST, ink=W, shade=(0, 2.4), lit=0, dark=RUST_D)
    p.line('M 7.6,-3.6 L 8,-1 M 7.6,3.6 L 8,1.2', 1.5)


def boot(p):
    p.shape('M -9,9 L -9,-4 Q -8,-7 -3,-7 L 3,-7 Q 7,-7 7,-3 Q 15,-1 16,9 Z', BOOT, ink=W, shade=(0, 3), lit=0, dark=BOOT_D)


def boot_front(p):
    p.shape('M -8.6,9 L -8,-3 Q -8,-7 0,-7 Q 8,-7 8,-3 L 8.6,9 Z', BOOT, ink=W, shade=(0, 3), lit=0, dark=BOOT_D)


BARREL = 'M -11,-47 Q 0,-51 11,-47 Q 21,-38 21,-22 Q 20,-6 11,1 Q 0,5 -11,1 Q -20,-6 -21,-22 Q -21,-38 -11,-47 Z'


def barrel(view='side'):
    def draw(p):
        p.shape(box(-8, -54, 8, -44, 2), LIMB, ink=W*.9, shade=0, lit=0)

        def bands():
            for y in (-40, -5):
                p.line(f'M -24,{y} Q 0,{y+6} 24,{y}', 1.8, GREEN_D)
            if view == 'back':
                p.line('M -24,-20 Q 0,-13 24,-20', 6, APRON)
        p.shape(BARREL, GREEN, ink=W, shade=(-4.4, 3.4), lit=0, dark=GREEN_D, marks=bands)
        if view == 'back':
            # The bow of the apron.
            for s in (-1, 1):
                p.shape(f'M 0,-16 Q {7*s},-23 {11*s},-17 Q {9*s},-10 0,-16 Z', APRON, ink=W*.8, shade=0, lit=0)
            return
        module(p, 7 if view == 'side' else 0, -36)
    return draw


def apron(front=False):
    """It hangs from the waist, and a pocket holds the tongs."""
    def draw(p):
        d = 'M -12,-24 Q 6,-19 21,-25 Q 23,-8 18,8 Q 6,13 -8,9 Q -13,-6 -12,-24 Z' if not front else 'M -20,-25 Q 0,-19 20,-25 Q 21,-8 16,9 Q 0,13 -16,9 Q -21,-8 -20,-25 Z'
        p.shape(d, APRON, ink=W, shade=(-3, 2.6), lit=0, dark=APRON_D)
        x = 4 if not front else 0
        p.line(f'M {x-6},-9 L {x+8},-9.4 L {x+7},1 L {x-5},1.4 Z', 1.5, APRON_D)
        p.line(f'M {x+1},-8 Q {x-.6},-13 {x+2.4},-17', 5+W)
        p.line(f'M {x+1},-8 Q {x-.6},-13 {x+2.4},-17', 4.4, PICKLE)
    return draw


def cap(p, side=True):
    """A folded paper cap."""
    d = 'M -17,2 Q 0,-3 17,0 L 14,-10 Q 0,-15 -13,-9 Z' if side else 'M -16,1 Q 0,-3 16,1 L 12,-10 Q 0,-14 -12,-10 Z'
    p.shape(d, PAPER, ink=W, shade=(-2.6, 1.6), lit=0, dark=PAPER_D)
    p.line('M -14.6,-3.4 Q 0,-8 15,-5' if side else 'M -14,-4 Q 0,-8 14,-4', 1.4, PAPER_D)


def jar(p):
    """A jar of pickles, held at its base."""
    def inside():
        for x, a in ((-3.6, -8), (3.4, 9)):
            p.fill(oval(x, -10, 3.3, 8.4), PICKLE, turn=f' transform="rotate({a} {x} -10)"')
    p.shape(box(-8.4, -21, 8.4, 3, 3.4), JAR, ink=W, shade=0, lit=0, marks=inside)
    p.line('M -5.6,-16 L -5.6,-8', 1.6, JAR_L)
    p.shape(box(-7.6, -26, 7.6, -20, 1.6), RUST, ink=W*.9, shade=0, lit=0)


def paddle(p):
    """For a vat. It is held near the top of the handle."""
    p.line('M 0,-12 L 0,24', 3.6+2*W*.8)
    p.shape(box(-5, 20, 5, 36, 3.4), WOOD, ink=W, shade=(1.8, 0), lit=0)
    p.line('M 0,-12 L 0,24', 3.6, WOOD)


def aerial(p):
    p.line('M 0,2 L -3,-7', 2.6+W*1.4)
    p.line('M 0,2 L -3,-7', 2.2, GREEN_D)
    p.shape(oval(-3.6, -9.4, 3.4), RUST, ink=W*.9, shade=0, lit=0)


def lights(p, face, places):
    """Round lights. A lid cuts the top of each."""
    for x, r, side in places:
        x, y = x+face.look[0]*3., -16.4+face.look[1]*2.6
        if face.glad:
            x -= 1.5
            p.line(f'M {x-3.2},{y+2.4} Q {x-2.8},{y-3.6} {x},{y-3.6} Q {x+2.8},{y-3.6} {x+3.2},{y+2.4}', 2.5, LIGHT)
            continue
        top, q, key = y-r+2*r*face.lid, face.brow*3.6*side, p._key()
        p.out.append(f'<clipPath id="{key}"><path d="{poly([(x-9, top-q*2), (x+9, top+q*2), (x+9, y+20), (x-9, y+20)])}"/></clipPath><g clip-path="url(#{key})">')
        p.fill(oval(x, y, r, 4.7), LIGHT)
        p.out.append('</g>')


def voice(p, x, n):
    for i in range(3):
        p.line(f'M {x+i*4.6},-4.6 L {x+i*4.6+1.8},-4.6', 2.3, LIGHT if i < n else INK)


DOME = 'M -19,1 Q -22,-10 -19,-20 Q -14,-32 0,-32 Q 14,-32 19,-20 Q 22,-10 19,1 Q 0,5 -19,1 Z'


def head(face):
    def draw(p):
        p.shape(DOME, GREEN, ink=W, shade=(-3.6, 3), lit=0, dark=GREEN_D)
        # The visor goes round the front of the dome.
        p.shape('M -9,-24 Q 8,-26.6 19,-24 Q 22,-17 20.6,-10 Q 8,-7.4 -9,-9.4 Q -12.4,-10 -12.4,-16.6 Q -12.4,-23.4 -9,-24 Z', GLASS, ink=W*.8, shade=0, lit=0)
        p.line('M -8,-21.4 L -3.4,-21.9', 1.4, GLINT)
        voice(p, 4, face.voice)
        p.shape(oval(-15.6, -15, 3.8), RUST, ink=W*.85, shade=0, lit=0)
        lights(p, face, ((.6, 4.5, 1), (12, 3.5, -1)))
        p.out.append('<g transform="translate(-1,-28.6) rotate(-5)">')
        cap(p)
        p.out.append('</g>')
    return draw


def head_end(face=None):
    def draw(p):
        for s in (-1, 1):
            p.shape(oval(20*s, -15, 3.2, 4.6), RUST, ink=W*.85, shade=0, lit=0)
        p.shape(DOME, GREEN, ink=W, shade=(-3.6, 3), lit=0, dark=GREEN_D)
        if face is None:
            p.line(box(-9, -17, 9, -5, 2.4), 1.6)
        else:
            p.shape('M -15.6,-24 Q 0,-26.6 15.6,-24 Q 18.6,-17 16.4,-10 Q 0,-7.4 -16.4,-10 Q -18.6,-17 -15.6,-24 Z', GLASS, ink=W*.8, shade=0, lit=0)
            p.line('M -12.4,-21.4 L -7.6,-22', 1.4, GLINT)
            voice(p, -5.4, face.voice)
            lights(p, replace(face, look=(0., face.look[1])), ((-6.6, 4.4, 1), (6.6, 4.4, -1)))
        p.out.append('<g transform="translate(0,-28.8)">')
        cap(p, side=False)
        p.out.append('</g>')
    return draw


UPPER, FORE, THIGH, SHIN = 17., 17., 8., 8.6
LONG, SHORT = (-7, -7, 25, 7), (-7, -7, 17, 7)
HAND_BOX, HEAD_BOX, END_BOX = (-9, -11, 18, 14), (-25, -45, 26, 8), (-27, -45, 27, 8)
PIECES = {
    'far_upper': Piece(LONG, capsule(UPPER, 5.)), 'far_fore': Piece(LONG, capsule(FORE, 5.)), 'far_hand': Piece(HAND_BOX, glove), 'far_grip': Piece(HAND_BOX, gripping),
    'near_upper': Piece(LONG, capsule(UPPER, 5.)), 'near_fore': Piece(LONG, capsule(FORE, 5.)), 'near_hand': Piece(HAND_BOX, glove),
    'far_thigh': Piece(SHORT, capsule(THIGH, 6.)), 'far_shin': Piece(SHORT, capsule(SHIN, 6.)), 'far_boot': Piece((-12, -11, 20, 13), boot),
    'near_thigh': Piece(SHORT, capsule(THIGH, 6.)), 'near_shin': Piece(SHORT, capsule(SHIN, 6.)), 'near_boot': Piece((-12, -11, 20, 13), boot),
    'barrel': Piece((-25, -58, 25, 8), barrel()), 'apron': Piece((-17, -30, 27, 16), apron()), 'aerial': Piece((-11, -17, 6, 6), aerial),
    'jar': Piece((-12, -30, 12, 7), jar), 'paddle': Piece((-9, -17, 9, 40), paddle),
    'front_barrel': Piece((-25, -58, 25, 8), barrel('front')), 'back_barrel': Piece((-25, -58, 25, 8), barrel('back')),
    'front_apron': Piece((-25, -30, 25, 16), apron(True)), 'end_boot': Piece((-12, -11, 12, 13), boot_front),
}
#: The parts that a part moves with.
PARENTS = {'far_upper': 'barrel', 'far_fore': 'far_upper', 'far_hand': 'far_fore', 'far_grip': 'far_fore', 'jar': 'far_fore', 'paddle': 'far_fore',
           'near_upper': 'barrel', 'near_fore': 'near_upper', 'near_hand': 'near_fore', 'far_shin': 'far_thigh', 'near_shin': 'near_thigh',
           'apron': 'barrel', 'head': 'barrel', 'aerial': 'head'}
HIPS = -23.


def side_view(p: Pose):
    """The parts of the figure in paint order: name, piece, place, degrees, key."""
    out = []
    hips = (0., HIPS-p.up)
    at = lambda x, y: tuple(u+v for u, v in zip(hips, turn(x, y, p.lean)))
    put = lambda name, place, degrees=0., piece=None, key=None: out.append((name, piece or PIECES[name], place, degrees, key))

    def arm(which, shoulder, hand):
        elbow, wrist = two_bones(shoulder, hand, UPPER, FORE, 1. if which == 'near' else -1. if p.holds == 'jar' else 1.)
        a = heading(elbow, wrist)
        put(which+'_upper', shoulder, heading(shoulder, elbow))
        put(which+'_fore', elbow, a)
        if which == 'near' or not p.holds:
            put(which+'_hand', wrist, a)
        return wrist, a

    def leg(which, x, foot):
        hip = at(x, -1)
        knee, ankle = two_bones(hip, foot[:2], THIGH, SHIN, -1.)
        put(which+'_thigh', hip, heading(hip, knee))
        put(which+'_shin', knee, heading(knee, ankle))
        put(which+'_boot', ankle, foot[2])
    wrist, a = arm('far', at(15, -36), p.far_hand)
    leg('far', 7, p.far_foot)
    leg('near', -8, p.near_foot)
    put('barrel', hips, p.lean)
    put('apron', hips, p.lean*.5+p.sway)
    neck = at(1, -50)
    tilt = p.lean*.4+p.nod
    put('aerial', tuple(u+v for u, v in zip(neck, turn(-15, -20, tilt))), tilt+p.aerial-18)
    put('head', neck, tilt, Piece(HEAD_BOX, head(p.face)), p.face)
    if p.holds:
        # A thing in the hand is in front of the body, and the hand is round it.
        put(p.holds, tuple(u+v for u, v in zip(wrist, turn(6, 0, a))), p.angle)
        put('far_grip', wrist, a)
    arm('near', at(-14, -35), p.near_hand)
    return out


def end_view(p: Pose, back=False):
    """Dill from the front or from behind, standing."""
    out, hips = [], (0., HIPS-p.up)
    for s, name in ((-1, 'left'), (1, 'right')):
        out.append((f'{name}_leg', Piece((-7, -7, 27, 7), capsule(14+p.up, 6.)), (8.*s, hips[1]), 90., p.up))
        out.append((f'{name}_boot', PIECES['end_boot'], (9.*s, -9.), 0., None))
    out.append(('end_barrel', PIECES['back_barrel' if back else 'front_barrel'], hips, 0., back))
    if not back:
        out.append(('end_apron', PIECES['front_apron'], hips, p.sway*.6, None))
    out.append(('end_aerial', PIECES['aerial'], (-16., hips[1]-69), p.nod+p.aerial-18, None))
    out.append(('end_head', Piece(END_BOX, head_end(None if back else p.face)), (0., hips[1]-50), p.nod, (back, p.face)))
    for s, name in ((-1, 'left'), (1, 'right')):
        a, b = (17.*s, hips[1]-36), (25.*s, hips[1]-21)
        out.append((f'{name}_upper', PIECES['near_upper'], a, heading(a, b), None))
        out.append((f'{name}_fore', PIECES['near_fore'], b, 92., None))
        out.append((f'{name}_hand', PIECES['near_hand'], (24.6*s, hips[1]-5), 90., None))
    return out


def turning(i):
    return turned(i, side_view(Pose()), end_view(Pose()), ('head', 'aerial', 'end_head', 'end_aerial'))


# The acting. Dill is large, slow and pleased to see you.

def pose(row, i, n) -> Pose:
    if row in PLAY:
        return MOTION.pose(Pose(), row, i, n)
    t = clock(row, i, n)
    w = math.tau*t
    calm = Pose(up=.6*math.sin(w), nod=1.2*math.sin(w-.8), aerial=4*math.sin(w-1.4), sway=1.2*math.sin(w-1.), near_hand=(-20., -28-.6*math.sin(w-.5)), far_hand=(25., -29-.6*math.sin(w-.5)))
    if row in ('idle', 'front', 'idle_back'):
        # A look at you, and a slow rock from side to side.
        shut = .92 if .30 < t < .34 or .38 < t < .41 else 0.
        return replace(calm, lean=1.6*math.sin(w), face=Face((.5+.4*round(math.sin(w)), 0.), lid=shut))
    if row == 'walk':
        feet = []
        for phase, x in ((0., -4.), (.5, 3.)):
            dx, lift = STROLL.foot_offset(t, phase)
            feet.append((x+dx, -9.-lift, 0. if lift < .2 else 10*math.cos(math.pi*((t+phase) % 1.))))
        swing = 9*math.sin(w)
        return Pose(up=-.8+1.2*math.sin(2*w), lean=2+2.4*math.sin(w), nod=-1.6*math.sin(w-.6), aerial=-5+6*math.sin(2*w-1.6), sway=4*math.sin(2*w-1.4),
                    near_foot=feet[0], far_foot=feet[1], near_hand=(-15+swing, -28-abs(swing)*.2), far_hand=(21-swing, -29-abs(swing)*.2), face=Face((.8, 0.)))
    if row in ('talk', 'talk_happy'):
        happy = row == 'talk_happy'
        words = (2, 3, 1, 3, 2, 0, 3, 2, 3, 0)
        k = .5+.5*math.sin(2*w)
        return replace(calm, nod=4*math.sin(2*w), lean=(2.4 if happy else 1.)*math.sin(w), up=calm.up+(1.6*k if happy else 0), aerial=10*math.sin(2*w-1.), far_hand=(34+4*k, -48-9*k),
                       near_hand=(-32-3*k, -48-9*k) if happy else calm.near_hand, face=Face((.6, -.1), glad=happy and t > .4, voice=words[int(t*len(words)) % len(words)]))
    if row == 'notice':
        k = track(t, [(0, 0), (.25, -1), (.6, 1.2), (1, 1)])
        return replace(calm, up=2*max(k, -.8), lean=4*k, nod=-4*k, aerial=30*k, far_hand=(26+6*k, -30-20*max(0., k)), face=Face((.5+.5*max(0., k), -.1*k)))
    if row == 'inspect':
        # A jar goes up to the light, and passes.
        k = track(t, [(0, 0), (.16, 1), (.86, 1), (1, 0)])
        tip = track(t, [(0, 0), (.30, 0), (.42, 24), (.54, -18), (.64, 0), (1, 0)])
        face = Face((1., -.4), glad=True) if .66 < t < .84 else Face((1., -.4*k), lid=.3 if .24 < t < .62 else 0.)
        return replace(calm, nod=calm.nod-4*k, aerial=calm.aerial+12*k, holds='jar', angle=tip, far_hand=(25+10*k, -32-30*k), face=face)
    if row == 'stir':
        x, y = math.cos(w), math.sin(w)
        return replace(calm, lean=4+2.4*x, nod=5+1.4*math.sin(w-.6), sway=2.4*x, holds='paddle', angle=-15*x, far_hand=(33+5*x, -46+2.4*y), near_hand=(-19., -31.), face=Face((.9, .7), glad=.70 < t < .86))
    if row == 'celebrate':
        k = abs(math.sin(2*w))
        lift = 7*k
        return Pose(up=lift, lean=5*math.sin(2*w), nod=-3+4*math.sin(2*w), aerial=-24*k, sway=8*math.sin(2*w), near_hand=(-37, -84-lift-5*k), far_hand=(39, -84-lift-5*k),
                    near_foot=(-10-2*k, -9-.7*lift, 10*k), far_foot=(9+2*k, -9-.7*lift, -6*k), face=Face(glad=True))
    if row == 'concerned':
        return replace(calm, lean=-2, nod=4+1.6*math.sin(w), aerial=-26+calm.aerial, near_hand=(5., -46.), far_hand=(17., -46.), face=Face((.4+.4*(1 if t > .5 else -1), .1), lid=.10, brow=-.45))
    if row == 'forlorn':
        return replace(calm, up=-1.4+.4*math.sin(w), lean=6, nod=11+.8*math.sin(w), aerial=-54+calm.aerial, near_hand=(-9., -26.), far_hand=(20., -27.), face=Face((.3, .6), lid=.92 if .55 < t < .72 else .22, brow=-.62))
    if row == 'hit':
        k = math.sin(math.pi*t)
        return replace(calm, lean=-10*k, nod=-9*k, up=-1.5*k, aerial=30*k, sway=10*k, near_hand=(-32*k-20*(1-k), -44.), far_hand=(33., -44.), face=Face((.2, 0.), lid=.45, brow=.4))
    return calm


def parts_of(row, i, n):
    if row == 'turnaround':
        return turning(i)
    p = pose(row, i, n)
    return end_view(p, row == 'idle_back') if row in ('front', 'idle_back') else side_view(p)


TRAITS = ['machine', 'robot', 'story', 'family', 'peaceful', 'food']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Dill'},
    'body': {'body_plan': 'Humanoid', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': 'A robot that Garrett built before Scout: a tall round green barrel with a domed head, a wide black visor with two round lights, long arms in rubber gloves, a paper cap, an apron and a lit objective module.',
    'gameplay_description': 'Dill stirs a vat, holds a jar up to the light, waves both arms and talks a lot. Dill does not fight.',
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.turnaround', 'turnaround'), ('interaction.talk', 'talk'),
        ('combat.notice', 'notice'), ('combat.hurt', 'hit'))}}
PORTRAITS = {'default': ('idle', (0, 6, 10, 24)), 'speaking': ('talk', range(0, 20, 2)), 'glad': ('talk_happy', range(8, 20, 2)), 'pleased': ('inspect', (28,)),
             'studying': ('inspect', (12, 17, 22)), 'worried': ('concerned', (3, 15)), 'sad': ('forlorn', (2, 10, 20, 28))}

ROBOT = Robot(TARGET_NAME, ROWS, FRAME_SIZE, (CX, FLOOR), BODY_BOX, PARENTS, parts_of, ACTOR_METADATA, PORTRAITS, MOTION.gait, STROLL, window=(-42, -132, 88, 92))
render, render_portraits, render_frame, portrait = ROBOT.render, ROBOT.render_portraits, ROBOT.frame, ROBOT.portrait
TARGETS = ROBOT.targets()
