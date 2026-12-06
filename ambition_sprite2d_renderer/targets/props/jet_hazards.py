"""Surface-mounted pressure hazards.

Emitter and plume are independent prop sheets. The plume's idle loop is
continuous discharge, not a damage timer. Place its DamageVolume at the
published rectangle; the simulation owns enable/disable and visibility.
Drawn along image-up, with exact quarter-turn variants for other surfaces.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import random

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.fx_motion import Billow, Effect, FIRE, STEAM, POISON
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import catmull_rom_path


@dataclass(frozen=True)
class Style:
    label: str
    width: int
    reach: int
    base_width: int
    base_depth: int
    colors: tuple[str, ...]  # ink, shadow, face, highlight, accent
    fluid: tuple[tuple[int, int, int], ...]

    @property
    def plume_size(self):
        return self.width, self.reach

    @property
    def emitter_size(self):
        return self.base_width, self.base_depth


STYLES = {
    'flame': Style('Furnace flame jet', 48, 128, 72, 38,
                   ('#29282d','#4b4849','#777c7e','#c3c8c4','#dba052'), FIRE),
    'steam': Style('Boiler pressure vent', 56, 112, 80, 48,
                   ('#352e2b','#654a39','#af8555','#e8c895','#ba6440'), STEAM),
    'lava': Style('Volcanic lava geyser', 64, 120, 96, 44,
                  ('#322629','#59404a','#856467','#b29a91','#ffab40'),
                  ((87,26,29),(176,47,25),(242,87,23),(255,170,48),(255,234,124))),
    'broth': Style('Boiling dashi geyser', 56, 108, 84, 44,
                   ('#493831','#856e4b','#c8b58a','#fff0c9','#dba544'),
                   ((112,57,24),(185,106,30),(228,157,49),(250,207,107),(255,244,187))),
    'acid': Style('Corrosive reagent jet', 48, 112, 76, 40,
                  ('#293c3e','#3d5c59','#71938b','#b7d5bf','#b7ed5b'), POISON),
    'ink': Style('Pressurized ink fountain', 56, 104, 84, 44,
                 ('#2e2c38','#524b65','#8b839b','#d0c4cd','#ccb2df'),
                 ((18,19,30),(41,34,63),(67,55,93),(119,96,150),(181,153,201))),
}
ROTATIONS = {'up': None, 'down': Image.Transpose.ROTATE_180,
             'left': Image.Transpose.ROTATE_90, 'right': Image.Transpose.ROTATE_270}
N = 16
FRAME_MS = 55


def rect(c, x0, y0, x1, y1, fill, edge=None, w=1):
    c.poly([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],fill,edge,w)


def panel(c, box, p, d=3, face=None):
    x,y,X,Y=box; ink,shadow,mid,light,accent=p.colors
    points=[(x+d,y),(X-d,y),(X,y+d),(X,Y-d),(X-d,Y),(x+d,Y),(x,Y-d),(x,y+d)]
    c.poly(points,shadow,ink,1.2)
    c.poly([(x+d,y+2),(X-d,y+2),(X-2,y+d),(X-2,Y-d),(X-d,Y-2),(x+d,Y-2),(x+2,Y-d),(x+2,y+d)],face or mid,None)
    c.line([(x+2,Y-d),(x+2,y+d),(x+d,y+2),(X-d,y+2)],light,1.1)
    c.line([(X-2,y+d),(X-2,Y-d),(X-d,Y-2),(x+d,Y-2)],shadow,1.1)


def mouth(c, p, y, half):
    x=p.base_width/2; ink,shadow,mid,light,accent=p.colors
    # Flat lip faces the jet. The recessed black slit is visible when off.
    panel(c,(x-half,y,x+half,y+10),p,2,light)
    rect(c,x-half+4,y+1.2,x+half-4,y+4.8,ink)
    c.line([(x-half+5,y+5.8),(x+half-5,y+5.8)],mid,1.2)
    for xx in (x-half+2.5,x+half-2.5): c.bolt((xx,y+6.5),1.65,accent)


def emitter(theme):
    p=STYLES[theme]; w,h=p.emitter_size; x=w/2
    ink,shadow,mid,light,accent=p.colors
    c=Canvas((w,h),4)
    if theme=='lava':
        # Fractured basalt vent, with a dark open volcanic throat and
        # coherent incandescent fissures. No ambient glowing fake damage.
        rng=random.Random(98)
        outline=[(2,h-3),(5,24),(14,16),(19,7),(28,4),(37,8),(44,3),
                 (w-44,5),(w-34,8),(w-26,3),(w-14,14),(w-5,26),(w-2,h-3)]
        c.poly(outline,shadow,ink,1.5)
        for a,b in zip(outline[1:-2],outline[2:-1]):
            cx=(a[0]+b[0])/2+rng.uniform(-3,3); cy=rng.uniform(24,h-6)
            c.poly([a,b,(cx,cy)],rng.choice([mid,'#68505b','#755762','#4b383f']),ink,.7)
            c.line([a,b],light,.8)
        c.poly([(x-29,9),(x-21,3),(x+20,3),(x+29,9),(x+23,17),(x-23,17)],'#37262d',ink,1.2)
        c.poly([(x-25,8),(x-20,5),(x+19,5),(x+25,8),(x+19,12),(x-19,12)],'#20191c',None)
        for side in (-1,1):
            pts=[(x+side*23,13),(x+side*29,19),(x+side*25,25),(x+side*36,34)]
            c.line(pts,'#351d23',3.2); c.line(pts,'#b64c2b',1.5)
            c.line(pts[:3],accent,.65)
        return c.finish()
    if theme=='steam':
        # Brass manifold, copper delivery pipes, hex coupling, gauge.
        for side in (-1,1):
            xx=x+side*27
            c.line([(xx,h-3),(xx,29),(x+side*15,29),(x+side*15,15)],ink,12)
            c.line([(xx,h-3),(xx,29),(x+side*15,29),(x+side*15,15)],mid,9)
            c.line([(xx-2,h-4),(xx-2,30),(x+side*15-2,30)],light,1.6)
        panel(c,(x-22,12,x+22,h-3),p,5)
        c.box((x,30),11,8,ink,None,r=4)
        c.disk((x,30),8,'#e9dcb4',shadow,1.)
        for a in (-2.4,-1.6,-.8,0,.8):
            c.line([(x+5.2*math.cos(a),30+5.2*math.sin(a)),(x+6.6*math.cos(a),30+6.6*math.sin(a))],ink,.65)
        c.line([(x,30),(x+4,26)],'#9b3f32',1.1);c.disk((x,30),1.3,ink,None)
        for xx in (x-20,x+20):
            panel(c,(xx-7,h-11,xx+7,h-2),p,1.5,shadow)
        mouth(c,p,1.7,30)
    elif theme=='broth':
        # Glazed ceramic boiler tile, brass grate and tiny kitchen rivets.
        panel(c,(2,6,w-2,h-2),p,5,shadow)
        for yy in (13,27):
            for xx in range(6,w-12,16):
                if abs(xx+6-x)<12: continue
                panel(c,(xx,yy,xx+13,min(yy+12,h-5)),p,1.4,'#ddcba2')
        panel(c,(x-15,12,x+15,h-4),p,3,accent)
        for yy in (18,24,30):
            c.line([(x-8,yy),(x+8,yy)],shadow,2.2)
            c.line([(x-8,yy+1.6),(x+8,yy+1.6)],light,.75)
        mouth(c,p,1.7,31)
    elif theme=='acid':
        # Lab-grade sealed nozzle. Green glass reservoir and hazard chevrons.
        panel(c,(5,6,w-5,h-3),p,6)
        for xx in (x-26,x+26):
            c.box((xx,24),6,10,ink,shadow,1.,r=2)
            c.box((xx,25),3.8,7.4,'#78a63b',None,r=1.6)
            c.line([(xx-1.8,19),(xx-1.8,29)],'#dbffab',1.)
            c.disk((xx+1,23),1.1,'#d9fc92',None)
        panel(c,(x-15,13,x+15,h-6),p,2,shadow)
        for yy in (18,25,32):
            c.poly([(x-9,yy-3),(x,yy),(x+9,yy-3),(x+9,yy),(x,yy+3),(x-9,yy)],accent,None)
        mouth(c,p,1.7,27)
    elif theme=='ink':
        # A cast-iron printworks fountain, roller grooves and enamel reservoir.
        panel(c,(4,8,w-4,h-3),p,6)
        for side in (-1,1):
            xx=x+side*25
            c.box((xx,25),9,13,shadow,ink,1.1,r=4)
            c.box((xx,25),6,10,'#30283e',None,r=2.5)
            c.line([(xx-3,17),(xx-3,33)],light,1.25)
            c.line([(xx+2,21),(xx+4,24),(xx+1,30)],'#786298',.8)
        for yy in (15,21,27,33):
            panel(c,(x-12,yy,x+12,yy+4),p,1.3,mid)
        mouth(c,p,1.7,30)
    else:
        # Industrial burner with heat-stained refractory insert, locking bolts,
        # and inset perforations; orthographic front rather than an oval hole.
        panel(c,(3,9,w-3,h-2),p,4)
        panel(c,(x-18,9,x+18,h-4),p,3,'#69534a')
        for yy in (17,23,29):
            for xx in (x-9,x,x+9):
                c.disk((xx,yy),2.2,ink,None)
                c.line([(xx-1,yy+1.6),(xx+1.2,yy+1.6)],'#b68c63',.8)
        for side in (-1,1):
            xx=x+side*26
            c.bolt((xx,18),3,light); c.bolt((xx,30),2.8,light)
        mouth(c,p,1.7,28)
    return c.finish()


def smooth(a,b,x):
    q=max(0.,min(1.,(x-a)/(b-a)))
    return q*q*(3-2*q)


def flame(c,p,t):
    w,h=p.plume_size; x=w/2; base=h-1.8; phase=math.tau*t
    # Upward-advected tongues, a connected luminous body with a crisp
    # hot central spine. All temporal terms are integer-cycle periodic.
    lobes=[]
    for j in range(10):
        u=j/9
        yy=base-5-u*(h-15)
        xx=x+(1+3*u)*math.sin(phase*2-9*u)+1.5*math.sin(phase-20*u)
        rx=(w*.44)*(0.96-.25*u)*(1+.08*math.sin(phase*2-13*u))
        if j==9: rx*=.65
        lobes.append(Billow((xx,yy),rx,11.8 if j<9 else 7.5,.96-.18*u))
    c.cloud(lobes,p.fluid,phase=phase,detail=2.25,threshold=.17,softness=.11,opacity=.99,heat=.17)
    # Short, independently advected tongues peel away from a central hot
    # core. They taper at both ends instead of drawing full-length stripes.
    for k in range(9):
        u0=(t*2+k/9)%1
        pts=[]; widths=[]
        length=.26+.17*(.5+.5*math.sin(k*5.7))
        for j in range(25):
            v=j/24; u=min(.96,u0+length*v)
            a=phase*2-u*9+k*1.9
            px=x+math.sin(k*4.1)*(w*.12)+3*math.sin(a)+math.sin(k*4.1)*6*v*v
            py=base-u*(h-7)
            pts.append((px,py)); widths.append(max(.06,(4.0+1.3*math.sin(k*3.1))*math.sin(math.pi*v)**.75*(1-.55*u)))
        alpha=smooth(0,.07,u0)*(1-smooth(.64,.93,u0))
        c.ribbon(pts,widths,(255,167,43),.86*alpha,core=(255,244,169),core_ratio=.48)
    for k in range(10):
        u=(t*2+k/10)%1.; yy=base-u*(h-7)
        xx=x+math.sin(phase+k*2.3+u*4)*(7+u*10)
        alpha=smooth(0,.12,u)*(1-smooth(.78,1,u))
        c.line([(xx,yy+3),(xx+.4,yy-1.5)],(255,220,120),.8,alpha*.8)
    c.ellipse((x,base-1),w*.26,1.2,(255,249,199),.94)


def steam(c,p,t):
    w,h=p.plume_size; x=w/2; base=h-2; phase=math.tau*t
    # Base stream plus moving, expanding pressure billows. The base stream
    # remains present at all times; the cloud does not fake a safe gap.
    lobes=[]
    for j in range(9):
        u=j/8; yy=base-7-u*(h-18)
        lobes.append(Billow((x+3.5*math.sin(phase-10*u),yy),w*(.36+.09*u)*(1-.30*smooth(.82,1,u)),10+3*math.sin(j*2.4)**2,.94-.12*u))
    for j in range(7):
        u=(t*2+j/7)%1.; yy=base-5-u*(h-18)
        xx=x+math.sin(j*2.4+u*6)*w*.14*u
        lobes.append(Billow((xx,yy),w*(.20+.18*u),7+7*u,.86*smooth(0,.07,u)*(1-smooth(.84,1,u))))
    c.cloud(lobes,p.fluid,phase=phase,detail=1.9,opacity=.96,threshold=.17,softness=.15)
    for k in range(4):
        u=(t*2+k/4)%1.; y=base-7-u*(h-17)
        pts=[(x+(k-1.5)*5.4+2*math.sin(phase+q*4+k),y-12*q) for q in [i/12 for i in range(13)]]
        c.ribbon(pts,[.15+1.3*math.sin(math.pi*i/12) for i in range(13)],(250,255,247),.45*(1-smooth(.72,1,u)))
    c.ellipse((x,base),w*.29,1.15,(226,243,238),.9)


def liquid(c,p,theme,t):
    w,h=p.plume_size; x=w/2; base=h-2; phase=math.tau*t
    pal=p.fluid
    # A pressurized core with unstable, asymmetric edges. A fluid does not
    # have rigid transverse hoops: highlights advect along it and split into
    # detached drops. Sample the same moving centerline at all layers.
    pts=[]; widths=[]
    for i in range(49):
        u=i/48; yy=base-u*(h-9)
        xx=x+(1.1+2.2*u)*math.sin(phase*2-u*9)+1.3*math.sin(phase-u*14)
        envelope=(.39-.07*u)*(1-.62*smooth(.76,1,u))
        flutter=1+.10*math.sin(phase*3-u*21)+.06*math.sin(phase-u*36)
        pts.append((xx,yy)); widths.append(w*envelope*flutter)
    # Variable, independently moving edges; the upper end rounds away rather
    # than ending in a square cross-section. Fill an unbroken danger column.
    left=[];right=[]
    for j,((xx,yy),r) in enumerate(zip(pts,widths)):
        u=j/48; fl=.8+1.1*u
        left.append((xx-r+fl*math.sin(phase*2-u*28),yy))
        right.append((xx+r+fl*math.sin(phase*3-u*23+1.2),yy))
    cap=(pts[-1][0]+2*math.sin(phase),max(2,pts[-1][1]-4))
    c.poly(left+[cap]+right[::-1],pal[0],.99)
    c.ribbon(pts,[a*.84 for a in widths],pal[1],.99)
    c.ribbon([(xx-1.9,yy) for xx,yy in pts],[a*.69 for a in widths],pal[2],.98)
    # Broad irregular light pools travel along the material. Distinct color
    # values and surface movement make molten rock, dashi, reagent, and ink
    # read differently even without their emitters.
    for k in range(9):
        u0=(t*2+k/9)%1.; span=.15+.13*(.5+.5*math.sin(k*5.1))
        sign=-1 if k%2 else 1
        ribbon=[]; rw=[]
        for j in range(21):
            q=j/20; u=u0+(min(.98,u0+span)-u0)*q; idx=min(47,int(u*48)); frac=u*48-idx; xx=pts[idx][0]*(1-frac)+pts[idx+1][0]*frac; yy=pts[idx][1]*(1-frac)+pts[idx+1][1]*frac; r=widths[idx]*(1-frac)+widths[idx+1]*frac
            off=sign*r*(.14+.25*math.sin(k*3.3+q*2.5))
            ribbon.append((xx+off,yy)); rw.append(max(.08,r*(.21+.15*math.sin(k*2.1))*math.sin(math.pi*q)**.7))
        a=smooth(0,.06,u0)*(1-smooth(.79,1,u0))
        c.ribbon(ribbon,rw,pal[3],a*(.94 if theme=='lava' else .68),core=pal[-1],core_ratio=.24)
    # Fluid separates into narrow curved tongues toward the upper half. They
    # remain close to the active rectangle, rather than spraying offscreen.
    for k in range(6):
        u0=(t+k/6)%1.; side=-1 if k%2 else 1
        u1=.24+.46*u0; span=.14+.14*(.5+.5*math.sin(k*4.3))
        tongue=[]; tw=[]
        for j in range(20):
            q=j/19; u=u1+(min(.98,u1+span)-u1)*q; i=min(47,int(u*48)); frac=u*48-i; xx=pts[i][0]*(1-frac)+pts[i+1][0]*frac; yy=pts[i][1]*(1-frac)+pts[i+1][1]*frac
            off=side*(widths[i]*.72+w*.12*math.sin(math.pi*q))
            tongue.append((xx+off,yy)); tw.append(max(.07,w*.055*math.sin(math.pi*q)**.8))
        a=smooth(0,.1,u0)*(1-smooth(.81,1,u0))
        c.ribbon(tongue,tw,pal[1],a,core=pal[3],core_ratio=.58)
    for k in range(16):
        u=(t*2+k/16)%1.; side=-1 if k%2 else 1
        yy=base-7-u*(h-12); xx=x+side*(w*.28+w*.13*math.sin(math.pi*u))+1.5*math.sin(k*2.4+u*8)
        r=1.05+1.8*(.5+.5*math.sin(k*8.12))
        a=smooth(.05,.16,u)*(1-smooth(.83,1,u))
        stretch=1.7 if theme=='ink' else 1.35
        c.ellipse((xx,yy),r,r*stretch,pal[0],a)
        c.ellipse((xx-.3,yy-.4),r*.68,r*stretch*.72,pal[3],a*(.85 if theme=='ink' else 1))
        if theme in ('broth','acid'):
            c.ellipse((xx-.5,yy-.8),r*.33,r*.4,pal[-1],a*.9)
    # Bubbles make dashi and reagent read as liquid rather than fire.
    if theme in ('broth','acid'):
        for k in range(11):
            u=(t+k/11)%1; yy=base-7-u*(h-13); j=min(48,round(u*48))
            xx=pts[j][0]+math.sin(k*3.7)*widths[j]*.54
            r=1.4+1.4*(.5+.5*math.sin(k*5.3)); a=smooth(0,.1,u)*(1-smooth(.85,1,u))
            c.ellipse((xx,yy),r,r,pal[-1],a*.8)
            c.ellipse((xx+.3,yy+.2),r*.64,r*.64,pal[2],a*.9)
            c.ellipse((xx-.5,yy-.55),r*.23,r*.23,(255,251,212),a*.9)
    if theme=='broth':
        # Cream-colored foamy pockets drift up the boiling surface.
        for k in range(7):
            u=(t+k/7)%1; j=min(48,round(u*48)); cx,cy=pts[j]
            side=-1 if k%2 else 1; a=smooth(.06,.16,u)*(1-smooth(.8,1,u))
            for m in range(3):
                xx=cx+side*(widths[j]*.65+m*1.8); yy=cy+2.2*math.sin(k*3.4+m*2.1)
                r=1.15+.65*(.5+.5*math.sin(k*4+m*2))
                c.ellipse((xx,yy),r,r*.8,(255,244,201),a*.87)
                c.ellipse((xx+.25,yy+.15),r*.58,r*.49,pal[2],a*.86)
    if theme=='acid':
        for k in range(8):
            u=(t*2+k/8)%1; j=min(48,round(u*48)); cx,cy=pts[j]
            side=-1 if k%2 else 1; a=smooth(.18,.35,u)*(1-smooth(.8,1,u))
            xx=cx+side*widths[j]*.84; r=1.4+.9*math.sin(math.pi*u)
            c.ellipse((xx,cy),r,r*1.2,(218,255,132),a*.8)
            c.ellipse((xx,cy),r*.65,r*.8,pal[1],a*.8)
    if theme=='lava':
        for k in range(7):
            u=(t*2+k/7)%1.; yy=base-u*(h-10); j=min(48,round(u*48)); xx=pts[j][0]+math.sin(k*7.1)*widths[j]*.66
            c.line([(xx-2,yy+3),(xx+1,yy),(xx-1,yy-4)],pal[0],1.65,.9*(1-smooth(.85,1,u)))
    c.ellipse((x,base),w*.32,1.2,pal[3],.98)


@lru_cache(maxsize=128)
def base_frame(theme,part,index=0):
    p=STYLES[theme]
    if part=='emitter': return emitter(theme)
    c=Effect(p.plume_size,scale=3)
    t=(index%N)/N
    if theme=='flame': flame(c,p,t)
    elif theme=='steam': steam(c,p,t)
    else: liquid(c,p,theme,t)
    img=c.finish()
    # Preserve a one-pixel transparent sampling border. Bounds are stable;
    # render extents never spill into adjacent atlas frames or neighboring
    # authored hazard rectangles.
    from PIL import ImageDraw
    alpha=img.getchannel('A'); d=ImageDraw.Draw(alpha)
    d.rectangle((0,0,img.width-1,img.height-1),outline=0,width=1)
    img.putalpha(alpha)
    return img


def part_image(theme,part,direction='up',index=0):
    img=base_frame(theme,part,index if part=='plume' else 0)
    rot=ROTATIONS[direction]
    return img if rot is None else img.transpose(rot)


def target(theme,part,direction):
    p=STYLES[theme]; suffix='' if direction=='up' else '_'+direction
    name=f'jet_{theme}{suffix}_{part}'
    size=p.plume_size if part=='plume' else p.emitter_size
    if direction in ('left','right'): size=size[::-1]
    rows=[('idle',N,FRAME_MS)] if part=='plume' else [('idle',1,1000)]
    tags=['prop','pressure_jet',theme,'hazard' if part=='plume' else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{p.label} {part} ({direction})'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n): return part_image(theme,part,direction,i)
    def anchors(*_):
        w,h=size
        return {'anchors':{'origin':{'x':w/2,'y':h/2},'center':{'x':w/2,'y':h/2}}}
    def render(out_dir,**_):
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=False,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(theme,part,direction) for theme in STYLES
             for direction in ROTATIONS for part in ('plume','emitter'))
