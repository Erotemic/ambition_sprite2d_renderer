"""The shared puppet of the precious-metal elementals.

Each character is one approved solid in figure coordinates: lateral, down,
forward, with the floor at y = 62. A ``Bone`` cuts one rigid piece out of that
solid at its joint. ``Puppet`` poses the pieces on the screen, so the figure
keeps its approved shape at rest and at every yaw. It owns no character
geometry, timing or acting.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from typing import Callable

import numpy as np

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, frame_phase, rotate_point, smooth_track, sub
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.toon_rig import View, cast
from ...authoring.toon_solid import Ink, Tones, blend, capsule
from ...core.measure import body_metrics_for_box

FLOOR = 62.
DARK = (30, 24, 34)
LOOPS = {'idle', 'walk', 'run', 'death_idle'}
track = smooth_track


# Solids and paint.

def join(fields, k=0.):
    out = None
    for d in fields:
        out = d if out is None else blend(out, d, k)
    return out


def tube(x, y, z, points, k=3.):
    """A bent bar through (x, y, z, radius) points."""
    return join([capsule(x, y, z, p[:3], q[:3], p[3], q[3]) for p, q in zip(points, points[1:])], k)


def tilted(y, z, y0, z0, angle):
    c, s = math.cos(angle), math.sin(angle)
    y, z = y-y0, z-z0
    return c*y+s*z, -s*y+c*z


def mix(rgb, k, color):
    k = np.clip(k*1., 0, 1)[:, None]
    rgb[:] = rgb*(1-k)+np.asarray(color, float)*k


def luma(color):
    return np.asarray(color, float)@np.array((.3, .59, .11))


def retone(rgb, old: Tones, new: Tones, mask):
    """Repaint the masked surface in the tones of another material."""
    levels = [luma(c) for c in (old.shadow, old.base, old.light, old.stroke)]
    target = np.array([new.shadow, new.base, new.light, new.stroke], float)
    value = luma(rgb)
    rgb[mask] = np.stack([np.interp(value, levels, target[:, i]) for i in range(3)], 1)[mask]


def eyes(rgb, front, x, y, at, size, color, lid=0, *, slope=.3, cover=-1.6, pupil=.36, look=.8):
    """Two round eyes. lid: -1 wide, 0 under a brow, 1 shut, 2 beaten."""
    u, v = np.abs(x)-at[0], y-at[1]
    rx, ry = size
    ball = front & ((u/rx)**2+(v/ry)**2 < 1)
    if lid == 1:
        mix(rgb, front & (np.abs(v-.06*u*u+1) < 1.1) & (np.abs(u) < rx), DARK)
        return
    mix(rgb, ball, DARK)
    if lid == 2:
        cross = np.minimum(np.abs(u-v), np.abs(u+v)) < 1.5
        mix(rgb, ball & cross, color)
        return
    edge = min(1.7, rx*.3)
    inner = front & ((u/(rx-edge))**2+(v/(ry-edge))**2 < 1)
    if lid == 0:
        inner &= v > cover-slope*u
    mix(rgb, inner, color)
    mix(rgb, inner & (np.hypot(u+look, v-.5) < pupil*rx*(.75 if lid < 0 else 1.)), DARK)


# The puppet.

@dataclass(frozen=True)
class Bone:
    """One rigid piece. ``at`` is its joint in figure coordinates."""

    at: tuple[float, float, float]
    parent: str | None
    field: Callable
    # The half size of its raster about the joint: left, up, right, down.
    box: tuple[float, float, float, float]
    marks: Callable | None = None
    # Greater paints later. It adds to the closeness to the viewer.
    layer: float = 0.
    # The radius about the joint with no outline.
    root: float = 0.
    # The field and marks take the variant as their first argument.
    varies: bool = False
    # None takes the tones of the figure.
    tones: Tones | None = None


class Puppet:
    def __init__(self, target, tones: Tones, ink: Ink, bones: dict[str, Bone], *, home, center, ground, box, tilt=9., sink=0.):
        self.target, self.tones, self.ink, self.bones = target, tones, ink, bones
        self.home, self.center, self.ground, self.box, self.tilt = home, center, ground, box, tilt
        # How far the closest sole goes below the floor line without a correction.
        self.sink = sink
        self.parents = {name: bone.parent for name, bone in bones.items() if bone.parent}

    def view(self, yaw=None):
        return View(self.home if yaw is None else yaw, self.ink, self.home, self.tilt)

    def base(self, view):
        """The figure's origin on the screen when it stands at rest."""
        # A flip turns the figure about the center of its box.
        axis = (self.box[0]+self.box[2])/2
        return axis+(self.center-axis)*view.turn, self.ground-self.sink-FLOOR*math.cos(math.radians(self.tilt))

    def step(self, view, name, gait=None, t=0., phase=0., *, out=0., ahead=0.):
        """The planted place of an end bone, with an optional gait."""
        x, y, z = self.bones[name].at
        dx, lift = gait.foot_offset(t, phase) if gait else (0., 0.)
        bx, by = self.base(view)
        px, py = view.project(x*(1+out), 0., z+dx+ahead)
        # The far feet stay near the floor line of the close ones.
        return bx+px, by+y*math.cos(math.radians(self.tilt))+.35*py-lift

    def solve(self, view, root, *, deg=0., rot=None, shift=None, goals=None):
        """Give each bone its joint and its turn on the screen.

        ``rot`` is in degrees and ``shift`` in pixels, for a figure that faces
        right. ``goals`` maps the first bone of a limb to (middle bone, end
        bone, end place, bend, end degrees). A bend of None keeps the rest
        side of the joint.
        """
        rot, shift, goals = rot or {}, shift or {}, goals or {}
        world, turn = {}, view.turn
        for name, bone in self.bones.items():
            if name in world:
                continue
            if bone.parent is None:
                at, angle = add(root, view.project(*bone.at)), deg*turn
            else:
                pat, pdeg = world[bone.parent]
                rest = sub(view.project(*bone.at), view.project(*self.bones[bone.parent].at))
                at, angle = add(pat, rotate_point(rest, pdeg)), pdeg
            sx, sy = shift.get(name, (0., 0.))
            at = at[0]+sx*turn, at[1]+sy
            if name in goals:
                middle, end, place, bend, end_deg = goals[name]
                a, b, c = (view.project(*self.bones[n].at) for n in (name, middle, end))
                one, two = sub(b, a), sub(c, b)
                if bend is None:
                    # Keep the side to which the limb bends at rest.
                    line = sub(c, a)
                    bend = -1. if line[0]*one[1]-line[1]*one[0] >= 0 else 1.
                knee, tip = two_bone_ik_points(at, place, math.hypot(*one), math.hypot(*two), bend, extension_margin=.02)

                def swing(start, stop, rest):
                    d = sub(stop, start)
                    return math.degrees(math.atan2(d[1], d[0])-math.atan2(rest[1], rest[0]))
                world[name] = at, swing(at, knee, one)
                world[middle] = knee, swing(knee, tip, two)
                world[end] = tip, end_deg*turn
            else:
                world[name] = at, angle+rot.get(name, 0.)*turn
        return world

    def paint(self, c, view, world, *, variants=None, layers=None, skip=(), tones=None):
        variants, layers = variants or {}, layers or {}

        def depth(name):
            x, _, z = self.bones[name].at
            return view.near(x, z)+layers.get(name, self.bones[name].layer)
        for name in sorted((n for n in world if n not in skip), key=depth):
            self.piece(c, view, name, *world[name], variant=variants.get(name), tones=tones)

    def piece(self, c, view, name, at, degrees=0., *, variant=None, tones=None, track=None, loose=False):
        bone = self.bones[name]
        px, py, pz = bone.at
        first = (variant,) if bone.varies else ()
        decal = None
        if bone.marks is not None:
            decal = lambda x, y, z, rgb: bone.marks(*first, x+px, y+py, z+pz, rgb)
        # The box is for a figure that faces right.
        x0, y0, x1, y1 = bone.box
        if view.turn < .6:
            x0, x1 = (-max(-x0, x1), max(-x0, x1))
        cast(c, view, track or name, lambda x, y, z: bone.field(*first, x+px, y+py, z+pz), (x0, y0, x1, y1), at, degrees,
             tones=tones or bone.tones or self.tones, key=(name, variant, tones), parent=None if loose else bone.parent,
             decal=decal, root=bone.root)


