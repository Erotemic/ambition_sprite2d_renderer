"""Haunted countertop blender and its intact, unpossessed prop form.

The jar, blade hub, lid, handle and control sockets are shared object-space
geometry. Only the ghost, extended foot mounts and attack effects are haunted.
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
from ...authoring.rig import (
    add, sub, mul, lerp_tuple as mix, norm, rotate_point as rot, frame_phase as phase, smooth_track as track,
)
from ._appliance_art import side_on_projection as projection, surface, seam, draw_power_cord, appliance_foot_goal, telescoping_feet

TARGET_NAME = 'barrow_blender'
FRAME_SIZE = (224, 184)
GROUND = 163
CENTER_X = 112
BODY_BOX = (84, 66, 140, 164)
SIDE_YAW = 30
TURN_YAWS = (150, 120, 90, 60, 30)
BASE_ROWS = [('idle',8,140), ('walk',12,90), ('run',12,70), ('turnaround',5,44),
             ('notice',6,95), ('windup',8,65), ('attack_side',22,65),
             ('hit',6,70), ('death',12,85), ('death_idle',4,200)]
MIRROR_OF = {f'{r}~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(f'{r}~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','windup','death_idle'}
CORD_SOCKET = (-24,-11,-5)
DIAL_SOCKET = (24,7,-12)
HANDLE_TOP = (-21,0,-79)
HANDLE_BOTTOM = (-15,0,-39)
SPOUT = (23,0,-81)
LID_SEAT = (0,0,-82)
MOUNTS = ((-17,-12),(-17,12),(17,-12),(17,12))

INK = '#302d2b'
ENAMEL, LIGHT, DARK = '#69958e','#a1bdb0','#405f5c'
METAL, METAL_L, METAL_D = '#929d95','#d5d8c5','#58645d'
RUBBER, RUBBER_L = '#43423b','#7a786a'
GLASS, GLASS_L, GLASS_D = '#b0c9b8','#e0e8ce','#687f75'
GHOST, GHOST_L, GHOST_D = '#91c1a2','#d1ead0','#527f71'
RUST = '#94604c'

@dataclass(frozen=True)
class Pose:
    tilt: float = 0.
    bob: float = 0.
    stride: float = 0.
    spirit: float = 1.
    agitation: float = 0.
    lid: float = 0.
    whirl: float = 0.
    cord: float = 0.
    dead: float = 0.

IDLE = Pose()
READY = Pose(tilt=-7,bob=2,spirit=1.12,agitation=.8,lid=1,cord=.3)
WHIRL = Pose(tilt=0,bob=-2,spirit=1.2,agitation=1,lid=12,whirl=1,cord=.8)
SPENT = Pose(tilt=8,bob=1,spirit=.66,agitation=.2,lid=2,cord=.3)
DEAD = Pose(tilt=82,spirit=0,dead=1)


def keyed(t,keys):
    return Pose(**{k:track(t,[(a,getattr(p,k)) for a,p in keys]) for k in Pose.__dataclass_fields__})


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); s=math.sin(math.tau*t)
    if row=='idle':return replace(IDLE,tilt=.65*s,spirit=1+.035*s,cord=.1*s)
    if row in {'walk','run'}:
        fast=row=='run'
        return replace(IDLE,tilt=(3 if fast else 1.5)+1.2*s,bob=-1.6*abs(s),stride=1.4 if fast else 1,cord=.3*s,agitation=.2)
    if row=='notice':return keyed(t,[(0,IDLE),(.5,Pose(tilt=-5,spirit=1.13,lid=1)),(1,IDLE)])
    if row=='windup':return replace(READY,tilt=-7+1.1*s,agitation=.8+.1*s,lid=1+.6*s)
    if row=='attack_side':
        # Key at exact authored frame boundaries: 8 tell, 4 hit, 10 recovery.
        p=keyed(i/n,[(0,IDLE),(4/n,READY),(7/n,READY),(8/n,WHIRL),
                     (11/n,WHIRL),(12/n,SPENT),(18/n,IDLE),(1,IDLE)])
        shake=.85*p.agitation*(1-p.whirl)*math.sin(math.pi*i/2)
        return replace(p,tilt=p.tilt+shake)
    if row=='hit':return keyed(t,[(0,IDLE),(.25,Pose(tilt=-14,spirit=.55,lid=3,cord=-.6)),(1,IDLE)])
    if row=='death':return keyed(t,[(0,IDLE),(.25,Pose(tilt=-8,spirit=1.15,lid=5)),(.85,DEAD),(1,DEAD)])
    if row=='death_idle':return DEAD
    raise ValueError(row)


def ring(rx,rz,y,n=12):
    return [(rx*math.cos(math.tau*i/n),rz*math.sin(math.tau*i/n),y) for i in range(n)]


def depth(v,yaw):
    a=math.radians(yaw);return v[0]*math.sin(a)+v[1]*math.cos(a)


def solid(c,P,yaw,rings,colors):
    """Visible faces of a stack of matching bevel rings, with closed top."""
    faces=[]
    for j,(lower,upper) in enumerate(zip(rings,rings[1:])):
        for i in range(len(lower)):
            k=(i+1)%len(lower); pts=[lower[i],lower[k],upper[k],upper[i]]
            d=sum(depth(v,yaw) for v in pts)/4
            # Back faces would paint across the front at the silhouette.
            if d>=-1e-5:faces.append((d,j,i,pts))
    for d,j,i,pts in sorted(faces):
        shades=colors[j]; fill=shades[min(len(shades)-1,int((i%4)/4*len(shades)))]
        surface(c,P,pts,fill,INK,.75)
    surface(c,P,rings[-1],colors[-1][0],INK,1.25)


def base_art(c,yaw,prop_form):
    P=projection(yaw)
    solid(c,P,yaw,[ring(25,18,0),ring(28,20,-4),ring(27,19,-20),ring(22,15,-27)],
          [(RUBBER,RUBBER_L),(ENAMEL,DARK,LIGHT),(LIGHT,ENAMEL,DARK),(METAL,)])
    # Raised circular coupling and four shallow vents on the physical +z side.
    solid(c,P,yaw,[ring(14,12,-27),ring(15,13,-31),ring(13,11,-34)],
          [(METAL_D,METAL),(METAL,METAL_L),(METAL_D,)])
    if math.cos(math.radians(yaw))>0:
        for x in (-13,-9,-5,-1):seam(c,P,[(x,18,-9),(x+2,18,-13)],DARK,1.4)
        if not prop_form:seam(c,P,[(-19,17,-5),(-15,18,-7),(-11,18,-5)],RUST,1.3)
    # The control is on the forward x face, offset toward the real +z side.
    surface(c,P,[(25,-12,-18),(25,12,-18),(27,12,-5),(27,-12,-5)],METAL_D,INK,1.)
    for zz in (-8,-3):
        q=P(26,zz,-10);c.disk(q,1.4,METAL_L,INK,.55)


def dial_art(c,yaw,angle):
    P=projection(yaw); w=max(.22,abs(math.sin(math.radians(yaw))))
    c.oval((0,0),5*w,5,RUBBER,INK,1.1)
    c.oval((0,0),3.65*w,3.65,METAL,None)
    x,y=rot((0,-2.8),angle);c.line([(0,0),(x*w,y)],INK,1.2)


# Pitcher: tapered glass, thicker base and distinct pouring spout opposite
# the handle. The solid rear glass is tinted; the front pass is translucent.
JAR_BOTTOM=ring(13,12,-34)
JAR_RIM=ring(20,17,-82)
JAR_RIM[0]=SPOUT


def jar_back(c,yaw):
    P=projection(yaw)
    # A solid pale backing gives the glass silhouette contrast on dark caves.
    # The projected rings' extrema define the tapered silhouette.
    top=[P(*v) for v in JAR_RIM];bottom=[P(*v) for v in JAR_BOTTOM]
    lt,rt=min(top),max(top);lb,rb=min(bottom),max(bottom)
    c.poly([lt,min(top,key=lambda q:q[1]),rt,rb,max(bottom,key=lambda q:q[1]),lb],GLASS,GLASS_D,1.5)
    surface(c,P,JAR_BOTTOM,GLASS_D,INK,1.)
    surface(c,P,JAR_RIM,'#c5d5c1',GLASS_D,1.2)
    # Rear ribs are light through the vessel.
    for i in (2,5,8,11):seam(c,P,[JAR_RIM[i],JAR_BOTTOM[i]],'#91ad9e',1.)


def jar_front(c,yaw):
    P=projection(yaw)
    for i in range(len(JAR_RIM)):
        k=(i+1)%len(JAR_RIM)
        if depth(JAR_RIM[i],yaw)+depth(JAR_RIM[k],yaw)<0:continue
        surface(c,P,[JAR_BOTTOM[i],JAR_BOTTOM[k],JAR_RIM[k],JAR_RIM[i]],(192,221,202,41),None)
        seam(c,P,[JAR_RIM[i],JAR_BOTTOM[i]],'#79988b',.75)
    # Molded capacity lines on the same physical +z face.
    if math.cos(math.radians(yaw))>.12:
        for y,sz in ((-68,6),(-60,4),(-52,6),(-44,4)):
            z=12+(abs(y)-34)*5/48
            seam(c,P,[(-3,z,y),(-3+sz,z,y)],GLASS_D,.85)
    a,b=P(-5,15,-75),P(-3,12,-40)
    c.line([a,b],(237,247,221,185),1.6)
    # Foreground bottom lip only: keep the actual blade visible through glass.
    for i in range(len(JAR_BOTTOM)):
        k=(i+1)%len(JAR_BOTTOM)
        if depth(JAR_BOTTOM[i],yaw)+depth(JAR_BOTTOM[k],yaw)>=0:
            seam(c,P,[JAR_BOTTOM[i],JAR_BOTTOM[k]],METAL_D,1.5)
    seam(c,P,[JAR_RIM[i] for i in range(len(JAR_RIM))]+[JAR_RIM[0]],GLASS_L,1.)


def handle_art(c,yaw):
    P=projection(yaw)
    q=[P(*v) for v in (HANDLE_TOP,(-30,0,-79),(-37,0,-72),(-36,0,-48),(-27,0,-39),HANDLE_BOTTOM)]
    c.line(q,INK,7.8);c.line(q,METAL_D,5.3);c.line(q[:3],GLASS_L,1.3)
    c.line([q[-2],q[-1]],METAL,2.)


def lid_art(c,yaw):
    P=projection(yaw)
    solid(c,P,yaw,[ring(21,18,0),ring(21,18,-4),ring(17,14,-7)],
          [(RUBBER,RUBBER_L),(RUBBER,RUBBER_L),(METAL_D,)])
    surface(c,P,ring(6,5,-8),METAL,INK,1.)
    seam(c,P,[(-4,-3,-8),(3,-3,-8)],METAL_L,.8)


def blade_art(c,yaw,spin):
    P=projection(yaw)
    for a in (spin,spin+90,spin+180,spin+270):
        def v(x,z):
            q=rot((x,z),a);return (*q,-38)
        surface(c,P,[v(0,-1),v(10,-2),v(8,2),v(1,2)],METAL_L,METAL_D,.6)
    surface(c,P,ring(3,3,-39),METAL_D,INK,.7)


def ghost_art(c,look,agitation):
    # A local deformation component, separate face. Its tail stays inside
    # the jar; the outer attack vapor is a different part.
    lean=3*look*agitation
    c.poly([(-9,9),(-12,1),(-12,-8),(-8,-15),(0,-18),(8,-15),(12,-8),
            (11,1),(6,7),(1,15),(-2,11),(-7,15)],GHOST,GHOST_D,1.25)
    c.line([(-9,-9),(-5,-14),(2,-15)],GHOST_L,1.4)
    c.poly([(-9,4),(-3,8),(1,15),(-2,11),(-7,15)],GHOST_D,None)
    c.line([(-8+lean,1),(0+lean,3),(8+lean,0)],GHOST_D,.9)


def face_art(c,look,fierce):
    for x in (-5,5):
        c.oval((x,-1),3.2,3.0,GHOST_D,None)
        c.oval((x+look,-1),1.2,1.4,GHOST_L,None)
    c.line([(-9,-5),(-2,-2 if fierce else -4)],GHOST_D,1.3)
    c.line([(2,-2 if fierce else -4),(9,-5)],GHOST_D,1.3)
    c.line([(-3,5),(0,3),(3,5)],GHOST_D,1.35)


def foot_goal(x,z,yaw,t,stride,cx):
    return appliance_foot_goal(x,z,yaw,t,stride,cx,mounts=MOUNTS,ground=GROUND,project=projection,level_floor=True)


def feet(c,p,yaw,t,origin,body,prop_form):
    return telescoping_feet(c,p,yaw,t,origin,body,prop_form,mounts=MOUNTS,
                            ground=GROUND,ink=INK,rubber=RUBBER,rubber_l=RUBBER_L,
                            metal_d=METAL_D,metal_l=METAL_L,project=projection,level_floor=True,prop_support=True)


def vortex(c,p,t,body):
    if p.whirl<.05:return
    # Rings of vapor whip around the entire machine; no baked ground shadow.
    for j,(y,rx) in enumerate(((-79,29),(-64,39),(-49,49),(-34,47))):
        at=body((0,y)); a=math.tau*t*4+j*1.1
        with c.part(f'vapor_{j}',at=at):
            for half in (0,math.pi):
                pts=[(rx*math.cos(a+half+i/18*2.15)*p.whirl,
                      7*math.sin(a+half+i/18*2.15)) for i in range(19)]
                c.line(pts,GHOST_D,3.1);c.line(pts[:-3],GHOST_L,1.5)
            for k in range(2):
                q=(rx*math.cos(a+k*math.pi)*p.whirl,7*math.sin(a+k*math.pi))
                c.disk(q,1.8,GHOST_L,GHOST_D,.55)


def view_frame(p,t,yaw,*,mirrored=False,prop_form=False):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P=projection(yaw); f=math.cos(math.radians(yaw)); side=1 if f>=0 else -1
    cx=FRAME_SIZE[0]-CENTER_X if mirrored else CENTER_X
    origin=(cx,GROUND-(7 if prop_form else 16)-max(P(x,z,0)[1] for x,z in MOUNTS)+p.bob-10*p.dead)
    angle=p.tilt*side
    body=lambda q:add(origin,rot(q,angle))
    draw_power_cord(c,P,body,p,yaw,cx,socket=CORD_SOCKET,ground=GROUND)
    feet(c,p,yaw,t,origin,body,prop_form)
    with c.part('base',key=('base',yaw,prop_form),at=origin,degrees=angle):
        if not c.cached:base_art(c,yaw,prop_form)
    dial=round(p.agitation*6)*15
    with c.part('dial',key=('dial',yaw,dial),at=body(P(*DIAL_SOCKET)),degrees=angle):
        if not c.cached:dial_art(c,yaw,dial)
    with c.part('handle',key=('handle',yaw),at=origin,degrees=angle):
        if not c.cached:handle_art(c,yaw)
    with c.part('jar_back',key=('jar_back',yaw),at=origin,degrees=angle):
        if not c.cached:jar_back(c,yaw)
    spin=(round(t*16)%4)*22.5 if p.agitation>.4 else 0
    with c.part('blade',key=('blade',yaw,spin),at=origin,degrees=angle):
        if not c.cached:blade_art(c,yaw,spin)
    if not prop_form and p.spirit>.02:
        look=round(f*2)/2; ag=round(p.agitation*4)/4
        at=body((0,-58+math.sin(math.tau*t)*p.agitation*2))
        with c.part('ghost',key=('ghost',look,ag),at=at,degrees=angle,scale_y=p.spirit):
            if not c.cached:ghost_art(c,look,ag)
        with c.part('ghost_face',key=('face',look,p.agitation>.4),at=add(at,rot((0,-2*p.spirit),angle)),degrees=angle,scale_y=p.spirit):
            if not c.cached:face_art(c,look,p.agitation>.4)
    with c.part('jar_front',key=('jar_front',yaw),at=origin,degrees=angle):
        if not c.cached:jar_front(c,yaw)
    # Lid is firmly seated in ordinary form, and lifts only during haunting.
    # Ghost and vapor are optional; the pitcher and lid are always the same.
    at=body(add(P(*LID_SEAT),(0,-p.lid)))
    with c.part('lid',key=('lid',yaw),at=at,degrees=angle+p.lid*side*.45):
        if not c.cached:lid_art(c,yaw)
    if not prop_form:vortex(c,p,t,body)
    return c.finish(ground_lock=prop_form or p.dead==1)


def prop_frame(yaw=SIDE_YAW):return view_frame(replace(IDLE,spirit=0),0,yaw,prop_form=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    if row=='turnaround':return view_frame(IDLE,0,TURN_YAWS[n-1-i if left else i],mirrored=left)
    return view_frame(pose(row,i,n),phase(i,n,row in LOOPS),180-SIDE_YAW if left else SIDE_YAW,mirrored=left)


TRACK_PARENTS={k:'base' for k in ('dial','handle','jar_back','blade','jar_front','ghost','ghost_face','lid','cord')}
for x,z in MOUNTS:
    name=f'foot_{x}_{z}'; TRACK_PARENTS[name+'_stem']='base';TRACK_PARENTS[name]=name+'_stem'
for j in range(4):TRACK_PARENTS[f'vapor_{j}']='base'
ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'Haunted Blender'},
    'body':{'body_plan':'Prop','body_kind':'Standard','mass_class':'Medium','locomotion_hint':'Walk'},
    'actions':{'default_preset':'barrow_blender_whirl'},
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.run':'run','locomotion.turnaround':'turnaround',
        'action.melee.primary':'attack_side','combat.hurt':'hit','combat.death':'death'}.items()},
    'tags':['enemy','undead','barrow','construct'],
}


def render(out_dir: str | Path,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())
