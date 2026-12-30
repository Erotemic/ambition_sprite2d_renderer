"""What the robots that Garrett built have in common: the same black visor and
lights, dark limbs, rust-coloured fittings and a lit objective in the chest.

A robot gives its parts as a list of (name, piece, place, degrees, key) in
paint order. Its units are small: the floor is y = 0 and up is negative. ``K``
is the pixels of a unit. ``Robot`` makes the sheet and the portraits of it.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from ...authoring.part_scene import PartScene
from ...authoring.portrait import PortraitClip, write_portrait_sheet
from ...authoring.surface_gait import Gait
from ...authoring.toon_pen import Toon, oval
from ._precious_metals import publish

K, W = 2.5, 2.6
INK, COOL, WARM = (34, 26, 40), (70, 50, 100), (255, 248, 226)
LIMB, RUST = (72, 72, 94), (226, 104, 62)
GLASS, LIGHT, GLINT = (16, 14, 24), (40, 236, 250), (92, 92, 122)
MODULE, MODULE_L = (255, 190, 70), (255, 240, 180)


@dataclass(frozen=True)
class Piece:
    box: tuple[float, float, float, float]
    draw: Callable[[Toon], None]


def capsule(length, w, colour=LIMB):
    def draw(p):
        d = f'M 0,0 L {length},0'
        p.line(d, w+2*W*.8, INK)
        p.line(d, w, colour)
    return draw


def module(p, x, y):
    """The objective: a lit part in its socket."""
    p.fill(oval(x, y, 6), INK)
    p.fill(oval(x, y, 4.2), MODULE)
    p.fill(oval(x-1.2, y-1.3, 1.5), MODULE_L)


def turn(x, y, degrees):
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return x*c-y*s, x*s+y*c


def two_bones(a, b, one, two, side):
    """The middle joint and the end of a limb that reaches from `a` toward `b`."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    d = max(1e-6, math.hypot(dx, dy))
    r = min(max(d, abs(one-two)+.6), one+two-.15)
    ux, uy = dx/d, dy/d
    along = (one*one-two*two+r*r)/(2*r)
    off = side*math.sqrt(max(0., one*one-along*along))
    return (a[0]+ux*along-uy*off, a[1]+uy*along+ux*off), (a[0]+ux*r, a[1]+uy*r)


def heading(a, b):
    return math.degrees(math.atan2(b[1]-a[1], b[0]-a[0]))


def mirrored(parts):
    def flip(piece):
        def draw(p):
            p.out.append('<g transform="scale(-1,1)">')
            piece.draw(p)
            p.out.append('</g>')
        x0, y0, x1, y1 = piece.box
        return Piece((-x1, y0, -x0, y1), draw)
    return [(name, flip(piece), (-x, y), -deg, ('flip', key)) for name, piece, (x, y), deg, key in parts]


#: A turn: the head goes first. Each frame gives the body and then the head,
#: -1 for the side drawing to the left, 0 for the front and 1 for the right.
TURN = ((-1, -1), (-1, 0), (0, 0), (0, 0), (0, 1), (1, 1), (1, 1))


def turned(i, side, front, heads):
    """Frame `i` of the turn. ``heads`` names the parts that go with the head."""
    views = {1: side, -1: mirrored(side), 0: front}
    body, face = (views[k] for k in TURN[i])
    # The head is over the body, but under the near arm, as in the still drawings.
    split = next(k for k, part in enumerate(body) if part[0] in heads)
    parts = [q for q in body[:split] if q[0] not in heads]+[q for q in face if q[0] in heads]+[q for q in body[split:] if q[0] not in heads]
    # The views change from frame to frame, so no part here moves with another.
    return [('turn_'+name, *rest) for name, *rest in parts]


class Scene(PartScene):
    local_size = (300, 300)
    center = (150, 150)


def group(members, window, size):
    """One picture of some robots: (robot, row, frame, how far to the right)."""
    pen = Toon(INK, COOL, WARM)
    for robot, row, i, across in members:
        n = next(n for name, n, _ in robot.rows if name == row)
        for name, piece, (x, y), degrees, _ in robot.parts_of(row, i, n):
            inner = Toon(INK, COOL, WARM, name=robot.target+name)
            piece.draw(inner)
            pen.out += [f'<g transform="translate({x+across},{y}) rotate({degrees})">', *inner.out, '</g>']
    return pen.image(*window, size)


