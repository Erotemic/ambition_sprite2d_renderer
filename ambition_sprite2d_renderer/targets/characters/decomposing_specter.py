"""The Decomposing Specter: a bellhop of Hylbert's Hotel (the Math dimension)
whose spectrum comes apart. One side of him is flesh, with a sleeve, a
trouser leg, a boot and a ring of keys. The other side is ectoplasm: a ghostly
arm, and a leg that runs out along the floor as a flame.

``_specter_parts`` paints each part in code, about its joint. This module puts
the parts on the joints of a ``Pose``. The design follows Jon's two concept
sheets (2026-10-31).

The GHOST arm does the Spectral Claw: light gathers in the hand (the tell),
then the claws come over his head and down. In death he falls on his hands,
his parts turn to ectoplasm and drift off, and his modes leave: the low mode is
round and slow, the high mode is thin and fast, and the null mode is two
eyes that stay.

He is not symmetric, so the ``~mirrored`` rows are painted for a body that
faces left: there his ghost side is near the viewer. No drop shadow.
"""
from __future__ import annotations

from dataclasses import dataclass, fields, replace
import math
from pathlib import Path
import sys
from typing import List, Tuple

from PIL import Image, ImageOps

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_ink import faded
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, frame_phase, rotate_point, sample_pose_keys, smoothstep, sub
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from . import _specter_parts as art
from ._specter_parts import FLESH, GHOST, U

Point = Tuple[float, float]

TARGET_NAME = 'decomposing_specter'
FRAME_SIZE = (440, 300)
CX, GROUND = 200., 264.
#: The middle of his body and the floor, in figure units.
MIDDLE, FLOOR = 760., 1285.
BODY_BOX = (156, 84, 245, 265)

#: (row, frames, ms). ``attack_side`` lasts as long as the move `spectral_claw`.
BASE_ROWS: List[Tuple[str, int, int]] = [
    ('idle', 8, 130), ('walk', 8, 110), ('notice', 6, 80), ('dash', 6, 70), ('fall', 4, 100),
    ('attack_side', 16, 60), ('hurt', 4, 75), ('death', 18, 80),
]
MIRROR_OF = {f'{row}~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{row}~mirrored', n, ms) for row, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'fall'}
#: Frames of ``attack_side`` in which the claws hurt.
ACTIVE = (8, 11)
SHAMBLE = Gait(stride=250., stance=.62, lift=46.)

Angles = Tuple[float, float, float]
#: The height of a wrist over a palm on the floor, and the length of the claws.
PALM, CLAWS = 70., 270.


@dataclass(frozen=True)
class Pose:
    """Figure units and degrees. A limb angle is the turn forward from straight
    down of its upper part, its lower part and its hand, each on its own. A foot
    is (forward of the hips, off the floor, toe up)."""

    hip: Point = (0., 0.)
    lean: float = 0.
    head: float = 0.
    shut: float = .45
    flesh_arm: Angles = (-30., -6., 6.)
    ghost_arm: Angles = (2., 46., 16.)
    flesh_foot: Angles = (-60., 0., 0.)
    ghost_foot: Angles = (120., 0., 0.)
    flesh_curl: float = 14.
    ghost_curl: float = 14.
    spread: float = 4.
    sway: float = 0.
    stream: float = 0.
    charge: float = 0.


@dataclass(frozen=True)
class Key:
    at: float
    pose: Pose
    ease: str = 'smooth'


def _mix(a, b, t):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * t for x, y in zip(a, b))
    return a + (b - a) * t


def _blend(a: Key, b: Key, t: float) -> Key:
    return Key(b.at, Pose(**{f.name: _mix(getattr(a.pose, f.name), getattr(b.pose, f.name), t) for f in fields(Pose)}))


STAND = Pose(hip=(0., 44.))
COILED = replace(STAND, hip=(-40., 96.), lean=-12., head=6., shut=.8, flesh_arm=(-52., -20., 0.), ghost_arm=(-30., -70., -40.),
                 ghost_curl=30., sway=-20., charge=.35)
