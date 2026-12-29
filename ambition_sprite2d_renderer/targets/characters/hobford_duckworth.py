"""Duckworth, Hobford's shield-bearing adventurer, on the shared duck rig."""
from __future__ import annotations

import math
from dataclasses import replace
from pathlib import Path

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import fixed_pose_landmark, publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import richard_duckling as duck

TARGET_NAME = 'hobford_duckworth'
FRAME_SIZE = (duck.FRAME_W, duck.FRAME_H)
ROWS = [row for row in duck.ROWS if row[0] in {
    'idle', 'walk', 'run', 'crouch', 'jump', 'fall', 'land_hard', 'dash',
    'roll', 'swim', 'block', 'hit', 'death', 'talk', 'interact',
}] + [('attack_side', 8, 82), ('chair_sit_down', 6, 100),
      ('chair_sit_idle', 12, 150), ('chair_stand_up', 6, 100), ('chair_bite', 18, 100)]
GREEN = (42, 104, 83, 255)
GREEN_LIGHT = (77, 148, 112, 255)
BLUE = (75, 102, 148, 255)
BLUE_DARK = (44, 63, 99, 255)
BLUE_LIGHT = (118, 143, 176, 255)
LEATHER = (103, 70, 46, 255)
METAL = (169, 180, 182, 255)
SEATED = duck.Pose(x=-6.0, y=15.0, seated=1.0, wing_r=77.0, wing_l=78.0)
WOOD = (158, 114, 72, 255)
WOOD_DARK = (110, 73, 46, 255)


def paint_torso(d, x, y, sy):
    def q(p):
        return x + p[0], y + p[1] * sy
    duck._poly(d, [q((-16,2)), q((-28,4)), q((-19,11)), q((-12,8))], duck.FEATHER_SHADE, duck.OUTLINE, 1.)
    duck._ellipse(d, q((0,2)), 18, 25*sy, duck.FEATHER, duck.OUTLINE, 1.4)
    duck._poly(d, [q(p) for p in [(-14,-9),(12,-10),(17,17),(11,25),(-12,24),(-17,15)]], BLUE, duck.OUTLINE, 1.1)
    duck._poly(d, [q(p) for p in [(-14,-9),(-6,-7),(-5,20),(-12,23),(-17,15)]], BLUE_DARK, None)
    duck._line(d, [q((3,-8)), q((11,-6)), q((14,12))], BLUE_LIGHT, 1.1)
    duck._poly(d, [q(p) for p in [(-16,10),(16,10),(16,15),(-16,15)]], LEATHER, duck.OUTLINE, .7)
    duck._poly(d, [q(p) for p in [(-2,10),(3,10),(3,15),(-2,15)]], METAL, duck.OUTLINE, .6)
    duck._line(d, [q((-11,22)), q((10,23))], BLUE_LIGHT, 1.)


def paint_head(d, x, y):
    duck._ellipse(d, (x,y), 15.5, 14, GREEN, duck.OUTLINE, 1.3)
    duck._ellipse(d, (x+1,y-4), 11.6, 8.5, GREEN_LIGHT, None)
    duck._line(d, [(x-10,y+9),(x-2,y+12),(x+7,y+10)], duck.FEATHER_LIGHT, 2.1)


def paint_bill(d, x, y):
    duck._poly(d, [(x+10,y-2),(x+26,y-.5),(x+11,y+3)], duck.BILL_LIGHT, duck.OUTLINE, .9)
    duck._ellipse(d, (x+15,y-.8), .8,.5, duck.BILL_DARK, None)


def paint_shield(d):
    duck._ellipse(d, (18,18), 15, 16, METAL, duck.OUTLINE, 1.3)
    duck._ellipse(d, (18,18), 12, 13, WOOD, duck.OUTLINE_SOFT, .75)
    for x in (12,24):
        duck._line(d, [(x,8),(x,28)], WOOD_DARK, .85)
    duck._ellipse(d, (18,18), 4.3,4.3, METAL, duck.OUTLINE, .8)
    duck._ellipse(d, (17,16.8), 1.5,1.3, (220,226,224,255), None)
    for x,y in ((18,4),(31,18),(18,32),(5,18)):
        duck._ellipse(d, (x,y), .85,.85, duck.OUTLINE_SOFT, None)


def gear(fig, pose, near_tip):
    shield = duck._rig_piece((TARGET_NAME,'shield'), (36,36), (18,18), paint_shield)
    # Centre over the wing, rather than extending the collision body.
    fig.put(shield, (near_tip[0]-8, near_tip[1]-2), 'shield', -8 + .12*pose.wing_r)


