"""Detached chaos releases; normal strikes use the swing-space strike sheets."""
from functools import partial
import math
from ._character_vfx_common import Canvas,fade,make_spec,publish_catalog,publish_canonical,sheet_files
TARGET_NAME='mallory_chaos_vfx'
SHEET_FILES=sheet_files(TARGET_NAME)
FX={'cue_family':'mallory_chaos','residency':'OwnedByCharacter','fade':'OverItsLife'}
FRAME_SIZE=(144,144)
PALETTES={
 'malice':((61,9,30,255),(241,30,67,255),(255,238,222,255)),
 'heart':((142,25,37,255),(255,175,48,255),(255,250,204,255)),
}

def draw(c,p,*,form,kind):
    if p>=1:return
    dark,body,core=PALETTES[form];a=(1-p)**.72
    def filament(pts,w=1):
        for col,width,alpha in [(dark,10,.44),(body,5,.85),(core,1.5,1.)]:
            c.line(pts,fade(col,a*alpha),width*w)
    # Full release at frame zero, then the motion leaves a thinner wake.
    s=.68+.31*p
    if kind=='burst':
        for j in range(3):
            pts=[]
            for i in range(64):
                t=i/63*math.tau+j*.36
                x=56*math.sin(t)*s;y=31*math.sin(2*t)*s
                ang=j*.43+p*.25
                pts.append((72+x*math.cos(ang)-y*math.sin(ang),72+x*math.sin(ang)+y*math.cos(ang)))
            filament(pts,1-.18*j)
    elif kind=='lunge':
        for j in range(4):
            pts=[(14+114*t,72+(j-1.5)*7+18*(1-t)*math.sin(t*5.5+j*.8+p*2)) for t in [i/28 for i in range(29)]]
            filament(pts,1.-.15*j)
    elif kind=='ascent':
        for j in range(3):
            pts=[(72+30*(1-.5*t)*math.sin(t*math.tau*1.4+j*2+p*3),125-111*t) for t in [i/48 for i in range(49)]]
            filament(pts,.85)
    else:
        for j in range(3):
            r=25+30*p+j*4
            pts=[(72+r*math.cos(t),72+.67*r*math.sin(t)+4*math.sin(5*t+p*5)) for t in [i/80*math.tau for i in range(81)]]
            filament(pts,.80-.13*j)
    for j in range(12):
        t=j*2.399963;rr=(25+34*p)*(1-.3*(j%3));x=72+rr*math.cos(t);y=72+rr*math.sin(t)
        c.line([(x-3*math.cos(t),y-3*math.sin(t)),(x+4*math.cos(t),y+4*math.sin(t))],fade(core,a),1.6)

ROWS=[(f'mallory_{form}_{kind}',12,30) for form in PALETTES for kind in ('burst','lunge','ascent','wave')]
DRAWERS={f'mallory_{form}_{kind}':partial(draw,form=form,kind=kind) for form in PALETTES for kind in ('burst','lunge','ascent','wave')}
SPECS={name:make_spec('chaos','Finite chaos release in the direction of the authored strike.',relationship='release',size=136,mirror_x=('lunge' in name),orientation='facing' if 'lunge' in name else 'radial',placement='source' if ('lunge' in name or 'ascent' in name) else 'world',attachment='follow_source' if ('lunge' in name or 'ascent' in name) else 'world_locked_after_spawn') for name,_,_ in ROWS}
ORIGINS={name:(72.,72.) for name,_,_ in ROWS}

def render(out_dir,**opts):
    return publish_catalog(fx=FX,target_name=TARGET_NAME,display_name='Mallory Chaos Releases',character_context_id='npc_mallory',rows=ROWS,drawers=DRAWERS,specs=SPECS,origins=ORIGINS,out_dir=out_dir,frame_size=FRAME_SIZE,whole_frames=True)

def render_canonical(out_dir,**opts):
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE,crop_margin=72)
