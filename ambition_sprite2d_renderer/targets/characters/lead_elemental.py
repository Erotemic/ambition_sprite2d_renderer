"""Lead, a pig of lead: a cast ingot that got up on four feet.

Foundry workers call a cast bar a pig. This one has the bevelled top and the
shrinkage hollow of an ingot, a mane of torn casting flash, and the
low head of a boar. Lead is soft, so the lower half sags in folds and the feet
spread under the load. On defeat it drops, melts from the floor up, and skins
over as a low lump. Lead's toxicity is not simulated here.

The body is one solid in three dimensions (``authoring.toon_solid``), so each
view of the turnaround shows the same casting. The shape is symmetric; the
engine's flip is a true opposite view.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

import numpy as np
from PIL import Image

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, direction_degrees, frame_phase, lerp, rotate_point, smooth_track as track, smoothstep
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...authoring.toon_solid import Ink, Tones, bar, blend, capsule, carve, ellipsoid, paint, planes
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'lead_elemental'
FRAME_SIZE = (400, 264)
CX, GROUND = 172., 236.
# The heavy side of the ink ends here.
SOLE = 240.
BODY_BOX = (70, 87, 262, 240)
YAW, TILT = 62., 9.
WINDUP, ACTIVE, RECOVERY = .86, .20, 1.04
TOTAL = WINDUP+ACTIVE+RECOVERY
A, B = WINDUP/TOTAL, (WINDUP+ACTIVE)/TOTAL
ROWS = [('idle',24,75),('walk',24,90),('run',24,70),('turnaround',13,45),('notice',12,55),
        ('windup',29,30),('attack_side',70,30),('hit',10,60),('death',36,55),('death_idle',1,200)]
LOOPS = {'idle','walk','run','death_idle'}
WALK = Gait(stride=27.,stance=.78,lift=8.)
RUN = Gait(stride=40.,stance=.62,lift=13.)
# The death turns from the walking rig to one melting solid at this phase.
THUD = .30

# Solid coordinates: the body center is the origin, and the floor is FLOOR_Y.
FLOOR_Y = 74.
HEAD_AT, NECK = (6.,72.), -18.
BELLY_DROP = 29.
FEET = {'far_rear':(26.,-50.),'far_fore':(29.,40.),'near_rear':(-26.,-50.),'near_fore':(-29.,40.)}
WALK_PHASE = {'near_rear':0.,'near_fore':.25,'far_rear':.5,'far_fore':.75}
RUN_PHASE = {'near_rear':0.,'far_fore':.08,'far_rear':.5,'near_fore':.58}

LEAD = Tones(shadow=(70,74,104),base=(116,128,156),light=(164,180,200),stroke=(226,236,242))
INK = Ink(edge=(26,26,40))
SOCKET, EYE, EYE_HOT = (36,27,34), (255,176,84), (255,226,150)


@dataclass(frozen=True)
class Pose:
    t: float = 0.
    gait: float = 0.
    breath: float = 0.
    alert: float = 0.
    ready: float = 0.
    strike: float = 0.
    recover: float = 0.
    impact: float = 0.
    hurt: float = 0.
    fall: float = 0.
    # 0 open, 1 shut, -1 wide
    lid: float = 0.


def attack(seconds):
    t=seconds/TOTAL
    launch=A-.13/TOTAL
    return Pose(ready=track(t,[(0,0),(.70*launch,1),(launch,1.06),(A,0),(1,0)]),
                strike=track(t,[(0,0),(launch,0),(A,1),(B,1),(B+.16,.72),(1,0)]),
                recover=track(t,[(0,0),(B,0),(B+.17,1),(1,0)]),
                impact=0. if t<A else 1-min(1.,(t-A)/(.40)),
                lid=track(t,[(0,0),(.3*A,-1),(B,-1),(B+.2,.6),(1,0)]))


def pose(row,i,n):
    t=frame_phase(i,n,row in LOOPS)
    if row=='idle':
        return Pose(t=t,breath=math.sin(math.tau*t),lid=track(t,[(0,0),(.66,0),(.72,1),(.76,1),(.84,0),(1,0)]))
    if row in ('walk','run'): return Pose(t=t,gait=.65 if row=='walk' else 1.)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(alert=track(t,[(0,0),(.45,1),(1,1)]),lid=-t)
    if row in ('windup','attack_side'): return attack(i*.030)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(hurt=k,lid=k)
    raise ValueError(row)


# The casting.

def bent(x,y,z):
    """No edge of a soft casting stays straight."""
    return (x+1.5*np.sin(y*.071+z*.045),y+2.6*np.sin(z*.052+.5)+1.2*np.sin(z*.13+x*.05),
            z+2.2*np.sin(y*.062+.8))


def torso(x,y,z):
    x,y,z=bent(np.abs(x),y,z)
    d=planes(x,y,z,[((0,-1,-.30),45),((1,-.24,-.10),40),((0,-.30,1),66),((0,-.30,-1),78),((0,1,0),30),((.8,-1,-.30),62)],5)
    d=blend(d,ellipsoid(x,y,z,(0,24,2),(47,22,70)),16)
    # The shoulder and the haunch keep the flat faces of the mould.
    d=blend(d,planes(x,y,z,[((1,-.22,.1),46),((0,-1,-.25),44),((0,-.34,1),62),((0,.1,-1),-8),((0,1,0),32),((1,-1,0),64)],6),4)
    d=blend(d,planes(x,y,z,[((1,-.2,-.25),50),((0,-1,-.2),18),((0,.2,1),-24),((0,-.2,-1),78),((0,1,0),32),((1,-1,0),44)],7),5)
    # The metal creeps down under its own weight.
    for cz,cy,r in ((44,27,21),(8,31,20),(-24,28,18),(-55,27,20)):
        d=blend(d,ellipsoid(x,y,z,(33,cy,cz),(18,15,r)),6)
    # The top of an ingot sinks as it cools.
    d=carve(d,ellipsoid(x,y,z,(0,-42,-14),(23,15,24)),4)
    # Metal that leaked through the mould joint stands along the spine.
    for cz,h,w in ((49,25,17),(29,24,15),(10,19,14),(-8,15,12),(-24,9,11)):
        top=-42-.30*cz
        d=blend(d,flash(x,y-top,z-cz,h,w),3)
    return d


def flash(x,y,z,h,w):
    # A torn plate that leans to the rear, with its tip bent off square.
    return planes(x,y,z,[((1,-.10,0),5.5),((0,-.62,1),w*.55),((0,.30,-1),w*.62),((0,-1,-.45),h),((0,1,0),6)],2)


def head(x,y,z):
    x=np.abs(x)
    d=planes(x,y,z,[((0,-1,.55),25),((1,-.10,.30),32),((0,1,.05),27),((0,0,1),42),((0,0,-1),24),((.8,-1,.5),42)],5)
    d=blend(d,bar(x,y,z,(0,9,24),(0,13,62),21,17,round_=3),9)
    d=blend(d,bar(x,y,z,(0,13,58),(0,13.8,66),21,20.5,round_=2.5),2)
    d=blend(d,ellipsoid(x,y,z,(24,22,12),(12,17,18)),8)
    # A brow slab, then an ear like a bent offcut of sheet.
    d=blend(d,planes(x,y,z,[((0,-1,.25),24),((-.30,1,-.1),-14),((1,0,.25),38),((0,0,1),50),((0,0,-1),-14),((-.28,-1,.2),19)],2.5),3)
    c,s=math.cos(.5),math.sin(.5)
    u,v=c*(x-34)+s*(y+20)+34,-s*(x-34)+c*(y+20)-20
    d=blend(d,planes(u,v,z,[((1,0,0),58),((-1,0,0),-28),((0,1,0),-15),((0,-1,0),23),((.6,0,1),40),((0,0,-1),12)],2),3)
    d=carve(d,capsule(x,y,z,(13,-1,46),(38,-4,28),7),1.5)
    d=carve(d,ellipsoid(x,y,z,(7.5,12,68),(4,5.5,6)),1)
    d=carve(d,capsule(x,y,z,(0,29,62),(29,24,20),2.2),1.5)
    d=np.minimum(d,eyeball(x,y,z))
    tusk=blend(capsule(x,y,z,(19,29,44),(28,18,54),6,5),capsule(x,y,z,(28,18,54),(31,0,54),5,1.4),1)
    return np.minimum(d,tusk)


def eyeball(x,y,z):
    return ellipsoid(np.abs(x),y,z,(26,-1,35),(9,6,7))


def foot(x,y,z,r):
    """A pad that spreads under the load. The origin is its sole."""
    d=capsule(x,y,z,(0,-24,0),(0,-14,0),r*1.02,r*.95)
    d=blend(d,ellipsoid(x,y,z,(0,-14,1),(r*1.2,5,r*1.2)),3)
    d=blend(d,ellipsoid(x,y,z,(0,-3,3),(r*1.45,11,r*1.55)),4)
    d=np.maximum(d,y)
    return carve(d,capsule(x,y,z,(0,-14,r*1.7),(0,2,r*1.7),3.2),2)


def shank(x,y,z,r):
    return capsule(x,y,z,(0,0,0),(0,12,0),r*1.2,r)


def mix(rgb,k,color):
    k=np.clip(k,0,1)[:,None]
    rgb[:]=rgb*(1-k)+np.asarray(color,float)*k


def flank_marks(x,y,z,rgb):
    """Cold shuts, where one pour met the last, and tarnish below."""
    rgb=rgb.copy()
    side=(z<62)&(y>-60)&(np.abs(x)>30)
    grime=np.sin(z*.11+1.3*np.sin(y*.13))*.5+np.sin(z*.27+y*.19+2)*.3+np.sin(np.abs(x)*.21-y*.1)*.3
    mix(rgb,((z<70+9*grime)&(y>2-9*grime))*.55,LEAD.shadow)
    for y0,wave in ((-14,3.),(6,2.4),(21,2.)):
        w=y0+wave*np.sin(z*.09+y0)+1.4*np.sin(z*.23)-.16*z*(1 if y0<0 else .4)
        gate=side*np.clip((np.sin(z*.061+y0*1.7)+.55)*3,0,1)
        mix(rgb,gate*np.clip((1.05-np.abs(y-w))*2,0,1)*.55,LEAD.shadow)
        mix(rgb,gate*np.clip((1.-np.abs(y-w-1.7))*2,0,1)*.5,LEAD.light)
    return rgb


def face_marks(lid):
    def marks(x,y,z,rgb):
        rgb=rgb.copy()
        on=eyeball(x,y,z)<.35
        mix(rgb,on*1.,SOCKET)
        r=np.hypot(z-37,y+.7)
        if lid<1:
            k=on&(r<(6.6 if lid<0 else 5.3))&(y>(-9 if lid<=0 else .5))
            mix(rgb,k*1.,EYE)
            mix(rgb,(k&(r<2.4))*1.,EYE_HOT)
        else:
            mix(rgb,on*1.,LEAD.base)
            mix(rgb,(on&(np.abs(y-2)<1.1))*1.,SOCKET)
        return rgb
    return marks


# The scene.

def look(yaw):
    # The key light follows the view, so the last turn frame is the flip
    # of the first one.
    lx,ly,lz=INK.light
    return replace(INK,light=(lx*math.sin(math.radians(yaw))/math.sin(math.radians(YAW)),ly,lz))


def cast(c,name,field,box,at,degrees=0.,*,yaw,key,parent=None,decal=None,behind=None,tones=LEAD):
    """Paint one solid as a track. The solid's origin is the track's pivot."""
    with c.part(name,at=at,degrees=degrees,parent=parent,key=(*key,round(yaw,2))):
        if c.cached: return
        image=paint(field,box,yaw=yaw,tilt=TILT,scale=3,tones=tones,ink=look(yaw),decal=decal,behind=behind)
        size=(round(image.width*c.s/3),round(image.height*c.s/3))
        # The solid painter gives a finished local raster.
        c.local.image.alpha_composite(image.resize(size,Image.Resampling.BICUBIC),
            (round((c.center[0]+box[0])*c.s),round((c.center[1]+box[1])*c.s)))


def camera(yaw):
    a,e=math.radians(yaw),math.radians(TILT)
    def P(x,y,z):
        near=z*math.cos(a)-x*math.sin(a)
        return (x*math.cos(a)+z*math.sin(a),y*math.cos(e)+near*math.sin(e))
    return P


def dust(c,at,k,spread):
    if k<=.03: return
    for i in range(8):
        side=1 if i%2 else -1
        out=1-k
        p=(at[0]+side*(spread+i*4+34*out),GROUND-5-(6+i%3*6)*math.sin(math.pi*min(1.,out*1.3+.12)))
        r=(4.5+i%3*2)*(.5+.5*k)
        with c.part(f'dust_{i}',at=p,key=('dust',i%3,round(k*10))):
            c.oval((0,0),r*1.6,r,(168,170,172,round(150*k)),None)


def standing(p,yaw,*,drop=0.,splay=0.,buck=0.):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P=camera(yaw)
    turn=math.sin(math.radians(yaw))/math.sin(math.radians(YAW))
    wave=math.tau*p.t
    gait,phases=(RUN,RUN_PHASE) if p.gait>.9 else (WALK,WALK_PHASE)
    # A step lands four times in a cycle and the mass drops on each one.
    heave=p.gait*(1.7*math.cos(4*wave) if p.gait<.9 else 2.8*math.cos(2*wave))
    pitch=-25*p.ready+3*p.strike-6*p.hurt-3*p.alert+14*buck+p.gait*1.6*math.sin(2*wave)
    root=(CX+turn*(-15*p.ready+19*p.strike-9*p.hurt),
          GROUND-FLOOR_Y+drop-13*p.ready+4*p.strike+1.2*p.breath+heave+2*p.hurt+3*p.recover)
    def at(x,y,z): return add(root,rotate_point(P(x,y,z),turn*pitch))

    def leg(name):
        x,z=FEET[name]
        fore=z>0
        r=18. if fore else 16.
        dx,lift=gait.foot_offset(p.t,phases[name]) if p.gait else (0.,0.)
        sx,sy=P(x*(1+.55*splay),0,z+dx+splay*(20 if fore else -16))
        # The far pads stay close to the floor line of the near ones.
        ground=(CX+sx,GROUND-3+.35*(sy-3)-lift)
        tip=0.
        if fore:
            tuck=at(x,58,z+15)
            k=min(1.,p.ready)
            ground=(lerp(ground[0]+turn*34*p.strike,tuck[0],k),lerp(ground[1],min(tuck[1],ground[1]),k))
            tip=turn*-34*k
        else:
            ground=(ground[0]-turn*5*p.ready,ground[1])
        hip=at(x,24,z)
        ankle=add(ground,rotate_point((0,-18),tip))
        cast(c,name+'_shank',lambda *q:shank(*q,r),(-26,-26,26,34),hip,direction_degrees(hip,ankle)-90,
             yaw=yaw,key=('shank',r),parent='torso')
        cast(c,name+'_foot',lambda *q:foot(*q,r),(-34,-48,34,14),ground,tip,yaw=yaw,key=('foot',r),parent=name+'_shank')
        return ground
    order=sorted(FEET,key=lambda n:P(FEET[n][0],0,FEET[n][1])[1])
    feet={name:leg(name) for name in order}
    cast(c,'torso',torso,(-104,-104,104,72),root,turn*pitch,yaw=yaw,key=('torso',),decal=flank_marks)
    nod=(-9*p.ready+3*p.strike-13*p.hurt-9*p.alert-20*buck+1.4*p.breath+7*p.recover
         +p.gait*2.4*math.sin(2*wave+.9))
    lid=round(2*min(1.,max(-1.,p.lid)))/2
    y,z=HEAD_AT
    cast(c,'head',lambda a,b,d:head(a,b,d+NECK),(-92,-56,110,66),at(0,y,z+NECK),turn*(pitch*.55+nod),
         yaw=yaw,key=('head',lid),parent='torso',
         behind=lambda a,b,d:torso(a,b+y,d+NECK+z)+4,
         decal=lambda a,b,d,rgb:face_marks(lid)(a,b,d+NECK,rgb))
    if p.impact: dust(c,(feet['near_fore'][0]+turn*12,0),p.impact,26)
    return c


def melted(m):
    """The fallen casting as one solid. m runs from the thud to the cold lump."""
    low=lerp(1.,.40,m)
    def warp(x,y,z):
        # Mass moves down and out. The tall stubs fold backward as they soften.
        up=np.maximum(FLOOR_Y-y,0.)/low
        spread=1+m*.34*np.exp(-up/34)
        fold=m*np.maximum(up-78,0.)*.9
        return x/spread,FLOOR_Y-up+np.maximum(y-FLOOR_Y,0.),z/(1+m*.16*np.exp(-up/40))+fold
    def field(x,y,z):
        X,Y,Z=warp(x,y,z)
        d=torso(X,Y-BELLY_DROP,Z)
        hy,hz=HEAD_AT
        sink=lerp(BELLY_DROP+4,BELLY_DROP+8,m)
        d=blend(d,head(X,Y-sink-hy,Z-hz),1+11*m)
        for fx,fz,r in ((38,60,18.),(33,-62,16.)):
            pad=ellipsoid(np.abs(X)-fx,Y-FLOOR_Y,Z-fz,(0,-3,3),(r*1.45,11,r*1.55))
            d=blend(d,pad,2+14*m)
        d=d*lerp(.9,.40,m)
        if m>.02:
            # The mass rounds off, and a pool creeps out with an uneven lip.
            mound=ellipsoid(x,y,z,(0,FLOOR_Y,-8),(66,48*m,88))
            d=blend(d,mound,14*m)
            q=np.arctan2(z,x)
            lip=1+.06*np.sin(3*q+.6)+.045*np.sin(7*q)
            a,b=lerp(40,78,m)*lip,lerp(66,120,m)*lip
            edge=(np.sqrt((x/a)**2+((z-4)/b)**2)-1)*40
            pool=-blend(-edge,-(FLOOR_Y-5*min(1.,4*m)-y),7)
            d=blend(d,pool*.8,9*m+1)
        return np.maximum(d,y-FLOOR_Y)
    def marks(x,y,z,rgb):
        X,Y,Z=warp(x,y,z)
        hy,hz=HEAD_AT
        sink=lerp(BELLY_DROP+4,BELLY_DROP+8,m)
        rgb=flank_marks(X,Y-BELLY_DROP,Z,rgb)
        if m<.8: rgb=face_marks(1. if m>.22 else .5)(X,Y-sink-hy,Z-hz,rgb)
        # Fresh melt is bright. It dulls as the skin sets.
        bright=math.sin(math.pi*min(1.,m*1.05))**.7
        rise=lerp(0.,46.,m)
        ripple=3*np.sin(z*.13+m*9)+2*np.sin(z*.31-m*7)
        k=(y>FLOOR_Y-rise-ripple)*bright
        tone=rgb.mean(axis=1)
        mix(rgb,k*np.clip((tone-70)/40,0,1)*.62,LEAD.stroke)
        # The cold skin is dull again.
        mix(rgb,np.clip((tone-70)/40,0,1)*.38*max(0.,(m-.75)/.25),LEAD.base)
        return rgb
    return field,marks


def render_frame(row,i,n):
    if row in ('death','death_idle'):
        t=1. if row=='death_idle' else frame_phase(i,n,False)
        if t<THUD:
            k=t/THUD
            fall=smoothstep((k-.35)/.65)
            c=standing(Pose(lid=-1 if k<.7 else .6),YAW,drop=(BELLY_DROP)*fall**1.6,splay=fall,
                       buck=track(k,[(0,0),(.32,-.9),(.72,.62),(1,0)]))
            # The belly lands on the floor. It does not go through it.
            if c.visible_y_bounds()[1]>SOLE*c.s: c.align_ground(SOLE)
            return c.finish()
        m=smoothstep((t-THUD-.05)/(.92-THUD))
        c=PartScene(sys.modules[__name__],subpixel=True)
        field,marks=melted(m)
        cast(c,'melt',field,(-168,-92,168,86),(CX,GROUND-FLOOR_Y-4),yaw=YAW,key=('melt',round(m,4)),decal=marks)
        c.align_ground(SOLE)
        dust(c,(CX+8,0),1-min(1.,(t-THUD)/.22),70)
        return c.finish()
    p=pose(row,i,n)
    yaw=YAW*(1-2*i/(n-1)) if row=='turnaround' else YAW
    return standing(p,yaw).finish()


TRACK_PARENTS={'head':'torso',**{f'{n}_shank':'torso' for n in FEET},**{f'{n}_foot':f'{n}_shank' for n in FEET}}
TRAITS=['enemy','science','elemental','chemical_element','lead','heavy_metal']
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Lead Elemental'},
    'body':{'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy','locomotion_hint':'Walk','traits':TRAITS},
    'capabilities':{'traversal':{'walk':True}},'actions':{'default_preset':'lead_elemental_slam'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},'tags':TRAITS,
    'authoring_description':'A pig of lead: a cast ingot with the head of a boar, a mane of torn casting flash, and soft metal that sags over its feet.',
    'gameplay_description':'A slow heavy bruiser. It rears onto its hind feet, drops its front mass, and recovers slowly. It melts on defeat. Dust is decorative.',
    'animation_bindings':{'default':{'animation':'idle','events':[]},
        'locomotion.walk':{'animation':'walk','events':[]},'locomotion.run':{'animation':'run','events':[]},
        'locomotion.turnaround':{'animation':'turnaround','events':[]},
        'combat.notice':{'animation':'notice','events':[]},'combat.windup':{'animation':'windup','events':[]},
        'combat.hurt':{'animation':'hit','events':[]},'combat.death':{'animation':'death','events':[]},
        'action.melee.primary':{'animation':'attack_side','events':[
            {'t':A,'event':'hitbox_active_start','source':'lead_elemental.slam'},
            {'t':B,'event':'hitbox_active_end','source':'lead_elemental.slam'}]}}}


def render(out_dir: str|Path,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transforms={}
    tweens=['idle','walk','run','notice','windup','attack_side','hit']
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={a:a for a,_,_ in ROWS},parts=True,frame_transform_out=transforms,
        track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={'walk':WALK.stride/WALK.stance,'run':RUN.stride/RUN.stance})
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
