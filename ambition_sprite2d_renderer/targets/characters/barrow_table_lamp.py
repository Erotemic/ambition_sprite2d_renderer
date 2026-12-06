"""Two short possessed table lamps, sharing their ordinary hardware and shade.

+z is the pull-chain side. The floor-lamp sceptre remains a separate, much
longer silhouette; all three share the pleated-shade construction.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, rotate_point as rot, frame_phase as phase, smooth_track as track, sub
from ._appliance_art import side_on_projection as projection, surface, seam, draw_power_cord, telescoping_feet
from ._lamp_art import draw_pleated_shade, TableShadePen, AMBER, CREAM

FRAME_SIZE=(208,136)
CENTER_X=104
GROUND=115
BODY_BOX=(79,24,129,116)
SIDE_YAW=18
TURN_YAWS=(162,132,90,48,18)
BASE_ROWS=[('idle',8,140),('walk',12,90),('run',12,70),('turnaround',5,45),
           ('notice',6,95),('windup',8,65),('attack_side',20,65),('hit',6,70),
           ('death',12,85),('death_idle',4,200)]
MIRROR_OF={f'{r}~mirrored':r for r,_,_ in BASE_ROWS}
ROWS=BASE_ROWS+[(f'{r}~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS={'idle','walk','run','windup','death_idle'}
MOUNTS=((-12,-9),(-12,9),(12,-9),(12,9))
CORD_SOCKET=(-14,-8,-3)
CHAIN_SOCKET=(8,6,-39)
SHADE_SOCKET=(0,0,-43)
INK='#302b27'
BRASS,BRASS_L,BRASS_D='#ac8950','#e5c387','#695135'
METAL_L='#cfc7a8'
RUBBER,RUBBER_L='#403d37','#757168'
GHOST,GHOST_L,GHOST_D='#91c1a2','#d1ead0','#527f71'
FLASH_REACH=55

@dataclass(frozen=True)
class Variant:
    name:str
    title:str
    ceramic:bool=False
    sx:float=.72
    sy:float=.65
    flare:float=1.
    fringe:bool=True

BRASS_LAMP=Variant('barrow_table_lamp','Haunted Brass Table Lamp')
CERAMIC_LAMP=Variant('barrow_ceramic_lamp','Haunted Ceramic Table Lamp',True,.76,.51,1.65,False)
VARIANTS=(BRASS_LAMP,CERAMIC_LAMP)

@dataclass(frozen=True)
class Pose:
    tilt:float=0.
    bob:float=0.
    stride:float=0.
    spirit:float=1.
    light:float=.3
    flash:float=0.
    cord:float=0.
    dead:float=0.

IDLE=Pose()
READY=Pose(tilt=-6,light=.9,spirit=1.1,cord=.3)
FIRE=Pose(tilt=2,light=1,flash=1,spirit=1.1,cord=.4)
SPENT=Pose(tilt=4,light=.12,spirit=.8)
DEAD=Pose(tilt=78,spirit=0,light=0,dead=1)


def keyed(t,keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row,i,n):
    t=phase(i,n,row in LOOPS);s=math.sin(math.tau*t)
    if row=='idle':return replace(IDLE,tilt=.65*s,light=.3+.08*s,spirit=1+.035*s,cord=.1*s)
    if row in ('walk','run'):
        fast=row=='run'
        return replace(IDLE,tilt=(3 if fast else 1.5)+1.8*s,bob=-1.6*abs(s),
                       stride=1.35 if fast else 1,cord=.3*s,light=.3+.08*s)
    if row=='notice':return keyed(t,[(0,IDLE),(.5,replace(IDLE,tilt=-8,light=.6)),(1,IDLE)])
    if row=='windup':return replace(READY,light=.82+.14*s,tilt=-6+.7*s)
    if row=='attack_side':
        # 8 startup, 3 active, 9 recovery frames. The flash never appears
        # on a non-active authoring frame; the material brightens beforehand.
        p=keyed(i/n,[(0,IDLE),(7/n,READY),(8/n,FIRE),(10/n,FIRE),
                    (11/n,SPENT),(18/n,IDLE),(1,IDLE)])
        return replace(p,flash=1. if 8<=i<11 else 0.)
    if row=='hit':return keyed(t,[(0,IDLE),(.3,Pose(tilt=-13,spirit=.65,light=.05,cord=-.5)),(1,IDLE)])
    if row=='death':return keyed(t,[(0,IDLE),(.25,replace(READY,tilt=-8)),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':return DEAD
    raise ValueError(row)


def ring(c,P,y,rx,rz,fill,edge=INK,w=1.):
    surface(c,P,[(rx*math.cos(i*math.tau/40),rz*math.sin(i*math.tau/40),y) for i in range(40)],fill,edge,w)


def weighted_base(c,P,levels,edge=INK):
    """Solid turned plinth, using projected front arcs and joined sidewalls."""
    def rim(y,rx,rz):
        return [P(rx*math.cos(i*math.tau/64),rz*math.sin(i*math.tau/64),y) for i in range(64)]
    def front(points):
        l=min(range(len(points)),key=lambda i:points[i][0]);r=max(range(len(points)),key=lambda i:points[i][0])
        def walk(step):
            seq=[points[l]];i=l
            while i!=r:
                i=(i+step)%len(points);seq.append(points[i])
            return seq
        a,b=walk(1),walk(-1)
        return max((a,b),key=lambda q:sum(p[1] for p in q)/len(q))
    rims=[rim(y,rx,rz) for y,rx,rz,_,_ in levels]
    for i in range(len(rims)-1):
        low,high=front(rims[i]),front(rims[i+1])
        c.poly(low+high[::-1],levels[i][3],edge,.8)
        c.line(high,levels[i][4],.85)
    c.poly(rims[-1],levels[-1][3],edge,.8)


def base_art(c,P,v):
    # Circular weighted foot, shown as real projected rings rather than a
    # floor shadow. Rubber strain relief ends exactly at CORD_SOCKET.
    if v.ceramic:
        weighted_base(c,P,[(0,19,15,'#344f4a','#719581'),(-4,20,16,'#597e70','#a5c4ad'),
                           (-7,17,13,'#88aa91','#b3c8ad'),(-8,13,10,'#719581','#b3c8ad')])
    else:
        weighted_base(c,P,[(0,19,15,BRASS_D,BRASS_L),(-3,20,16,BRASS,BRASS_L),
                           (-6,17,13,BRASS_L,METAL_L),(-8,12,10,BRASS,BRASS_L)])
    c.disk(P(*CORD_SOCKET),2.5,RUBBER,INK,.8)
    seam(c,P,[(-15,10,-5),(-10,13,-6),(-3,14,-6)],BRASS_L if not v.ceramic else '#b3c8ad',.9)


def stem_art(c,P,v):
    if v.ceramic:
        # Turned, glazed ceramic vase, narrow at the socket. Shorter shade,
        # wider ceramic body; still unmistakably a compact table lamp.
        # Axisymmetric body: unlike a flat profile, the silhouette retains
        # its full radius when the lamp turns to face the camera.
        c.poly([(-10,-8),(-14,-15),(-13,-25),(-7,-33),(-4,-38),
                (4,-38),(7,-33),(13,-25),(14,-15),(10,-8)],'#6d9686',INK,1.3)
        c.poly([(-10,-10),(-12,-17),(-9,-26),(-5,-31),(-3,-29),(-7,-18),(-5,-10)],'#a5c4ad',None)
        c.poly([(8,-11),(11,-17),(9,-25),(4,-33),(6,-33),(12,-25),(13,-16),(10,-9)],'#477264',None)
        for y,r in ((-12,11),(-16,13),(-29,9)):
            c.line([(r*math.cos(i*math.pi/16),y+2.0*math.sin(i*math.pi/16)) for i in range(17)],'#477264',1.)
    else:
        c.poly([(-5,-8),(-7,-13),(-4,-18),(-3,-35),(-6,-39),(6,-39),(3,-35),(4,-18),(7,-13),(5,-8)],BRASS,INK,1.3)
        c.line([(-3,-11),(-2,-18),(-1,-35),(-3,-38)],BRASS_L,1.7)
        for y,r in ((-13,7),(-18,5),(-32,4),(-38,6)):
            c.oval((0,y),r,1.8,BRASS,BRASS_D,.8)
    # Common metal socket and bulb neck, both structurally attached.
    c.poly([(-5,-38),(-5,-44),(5,-44),(5,-38)],BRASS_D,INK,1.)
    c.oval((0,-43),5.2,2,BRASS_L,INK,.75)


def chain_art(c):
    # Real pull-chain terminating in a weighted finial; rotation about the
    # fixed socket is the only animated motion.
    for i in range(6):
        c.disk((0,2.3*i),1.05,BRASS_L,BRASS_D,.5)
    c.oval((0,14.8),2.1,3.,BRASS,INK,.7)


def ghost_art(c,look,angry):
    # A small spirit peers out beneath the shade, never adding a tall head.
    c.poly([(-8,-4),(-12,1),(-12,8),(-7,13),(-2,11),(3,16),(9,8),(12,1),(7,-4)],GHOST,GHOST_D,1.1)
    c.line([(-10,1),(-9,6),(-6,9)],GHOST_L,1.25)
    for x in (-4.5,4.5):
        c.oval((x,3),2.6,2.8,GHOST_D,None)
        c.oval((x+look,3),.9,1.1,GHOST_L,None)
    c.line([(-8,-1),(-2,1 if angry else 0)],GHOST_D,1.2)
    c.line([(2,1 if angry else 0),(8,-1)],GHOST_D,1.2)
    c.line([(-2,9),(2,9)],GHOST_D,1.1)


def flash_art(c,side,index):
    """A short golden light fan with feathered edges and a single glint.

    No long outlined strands, no ground shadow. Local flipbook component.
    """
    s=c.s
    xs=np.arange(-3*s,(FLASH_REACH+1)*s)/s;ys=np.arange(-25*s,25*s)/s
    x,y=np.meshgrid(xs,ys);u=np.clip(x/FLASH_REACH,0,1)
    w=5+16*u; q=np.abs(y)/(w+.01)
    smooth=lambda v:np.clip(v,0,1)**2*(3-2*np.clip(v,0,1))
    fade=smooth((1.08-q)/.30)*smooth((FLASH_REACH-x)/12)*smooth((x+3)/4)
    pulse=(1.,.9,.75)[index%3]
    core=np.exp(-3*q*q)*(1-.45*u)
    front=np.exp(-((x-(12+index*12))/5)**2)*.2
    pale=np.clip(.25+.62*core+front,0,1)
    gold=np.array([236,172,66]);white=np.array([255,251,219]);rgb=gold*(1-pale[...,None])+white*pale[...,None]
    alpha=222*fade*(.45+.55*core)*pulse
    img=Image.fromarray(np.uint8(np.dstack((rgb,alpha)).clip(0,255)),'RGBA')
    if side<0:img=img.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    cx,cy=c.center;left=round((cx+(-3 if side>0 else -FLASH_REACH-1))*s)
    c.local.image.alpha_composite(img,(left,round((cy-25)*s)))
    # A four-point glint at the emission point, grounded in the shade rim.
    c.poly([(0,-10),(2,-3),(9*side,0),(2,3),(0,10),(-2,3),(-4*side,0),(-2,-3)],'#fff4c1',None)


def scene_module(v):
    return SimpleNamespace(TARGET_NAME=v.name,FRAME_SIZE=FRAME_SIZE,GROUND=GROUND)


def view_frame(v,p,t,yaw,*,mirrored=False,prop_form=False):
    c=PartScene(scene_module(v),subpixel=True)
    P=projection(yaw);f=math.cos(math.radians(yaw));side=1 if f>=0 else -1
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    origin=(cx,GROUND-(5 if prop_form else 13)-max(P(x,z,0)[1] for x,z in MOUNTS)+p.bob-9*p.dead)
    angle=p.tilt*side
    body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,cx,socket=CORD_SOCKET,ground=GROUND)
    telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=MOUNTS,ground=GROUND,
                     ink=INK,rubber=RUBBER,rubber_l=RUBBER_L,metal_d=BRASS_D,metal_l=METAL_L,project=projection,level_floor=True,prop_support=True)
    with c.part('base',key=('base',yaw),at=origin,degrees=angle):
        if not c.cached:base_art(c,P,v)
    with c.part('stem',key=('stem_art',yaw),at=origin,degrees=angle):
        if not c.cached:stem_art(c,P,v)
    shade=body(P(*SHADE_SOCKET))
    # Pull-chain is fixed in object-space; only hidden when behind the stem.
    chain=body(P(*CHAIN_SOCKET))
    if not prop_form and p.spirit>.02:
        with c.part('ghost',key=('ghost',round(f*2)/2,p.flash>0),at=body(add(P(*SHADE_SOCKET),(0,4))),degrees=angle,scale_y=p.spirit):
            if not c.cached:ghost_art(c,round(f*2)/2,p.flash>0)
    if f>.1 or abs(f)<.1:
        with c.part('chain',key=('chain',),at=chain,degrees=angle+3*math.sin(math.tau*t)*p.stride):
            if not c.cached:chain_art(c)
    light=0 if prop_form else round(p.light*8)/8
    with c.part('shade',key=('shade',light),at=shade,degrees=angle):
        if not c.cached:
            draw_pleated_shade(TableShadePen(c,sx=v.sx,sy=v.sy,top_flare=v.flare),light,
                               palette=CREAM if v.ceramic else AMBER,ink=INK,fringe=v.fringe)
    if p.flash>.5 and not prop_form:
        root=body(add(P(*SHADE_SOCKET),(side*23,-4)))
        index=round(t*20)%3
        with c.part('flash',key=('flash',side,index),at=root):
            if not c.cached:flash_art(c,side,index)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(v,yaw=SIDE_YAW):return view_frame(v,replace(IDLE,spirit=0,light=0),0,yaw,prop_form=True)


def render_frame(v,row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    if row=='turnaround':return view_frame(v,IDLE,0,TURN_YAWS[n-1-i if left else i],mirrored=left)
    return view_frame(v,pose(row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW,mirrored=left)


TRACK_PARENTS={k:'base' for k in ('stem','cord')}
TRACK_PARENTS.update({k:'stem' for k in ('shade','chain','ghost','flash')})
for x,z in MOUNTS:
    name=f'foot_{x}_{z}';TRACK_PARENTS[name+'_stem']='base';TRACK_PARENTS[name]=name+'_stem'


def target(v):
    metadata={'actor':{'character_id':v.name,'display_name':v.title},
              'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk'},
              'actions':{'default_preset':'barrow_table_lamp_flash'},
              'animation_bindings':{k:{'animation':a,'events':[]} for k,a in {
                  'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
                  'locomotion.turnaround':'turnaround','action.melee.primary':'attack_side',
                  'combat.hurt':'hit','combat.death':'death'}.items()},
              'tags':['enemy','undead','barrow','construct']}
    def render(out_dir:str|Path,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        frame=lambda row,i,n:render_frame(v,row,i,n)
        outputs=build_sheet(target=v.name,rows=ROWS,render_fn=frame,out_dir=out_dir,
            frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata,sits_on_ground=True,
            body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
            animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
            frame_transform_out=transform,track_parents=TRACK_PARENTS)
        parts=publish_rig_flipbook(v.name,ROWS,frame,outputs,transform,out_dir,track_parents=TRACK_PARENTS)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
    return {'render':render,'actor_metadata':metadata}


TARGETS={v.name:target(v) for v in VARIANTS}


def prop_source(v):
    return SimpleNamespace(SIDE_YAW=SIDE_YAW,FRAME_SIZE=FRAME_SIZE,prop_frame=lambda yaw:prop_frame(v,yaw))