def scene(module):
    return PartScene(module, subpixel=True)


def star(c, name, at, size, color='#fff6ce', spikes=8, edge=None):
    """A flat cartoon impact star."""
    size = round(size)
    if size < 3:
        return
    with c.part(name, at=at, key=('star', size, color, spikes)):
        c.poly([rotate_point((size*(1. if i % 2 == 0 else .42), 0), 180*i/spikes-90) for i in range(2*spikes)], color, edge, 1.4)


def ball(c, name, at, r, fill, edge, w=1.5):
    r = round(r)
    if r >= 1:
        with c.part(name, at=at, key=('ball', r, fill, edge)):
            c.oval((0, 0), r, r*.94, fill, edge, w)


# Publication.

def metadata(target, element, *, plan, mass, motion, traits, look, play, preset, windup=None, active=None, total=None):
    traits = ['enemy', 'science', 'elemental', 'chemical_element', element, 'precious_metal', *traits]
    title = f'{element.capitalize()} Elemental'
    binding = {key: {'animation': row, 'events': []} for key, row in (
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.turnaround', 'turnaround'), ('combat.notice', 'notice'), ('combat.windup', 'windup'),
        ('combat.hurt', 'hit'), ('combat.death', 'death'))}
    if windup is None:
        del binding['combat.windup']
    else:
        source = f'{target}.strike'
        binding['action.melee.primary'] = {'animation': 'attack_side', 'events': [
            {'t': windup/total, 'event': 'hitbox_active_start', 'source': source},
            {'t': (windup+active)/total, 'event': 'hitbox_active_end', 'source': source}]}
    return {
        'actor': {'character_id': target, 'display_name': title},
        'body': {'body_plan': plan, 'body_kind': 'Floating' if motion == 'Fly' else 'Standard', 'mass_class': mass,
                 'locomotion_hint': motion, 'traits': traits},
        'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': preset},
        'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': traits,
        'authoring_description': look, 'gameplay_description': play, 'animation_bindings': binding}


