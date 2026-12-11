"""A cast-iron sewing machine, shared with its intact tabletop prop.

Object-space +x points toward the needle, +z toward the decorated face.
The ghost lifts the real needle from its clamp during a tethered thrust.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track
from ...core.curves import bezier
from ._appliance_art import side_on_projection as projection, surface, seam, depth, draw_power_cord, telescoping_feet

TARGET_NAME='barrow_sewing_machine'
FRAME_SIZE=(256,184)
CENTER_X=128
GROUND=163
BODY_BOX=(83,72,173,164)
SIDE_YAW=26
TURN_YAWS=(154,122,90,58,26)
BASE_ROWS=[('idle',8,140),('walk',12,90),('run',12,70),('turnaround',5,45),
           ('notice',6,95),('windup',8,65),('attack_side',22,65),('hit',6,70),
           ('death',12,85),('death_idle',4,200)]
MIRROR_OF={f'{r}~mirrored':r for r,_,_ in BASE_ROWS}
ROWS=BASE_ROWS+[(f'{r}~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS={'idle','walk','run','windup','death_idle'}
MOUNTS=((-30,-13),(-30,13),(30,-13),(30,13))
CORD_SOCKET=(-36,-10,-6)
WHEEL_SOCKET=(-36,0,-61)
SPOOL_SOCKET=(-21,3,-83)
GUIDE_SOCKET=(24,8,-70)
CLAMP_SOCKET=(29,0,-39)
PLATE=(29,0,-11)
# The needle has its eye near the point, as on a real sewing machine.
NEEDLE_LENGTH=23
NEEDLE_EYE=18
INK='#272b2a'
IRON,IRON_L,IRON_D='#3c4946','#66736b','#252e2d'
GOLD,GOLD_L,GOLD_D='#b69755','#e1c789','#806a42'
WOOD,WOOD_L,WOOD_D='#89664c','#bc9470','#5c4335'
METAL,METAL_L,METAL_D='#9da9a0','#e0e5d0','#5d6a64'
RUBBER,RUBBER_L='#3d4039','#77796c'
GHOST,GHOST_L,GHOST_D='#91c1a2','#d1ead0','#527f71'
THREAD,THREAD_L='#9b4c44','#d89279'

@dataclass(frozen=True)
class Pose:
    tilt:float=0.
    bob:float=0.
    stride:float=0.
    spirit:float=1.
    agitation:float=0.
    lift:float=0.
    thrust:float=0.
    cord:float=0.
    dead:float=0.

IDLE=Pose()
READY=Pose(tilt=-5,spirit=1.12,agitation=1,lift=6,cord=.3)
JAB=Pose(tilt=0,spirit=1.15,agitation=1,lift=0,thrust=1,cord=.5)
SPENT=Pose(tilt=3,spirit=.8,agitation=.4,lift=3,cord=.2)
DEAD=Pose(tilt=78,spirit=0,dead=1)


def keyed(t,keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row,i,n):
    t=phase(i,n,row in LOOPS);s=math.sin(math.tau*t)
    if row=='idle':return replace(IDLE,tilt=.6*s,spirit=1+.035*s,cord=.1*s,lift=1+.7*s)
    if row in {'walk','run'}:
        fast=row=='run'
        return replace(IDLE,tilt=(3 if fast else 1.5)+1.3*s,bob=-1.6*abs(s),
                       stride=1.45 if fast else 1,agitation=.35,lift=2+1.5*s,cord=.3*s)
    if row=='notice':return keyed(t,[(0,IDLE),(.5,Pose(tilt=-6,spirit=1.15,lift=4)),(1,IDLE)])
    if row=='windup':return replace(READY,tilt=-5+.65*s,lift=6+.7*s)
    if row=='attack_side':
        # Eight startup, three active, eleven recovery frames at 65 ms.
        return keyed(i/n,[(0,IDLE),(4/n,READY),(7/n,READY),(8/n,JAB),
                          (10/n,JAB),(11/n,SPENT),(19/n,IDLE),(1,IDLE)])
    if row=='hit':return keyed(t,[(0,IDLE),(.27,Pose(tilt=-13,spirit=.6,lift=5,cord=-.5)),(1,IDLE)])
    if row=='death':return keyed(t,[(0,IDLE),(.25,Pose(tilt=-8,spirit=1.1,lift=4)),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':return DEAD
    raise ValueError(row)


def extrude(c,P,yaw,outline,width,fill,highlight,shade,edge=INK):
    """Extruded side profile; the concave throat is real empty space."""
    a=[(x,-width,y) for x,y in outline];b=[(x,width,y) for x,y in outline]
    near,far=(b,a) if math.cos(math.radians(yaw))>=0 else (a,b)
    surface(c,P,far,shade,edge,1.2)
    # Draw connecting faces back to front. The near profile closes the shell.
    faces=[]
    for i in range(len(a)):
        k=(i+1)%len(a);pts=[far[i],far[k],near[k],near[i]]
        faces.append((sum(depth(v,yaw) for v in pts)/4,i,pts))
    for _,i,pts in sorted(faces):
        x,y=outline[i];xx,yy=outline[(i+1)%len(a)]
        surface(c,P,pts,highlight if yy==y and xx>x else shade,edge,.65)
    surface(c,P,near,fill,edge,1.4)


def base_art(c,yaw,prop_form):
    P=projection(yaw)
    # Rectangular wooden portable base, topped by the iron machine bed.
    extrude(c,P,yaw,[(-43,0),(-43,-5),(-39,-9),(39,-9),(43,-5),(43,0)],21,
            WOOD,WOOD_L,WOOD_D)
    extrude(c,P,yaw,[(-40,-9),(-40,-12),(-37,-14),(37,-14),(40,-12),(40,-9)],19,
            IRON,IRON_L,IRON_D)
    surface(c,P,[(20,-9,-14),(38,-9,-14),(38,9,-14),(20,9,-14)],METAL,INK,.85)
    for z in (-3,0,3):seam(c,P,[(25,z,-14.15),(33,z,-14.15)],METAL_D,.7)
    # Needle hole, presser plate and bobbin cover seam are physically fixed.
    c.disk(P(29,0,-14.4),1.2,INK,None)
    seam(c,P,[(15,-12,-14.2),(15,12,-14.2)],GOLD_D,.8)
    z=21 if yaw<90 else -21
    seam(c,P,[(-39,z,-4),(39,z,-4)],WOOD_L,1.)
    if not prop_form:
        seam(c,P,[(-11,z,-8),(-7,z,-5),(-4,z,-6)],WOOD_D,1.15)


PROFILE=[(-35,-14),(-35,-62),(-31,-74),(-24,-81),(-15,-83),(20,-83),
         (29,-80),(34,-73),(34,-47),(28,-44),(20,-46),(18,-60),(14,-63),
         (-10,-63),(-15,-60),(-18,-53),(-18,-14)]


def arm_art(c,yaw,prop_form):
    P=projection(yaw)
    extrude(c,P,yaw,PROFILE,8,IRON,IRON_L,IRON_D)
    # Gilt lining, decal and molded highlights on the physical broad faces.
    z=8.2 if yaw<90 else -8.2
    seam(c,P,[(-31,z,-61),(-27,z,-73),(-19,z,-78),(19,z,-78),(27,z,-74)],IRON_L,2.)
    seam(c,P,[(-30,z,-20),(-30,z,-56),(-24,z,-67),(-15,z,-71),(21,z,-71)],GOLD,1.15)
    seam(c,P,[(-22,z,-21),(-22,z,-54),(-18,z,-62)],GOLD_D,1.)
    # Geometric floral badge, kept on the operator side only.
    if yaw<85:
        for x,y in [(-26,-42),(-26,-35),(-26,-28)]:
            q=P(x,z,y);c.poly([add(q,(0,-3)),add(q,(2,0)),add(q,(0,3)),add(q,(-2,0))],GOLD_L,GOLD_D,.55)
        surface(c,P,[(-6,z,-76),(12,z,-76),(12,z,-72),(-6,z,-72)],GOLD_D,None)
        for x in (-3,1,5,9):seam(c,P,[(x,z,-75),(x,z,-73)],GOLD_L,.6)
        if not prop_form:seam(c,P,[(-33,z,-51),(-28,z,-48),(-31,z,-45)],IRON_D,1.2)
    # Metallic face plate at the needle end of the head, on its true +x face.
    surface(c,P,[(34,-6,-72),(34,6,-72),(34,6,-49),(34,-6,-49)],METAL_D,INK,.85)
    for y in (-68,-61,-54):seam(c,P,[(34.2,-4,y),(34.2,4,y)],METAL,.8)


def wheel_art(c,yaw,spin):
    P=projection(yaw)
    # Handwheel lies in the transverse (z,y) plane at the back of the arm.
    def rim(x,r):return [(x,r*math.cos(math.tau*k/24),r*math.sin(math.tau*k/24)) for k in range(24)]
    outer=rim(-4,16);inner=rim(-4,11)
    # Rim thickness and open spokes, not an opaque disk in the throat.
    back=rim(0,16)
    for k in range(24):
        j=(k+1)%24
        surface(c,P,[back[k],back[j],outer[j],outer[k]],IRON_D,INK,.5)
    for k in range(24):
        j=(k+1)%24
        surface(c,P,[outer[k],outer[j],inner[j],inner[k]],IRON_L,INK,.65)
    for k in range(5):
        a=math.radians(spin)+math.tau*k/5
        seam(c,P,[(-4,0,0),(-4,12*math.cos(a),12*math.sin(a))],IRON_L,2.2)
    surface(c,P,rim(-5,4),METAL,INK,.8)
    seam(c,P,outer[:9],GOLD_L,.9)


def spool_art(c,yaw):
    P=projection(yaw)
    for y,rx in ((0,5),(-11,5)):
        surface(c,P,[(rx*math.cos(math.tau*k/16),rx*math.sin(math.tau*k/16),y) for k in range(16)],WOOD_L,INK,.8)
    # A wound red spool and the top flange/pin.
    surface(c,P,[(-3,0,0),(3,0,0),(3,0,-11),(-3,0,-11)],THREAD,INK,.8)
    for y in range(-10,0,2):seam(c,P,[(-3,2,y),(3,2,y-.5)],THREAD_L,.65)
    surface(c,P,[(5*math.cos(math.tau*k/16),5*math.sin(math.tau*k/16),-11) for k in range(16)],WOOD_L,INK,.8)
    seam(c,P,[(0,0,-11),(0,0,-15)],METAL_L,1.5)


def guide_art(c,yaw):
    P=projection(yaw)
    # Tension disks and the eye of the guide on the operator side.
    c.disk(P(0,0,0),3.5,METAL_D,INK,.75)
    c.disk(P(0,.5,0),2.1,GOLD_L,INK,.6)
    seam(c,P,[(0,0,0),(3,0,5)],METAL_L,1.2)


def presser_art(c,yaw):
    P=projection(yaw)
    seam(c,P,[(-4,0,-40),(-4,0,-19)],INK,3.6)
    seam(c,P,[(-4,0,-40),(-4,0,-19)],METAL,2.1)
    surface(c,P,[(-7,-4,-17),(2,-4,-17),(4,4,-17),(-7,4,-17)],METAL_L,INK,.85)
    seam(c,P,[(-6,0,-16),(3,0,-16)],METAL_D,1.)
    # Needle clamp, distinct from the presser foot; never leaves the machine.
    seam(c,P,[(0,0,-43),(0,0,-37)],METAL_D,4.5)
    c.disk(P(0,4,-39),2.2,METAL_L,INK,.65)


def needle_art(c,charged):
    # The possessed needle gets a compact spectral sheath, not a second
    # projectile or long stream. Its physical steel center remains visible.
    if charged:
        c.poly([(-3.4,-2),(3.4,-2),(2.7,NEEDLE_LENGTH-4),(0,NEEDLE_LENGTH+1),
                (-2.7,NEEDLE_LENGTH-4)],(174,239,190,168),GHOST_D,.65)
    w=2.0 if charged else 1.4
    c.poly([(-w,0),(w,0),(w*.75,NEEDLE_LENGTH-4),(0,NEEDLE_LENGTH),
            (-w*.75,NEEDLE_LENGTH-4)],METAL_L,METAL_D,.65)
    c.line([(-.5,2),(-.5,NEEDLE_LENGTH-6)],'#f4eed8',.6)
    c.oval((0,NEEDLE_EYE),.58,1.35,INK,None)


def ghost_art(c,look,active):
    c.poly([(-10,14),(-13,6),(-15,-2),(-12,-10),(-7,-15),(1,-17),(9,-13),
            (13,-7),(13,1),(7,8),(1,13),(-1,9),(-5,14)],GHOST,GHOST_D,1.2)
    c.line([(-12,-4),(-9,-11),(-3,-14),(3,-14)],GHOST_L,1.5)
    for x in (-5,5):
        c.oval((x,-4),2.8,3.1,GHOST_D,None)
        c.oval((x+look,-4),1.05,1.35,GHOST_L,None)
    c.line([(-8,-9),(-2,-6 if active else -7)],GHOST_D,1.2)
    c.line([(2,-6 if active else -7),(8,-9)],GHOST_D,1.2)
    c.line([(-4,3),(0,1),(4,3)],GHOST_D,1.2)


def needle_pose(p,yaw,body):
    """The same needle is seated in the clamp or extended on its thread."""
    side=1 if yaw<90 else -1;P=projection(yaw)
    seated=add(P(*CLAMP_SOCKET),(0,-p.lift))
    # Guide the needle from the clamp to the height of the sewing plate.
    target=(seated[0]+side*35*p.thrust,seated[1]+30*p.thrust)
    degrees=p.tilt*side-90*side*p.thrust
    scale=1+.25*p.thrust
    at=body(target)
    eye=add(at,rot((0,NEEDLE_EYE*scale),degrees))
    return at,degrees,scale,eye


def view_frame(p,t,yaw,*,mirrored=False,prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P=projection(yaw);f=math.cos(math.radians(yaw));side=1 if f>=0 else -1
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    origin=(cx,GROUND-(7 if prop_form else 16)-max(P(x,z,0)[1] for x,z in MOUNTS)+p.bob-10*p.dead)
    angle=p.tilt*side
    body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,cx,socket=CORD_SOCKET,ground=GROUND)
    telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=MOUNTS,ground=GROUND,
                     ink=INK,rubber=RUBBER,rubber_l=RUBBER_L,metal_d=METAL_D,metal_l=METAL_L,project=projection,level_floor=True,prop_support=True)
    with c.part('bed',key=('bed',yaw,prop_form),at=origin,degrees=angle):
        if not c.cached:base_art(c,yaw,prop_form)
    wheel_at=body(P(*WHEEL_SOCKET))
    spin=round(t*20)%5*14.4 if p.agitation>.1 else 0
    # Wheel on the rear casting; the arm occludes the near edge correctly.
    with c.part('handwheel',key=('wheel',yaw,spin),at=wheel_at,degrees=angle):
        if not c.cached:wheel_art(c,yaw,spin)
    if not prop_form and p.spirit>.02:
        # The bobbin spirit rises into the open throat, not through the casting.
        at=body(P(9,1,-38));look=round(f*2)/2
        with c.part('ghost',key=('ghost',look,p.agitation>.5),at=at,degrees=angle,scale_y=p.spirit):
            if not c.cached:ghost_art(c,look,p.agitation>.5)
    with c.part('arm',key=('arm',yaw,prop_form),at=origin,degrees=angle):
        if not c.cached:arm_art(c,yaw,prop_form)
    with c.part('spool',key=('spool',yaw),at=body(P(*SPOOL_SOCKET)),degrees=angle):
        if not c.cached:spool_art(c,yaw)
    if f>.12:
        with c.part('guide',key=('guide',yaw),at=body(P(*GUIDE_SOCKET)),degrees=angle):
            if not c.cached:guide_art(c,yaw)
    with c.part('presser',key=('presser',yaw),at=body(P(29,0,0)),degrees=angle):
        if not c.cached:presser_art(c,yaw)
    at,degrees,scale,eye=needle_pose(p,yaw,body)
    # Feed thread from the spool via the fixed tension guide to the moving eye.
    # The rear view hides the guide's route behind the casting, not the tether.
    g=body(P(*GUIDE_SOCKET)); start=body(P(SPOOL_SOCKET[0]+3,SPOOL_SOCKET[1],SPOOL_SOCKET[2]-9))
    head=body(P(31,0,-42));root=g if f>.12 else head
    with c.part('thread',at=root):
        if f>.12:
            pts=[start,body(P(-7,8,-80)),g,head]
            c.line([sub(v,root) for v in pts],THREAD,1.05)
        slack=2+5*(1-p.thrust)
        pts=bezier(head,add(head,(side*5,slack)),add(eye,(-side*9,slack)),eye,n=14)
        c.line([sub(v,root) for v in pts],THREAD,1.2)
        c.line([sub(v,root) for v in pts[3:-3]],THREAD_L,.55)
    charged=p.thrust>.8
    with c.part('needle',key=('needle',charged),at=at,degrees=degrees,scale_y=scale):
        if not c.cached:needle_art(c,charged)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):return view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    if row=='turnaround':return view_frame(IDLE,0,TURN_YAWS[n-1-i if left else i],mirrored=left)
    return view_frame(pose(row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW,mirrored=left)


TRACK_PARENTS={k:'bed' for k in ('arm','handwheel','ghost','cord')}
TRACK_PARENTS.update({k:'arm' for k in ('spool','guide','presser','thread','needle')})
for x,z in MOUNTS:
    name=f'foot_{x}_{z}';TRACK_PARENTS[name+'_stem']='bed';TRACK_PARENTS[name]=name+'_stem'
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Haunted Sewing Machine'},
    'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk'},
    'actions':{'default_preset':'barrow_sewing_machine_jab'},
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
        'locomotion.turnaround':'turnaround','action.melee.primary':'attack_side',
        'combat.hurt':'hit','combat.death':'death'}.items()},
    'tags':['enemy','undead','barrow','construct'],
}


def render(out_dir:str|Path,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