@dataclass(frozen=True)
class Robot:
    target: str
    rows: list
    frame_size: tuple[int, int]
    #: The pixel of the frame at the middle of the floor.
    origin: tuple[float, float]
    box: tuple[int, int, int, int]
    parents: dict
    parts_of: Callable
    metadata: dict
    #: Each portrait: the row, and its frames.
    portraits: dict
    run: Gait
    stroll: Gait
    #: What a portrait shows: x, y, width, height.
    window: tuple[float, float, float, float]

    def frame(self, row, i, n):
        c = Scene(SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=self.frame_size), subpixel=True)
        for name, piece, (x, y), degrees, key in self.parts_of(row, i, n):
            with c.part(name, at=(self.origin[0]+K*x, self.origin[1]+K*y), degrees=degrees, key=(name, key), parent=self.parents.get(name)):
                if not c.cached:
                    x0, y0, x1, y1 = piece.box
                    pen = Toon(INK, COOL, WARM)
                    piece.draw(pen)
                    size = round((x1-x0)*K*c.s), round((y1-y0)*K*c.s)
                    c.local.image.alpha_composite(pen.image(x0, y0, x1-x0, y1-y0, size), (round((c.center[0]+x0*K)*c.s), round((c.center[1]+y0*K)*c.s)))
        return c.finish()

    def render(self, out_dir, **opts):
        figure = SimpleNamespace(target=self.target, parents=self.parents, box=self.box)
        gait = Gait(stride=self.stroll.stride*K, stance=self.stroll.stance, lift=self.stroll.lift*K)
        return publish(figure, self.rows, self.frame, out_dir, self.metadata, frame_size=self.frame_size, gaits={'walk': gait, 'run': Gait(
            stride=self.run.stride*K, stance=self.run.stance, lift=self.run.lift*K)})

    def portrait(self, row, i):
        """The head and the shoulders, drawn at the size of a portrait."""
        return group([(self, row, i, 0.)], self.window, (self.window[2]*5, self.window[3]*5))

    def render_portraits(self, out_dir, **opts):
        clips = {name: PortraitClip(tuple(self.portrait(row, i) for i in frames), duration_ms=130 if name in ('speaking', 'glad') else 700) if len(frames) > 1 else PortraitClip.still(self.portrait(row, frames[0]))
                 for name, (row, frames) in self.portraits.items()}
        clips['still'] = PortraitClip.still(self.portrait('idle', 0))
        return write_portrait_sheet(self.target, clips, Path(out_dir), still_clip='still')

    def targets(self):
        return {self.target: {'render': self.render, 'render_portraits': self.render_portraits, 'actor_metadata': self.metadata}}


# Use Scout's row durations. Each robot uses the same attack windows.
PLAY_ROWS = [
    ('run', 16, 32), ('run_stop', 6, 40), ('dash_startup', 4, 50), ('dash', 6, 65),
    ('jump_squat', 5, 55), ('jump', 6, 95), ('double_jump', 7, 74), ('fall', 6, 95),
    ('land', 6, 72), ('land_hard', 8, 95), ('crouch_start', 5, 68), ('crouch', 6, 95), ('crouch_end', 5, 68),
    ('slash', 8, 75), ('jab', 6, 42), ('dash_attack', 7, 57),
    ('attack_side', 7, 44), ('attack_up', 7, 47), ('attack_down', 7, 40),
    ('air_neutral', 13, 28), ('air_forward', 14, 28), ('air_back', 14, 29), ('air_down', 7, 69), ('air_up', 8, 45),
    ('shield_raise', 5, 60), ('block', 6, 85), ('shield_release', 5, 60),
    ('spot_dodge', 7, 54), ('air_dodge', 7, 58), ('roll', 8, 58), ('roll_back', 8, 58), ('death', 8, 110),
    ('ledge_catch', 5, 62), ('ledge_grab', 6, 100), ('ledge_climb', 6, 92), ('ledge_getup', 6, 92),
    ('wall_grab', 6, 140), ('wall_climb', 8, 70), ('climb', 8, 100), ('swim', 8, 105), ('float_glide', 8, 82),
    ('chair_sit_down', 6, 100), ('chair_sit_idle', 12, 150), ('chair_stand_up', 6, 100),
    ('interact', 6, 90), ('pet', 16, 125), ('ride', 10, 80),
]
PLAY = {name for name, _, _ in PLAY_ROWS}


