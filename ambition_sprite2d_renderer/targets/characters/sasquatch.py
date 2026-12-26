"""The Sasquatch: large, shaggy, and tired of talk about his feet.

A tall figure with long arms, short legs and two very large bare feet. His
coat is tufts on the solid, so it is the same at each angle. He walks with the
long bent-knee stride of the famous film, and looks at the camera. He goes out
of focus when he does not want to be seen; on defeat he walks off, goes out of
focus and is gone, and one footprint is left.

The solids and the ink are those of the metal elementals (``_precious_metals``).
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

import numpy as np
from PIL import Image, ImageFilter

from ...authoring.rig import add, lerp_tuple, rotate_point, smoothstep
from ...authoring.surface_gait import Gait
from ...authoring.toon_rig import puffs, turn_yaw
from ...authoring.toon_solid import Ink, Tones, blend, capsule, ellipsoid, paint
from ._precious_metals import DARK, FLOOR, Bone, Puppet, clock, eyes, mix, publish, retone, scene, star, track, tube

TARGET_NAME = 'sasquatch'
FRAME_SIZE = (420, 330)
CX, GROUND = 190., 296.
BODY_BOX = (146, 138, 236, 298)
YAW = 56.
WINDUP, ACTIVE, RECOVERY = .80, .18, .86
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle', 32, 75), ('walk', 24, 52), ('run', 16, 46), ('turnaround', 13, 40), ('notice', 12, 60), ('talk', 16, 80),
        ('windup', 20, 40), ('attack_side', 46, 40), ('hit', 8, 60), ('death', 44, 60), ('death_idle', 1, 200)]
WALK, RUN = Gait(stride=54., stance=.60, lift=11.), Gait(stride=78., stance=.46, lift=20.)
FUR = Tones(shadow=(70, 38, 34), base=(126, 74, 48), light=(178, 116, 70), stroke=(224, 172, 112))
SKIN = Tones(shadow=(88, 62, 66), base=(142, 106, 98), light=(184, 146, 128), stroke=(210, 176, 154))
INK = Ink(edge=(36, 20, 24), inner=(66, 34, 32), crease=1.3, simplify=3.6, gap=6., stroke=.24)
#: The five toes: x (from the big toe out), z and size.
TOES = ((-9.6, 28., 6.4), (-1.6, 31., 4.7), (4.2, 29., 4.3), (9.0, 25.5, 3.9), (13.0, 21., 3.5))


def shag(d, x, y, z, *, amp=3.4, long=13., n=13, seed=0.):
    """Pointed locks that hang on a solid. Each swells to its tip and stops.

    The locks of a row are half a lock to the side of those above it. They
    stand out in some places and lie flat in others, thus the coat is a mass
    with a few drawn locks and not a roof of tiles.
    """
    a = np.arctan2(x, z)*n/math.tau+.35*np.sin(y*.13+seed)
    wave = .30*np.sin(a*1.7+seed*2.1)+.22*np.sin(a*.9-seed)
    v = y/long+wave
    out = 0.
    for k in (0, 1):
        # Two sets of rows, half a row and half a lock apart.
        f = (a+.5*k) % 1.
        tip = 1-np.abs(2*f-1)
        u = (v+.5*k-.62*tip) % 1.
        stand = np.clip(.30+1.2*np.sin(a*.83+v*2.3+seed*1.7+k*2.4), 0, 1)
        out = np.maximum(out, u**1.8*np.sqrt(tip+.02)*stand)
    return d-amp*out


def torso(_, x, y, z):
    d = blend(ellipsoid(x, y, z, (0, -32, -5), (32, 30, 23)), ellipsoid(x, y, z, (0, 4, -1), (27, 25, 22)), 16)
    return shag(d, x, y, z, amp=5.0, long=21, n=13)


def head(_, x, y, z):
    # A high crest, and no neck.
    d = blend(ellipsoid(x, y, z, (0, -70, 8), (17, 18, 17)), ellipsoid(x, y, z, (0, -84, 2), (10.5, 12, 12)), 9)
    d = blend(d, ellipsoid(x, y, z, (0, -52, 0), (22, 12, 17)), 9)
    # No lock hangs in front of the face.
    clear = np.clip(((x/13.)**2+((y+66.5)/15.)**2-.9)*3, 0, 1)
    d = np.where(z > 6, clear, 1.)*(shag(d, x, y+8, z-4, amp=4.2, long=17, n=11, seed=2.)-d)+d
    face = blend(ellipsoid(x, y, z, (0, -69, 19), (11.5, 11, 8)), ellipsoid(x, y, z, (0, -59.5, 23), (10.5, 7.6, 7.5)), 4)
    X = np.abs(x)
    face = blend(face, capsule(X, y, z, (0, -77, 24.5), (9.5, -75.5, 19.5), 4.2, 3.4), 2)
    return np.minimum(d, blend(face, ellipsoid(x, y, z, (0, -65.5, 28.5), (5.2, 4.2, 4.4)), 2))


def head_marks(state, x, y, z, rgb):
    lid, mouth = state
    X = np.abs(x)
    face = (z > 15) & (((x/12.4)**2+((y+66.5)/14.6)**2) < 1)
    retone(rgb, FUR, SKIN, face)
    eyes(rgb, (z > 19) & (y > -76.5), x, y, (6.2, -70.4), (4.3, 4.2), (255, 246, 220), lid, slope=.22, cover=-1.0, pupil=.44, look=.3)
    mix(rgb, (z > 28) & (np.hypot(X-2.4, (y+64)*1.2) < 1.35), DARK)
    if mouth:
        m = (z > 22) & ((x/7.4)**2+((y+55.4)/3.6)**2 < 1)
        mix(rgb, m, (92, 26, 38))
        mix(rgb, m & (y < -56.8), (250, 242, 220))
    else:
        # The mouth of a man who is asked about his feet.
        mix(rgb, (z > 21) & (np.abs(y+56.6-.045*x*x) < .85) & (X < 7.4), DARK)
    return rgb


def limb(points, k=5., **fur):
    return lambda _, x, y, z: shag(tube(x, y, z, points, k), x-points[0][0], y, z-points[0][2], **fur)


def hand(s):
    def field(_, x, y, z):
        u = (x-s*45)*s
        d = ellipsoid(u, y, z, (0, 27, 9), (6.6, 9, 8.4))
        for i, dz in enumerate((-4.4, -.4, 3.6)):
            d = blend(d, capsule(u, y, z, (0, 32, 8+dz), (-2.4, 41-abs(dz)*.3, 10+dz), 3.0, 2.6), 1.2)
        return blend(d, capsule(u, y, z, (-2, 26, 15), (-5, 33, 18), 2.8, 2.4), 1.4)
    return field


def big_foot(s):
    def field(_, x, y, z):
        u = (x-s*17)*s
        d = blend(ellipsoid(u, y, z, (0, 54, -12), (9.6, 9.5, 11)), ellipsoid(u, y, z, (1.4, 56, 12), (14.6, 7.4, 17)), 8)
        d = blend(d, ellipsoid(u, y, z, (0, 47, -4), (9, 9, 11)), 7)
        for tx, tz, r in TOES:
            d = blend(d, ellipsoid(u, y, z, (tx, 61.4-r, tz), (r, r*.96, r*1.25)), 1.1)
        return np.maximum(d, y-FLOOR)
    return field


def foot_marks(s):
    def marks(_, x, y, z, rgb):
        u = (x-s*17)*s
        # Fur comes down over the instep, with a ragged edge.
        fur = (z < 3+3*np.sin(u*1.1)) & (y < 53+1.8*np.sin(z*.9+u))
        retone(rgb, SKIN, FUR, fur)
        for tx, tz, r in TOES:
            n = ((u-tx)/(r*.56))**2+((z-tz-r*.55)/(r*.55))**2
            top = y < 61.4-r*.95
            mix(rgb, top & (n < 1.6), SKIN.shadow)
            mix(rgb, top & (n < 1.), (226, 204, 176))
        return rgb
    return marks


BONES = {
    'torso': Bone((0, 8, -2), None, torso, (-52, -84, 52, 44), varies=True),
    'head': Bone((0, -50, 2), 'torso', head, (-40, -66, 46, 26), head_marks, layer=22, root=14, varies=True),
}
for s in (-1, 1):
    # The arm that is close to the viewer is in front of the body.
    f = 34 if s < 0 else -36
    BONES[f'arm_{s:+d}'] = Bone((s*29, -42, -4), 'torso', limb([(s*29, -42, -4, 13), (s*42, -10, -6, 10.5)], amp=3.4, long=14, n=9, seed=s), (-34, -26, 36, 50), layer=f, root=17, varies=True)
    BONES[f'fore_{s:+d}'] = Bone((s*42, -10, -6), f'arm_{s:+d}', limb([(s*42, -10, -6, 10.5), (s*45, 20, 6, 8.6)], amp=4.6, long=15, n=9, seed=s+3), (-28, -22, 34, 52), layer=f+1, root=13, varies=True)
    BONES[f'hand_{s:+d}'] = Bone((s*45, 20, 6), f'fore_{s:+d}', hand(s), (-24, -16, 28, 32), layer=f+.5, root=8, varies=True, tones=SKIN)
    g = 4 if s < 0 else -40
    BONES[f'thigh_{s:+d}'] = Bone((s*14, 12, -4), 'torso', limb([(s*14, 12, -4, 14), (s*17, 33, 4, 11.5)], amp=3.6, long=12, n=9, seed=s+5), (-34, -24, 38, 44), layer=g, root=17, varies=True)
    BONES[f'shank_{s:+d}'] = Bone((s*17, 33, 4), f'thigh_{s:+d}', limb([(s*17, 33, 4, 11.5), (s*17, 50, -6, 9.5)], amp=4.4, long=11, n=9, seed=s+8), (-28, -22, 32, 40), layer=g+1, root=13, varies=True)
    BONES[f'foot_{s:+d}'] = Bone((s*17, 50, -6), f'shank_{s:+d}', big_foot(s), (-32, -20, 48, 22), foot_marks(s), layer=g+.5, root=9, varies=True, tones=SKIN)


class Shy(Puppet):
    """A puppet that can be out of focus."""

    blur = 0

    def piece(self, c, view, name, at, degrees=0., *, variant=None, tones=None, track=None, loose=False):
        if not self.blur:
            return super().piece(c, view, name, at, degrees, variant=variant, tones=tones, track=track, loose=loose)
        bone, soft = self.bones[name], self.blur
        px, py, pz = bone.at
        x0, y0, x1, y1 = bone.box
        if view.turn < .6:
            x0, x1 = -max(-x0, x1), max(-x0, x1)
        pad = 8
        box = (x0-pad, y0-pad, x1+pad, y1+pad)
        decal = None if bone.marks is None else lambda x, y, z, rgb: bone.marks(variant, x+px, y+py, z+pz, rgb)
        with c.part(track or name, at=at, degrees=degrees, parent=None if loose else bone.parent, key=(name, variant, 'soft', soft, round(view.yaw, 2))):
            if c.cached:
                return
            image = paint(lambda x, y, z: bone.field(variant, x+px, y+py, z+pz), box, yaw=view.yaw, tilt=view.tilt, tones=bone.tones or self.tones, ink=view.lit(), decal=decal, root=bone.root, scale=3)
            # Premultiplied, so that the soft edge is not dark.
            a = np.asarray(image, float)
            a[..., :3] *= a[..., 3:]/255
            layers = [np.asarray(Image.fromarray(a[..., k].clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(soft*2.1)), float) for k in range(4)]
            alpha = layers[3]
            rgb = np.stack([v*255/np.maximum(alpha, 1) for v in layers[:3]], -1)
            out = np.concatenate([rgb.clip(0, 255), (alpha*max(0., 1-.17*max(0, soft-2)))[..., None]], -1).astype(np.uint8)
            image = Image.fromarray(out, 'RGBA')
            if c.s != 3:
                image = image.resize((round(image.width*c.s/3), round(image.height*c.s/3)), Image.Resampling.BICUBIC)
            c.local.image.alpha_composite(image, (round((c.center[0]+box[0])*c.s), round((c.center[1]+box[1])*c.s)))


PUPPET = Shy(TARGET_NAME, FUR, INK, BONES, home=YAW, center=CX, ground=GROUND, box=BODY_BOX, sink=4)
STEPS = {'foot_-1': 0., 'foot_+1': .5}


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    move: float = 0.
    breath: float = 0.
    look: float = 0.
    lean: float = 0.
    #: The stamp: the near foot in the air, and then down.
    lift: float = 0.
    down: float = 0.
    arms: float = 0.
    talk: float = 0.
    shrug: float = 0.
    hurt: float = 0.
    lid: int = 0
    mouth: bool = False
    dust: float = 0.
    soft: int = 0
    ahead: float = 0.


def pose(row, i, n):
    t = clock(row, i, n)
    if row == 'idle':
        # He sees that you look at his feet, and moves one behind the other.
        look = track(t, [(0, 0), (.42, 0), (.52, 1), (.80, 1), (.92, 0), (1, 0)])
        return Pose(t, breath=math.sin(math.tau*t), look=look, lid=1 if .30 < t < .345 or .66 < t < .70 else 0)
    if row in ('walk', 'run'):
        # The look at the camera of the famous film.
        look = track(t, [(0, 0), (.30, 0), (.45, 1), (.68, 1), (.85, 0), (1, 0)]) if row == 'walk' else 0.
        return Pose(t, move=.6 if row == 'walk' else 1., lean=7 if row == 'walk' else 17, look=look)
    if row == 'notice':
        # For a moment he is only a bad photograph.
        return Pose(look=track(t, [(0, 0), (.3, 1), (1, .5)]), shrug=math.sin(math.pi*t), lid=-1, soft=(0, 1, 2, 3, 3, 2, 1, 0, 0, 0, 0, 0)[min(i, 11)])
    if row == 'talk':
        w = math.tau*t
        return Pose(talk=1., shrug=.5+.5*math.sin(w), breath=math.sin(w*2), mouth=math.sin(w*3) > .1, look=.4+.3*math.sin(w), lid=0)
    if row in ('windup', 'attack_side'):
        s = i*.040/TOTAL
        u = s/A
        return Pose(lift=track(s, [(0, 0), (.50*A, .8), (.80*A, 1.), (.92*A, 1.05), (A, 0), (1, 0)]) if u < 1 else 0.,
                    down=track(s, [(0, 0), (.92*A, 0), (A, 1), (B+.10, 1), (B+.30, .2), (1, 0)]),
                    arms=track(s, [(0, 0), (.55*A, 1), (.92*A, 1.08), (A+.02, .1), (1, 0)]),
                    lean=track(s, [(0, 0), (.6*A, -11), (.92*A, -13), (A, 15), (B+.10, 13), (1, 0)]),
                    ahead=track(s, [(0, 0), (.9*A, 0), (A, 20), (B+.12, 20), (1, 0)]),
                    lid=-1 if u < 1.2 else 1 if u < 1.4 else 0, mouth=.35 < u < 1.35, dust=0. if s < A else max(0., 1-(s-A)/.30))
    if row == 'hit':
        return Pose(hurt=math.sin(math.pi*t), lid=1, mouth=True)
    return Pose()


def standing(p, yaw=YAW, *, walk_x=0.):
    c = scene(sys.modules[__name__])
    view = PUPPET.view(yaw)
    turn = view.turn
    wave = math.tau*p.t
    gait = RUN if p.move > .9 else WALK
    bx, by = PUPPET.base(view)
    bob = p.move*(4.2*math.cos(2*wave)+2.5)
    root = bx+turn*(p.lean*.5-9*p.hurt+p.ahead*.7)+walk_x, by+1.2*p.breath+bob+5*p.down+4*p.hurt-3*p.lift+3*p.shrug*p.talk
    deg = p.lean-9*p.hurt
    goals = {}
    for s in (-1, 1):
        foot = f'foot_{s:+d}'
        x, y = PUPPET.step(view, foot, gait if p.move else None, p.t, STEPS[foot])
        tip = 0.
        if p.move:
            # Heel first, and off the toes.
            u = (p.t+STEPS[foot]) % 1.
            tip = track(u, [(0, -16), (.10, 0), (gait.stance*.72, 0), (gait.stance, 20), (min(.98, gait.stance+.22), 6), (1, -16)])
            # The foot turns about its heel or its toes, not through the floor.
            y -= abs(math.sin(math.radians(tip)))*(30 if tip > 0 else 17)*turn*(u < gait.stance+.10 or u > .94)
        if s < 0 and (p.lift or p.down or p.ahead):
            x, y, tip = x+turn*(26*p.lift+p.ahead+10*p.down), y-46*p.lift, -26*p.lift
        goals[f'thigh_{s:+d}'] = (f'shank_{s:+d}', foot, (x+walk_x, y), 1. if turn < 0 else -1., tip)
        swing = -p.move*(30 if p.move > .9 else 23)*math.sin(wave+(0 if s < 0 else math.pi))
        hx, hy = PUPPET.step(view, f'hand_{s:+d}')
        place = hx+turn*(swing+p.lean*.4+3*p.talk)+walk_x, hy+bob*.5+1.4*p.breath-abs(swing)*.18
        if p.arms:
            up = root[0]+turn*(6-10*s), root[1]-104
            place = lerp_tuple(place, up, smoothstep(min(1., p.arms)))
        if p.shrug and (p.talk or s < 0):
            # Both palms out: what about the rest of me?
            place = lerp_tuple(place, (root[0]+turn*(34-14*s), root[1]-20-8*(s < 0)), p.shrug*(.9 if p.talk else .35))
        goals[f'arm_{s:+d}'] = (f'fore_{s:+d}', f'hand_{s:+d}', place, None, -30*p.arms-38*p.shrug*p.talk)
    world = PUPPET.solve(view, root, deg=deg, goals=goals,
                         rot={'head': -deg*.8-10*p.hurt-5*p.look+6*p.down+4*p.talk*math.sin(wave*2)}, shift={'head': (5*p.move-3*p.look, 2*p.move)})
    v = {n: 0 for n in BONES}
    v['head'] = (p.lid, p.mouth)
    PUPPET.blur = p.soft
    try:
        PUPPET.paint(c, view, world, variants=v)
    finally:
        PUPPET.blur = 0
    if p.dust:
        at = world['foot_-1'][0]
        puffs(c, (at[0]+turn*14, 0), p.dust, 40, GROUND)
        if p.dust > .74:
            star(c, 'blow', (at[0]+turn*30, GROUND-14), 44*(p.dust-.40), '#fff2cc', 9)
    return c


def footprint(c, k):
    """What is left: one print in the ground."""
    if k <= 0:
        return
    with c.part('print', at=(CX+44, GROUND-5), key=('print', round(k*8))):
        ink, dust = (46, 30, 30, round(235*k)), (150, 118, 88, round(200*k))
        c.oval((0, 0), 33, 6.4, dust, None)
        c.oval((-14, 0), 9.5, 3.4, ink, None)
        c.oval((3, 0), 15, 4.2, ink, None)
        for x, y, r in ((20.5, 2.4, 3.6), (23, -.2, 2.7), (22.4, -2.4, 2.3), (20, -3.8, 2.0), (17, -4.7, 1.8)):
            c.oval((x, y), r*1.2, r*.72, ink, None)


def dying(t):
    """A last sad look, two steps, and he is out of focus and then not there."""
    if t < .24:
        u = t/.24
        return standing(Pose(hurt=math.sin(math.pi*min(1., u*1.3))*(u < .77), look=u, lid=1 if u < .5 else 0, mouth=u < .5))
    u = (t-.24)/.46
    if u < 1:
        soft = min(7, int(max(0., u-.18)*10))
        c = standing(Pose(t=(u*1.25) % 1., move=.6, lean=7, look=track(u, [(0, 1), (.2, .3), (.4, 1), (1, 1)]), soft=soft), walk_x=-14+58*u)
        footprint(c, smoothstep((u-.6)/.4))
        return c
    c = scene(sys.modules[__name__])
    footprint(c, 1.)
    if t < .86:
        puffs(c, (CX+44, 0), 1-(t-.70)/.16, 12, GROUND, count=4)
    return c


def render_frame(row, i, n):
    if row in ('death', 'death_idle'):
        return dying(1. if row == 'death_idle' else clock(row, i, n)).finish()
    return standing(pose(row, i, n), turn_yaw(YAW, i, n) if row == 'turnaround' else YAW).finish()


TRAITS = ['cryptid', 'ape', 'peaceful', 'heavy']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Sasquatch'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True}}, 'actions': {'default_preset': 'bare_hands'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}}, 'tags': TRAITS,
    'authoring_description': 'A tall shaggy cryptid with a crest, long arms and two very large bare feet.',
    'gameplay_description': 'He keeps away and is not angry until someone talks about his feet. Then he stamps. On defeat he goes out of focus and leaves one footprint.',
    'animation_bindings': {
        **{key: {'animation': row, 'events': []} for key, row in (
            ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'), ('locomotion.turnaround', 'turnaround'),
            ('interaction.talk', 'talk'), ('combat.notice', 'notice'), ('combat.windup', 'windup'), ('combat.hurt', 'hit'), ('combat.death', 'death'))},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': A, 'event': 'hitbox_active_start', 'source': 'sasquatch.stamp'}, {'t': B, 'event': 'hitbox_active_end', 'source': 'sasquatch.stamp'}]}}}


def render(out_dir, **opts):
    return publish(PUPPET, ROWS, render_frame, out_dir, ACTOR_METADATA, frame_size=FRAME_SIZE, gaits={'walk': WALK, 'run': RUN}, parents={'print': None})


TARGETS = {TARGET_NAME: {'render': render, 'actor_metadata': ACTOR_METADATA}}
