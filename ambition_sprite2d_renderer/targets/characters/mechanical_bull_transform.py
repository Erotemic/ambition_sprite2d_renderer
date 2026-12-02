"""Review the Mechanical Bull assembly and both directions of its form change."""
from pathlib import Path

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from . import _mechanical_bull_assembly as assembly


TARGET_NAME = "mechanical_bull_transform"
BASE_ROWS = [('idle',1,140), ('transform',assembly.BODY_FRAMES,assembly.FRAME_MS), ('robot_idle',1,140), ('revert',assembly.BODY_FRAMES,assembly.FRAME_MS)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Mechanical Bull / Minotaur'},
    'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy','locomotion_hint':'Walk',
             'traits':['western','mechanical','bull','minotaur','wrf','prototype']},
    'visual': {'default_pose':'idle','portrait':{'animation':'robot_idle','frame':0}},
    'tags':['prototype','western','mechanical','bull','minotaur','wrf','transform'],
    'authoring_description':'A mechanical rodeo bull unfolds into a minotaur. Sliding shoulder yokes, folding hip carriers, articulated hoof-hands, a retracting muzzle and a hinged championship belt conserve the machine through both forms.',
    'gameplay_description':'Visual transformation study. Gameplay collision, combat and mode changes are not implemented.',
    'animation_bindings':{'default':{'animation':'idle','events':[]}},
}


def render_frame(row,i,n):
    base=MIRROR_OF.get(row,row);t=frame_phase(i,n,loop=False)
    if base=='idle':t=0.
    elif base=='robot_idle':t=1.
    elif base=='revert':t=1.-t
    return assembly.frame_at(t,-1 if row in MIRROR_OF else 1)


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=assembly.FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(assembly.BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=[],geometry_tracks=assembly.GEOMETRY_TRACKS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,tween_rows=[])
    return [Path(out[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