@dataclass(frozen=True)
class PlayerMotion:
    tool: str
    grip: float
    tip: float
    shoulder: float
    reach: float
    ankle: float
    gait: Gait
    hips: tuple[float, float]

    def pose(self, base, row, i, n):
        from dataclasses import replace
        s = i / (n - 1)
        t = i / n
        w = math.tau * t
        pulse = math.sin(math.pi*s)
        wave = math.sin(w)
        step = s*s*(3-2*s)
        a, h, r = self.ankle, self.shoulder, self.reach
        near, far = base.near_foot, base.far_foot
        eyes = replace(base.face, look=(.95, 0.))
        p = replace(base, face=eyes, aerial=-5+6*wave, sway=-5*wave)
        if row in ('run', 'dash'):
            feet = []
            for phase, x in zip((0., .5), self.hips):
                dx, lift = self.gait.foot_offset(t, phase)
                feet.append((x+dx, -a-lift, 2*lift))
            swing = r*.75*math.sin(w - math.pi*self.gait.stance)
            # Compress the legs at contact. Rise between the two steps.
            rise = -2.0 - 3.5*math.cos(2*w - math.tau*self.gait.stance)
            return replace(p, lean=12 if row == "run" else 19, up=rise,
                           near_foot=feet[0], far_foot=feet[1], near_hand=(-8+swing, -h+r*.57),
                           far_hand=(16-swing, -h+r*.48), aerial=-14+6*math.sin(2*w))
        if row == 'run_stop':
            return replace(p, lean=-13*(1-step), up=-4*pulse, far_foot=(12., -a, -15*pulse), near_hand=(-23., -h))
        if row in ('crouch', 'crouch_start', 'crouch_end', 'land', 'land_hard', 'jump_squat', 'dash_startup'):
            bend = {'crouch': .95+.05*wave, 'crouch_start': step, 'crouch_end': 1-step,
                    'dash_startup': step, 'jump_squat': step, 'land': pulse*.72}.get(row, pulse)
            return replace(p, up=-9*bend, lean=19*bend, nod=7*bend, near_hand=(-16., -26+9*bend), far_hand=(26., -22+5*bend))
        if row in ('jump', 'double_jump', 'fall', 'float_glide', 'swim'):
            lift = {'jump': 1-step, 'double_jump': pulse, 'fall': -.6, 'swim': wave}.get(row, 0.)
            return replace(p, lean=32 if row == 'swim' else 5+6*lift, nod=-12*lift,
                           near_foot=(-15., -a-6-4*wave, 32.), far_foot=(13., -a-6+4*wave, -14.),
                           near_hand=(-r, -h+lift*r*.8+wave*3), far_hand=(r+11, -h-lift*r*.7-wave*3))
        if (row.startswith(('attack_', 'air_')) and row != 'air_dodge') or row in ('jab', 'slash', 'dash_attack'):
            # Pull back, pass the target, then bring the tool to rest.
            angle = {'up': 14., 'down': 132., 'back': -90.}.get(row.split('_')[-1], 85.)
            swing = min(1., max(0., (s-.15)/.52))
            angle += 135*swing - 75 - 40*max(0., (s-.67)/.33)
            out = math.sin(math.radians(angle))
            rise = math.cos(math.radians(angle))
            air = row.startswith('air_')
            return replace(p, lean=9*pulse*out, nod=-13*rise, up=-3*pulse,
                           holds=self.tool, angle=angle+self.grip,
                           far_hand=(12+r*out*pulse, min(-h-r*rise*pulse+8*(1-pulse), self.tip*rise-6)),
                           near_hand=(-12-r*.6*out, -h+9),
                           near_foot=(-14., -a-8., 30.) if air else near,
                           far_foot=(12., -a-6., -15.) if air else far)
        if row in ('block', 'shield_raise', 'shield_release'):
            guard = {'shield_raise': step, 'shield_release': 1-step}.get(row, .94+.06*wave)
            return replace(p, lean=-7*guard, up=-5*guard, near_hand=(-14+18*guard, -27-(h-15)*guard),
                           far_hand=(20., -28-(h-20)*guard))
        if row in ('roll', 'roll_back', 'spot_dodge', 'air_dodge'):
            return replace(p, lean=(-24 if row in ('roll_back', 'spot_dodge') else 24)*pulse,
                           up=-10*pulse, nod=25*pulse, near_hand=(-10., -h), far_hand=(18., -h-5))
        if row == 'death':
            return replace(p, lean=33*step, nod=21*step, up=-11*step, aerial=24*step,
                           face=replace(eyes, lid=step), far_hand=(29., -11.), near_hand=(0., -13.))
        if row.startswith(('ledge_', 'wall_')) or row == 'climb':
            pull = {'ledge_grab': .08*wave, 'wall_grab': .08*wave, 'ledge_catch': 1-step,
                    'ledge_getup': step, 'ledge_climb': step}.get(row, wave)
            return replace(p, nod=-13, lean=6, up=2*pull, near_hand=(3., -h-r*.48+pull*12),
                           far_hand=(22., -h-r*.57-pull*12), near_foot=(3., -a-6+pull*6, 25.),
                           far_foot=(16., -a-6-pull*6, -10.))
        if row.startswith('chair_') or row == 'ride':
            sit = {'chair_sit_down': step, 'chair_stand_up': 1-step}.get(row, 1.)
            return replace(p, lean=8 if row == 'ride' else -4*sit, up=-7*sit+wave,
                           near_foot=(-6+14*sit, -a, -12*sit), far_foot=(8+8*sit, -a, -15*sit),
                           near_hand=(-12+14*sit, -24.), far_hand=(25., -30.))
        if row in ('pet', 'interact'):
            bend = (.82+.12*wave) if row == 'pet' else pulse*.5
            return replace(p, lean=26*bend, nod=16*bend, up=-9*bend, far_hand=(22+12*bend+4*wave, -h+9+24*bend))
        raise ValueError(row)