def publish(puppet, rows, render_frame, out_dir, actor_metadata, *, frame_size, gaits=None, parents=None):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transforms, parents = {}, {**puppet.parents, **(parents or {})}
    # A track without a parent is absent: the game refuses the name 'None'.
    parents = {track: parent for track, parent in parents.items() if parent}
    tweens = [r for r, _, _ in rows if r in ('idle', 'walk', 'run', 'notice', 'windup', 'attack_side', 'hit')]
    outputs = build_sheet(
        target=puppet.target, rows=rows, render_fn=render_frame, out_dir=out_dir, frame_size=frame_size,
        auto_crop=False, actor_metadata=actor_metadata, pose_bodies='authored',
        body_metrics_fn=lambda w, h: body_metrics_for_box(puppet.box, w, h),
        animation_key_map={r: r for r, _, _ in rows}, parts=True, frame_transform_out=transforms,
        track_parents=parents, tween_rows=tweens)
    parts = publish_rig_flipbook(
        puppet.target, rows, render_frame, outputs, transforms, out_dir, tween_rows=tweens,
        track_parents=parents, require_parts=True,
        gait_cycle_px={r: g.stride/g.stance for r, g in (gaits or {}).items()})
    names = ('spritesheet', 'yaml', 'ron', 'actor', 'preview', 'canonical', 'canonical_transparent')
    return [outputs[k] for k in names if outputs.get(k)]+list(parts.values())


def clock(row, i, n):
    return frame_phase(i, n, row in LOOPS)
