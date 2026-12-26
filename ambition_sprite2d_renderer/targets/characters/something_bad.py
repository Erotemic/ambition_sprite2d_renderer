"""Something Bad: a foot in a black hood. Somebody says that something bad is
afoot, and they are right.

It is the villain of the kind of the Footnote (``the_footnote``, whose poses it
has): a long foot of a bad colour, with a corn, a plaster, hair on its toes and
nails that nobody has cut. A torn cloak hangs over the leg. In the hood there
are only two eyes.
"""
from __future__ import annotations

import math
import sys

import numpy as np

from ...authoring.toon_rig import turn_yaw
from ...authoring.toon_solid import Tones, bar, blend, capsule, carve, ellipsoid
from ._precious_metals import DARK, Bone, Puppet, clock, eyes, mix, publish
from . import the_footnote as F
from .the_footnote import ACTIVE, CX, FRAME_SIZE, GROUND, TOTAL, WINDUP, YAW, A, B, BALL, TOES

TARGET_NAME = 'something_bad'
BODY_BOX = (98, 146, 246, 298)
ROWS = [row for row in F.ROWS if row[0] not in ('talk', 'dagger_throw')]
SKIN = Tones(shadow=(74, 84, 82), base=(128, 146, 116), light=(170, 184, 140), stroke=(196, 206, 166))
CLOAK = Tones(shadow=(18, 14, 28), base=(42, 34, 58), light=(74, 60, 96), stroke=(122, 100, 150))
NAIL, HAIR, GLOW, WART = (226, 196, 92), (38, 32, 38), (255, 214, 74), (150, 92, 104)
INK = F.INK


def foot_marks(lid, x, y, z, rgb):
    F.skin_marks(x, y, z, rgb, SKIN.shadow)
    # A plaster on the instep, a scar with its stitches, and a corn.
    u, v = (z-24)*.8+(y-28)*.6, x+9
    mix(rgb, (y < 48) & (np.abs(u) < 5.4) & (np.abs(v) < 9.5), F.INK.edge)
    mix(rgb, (y < 48) & (np.abs(u) < 4.2) & (np.abs(v) < 8.3), (222, 178, 140))
    mix(rgb, (y < 48) & (np.abs(u) < 2.0) & (np.abs(v) < 2.6), (240, 214, 184))
    s = z+30-(y-36)*.3
    mix(rgb, (x < -8) & (np.abs(s) < .9) & (y > 28) & (y < 54), (78, 40, 52))
    mix(rgb, (x < -8) & (np.abs(s) < 3.6) & (y > 29) & (y < 53) & (np.abs((y-29) % 6-3) < .7), (78, 40, 52))
    r = np.hypot(z-43, y-46)
    mix(rgb, (x < -20) & (r < 4.4), WART)
    mix(rgb, (x < -20) & (r < 2.0), (206, 150, 140))
    return rgb


def toes(x, y, z):
    """The toes of the Footnote, and nails that go on over the tips."""
    d = F.toes(x, y, z)
    for rx, tx, tz, r in TOES:
        ty = F.FLOOR-r
        d = np.minimum(d, capsule(x, y, z, (tx, ty-r*.62, tz+r*.1), (tx, ty-r*.10, tz+r*1.45), r*.50, r*.14))
    return np.maximum(d, y-F.FLOOR)


def toe_marks(x, y, z, rgb):
    for k, (rx, tx, tz, r) in enumerate(TOES):
        ty = F.FLOOR-r
        nail = (np.abs(x-tx) < r*.62) & (z > tz+r*.05) & (y < ty-r*.10+(z-tz)*.2)
        mix(rgb, nail | ((np.abs(x-tx) < r*.5) & (z > tz+r*.78)), NAIL)
        mix(rgb, nail & (np.abs(x-tx-r*.2) < .5), (150, 118, 48))
        # Three hairs on each toe.
        for q in (-.35, 0., .35):
            h = z-(tz-r*1.7)
            mix(rgb, (y < ty) & (np.abs(x-tx-q*r-h*.12) < .7) & (np.abs(h) < 3.2), HAIR)
    return rgb


