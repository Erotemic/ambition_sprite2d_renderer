"""Oiler's max-power form: his face and fighter vocabulary on a larger rig.

Regenerate the view SVG and rig documents with scripts/build_oiler_buff_rig.py.
His attack rows are the brawler's own (``scripts/oiler_buff_brawler.py``), not
the caster's. `power_up` is a final-form flex/roar clip, not a gameplay
form-change operation.
"""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
from pathlib import Path

from . import oiler
from ...authoring import rigdoc
from ...authoring.rigdoc import RigDocument
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet

TARGET_NAME = 'oiler_buff'
RIG_DIR = Path(__file__).resolve().parent / 'rigged' / TARGET_NAME
#: His brawler rows (``scripts/oiler_buff_brawler.py``): frames and ms per
#: frame. A fight row is slaved to its move, so the frame count sets which
#: frames show the strike; the ms is the move's duration over the frames.
BRAWLER_ROWS = {
    'jab': (8, 42), 'jab_2': (8, 46), 'jab_3': (12, 46),
    'attack_side': (12, 49), 'attack_up': (12, 44), 'attack_down': (10, 50),
    'dash_attack': (14, 52), 'smash_forward': (16, 56), 'smash_up': (14, 57), 'smash_down': (14, 60),
    'air_neutral': (14, 57), 'air_forward': (14, 64), 'air_back': (10, 67), 'air_up': (10, 63),
    'air_down': (14, 62), 'special': (14, 54), 'special_air': (14, 54), 'special_side': (16, 62),
    'special_air_side': (12, 56), 'special_up': (14, 54),
    'special_down': (10, 45), 'grab': (8, 79), 'grab_dash': (10, 80), 'pummel': (4, 58),
    'throw_forward': (8, 46), 'throw_back': (10, 50), 'throw_up': (8, 50), 'throw_down': (8, 50),
}
#: His own rows, which the caster has no use for.
OWN_ROWS = ('jab_2', 'jab_3', 'special_air', 'special_air_side', 'grab_dash')
#: A charging smash draws its own windup, frozen (Melee's model), so he has
#: no shared ``smash_charge`` row: it would show one smash's windup for all.
BASE_ROWS = [(name, *BRAWLER_ROWS.get(name, (frames, ms))) for name, frames, ms in oiler.BASE_ROWS
             if name != 'smash_charge']
BASE_ROWS += [(name, *BRAWLER_ROWS[name]) for name in OWN_ROWS]
BASE_ROWS += [('power_up', 6, 90)]
ROWS = BASE_ROWS + [(oiler.MIRRORED.format(n), count, ms) for n,count,ms in BASE_ROWS]
MIRROR_OF = {oiler.MIRRORED.format(n):n for n,_,_ in BASE_ROWS}
CLIP_SOURCE = {**oiler.CLIP_SOURCE, 'power_up': ('oiler_front.rig.json', 'power_up'),
               # Brawler rows start with the side document's per-frame view schedule.
               **{name: ('oiler_side.rig.json', name) for name in BRAWLER_ROWS}}
ACTOR_METADATA = deepcopy(oiler.ACTOR_METADATA)
ACTOR_METADATA['actor'] = {'character_id':'npc_oiler_buff','display_name':'Oiler (Max Power)'}
ACTOR_METADATA['body']['mass_class'] = 'Heavy'
ACTOR_METADATA['body']['traits'] += ['variant']
ACTOR_METADATA['tags'] += ['variant']
ACTOR_METADATA['authoring_description'] = 'Oiler at max power: enormous muscular frame, bare upper body and torn blue-gold banyan, original head wrap and glasses.'
ACTOR_METADATA['gameplay_description'] = 'Alternate visual body form of Oiler. Gameplay transformation, power and timing are authored separately.'
# Retain the original expression and action vocabulary. Explicit sockets in the
# normal actor are not a fit for the widened form, so use its authored frame
# coordinates instead (logical pose-space units, before publication crop).
ACTOR_METADATA['sockets'] = {name: {'source':'explicit.profile.humanoid',
    'point':{'x':x,'y':y+oiler.FRAME_ORIGIN_Y}} for name,x,y in (
        ('head',64,24),('chest',64,50),('hand_l',42,78),('hand_r',86,78),
        ('speech_bubble',64,8),('tool_grip',86,78))}


@lru_cache(maxsize=5)
def _load_doc(filename):
    return RigDocument.load(RIG_DIR / filename)


#: The document of each view a brawler frame may be drawn in
#: (``Key.view`` in ``scripts/oiler_buff_brawler.py``).
VIEW_DOCS = {'side':'oiler_side.rig.json','three_quarter':'oiler_three_quarter.rig.json',
             'front':'oiler_front.rig.json'}


def frame_source(animation, frame_idx):
    """``(document, clip, mirrored)`` that draw a frame of a row. A brawler
    row that turns him names each frame's view (the side clip's ``views``);
    a left-facing row draws his left side, mirrored, and the front view
    (which has no left side) mirrored."""
    base=animation.removesuffix('~mirrored')
    filename,clip=CLIP_SOURCE[base]
    views=_load_doc(filename).clips.get(clip,{}).get('views') if filename=='oiler_side.rig.json' else None
    if views:
        filename=VIEW_DOCS[views[min(int(frame_idx),len(views)-1)]]
    mirrored=base!=animation
    if mirrored and filename in oiler.LEFT_SIDE_OF:
        filename=oiler.LEFT_SIDE_OF[filename]
    elif mirrored and not views:
        mirrored=False
    return _load_doc(filename),clip,mirrored


def _render_frame(animation, frame_idx, frame_count):
    base=animation.removesuffix('~mirrored')
    if base=='transform':
        from . import _oiler_transform
        return _oiler_transform.render_frame(True, frame_idx, frame_count, base != animation)
    if base=='turnaround':
        views=oiler.TURN_VIEWS if base==animation else oiler.TURN_VIEWS_MIRRORED
        filename,mirrored=views[frame_idx*len(views)//frame_count]
        doc,clip,frame_idx,frame_count=_load_doc(filename),base,0,1
    else:
        doc,clip,mirrored=frame_source(animation,frame_idx)
    frame=doc.render_frame(clip,frame_idx,frame_count,padding=(0,oiler.PAINT_PADDING_TOP,0,0))
    return rigdoc.mirrored_canvas(frame) if mirrored else frame


def render(out_dir: str | Path, **opts):
    del opts
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    # Use the existing part-first publisher and its interpolated locomotion.
    outputs=build_sheet(parts=True,frame_transform_out=transform,target=TARGET_NAME,
        rows=ROWS,render_fn=_render_frame,out_dir=out_dir,frame_size=oiler.FRAME_SIZE,
        auto_crop=True,crop_margin=4,actor_metadata=ACTOR_METADATA,
        sheet_tuning={'collision_scale':1.72},mirror_of=MIRROR_OF)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir)
    keys=('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview')
    return [Path(outputs[key]) for key in keys if outputs.get(key)]+list(parts.values())