#: The tell: he stands up off his haunches, the claw high behind his cap.
RAISED = replace(STAND, hip=(-46., 30.), lean=-30., head=14., shut=0., flesh_arm=(-34., 24., 30.), ghost_arm=(150., 196., 176.),
                 flesh_foot=(-90., 0., 0.), ghost_foot=(150., 0., 0.), ghost_curl=-4., spread=12., sway=-46., stream=.5, charge=1.)
STRUCK = replace(STAND, hip=(70., 90.), lean=12., head=-6., shut=0., flesh_arm=(-78., -64., -50.), ghost_arm=(84., 66., 52.),
                 flesh_foot=(-190., 0., 24.), ghost_foot=(220., 0., 0.), ghost_curl=6., spread=12., sway=-90., stream=1., charge=.8)
#: Spent: the claw drags on the floor and his head hangs. The player hits him here.
SPENT = replace(STAND, hip=(74., 150.), lean=24., head=16., shut=.3, flesh_arm=(-30., 10., 20.), ghost_arm=(30., 12., 30.),
                flesh_foot=(-190., 0., 20.), ghost_foot=(220., 0., 0.), ghost_curl=24., sway=20.)
FALLEN = replace(STAND, hip=(-30., 330.), lean=30., head=-24., shut=.1, flesh_arm=(52., 30., 74.), ghost_arm=(48., 22., 74.),
                 flesh_foot=(-250., 0., 40.), ghost_foot=(-60., 0., 0.), flesh_curl=4., ghost_curl=4., spread=8.)

CLIPS = {
    'notice': (Key(0., STAND), Key(.35, replace(STAND, hip=(-14., 70.), lean=8., head=12., shut=1.)),
               Key(.75, replace(STAND, hip=(-10., 6.), lean=-20., head=-8., shut=0., flesh_arm=(-50., -10., 10.), ghost_arm=(-6., 66., 40.),
                                spread=12., stream=.8, sway=-20.), 'out'),
               Key(1., replace(STAND, hip=(0., 24.), lean=-10., head=0., shut=0., flesh_arm=(-40., 0., 10.), ghost_arm=(8., 60., 30.),
                               spread=10., stream=.5))),
    'attack_side': (Key(0., STAND), Key(3 / 15, COILED), Key(5 / 15, RAISED, 'out'), Key(7 / 15, replace(RAISED, lean=-34., hip=(-58., 36.))),
                    Key(8 / 15, _blend(Key(0., RAISED), Key(1., STRUCK), .6).pose, 'linear'), Key(9 / 15, STRUCK, 'out'),
                    Key(11 / 15, SPENT), Key(13 / 15, replace(SPENT, hip=(66., 140.))), Key(1., STAND)),
    'hurt': (Key(0., replace(STAND, hip=(-50., 40.), lean=-34., head=-20., shut=0., flesh_arm=(40., 70., 80.), ghost_arm=(60., 100., 120.),
                             sway=70., spread=12., stream=-.4)),
             Key(1., replace(STAND, lean=-6.))),
    'death': (Key(0., replace(STAND, lean=-18., head=-16., shut=0., hip=(-30., 50.))), Key(.14, replace(STAND, lean=10., head=20., hip=(0., 150.), flesh_arm=(10., 30., 50.))),
              Key(.32, FALLEN, 'in_quad'), Key(1., FALLEN)),
}


