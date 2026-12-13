"""A little Barrow Boy ghost, with a continuous floating body and separate arms."""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.rig import frame_phase, smooth_track
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box
from ._sheet_ghost_cloth import shape, fold

TARGET_NAME = 'barrow_boy'
FRAME_SIZE = (160, 160)
BODY_BOX = (55, 19, 106, 126)
INK = '#344e58'
PALE = '#d8ede6'
LIGHT = '#f0fff5'
SHADE = '#90bebc'
FAR = '#77a6a8'
TUNIC = '#adcfc5'
ROWS = [('idle', 12, 110), ('walk', 12, 90), ('run', 12, 70),
        ('fly_idle', 12, 110), ('fly', 12, 80), ('turnaround', 5, 100),
        ('talk', 8, 105), ('interact', 8, 95), ('notice', 6, 80),
        ('windup', 6, 80), ('attack_side', 8, 75), ('hit', 6, 85),
        ('death', 10, 90), ('death_idle', 1, 200)]
TWEENS = ['idle', 'walk', 'run', 'fly_idle', 'fly', 'talk']
ACTOR_METADATA = {
    'actor': {'character_id': 'npc_moor_eli', 'display_name': 'Eli'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Floating',
             'mass_class': 'Light', 'locomotion_hint': 'Hover', 'traits': ['ghost']},
    'actions': {'default_preset': 'peaceful_float'},
    'brain': {'default_preset': 'stand_still'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {key: {'animation': row, 'events': []} for key, row in [
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.fly', 'fly'), ('locomotion.turnaround', 'turnaround'),
        ('interaction.talk', 'talk'), ('interaction.use', 'interact'),
        ('action.melee.primary', 'attack_side'), ('action.melee.forward', 'attack_side'),
        ('combat.hurt', 'hit'), ('combat.death', 'death')]},
    'tags': ['ghost', 'civilian'],
    'authoring_description': 'A small ghost with a round face, a simple tunic and a wispy tail. Not a person under a sheet.',
}


def scene(row, index, count, view):
    t = frame_phase(index, count, row in TWEENS)
    w = math.tau * t
    front = view == 'front'
    side = 0 if front else 1 if view == 'quarter' else 2
    bob = 2.5 * math.sin(w)
    dx = 0.
    reach = 0.
    tilt = 0.
    blink = row in ('idle', 'fly_idle') and index in (8, 9)
    talk = row == 'talk' and math.sin(w * 2) > 0
    if row in ('walk', 'run', 'fly'):
        tilt = 7 if row == 'walk' else 13
        reach = 6 * math.sin(w)
    elif row in ('notice', 'interact'):
        reach = 28 * math.sin(math.pi * t)
    elif row == 'windup':
        reach = -32 * t
    elif row == 'attack_side':
        pulse = smooth_track(t, [(0,0),(.32,1),(.60,1),(1,0)])
        reach = 65 * pulse
        dx = 7 * pulse
        tilt = 9 * pulse
    elif row == 'hit':
        pulse = math.sin(math.pi * t)
        dx = -7 * pulse
        reach = 25 * pulse
        tilt = -15 * pulse
        blink = True
    if row in ('death', 'death_idle'):
        k = t if row == 'death' else 1.
        bob = -13 * k
        reach = 25 * k
        blink = True
    c = PartScene(sys.modules[__name__], subpixel=True)
    root = (80 + dx, 88 + bob)
    c.bind('body', root, degrees=tilt)
    c.attach('far_arm', 'body', offset=(-18,-13), degrees=140 + reach*.3)
    c.attach('near_arm', 'body', offset=(17,-13), degrees=35 - reach)
    # Arms are articulated independently of the wisp. Keep the nearer arm
    # in front of the tunic, and the other one behind.
    with c.part('far_arm', key='far_arm'):
        shape(c, [(-5,-4),(4,-4),(10,0),(17,3),(19,7),(17,10),(12,9),(6,6),(-5,5)], FAR, INK, 1.5)
    curl = round(4 * math.sin(w + .7), 1)
    with c.part('body', key=('body', curl, side)):
        shape(c, [(-19,-25),(-22,-12),(-19,3),(-12,16),(-6,26),
                  (-1+curl,33),(10+curl,35),(7+curl,28),(15,14),(20,3),
                  (22,-10),(17,-25)], TUNIC, INK, 1.7)
        shape(c, [(-16,-18),(-15,-4),(-10,7),(-7,15),(-15,9),(-20,-4)], PALE, None)
        shape(c, [(16,-18),(17,-3),(11,13),(4+curl,27),(10+curl,30),(15,17),(20,2)], SHADE, None)
        fold(c, [(-9,-3),(-7,6),(-4,12)], LIGHT, 1.6)
        fold(c, [(1,2),(4,11),(1,21)], FAR, 1.0)
        # Simple collar, not a cloth hood.
        shape(c, [(-13,-23),(0,-16),(13,-23),(10,-25),(0,-21),(-10,-25)], LIGHT, INK, .8)
    c.attach('head', 'body', offset=(0,-40))
    shift = 0 if front else 3 if side == 1 else 6
    with c.part('head', key=('head', view, blink, talk)):
        shape(c, [(-23,-3),(-20,-17),(-9,-25),(4,-26),(17,-20),(24,-8),
                  (23,7),(16,17),(3,21),(-11,17),(-20,10)], PALE, INK, 1.7)
        shape(c, [(-19,-12),(-12,-21),(1,-23),(11,-19),(-3,-17),(-13,-10)], LIGHT, None)
        shape(c, [(-20,-12),(-15,-22),(-4,-28),(5,-25),(16,-27),(19,-20),
                  (12,-15),(8,-19),(0,-12),(-5,-17),(-16,-10)], SHADE, INK, 1.0)
        for x, rx in [(-9+shift, 3.8), (8+shift, 3.8 if front else 2.7)]:
            if blink:
                fold(c, [(x-rx,-1),(x,1),(x+rx,-1)], INK, 1.4)
            else:
                c.oval((x,-1),rx,5.2,INK,None)
                c.disk((x-1,-3),1.0,LIGHT,None)
        if talk:
            c.oval((shift,10),4,3,INK,None)
        else:
            fold(c, [(shift-4,9),(shift,11),(shift+4,9)], INK, 1.3)
    with c.part('near_arm', key='near_arm'):
        shape(c, [(-5,-4),(4,-4),(10,0),(17,3),(19,7),(17,10),(12,9),(6,6),(-5,5)], PALE, INK, 1.5)
        fold(c, [(0,-1),(8,2),(14,4)], LIGHT, 1.)
    return c


def render_frame(row, index, count):
    if row == 'turnaround':
        view = 'front' if index == 2 else 'quarter' if index in (1,3) else 'side'
        image = rigdoc.faded_canvas(scene('idle', 0, 12, view).finish(), .94)
        return rigdoc.mirrored_canvas(image) if index < 2 else image
    image = scene(row, index, count, 'quarter').finish()
    alpha = .94
    if row == 'death':
        alpha *= max(0.04, 1 - frame_phase(index,count,False))
    elif row == 'death_idle':
        alpha = .04
    return rigdoc.faded_canvas(image, alpha)


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    transforms = {}
    out = build_sheet(target=TARGET_NAME, rows=ROWS, render_fn=render_frame,
        out_dir=out_dir, frame_size=FRAME_SIZE, auto_crop=False,
        actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h: body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={row:row for row,_,_ in ROWS}, pose_bodies='authored',
        parts=True, frame_transform_out=transforms, tween_rows=TWEENS,
        track_parents={'head':'body', 'near_arm':'body', 'far_arm':'body'})
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, out, transforms, out_dir,
        tween_rows=TWEENS, require_parts=True,
        track_parents={'head':'body','near_arm':'body','far_arm':'body'})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)] + list(parts.values())
