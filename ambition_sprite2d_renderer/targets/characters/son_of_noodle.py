"""Son of Noodle, a new incarnation of the Flying Spaghetti Monster.

One publication target contains eight authored view rigs. The gameplay boss
and its attack logic are separate future work. Do not replace the first FSM.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_hierarchy import rig_track_parents
from ...authoring.rigdoc import RigDocument
from ...authoring.sheet_build import build_sheet, write_canonical

TARGET_NAME = 'son_of_noodle'
RIG_DIR = Path(__file__).with_name('rigged') / TARGET_NAME
ART_DIR = Path(__file__).resolve().parents[2] / 'data/characters' / TARGET_NAME
FRAME_SIZE = (920, 780)

@lru_cache(maxsize=8)
def doc(view):
    return RigDocument.load(RIG_DIR / f'{view}.rig.json')

# Each directional row selects its own projected geometry. Alternate facings
# preserve the sash on the anatomical left shoulder; never flip that costume.
BASE_ROWS = doc('three_quarter').rows()
AXIAL = {'idle_front':'front','idle_side':'side',
         'idle_back_three_quarter':'back_three_quarter','idle_back':'back'}
ROWS = BASE_ROWS + [(name,*doc(view).rows()[0][1:]) for name,view in AXIAL.items()]
MIRROR_OF = {name+'~mirrored':name for name,_,_ in ROWS}
ROWS += [(name+'~mirrored',count,ms) for name,count,ms in ROWS.copy()]


def source(row):
    base = row.removesuffix('~mirrored')
    alt = base != row
    view = AXIAL.get(base,'three_quarter')
    if alt and view not in ('front','back'):
        view = 'left_'+view
    return doc(view), 'idle' if base in AXIAL else base


def render_frame(row,index,count):
    d,clip = source(row)
    return d.render_frame(clip,index,count)


ACTOR_METADATA = {
    'actor': {'character_id':'npc_son_of_noodle','display_name':'Son of Noodle'},
    'visual': {'default_pose':'idle','canonical_source':'ambition_sprite2d_renderer/data/characters/son_of_noodle/three_quarter.svg',
               'portrait':{'face_guide':{'center':{'x':478,'y':188},'size':{'width':300,'height':282},'source_size':{'width':920,'height':780}}}},
    'tags':['boss','noodle','deity','multipart','svg_rigged'],
    'authoring_description':'The Flying Spaghetti Monster returns in a towering humanoid body of woven pasta. Meatball eyes, a radiant ring, ceremonial robes and a sacred bowl emblem give him a divine silhouette. His strength is expressed in the weight of the poses, not equipment.',
    'animation_bindings': {
        'default':{'animation':'idle','events':[]},
        'locomotion.walk':{'animation':'walk','events':[]},
        'locomotion.run':{'animation':'walk','events':[]},
        'action.melee.primary':{'animation':'attack_side','events':[]},
        'damage.hit':{'animation':'hurt','events':[]},
        'lifecycle.death':{'animation':'death','events':[]},
    },
}


def body_metrics(w,h):
    # Logical body excludes the halo, trailing noodles and arm reach.
    return {'body_pixel_bbox':{'x':337,'y':184,'w':246,'h':536},
            'feet_pixel':{'x':460.,'y':720.},
            'feet_anchor_norm':{'x':round(460/w-.5,6),'y':round(.5-720/h,6)}}


def render_canonical(out_dir,**opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,Path(out_dir),frame_size=FRAME_SIZE)


def render(out_dir,**opts):
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    # Use the publisher's part hierarchy so eyes, wrists, limbs and cloth
    # interpolate relative to their articulated parents. Switched hand and
    # mouth rasters remain stepped on action rows to avoid double drawings.
    documents=[doc(p.stem.removesuffix('.rig')).data for p in sorted(RIG_DIR.glob('*.rig.json'))]
    parents=rig_track_parents(documents)
    pose_tracks=sorted({p['name'] for d in documents for p in d['parts']})
    tween_rows=[name for name,_,_ in ROWS if name.removesuffix('~mirrored') in {'idle','walk',*AXIAL}]
    looping={name:source(name)[0].clips[source(name)[1]]['loop'] for name,_,_ in ROWS}
    frame_transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
                        frame_size=FRAME_SIZE,auto_crop=False,trim=False,parts=True,
                        frame_transform_out=frame_transform,actor_metadata=ACTOR_METADATA,
                        body_metrics_fn=body_metrics,mirror_of=MIRROR_OF,tween_rows=tween_rows,
                        pose_tracks=pose_tracks,track_parents=parents,row_looping=looping)
    products=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,frame_transform,out_dir,
                                  tween_rows=tween_rows,track_parents=parents,require_parts=True)
    keys=('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview')
    return [Path(outputs[k]) for k in keys if outputs.get(k)] + list(products.values())

TARGETS={TARGET_NAME:{'render':render,'render_canonical':render_canonical,
                      'actor_metadata':ACTOR_METADATA,
                      'data':[*sorted(RIG_DIR.glob('*.rig.json')),*sorted(ART_DIR.glob('*.svg'))]}}