def _loop(row: str, t: float) -> Pose:
    s, c = math.sin(math.tau * t), math.cos(math.tau * t)
    if row == 'idle':
        # He sags and catches himself, and his jaw works.
        return replace(STAND, hip=(4. * c, 48. + 12. * s), lean=2.4 * s, head=-3. * c, shut=.45 - .35 * s,
                       flesh_arm=(-30. + 4. * c, -6. + 6. * s, 6. + 6. * c), ghost_arm=(2. - 4. * c, 46. + 7. * s, 16. + 8. * c),
                       flesh_curl=14. + 5. * c, ghost_curl=14. - 7. * s, sway=10. * c, stream=.1 * s)
    if row == 'walk':
        # The flesh foot drags; the ghost foot glides. He lurches onto the flesh.
        flesh, flesh_lift = SHAMBLE.foot_offset(t, 0.)
        ghost, ghost_lift = SHAMBLE.foot_offset(t, .5)
        return replace(STAND, hip=(10. * s, 62. - 20. * abs(c)), lean=5. + 5. * c, head=-4. - 6. * c, shut=.35 + .2 * s,
                       flesh_foot=(flesh + 10., flesh_lift * .8, -.35 * flesh_lift), ghost_foot=(ghost + 60., ghost_lift, 0.),
                       flesh_arm=(-26. - 18. * c, -4. - 20. * c, 8.), ghost_arm=(6. + 16. * c, 48. + 14. * s, 18. + 8. * s),
                       sway=-22. + 18. * s, stream=.35 + .1 * s)
    return replace(STAND, hip=(0., -30.), lean=-26. + 2. * s, head=6., shut=0., flesh_arm=(-104. + 8. * s, -80. + 12. * c, -70.),
                   ghost_arm=(98. + 8. * c, 126. + 10. * s, 120.), flesh_foot=(-110., 70. + 8. * s, -30.), ghost_foot=(90., 40. + 8. * c, 0.),
                   sway=-60. + 14. * s, spread=12., stream=1.)


def _dash(t: float) -> Pose:
    k = math.sin(math.pi * min(1., t * 1.15))
    return replace(STAND, hip=(40. * k, 50. + 40. * k), lean=6. + 26. * k, head=-22. * k, shut=.4 - .4 * k,
                   flesh_arm=(-40. - 50. * k, -10. - 66. * k, 6. - 60. * k), ghost_arm=(20. + 50. * k, 50. + 26. * k, 20. + 50. * k),
                   flesh_foot=(-60. - 210. * k, 26. * k, 36. * k), ghost_foot=(120. + 90. * k, 30. * k, 0.), sway=-110. * k, spread=4. + 8. * k,
                   stream=.2 + .8 * k)


def pose_at(row: str, index: int, count: int) -> Tuple[Pose, float]:
    t = frame_phase(index, count, row in LOOPS)
    if row in LOOPS:
        return _loop(row, t), t
    if row == 'dash':
        return _dash(t), t
    return sample_pose_keys(CLIPS[row], t, _blend).pose, t


# --- the figure ---------------------------------------------------------------

def _reach(at: Point, forward: float, length: float) -> Point:
    r = math.radians(forward)
    return (at[0] + math.sin(r) * length, at[1] + math.cos(r) * length)


def _forward(a: Point, b: Point) -> float:
    x, y = sub(b, a)
    return math.degrees(math.atan2(x, y))


def _near(value: float, step: float) -> float:
    return round(value / step) * step


