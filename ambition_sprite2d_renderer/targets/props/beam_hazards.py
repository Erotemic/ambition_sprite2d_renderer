"""Paired beam hazards. A continuous active strip fills a DamageVolume;
independent, non-damaging endpoint props remain when the strip is disabled.
Default assembly is horizontal (source left); vertical is the same assembly
turned 90 degrees counterclockwise (source bottom). No baked damage clock.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path

import numpy as np
from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.fx_motion import Effect
from ...authoring.sheet_build import build_sheet, write_canonical


@dataclass(frozen=True)
class Style:
    label: str
    thickness: int
    depth: int
    height: int
    colors: tuple[str, ...]  # outline, shade, face, highlight, indicator
    energy: tuple[tuple[int, int, int], ...]  # dark, color, light, core

    @property
    def beam_size(self):
        return 192, self.thickness

    @property
    def node_size(self):
        return self.depth, self.height


STYLES = {
    'laser': Style('Laboratory laser', 16, 52, 42,
                   ('#26343b','#46565e','#8c9ba0','#d7e5e4','#ff995e'),
                   ((105,32,37),(239,60,42),(255,158,84),(255,247,213))),
    'authority': Style('Authority security barrier', 22, 58, 58,
                       ('#222a36','#414c61','#727d8e','#b8c8d3','#f1bd52'),
                       ((84,37,30),(222,85,30),(255,185,49),(255,248,187))),
    'tesla': Style('Tesla arc bridge', 30, 68, 66,
                   ('#2b2937','#514658','#906a50','#e5c9a2','#9adaff'),
                   ((46,39,113),(94,106,255),(144,217,255),(245,254,255))),
    'math': Style('Phase lattice', 24, 52, 52,
                  ('#28303d','#424e67','#788e9e','#c6dfdb','#8ce9cb'),
                  ((25,81,83),(45,190,154),(129,253,211),(237,255,239))),
    'neural': Style('Synaptic conduction bridge', 28, 62, 58,
                    ('#422d40','#865260','#c47c85','#f0b8ac','#ffdd9a'),
                    ((112,48,85),(216,100,137),(255,183,137),(255,245,190))),
    'magic': Style('Runic light seal', 26, 54, 62,
                   ('#392c44','#6b4e76','#b298bd','#f0d8de','#ffe3a4'),
                   ((110,61,108),(216,141,124),(255,218,135),(255,253,223))),
    'void': Style('Negative-space rift', 26, 56, 58,
                  ('#171820','#34333d','#73717b','#ece9e6','#ffffff'),
                  ((8,8,12),(27,25,33),(198,198,203),(255,255,255))),
}
N = 16
FRAME_MS = 55
TAU = math.tau
ORIENTATIONS = ('horizontal', 'vertical')
PARTS = ('beam', 'source', 'receiver')
OVERLAP = 7


def rect(c, x, y, X, Y, fill, edge=None, width=1.):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,width)


def panel(c, box, p, d=4, face=None):
    x,y,X,Y=box; ink,shade,mid,hi,_=p.colors
    c.poly([(x+d,y),(X-d,y),(X,y+d),(X,Y-d),(X-d,Y),(x+d,Y),(x,Y-d),(x,y+d)],shade,ink,1.4)
    c.poly([(x+d,y+2),(X-d,y+2),(X-2,y+d),(X-2,Y-d),(X-d,Y-2),(x+d,Y-2),(x+2,Y-d),(x+2,y+d)],face or mid,None)
    c.line([(x+2,Y-d),(x+2,y+d),(x+d,y+2),(X-d,y+2)],hi,1.15)
    c.line([(X-2,y+d),(X-2,Y-d),(X-d,Y-2),(x+d,Y-2)],shade,1.15)


def mouth(c, p, x, y, half, receiver):
    ink,shade,mid,hi,accent=p.colors
    # Recessed, permanently visible lens. Amber/colored material is not a
    # simulation-state indicator; an off endpoint never draws a beam.
    panel(c,(x-11,y-half-3,x,y+half+3),p,2,shade)
    c.box((x-3.2,y),2.2,half,ink,None,r=1.2)
    c.line([(x-3.4,y-half+1),(x-3.4,y+half-1)],hi if receiver else accent,1.3)
    for yy in (y-half-1.5,y+half+1.5):
        c.line([(x-8,yy),(x-1.5,yy)],mid,.8)


def glyph(c,x,y,r,col,k=0):
    # Abstract carved runes; no fine text that is illegible in game.
    pts=[(x+r*math.cos(TAU*(i/4+.125)),y+r*math.sin(TAU*(i/4+.125))) for i in range(4)]
    c.line(pts,col,1.,closed=True)
    if k%2: c.line([(x-r*.65,y),(x+r*.65,y)],col,.9)
    else: c.line([(x,y-r*.65),(x,y+r*.65)],col,.9)


def endpoint(theme, receiver=False):
    p=STYLES[theme]; w,h=p.node_size; y=h/2
    ink,shade,mid,hi,accent=p.colors
    # Inset hardware strokes and supersampling fringe inside the fixed frame.
    c=Canvas((w,h),4,transform=lambda xy: (3+(w-6)*xy[0]/w, 3+(h-6)*xy[1]/h))
    if theme=='laser':
        # Lab optical rail, heat sink fins, silver focusing tube.
        panel(c,(2,5,13,h-5),p,3,shade)
        for yy in (10,h-10): c.bolt((7,yy),2,hi)
        panel(c,(11,y-13,w-12,y+13),p,4)
        for i in range(4):
            xx=15+i*5
            c.box((xx,y),1.7,15,shade,ink,.8,r=.6)
            c.line([(xx-.7,y-12),(xx-.7,y+12)],hi,.75)
        c.box((w-14,y),8,10,mid,ink,1.3,r=3)
        c.line([(w-20,y-7),(w-8,y-7)],hi,1.4)
        c.box((22,y),6,4,ink,None,r=2)
        c.disk((22,y),1.9,accent,None)
        mouth(c,p,w-1.4,y,7,receiver)
        if receiver:
            c.box((16,y),4.5,5,shade,ink,.8,r=1.5)
            c.line([(14,y-2),(18,y+2)],hi,1)
    elif theme=='authority':
        # Armored wall unit, stripe on its flange and shielded aperture.
        panel(c,(2,3,16,h-3),p,4,shade)
        panel(c,(13,7,w-4,h-7),p,7)
        c.poly([(16,9),(w-13,9),(w-5,17),(w-5,22),(19,22),(16,19)],shade,ink,.8)
        for xx in (20,28,36):
            c.poly([(xx,10),(xx+5,10),(xx-2,20),(xx-7,20)],accent,None)
        for yy in (11,h-11): c.bolt((8,yy),2.6,mid)
        c.box((w-17,y+5),10,16,shade,ink,1.2,r=4)
        c.line([(w-23,y-6),(w-12,y-6)],hi,1.4)
        for i in range(3):
            c.box((24+i*5,h-13),1.4,2.3,accent if i==0 else ink,None,r=.5)
        mouth(c,p,w-1.5,y,10,receiver)
        if receiver: c.line([(17,y+7),(23,y+7),(25,y+4)],hi,1.4)
    elif theme=='tesla':
        # Copper bus, ribbed porcelain insulation and a terminal sphere.
        panel(c,(2,6,15,h-6),p,4,shade)
        for yy in (13,h-13): c.bolt((8,yy),2.5,hi)
        c.tube((13,y),(w-12,y),7,mid,hi,shade,ink)
        for i in range(5):
            xx=17+i*7
            c.oval((xx,y),3.7,17-i*.7,'#b5b6c4',ink,1.1)
            c.oval((xx-1,y-1),1.2,12-i*.5,'#e9e5dc',None)
            c.line([(xx+1.6,y-10+i*.4),(xx+1.6,y+10-i*.4)],'#686f85',1.)
        c.disk((w-13,y),11.5,mid,ink,1.5)
        c.oval((w-15,y-3),7,4,hi,None,angle=-30)
        c.oval((w-9,y+5),3.4,3.0,shade,None)
        if receiver:
            # A two-prong collector around the terminal, not a transmitter clone.
            for s in (-1,1):
                c.line([(w-26,y+s*18),(w-9,y+s*18),(w-3,y+s*11)],ink,4.8)
                c.line([(w-26,y+s*18),(w-9,y+s*18),(w-3,y+s*11)],hi,2.4)
    elif theme=='math':
        # Coordinate-frame geometry: beveled square, diamond lens, grid etched in glass.
        panel(c,(2,5,16,h-5),p,3,shade)
        pts=[(14,9),(35,4),(w-3,y),(35,h-4),(14,h-9)]
        c.poly(pts,shade,ink,1.5)
        c.poly([(16,12),(35,8),(w-7,y),(35,h-8),(16,h-12)],mid,None)
        c.line([(16,12),(35,8),(w-7,y)],hi,1.3)
        c.poly([(19,y),(32,y-13),(45,y),(32,y+13)],'#304a52',ink,1.1)
        c.line([(19,y),(45,y)],accent,1.)
        c.line([(32,y-13),(32,y+13)],accent,1.)
        for k in range(-2,3):
            c.line([(32+4*k,y-2),(32+4*k,y+2)],hi,.7)
        c.poly([(32,y-7),(39,y),(32,y+7),(25,y)],accent if not receiver else shade,hi,1.)
        for yy in (11,h-11): c.bolt((8,yy),2,hi)
    elif theme=='neural':
        # Anchored branching axon with a muscular terminal bulb and a cleft.
        for s in (-1,1):
            pts=[(6,y+s*20),(13,y+s*17),(20,y+s*8),(35,y+s*3)]
            c.line(pts,ink,10); c.line(pts,shade,7); c.line([(x-1,Y-1) for x,Y in pts],mid,2.)
            c.line([(9,y+s*17),(12,y+s*22),(19,y+s*24)],ink,4.5)
            c.line([(9,y+s*17),(12,y+s*22),(19,y+s*24)],mid,2.5)
        c.oval((25,y),16,13,shade,ink,1.5)
        c.oval((25,y-3),13,7,mid,None)
        c.oval((21,y-6),7,2.4,hi,None,angle=-12)
        for s in (-1,1):
            c.line([(16,y+s*9),(25,y+s*7),(35,y+s*13),(w-4,y+s*9)],ink,7.)
            c.line([(16,y+s*9),(25,y+s*7),(35,y+s*13),(w-4,y+s*9)],mid,4.7)
            c.line([(25,y+s*7-1),(35,y+s*13-1),(w-4,y+s*9-1)],hi,1.2)
        c.oval((w-15,y),11,14,shade,ink,1.2)
        c.oval((w-14,y-2),8,10,mid,None)
        for k in range(4):
            yy=y-7+4.5*k
            c.oval((w-7,yy),2.7,1.8,accent if not receiver else hi,ink,.55)
    elif theme=='magic':
        # Carved stone-and-brass bracket with a suspended crystalline point.
        panel(c,(2,4,14,h-4),p,4,shade)
        for s in (-1,1):
            c.poly([(12,y+s*24),(30,y+s*25),(w-5,y+s*13),(w-15,y+s*12),(24,y+s*18),(12,y+s*16)],mid,ink,1.4)
            c.line([(14,y+s*23),(29,y+s*23),(w-8,y+s*13)],hi,1.1)
            glyph(c,22,y+s*20,3.1,accent,1)
        c.poly([(15,y),(30,y-16),(w-3,y),(30,y+16)],shade,ink,1.3)
        c.poly([(20,y),(30,y-13),(w-5,y),(30,y+5)],'#ecd7e6',None)
        c.poly([(20,y),(30,y+5),(w-5,y),(30,y+13)],'#a37cae',None)
        c.poly([(30,y-13),(w-5,y),(30,y+5)],accent if not receiver else hi,None)
        c.line([(20,y),(30,y-13),(w-5,y)],hi,1.3)
    else:
        # Monochrome fissure held by broken, non-contiguous mineral plates.
        c.poly([(3,7),(17,4),(28,10),(24,18),(14,21),(12,37),(24,40),(27,49),(15,h-4),(3,h-8)],shade,ink,1.3)
        c.line([(4,8),(17,5),(27,10),(23,17)],hi,1.2)
        c.poly([(21,11),(35,5),(w-9,14),(w-3,23),(w-14,20),(32,27),(23,21)],mid,ink,1.1)
        c.poly([(21,h-11),(36,h-5),(w-9,h-14),(w-3,h-23),(w-14,h-20),(32,h-27),(23,h-21)],shade,ink,1.1)
        c.line([(35,6),(w-10,14),(w-4,23)],hi,1.5)
        c.line([(24,h-12),(36,h-6),(w-10,h-14),(w-4,h-23)],hi,1.2)
        c.poly([(21,y),(34,y-9),(w-3,y-5),(w-1.5,y),(w-3,y+5),(34,y+9)],'#0b0b10',hi,1.2)
        for xx,yy in [(11,14),(17,h-12),(35,14),(37,h-13)]:
            c.line([(xx-2,yy-3),(xx+1,yy),(xx,yy+4)],'#a8a7b2',.8)
    im=c.finish()
    return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if receiver else im


def path(x, y):
    return list(zip(x.tolist(), y.tolist()))


def strip(c, p, theme, t):
    w,h=p.beam_size; mid=h/2; dark,bright,light,hot=p.energy
    # Full-width faint carrier makes the authored danger strip legible even
    # between filaments. All motion is periodic and stays inside the box.
    yy,xx=np.mgrid[:h*c.scale,:w*c.scale].astype(np.float32)
    xx=(xx+.5)/c.scale; yy=(yy+.5)/c.scale; u=xx/w
    edge=np.abs(yy-mid)/(mid-1)
    envelope=np.clip((1-edge)/.25,0,1)
    # A soft edge, but an uninterrupted colored band with a hard inner core.
    field_alpha=envelope*(.25+.22*(1-np.clip(edge,0,1)))
    if theme=='void':
        c.field(dark,envelope*.97)
    else:
        c.field(bright,field_alpha)
        c.field(dark,envelope*np.clip((.55-edge)/.55,0,1)*.40)
    x=np.linspace(1,w-1,161)
    z=x/w
    line=lambda y,color,width,alpha=1.: c.line(path(x,np.asarray(y)+np.zeros_like(x)),color,width,alpha)
    if theme in ('laser','authority'):
        # Laser is rigid and narrow; slight traveling intensity instead of a
        # wavering hit area. Security version has two visible guard rails.
        line(mid,bright,h*.60,.88)
        line(mid,light,h*.33,.98)
        line(mid,hot,max(2.,h*.15))
        if theme=='authority':
            for s in (-1,1):
                line(mid+s*(mid-3.1),light,1.25,.95)
            for k in range(10):
                q=((k/10+t)%1)*w
                if 8<q<w-8:
                    c.poly([(q-6,mid-5),(q-1,mid-5),(q+7,mid+5),(q+2,mid+5)],bright,.8)
                    c.line([(q-5,mid-5),(q+6,mid+5)],hot,1.2,.8)
        else:
            for k in range(7):
                q=((k/7+t)%1)*w
                if 8<q<w-8:
                    c.line([(q-7,mid),(q+6,mid)],hot,3.2,.94)
    elif theme=='tesla':
        # Continuous conduction channel plus three independently moving
        # piecewise-jagged arcs. They attach to both electrodes every frame.
        line(mid,bright,5.2,.65)
        xa=np.linspace(1,w-1,35); za=xa/w; end=np.sin(math.pi*za)**.55
        for k in range(3):
            a=(.62*np.sin(TAU*(5*za+t*(k+1)+k*.33))+.25*np.sin(TAU*(11*za-2*t+k*.19))+.13*np.sin(TAU*(16*za+3*t+k*.7)))
            pts=path(xa,mid+end*a*(mid-3)*(1 if k==0 else .8))
            c.line(pts,bright,5 if k==0 else 2.7,.72)
            c.line(pts,light,2.6 if k==0 else 1.4,.95)
            c.line(pts,hot,1.05 if k==0 else .65,.95)
        for k in range(6):
            q=((k/6+t)%1)*w
            if 10<q<w-10:
                a=mid+math.sin(TAU*(q/w*5+t))*(mid-5)*.58
                c.line([(q-5,a),(q-1,a-3),(q+2,a+2),(q+6,a-1)],light,1.1,.8)
    elif theme=='math':
        # Two phase-shifted sine traces with a continuous central axis and
        # a fine graph scaffold. This is a lattice hazard, not safe wave gaps.
        line(mid,bright,3.2,.95)
        for s in (-1,1):
            line(mid+s*(mid-3),light,1.1,.8)
            wave=mid+s*(mid-4)*np.sin(TAU*(4*z-t))*np.sin(math.pi*z)**.35
            line(wave,light,2.1,.92); line(wave,hot,.8,.95)
        for k in range(1,12):
            q=w*k/12
            c.line([(q,3),(q,h-3)],light,.8,.39)
            c.ellipse((q,mid),1.6,1.6,hot,.95)
    elif theme=='neural':
        # A bundled axonal connection with visible propagating action
        # potentials. Organic branching never leaves the carrier rectangle.
        for k in range(5):
            a=(k-2)*(mid-3)/2.2
            wave=mid+a*np.sin(math.pi*z)**.45+2*np.sin(TAU*(3*z+t+k*.13))*np.sin(math.pi*z)
            line(wave,dark,3.9,.95); line(wave,bright,2.3,.94); line(wave,light,.75,.85)
        for k in range(6):
            q=((k/6+t)%1)*w
            if 7<q<w-7:
                a=math.sin(math.pi*q/w)**.45
                c.ellipse((q,mid),6,2.5+a*(mid-5),light,.73)
                c.ellipse((q,mid),2.3,1.3+a*(mid-6),hot,.96)
    elif theme=='magic':
        line(mid,bright,5.5,.9); line(mid,hot,1.8,.98)
        for s in (-1,1):
            line(mid+s*(mid-2.6),light,1.05,.85)
        for k in range(8):
            q=((k/8+t)%1)*w
            if 9<q<w-9:
                r=mid-3.2
                pts=[(q-9,mid),(q,mid-r),(q+9,mid),(q,mid+r),(q-9,mid)]
                c.line(pts,light,2.1,.88); c.line(pts,hot,.75,.95)
                c.line([(q-3,mid),(q,mid-3),(q+3,mid),(q,mid+3),(q-3,mid)],hot,1.1,.94)
    else:
        # Void is black on white, not a purple energy beam. A sharp luminous
        # boundary surrounds an opaque negative-space interior.
        for s in (-1,1):
            a=mid+s*(mid-3.1 + .75*np.sin(TAU*(5*z-t))+ .45*np.sin(TAU*(13*z+2*t)))
            line(a,light,2.8,.92); line(a,hot,1.2,1.)
        for k in range(10):
            q=((k/10-t)%1)*w
            if 5<q<w-5:
                s=-1 if k%2 else 1
                c.poly([(q-3,mid+s*(mid-4)),(q+1,mid+s*(mid-4)),(q+3,mid+s*2),(q-1,mid+s*4)],light,.92)
                c.line([(q-2,mid+s*(mid-4)),(q+1,mid+s*3)],hot,.8,.96)
    # Small attachment glints fit within the beam, not the housings.
    for q in (2.3,w-2.3):
        c.ellipse((q,mid),1.5,min(mid-2,4),hot,.88)


@lru_cache(maxsize=128)
def base_frame(theme, part, index=0):
    if part!='beam': return endpoint(theme,part=='receiver')
    p=STYLES[theme]; c=Effect(p.beam_size,scale=3)
    strip(c,p,theme,(index%N)/N)
    img=c.finish()
    # The lateral border is a one-pixel sampling guard. The longitudinal ends
    # join endpoint props, which overlap the nominal beam by seven pixels.
    from PIL import ImageDraw
    alpha=img.getchannel('A'); d=ImageDraw.Draw(alpha)
    d.rectangle((0,0,img.width-1,img.height-1),outline=0,width=1)
    img.putalpha(alpha)
    return img


def part_image(theme,part,orientation='horizontal',index=0):
    im=base_frame(theme,part,index%N if part=='beam' else 0)
    return im if orientation=='horizontal' else im.transpose(Image.Transpose.ROTATE_90)


def target(theme,part,orientation):
    p=STYLES[theme]; suffix='' if orientation=='horizontal' else '_vertical'
    name=f'beam_{theme}{suffix}_{part}'
    size=p.beam_size if part=='beam' else p.node_size
    if orientation=='vertical': size=size[::-1]
    rows=[('idle',N,FRAME_MS)] if part=='beam' else [('idle',1,1000)]
    tags=['prop','beam_hazard',theme,'hazard' if part=='beam' else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{p.label} {part} ({orientation})'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n): return part_image(theme,part,orientation,i)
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


TARGETS=dict(target(theme,part,orientation) for theme in STYLES
             for orientation in ORIENTATIONS for part in PARTS)
