"""Fia's Void field, drawn independently of her humanoid rig.

All effect geometry is in published frame pixels. The body is composited
through rigdoc so its named tracks remain recorded; effects are separate
raster layers and never become the actor's collision geometry. No color,
liquid, or random state is used. Each looping row is periodic in its phase.
"""
from __future__ import annotations

import math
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


def field(body, phase, level, *, amount=1., mirrored=False, surge=0.):
    """Return back glow and front fragments at this phase.

    The frame bounds are deliberate safety limits, not clipping planes for
    the artwork. Near an edge the particle's own travel range is shortened.
    """
    w,h=body.size
    box=visible_bbox(body)
    empty=lambda:Image.new('RGBA',body.size)
    if box is None or amount <= .001 or level <= 0:
        return empty(),empty()
    x0,y0,x1,y1=box
    cx=(x0+x1)*.5
    ground=min(h-10.,y1-3.)
    H=max(110., min(245.,y1-y0))
    top=max(12.,y0-(25. if level<1.2 else 55.)-22.*surge)
    half=max(27.,min(59.,(x1-x0)*.5))
    K=2
    back=Image.new('RGBA',(w*K,h*K));front=Image.new('RGBA',back.size)
    bd=ImageDraw.Draw(back);fd=ImageDraw.Draw(front)
    def point(x,y):
        return (round((w-1-x if mirrored else x)*K),round(y*K))
    # Generate in the unreflected coordinate system so the aura follows the
    # mirrored body, rather than reflecting it about the wrong origin.
    if mirrored:cx=w-1-cx
    def color(v,a):return (v,v,v,round(max(0,min(255,a*amount))))
    def poly(draw,pts,v,a):draw.polygon([point(*p) for p in pts],fill=color(v,a))
    def line(draw,pts,v,a,width=1.):
        draw.line([point(*p) for p in pts],fill=color(v,a),width=max(1,round(K*width)),joint='curve')
    def bound(x):return min(w-12.,max(12.,x))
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
            ry=max(12.,top+12+r*15+2.5*math.sin(theta+r))
            rx=min(half+25-r*12,w/2-abs(cx-w/2)-14)
            for draw,start,end in ((bd,math.pi,math.tau),(fd,0,math.pi)):
                pts=[(cx+rx*math.cos(a),ry+(8+r*2)*math.sin(a)+(4 if r==0 else -4)*math.cos(a))
                     for a in (start+(end-start)*j/40 for j in range(41))]
                line(draw,pts,255,205,2.0)
                line(draw,[(x,y+1.4) for x,y in pts],5,230,1.)
        for r in range(2):
            rx=min(half+20+r*12,w/2-abs(cx-w/2)-14)
            ry=ground-4-r*7
            for draw,start,end in ((bd,math.pi,math.tau),(fd,0,math.pi)):
                pts=[(cx+rx*math.cos(a),ry+4.8*math.sin(a))
                     for a in (start+(end-start)*j/40 for j in range(41))]
                line(draw,pts,255,170,1.4)
    back=back.resize(body.size,Image.Resampling.LANCZOS)
    front=front.resize(body.size,Image.Resampling.LANCZOS)
    # White bloom behind the crisp field, plus a thin contour halo following
    # the whole character. Preserve the shape on pale as well as dark maps.
    halo=ImageChops.subtract(body.getchannel('A').filter(ImageFilter.MaxFilter(5)),body.getchannel('A'))
    blur=ImageChops.lighter(back.getchannel('A'),front.getchannel('A')).filter(ImageFilter.GaussianBlur(4.0+level))
    blur=ImageChops.lighter(blur,halo.filter(ImageFilter.GaussianBlur(2.4)))
    light=Image.new('RGBA',body.size,(255,255,255,0))
    light.putalpha(blur.point(lambda v:round(v*(.43 if level<1.2 else .65)*min(1.,amount))))
    light.alpha_composite(back)
    # Keep the glowing eye/face and all authored limb art fully readable.
    # Only particles clear of the body may render in front.
    front.putalpha(ImageChops.multiply(front.getchannel('A'),ImageChops.invert(body.getchannel('A').filter(ImageFilter.MaxFilter(5)))))
    # Reserve a small transparent frame margin even in extreme air poses.
    # This crops the *effect* only, not the rigged character or its bones.
    m=Image.new('L',body.size);ImageDraw.Draw(m).rectangle((4,4,w-5,h-5),fill=255)
    for im in (light,front):im.putalpha(ImageChops.multiply(im.getchannel('A'),m))
    return light,front


def compose(body, phase, level, *, amount=1., mirrored=False, surge=0., mask=None):
    if level<=0 or amount<=.001:return body
    back,front=field(body if mask is None else mask,phase,level,amount=amount+.12*surge,
                    mirrored=mirrored,surge=surge)
    canvas=Image.new('RGBA',body.size)
    rigdoc.composite_layer(canvas,back,name='void_field_back')
    rigdoc.composite_canvas(canvas,body)
    rigdoc.composite_layer(canvas,front,name='void_field_front')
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
