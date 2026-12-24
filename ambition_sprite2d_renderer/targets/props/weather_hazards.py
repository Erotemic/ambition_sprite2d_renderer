"""Weather-scale art using the shared effect field and vortex painter.

Clouds and vortices are persistent visuals, not clocks for damage or force.
Use the runtime LightningLook::STRIKE and AttackMarks for actual strikes;
use existing snow_flurries, frost_formation and sand_burst for minor effects.
Hail is a rigid projectile, not a baked rain-of-hitboxes animation.
"""
from __future__ import annotations

from functools import lru_cache, partial
from pathlib import Path
import math
import random

import numpy as np

from PIL import Image
from ...authoring.common_draw import Canvas
from ...authoring.ambient_cycles import _snowflake
from ...authoring.fx_motion import Effect, Billow, SAND, polar
from ...authoring.motion_bursts import paint_tornado
from ...authoring.sheet_build import build_sheet
from ...core.curves import catmull_rom_path

TAU = math.tau
CLOUD_SIZE = (160, 80)
CLOUD_PORT = (80, 66)
VORTEX_SIZE = (128, 128)
VORTEX_FOOT = (64, 108)
FRONT_SIZE = (192, 112)
HAIL_SIZE = (40, 40)
N = 16

# Coherent billows; the cloud has no face or enemy anatomy. The anvil top,
# compact dark base and overhanging lobes are all part of the same field.
CLOUD_LOBES = ((-53,3,21,14,.9),(-38,-7,29,18,1.1),(-19,-16,28,20,1.1),
               (5,-17,32,20,1.15),(28,-9,28,17,1.1),(51,1,20,14,.9),
               (-27,9,34,17,1.0),(3,9,46,19,1.25),(35,8,27,17,1.0),
               (0,-2,52,24,1.2))
CLOUD_PALETTE = ((45,51,68),(76,86,106),(113,126,147),(178,189,201))
CHARGED_PALETTE = ((31,37,55),(54,63,86),(91,105,133),(154,169,188))


def cloud(p: float, charged: bool=False):
    c=Effect(CLOUD_SIZE,scale=2); a=TAU*p
    lobes=[Billow((80+x+1.9*math.sin(a+j*1.7),41+y+1.2*math.cos(a+j*.9)),
                 rx,ry,weight) for j,(x,y,rx,ry,weight) in enumerate(CLOUD_LOBES)]
    c.cloud(lobes, CHARGED_PALETTE if charged else CLOUD_PALETTE,
            phase=a,detail=1.65,threshold=.19,softness=.16,opacity=.98)
    # The charge is a few surface highlights, not the long strike itself.
    # Keep them in the cloud's underside so the emitter remains non-damaging.
    if charged:
        for j,pts in enumerate((((49,42),(59,46),(55,50),(68,54)),
                               ((94,41),(88,47),(98,49),(93,55)),
                               ((112,36),(121,41),(115,46),(125,50)))):
            pts=[(x,y+6) for x,y in pts]
            strength=.25+.75*(.5+.5*math.sin(2*a+j*2.4))**3
            c.line(pts,(81,149,226),4.5,strength*.22)
            c.bolt(pts,2.4,(125,197,255),strength,core=(239,251,255))
        c.ellipse((80,58),6,2,(152,202,255),.22+.25*(.5+.5*math.sin(a)))
    return c.finish()


def vortex(p:float, dusty:bool=False):
    c=Effect(VORTEX_SIZE,scale=2)
    paint_tornado(c,p,VORTEX_FOOT,tint=(211,168,101) if dusty else (155,191,210),
                  loop=True,seed=409 if dusty else 284)
    return c.finish()


# Each billow advances horizontally at a whole number of passes per cycle.
# Envelopes hide recycling, and horizontal wind ribbons are deliberately
# aligned with the force direction rather than with the diagonal cloud edge.
@lru_cache(maxsize=1)
def front_population():
    rng=random.Random(582)
    billows=[(rng.random(), rng.uniform(30,84),rng.uniform(28,45),rng.uniform(15,24),
              rng.uniform(.6,1.1),rng.choice((1,1,2))) for _ in range(21)]
    grains=[(rng.random(),rng.uniform(13,99),rng.uniform(9,39),rng.uniform(.4,1.6),
             rng.choice((1,2,3)),rng.random()) for _ in range(51)]
    return tuple(billows),tuple(grains)


