"""Side-elevation grinding drums with stationary end bearings.

The surface rotates around the longitudinal axis, not the sprite center.
The idle rows depict continuous motion only; hazard activation, translation,
contact and any future crush/traction behavior belong to the simulation.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import random

from PIL import Image, ImageColor

from ...authoring.common_draw import Canvas
from ...authoring.sheet_build import build_sheet, write_canonical

TAU = math.tau
N = 24
FRAME_MS = 40

def frame_count(theme):
    # Asymmetric stone/wood grain requires a whole turn. Repeating
    # machined surfaces need only two tooth pitches, sampled densely.
    return 60 if theme in ('stone', 'log') else N


@dataclass(frozen=True)
class Style:
    label: str
    size: tuple[int, int]
    radius: float
    relief: float
    rows: int
    cols: int
    colors: tuple[str, ...]  # outline, shadow, face, highlight, edge, accent

    @property
    def bearing_size(self):
        return self.size[0] + 56, self.size[1] + 18


STYLES = {
    'steel': Style('Spiked steel drum', (160, 72), 25, 8, 8, 7,
                   ('#272d35','#414951','#77848b','#c2cdca','#eef2e4','#d5a34c')),
    'stone': Style('Dungeon grinding stone', (152, 66), 30, 2, 10, 5,
                   ('#353135','#575254','#89837a','#bdb3a0','#e2d4b9','#8c765c')),
    'log': Style('Iron-studded timber roller', (160, 70), 24, 8, 7, 7,
                 ('#35292a','#594032','#94623e','#d4a46a','#ead2a0','#77838a')),
    'automaton': Style('Interlocking gear drum', (168, 76), 25, 10, 8, 10,
                       ('#252d3a','#3c4a5b','#778b9d','#b6d3d2','#d9eee1','#e5ad4b')),
    'grater': Style('Perforated cheese grater', (160, 60), 27, 2, 10, 9,
                    ('#34343a','#5a6066','#a1aaa8','#dbe2da','#faf7dd','#b78a50')),
    'pasta': Style('Fluted pasta crimper', (160, 64), 28, 2, 12, 8,
                   ('#492f25','#825432','#b98241','#e3b770','#fff1b2','#b45134')),
    'shredder': Style('Cross-cut shredder drum', (168, 70), 24, 8, 6, 12,
                      ('#292d32','#41464f','#8a969e','#d2d9d8','#f5f3d9','#c75c47')),
}


def mix(a, b, t):
    a, b = ImageColor.getrgb(a) if isinstance(a,str) else a, ImageColor.getrgb(b) if isinstance(b,str) else b
    t = max(0., min(1., t))
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))


def rect(c, x, y, X, Y, fill, edge=None, w=1.):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,w)


def chamfer(c, x, y, X, Y, p, face=None, cut=4):
    ink,dark,mid,hi,edge,accent=p.colors
    pts=[(x+cut,y),(X-cut,y),(X,y+cut),(X,Y-cut),(X-cut,Y),(x+cut,Y),(x,Y-cut),(x,y+cut)]
    c.poly(pts,face or mid,ink,1.4)
    c.line([(x+1,Y-cut),(x+1,y+cut),(x+cut,y+1),(X-cut,y+1)],hi,1.2)
    c.line([(X-1,y+cut),(X-1,Y-cut),(X-cut,Y-1),(x+cut,Y-1)],dark,1.3)


def shade(p, y, r):
    # Stationary light across the cylinder; markings pass through it.
    z=max(-1.,min(1.,y/r))
    light=math.exp(-((z+.48)/.39)**2)
    face=mix(p.colors[2],p.colors[3],light*.85)
    return mix(face,p.colors[1],max(0,z)*.76+max(0,-z-.87)*.9)


def feature_sites(p, phase):
    w,h=p.size
    step=(w-19)/p.cols
    for j in range(p.cols):
        x=9.5+(j+.5)*step
        for k in range(p.rows):
            # Neighboring rings are offset by half a tooth pitch. A full
            # turn is periodic, including all surface texture.
            a=TAU*(k/p.rows+phase+(j%2)*.5/p.rows)
            yield j,k,x,a,step


def raised(c,p,theme,x,a,step):
    """Radial teeth/flutes projected into the side-on image plane."""
    w,h=p.size; cy=h/2; r=p.radius; z=math.cos(a); s=math.sin(a)
    ink,dark,mid,hi,edge,accent=p.colors
    # Width around the circumference foreshortens near the limb.
    base=cy+r*s; tip=cy+(r+p.relief)*s
    depth=max(.15,abs(z)); face=shade(p,base-cy,r)
    if theme in ('steel','log'):
        bw=min(6.1,step*.35); d=3.3*depth
        metal=('#555d64','#a1b0b1','#e7e5d0') if theme=='log' else (dark,hi,edge)
        if z>0:
            c.oval((x,base),bw+1,max(1.1,4.4*depth),metal[0],ink,.85)
            c.oval((x,base-.35),bw*.73,max(.75,2.9*depth),metal[1],None)
        # A broad riveted base converges to a sharp radial tip. The small
        # axial bias is fixed in the tooth, not in the lighting.
        if abs(tip-base)<1.0 and z>0:
            c.disk((x+.6,tip),1.5,metal[2],ink,.65)
        else:
            points=[(x-bw,base-d),(x+bw,base-d),(x+bw*.7,base+d),(x+.7,tip),(x-bw*.7,base+d)]
            # Use the outer silhouette on either side of the cylinder.
            if tip<base:
                points=[(x-bw,base+d),(x+bw,base+d),(x+bw*.7,base-d),(x+.7,tip),(x-bw*.7,base-d)]
            c.poly(points,metal[1],ink,.95)
            c.poly([(x-bw*.72,base),(x+.7,tip),(x+.9,base)],metal[2],None)
            c.line([(x+.7,tip),(x+bw*.68,base)],metal[0],.85)
    elif theme in ('automaton','shredder'):
        # Alternating cutter disks with blunt root and hooked cutting lip.
        bw=step*(.41 if theme=='automaton' else .37)
        d=max(.7,3.8*depth)
        if theme=='automaton':
            pts=[(x-bw,base-d),(x+bw,base-d),(x+bw,tip-d*.75),(x+bw*.25,tip+d*.5),(x-bw,tip+d*.5)]
        else:
            pts=[(x-bw,base-d),(x+bw,base-d),(x+bw,tip-d*.35),(x-bw*.40,tip+d*.55),(x-bw,base+d)]
        c.poly(pts,mix(face,hi,.38),ink,.9)
        c.line(pts[2:4],edge,1.3)
        c.line([pts[0],pts[-1]],dark,1.15)
        if z>.35: c.line([(x-bw*.62,base),(x+bw*.58,base)],accent if theme=='automaton' else dark,1.1)
    else:  # stone and crimper: continuous axially aligned ridges
        pass


def body(c,p,theme,phase):
    w,h=p.size; cy=h/2; r=p.radius
    ink,dark,mid,hi,edge,accent=p.colors
    left,right=4,w-4
    # Main solid barrel. The slight end bevel is a thickness cue, not a
    # perspective ellipse; both ends stay vertical and the axle stays flat.
    outline=[(left,cy-r+5),(left+5,cy-r),(right-5,cy-r),(right,cy-r+5),
             (right,cy+r-5),(right-5,cy+r),(left+5,cy+r),(left,cy+r-5)]
    c.poly(outline,mid,ink,1.4)
    for iy in range(math.ceil(cy-r)+1,math.floor(cy+r)):
        dy=iy+.5-cy
        inset=max(0.,5-(r-abs(dy)))
        rect(c,left+inset+1,iy,right-inset-1,iy+1.03,shade(p,dy,r))
    # Surface detail is projected from a cylindrical parameterization;
    # arcs move closer together at the limbs and recede from sight.
    if theme in ('stone','pasta','log'):
        count=p.rows if theme!='log' else 13
        for k in range(count):
            a=TAU*(k/count+phase); z=math.cos(a)
            if z<=.025: continue
            y=cy+r*math.sin(a)
            if theme=='log':
                rng=random.Random(938+k)
                pts=[(q,y+z*(math.sin(q*.09+k*2)*.9+math.sin(q*.033+k)*1.2)) for q in range(13,w-10,6)]
                c.line(pts,mix(shade(p,y-cy,r),dark,.53),max(.65,1.15*z))
                if k%3==0:
                    q=rng.uniform(25,w-25)
                    c.oval((q,y),5,1.5*z,dark,None)
                    c.oval((q,y),2.8,.75*z,mid,None)
            else:
                # Longitudinal flutes: recessed groove, lit upper shoulder.
                d=max(.5,2.2*z)
                if theme=='stone':
                    pts=[(q,y+z*.6*math.sin(q*.09+k)) for q in range(11,w-8,6)]
                else: pts=[(10,y),(w-10,y)]
                c.line(pts,dark,d+1.)
                c.line([(q,v-d*.55) for q,v in pts],mix(shade(p,y-cy,r),hi,.75),max(.65,d*.7))
                if theme=='pasta':
                    # Brass crimping teeth: alternating shallow scallops
                    # along each fluted rib, with a bright cutting lip.
                    c.line([(q,v+d*.7) for q,v in pts],mix(dark,accent,.30),max(.55,d*.65))
                    for j in range(8):
                        xx=16+j*(w-32)/7
                        dd=max(.5,1.4*z)
                        c.poly([(xx-5,y+dd),(xx-3,y-dd),(xx+3,y-dd),(xx+5,y+dd)],
                               mix(shade(p,y-cy,r),hi,.42),dark,.65)
                        c.line([(xx-3,y-dd),(xx+3,y-dd)],edge,max(.6,.95*z))
        if theme=='stone':
            rng=random.Random(309)
            for k in range(160):
                x=rng.uniform(11,w-11); a=TAU*(rng.random()+phase); z=math.cos(a)
                length=rng.uniform(1.2,5.4)
                if z<.1: continue
                y=cy+r*math.sin(a)
                col=mix(shade(p,y-cy,r),dark if k%3 else hi,.45)
                c.line([(x,y),(x+length,y+z*.6)],col,max(.55,z*.85))
            for j in range(1,5):
                x=w*j/5
                c.line([(x-1,cy-r+3),(x+1,cy+r-3)],mix(dark,mid,.65),.8)
    elif theme=='grater':
        for j,k,x,a,step in feature_sites(p,phase):
            z=math.cos(a)
            if z<.09: continue
            y=cy+r*math.sin(a); ry=max(.45,3.6*z); rx=step*.29
            c.oval((x,y),rx,ry,dark,ink,.65)
            c.oval((x,y-.35*z),rx*.70,ry*.60,ink,None)
            # Punched raised cutting lip above the dark perforation.
            pts=[(x-rx,y),(x-rx*.72,y-ry*.68),(x,y-ry*1.08),(x+rx*.72,y-ry*.68),(x+rx,y)]
            c.line(pts,mix(hi,edge,.7),max(.65,1.65*z))
            c.line([(x-rx*.75,y+ry*.60),(x+rx*.75,y+ry*.60)],mix(mid,dark,.4),.65)
    else:
        # The cutters are physically separate rings, not stripes painted on
        # a belt. Root gaps and ring shoulders remain stationary in X.
        if theme in ('automaton','shredder'):
            step=(w-19)/p.cols
            for j in range(p.cols+1):
                x=9.5+j*step
                rect(c,x-1.4,cy-r+1,x+1.4,cy+r-1,dark)
                c.line([(x+1.7,cy-r+2),(x+1.7,cy+r-2)],mix(mid,hi,.3),.9)
        else:
            for j in range(3):
                x=11+j*(w-22)/2
                c.line([(x,cy-r+2),(x,cy+r-2)],dark,1.2)
    # End collars are concentric bands at the end of the rotating drum.
    for x in (5,w-10):
        rect(c,x,cy-r+3,x+5,cy+r-3,dark,ink,.85)
        for iy in range(math.ceil(cy-r+4),math.floor(cy+r-3)):
            rect(c,x+1,iy,x+4,iy+1.05,mix(shade(p,iy-cy,r),hi,.23))
        c.line([(x+1,cy-r+4),(x+4,cy-r+4)],edge,1.)
    c.line([(left+6,cy-r+.7),(right-6,cy-r+.7)],mix(mid,hi,.5),1.05)
    c.line([(left+6,cy+r-.7),(right-6,cy+r-.7)],ink,1.0)


def drum_image(theme,index=0):
    return _drum_image(theme,index%frame_count(theme))


@lru_cache(maxsize=256)
def _drum_image(theme,index):
    p=STYLES[theme]; c=Canvas(p.size,4)
    n=frame_count(theme)
    phase=(index%n)/n*(1. if theme in ('stone','log') else 2/p.rows)
    if theme in ('steel','log','automaton','shredder'):
        sites=list(feature_sites(p,phase))
        for _,_,x,a,step in sites:
            if math.cos(a)<0: raised(c,p,theme,x,a,step)
    body(c,p,theme,phase)
    if theme in ('steel','log','automaton','shredder'):
        for _,_,x,a,step in sorted(sites,key=lambda s:math.cos(s[3])):
            if math.cos(a)>=0: raised(c,p,theme,x,a,step)
    return c.finish()


@lru_cache(maxsize=None)
def bearings_image(theme):
    p=STYLES[theme]; w,h=p.bearing_size; dw,dh=p.size; cy=h/2
    ink,dark,mid,hi,edge,accent=p.colors
    c=Canvas((w,h),4)
    # Two independent-looking bearing blocks in one transparent aligned
    # sheet. The central opening remains entirely transparent.
    for side in (1,-1):
        # Draw locally in left coordinates then mirror for right.
        def xf(point): return point if side==1 else (w-point[0],point[1])
        local=Canvas((w,h),4,transform=xf)
        # Short shaft enters the drum by 4px; body goes in front of this.
        local.tube((15,cy),(37,cy),6,dark,hi,ink,ink)
        if theme=='stone':
            local.poly([(4,cy-25),(21,cy-28),(26,cy-15),(26,cy+15),(21,cy+28),(4,cy+25)],mid,ink,1.4)
            local.line([(6,cy-23),(18,cy-25),(23,cy-15)],hi,1.5)
            for pts in ([(5,cy-12),(12,cy-10),(15,cy-14)],[(9,cy+22),(12,cy+14),(6,cy+10)]):local.line(pts,dark,1.2)
        elif theme=='log':
            chamfer(local,4,cy-28,24,cy+28,p,cut=3)
            for q in (-21,21): local.line([(7,cy+q),(21,cy+q)],hi,2.1)
            local.line([(8,cy-15),(9,cy+16)],dark,1.4)
        else:
            chamfer(local,4,cy-27,24,cy+27,p,face=dark,cut=4)
            chamfer(local,7,cy-22,23,cy+22,p,cut=3)
            for q in (-18,18): local.bolt((13,cy+q),2.7,hi)
            if theme=='automaton':
                local.line([(7,cy-12),(7,cy+12)],accent,2.0)
                local.disk((14,cy-11),2.1,edge,ink,.7)
            elif theme=='shredder':
                local.line([(7,cy-13),(7,cy+13)],accent,1.8)
            elif theme=='pasta':
                local.line([(8,cy-12),(8,cy+12)],accent,2.0)
            elif theme=='grater':
                local.line([(8,cy-12),(8,cy+12)],hi,2.0)
        local.disk((17,cy),10.5,dark,ink,1.2)
        local.disk((17,cy),7.6,hi,ink,1.)
        local.disk((17,cy),4.6,mid,dark,.9)
        local.line([(15,cy-2),(19,cy+2)],ink,1.0)
        c.image.alpha_composite(local.image)
    return c.finish()


def part_size(theme,part,vertical=False):
    p=STYLES[theme]; size=p.bearing_size if part=='bearings' else p.size
    return size[::-1] if vertical else size


def part_image(theme,part,index=0,vertical=False):
    if part=='bearings': im=bearings_image(theme)
    else: im=drum_image(theme,-index if part=='reverse' else index)
    return im.transpose(Image.Transpose.ROTATE_90) if vertical else im


def target(theme,part,vertical):
    p=STYLES[theme]; name=f'roller_{theme}{"_vertical" if vertical else ""}_{part}'
    size=part_size(theme,part,vertical)
    rows=[('idle',1,1000)] if part=='bearings' else [('idle',frame_count(theme),FRAME_MS)]
    tags=['prop','roller_hazard',theme,'scenery' if part=='bearings' else 'hazard']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{p.label} {part}'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n): return part_image(theme,part,i,vertical)
    def anchors(*_):
        w,h=size; dw,dh=p.size
        points={'origin':(w/2,h/2),'center':(w/2,h/2)}
        # Axle ends mark the actual drum frame, even on the wider mounts.
        if vertical:points.update(axle_start=(w/2,h/2+dw/2),axle_end=(w/2,h/2-dw/2))
        else:points.update(axle_start=(w/2-dw/2,h/2),axle_end=(w/2+dw/2,h/2))
        return {'anchors':{k:{'x':x,'y':y} for k,(x,y) in points.items()}}
    def render(out_dir,**_):
        # A turn is one long row of wide frames. Packed (`trim=True`), its
        # frames go onto 4096 px pages a device draws; as a grid row it
        # was a page up to 11812 px wide, past wgpu's default 8192 limit.
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=True,
                        actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(theme,part,vertical) for theme in STYLES
             for vertical in (False,True) for part in ('drum','reverse','bearings'))
