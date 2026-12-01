"""Segfault — a corrupted centipede from the Automaton dimension.

The ordinary locomotion is a metachronal wave down a single segmented
body. A fault then offsets whole segments (and their attached limbs) as
if a block of memory were read from the wrong address. The attack is a
head-first realignment, not a second baked-in world-space rush.

Published as actual named, reusable runtime parts. The shell and face
have authored projected views; the legs use the shared two-link IK.
The corruption uses local effects and per-segment transforms, so there
is no reason to flatten the animal into a whole-frame effect flipbook.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ._appliance_art import projection, depth
from ...authoring.rig import (
    add, sub, rotate_point as rot, norm, lerp_tuple as mix, smoothstep as smooth, smooth_track as track, frame_phase as phase,
)
from ...authoring.part_scene import PartScene
from ._bug_parts import dissolve_parts
from . import _art_cast_kit as K

TARGET_NAME = 'segfault'
FRAME_SIZE = (208, 118)
CENTER_X = 104.
GROUND = 104
BODY_BOX = (44, 58, 165, GROUND+1)
SIDE_YAW = 14.
TURN_YAWS = (166., 146., 126., 106., 90., 74., 54., 34., 14.)
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 600, 150, 550
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
BASE_ROWS = [('idle',8,125), ('walk',12,75), ('run',12,55),
             ('turnaround',len(TURN_YAWS),45), ('notice',6,90),
             ('windup',12,50), ('attack_side',26,50),
             ('hit',6,70), ('death',14,75), ('death_idle',4,180)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','death_idle'}
# The segment centers are stable physical identities from tail to neck.
SEGMENTS = tuple(-52.+14.*i for i in range(7))
HEAD_X = 47.
INK = '#211d29'
CARAPACE = '#514858'
SHADOW = '#302936'
RIDGE = '#948395'
MAGENTA = '#a65391'
MAGENTA_L = '#ce8fbb'
FAULT = '#e4a0cf'
FAULT_L = '#f7d4ec'
HARD = '#92848e'
DARK = '#534651'
EYE = '#eadbe3'


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    notice: float = 0.
    load: float = 0.
    fault: float = 0.
    wave: float = -1.
    snap: float = 0.
    settle: float = 0.
    death: float = 0.


def attack_pose(ms):
    # The full attack row includes the same startup as the pinned windup row.
    # All 50 ms frame boundaries align exactly with the intended active interval.
    if ms < WINDUP_MS:
        u=ms/WINDUP_MS
        return Pose(load=track(u,[(0,0),(.32,.52),(.78,1),(1,1)]),
                    fault=track(u,[(0,0),(.18,0),(.82,1),(1,1)]), wave=-.15+1.4*u)
    if ms < WINDUP_MS+ACTIVE_MS:
        u=(ms-WINDUP_MS)/ACTIVE_MS
        return Pose(fault=.68*(1-smooth(u)), wave=.82-1.30*u,
                    snap=track(u,[(0,1),(.45,1),(1,.68)]), settle=.08*u)
    u=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(fault=.22*(1-smooth(u)), wave=-.5,
                snap=.6*(1-smooth(min(1.,u/.55))),
                settle=track(u,[(0,.4),(.22,1),(.65,.2),(1,0)]))


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row=='idle': return Pose(gait=t)
    if row in ('walk','run'): return Pose(gait=t,stride=1. if row=='run' else .66)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(notice=track(t,[(0,0),(.4,1),(.68,1),(1,0)]))
    if row=='windup': return attack_pose(WINDUP_MS*i/n)
    if row=='attack_side': return attack_pose(MOVE_MS*i/n)
    if row=='hit': return Pose(fault=math.sin(math.pi*t)*.75, wave=1.3,settle=math.sin(math.pi*t)*.55)
    if row=='death': return Pose(fault=track(t,[(0,0),(.24,1),(.85,.6),(1,.25)]), wave=1.5,death=smooth(t))
    if row=='death_idle': return Pose(death=1.,fault=.25,wave=1.5)
    raise ValueError(row)


def shape_size(i):
    # First two plates taper to the terminal pair. Seven paired-leg segments.
    return (6.0,6.5,7.2) if i==0 else (7.4,7.8,8.0) if i==1 else (8.2,9.,9.2)


def projected_shell(c,yaw,rx,rz,ry,hot,head=False):
    """Faceted domed plates in object space, with curved missing-texture cells.

    x is the longitudinal axis; z labels the physical sides. The camera
    projection and surface visibility are shared with the appendage sockets.
    """
    P=projection(yaw)
    a=math.radians(yaw)
    eye=(math.sin(a),math.cos(a),-.35)
    def project(v):return P(*v)
    def dist(face):return sum(sum(x*y for x,y in zip(v,eye)) for v in face)/len(face)
    def visible(face):
        u=[b-a for a,b in zip(face[0],face[1])];v=[b-a for a,b in zip(face[0],face[2])]
        cross=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        return sum(x*y for x,y in zip(cross,eye))>1e-7
    # Rounded rear and front edges, with a thicker leading lip. Rings are
    # CCW around +x in (z, y-down) coordinates; near face normal +z.
    xs=(-rx,-.70*rx,.02*rx,.72*rx,rx)
    radius=(.68,1.08,1.,.88,.61) if head else (.65,.92,1.,.96,.70)
    sides=16
    rings=[[(x,rz*r*math.cos(math.tau*j/sides),ry*r*math.sin(math.tau*j/sides))
            for j in range(sides)] for x,r in zip(xs,radius)]
    faces=[]
    for i,(left,right) in enumerate(zip(rings,rings[1:])):
        for j in range(sides):
            k=(j+1)%sides
            face=[left[j],left[k],right[k],right[j]]
            if not visible(face):continue
            top=math.sin(math.tau*(j+.5)/sides)
            # Interrupted checker band around each shell; the caps remain
            # graphite so the silhouette reads as armor, not a pink worm.
            band=(not head) and (i in (1,2)) and top<.25
            bright=band and (i+j//2)%2==0
            color=(MAGENTA_L if top<-.4 else MAGENTA) if bright else (CARAPACE if top<.2 else SHADOW)
            if not band and top<-.65: color=RIDGE
            if head and top<.15:
                color=RIDGE if top<-.40 else CARAPACE
            if hot and band:
                color=(FAULT_L if bright else FAULT) if hot==2 else (FAULT if bright else MAGENTA)
            faces.append((dist(face),face,color))
    for ring,rev in ((rings[0],True),(rings[-1],False)):
        face=list(reversed(ring)) if rev else ring
        if visible(face):faces.append((dist(face),face,SHADOW))
    # Dark outer silhouette plus close-fitting panels, no detached shadows.
    # Draw panel seams only along the longitudes and plate lip, not every
    # tiny tessellation edge.
    for _,face,color in sorted(faces,key=lambda v:v[0]):
        c.poly([project(v) for v in face],color,INK,.45)
    for j in range(sides):
        k=(j+1)%sides
        face=[rings[2][j],rings[2][k],rings[3][k],rings[3][j]]
        if visible(face) and math.sin(math.tau*(j+.5)/sides)<.1:
            c.line([project(rings[3][j]),project(rings[3][k])],FAULT_L if hot==2 else RIDGE,.8)
    if head:
        # Distinct head shield, not another missing-texture plate. The
        # eyes sit on the raised front quarter of its domed carapace.
        for side in (-1.,1.):
            if side*math.cos(a)<-.15:continue
            def eye_point(phi,y,offset=0.):
                # Rounded facet between the side and the front cap.
                t=math.radians(phi)
                return (rx*(.33+.65*math.sin(t))+offset,
                        side*rz*(.98-.40*math.sin(t)),y*ry)
            # The angular brow and eye are projected with the head, not
            # pasted on its 2D outline. Enlarge the eye for the game scale.
            eye_pts=[eye_point(0,-.49),eye_point(78,-.41),eye_point(73,.06),eye_point(5,.19)]
            c.poly([project(v) for v in eye_pts],INK,None)
            glint=[eye_point(6,-.33),eye_point(72,-.30),eye_point(69,-.02),eye_point(11,.04)]
            c.poly([project(v) for v in glint],FAULT_L if hot else '#efc5df',None)
            c.line([project(eye_point(0,-.43)),project(eye_point(78,-.39))],INK,1.2)
            cheek=[(rx*.23,side*rz*.98,ry*.18),(rx*.67,side*rz*.89,ry*.21),
                   (rx*.80,side*rz*.79,ry*.44),(rx*.36,side*rz*.85,ry*.55)]
            c.poly([project(v) for v in cheek],SHADOW,INK,.55)
        if math.sin(a)>.25:
            # Central front shield and paired palps stay readable head-on.
            c.poly([project((rx+.1,z*rz,y*ry)) for z,y in ((-.36,-.48),(.36,-.48),(.49,.24),(0,.65),(-.49,.24))],
                   CARAPACE,INK,.8)
            c.line([project((rx+.15,-.31*rz,-.35*ry)),project((rx+.15,.31*rz,-.35*ry))],RIDGE,.85)


def centers(p,yaw):
    P=projection(yaw)
    # Keep the deepest feet on a fixed world floor during the turn. The
    # fault offsets whole plates, independent of the common ground anchor.
    foot_depth=max(P(x,z,0)[1] for x in SEGMENTS for z in (-15.,15.))
    origin=(CENTER_X,GROUND-25-foot_depth)
    out=[]
    for i,x in enumerate((*SEGMENTS,HEAD_X)):
        u=i/len(SEGMENTS)
        activated=smooth((p.wave-u+.15)/.29)*p.fault
        # Blocks with alternating offsets leave actual visible gaps. All
        # limbs retain the plate's transform, even during this fault.
        pattern=(0.,-1.,.4,-1.,.4,-1.,.4,-1.)[i]
        fault_y=pattern*17.*activated
        fault_x=(1 if i%2 else -1)*2.4*activated
        bob=math.sin(math.tau*p.gait-i*.78)*(.6+1.8*p.stride)
        lift=-(11*p.load+9*p.notice)*u**2
        y=bob+lift+fault_y+4*p.settle*u+10*p.death
        xx=x*(1-.09*p.load)+fault_x+8*p.snap*u**2
        pt=add(origin,P(xx,0,y))
        ang=(math.sin(math.tau*p.gait-i*.78)*3*p.stride - 12*p.load*u + 8*p.snap*u
             + pattern*6*activated + 28*p.death*(1 if i%2 else -1))*math.cos(math.radians(yaw))
        hot=2 if activated>.70 or p.snap>.65 else 1 if activated>.20 or p.load>.7 else 0
        out.append((pt,ang,hot,activated))
    return out,origin


def limb_art(c,length,upper,far):
    # These sprites are reused at every joint. Pivots are the proximal end.
    dark=SHADOW if far else DARK
    light=CARAPACE if far else HARD
    if upper:
        c.disk((0,0),2.1,dark,INK,.65)
        c.poly([(-1.9,0),(-2.3,3),(-1.4,length-1),(0,length+1),(1.6,length-1),(2.,3),(1.7,0)],dark,INK,.9)
        c.line([(-.8,2),(-.7,length-2)],light,.8)
        c.disk((0,length),1.65,light,INK,.7)
    else:
        c.poly([(-1.55,0),(-1.2,length*.58),(-.8,length-2),(.0,length),(1.3,length-2),(1.1,length*.45),(1.5,0)],dark,INK,.75)
        c.line([(-.45,1),(-.45,length-2)],light,.65)


def limb(c,name,root,end,length,upper,far):
    dx,dy=sub(end,root)
    angle=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=('leg',length,upper,far),at=root,degrees=angle,scale_y=norm((dx,dy))/length):
        if not c.cached:limb_art(c,length,upper,far)


def leg_geometry(i,side,p,yaw,cs,origin):
    P=projection(yaw); x=SEGMENTS[i]; _,rz,ry=shape_size(i)
    pos,ang,_,fault=cs[i]
    # Same socket on the underside of the shell in every projected view.
    hip=add(pos,rot(P(1.,side*rz*.72,ry*.57),ang))
    u=(p.gait+i*.165+(0 if side>0 else .5))%1
    travel=1-4*u if u<.5 else -1+4*(u-.5)
    lift=0 if u<.5 else math.sin(math.tau*(u-.5))*6*p.stride
    # The leg waves travel backward relative to the body during stance.
    # A fractured segment tucks its attached legs rather than tearing them off.
    goal=add(origin,P(x-2.5+travel*7*p.stride-3*p.load+4*p.snap,
                      side*15.,25.-1.8-lift))
    tuck=add(hip,rot(P(-4.,side*5.,12.),ang))
    goal=mix(goal,tuck,.84*fault)
    # The terminal pair splays rearward; the other walking legs keep
    # their shorter stride. This gives the tail its own silhouette.
    if i==0:goal=add(goal,P(-4.,side*1.5,-1.))
    dead_goal=add(hip,P(-7.,side*3.,-4.))
    goal=mix(goal,dead_goal,p.death)
    # Foot goals and the true reachable endpoints are intentionally distinct.
    bend=1. if math.cos(math.radians(yaw))>=0 else -1.
    if abs(math.cos(math.radians(yaw)))<.20:bend=-side
    l1,l2=12.,15.
    knee,tip=two_bone_ik_points(hip,goal,l1,l2,bend=bend,fold_margin=.1,extension_margin=.1)
    return hip,knee,tip


def draw_leg(c,i,side,p,yaw,cs,origin,far):
    a,b,d=leg_geometry(i,side,p,yaw,cs,origin)
    name=f'leg_{i}_{side:+d}'
    limb(c,name+'_upper',a,b,12.,True,far)
    limb(c,name+'_lower',b,d,15.,False,far)


def draw_feeler(c,name,yaw,head,side,p,far):
    P=projection(yaw);pos,ang,hot,_=head
    root=add(pos,rot(P(8.,side*6.,-6.8),ang))
    raise_angle=14+38*p.load+28*p.notice-8*p.snap
    # Rotate two local segments about their attachment; preserve identities.
    d=P(10.,side*4.,-4.-raise_angle*.13)
    tip=P(7.,side*4.,-1.-raise_angle*.11)
    d=rot(d,ang);tip=rot(tip,ang)
    mid=add(root,d);end=add(mid,tip)
    for k,(a,b,length) in enumerate(((root,mid,12.),(mid,end,10.))):
        v=sub(b,a);angle=math.degrees(math.atan2(-v[0],v[1]))
        with c.part(name+str(k),key=('feeler',k,far,hot),at=a,degrees=angle,scale_y=norm(v)/length):
            if not c.cached:
                c.line([(0,0),(0,length)],INK,1.9 if not k else 1.5)
                c.line([(0,1),(0,length-.4)],FAULT if hot else (CARAPACE if far else RIDGE),.85)
                if k:c.disk((0,length),.9,FAULT_L if hot else HARD,None)


def draw_jaw(c,name,yaw,head,side,p,far):
    P=projection(yaw);pos,ang,hot,_=head
    hinge=add(pos,rot(P(7.8,side*7.3,3.2),ang))
    # The paired forcipules pivot open during loading and close at release.
    opened=p.load*(1-p.snap)
    # Separate claws remain physically on their own side in both facings.
    k=round(opened*6)/6
    with c.part(name,key=('jaw',yaw,side,far,k,hot),at=hinge,degrees=ang):
        if not c.cached:
            shape=[(0,0,-1),(5,side*(1+4*k),-1),(12,side*(1+6*k),-1),
                   (16,side*(.4+6*k),-4),(13,side*(.1+3*k),3.8),(5,side*.2,5),(-1,0,2)]
            c.poly([P(*v) for v in shape],SHADOW if far else DARK,INK,1.)
            c.line([P(2,side*.3,.8),P(8,side*(.6+4*k),.9),P(12,side*(.5+6*k),-.8)],FAULT_L if hot else HARD,1.0)


def draw_fault(c,i,cs,p):
    if i==0:return
    a,b=cs[i-1],cs[i]; d=norm(sub(a[0],b[0]))
    if max(a[3],b[3])<.3 or d<17:return
    # A couple of missing words hang in the gap; they are independent local
    # FX parts and never affect body metrics.
    at=mix(a[0],b[0],.5)
    k=(i%2,2 if max(a[3],b[3])>.7 else 1)
    with c.part(f'fault_{i}',key=('fault',k),at=at):
        if not c.cached:
            c.poly([(-3,-2),(0,-2),(0,0),(-3,0)],FAULT_L,None)
            c.poly([(1,1),(3,1),(3,3),(1,3)],MAGENTA,None)
            if k[1]==2:c.poly([(-1,-5),(1,-5),(1,-4),(-1,-4)],FAULT,None)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    cs,origin=centers(p,yaw)
    facing=math.cos(math.radians(yaw))
    far_side=-1 if facing>=0 else 1
    near_side=-far_side
    order=sorted(range(8),key=lambda i:depth((SEGMENTS[i] if i<7 else HEAD_X,0.,0.),yaw))
    for i in order:
        if i==7:continue
        draw_leg(c,i,far_side,p,yaw,cs,origin,True)
    draw_feeler(c,'feeler_' + str(far_side)+'_',yaw,cs[-1],far_side,p,True)
    draw_jaw(c,'jaw_'+str(far_side),yaw,cs[-1],far_side,p,True)
    for i in order:
        pos,ang,hot,_=cs[i]
        if i<7:
            size=shape_size(i)
            with c.part(f'plate_{i}',key=('shell',size,yaw,hot),at=pos,degrees=ang):
                if not c.cached:projected_shell(c,yaw,*size,hot)
        else:
            with c.part('head',key=('head',yaw,hot),at=pos,degrees=ang):
                if not c.cached:projected_shell(c,yaw,12.0,11.0,9.2,hot,head=True)
    for i in order:
        if i<7:draw_leg(c,i,near_side,p,yaw,cs,origin,False)
    draw_jaw(c,'jaw_'+str(near_side),yaw,cs[-1],near_side,p,False)
    draw_feeler(c,'feeler_'+str(near_side)+'_',yaw,cs[-1],near_side,p,False)
    for i in range(1,8):draw_fault(c,i,cs,p)
    if p.death:
        dissolve_parts(c,p.death,lambda name:0. if name.startswith(("leg_","feeler_")) else .08, start=.12,end=.98,fall=4.,tile_px=4)
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Segfault','Multileg','Standard','Medium','Walk',
    ['bug','centipede','glitch'], 'A segmented Automaton centipede whose plates lose registration before snapping back into a forward strike.')
ACTOR_METADATA['tags']=['enemy','automaton','bug']
ACTOR_METADATA['actions']={'default_preset':'segfault_lunge'}
for semantic,row in [('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']['events']=[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'segfault.lunge'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'segfault.lunge'}]
TRACK_PARENTS={}
for i in range(7):
    for side in (-1,1):
        name=f'leg_{i}_{side:+d}'
        TRACK_PARENTS[name+'_upper']=f'plate_{i}'
        TRACK_PARENTS[name+'_lower']=name+'_upper'
for side in (-1,1):TRACK_PARENTS['jaw_'+str(side)]='head'
for side in (-1,1):
    name='feeler_'+str(side)+'_'
    TRACK_PARENTS[name+'0']='head';TRACK_PARENTS[name+'1']=name+'0'


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','walk','run')]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