class Figure:
    """Puts the parts of one pose in a scene, back to front."""

    def __init__(self, pose: Pose, t: float, ghost_near: bool) -> None:
        self.c = PartScene(sys.modules[__name__], subpixel=True)
        self.p, self.t, self.ghost_near = pose, t, ghost_near
        self.waist = add(art.WAIST, pose.hip)

    def trunk(self, point: Point) -> Point:
        return add(self.waist, rotate_point(sub(point, art.WAIST), self.p.lean))

    def put(self, name: str, at: Point, degrees: float, paint, *args, key=(), anchor: Point = (0., 0.)) -> None:
        """Paint a part whose joint is ``anchor`` in its own drawing."""
        frame = (CX + (at[0] - MIDDLE) * U, GROUND + (at[1] - FLOOR) * U)
        with self.c.part(name, (anchor[0] * U, anchor[1] * U), at=frame, degrees=degrees, key=(name, self.ghost_near, *key)):
            paint(self.c, *args)

    def arm(self, skin, near: bool) -> None:
        p = self.p
        upper, lower, wrist = p.ghost_arm if skin is GHOST else p.flesh_arm
        curl = _near(p.ghost_curl if skin is GHOST else p.flesh_curl, 6.)
        spread = _near(p.spread, 4.)
        shoulder = self.trunk((778., 432.) if near else (1026., 492.))
        elbow = _reach(shoulder, upper, art.UPPER_ARM)
        hand = _reach(elbow, lower, art.FOREARM)
        if hand[1] > FLOOR - PALM:
            # The palm rests on the floor and the arm folds to fit.
            elbow, hand = two_bone_ik_points(shoulder, (hand[0], FLOOR - PALM), art.UPPER_ARM, art.FOREARM, 1., extension_margin=.5)
            upper, lower = _forward(shoulder, elbow), _forward(elbow, hand)
        room = (FLOOR - 46. - hand[1]) / CLAWS
        if math.cos(math.radians(wrist)) > room:
            wrist = math.copysign(math.degrees(math.acos(max(0., room))), wrist)
        self.put(f'{skin.name}_forearm', elbow, -lower, art.forearm, skin)
        self.put(f'{skin.name}_hand', hand, -wrist, art.hand, skin, curl, spread, key=(curl, spread))
        self.put(f'{skin.name}_sleeve', shoulder, -upper, art.sleeve, skin)
        if skin is GHOST and p.charge > .05:
            level = _near(p.charge, .25)
            self.put('charge', _reach(hand, wrist, 90.), 0., art.glow, 190. * (.5 + .5 * level), art.ECTO_LIGHT, int(190 * level), key=(level,))

    def leg(self, skin, near: bool) -> None:
        p = self.p
        forward, lift, toe = p.ghost_foot if skin is GHOST else p.flesh_foot
        hip = add(self.waist, (-14., 12.) if near else (52., 12.))
        ankle = (705. + forward, FLOOR - art.SOLE - lift)
        knee, ankle = two_bone_ik_points(hip, ankle, art.THIGH, art.SHIN, -1., extension_margin=.5)
        flicker = _near(math.sin(math.tau * self.t * 2.), 1.) if skin is GHOST else 0.
        lower = _forward(knee, ankle)
        if skin is GHOST:
            self.put('ghost_shin', knee, -lower, art.shin, skin)
            self.put('ghost_foot', ankle, 0., art.flame_foot, flicker, key=(flicker,))
        else:
            self.put('flesh_boot', ankle, -toe, art.boot)
            self.put('flesh_shin', knee, -lower, art.shin, skin)
        self.put(f'{skin.name}_thigh', hip, -_forward(hip, knee), art.thigh, skin)

    def streamer(self) -> None:
        stream = _near(self.p.stream, .25)
        phase = _near(self.t * 8., 1.) % 8. * math.tau / 8.
        self.put('streamer', self.trunk((930., 330.)), 0., art.ribbon, -phase, 560. + 170. * max(0., stream), 130. - 110. * stream, key=(phase, stream))

    def draw(self) -> 'Figure':
        p = self.p
        near, far = (GHOST, FLESH) if self.ghost_near else (FLESH, GHOST)
        self.streamer()
        self.leg(far, False)
        self.arm(far, False)
        self.leg(near, True)
        self.put('ribs', self.waist, p.lean * .7, art.ribs, anchor=art.WAIST)
        sway = _near(p.sway, 10.)
        self.put('skirt', self.waist, p.lean * .25, art.skirt, sway, key=(sway,))
        if not self.ghost_near:
            self.put('keys', add(self.waist, (44., 24.)), -p.sway * .25, art.keys)
        self.put('torso', self.waist, p.lean, art.torso, anchor=art.WAIST)
        if self.ghost_near:
            self.put('tag', self.trunk((930., 556.)), p.sway * -.1, art.tag)
        head = self.trunk(art.HEAD_JOINT)
        turn = p.lean * .45 + p.head
        def on_head(point: Point) -> Point:
            return add(head, rotate_point(sub(point, art.HEAD_JOINT), turn))
        self.put('jaw', on_head(art.JAW_JOINT), turn - 15. * p.shut, art.jaw, False, anchor=art.JAW_JOINT)
        self.put('skull', head, turn, art.skull, False, anchor=art.HEAD_JOINT)
        self.put('cap', on_head(art.CAP_JOINT), turn, art.cap, anchor=art.CAP_JOINT)
        self.put('eye_light', on_head((1144., 243.)), 0., art.glow, 92., art.ECTO_LIGHT, 120)
        self.arm(near, True)
        self.put('epaulette', self.trunk((830., 390.)), p.lean, art.epaulette, anchor=(830., 390.))
        if p.charge > .9:
            size = _near(.5 + .5 * math.sin(self.t * 40.), .5)
            self.put('tell', on_head((1010., 40.)), 0., art.tell, .5 + size, key=(size,))
        return self


