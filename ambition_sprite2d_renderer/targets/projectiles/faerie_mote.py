"""A small luminous seed travelling point-first along local +x."""
from pathlib import Path
import math
from ...authoring.common_draw import Canvas, draw_star as star
from ...authoring.rig import frame_phase as phase
from ...authoring.sheet_build import build_sheet

TARGET_NAME='faerie_mote'
FRAME_SIZE=(64,36)
ROWS=[('travel',8,55)]
ACTOR_METADATA={'actor':{'character_id':'prop_faerie_mote','display_name':'Faerie Mote'},
                'tags':['projectile','fantasy','fey']}


def _render_frame(anim,i,n):
    t=math.tau*phase(i,n,True)
    c=Canvas(FRAME_SIZE)
    # A small animated shimmer is a legitimate whole-projectile flipbook.
    c.poly([(5,18),(24,12),(36,9),(50,18),(36,27),(24,24)],'#a5cfa8',None)
    c.poly([(13,18),(31,14),(43,12),(50,18),(43,24),(31,22)],'#e3e6ac',None)
    r=7.2+.9*math.sin(t)
    c.oval((43,18),r+4,r,'#65977d','#547d68',1.15)
    c.oval((43,18),r+1,r-1,'#f1e8ab',None)
    star(c,(43,18),r*.82,'#fff8d3',None,4,angle=45+22*math.sin(t))
    return c.finish()


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]