def storm_front(p:float, snow:bool=False):
    c=Effect(FRONT_SIZE,scale=2); a=TAU*p
    population,grains=front_population()
    palette=((65,84,106),(119,152,173),(184,213,226),(244,252,250)) if snow else SAND
    for depth in (0,1):
        lobes=[]
        for j,(phase,y,rx,ry,w,speed) in enumerate(population):
            if j%2!=depth:continue
            u=(phase+p*speed)%1.
            envelope=math.sin(math.pi*u)**1.2
            x=29+134*u
            # The upper billows reach forward; the trailing edge is diffuse.
            yy=y+3*math.sin(a+j*1.9)-.12*(x-96)
            lobes.append(Billow((x,yy),rx,ry,w*envelope))
        c.cloud(lobes,palette,phase=a+depth*.8,detail=3.0,opacity=.47 if depth==0 else .62,
                threshold=.15,softness=.22,texture=.5)
    for j,(phase,y,length,r,speed,tone) in enumerate(grains):
        u=(phase+speed*p)%1.
        x=12+168*u; yy=y+2.5*math.sin(TAU*u+j*1.1)
        end=(min(x+length*.28,186),yy-1.5)
        start=(max(x-length*.72,6),yy+2)
        opacity=.80*math.sin(math.pi*u)**.7
        c.ribbon([start,((start[0]+end[0])*.5,yy),end], [.05,r*.62,.07],palette[2+j%2],opacity*.78,
                 core=palette[3],core_ratio=.24)
        if snow and j%7==0:
            _snowflake(c,(x,yy),2.5+r,TAU*u,opacity*.85)
        elif j%3==0:
            c.ellipse((x,yy),r,r*.73,palette[3],opacity*.90)
    # Preserve a little clear sampling margin around the effect. Fade only
    # the translucent perimeter, never a damaging solid silhouette.
    im=c.finish(); alpha=im.getchannel('A')
    yy,xx=np.mgrid[:FRONT_SIZE[1],:FRONT_SIZE[0]]
    edge=np.minimum.reduce([xx,FRONT_SIZE[0]-1-xx,yy,FRONT_SIZE[1]-1-yy])
    alpha=np.asarray(alpha,dtype=np.float32)*np.clip((edge-1)/5,0,1)
    im.putalpha(Image.fromarray(alpha.astype('uint8')))
    return im


def hailstone(kind:int=0):
    """Individual rounded, layered ice lumps. Motion belongs to the body."""
    c=Canvas(HAIL_SIZE,super_scale=4); center=(20,20)
    rng=random.Random(891+kind*47)
    radii=[rng.uniform(13.4,15.4) for _ in range(12)]
    if kind==1:
        radii[3]*=.79; radii[7]*=1.08
    if kind==2:
        radii[0]*=.81; radii[5]*=1.08
    angles=[TAU*i/12 for i in range(12)]
    def shape(scale,offset=(0,0)):
        pts=[polar((center[0]+offset[0],center[1]+offset[1]),a,r*scale) for a,r in zip(angles,radii)]
        return catmull_rom_path(pts,closed=True,steps=6)
    c.poly(shape(1),'#7397a9','#3e5b71',1.0)
    # The mottled ice is a volume: rounded normal shading, translucent
    # growth layers and small cloudy inclusions. Clip to the irregular shell.
    inside=Canvas(HAIL_SIZE,super_scale=4)
    inside.poly(shape(.97),'white',None)
    y,x=np.mgrid[:160,:160].astype(np.float32)/4
    dx,dy=(x-20)/16,(y-20)/16
    z=np.sqrt(np.clip(1-dx**2-dy**2,0,1))
    light=np.clip(.37+.52*z-.28*dx-.37*dy,0,1)
    rr=np.hypot(dx+.10,dy+.06)
    theta=np.arctan2(dy,dx)
    band=np.sin(19*rr+1.35*np.sin(theta*3+kind)+.60*np.cos(theta*5+1.7))
    bands=.075*band*np.clip(rr*1.9,0,1)
    cloud=.14*np.exp(-8*((dx+.19)**2+(dy+.08)**2))
    mottling=.027*(np.sin(25*dx+9*dy)+np.cos(17*dy-8*dx))
    k=np.clip(light+bands+cloud+mottling,0,1)
    dark=np.array((83,143,173)); bright=np.array((235,249,249))
    arr=np.empty((160,160,4),np.uint8)
    arr[:,:,:3]=(dark+(bright-dark)*k[...,None]).astype(np.uint8)
    arr[:,:,3]=np.asarray(inside.image.getchannel('A'))
    c.image.alpha_composite(Image.fromarray(arr))
    # Bright asymmetric reflection and shorter secondary bounce highlight.
    c.poly(catmull_rom_path([(8,15),(10,9),(16,6),(21,8),(16,11),(12,16)],closed=True,steps=5),'#f2fdfb',None)
    c.line(shape(.90)[6:19],'#bbdce7',1.15)
    for j in range(7):
        x,y=polar((20,20),rng.uniform(0,TAU),rng.uniform(2,10))
        c.disk((x,y),rng.uniform(.28,.75),'#cce7ec',None)
    return c.finish()