#: How far a part goes as he comes apart: (forward, up, turn), and when it starts.
DRIFT = {
    'cap': (150., -40., 200., .34), 'skull': (60., 330., -20., .42), 'jaw': (90., 250., 50., .42), 'eye_light': (60., 330., 0., .42),
    'torso': (-90., 260., -36., .40), 'epaulette': (-190., 330., -120., .36), 'ribs': (40., 190., 24., .38), 'skirt': (-190., 90., -40., .34),
    'keys': (-120., 60., 260., .36), 'tag': (120., 90., 200., .36), 'streamer': (-120., 160., 0., .32),
    'flesh_sleeve': (-160., 200., -80., .36), 'flesh_forearm': (150., 210., 100., .40), 'flesh_hand': (230., 170., 140., .44),
    'ghost_sleeve': (190., 240., 70., .38), 'ghost_forearm': (240., 130., -110., .40), 'ghost_hand': (300., 90., 60., .44),
    'flesh_thigh': (-180., 120., 60., .32), 'flesh_shin': (-250., 80., -90., .32), 'flesh_boot': (-300., 10., 30., .34),
    'ghost_thigh': (-60., 120., 80., .32), 'ghost_shin': (-150., 60., 40., .32), 'ghost_foot': (-200., 0., 0., .30),
}
#: These keep their own colours: they are the hotel's, not his.
BELONGINGS = ('cap', 'keys', 'tag', 'epaulette')


def _spectral(image: Image.Image) -> Image.Image:
    light = ImageOps.colorize(image.convert('L'), art.ECTO_INK, art.ECTO_CORE, art.ECTO, blackpoint=8, whitepoint=230, midpoint=92)
    light.putalpha(image.getchannel('A'))
    return light


def _come_apart(figure: Figure) -> None:
    """Turn his parts to ectoplasm and let them drift off and fade."""
    c, t = figure.c, figure.t
    ops = []
    for d in c.ops:
        forward, up, turn, start = DRIFT[d.name]
        gone = smoothstep((t - start) / .40)
        fade = 1. - _near(smoothstep((t - start - .10) / .26), .25)
        image = d.image
        if fade <= 0.:
            continue
        changed = t > start - .06 and d.name not in BELONGINGS
        if changed:
            image = _spectral(image)
        if fade < 1.:
            image = faded(image, fade)
        at = (d.at[0] + forward * gone * U * c.s, d.at[1] - up * gone * U * c.s)
        ops.append(replace(d, image=image, at=tuple(round(v) for v in at), degrees=d.degrees + turn * gone,
                           raster_key=(d.raster_key, changed, fade)))
    c.ops = ops