COSTUME = duck.DuckCostume(TARGET_NAME, paint_torso, paint_head, paint_bill, gear, GREEN)
ACTOR_METADATA = {
    'actor': {'character_id':'npc_hobford_duckworth', 'display_name':'Duckworth'},
    'body': {'body_plan':'AvianBiped', 'body_kind':'Standard', 'mass_class':'Light', 'locomotion_hint':'Walk', 'traits':['bird']},
    'actions': {'default_preset':'bare_hands'},
    'brain': {'default_preset':'patrol_peaceful'},
    'visual': {'default_pose':'idle', 'portrait':{'animation':'idle','frame':0}},
    'animation_bindings': {key:{'animation':row,'events':[]} for key,row in [
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('traversal.jump','jump'), ('traversal.fall','fall'), ('traversal.swim','swim'),
        ('action.melee.primary','attack_side'), ('action.melee.forward','attack_side'),
        ('action.defense.block','block'), ('action.defense.roll','roll'),
        ('interaction.talk','talk'), ('interaction.use','interact'),
        ('damage.hit','hit'), ('lifecycle.death','death')]},
    'tags':['bird','adventurer'],
    'authoring_description':'A mallard in a blue adventuring tunic with a round wooden shield. No academic clothes, spectacles, notebook or meme effects.',
}


def render_frame(row, index, count):
    pose = duck._pose(row, index, count)
    if row in ('chair_sit_down', 'chair_sit_idle', 'chair_stand_up'):
        progress = index / max(1, count - 1)
        if row == 'chair_stand_up':
            progress = 1.0 - progress
        if row == 'chair_sit_idle':
            progress = 1.0
        seated = progress * progress * (3.0 - 2.0 * progress)
        gesture = math.sin(index / count * math.tau) ** 2 if row == 'chair_sit_idle' else 0.0
        pose = replace(SEATED, x=SEATED.x * seated, y=SEATED.y * seated, seated=seated,
                       wing_r=42.0 + (SEATED.wing_r - 42.0) * seated,
                       wing_l=118.0 + (SEATED.wing_l - 118.0) * seated - 9.0 * gesture)
    if row == 'attack_side':
        t = index/max(1,count-1)
        thrust = math.sin(math.pi*t)**2
        pose = replace(pose, x=3*thrust, lean=7*thrust, wing_l=118+22*thrust,
                       wing_r=42-65*thrust, eye_closed=False)
    if row == 'block':
        pose = replace(pose, wing_r=-12, wing_l=130)
    if row == 'chair_bite':
        progress = index / max(1, count - 1)
        lift = math.sin(math.pi * progress) ** 2
        pose = replace(SEATED, wing_l=SEATED.wing_l - 132 * lift,
                       beak_open=.55 * lift, eye_closed=.44 < progress < .58)
    # Do not inherit the lecturer's effects or equipment.
    image = Image.new('RGBA', (FRAME_SIZE[0]*duck.SUPER, FRAME_SIZE[1]*duck.SUPER))
    duck._draw_character(image, pose, COSTUME)
    if pose.alpha < .999:
        image = rigdoc.faded_canvas(image, max(0.,pose.alpha))
    return rigdoc.downsampled_canvas(image, FRAME_SIZE, Image.Resampling.LANCZOS)


def render(out_dir, **opts):
    out_dir = Path(out_dir)
    transforms = {}
    out = build_sheet(parts=True, frame_transform_out=transforms, target=TARGET_NAME,
        rows=ROWS, render_fn=render_frame, out_dir=out_dir, frame_size=FRAME_SIZE,
        auto_crop=False, body_metrics_fn=lambda w,h: body_metrics_for_box((34,24,94,116),w,h),
        actor_metadata=ACTOR_METADATA, animation_key_map={row:row for row,_,_ in ROWS},
        sheet_tuning={'collision_scale':1., 'frame_sample_inset':1})
    contact = (64.0 + SEATED.x, 70.0 + SEATED.y + 25.0)
    parts = publish_rig_flipbook(TARGET_NAME, ROWS, render_frame, out, transforms, out_dir, require_parts=True,
                                 gait_cycle_px={row: gait[0] for row, gait in duck.GAITS.items()},
                                 landmarks=lambda flipbook: {
                                     name: frames
                                     for row in ('chair_sit_idle', 'chair_bite')
                                     for name, frames in fixed_pose_landmark(
                                         flipbook, row, 'seat', contact, transforms).items()
                                 })
    return [Path(out[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)] + list(parts.values())