def cloak(x, y, z):
    """The torn cloak round the leg: wide at its hem, and the hem is rags."""
    a = np.arctan2(x, z+25)
    hem = 8+11*np.abs(((a*3.5/math.pi) % 1.)-.5)*2+3*np.sin(a*3+.6)
    d = bar(x, y, z, (0, -66, -26), (0, 22, -25), 19, 29, round_=4)
    folds = 1.6*np.cos(a*7+.5)*np.clip((y+50)/60, 0, 1)
    return np.maximum(d+folds, y-hem)


def cloak_marks(x, y, z, rgb):
    a = np.arctan2(x, z+25)
    # A patch, and the cord at the neck.
    mix(rgb, np.abs(y+44) < 1.8, (120, 88, 46))
    u, v = a+.75, y+16
    mix(rgb, (np.abs(u) < .34) & (np.abs(v) < 8) & ((np.abs(u) > .28) | (np.abs(v) > 6.4)) & (np.abs((v+u*24) % 4-2) < 1.1), (150, 128, 170))
    return rgb


def hood(lid, x, y, z):
    """A hood with its point at the back. Its front is open."""
    d = ellipsoid(x, y, z, (0, -64, -25), (26, 27, 27))
    d = blend(d, capsule(x, y, z, (0, -80, -34), (3, -96, -54), 11, 2.6), 12)
    hole = ellipsoid(x, y, z, (0, -61, 6), (18, 19.5, 15))
    return carve(d, hole, 3)


def hood_marks(lid, x, y, z, rgb):
    inside = ((x/18.5)**2+((y+61)/20)**2 < 1) & (z > -40)
    mix(rgb, inside, (12, 8, 18))
    eyes(rgb, inside, x, y+62, (7.8, 0.), (6.8, 6.2), GLOW, lid, slope=.34, cover=-1.8, pupil=.26, look=.5)
    return rgb


BONES = {
    'foot': Bone((0, 40, -30), None, lambda x, y, z: F.foot(0, x, y, z), (-36, -104, 96, 30), lambda x, y, z, rgb: foot_marks(0, x, y, z, rgb)),
    'toes': Bone(BALL, 'foot', toes, (-44, -26, 72, 36), toe_marks, layer=30, root=16),
    'cuff': Bone((0, -40, -26), 'foot', cloak, (-44, -36, 44, 70), cloak_marks, layer=34, tones=CLOAK),
    'cap': Bone((0, -48, -26), 'cuff', hood, (-50, -64, 40, 30), hood_marks, layer=40, tones=CLOAK, varies=True),
}
PUPPET = Puppet(TARGET_NAME, SKIN, INK, BONES, home=YAW, center=CX, ground=GROUND, box=BODY_BOX, sink=4, tilt=5.)


def render_frame(row, i, n):
    who = dict(puppet=PUPPET, module=sys.modules[__name__])
    if row in ('death', 'death_idle'):
        return F.dying(1. if row == 'death_idle' else clock(row, i, n), **who).finish()
    return F.standing(F.pose(row, i, n), turn_yaw(YAW, i, n) if row == 'turnaround' else YAW, **who).finish()


TRAITS = ['business', 'foot', 'villain', 'hostile']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Something Bad'},
    'body': {'body_plan': 'Foot', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Hop', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'bare_hands'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': 'A bad-coloured foot with long yellow nails, a plaster and a stitched heel, in a torn black cloak with two eyes in its hood.',
    'gameplay_description': 'It hops out of the dark and stamps flat. It gets a toe tag on defeat.',
    'animation_bindings': {
        **{key: {'animation': row, 'events': []} for key, row in (
            ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'), ('locomotion.turnaround', 'turnaround'),
            ('combat.notice', 'notice'), ('combat.windup', 'windup'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': A, 'event': 'hitbox_active_start', 'source': 'something_bad.stamp'}, {'t': B, 'event': 'hitbox_active_end', 'source': 'something_bad.stamp'}]}}}


def render(out_dir, **opts):
    return publish(PUPPET, ROWS, render_frame, out_dir, ACTOR_METADATA, frame_size=FRAME_SIZE, gaits={'walk': F.HOP, 'run': F.BOUND})


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
