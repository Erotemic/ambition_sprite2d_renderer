"""Surface-mounted contact hazard appearances, not hazard behavior.

The surface is the DamageVolume appearance; the support is an independent
prop below the exposed face. Frost can instead be placed as ordinary scenery.
Continuous loops express active material, never the activation schedule.
The same local surface frame can be oriented against any cardinal gravity.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from ...authoring.common_draw import Canvas
from ...authoring.fx_motion import Effect, FIRE
from ...authoring.environmental_bursts import _ice_blade, _dendrite, ICE_MID, ICE_LIGHT, ICE_WHITE
from ...authoring.sheet_build import build_sheet, write_canonical
from ...core.curves import bezier_segments

W = 160
BASE = 24
N = 12
MS = 80
TAU = math.tau
INK = '#29262d'


@dataclass(frozen=True)
class Style:
    title: str
    height: int
    environment: str


STYLES = {
    'fire': Style('Burning ground', 36, 'Fantasy / volcanic'),
    'rail': Style('Live contact rail', 26, 'Science / Authority'),
    'grate': Style('Red-hot furnace grate', 16, 'Western / industrial'),
    'frost': Style('Rime crystal shelf', 22, 'Frozen caverns'),
    'rune': Style('Runic scorch seal', 28, 'Magic'),
    'pan': Style('Sizzling skillet', 18, 'Noodle'),
}
ROTATIONS = {'up': None, 'right': Image.Transpose.ROTATE_270,
             'down': Image.Transpose.ROTATE_180, 'left': Image.Transpose.ROTATE_90}


def rect(c, x, y, X, Y, fill, edge=None, width=1):
    c.poly([(x,y),(X,y),(X,Y),(x,Y)],fill,edge,width)


def chassis(c, face, dark, hi):
    c.poly([(3,2),(W-3,2),(W-2,7),(W-2,BASE-5),(W-7,BASE-2),
            (7,BASE-2),(2,BASE-5),(2,7)],dark,INK,1.1)
    c.poly([(5,3),(W-5,3),(W-4,8),(W-4,BASE-7),(W-8,BASE-4),
            (8,BASE-4),(4,BASE-7),(4,8)],face,None)
    c.line([(5,5),(W-5,5)],hi,1.4)
    c.line([(8,BASE-4),(W-8,BASE-4)],dark,1.8)


def support(theme):
    c=Canvas((W,BASE),3)
    rng=random.Random(813)
    if theme=='fire':
        # Charred slabs and cracked fuel; the upper rim is the contact plane.
        rect(c,3,4,W-3,BASE-3,'#403334',INK)
        x=3
        while x<W-3:
            q=min(W-3,x+rng.uniform(12,26)); y=rng.uniform(9,15)
            pts=[(x,4),(q-1,4),(q-2,y),(q-5,BASE-3),(x+2,BASE-3),(x,y+1)]
            c.poly(pts,rng.choice(['#514044','#5d4741','#43383d','#6d5044']),INK,.85)
            c.line([(x+2,5),(q-3,5),(q-5,y-2)],'#856451',1.)
            c.line([(x+6,10),(x+9,14),(x+6,18)],'#2c292d',.8)
            x=q
    elif theme=='rail':
        chassis(c,'#596575','#303d4d','#aabec6')
        for x in range(12,W-9,23):
            # Ceramic insulating feet, supporting an exposed metal rail.
            c.box((x,11),6,7,'#443b38',INK,.9,r=2)
            for y in (7,11,15):
                c.box((x,y),6.5,1.8,'#cbbda2','#6d625c',.7,r=.6)
                c.line([(x-4,y-1),(x+4,y-1)],'#f4e3c3',.8)
        rect(c,4,2,W-4,5,'#b7c9cf','#354453',1)
        for x in (6,W-6): c.bolt((x,17),2,'#c7cbd0')
    elif theme=='grate':
        chassis(c,'#65514c','#382e31','#c49a78')
        for x in range(8,W-8,12):
            c.box((x+4,12),4.4,5.8,'#281f23','#322b2d',.75,r=1.2)
            c.line([(x+1,17),(x+7,17)],'#8b614c',.85)
        for x in (7,W-7): c.bolt((x,7),2.2,'#b29b88')
    elif theme=='frost':
        # No glowing indicator on an unpowered natural ice shelf.
        rect(c,3,3,W-3,BASE-3,'#436d87','#263f55',.9)
        x=3
        while x<W-3:
            q=min(W-3,x+rng.uniform(18,34)); y=rng.uniform(9,17)
            c.poly([(x,3),(q,3),(q-3,BASE-3),(x+2,BASE-3)],rng.choice(['#6294ac','#7aaabd','#4c7997']),'#35596f',.7)
            c.poly([(x+1,4),(q-2,4),(x+5,y)],'#a5d6df',None)
            c.line([(q-3,5),(q-7,y),(q-3,BASE-5)],'#d0eef0',.7)
            x=q
    elif theme=='rune':
        chassis(c,'#6c5268','#39303f','#b4a0b7')
        for i,x in enumerate(range(17,W-10,25)):
            c.poly([(x,6),(x+5,12),(x,18),(x-5,12)],'#4b384e','#392f40',1)
            c.line([(x-4,12),(x,7),(x+4,12),(x,17),(x-4,12)],'#c0aaaf',.8)
            c.line([(x,9),(x,15)] if i%2 else [(x-3,12),(x+3,12)],'#bdb0b3',.9)
        c.line([(6,20),(W-6,20)],'#b08863',1.1)
    else:
        # Cast-iron pan lip with a copper heat band and a small inset grip.
        c.poly([(3,3),(W-3,3),(W-7,13),(W-18,21),(18,21),(7,13)],'#393738',INK,1.25)
        c.poly([(7,5),(W-7,5),(W-16,15),(16,15)],'#6f6256',None)
        c.line([(5,5),(W-5,5)],'#c7b497',2)
        c.line([(17,17),(W-17,17)],'#a96f43',2.2)
        for x in (13,W-13): c.bolt((x,11),2.4,'#ae9a7c')
    return c.finish()


def edge_glow(c, color, h, opacity=.42):
    """Continuous contact band, not a detached glow below a surface."""
    y,x=np.mgrid[:h*c.scale,:W*c.scale].astype(np.float32)
    x=(x+.5)/c.scale; y=(y+.5)/c.scale
    a=np.clip((x-1)/3,0,1)*np.clip((W-1-x)/3,0,1)
    a*=np.clip((y-(h-10))/7,0,1)*np.clip((h-1-y)/1.5,0,1)*opacity
    c.field(color,a)


def flame_tongue(c,x,y,w,h,lean,col,alpha=1.):
    # Two curved sides meet at a pointed, swept tip. Curves are the shared
    # authoring primitives rather than independent noise in each frame.
    p=bezier_segments((x-w,y),[
        ((x-w*1.2,y-h*.23),(x-w*.3,y-h*.47),(x-w*.45+lean*.25,y-h*.57)),
        ((x-w*.3+lean*.4,y-h*.77),(x+lean,y-h*.82),(x+lean,y-h)),
        ((x+w*.45+lean,y-h*.63),(x+w*.15,y-h*.48),(x+w*.67,y-h*.33)),
        ((x+w*1.18,y-h*.18),(x+w*.9,y-h*.06),(x+w,y)),
    ],samples=9)
    c.poly(p,col,alpha)


def fire(c,h,t):
    y=h-1.8; ph=TAU*t
    palette=FIRE
    # Small overlapping hot tongues are coherent, attached, and bounded.
    # They form an unbroken basal strip even as the taller peaks sway.
    edge_glow(c,palette[1],h,.9)
    for k,(x,base_width,mult) in enumerate(((8,7.5,.73),(20,8.5,.94),(34,10,1.),(49,8,.67),(61,9.5,.88),(76,10,1.),(93,10,.77),(108,9.5,.91),(122,8,.63),(135,9,.98),(150,7.5,.79))):
        p=ph+k*2.37
        height=(h-6)*mult*(.83+.10*math.sin(p)+.07*math.sin(2*p+.8))
        lean=(4.2 if k%2 else -1.4)+2.7*math.sin(p+.75)
        flame_tongue(c,x,y,base_width,height,lean,palette[1])
        flame_tongue(c,x+.6,y-.6,base_width*.76,height*.82,lean*.83,palette[2])
        flame_tongue(c,x-.4,y-1,base_width*.48,height*.57,lean*.55,palette[3])
        flame_tongue(c,x,y-1.4,base_width*.22,height*.35,lean*.3,palette[4],.95)
    c.line([(3,y-1.1),(W-3,y-1.1)],palette[3],2.3,.95)
    for k in range(13):
        u=(t*1+k*.137)%1
        x=6+(k*31.7)%(W-12)+2.4*math.sin(ph+k)
        yy=y-5-u*(h-10); a=math.sin(math.pi*u)**1.4
        c.line([(x,yy+1.8),(x+.5,yy)],palette[4],.9,a*.85)


def rune(c,h,t):
    y=h-2; ph=TAU*t
    violet=(162,79,208); lilac=(220,157,252); hot=(255,239,197)
    edge_glow(c,violet,h,.85)
    c.line([(3,y-1),(W-3,y-1)],violet,4.,.97)
    c.line([(3,y-1),(W-3,y-1)],hot,1.1,.95)
    # A repeating chain of anchored sigils. A pair of curved filaments rises
    # through each, joins the point, and folds into the next glyph.
    for k,x in enumerate(range(17,W-10,25)):
        pulse=.5+.5*math.sin(ph+k*.9)
        height=15+3*pulse
        top=y-height-2
        shell=[(x,y-2),(x-7,y-8),(x,top),(x+7,y-8),(x,y-2)]
        c.poly(shell,(74,34,109),.82)
        c.line(shell,violet,3.2,.94)
        c.line(shell,lilac,1.5,.96)
        c.line([(x,top),(x,y-3)],hot,.95,.85)
        for sign in (-1,1):
            pts=bezier_segments((x+sign*10,y-1),[
                ((x+sign*13,y-6),(x+sign*4,y-11),(x,top)),
            ],samples=14)
            c.ribbon(pts,[1.9*(1-i/14)+.12 for i in range(15)],lilac,.81,core=hot,core_ratio=.36)
        c.glint((x,top),2.3+1.3*pulse,hot,.9,angle=.1,aspect=.48)
        if k%2==0:
            c.line([(x-3,y-8),(x+3,y-8)],hot,1.1,.91)
        else:
            c.line([(x-3,y-9),(x,y-6),(x+3,y-9)],hot,1.,.91)


def rail(c,h,t):
    y=h-2; ph=TAU*t
    edge_glow(c,(66,121,239),h,.88)
    c.line([(3,y),(W-3,y)],(70,144,223),3.5,.96)
    c.line([(3,y-.4),(W-3,y-.4)],(220,249,255),1.2,1.)
    # Branches arc from distinct insulators into neighboring rail contacts.
    for k in range(7):
        a=4+k*22; b=min(W-4,a+21); height=(h-6)*(.61+.28*math.sin(ph+k*2.1)**2)
        pts=[]
        for j in range(10):
            u=j/9; xx=a+(b-a)*u
            yy=y-height*math.sin(math.pi*u)**.7*(.81+.19*math.sin(ph*2+j*4.7+k))
            pts.append((xx,yy))
        c.line(pts,(50,91,211),4.0,.73)
        c.line(pts,(102,208,255),2.25,.94)
        c.line(pts,(242,253,255),.9,1.)
        xx,yy=pts[4]; q=3.2*math.sin(ph+k*3.)
        branch=[(xx,yy),(xx+q+2,yy+4),(xx+q-1,yy+7),(xx+q+5,y)]
        c.line(branch,(132,219,255),1.15,.72)
    # Full width contact strip stays visible between arcs.


def grate(c,h,t):
    y=h-2; ph=TAU*t
    edge_glow(c,(255,97,35),h,.94)
    c.poly([(3,y-9),(W-3,y-9),(W-3,y),(3,y)],(113,37,26),1.)
    for k,x in enumerate(range(5,W-7,10)):
        pulse=.5+.5*math.sin(ph+k*.63)
        c.poly([(x,y-8),(x+7,y-8),(x+6,y-1),(x+1,y-1)],(209+int(35*pulse),67+int(50*pulse),29),1.)
        c.line([(x+1,y-7),(x+6,y-7)],(255,202,101),1.3,.88)
        c.line([(x+1,y-1),(x+6,y-1)],(255,131,48),1.1,.96)
        c.line([(x+7,y-7),(x+7,y-1)],(87,35,28),1.3,1.)
    for k in range(8):
        u=(t+k*.173)%1; x=8+(k*25.3)%(W-15)
        yy=y-9-u*5
        pts=[(x+math.sin(ph+k+j*.8)*1.5,yy-j*.55) for j in range(5)]
        c.line(pts,(255,200,124),.7,.65*math.sin(math.pi*u))


def frost(c,h,t):
    y=h-2; ph=TAU*t; rng=random.Random(834)
    c.poly([(3,y-3),(W-3,y-3),(W-3,y),(3,y)],ICE_MID,.98)
    c.line([(4,y-2),(W-4,y-2)],ICE_LIGHT,1.8,.95)
    # Reuse the same faceted ice blade and dendrite painters as frost VFX.
    # The ice shape itself is stable; only the glints and drifting grains loop.
    for k,x in enumerate(range(7,W-5,9)):
        length=rng.uniform(8,h-6); a=-math.pi/2+rng.uniform(-.44,.44)
        _ice_blade(c,(x,y-1),a,length,rng.uniform(4,8),.98,side=rng.uniform(-.07,.07))
        if k%4==1:
            _dendrite(c,(x,y-3),-math.pi/2+.33,8.,1.,.85,branch_count=2)
        pulse=max(0.,math.sin(ph+k*2.4))**5
        if pulse>.06:
            q=(x+math.cos(a)*length*.7,y-1+math.sin(a)*length*.7)
            c.glint(q,2.4,ICE_WHITE,pulse*.8,angle=.2,aspect=.55)


def pan(c,h,t):
    y=h-2; ph=TAU*t
    # Sizzling fat in a shallow pan, not a second pool/terrain system.
    edge_glow(c,(255,147,43),h,.75)
    c.poly([(3,y-6),(W-3,y-6),(W-3,y),(3,y)],(179,98,30),.98)
    c.line([(4,y-5),(W-4,y-5)],(255,195,80),2.4,.95)
    for k in range(16):
        u=(t+k*.173)%1; x=7+(k*29.7)%(W-14)
        r=1.6+2.1*math.sin(math.pi*u)
        yy=y-5-u*5
        alpha=math.sin(math.pi*u)**.65
        c.ellipse((x,yy),r,r*.72,(255,216,131),alpha*.96)
        c.ellipse((x,yy+.35),r*.66,r*.43,(177,94,34),alpha*.96)
        c.line([(x-r*.6,yy-r*.24),(x,yy-r*.53)],(255,252,203),.75,alpha)
    for k in range(12):
        u=(t+k*.137)%1; x=6+(k*47.1)%(W-12)+2*math.sin(ph+k)
        yy=y-5-u*(h-8); alpha=math.sin(math.pi*u)
        c.ellipse((x,yy),.8+alpha*.65,1.3,(255,220,111),alpha*.89)


@lru_cache(maxsize=96)
def base_frame(theme,part,i=0):
    if part=='base': return support(theme)
    h=STYLES[theme].height; c=Effect((W,h),3); t=(i%N)/N
    if theme=='fire': fire(c,h,t)
    elif theme=='rail': rail(c,h,t)
    elif theme=='grate': grate(c,h,t)
    elif theme=='frost': frost(c,h,t)
    elif theme=='rune': rune(c,h,t)
    else: pan(c,h,t)
    im=c.finish()
    # Keep a sampling pixel at the edges of the contact rectangle.
    a=im.getchannel('A')
    ImageDraw.Draw(a).rectangle((0,0,im.width-1,im.height-1),outline=0,width=1)
    im.putalpha(a)
    return im


def part_image(theme,part,direction='up',i=0):
    image=base_frame(theme,part,i%N if part=='active' else 0)
    rot=ROTATIONS[direction]
    return image if rot is None else image.transpose(rot)


def target(theme,part,direction):
    s=STYLES[theme]; suffix='' if direction=='up' else '_'+direction
    name=f'surface_{theme}{suffix}_{part}'
    size=part_image(theme,part,direction).size
    rows=[('idle',N,MS)] if part=='active' else [('idle',1,1000)]
    tags=['prop','elemental_surface',theme,'hazard_appearance' if part=='active' else 'scenery']
    meta={'actor':{'character_id':f'prop_{name}','display_name':f'{s.title} {part} ({direction})'},
          'body':{'body_plan':'Prop','body_kind':'Device','traits':tags},'tags':tags}
    def frame(anim,i,n): return part_image(theme,part,direction,i)
    def anchors(*_):
        w,h=size
        # Socket at the common contact plane, across the full width of the strip.
        opposite={'up':'down','down':'up','left':'right','right':'left'}
        side=opposite[direction] if part=='active' else direction
        p={'up':(w/2,0),'down':(w/2,h),'left':(0,h/2),'right':(w,h/2)}[side]
        return {'anchors':{'center':{'x':w/2,'y':h/2},'contact':{'x':p[0],'y':p[1]}}}
    def render(out_dir,**_):
        Path(out_dir).mkdir(parents=True,exist_ok=True)
        out=build_sheet(target=name,rows=rows,render_fn=frame,out_dir=Path(out_dir),
                        frame_size=size,frame_meta_fn=anchors,auto_crop=False,trim=False,actor_metadata=meta)
        return [out[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    def canonical(out_dir,**_):
        return write_canonical(name,rows,frame,Path(out_dir),frame_size=size,auto_crop=False)
    return name,{'render':render,'render_canonical':canonical,'actor_metadata':meta}


TARGETS=dict(target(theme,part,direction) for theme in STYLES
             for direction in ROTATIONS for part in ('active','base'))
