"""Fia's Void field, drawn independently of her humanoid rig.

All effect geometry is in published frame pixels. The body is composited
through rigdoc so its named tracks remain recorded; effects are separate
raster layers and never become the actor's collision geometry. No color,
liquid, or random state is used. Each looping row is periodic in its phase.
"""
from __future__ import annotations

from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageChops
from ...authoring import rigdoc
from ...core.measure import visible_bbox

VOID_LEVELS = {'fia_void': 1.0, 'fia_descent_void': 1.65}
#: The void's field around a look: the void forms', and touched Fia's when she
#: draws on it (her powered look keeps her touched poses).
FIELD_LEVELS = {**VOID_LEVELS, 'fia_partial_void': 0.6}


def _smooth(x):
    x = max(0., min(1., x))
    return x*x*(3-2*x)


def _arc(a,b,c,d,n=24):
    return [tuple((1-t)**3*a[k]+3*(1-t)**2*t*b[k]+3*(1-t)*t*t*c[k]+t**3*d[k]
                  for k in range(2)) for t in (j/n for j in range(n+1))]


#: The field is painted once for each step of its clock, its size and its
#: strength, and every frame that shows that step uses the same picture.
PHASES = 8
#: A body at least this tall (pixels) gets the field of this height: standing,
#: crouching, and lying or curled up.
HEIGHTS = ((205, 240.), (160, 195.), (0, 130.))
HALF_WIDTH = 56.
#: From the middle of the painted field to its left and right edges, and from
#: the ground to its bottom edge.
REACH, BELOW = 136, 14
#: The glow around her outline is painted this many times smaller.
GLOW_SCALE = 3


