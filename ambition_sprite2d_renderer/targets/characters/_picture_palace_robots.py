"""The rig of the two robots of the Picture Palace, drawn from the side.

T-71 (`art_t71`), Drew (`art_ndr115`) and Drew in disguise
(`art_drew_disguised`) share the joints and the rows. Each has its own art and
its own poses. Each can defend itself (`attack_side`, on the clock of
`_robot_defense`). A turn is a cut-out turn (`_side_view`).
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace
import math
from pathlib import Path
from types import SimpleNamespace
from typing import Callable

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from . import _picture_palace_kit as M
from ._robot_defense import ATTACK_ROW, melee_binding, strike_pose
from ._side_view import SideScene, fill, ink, limb, paper_turn, stroke

FRAME_SIZE = (240, 248)
GROUND = 241.
INK = '#231d2e'
YAW = 42.
TURN_YAWS = (42., 31.5, 21., 10.5, 0., -10.5, -21., -31.5, -42.)
BASE_ROWS = [('idle', 10, 150), ('walk', 12, 95), ('talk', 8, 120), ('interact', 14, 100), ATTACK_ROW,
             ('hit', 5, 85), ('death', 8, 125), ('turnaround', len(TURN_YAWS), 50)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored', n, ms) for row, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'talk', 'interact'}
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in LOOPS]


@dataclass(frozen=True)
class Look:
    """The colours of one side of a body."""
    shell: str
    shadow: str
    gleam: str
    joint: str
    accent: str


@dataclass(frozen=True)
class Robot:
    target: str
    look: Look
    leg: float
    arm: float
    shoulder: tuple[float, float]
    neck: tuple[float, float]
    head: tuple[float, float]
    #: The angle that the body stands at, and the length of a step.
    stoop: float
    step: float
    art: SimpleNamespace
    #: ``reach(row, t, near) -> (x, y)``: the wrist from the shoulder, in arm lengths.
    reach: Callable
    metadata: dict
    parents: dict = field(default_factory=dict)

    @property
    def context(self):
        return SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


def dim(color, factor):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{round(x*factor):02x}' for x in rgb)


def blend(a, b, t):
    p, q = bytes.fromhex(a[1:]), bytes.fromhex(b[1:])
    return '#'+''.join(f'{round(x+(y-x)*t):02x}' for x, y in zip(p, q))


def far_side(look):
    return Look(look.shadow, dim(look.shadow, .78), look.shadow, dim(look.joint, .8), dim(look.accent, .75))


def metadata(target, character_id, name, traits, description, preset):
    data = M.machine_metadata(character_id, name, 'HumanoidBiped', 'Standard', traits, description)
    data['visual']['portrait'] = {'animation': 'idle', 'frame': 0}
    data['actions'] = {'default_preset': preset}
    data['animation_bindings'].update({
        'action.melee.primary': melee_binding(target),
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'interaction.talk': {'animation': 'talk', 'events': []},
        'interaction.use': {'animation': 'interact', 'events': []}})
    return data


def track_parents(r):
    out = {'neck': 'torso', 'head': 'neck'}
    for side in ('left', 'right'):
        out.update({side+'_upper_arm': 'torso', side+'_forearm': side+'_upper_arm', side+'_hand': side+'_forearm',
                    side+'_thigh': 'torso', side+'_shin': side+'_thigh', side+'_foot': side+'_shin'})
    return {**out, **r.parents}


def view_frame(r, row='idle', i=0, n=10, yaw=YAW):
    t = i/max(1, n if row in LOOPS else n-1)
    a = math.tau*t
    walk = row == 'walk'
    hit = math.sin(math.pi*t) if row == 'hit' else 0.
    dead = t*t*(3-2*t) if row == 'death' else 0.
    work = math.sin(math.pi*t)**.6 if row == 'interact' and t > 0 else 0.
    talking = abs(math.sin(2*a)) if row == 'talk' else 0.
    strike = strike_pose(row, t)
    pose = SimpleNamespace(windup=strike.windup, strike=strike.extension, row=row, t=t, a=a, hit=hit, dead=dead, work=work, talking=talking,
                           power=max(0., 1-.6*hit-1.05*dead),
                           blink=(row == 'idle' and i == n-3) or hit > .5 or dead > .6)
    bob = -2.6*abs(math.sin(a)) if walk else .9*math.sin(a) if row == 'idle' else 0.
    lean = r.stoop+(3. if walk else 0.)-10*hit+16*dead+2.5*work+9*strike.extension-6*strike.windup
    facing, width = paper_turn(yaw, YAW)
    turn = facing*max(.3, width); head_turn = facing*max(.55, width)
    c = SideScene(r.context, subpixel=True)
    c.pose = pose
    hips = (FRAME_SIZE[0]/2-4*facing, GROUND-r.leg-9+bob+.47*r.leg*dead)
    rad = math.radians(lean)

    def P(x, y):
        """A point of the body on the screen."""
        return hips[0]+turn*(x*math.cos(rad)-y*math.sin(rad)), hips[1]+x*math.sin(rad)+y*math.cos(rad)

    def part(name, at, key, draw, *, angle=0., wide=None):
        c.turn = turn if wide is None else wide
        with c.part(name, at=at, key=(key, round(c.turn, 3)), degrees=angle*facing):
            if not c.cached:
                draw(c)

    def chain(root, target, lengths, bend):
        joint, end = two_bone_ik_points((0., 0.), (target[0]-root[0], target[1]-root[1]), *lengths,
                                        bend=bend, fold_margin=.35, extension_margin=.6)
        return tuple((hips[0]+turn*(root[0]+p[0]), root[1]+p[1]) for p in ((0., 0.), joint, end))

    def leg(near):
        side = 'right' if near else 'left'
        look = r.look if near else far_side(r.look)
        b = a+(0. if near else math.pi)
        step = math.sin(b) if walk else 0.
        # A foot goes back while it is down and forward while it is up.
        lift = .12*r.leg*max(0., math.cos(b)) if walk else 0.
        # In defeat the near knee goes to the floor.
        kneel = dead*(-.52*r.leg if near else .22*r.leg)
        ankle = ((-7 if near else 7)*(1-abs(step))+r.step*step+kneel, GROUND-10-lift)
        length = r.leg*.505
        p, q, s = chain((-2 if near else 3, hips[1]), ankle, (length, length), 1.)
        c.turn = facing
        limb(c, side+'_shin', q, s, length, ('shin', near, facing), lambda c: r.art.shin(c, look, length))
        limb(c, side+'_thigh', p, q, length, ('thigh', near, facing), lambda c: r.art.thigh(c, look, length, near))
        toe = 58*dead if near else 0.
        part(side+'_foot', s, ('foot', near), lambda c: r.art.foot(c, look),
             angle=toe-20*max(0., -step)*bool(lift), wide=facing)

    def arm(near):
        side = 'right' if near else 'left'
        look = r.look if near else far_side(r.look)
        x, y = r.reach(pose, near)
        root = P(r.shoulder[0]+(0 if near else 7), r.shoulder[1])
        root = ((root[0]-hips[0])/turn, root[1])
        length = r.arm*.53
        p, q, s = chain(root, (root[0]+x*r.arm, root[1]+y*r.arm), (length, length), -1.)
        aim = math.degrees(math.atan2(-(s[0]-q[0]), s[1]-q[1]))*facing
        c.turn = facing
        limb(c, side+'_upper_arm', p, q, length, ('upper', near, facing), lambda c: r.art.upper(c, look, length))
        limb(c, side+'_forearm', q, s, length, ('fore', near, facing), lambda c: r.art.fore(c, look, length, near))
        r.art.hand(c, part, pose, look, near, s, aim)

    arm(False)
    leg(False); leg(True)
    nod = lean*.35+(3.5*math.sin(2*a) if row == 'talk' else 0.)+9*work+20*dead-9*hit+(1.4*math.sin(a) if row == 'idle' else 0.)
    part('neck', P(*r.neck), 'neck', lambda c: r.art.neck(c, r.look), angle=lean)
    part('torso', P(0, 0), ('torso', round(pose.power, 2)), lambda c: r.art.body(c, r.look), angle=lean)
    part('head', P(r.head[0]+2*work, r.head[1]+2*work+5*dead),
         ('head', pose.blink, round(pose.power, 3), round(talking, 3), round(work, 2)),
         lambda c: r.art.head(c, r.look, pose), angle=nod, wide=head_turn)
    if hasattr(r.art, 'before_arm'):
        r.art.before_arm(c, part, pose, r.look, P, lean)
    arm(True)
    if hasattr(r.art, 'over'):
        r.art.over(c, part, pose, r.look, P, lean)
    return c.finish(ground_lock=True)


def _render_frame(r, row, i, n):
    source = MIRROR_OF.get(row, row)
    if source == 'turnaround':
        return view_frame(r, source, i, n, TURN_YAWS[n-1-i if row in MIRROR_OF else i])
    return view_frame(r, source, i, n, -YAW if row in MIRROR_OF else YAW)


def targets(r):
    def render(out_dir, **opts):
        out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
        transform = {}

        def frame(row, i, n):
            return _render_frame(r, row, i, n)
        box = view_frame(r).getbbox()
        parents = track_parents(r)
        outputs = build_sheet(
            target=r.target, rows=ROWS, render_fn=frame, out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
            actor_metadata=r.metadata, sits_on_ground=True,
            body_metrics_fn=lambda w, h: body_metrics_for_box(box, w, h),
            animation_key_map={row: row for row, _, _ in BASE_ROWS}, mirror_of=MIRROR_OF, parts=True,
            frame_transform_out=transform, track_parents=parents, tween_rows=TWEENS)
        parts = publish_rig_flipbook(r.target, ROWS, frame, outputs, transform, out_dir,
                                     tween_rows=TWEENS, track_parents=parents)
        return [Path(outputs[k]) for k in ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical',
                                           'canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {r.target: {'render': render, 'actor_metadata': r.metadata}}
