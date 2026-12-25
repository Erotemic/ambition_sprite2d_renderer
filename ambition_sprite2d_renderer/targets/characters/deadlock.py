"""Deadlock: a software mantis with two mutually waiting scythe locks.

Four IK walking legs support a narrow raised prothorax. Its two raptorial
arms open during the tell, strike together, then briefly jam. The lock is
an artistic recovery pose, not a new grab or immobilization mechanic.
He is seen from the side, as the world is: the far limbs stand a little
behind the near ones on one ground line, and he turns by a crouch and a flip,
never through a view from the front.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._appliance_art import depth
from ...authoring.rig import (
    add, sub, rotate_point as rot, norm, smoothstep as smooth, smooth_track as track, frame_phase as phase, lerp_tuple as mix,
)
from ...authoring.part_scene import PartScene
from ._bug_parts import dissolve_parts
from . import _art_cast_kit as K

TARGET_NAME = 'deadlock'
FRAME_SIZE = (192, 168)
CX, GROUND = 95.5, 140.
BODY_BOX = (67, 43, 125, 141)
#: Just enough to set the far limbs apart from the near ones.
SIDE_YAW = 9.
TURN_YAWS = (180.-SIDE_YAW,)*5+(SIDE_YAW,)*6
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 600, 200, 700
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVER_MS
SAMPLE_MS = 50
BASE_ROWS = [('idle',8,125), ('walk',12,75), ('run',12,55),
             ('turnaround',11,40), ('notice',6,80),
             ('windup',WINDUP_MS//SAMPLE_MS,SAMPLE_MS),
             ('attack_side',MOVE_MS//SAMPLE_MS,SAMPLE_MS),
             ('hit',5,70), ('death',16,75), ('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run'}
TWEEN_ROWS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
INK = '#251e2c'; DARK = '#342b3d'; SHELL = '#595064'
MID = '#817087'; RIDGE = '#b4a4b7'; MAGENTA = '#a34b92'
PINK = '#d687c4'; WHITE = '#f9d9ef'; GOLD = '#edbb70'
ARM_L, BLADE_L = 21., 30.
LEG_L = (23., 25.)
HIP_MOUNTS = ((-18., -1.), (0., -2.))


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    load: float = 0.
    strike: float = 0.
    jam: float = 0.
    warning: float = 0.
    hurt: float = 0.
    dead: float = 0.


def projection(yaw):
    """A flat side view: depth moves a point along the ground, never up it."""
    a = math.radians(yaw)
    co,si = math.cos(a),math.sin(a)
    return lambda x,z,y: (x*co-z*si,y)


def attack_pose(ms):
    if ms < WINDUP_MS:
        u = ms/WINDUP_MS
        return Pose(load=track(u,[(0,0),(.25,.35),(.82,1),(1,1)]),
                    warning=track(u,[(0,0),(.24,.35),(.8,1),(1,1)]))
    if ms < WINDUP_MS+ACTIVE_MS:
        u = (ms-WINDUP_MS)/ACTIVE_MS
        return Pose(strike=1., jam=track(u,[(0,0),(.35,.12),(1,1)]), warning=1.)
    u = min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    jam = 1.-smooth((u-.35)/.55)
    return Pose(strike=jam, jam=jam, warning=.8*jam,
                hurt=.13*jam*abs(math.sin(5*math.pi*u)))


def pose(row,i,n):
    t = phase(i,n,row in LOOPS)
    if row in LOOPS:
        return Pose(gait=t,stride=0. if row=='idle' else .7 if row=='walk' else 1.)
    if row=='turnaround':
        dip = math.sin(math.pi*i/(n-1)) if 0<i<n-1 else 0.
        return Pose(load=.55*dip,gait=min(i,n-1-i)/n,stride=.8*dip)
    if row=='notice': return Pose(load=.35*math.sin(math.pi*t),warning=.55*math.sin(math.pi*t))
    if row=='windup': return attack_pose(i*SAMPLE_MS)
    if row=='attack_side': return attack_pose(i*SAMPLE_MS)
    if row=='hit': return Pose(hurt=math.sin(math.pi*t))
    if row=='death': return Pose(dead=t)
    if row=='death_idle': return Pose(dead=1.)
    raise ValueError(row)


def body_transform(p,yaw):
    P = projection(yaw)
    facing = math.cos(math.radians(yaw))
    pitch = (-12*p.load+13*p.strike-8*p.hurt+35*smooth(p.dead/.55))*facing
    bob = 1.2*math.sin(math.tau*p.gait)*(1.+p.stride)
    origin = (CX, GROUND-43+bob+3*p.load-2*p.strike+16*smooth(p.dead/.55))
    return lambda x,z,y: add(origin,rot(P(x,z,y),pitch)),pitch


def vadd(a,b): return tuple(x+y for x,y in zip(a,b))


def arm_points(p,side):
    """Fixed-length physical arm and blade in object space, x/z/down."""
    root = (11.,side*6.5,-28.)
    # Guard: forward elbow with blade folded upward. Tell: both elbows
    # rise and open laterally. Strike: the scythes extend and converge.
    a = 38.-56*p.load-43*p.strike+27*p.dead
    b = -73.-5*p.load+83*p.strike+24*p.dead
    spread = 18.+29*p.load-13*p.strike
    close = 12.+17*p.load-28*p.jam
    def vec(L,angle,azimuth):
        a,b = math.radians(angle),math.radians(side*azimuth)
        return (L*math.cos(a)*math.cos(b),L*math.cos(a)*math.sin(b),L*math.sin(a))
    elbow = vadd(root,vec(ARM_L,a,spread))
    tip = vadd(elbow,vec(BLADE_L,b,close))
    return root,elbow,tip


def leg_object_points(p,yaw,index,side):
    """Solve a physical two-link chain in its own plane, then project it.

    The knee's outward bend direction lives in object space. Selecting a
    branch in the projected screen plane can flip the knee at a front view.
    Use the shared planar IK solver in the plane spanned by the target
    direction and the outward bend direction instead.
    """
    f,pitch = body_transform(p,yaw)
    x,y = HIP_MOUNTS[index]
    root = (x,side*6.,y)
    P = projection(yaw)
    t = (p.gait + (0. if index==(side>0) else .5))%1.
    step = (1.-4*t) if t<.5 else (-1.+4*(t-.5))
    lift = 0. if t<.5 else 7.*p.stride*math.sin(math.tau*(t-.5))
    footx = (-35. if index==0 else 22.)+step*7*p.stride
    footz = side*(18. if index==0 else 15.)
    _,dy = P(footx,footz,0.)
    floor_depth = max(P(a,b,0.)[1] for a in (-35.,22.) for b in (-18.,18.))
    target_y = GROUND-2.+dy-floor_depth-lift
    # Solve the height in the physical frame from the ground plane. The
    # body lean must not move the planted endpoint away from the floor.
    footy = (target_y-f(footx,footz,0.)[1])/math.cos(math.radians(pitch))
    goal = (footx,footz,footy)
    if p.dead:
        goal = mix(goal,vadd(root,(-5. if index==0 else 6.,side*6.,12.)),smooth(p.dead/.6))
    def dot(a,b):return sum(x*y for x,y in zip(a,b))
    d=tuple(b-a for a,b in zip(root,goal))
    distance=max(1e-6,math.sqrt(dot(d,d)))
    axis=tuple(v/distance for v in d)
    pref=(-1. if index==0 else 1.,side*.85,0.)
    outward=tuple(v-dot(pref,axis)*a for v,a in zip(pref,axis))
    mag=math.sqrt(dot(outward,outward))
    outward=tuple(v/mag for v in outward)
    knee,tip=two_bone_ik_points((0.,0.),(distance,0.),*LEG_L,bend=1.,
                               fold_margin=.1,extension_margin=.1)
    # The shared solver's bend sign convention is independent of our
    # selected outward vector; map its middle joint to the outward half.
    sign=1. if knee[1]>=0 else -1.
    def place(pt):
        return tuple(r+pt[0]*a+sign*pt[1]*b for r,a,b in zip(root,axis,outward))
    return root,place(knee),place(tip)


def leg_points(p,yaw,index,side):
    f,_=body_transform(p,yaw)
    return tuple(f(*v) for v in leg_object_points(p,yaw,index,side))


def shell(c,yaw,stations,angle,kind,hot):
    """Loft a tapered armoured volume; checker panels are surface cells."""
    P=projection(yaw); theta=math.radians(angle)
    co,si=math.cos(theta),math.sin(theta)
    N=12
    def point(s,rz,rr,j):
        q=math.tau*j/N
        radial=rr*math.sin(q)
        return (s*co-radial*si,rz*math.cos(q),s*si+radial*co)
    rings=[[point(*station,j) for j in range(N)] for station in stations]
    faces=[]
    for i,(left,right) in enumerate(zip(rings,rings[1:])):
        for j in range(N):
            k=(j+1)%N
            pts=[left[j],left[k],right[k],right[j]]
            # Outward normal of the radial face, under the oblique camera.
            q=math.tau*(j+.5)/N
            normal=(-si*math.sin(q),math.cos(q),co*math.sin(q))
            eye=(math.sin(math.radians(yaw)),math.cos(math.radians(yaw)),0.)
            if sum(a*b for a,b in zip(normal,eye))<=0:continue
            shade=normal[2]
            col=RIDGE if shade<-.62 else MID if shade<-.15 else SHELL if shade<.3 else DARK
            if kind=='abdomen' and i in (1,2,3,4) and (i+j//2)%2==0:
                col=(PINK if hot else MAGENTA) if shade<.5 else '#67445f'
            if kind=='thorax' and i==2 and shade<.25:
                col=PINK if hot else MAGENTA
            faces.append((sum(depth(v,yaw) for v in pts)/4,pts,col))
    for ring in (rings[0],rings[-1]):
        faces.append((sum(depth(v,yaw) for v in ring)/N,ring,DARK))
    for _,pts,col in sorted(faces,key=lambda v:v[0]):
        c.poly([P(*v) for v in pts],col,INK,.52)


ABDOMEN = ((-43,1.8,2.5),(-37,6.,6.),(-28,10.8,9.4),(-16,11.,10.),(-6,7.,7.),(0,3.5,4.))
THORAX = ((0,4.6,4.5),(5,6.5,5.2),(12,5.6,4.8),(24,4.8,4.2),(32,6.5,5.8),(36,4.,3.4))
HEAD = ((-9,4.8,5.8),(-5,12.,9.2),(2,14.5,10.),(9,8.5,6.4),(14,3.1,2.9))


def draw_head(c,yaw,hot):
    shell(c,yaw,HEAD,-9.,'head',hot)
    P=projection(yaw); a=math.radians(yaw)
    # Wide compound eyes on the cheeks. Their surface normals turn away
    # smoothly; the far eye does not suddenly pop into a full eye.
    for side in (-1,1):
        v=.56*math.sin(a)+.83*side*math.cos(a)
        if v<=.02:continue
        center=P(3.,side*10.6,-3.8)
        rx=7.3*max(.06,min(1.,v)); ry=8.*min(1.,.72+.28*v)
        c.oval(center,rx,ry,DARK,INK,1.,angle=-12*side*math.sin(a))
        c.oval(add(center,(0.,-.3)),rx*.77,ry*.79,PINK if hot else '#a75b9e',None)
        cx,cy=center
        c.poly([(cx-rx*.58,cy-ry*.2),(cx-rx*.18,cy-ry*.66),
                (cx+rx*.56,cy-ry*.36),(cx+rx*.22,cy-ry*.06)],WHITE if hot else '#e2afd8',None)
        c.line([(cx-rx*.55,cy+ry*.12),(cx,cy+ry*.32),(cx+rx*.53,cy+ry*.08)],'#6e426c',.8)
    # Narrow central face shield and little opposed mandibles.
    c.poly([P(10.,-2.7,-3),P(13.,0.,-1),P(10.,2.7,-3),P(8.,0.,-7)],MID,INK,.65)
    for side in (-1,1):
        c.line([P(9.,side*2.8,1.),P(13.,side*2.,3.2),P(14.,side*.6,2.3)],INK,1.6)
        c.line([P(10.,side*2.6,1.),P(13.,side*2.,2.7)],RIDGE,.7)


def limb(c,name,a,b,length,far,kind,hot=False,hand=1):
    dx,dy=sub(b,a); span=max(.01,norm((dx,dy)))
    angle=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=('limb',kind,far,hot,hand),at=a,degrees=angle,scale_y=span/length):
        if c.cached:return
        dark=DARK if far else SHELL; light=MID if far else RIDGE
        if kind=='blade':
            # Cutting edge curves back from the tip to the serrated inner
            # face. One immutable scythe raster per facing/light variant.
            def shape(pts):return [(hand*x,y) for x,y in pts]
            outline=[(-2.5,-2.),(2.,-1.),(5.5,4.),(7.,12.),(5.4,22.),(1.,30.),
                     (-1.9,26.),(-2.3,22.),(-4.7,23.),(-3.8,17.),(-6.,18.),
                     (-4.8,12.),(-6.4,13.),(-4.,7.)]
            c.poly(shape(outline),dark,INK,1.2)
            c.poly(shape([(1.1,1.),(4.7,5.),(5.7,12.),(4.2,21.),(1.,28.),(1.1,16.)]),light,None)
            c.line(shape([(2.,1.),(5.4,9.),(5.,18.),(1.,28.)]),WHITE if hot else '#ded1df',1.05)
            c.poly(shape([(-1.,5.),(2.4,7.),(2.7,12.),(-2.1,11.)]),PINK if hot else MAGENTA,INK,.6)
            c.disk((0.,0.),3.,dark,INK,.8);c.disk((0.,0.),1.45,GOLD if hot else MID,INK,.5)
        elif kind=='arm':
            c.poly([(-3.1,-2),(3.1,-2),(3.7,7),(2.4,length-1),
                    (-2.4,length+1),(-4.,8)],dark,INK,1.1)
            c.line([(-1.7,2),(-2.5,8),(-1.4,length-2)],light,1.2)
            c.poly([(-1.8,5),(1.5,5),(2.2,11),(-2.3,11)],PINK if hot else MAGENTA,INK,.6)
            c.disk((0,length),3.2,light,INK,.8);c.disk((0,length),1.45,GOLD if hot else DARK,INK,.5)
        else:
            width=4.4 if kind=='upper' else 3.2
            c.line([(0,0),(0,length)],INK,width)
            c.line([(0,1),(0,length-1)],dark,width-1.5)
            c.line([(-.6,2),(-.6,length-2)],light,.85)
            if kind=='upper':c.disk((0,length),2.2,light,INK,.7)


def draw_arm(c,p,yaw,side,far):
    f,_=body_transform(p,yaw)
    root,elbow,tip=[f(*v) for v in arm_points(p,side)]
    name=f'arm_{side:+d}'
    hot=p.warning>.64
    hand=1 if math.cos(math.radians(yaw))>=0 else -1
    limb(c,name,root,elbow,ARM_L,far,'arm',hot)
    limb(c,name+'_blade',elbow,tip,BLADE_L,far,'blade',hot,hand)


def draw_legs(c,p,yaw,side,far):
    for i in range(2):
        root,knee,tip=leg_points(p,yaw,i,side); name=f'leg_{i}_{side:+d}'
        limb(c,name+'_upper',root,knee,LEG_L[0],far,'upper')
        limb(c,name+'_lower',knee,tip,LEG_L[1],far,'lower')
        # Short hooked tarsus is independently attached to the solved tip.
        P=projection(yaw)
        with c.part(name+'_foot',key=('foot',yaw,far),at=tip):
            if not c.cached:
                c.poly([P(*v) for v in ((-2,-1.5,-1.3),(2,-1.5,-1.3),(5,0,-.4),(4,1.5,.7),(-2,1.5,.6))],DARK if far else SHELL,INK,.7)
                c.line([P(0,0,-1),P(3,0,-.8)],MID,.7)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    f,pitch=body_transform(p,yaw); P=projection(yaw)
    far,near=sorted((-1,1),key=lambda s:depth((0,s,0),yaw))
    hot=p.warning>.64
    draw_legs(c,p,yaw,far,True);draw_arm(c,p,yaw,far,True)
    with c.part('abdomen',key=('abdomen',yaw,hot),at=f(-3.,0.,-1.),degrees=pitch):
        if not c.cached:shell(c,yaw,ABDOMEN,2.,'abdomen',hot)
    with c.part('thorax',key=('thorax',yaw,hot),at=f(0.,0.,-2.),degrees=pitch):
        if not c.cached:
            shell(c,yaw,THORAX,-67.,'thorax',hot)
            c.disk(P(0.,0.,-1.),3.6,DARK,INK,.9)
            for side in (-1,1):
                if side==near or abs(math.cos(math.radians(yaw)))<.35:
                    c.disk(P(11.,side*6.2,-26.),3.6,MID,INK,1.)
                    c.disk(P(11.,side*6.2,-26.),1.6,GOLD if hot else DARK,INK,.5)
    head=f(14.,0.,-40.)
    tilt=pitch+math.cos(math.radians(yaw))*(-6*p.load+7*p.strike+7*p.hurt+25*p.dead)
    with c.part('head',key=('head',yaw,hot),at=head,degrees=tilt):
        if not c.cached:draw_head(c,yaw,hot)
    for side in (far,near):
        root=add(head,rot(P(-1.,side*5.,-8.),tilt))
        sway=math.sin(math.tau*p.gait+side*.65)*5.+22*p.load-10*p.strike+22*p.dead
        with c.part(f'antenna_{side:+d}',key=('antenna',yaw,side,hot),at=root,degrees=tilt+sway*math.cos(math.radians(yaw))):
            if not c.cached:
                pts=[P(0.,0.,0.),P(-2.,side*2.,-9.),P(1.,side*3.,-18.),P(5.,side*5.,-24.)]
                c.line(pts,INK,2.1);c.line(pts,MID,1.05)
                c.disk(pts[-1],1.5,PINK if hot else MAGENTA,INK,.6)
    draw_legs(c,p,yaw,near,False);draw_arm(c,p,yaw,near,False)
    # The latch spark is confined to the contacting blades, never a second
    # gameplay hit volume. It dies while the arms are still jammed.
    if p.jam>.35 and p.dead==0:
        tips=[f(*arm_points(p,s)[2]) for s in (-1,1)]
        at=mix(tips[0],tips[1],.5)
        with c.part('lock_spark',key=('lock',p.jam>.8),at=at):
            if not c.cached:
                c.poly([(0,-4),(1,-1),(4,0),(1,1),(0,4),(-1,1),(-4,0),(-1,-1)],WHITE,None)
                c.disk((0,0),1.35,GOLD,None)
    if p.dead:
        dissolve_parts(c,p.dead,lambda name:0. if name.startswith(('antenna','leg','arm')) else .13,
                       fall=8.,tile_px=3)
    # Keep deliberately empty frames recorded even on the older PartScene
    # implementation. No visible pixels and no dummy draw in the atlas.
    if not c.ops:
        im=Image.new('RGBA',FRAME_SIZE)
        rigdoc.composite_canvas(im,Image.new('RGBA',(1,1)))
        return im
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Deadlock','Multileg','Standard','Medium','Walk',
    ['enemy','automaton','bug','mantis','blade_arms'],
    'A software mantis. Its scythes strike together and jam briefly, then disengage.')
ACTOR_METADATA['tags']=['enemy','automaton','bug','mantis']
ACTOR_METADATA['actions']={'default_preset':'deadlock_swipe'}
for semantic,row in [('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']=[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'deadlock.swipe'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'deadlock.swipe'}]
TRACK_PARENTS={'abdomen':'thorax','head':'thorax','antenna_-1':'head','antenna_+1':'head'}
for side in (-1,1):
    name=f'arm_{side:+d}'; TRACK_PARENTS[name]='thorax';TRACK_PARENTS[name+'_blade']=name
    for i in range(2):
        name=f'leg_{i}_{side:+d}'
        TRACK_PARENTS[name+'_upper']='abdomen' if i==0 else 'thorax'
        TRACK_PARENTS[name+'_lower']=name+'_upper';TRACK_PARENTS[name+'_foot']=name+'_lower'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEEN_ROWS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=TWEEN_ROWS,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