@lru_cache(maxsize=256)
def drift(phase, level, H, amount, surge, mirrored):
    """The part of the field that floats around her: a glow with the blades,
    shears and far fragments, and the near fragments. The ground is ``BELOW``
    pixels above the bottom edge, and her middle is at ``REACH``."""
    w=2*REACH
    rise=(25. if level<1.2 else 55.)+22.*surge
    h=round(H+rise)+24+BELOW
    size=(w,h)
    cx=REACH if not mirrored else w-1-REACH
    ground=h-BELOW
    top=ground-H-rise
    half=HALF_WIDTH
    K=2
    back=Image.new('RGBA',(w*K,h*K));front=Image.new('RGBA',back.size)
    bd=ImageDraw.Draw(back);fd=ImageDraw.Draw(front)
    def point(x,y):
        return (round((w-1-x if mirrored else x)*K),round(y*K))
    def color(v,a):return (v,v,v,round(max(0,min(255,a*amount))))
    def poly(draw,pts,v,a):draw.polygon([point(*p) for p in pts],fill=color(v,a))
    def line(draw,pts,v,a,width=1.):
        draw.line([point(*p) for p in pts],fill=color(v,a),width=max(1,round(K*width)),joint='curve')
    def bound(x):return min(w-6.,max(6.,x))
    # Swept, asymmetrical energy blades. Broad luminous interiors and
    # intermittent dark fissures are more legible than a bundle of lines.
    # Geometry is sampled at the same phase across all facing views.
    count=4 if level<1.2 else 7
    for side in (-1,1):
        for i in range(count):
            a=math.tau*(phase+i*.173+(.31 if side>0 else .07))
            f=(i+.5)/count
            foot=ground-H*(.04+.15*i/count+.11*(i%3)+(.07 if side<0 else 0.))
            reach=(.40,.71,.94,.55,.83,1.08,.69,.96)[i]
            reach*=(.88 if side<0 else 1.0)*(1.+.22*surge)
            tip_y=max(top,foot-H*reach+10*math.sin(a))
            spread=half*(.64+.36*f)+7+9*level
            base=bound(cx+side*(half*.16+6+6*i/count))
            tip=bound(cx+side*(spread+(i%3-1)*10+8*math.sin(a+.7)))
            # Each blade sweeps outward first, then sharply inward/upward.
            bend=side*(18+7*math.sin(a)+i%3*4)
            p0=(base,foot);p3=(tip,tip_y)
            spine=_arc(p0,(bound(base+bend*1.8),foot-H*.18),
                       (bound(tip+bend*.60),tip_y+H*.26),p3)
            width=(4.5+6.8*(1-f))*level*(.84+.16*math.sin(a))*(1.+.28*surge)
            left=[];right=[]
            for j,(x,y) in enumerate(spine):
                t=j/(len(spine)-1)
                thick=width*(math.sin(math.pi*t)**.78)*(1-.46*t)
                left.append((x-thick,y));right.append((x+thick*.78,y))
            pts=left+right[::-1]
            light=105+25*(i%3) if level<1.2 else 190+18*(i%3)
            poly(bd,pts,245,light+35*surge)
            if i%3!=1:
                core=[];rev=[]
                for j,(x,y) in enumerate(spine):
                    t=j/(len(spine)-1)
                    thick=max(0.,width*(math.sin(math.pi*t)**.78)*(1-.46*t)-2.8-1.8*t)
                    core.append((x-thick,y));rev.append((x+thick*.62,y))
                poly(bd,core+rev[::-1],3,230)
            # A clean interior filament, broken off before the tip.
            if i%2==0:
                line(bd,[(x+side*1.5,y) for x,y in spine[5:-5]],255,140,1.25)
    # Slender, independently drifting vertical shears, with straight edges
    # and pointed ends to convey spatial breakage rather than smoke.
    for i in range(7 if level<1.2 else 15):
        side=(-1,1)[i%2]; t=(phase+(i*.38196601125)%1)%1
        fade=math.sin(math.pi*t)**.75
        x=bound(cx+side*(half*.47+((i*17)%37)+7*level))
        y=ground-10-t*(ground-top-15)
        L=(16+(i*19)%45)*(1+.28*(level-1))
        top_y=max(top,y-L)
        s=1.5+(i%4)*.8
        poly(bd,[(x-s,y+8),(x+s*.6,top_y),(x+s,y-6),(x+.3,y+12)],
             255 if i%3 else 0,200*fade)
    # Geometric fragments travel upward. Fade in and out before their wrap,
    # so no particle jumps visibly at the loop seam. Deterministic offsets.
    count=11 if level<1.2 else 21
    for i in range(count):
        side=(-1,1)[i%2]
        t=(phase+(i*.61803398875)%1)%1
        alpha=math.sin(math.pi*t)**.8
        y=ground-12-t*(ground-top-12)
        x=bound(cx+side*(half+12+9*level+((i*13)%23)+7*math.sin(math.tau*(t+i*.13))))
        s=2.2+(i%3)*1.1+(level-1)*.9
        draw=fd if i%3==0 else bd
        if i%3!=1:
            diamond=[(x,y-2.4*s),(x+.68*s,y),(x,y+1.7*s),(x-.68*s,y)]
            poly(draw,diamond,255,230*alpha)
            poly(draw,[(x,y-1.35*s),(x+.31*s,y),(x,y+1.0*s),(x-.31*s,y)],0,230*alpha)
        else:
            poly(draw,[(x-2*s,y+3*s),(x+s*.5,y-4*s),(x+s,y+2*s),(x,y+5*s)],255,220*alpha)
    # Descent's distinct halo and spatial-collapse rings. Split into back
    # and front arcs, so the silhouette and hands stay clear.
    if level>1.2:
        theta=math.tau*phase
        for r in range(2):
            ry=top+12+r*15+2.5*math.sin(theta+r)
            rx=half+25-r*12
            for draw,start,end in ((bd,math.pi,math.tau),(fd,0,math.pi)):
                pts=[(cx+rx*math.cos(a),ry+(8+r*2)*math.sin(a)+(4 if r==0 else -4)*math.cos(a))
                     for a in (start+(end-start)*j/40 for j in range(41))]
                line(draw,pts,255,205,2.0)
                line(draw,[(x,y+1.4) for x,y in pts],5,230,1.)
        for r in range(2):
            rx=half+20+r*12
            ry=ground-4-r*7
            for draw,start,end in ((bd,math.pi,math.tau),(fd,0,math.pi)):
                pts=[(cx+rx*math.cos(a),ry+4.8*math.sin(a))
                     for a in (start+(end-start)*j/40 for j in range(41))]
                line(draw,pts,255,170,1.4)
    back=back.resize(size,Image.Resampling.LANCZOS)
    front=front.resize(size,Image.Resampling.LANCZOS)
    # White bloom behind the crisp field, on pale as well as dark maps.
    blur=ImageChops.lighter(back.getchannel('A'),front.getchannel('A')).filter(ImageFilter.GaussianBlur(4.0+level))
    light=Image.new('RGBA',size,(255,255,255,0))
    light.putalpha(blur.point(lambda v:round(v*glow_strength(level,amount))))
    light.alpha_composite(back)
    return light,front


def glow_strength(level, amount):
    return (.43 if level<1.2 else .65)*min(1.,amount)


