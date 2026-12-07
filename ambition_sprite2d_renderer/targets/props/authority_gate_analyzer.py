"""Portable GA gate analyzer, with a grip anchor and shared held-art geometry."""
from pathlib import Path
from PIL import ImageColor
from ...authoring.sheet_build import build_sheet
from ...core.draw import blending_draw
from .. import _gate_analyzer_art as art
from . import _held_prop_common as hp

TARGET_NAME='authority_gate_analyzer'
SHEET_FILES=tuple(f'{TARGET_NAME}_{suffix}' for suffix in ('spritesheet.png','spritesheet.yaml','spritesheet.ron','actor.ron'))
FRAME_SIZE=(76,64)
ROWS=[('idle',1,200)]

def at(x,y):return (19.+1.8*x,32.+1.8*y)

def _draw_frame(anim,frame_idx,nframes):
    if anim!='idle':raise ValueError(anim)
    im=hp.new_super(FRAME_SIZE);d=blending_draw(im)
    def coord(p):return tuple(hp.px(v) for v in at(*p))
    def poly(points,color,outline=None):
        q=[coord(p) for p in points];d.polygon(q,fill=ImageColor.getcolor(color,'RGBA'))
        if outline:d.line(q+[q[0]],fill=ImageColor.getcolor(outline,'RGBA'),width=3,joint='curve')
    def stroke(points,color,width):d.line([coord(p) for p in points],fill=ImageColor.getcolor(color,'RGBA'),width=max(1,round(hp.px(1.8*width))),joint='curve')
    art.draw(poly,stroke)
    return hp.finalize(im,FRAME_SIZE)

ANCHORS={key:at(*point) for key,point in [('grip',art.GRIP),('tip',art.TIP),('butt',art.BUTT)]}

def _frame_meta(anim,frame_idx,nframes):return hp.anchor_meta(ANCHORS)

ACTOR_METADATA={
    'actor':{'character_id':'prop_authority_gate_analyzer','display_name':'Gate Analyzer'},
    'body':{'body_plan':'Prop','body_kind':'Pickup','mass_class':'Light','locomotion_hint':'Pickup','traits':['prop','authority','diagnostic','pickup']},
    'brain':{'default_preset':'stand_still'},'actions':{'default_preset':'peaceful'},
    'animation_bindings':{'default':{'animation':'idle','events':[]}},
    'sockets':{key:{'source':f'{TARGET_NAME}.geometry','point':{'x':p[0],'y':p[1]}} for key,p in ANCHORS.items()},
    'tags':['prop','authority','diagnostic','pickup'],
}

def render(out_dir,**opts):
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_draw_frame,out_dir=Path(out_dir),frame_size=FRAME_SIZE,frame_meta_fn=_frame_meta,auto_crop=True,crop_margin=3,actor_metadata=ACTOR_METADATA)
    return [outputs[key] for key in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview') if outputs.get(key)]