def _modes(figure: Figure) -> None:
    t = figure.t
    def leave(name: str, start: float, stay: float, stretch: float, at: Point, way: Point, size: float) -> None:
        u = (t - start) / stay
        if 0. < u < 1.:
            fade = _near(smoothstep(u / .2) * (1. - smoothstep((u - .7) / .3)), .2)
            if fade <= 0.:
                return
            phase = round(u * 8) * math.tau / 8
            count = len(figure.c.ops)
            place = (at[0] + way[0] * u, at[1] + way[1] * u + 14. * math.sin(math.tau * u))
            figure.put(name, place, math.degrees(math.atan2(way[1], way[0])) * size, art.mode_ghost, stretch, phase, key=(stretch, phase))
            for op in figure.c.ops[count:]:
                figure.c.ops[figure.c.ops.index(op)] = replace(op, image=faded(op.image, fade), raster_key=(op.raster_key, fade))
    leave('low_mode', .44, .56, 1., (660., 1010.), (-60., -330.), .15)
    leave('high_mode', .48, .34, 1.9, (900., 1040.), (520., -420.), 1.)
    leave('high_mode_2', .56, .30, 1.7, (860., 1120.), (600., -200.), 1.)
    if t > .66:
        level = _near(smoothstep((t - .66) / .12) * (1. - .75 * smoothstep((t - .92) / .08)), .25)
        if level > 0.:
            figure.put('null_eyes', (880., 1010.), 0., art.null_eyes, key=())
            op = figure.c.ops[-1]
            figure.c.ops[-1] = replace(op, image=faded(op.image, level), raster_key=(op.raster_key, level))


#: The arc of the claws in each active frame: (start, end, strength), degrees from forward, down positive.
SWEEP = ((-128., -8., 1.), (-84., 46., 1.), (-22., 56., .55))


def render_frame(row: str, index: int, count: int) -> Image.Image:
    mirrored = row in MIRROR_OF
    row = MIRROR_OF.get(row, row)
    pose, t = pose_at(row, index, count)
    figure = Figure(pose, t, ghost_near=mirrored).draw()
    if row == 'attack_side' and ACTIVE[0] <= index < ACTIVE[1]:
        k = index - ACTIVE[0]
        figure.put('slash', (870., 620.), 0., art.crescent, *SWEEP[k], key=(k,))
    if row == 'death':
        _come_apart(figure)
        _modes(figure)
    frame = figure.c.finish()
    return reflect(sys.modules[__name__], frame) if mirrored else frame


_TRAITS = ['spectral', 'undead', 'bellhop', 'math']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Decomposing Specter'},
    'authoring_description': (
        "A bellhop of Hylbert's Hotel whose spectrum comes apart. A hunched skull in a pillbox cap and a torn plum coat with "
        'gold trim. One side is bone, a boot and a ring of keys; the other side is ectoplasm.'
    ),
    'body': {'body_plan': 'Humanoid', 'body_kind': 'Undead', 'mass_class': 'Medium', 'traits': _TRAITS, 'locomotion_hint': 'Walk'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'tags': ['math', 'spectral', 'enemy', 'hylberts_hotel'],
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'combat.notice': {'animation': 'notice', 'events': []},
        'combat.hurt': {'animation': 'hurt', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': ACTIVE[0] / 16, 'event': 'hitbox_active_start', 'source': 'decomposing_specter.claw'},
            {'t': ACTIVE[1] / 16, 'event': 'hitbox_active_end', 'source': 'decomposing_specter.claw'},
        ]},
    },
}


def render(out_dir: str | Path, **_opts) -> List[Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transform: dict = {}
    tweens = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in ('idle', 'walk')]
    outputs = build_sheet(
        target=TARGET_NAME, rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA, body_metrics_fn=lambda w, h: body_metrics_for_box(BODY_BOX, w, h), pose_bodies='authored',
        animation_key_map={row: row for row, _, _ in BASE_ROWS}, mirror_of=MIRROR_OF, parts=True, frame_transform_out=transform,
        tween_rows=tweens,
    )
    parts = publish_rig_flipbook(
        TARGET_NAME, ROWS, render_frame, outputs, transform, out_dir, tween_rows=tweens,
        gait_cycle_px={row: SHAMBLE.stride / SHAMBLE.stance * U for row in ('walk', 'walk~mirrored')},
    )
    return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')
            if outputs.get(k)] + list(parts.values())


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