def outline_glow(alpha, strength):
    """The thin glow that follows her whole outline, painted small, and where
    it goes. It is soft, so the small picture loses nothing."""
    x0,y0,x1,y1=alpha.getbbox(); m=9; k=GLOW_SCALE
    # Keep the glow inside the frame, and its size a multiple of the scale.
    x0,y0=max(0,x0-m),max(0,y0-m)
    wide,high=(min(limit-a,b+m-a)//k*k for a,b,limit in ((x0,x1,alpha.width),(y0,y1,alpha.height)))
    body=alpha.crop((x0,y0,x0+wide,y0+high))
    halo=ImageChops.subtract(body.filter(ImageFilter.MaxFilter(5)),body).filter(ImageFilter.GaussianBlur(2.4))
    halo=halo.resize((wide//k,high//k),Image.Resampling.BOX).point(lambda v:round(v*strength))
    glow=Image.new('RGBA',halo.size,(255,255,255,0));glow.putalpha(halo)
    return glow,(x0,y0)


def surround(canvas, paint_body, mask, phase, level, *, amount=1., mirrored=False, surge=0.):
    """Paint the field behind her, her body with ``paint_body(canvas)``, and the
    near fragments. ``mask`` is a picture of the body: it gives the outline,
    the middle of her mass, and the ground."""
    alpha=mask.getchannel('A'); box=visible_bbox(mask)
    # Round everything that would make a new picture for a change nobody sees.
    amount=round(amount*8)/8; surge=round(surge*2)/2; level=round(level*20)/20
    if box is None or amount<=0. or level<=0.:
        paint_body(canvas); return
    column=np.asarray(alpha,dtype=float).sum(axis=0)
    middle=round(float((column*np.arange(len(column))).sum()/column.sum()))
    height=next(size for least,size in HEIGHTS if box[3]-box[1]>=least)
    back,front=drift(round(phase*PHASES)%PHASES/PHASES,level,height,amount,surge,mirrored)
    at=(middle-REACH,min(mask.height-10,box[3]-3)-(back.height-BELOW))
    glow,glow_at=outline_glow(alpha,glow_strength(level,amount))
    rigdoc.composite_scaled_layer(canvas,glow,GLOW_SCALE,glow_at,name='void_outline_glow')
    _inside(canvas,back,at,'void_field_back')
    paint_body(canvas)
    _inside(canvas,front,at,'void_field_front')


def _inside(canvas, layer, at, name):
    """Composite the part of ``layer`` that is on the canvas."""
    x,y=at; w,h=canvas.size
    cut=(max(0,-x),max(0,-y),min(layer.width,w-x),min(layer.height,h-y))
    if cut!=(0,0,*layer.size):
        layer=layer.crop(cut)
    rigdoc.composite_layer(canvas,layer,(max(0,x),max(0,y)),name=name)


def compose(body, phase, level, *, amount=1., mirrored=False, surge=0., mask=None):
    if level<=0 or amount<=.001:return body
    canvas=Image.new('RGBA',body.size)
    surround(canvas,lambda under:rigdoc.composite_canvas(under,body),body if mask is None else mask,
             phase,level,amount=amount+.12*surge,mirrored=mirrored,surge=surge)
    return canvas


def row_amount(row, index, count):
    if row in {'death_idle','sleep'}:return 0.
    if row=='death':return 1.-_smooth(index/max(1,count-1))
    if row in {'jab','attack','attack_side','attack_up','attack_down','dash_attack',
                'fia_set_pin','fia_rising_palm','air_neutral','air_forward','air_back','air_up','air_down',
                'special','smash_forward','smash_up','smash_down','fia_lift','fia_body_drop','fia_collar'}:
        # The body field is supporting atmosphere during a strike, not
        # its impact cue. The explicit attack VFX must remain the brightest
        # moving thing; leave full-strength idle and social fields intact.
        t=index/max(1,count-1)
        peak={'jab':.28,'smash_forward':.48,'air_neutral':.20,'special':.37,'fia_rising_palm':.36,'air_up':.36,'air_back':.38,
              'air_down':.40,'fia_body_drop':.31,'fia_lift':.24}.get(row,.38)
        heavy=row.startswith('smash') or row in {'special','fia_lift','fia_body_drop'}
        return (.49 if heavy else .36)+(.23 if heavy else .17)*math.exp(-((t-peak)/.14)**2)
    if row=='taunt':
        t=index/max(1,count-1)
        return 1.+.32*math.sin(math.pi*t)**2
    return 1.