# A small explicit content catalog; no new registry or validation machinery.
# Looping flipbooks are appropriate because the cloud density and particles
# deform; hailstones are static art for independent physics bodies.
SPECS={
    'weather_storm_cloud':(CLOUD_SIZE,12,100,cloud,{'origin':(80,40),'emitter':CLOUD_PORT}),
    'weather_storm_cloud_charged':(CLOUD_SIZE,12,100,partial(cloud,charged=True),{'origin':(80,40),'emitter':CLOUD_PORT}),
    'weather_tornado':(VORTEX_SIZE,N,80,vortex,{'origin':(64,64),'foot':VORTEX_FOOT}),
    'weather_dust_devil':(VORTEX_SIZE,N,80,partial(vortex,dusty=True),{'origin':(64,64),'foot':VORTEX_FOOT}),
    'weather_sand_front':(FRONT_SIZE,N,80,storm_front,{'origin':(96,56),'leading_edge':(186,56)}),
    'weather_snow_front':(FRONT_SIZE,N,80,partial(storm_front,snow=True),{'origin':(96,56),'leading_edge':(186,56)}),
}
for name in ('sand','snow'):
    size,n,ms,draw,anchors=SPECS[f'weather_{name}_front']
    def reflected(p,draw=draw):return draw(p).transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    SPECS[f'weather_{name}_front_left']=(size,n,ms,reflected,{k:(size[0]-x,y) for k,(x,y) in anchors.items()})
for kind in range(3):
    SPECS[f'weather_hail_{kind+1}']=(HAIL_SIZE,1,400,lambda p,kind=kind:hailstone(kind),{'origin':(20,20)})


@lru_cache(maxsize=128)
def frame(name,i=0):
    _,n,_,paint,_=SPECS[name]
    return paint((i%n)/n)


def target(name,spec):
    size,n,ms,_,anchors=spec
    traits=['prop','weather','scenery']
    metadata={'actor':{'character_id':'prop_'+name,'display_name':name.replace('_',' ').title()},
              'body':{'body_plan':'Prop','body_kind':'Scenery','mass_class':'Light','locomotion_hint':'Static','traits':traits},
              'brain':{'default_preset':'stand_still'},'actions':{'default_preset':'peaceful'},
              'animation_bindings':{'default':{'animation':'idle','events':[]}},'tags':traits}
    def render(out_dir,**_):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        def meta(*_):return {'anchors':{key:{'x':float(x),'y':float(y)} for key,(x,y) in anchors.items()}}
        outputs=build_sheet(target=name,rows=[('idle',n,ms)],render_fn=lambda row,i,n:frame(name,i),
                            frame_size=size,out_dir=out_dir,frame_meta_fn=meta,auto_crop=False,
                            trim=False,actor_metadata=metadata,row_looping={'idle':True})
        return [outputs[k] for k in ('canonical','canonical_transparent','spritesheet','yaml','ron','actor','preview')]
    return {'render':render,'actor_metadata':metadata}


TARGETS={name:target(name,spec) for name,spec in SPECS.items()}
