"""Front-loading washer: ordinary hardware, a possessed drum, and an unbalanced load.

The door is on the physical +x face. The hinge and detergent drawer remain
on the same physical z sides in all views. Only the spirit, telescoping feet,
and impact effect are possession-specific. No baked ground shadows.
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
from ...authoring.rig import add, rotate_point as rot, frame_phase as phase, smooth_track as track
from ._appliance_art import side_on_projection as projection, surface, seam, draw_power_cord, telescoping_feet

TARGET_NAME = 'barrow_washing_machine'
FRAME_SIZE = (256, 176)
CENTER_X, GROUND = 128, 154
BODY_BOX = (91, 44, 165, 155)
SIDE_YAW = 60
TURN_YAWS = (120, 105, 90, 75, 60)
BASE_ROWS = [('idle',8,140), ('walk',12,90), ('run',12,70), ('turnaround',5,45),
             ('notice',6,95), ('windup',10,65), ('attack_side',24,65),
             ('hit',6,70), ('death',12,85), ('death_idle',4,200)]
MIRROR_OF = {f'{r}~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{r}~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','windup','death_idle'}
MOUNTS = ((-19,-22),(-19,22),(19,-22),(19,22))
CORD_SOCKET = (-25,-15,-5)
DRAIN_SOCKET = (-25,13,-7)
DOOR_SOCKET = (27,0,-43)
HINGE_SOCKET = (28,-25,-43)
LATCH_SOCKET = (28,25,-43)
DIAL_SOCKET = (27,19,-79)
DRAWER_SOCKET = (27,-14,-79)
INK = '#303632'
ENAMEL, ENAMEL_L, ENAMEL_D = '#c6c5af','#e8e5cf','#989e91'
TEAL, TEAL_L, TEAL_D = '#759b91','#b6c9b2','#48645d'
METAL, METAL_L, METAL_D = '#949f94','#d6ded0','#586860'
RUBBER, RUBBER_L = '#414742','#78837a'
GHOST, GHOST_L, GHOST_D = '#91c1a2','#d8eed2','#456c5c'
REACH = 90

@dataclass(frozen=True)
class Pose:
    tilt: float = 0.
    bob: float = 0.
    stride: float = 0.
    spirit: float = 1.
    spin: float = 0.
    shock: float = 0.
    cord: float = 0.
    dead: float = 0.

IDLE = Pose()
READY = Pose(tilt=-4, bob=-1, spirit=1.08, spin=1, cord=.3)
BUCK = Pose(tilt=9, bob=-6, spirit=1.1, spin=1, cord=.7)
SLAM = Pose(tilt=0, bob=3, spirit=.9, spin=1, shock=1, cord=.6)
SPENT = Pose(tilt=-2, spirit=.85, spin=.2, cord=.2)
DEAD = Pose(tilt=78, spirit=0, dead=1)


def keyed(t,keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); s=math.sin(math.tau*t)
    if row=='idle':return replace(IDLE,tilt=.4*s,spirit=1+.025*s,cord=.08*s)
    if row in ('walk','run'):
        fast=row=='run'
        return replace(IDLE,tilt=(2 if fast else 1)+1.2*s,bob=-1.8*abs(s),stride=1.3 if fast else 1,cord=.25*s,spin=.12)
    if row=='notice':return keyed(t,[(0,IDLE),(.5,replace(IDLE,tilt=-6,spirit=1.1)),(1,IDLE)])
    if row=='windup':return replace(READY,tilt=2.5*math.sin(math.tau*t*2),bob=-abs(s)*2)
    if row=='attack_side':
        p=keyed(i/n,[(0,IDLE),(4/n,READY),(9/n,BUCK),(10/n,SLAM),(13/n,SLAM),
                      (14/n,SPENT),(21/n,IDLE),(1,IDLE)])
        wobble=2.5*p.spin*math.sin(math.pi*i/2) if i<9 else 0
        return replace(p,tilt=p.tilt+wobble,shock=1. if 10<=i<14 else 0.)
    if row=='hit':return keyed(t,[(0,IDLE),(.3,Pose(tilt=-11,spirit=.6,cord=-.5)),(1,IDLE)])
    if row=='death':return keyed(t,[(0,IDLE),(.25,READY),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':return DEAD
    raise ValueError(row)


def depth(v,yaw):
    x,z,_=v;a=math.radians(yaw)
    return x*math.sin(a)+z*math.cos(a)


def cabinet_art(c,yaw):
    P=projection(yaw)
    # Rectangular enclosure, rounded corners in plan; flat front panel.
    plan=[(-25,-25),(-22,-28),(22,-28),(26,-24),(26,24),(22,28),(-22,28),(-25,25)]
    lower=[(x,z,0) for x,z in plan];upper=[(x,z,-89) for x,z in plan]
    for i in sorted(range(8),key=lambda i:depth(lower[i],yaw)+depth(lower[(i+1)%8],yaw)):
        j=(i+1)%8
        x=(plan[i][0]+plan[j][0])/2;z=(plan[i][1]+plan[j][1])/2
        if depth((x,z,0),yaw)<=0:continue
        front=i==3
        fill=ENAMEL if front else ENAMEL_D if abs(z)>25 else '#b2b4a2'
        surface(c,P,[lower[i],lower[j],upper[j],upper[i]],fill,INK,1.4)
        surface(c,P,[(plan[i][0],plan[i][1],0),(plan[j][0],plan[j][1],0),
                     (plan[j][0],plan[j][1],-7),(plan[i][0],plan[i][1],-7)],TEAL_D,INK,.75)
        if not front and abs(z)>25:
            side=28 if z>0 else -28
            seam(c,P,[(-19,side,-80),(18,side,-80),(18,side,-10)],'#d7d8c3',1.2)
            for y in (-17,-21,-25):seam(c,P,[(-17,side,y),(-6,side,y)],'#69766c',1.4)
    surface(c,P,upper,ENAMEL_L,INK,1.1)
    seam(c,P,[(-20,-24,-89),(19,-24,-89),(23,-20,-89)],'#fcf4dc',1.2)
    # Rear electrical and drain fittings are physical, not relocated when turning.
    if depth(CORD_SOCKET,yaw)>-12:
        c.disk(P(*CORD_SOCKET),2.8,RUBBER,INK,.85)
    # Front upper console and lower service panel; plane is the same as the door.
    front=lambda z,y:P(26.2,z,y)
    c.line([front(-23,-67),front(23,-67)],'#f1e9d6',1.1)
    c.poly([front(-24,-89),front(24,-89),front(24,-68),front(-24,-68)],TEAL,INK,1.1)
    c.line([front(-23,-86),front(23,-86)],TEAL_L,1.2)
    c.line([front(-23,-8),front(23,-8)],ENAMEL_D,1.3)
    c.poly([front(-22,-2),front(-10,-2),front(-10,-6),front(-22,-6)],ENAMEL_D,INK,.65)


def disk_plane(c,P,x,z,y,r,fill,edge=INK,w=1.0):
    c.poly([P(x,z+r*math.cos(i*math.tau/48),y+r*math.sin(i*math.tau/48)) for i in range(48)],fill,edge,w)


def front_hardware(c,yaw,spin):
    P=projection(yaw);f=lambda z,y:P(27,z,y)
    # Detergent drawer, recessed handle, a tiny status lamp and selector knob.
    c.poly([f(-22,-85),f(-6,-85),f(-6,-73),f(-22,-73)],ENAMEL_L,INK,.85)
    c.line([f(-19,-76),f(-10,-76)],TEAL_D,1.3)
    disk_plane(c,P,*DIAL_SOCKET,5.2,TEAL_D,INK,.9)
    disk_plane(c,P,28.5,19,-79,4.2,ENAMEL_L,INK,.7)
    a=math.radians(spin);c.line([P(29,19,-79),P(29,19+3*math.cos(a),-79+3*math.sin(a))],TEAL_D,1.3)
    for k in range(3):
        disk_plane(c,P,27,2+k*4,-80,1.15,GHOST_L if spin and k==2 else TEAL_D,None)
    for k in range(2):c.line([f(2+k*4,-75),f(4+k*4,-75)],TEAL_L,.8)


def door_back(c,yaw):
    P=projection(yaw)
    # The round porthole projects as an ellipse from the side. The offset x
    # layers make the rim visibly proud of the enamel front.
    for x,r,fill,edge in [(26.5,26,TEAL_D,INK),(28,24.5,METAL_D,INK),
                           (30,23,METAL,INK),(30.5,20.5,RUBBER,INK),(31,18.6,'#304f50',INK)]:
        disk_plane(c,P,x,0,-43,r,fill,edge,1.)
    # Recessed drum wall and its rim.
    disk_plane(c,P,31.1,0,-43,16.3,'#577c78',TEAL_D,.65)
    c.line([P(31,-15,-46),P(31,-12,-54),P(31,-4,-59)],'#9cb5a7',1.)


def drum_art(c,yaw,spin):
    P=projection(yaw)
    for k in range(12):
        a=math.radians(spin+k*30)
        z,y=15*math.cos(a),-43+15*math.sin(a)
        disk_plane(c,P,31.4,z,y,1.05,METAL_L,None)
    for k in range(3):
        a=math.radians(spin+k*120)
        q=lambda r,da:P(31.6,r*math.cos(a+da),-43+r*math.sin(a+da))
        c.poly([q(12,-.16),q(16,-.12),q(16,.12),q(12,.16)],METAL_D,TEAL_D,.55)


def spirit_art(c,yaw,spin,agitated,spirit):
    P=projection(yaw)
    # The spirit is behind the window, constrained to the physical drum.
    # It tumbles during spin-up, with its eyes still oriented in the glass.
    a=math.radians(spin) if agitated else 0
    dz=2.4*math.sin(a);dy=2.4*math.cos(a) if agitated else 0
    f=lambda z,y:P(32,z*spirit+dz,y*spirit-43+dy)
    c.poly([f(-11,3),f(-11,-4),f(-7,-10),f(0,-12),f(7,-9),f(11,-3),
            f(10,4),f(6,10),f(1,8),f(-4,12),f(-9,8)],GHOST,GHOST_D,1.15)
    c.line([f(-8,-4),f(-5,-8),f(0,-9)],GHOST_L,1.3)
    for z in (-4.5,4.5):
        c.poly([f(z+2.45*math.cos(i*math.tau/24),-1+2.9*math.sin(i*math.tau/24)) for i in range(24)],GHOST_D,None)
        c.line([f(z-.4,-2),f(z-.4,-.5)],GHOST_L,.85)
    c.line([f(-7,-5),f(-2,-3 if agitated else -5)],GHOST_D,1.2)
    c.line([f(2,-3 if agitated else -5),f(7,-5)],GHOST_D,1.2)
    c.line([f(-3,5),f(0,3),f(3,5)],GHOST_D,1.1)


def glass_art(c,yaw):
    P=projection(yaw)
    disk_plane(c,P,32.5,0,-43,18.2,(130,185,177,43),(127,172,158,155),.9)
    def arc(r,start,end):
        return [P(33,r*math.cos(math.radians(start+(end-start)*i/24)),
                     -43+r*math.sin(math.radians(start+(end-start)*i/24))) for i in range(25)]
    c.line(arc(17,198,270),(224,245,222,195),1.5)
    c.line(arc(22,20,110),METAL_L,1.15)
    # Hinge and handle stay attached at the same sides of the door.
    f=lambda z,y:P(33,z,y)
    c.poly([f(-26,-48),f(-21,-48),f(-21,-38),f(-26,-38)],METAL_D,INK,.85)
    c.poly([f(21,-48),f(26,-47),f(26,-39),f(21,-38)],TEAL_L,INK,.85)
    c.line([f(23,-46),f(23,-40)],METAL_D,1.1)


def shock_art(c,side,index):
    # Short low pressure fronts / chipped dust. Unlike the blender's vortex,
    # they expand along the floor from the slam rather than orbit the actor.
    # Each active frame has a local flipbook texture, with no contact shadow.
    alpha=(235,215,170,110)[index]
    # The leading edge extends to the damaging reach from the first active
    # frame; two raised pressure crests travel over that low impact region.
    f=lambda x,y:(side*x,y)
    c.poly([f(24,0),f(43,-5),f(61,-8),f(83,-3),f(REACH,0),
            f(68,1),f(43,2)],(116,182,151,round(alpha*.55)),None)
    for j in range(2):
        x=39+index*7+j*19;h=12-j*4
        c.poly([f(x-13,1),f(x-6,-h*.5),f(x+1,-h),f(x+6,-h*.7),
                f(min(REACH,x+17),0),f(x+4,-2),f(x-3,0)],(144,210,166,alpha),None)
        c.line([f(x-6,-h*.5),f(x+1,-h),f(x+6,-h*.7),f(min(REACH,x+13),-1)],(229,247,204,alpha),1.7)
    for j in range(3):
        x=36+index*7+j*11;y=-5-((j+index)%3)*4
        c.poly([f(x,y),f(x+4,y-3),f(x+6,y),f(x+2,y+2)],(190,198,159,alpha),None)


def view_frame(p,t,yaw,*,mirrored=False,prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P=projection(yaw);side=1 if yaw<90 else -1
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    origin=(cx,GROUND-(5 if prop_form else 14)-max(P(x,z,0)[1] for x,z in MOUNTS)+p.bob-9*p.dead)
    angle=p.tilt*side
    body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,cx,socket=CORD_SOCKET,ground=GROUND)
    # Stowed hose is attached to the case and shares the rigid cabinet pose.
    with c.part('drain_hose',key=('drain',yaw),at=origin,degrees=angle):
        if not c.cached:
            q=[P(*v) for v in (DRAIN_SOCKET,(-32,13,-8),(-35,13,-19),(-35,13,-36),(-32,13,-46),(-25,13,-46))]
            c.line(q,INK,5.2);c.line(q,RUBBER_L,2.8)
            for x,y in q[1:-1]:c.line([(x-1.3,y-1),(x+1.3,y+1)],RUBBER,.75)
    telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=MOUNTS,ground=GROUND,
                     ink=INK,rubber=RUBBER,rubber_l=RUBBER_L,metal_d=METAL_D,metal_l=METAL_L,project=projection,level_floor=True,prop_support=True)
    with c.part('cabinet',key=('cabinet',yaw),at=origin,degrees=angle):
        if not c.cached:cabinet_art(c,yaw)
    spin=(round(t*24)%12)*30 if p.spin>.4 else 0
    with c.part('controls',key=('controls',yaw,round(p.spin*2)*60),at=origin,degrees=angle):
        if not c.cached:front_hardware(c,yaw,round(p.spin*2)*60)
    with c.part('door',key=('door',yaw),at=origin,degrees=angle):
        if not c.cached:door_back(c,yaw)
    with c.part('drum',key=('drum',yaw,spin),at=origin,degrees=angle):
        if not c.cached:drum_art(c,yaw,spin)
    if not prop_form and p.spirit>.02:
        # Face is a localized flipbook within the fixed door geometry.
        spirit=round(p.spirit*8)/8
        with c.part('spirit',key=('spirit',yaw,spin,p.spin>.4,spirit),at=origin,degrees=angle):
            if not c.cached:spirit_art(c,yaw,spin,p.spin>.4,spirit)
    with c.part('glass',key=('glass',yaw),at=origin,degrees=angle):
        if not c.cached:glass_art(c,yaw)
    if p.shock and not prop_form:
        index=min(3,max(0,int(t*23)-10))
        for sign in (-1,1):
            with c.part(f'shock_{sign}',key=('shock',sign,index),at=(cx,GROUND-5)):
                if not c.cached:shock_art(c,sign,index)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):return view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    if row=='turnaround':return view_frame(IDLE,0,TURN_YAWS[n-1-i if left else i],mirrored=left)
    return view_frame(pose(row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW,mirrored=left)


TRACK_PARENTS={k:'cabinet' for k in ('controls','door','drum','spirit','glass','cord','drain_hose')}
for x,z in MOUNTS:
    name=f'foot_{x}_{z}';TRACK_PARENTS[name+'_stem']='cabinet';TRACK_PARENTS[name]=name+'_stem'
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Haunted Washing Machine'},
    'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Heavy','locomotion_hint':'Walk'},
    'actions':{'default_preset':'barrow_washing_machine_slam'},
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.run':'run','locomotion.turnaround':'turnaround',
        'action.melee.primary':'attack_side','combat.hurt':'hit','combat.death':'death'}.items()},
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
