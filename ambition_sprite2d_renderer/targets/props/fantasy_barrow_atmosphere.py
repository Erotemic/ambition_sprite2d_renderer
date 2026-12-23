"""Small XY flipbooks for the Barrows. No collision or light state."""
from functools import lru_cache
from math import sin, cos, pi, tau
from pathlib import Path
from random import Random

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet


def flame(c, x, base, phase, *, height=13, width=3.5, offset=0):
    """Keep the wick fixed. Change only the outline and hot core."""
    t=phase+offset
    h=height*(1+.105*sin(t)+.045*sin(3*t+.4))
    bend=width*(.31*sin(2*t+.5)+.13*sin(t))
    a=width*(1+.08*cos(t))
    c.poly([(x,base),(x-a*.67,base-1),(x-a,base-h*.42),
            (x+bend*.45,base-h*.76),(x+bend,base-h),
            (x+a*.79,base-h*.46),(x+a*.67,base-1)], '#edaf57', None)
    c.poly([(x,base-1),(x-a*.43,base-2),(x+bend*.35,base-h*.64),
            (x+a*.48,base-h*.27),(x+a*.43,base-2)], '#ffedb4', None)


@lru_cache(maxsize=192)
def painted_frame(size, painter, index, count, density):
    if density not in (1,2,3) or not 0<=index<count:
        raise ValueError('Invalid ambient frame or density')
    c=Canvas(size,super_scale=3*density)
    painter(c,tau*index/count)
    return c.image.resize(tuple(v*density for v in size),Image.Resampling.LANCZOS)


def animated_target(name, size, painter, count, ms, *, top=False, trim=True, density=1, texels=None):
    """Publish the same frame and timing that the source preview uses.

    ``density`` is the samples per unit of the frame. ``texels`` tells the
    publisher the samples per unit of the room, for its reduced tiers."""
    def render(out_dir, **_):
        Path(out_dir).mkdir(parents=True,exist_ok=True)
        w,h=(n*density for n in size)
        def meta(*_):
            anchors={'foot':{'x':w/2,'y':h-4.0*density}}
            if top: anchors['attachment']={'x':w/2,'y':0.0}
            return {'anchors':anchors,'forward':{'x':0.,'y':-1.},'angle_deg':0.}
        out=build_sheet(target=name,rows=[('idle',count,ms)],
                        render_fn=lambda row,i,n:painted_frame(size,painter,i,count,density),
                        frame_size=(w,h),frame_meta_fn=meta,out_dir=Path(out_dir),
                        auto_crop=False,trim=trim,row_looping={'idle':True})
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render, **({'texels_per_unit':texels} if texels else {})}


def stream(c, phase):
    """Thin moving highlights over the existing cistern stream."""
    w,h=c.size; cx=w/2
    for i,(dx,count) in enumerate(((-6,3),(1,4),(6,5))):
        period=60/count
        for j in range(count):
            y=6+(j*period+phase/tau*period+4*i)%60
            if y>=51: continue
            length=min(7+i*2,54-y)
            alpha=round(122*min(1,(y-5)/5,(54-y)/6))
            if length>0 and alpha>0:
                c.line([(cx+dx,y),(cx+dx+.5,y+length)],(199,239,223,alpha),1.4)
    # Foam remains at the receiving waterline, not at the top of the stream.
    for i in range(5):
        t=(phase/tau+i/5)%1
        x=cx+(-1 if i%2 else 1)*(5+8*t)
        y=59-4*sin(pi*t)
        c.oval((x,y),1.6+1.5*t,.7,(193,235,219,round(115*sin(pi*t))),None)


def drip(c, phase):
    """A bead forms, falls, then disappears. Most of the cycle is quiet."""
    w,h=c.size; x=w/2; t=phase/tau
    # A small attached bead remains when no drop is falling.
    c.oval((x,6),.8,.95+.65*sin(pi*t)**2,(148,191,181,100),None)
    if .30<=t<.92:
        u=(t-.30)/.62
        y=7+(h-16)*u*u
        alpha=round(185*min(1,(1-u)*7))
        c.oval((x,y),1.15,1.8+2.5*u,(169,215,200,alpha),None)
        c.line([(x-.3,y-1),(x-.3,y+.8)],(224,243,218,alpha),.65)


def grit(c, phase):
    """Occasional tiny grains shed from a fracture, without moving the rock."""
    w,h=c.size; rng=Random(2914)
    for i in range(3):
        x=w/2+rng.uniform(-10,10); radius=rng.uniform(.6,1.05)
        t=(phase/tau+i*.07)%1
        if not .24<t<.63: continue
        u=(t-.24)/.39
        y=6+(h-15)*u*u
        alpha=round(110*sin(pi*u))
        c.disk((x+sin(4*u+i)*1.8,y),radius,(171,156,129,alpha),None)


# Logical sizes are stable through the full loop, including quiet frames.
EFFECTS={
    'fantasy_barrow_cistern_flow': ((40,68),stream,12,90),
    'fantasy_barrow_seep_drip': ((20,112),drip,24,160),
    'fantasy_barrow_falling_grit': ((40,100),grit,32,180),
}
SCENE_ASSETS={name:{'size':size,'idle_frames':count,'frame_ms':ms}
              for name,(size,painter,count,ms) in EFFECTS.items()}
ROLES={name:'backdrop' for name in EFFECTS}
TARGETS={name:animated_target(name,size,painter,count,ms,top=True,trim=False)
         for name,(size,painter,count,ms) in EFFECTS.items()}


def source_frame(target,row,index,density=1):
    if row!='idle': raise ValueError('Ambient effects have only an idle row')
    size,painter,count,_=EFFECTS[target]
    return painted_frame(size,painter,index,count,density),size
