"""Logic Bomb: a volatile bombardier beetle with a three-stage fuse.

The Detonate move ends the body. Its death row is a short rupture warning;
its death trait emits the damaging blast and FX at the end of that row.
All character art and the pre-blast fragmentation are runtime parts.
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
from ...chargen.geometry import hull
from ._appliance_art import projection, depth
from ...authoring.rig import (
    add, sub, rotate_point as rot, norm, smoothstep as smooth, smooth_track as track, frame_phase as phase, lerp_tuple as mix,
)
from ...authoring.part_scene import PartScene
from ._bug_parts import dissolve_parts
from . import _art_cast_kit as K

TARGET_NAME = 'logic_bomb'
FRAME_SIZE = (184, 128)
CX, GROUND = 92., 98
BODY_BOX = (46, 49, 139, GROUND+1)
SIDE_YAW = 14.
TURN_YAWS = (166.,148.,130.,110.,90.,70.,50.,32.,14.)
FUSE_MS, DETONATE_TAIL_MS, DEATH_MS = 1000, 50, 300
ATTACK_MS = FUSE_MS + DETONATE_TAIL_MS
FRAME_MS = 50
BASE_ROWS = [('idle',8,125),('walk',12,75),('run',12,55),
             ('turnaround',9,45),('notice',6,90),
             ('windup',FUSE_MS//FRAME_MS,FRAME_MS),
             ('attack_side',ATTACK_MS//FRAME_MS,FRAME_MS),
             ('hit',6,70),('death',10,DEATH_MS//10),('death_idle',1,200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run'}
INK = '#211c29'; DARK = '#302936'; SHELL = '#514657'; MID = '#77677b'
RIDGE = '#ab9aae'; MAGENTA = '#a65391'; PINK = '#d18fbc'; WHITE = '#fff0dc'
AMBER = '#e8ab55'; HOT = '#f9db91'; OFF = '#524044'; METAL = '#998a95'
VENT_LENGTHS = (13.,17.,25.)
MOUNTS = ((2.,7.),(10.,8.),(19.,7.))
LEG_LENGTHS = (14.,17.)


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    deploy: float = 0.
    charge: float = 0.
    unstable: float = 0.
    hurt: float = 0.
    dead: float = 0.
    gone: bool = False


def charge_pose(u):
    # A full panel stays on for the last quarter of the fuse. The body
    # braces at a fixed location; the move sets and holds zero velocity.
    return Pose(deploy=track(u,[(0,0),(.22,.25),(.72,1),(1,1)]),
                charge=track(u,[(0,0),(.24,.29),(.52,.60),(.77,1),(1,1)]),
                unstable=smooth((u-.70)/.30))


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row in LOOPS:return Pose(gait=t,stride=0. if row=='idle' else .66 if row=='walk' else 1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(charge=.22*math.sin(math.pi*t),deploy=.12*math.sin(math.pi*t))
    if row in ('windup','attack_side'):
        return charge_pose(min(1.,i*FRAME_MS/FUSE_MS))
    if row=='hit':return Pose(hurt=math.sin(math.pi*t))
    if row=='death':
        # Both attack and combat deaths enter the same short fuse. Start
        # fully armed, then rupture the shell. Do not draw a full blast:
        # the damage box and shared explosion FX start at the row's end.
        return Pose(deploy=1.-.35*smooth(t),charge=1.,unstable=1.,dead=t)
    if row=='death_idle':return Pose(gone=True)
    raise ValueError(row)


def body_transform(p,yaw):
    P=projection(yaw)
    # Lower the body during the tell; the six foot goals stay on the floor.
    y=GROUND-31+2.5*p.deploy+.8*math.sin(math.tau*p.gait)*p.stride+5*smooth(p.dead/.42)
    pitch=(2.*p.stride*math.sin(math.tau*p.gait)+10*p.deploy-5*p.hurt+8*smooth(p.dead/.5))*math.cos(math.radians(yaw))
    return lambda x,z,dy:add((CX,y),rot(P(x,z,dy),pitch))


def pitch(p,yaw):
    return (2.*p.stride*math.sin(math.tau*p.gait)+10*p.deploy-5*p.hurt+8*smooth(p.dead/.5))*math.cos(math.radians(yaw))


def vent_geometry(p):
    """Three fixed-length vent links in body-local coordinates."""
    pts=[(-23.,0.,4.)]
    # Fold the pressure vent under the abdomen. Do not aim it as a gun.
    angles=mix((160.,-5.,10.),(145.,-30.,-38.),p.deploy)
    for angle,L in zip(angles,VENT_LENGTHS):
        x,z,y=pts[-1]; a=math.radians(angle)
        pts.append((x+L*math.cos(a),z,y+L*math.sin(a)))
    return pts


def leg_geometry(p,yaw,i,side):
    f=body_transform(p,yaw); P=projection(yaw)
    x,z=MOUNTS[i]
    root=f(x,side*z,4.)
    u=(p.gait+(.5 if (i+(side>0))%2 else 0.))%1
    travel=1-4*u if u<.5 else -1+4*(u-.5)
    lift=0 if u<.5 else math.sin(math.tau*(u-.5))*5*p.stride
    xx=x+(-24.,-4.,13.)[i]+travel*7*p.stride+3*p.deploy*(i-1)
    dx,dy=P(xx,side*17,0)
    max_depth=max(P(a+(-24.,-4.,13.)[j],b*17,0)[1] for j,(a,_) in enumerate(MOUNTS) for b in (-1,1))
    floor=GROUND-2+dy-max_depth-lift
    goal=(CX+dx,floor)
    goal=mix(goal,f(x-4,side*6,7),smooth(p.dead/.5))
    bend=(1 if i>0 else -1)*(1 if math.cos(math.radians(yaw))>=0 else -1)
    if abs(math.cos(math.radians(yaw)))<.2:bend=-side
    knee,foot=two_bone_ik_points(root,goal,*LEG_LENGTHS,bend=bend,fold_margin=.1,extension_margin=.1)
    return root,knee,foot


def limb(c,name,a,b,L,far,upper):
    dx,dy=sub(b,a); angle=math.degrees(math.atan2(-dx,dy))
    with c.part(name,key=('leg',upper,far),at=a,degrees=angle,scale_y=norm((dx,dy))/L):
        if c.cached:return
        w=2.5 if upper else 1.5
        c.poly([(-w,0),(-w,4),(-w*.62,L-1),(0,L+1),(w*.70,L-1),(w*.9,3),(w,0)],DARK if far else SHELL,INK,.9)
        c.line([(-w*.45,2),(-w*.4,L-1)],MID if far else METAL,.85)
        if upper:c.disk((0,L),1.8,MID if far else RIDGE,INK,.6)


def legs(c,p,yaw,side,far):
    for i in range(3):
        a,b,d=leg_geometry(p,yaw,i,side);name=f'leg_{i}_{side:+d}'
        limb(c,name+'_upper',a,b,LEG_LENGTHS[0],far,True)
        limb(c,name+'_lower',b,d,LEG_LENGTHS[1],far,False)


def side_visible(yaw,j,n):
    phi=math.tau*(j+.5)/n
    return math.cos(phi)*math.cos(math.radians(yaw))-.35*math.sin(phi)>0


def shell(c,yaw,rx,rz,ry,kind,stage,pressure=0):
    """Project material-space plates on a rounded, longitudinal shell."""
    P=projection(yaw); a=math.radians(yaw); eye=(math.sin(a),math.cos(a),-.35)
    if kind=='abdomen':
        ry *= 1.+.12*pressure
        rz *= 1.+.05*pressure
    xs=(-rx,-.82*rx,-.44*rx,.04*rx,.50*rx,.84*rx,rx)
    radii=(.30,.73,.97,1.,.94,.62,.25)
    n=20
    rings=[[(x,rz*r*math.cos(math.tau*j/n),ry*r*math.sin(math.tau*j/n)) for j in range(n)] for x,r in zip(xs,radii)]
    faces=[]
    def add_face(poly,color):
        u=[b-a for a,b in zip(poly[0],poly[1])];v=[b-a for a,b in zip(poly[0],poly[2])]
        normal=(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
        if sum(x*y for x,y in zip(normal,eye))<=0:return
        d=sum(sum(x*y for x,y in zip(pt,eye)) for pt in poly)/len(poly)
        faces.append((d,poly,color))
    for k,(l,r) in enumerate(zip(rings,rings[1:])):
        for j in range(n):
            m=(j+1)%n;top=math.sin(math.tau*(j+.5)/n)
            color=RIDGE if top<-.74 else MID if top<-.38 else SHELL if top<.38 else DARK
            if kind=='abdomen' and 1<=k<=4 and top<.38 and (k+j//2)%2==0:
                color=("#e3a9d3" if stage==3 else PINK) if top<-.50 else MAGENTA
            add_face([l[j],l[m],r[m],r[j]],color)
    add_face(list(reversed(rings[0])),DARK);add_face(rings[-1],SHELL)
    silhouette=hull(P(*v) for ring in rings for v in ring)
    c.poly(silhouette,DARK,INK,1.1)
    for _,poly,color in sorted(faces,key=lambda v:v[0]):
        c.poly([P(*v) for v in poly],color,None)
    c.line([*silhouette,silhouette[0]],INK,1.0)
    # One plate rim, not a wireframe over the whole insect.
    if kind!='abdomen':
        for j in range(n):
            if side_visible(yaw,j,n):
                c.line([P(*rings[2][j]),P(*rings[2][(j+1)%n])],MID,.65)
    if kind=='abdomen':
        # Three physical status windows, on either side of the shell. Each
        # window follows the surface and illuminates in sequence.
        for side in (-1,1):
            if side*math.cos(a)<-.30:continue
            for i,k in enumerate((2,3,4)):
                x=xs[k];r=radii[k];z=side*rz*r*.94;y=-ry*r*.34
                w=3.15
                poly=[P(x-w,z*.97,y-3),P(x+w,z*.97,y-3),P(x+w,z,y+3.2),P(x-w,z,y+3.2)]
                c.poly(poly,OFF if i>=stage else AMBER if stage<3 else HOT,INK,.8)
                if i<stage:
                    c.line([poly[0],poly[1]],WHITE,.8)
                    # Countdown cells read as one, two, three lit panels.
                    if pressure>=2/3:
                        c.line([poly[1],poly[2]],WHITE,.55)
        # Split wing covers and a bright dorsal seam, fixed in object space.
        c.line([P(x,0,-ry*r) for x,r in zip(xs,radii)],INK,1.05)
        c.line([P(x,-rz*r*.13,-ry*r*.98) for x,r in zip(xs[1:-1],radii[1:-1])],RIDGE,.75)
        if pressure:
            # Cracks open along the curved wing case. Use the same
            # material rings as the shell and keep the far side hidden.
            for side in (-1,1):
                if side*math.cos(a)<-.15:continue
                q=[P(xs[1],side*rz*radii[1]*.55,-ry*radii[1]*.83),
                   P(xs[2],side*rz*radii[2]*.72,-ry*radii[2]*.69),
                   P(xs[3]-.8,side*rz*radii[3]*.43,-ry*radii[3]*.90),
                   P(xs[4],side*rz*radii[4]*.68,-ry*radii[4]*.73)]
                c.line(q,AMBER if pressure<2/3 else HOT,1.1)
                if pressure>=2/3:c.line(q,WHITE,.50)

    if kind=='head':
        for side in (-1,1):
            if side*math.cos(a)<-.35:continue
            center=P(rx*.37,side*rz*.75,-ry*.18)
            ew=math.hypot(rx*.34*math.cos(a),rz*.32*math.sin(a))
            c.oval(center,ew,ry*.34,INK,None)
            c.oval(add(center,(-.1,-.25)),ew*.73,ry*.24,HOT if stage else PINK,None)
            c.disk(add(center,(-.6,-.65)),.85,WHITE,None)
        c.poly([P(rx*.78,-rz*.35,ry*.16),P(rx*1.16,-rz*.24,ry*.38),P(rx*1.16,rz*.24,ry*.38),P(rx*.78,rz*.35,ry*.16)],DARK,INK,.8)


def antenna(c,p,yaw,side,far):
    f=body_transform(p,yaw);P=projection(yaw)
    root=f(29.,side*4.,-6.)
    points=[root,f(36.,side*7.,-12.-3*p.deploy),f(44.,side*10.,-10.-5*p.deploy)]
    for i,(a,b) in enumerate(zip(points,points[1:])):
        dx,dy=sub(b,a);L=10.;ang=math.degrees(math.atan2(-dx,dy))
        with c.part(f'antenna_{side:+d}_{i}',key=('antenna',i,far,p.charge>.8),at=a,degrees=ang,scale_y=norm((dx,dy))/L):
            if not c.cached:
                c.line([(0,0),(0,L)],INK,2.1 if not i else 1.6)
                c.line([(0,1),(0,L)],MID if far else RIDGE,.7)
                if i:c.disk((0,L),1.4,HOT if p.charge>.8 else METAL,INK,.6)


def draw_vent(c,p,yaw):
    f=body_transform(p,yaw);points=[f(*q) for q in vent_geometry(p)]
    for i,(a,b,L) in enumerate(zip(points,points[1:],VENT_LENGTHS)):
        dx,dy=sub(b,a);angle=math.degrees(math.atan2(-dx,dy))
        with c.part(f'vent_{i}',key=('vent',i,p.charge>.35,p.unstable>.65),at=a,degrees=angle,scale_y=max(.01,norm((dx,dy))/L)):
            if c.cached:continue
            w=(4.8,3.7,3.4)[i]
            c.poly([(-w,0),(-w,3),(-w*.75,L),(w*.75,L),(w,3),(w,0)],DARK,INK,1.0)
            c.line([(-w*.56,1),(-w*.52,L-1)],AMBER if p.charge>.35 else RIDGE,1.1)
            if i==2:
                c.line([(-w*.60,L*.42),(w*.60,L*.42)],HOT if p.charge>.35 else MID,1.4)
            if i==2:
                c.poly([(-w*.8,L-4),(-w-1,L-2),(-w-1,L),(w+1,L),(w+1,L-2),(w*.8,L-4)],MID,INK,.8)
                c.line([(-w,L-.5),(w,L-.5)],WHITE if p.unstable>.65 else AMBER if p.charge>.35 else INK,1.1)
            else:c.disk((0,L),w*.65,SHELL,INK,.75)
    return points[-1],points[-2]


def pressure_fx(c,p,yaw):
    """Small hot data blocks leak from the abdomen as pressure builds."""
    if p.unstable<=.02:return
    f=body_transform(p,yaw)
    # Separate stable tracks, with animated locations instead of new textures.
    count=min(5,1+int(4*p.unstable))
    for i in range(count):
        u=(p.unstable*1.7+i*.37)%1.
        side=1 if i%2 else -1
        at=f(-22.+i*5.,side*(8.+4*u),-12.-7*u)
        with c.part(f'pressure_{i}',key=('pressure',i%3),at=at):
            if c.cached:continue
            size=1.25+(i%3)*.4
            c.poly([(-size,-size),(size,-size),(size,size),(-size,size)],HOT if i%2 else PINK,INK,.45)
            c.line([(-size+.3,-size+.3),(size-.2,-size+.3)],WHITE,.55)


def rupture_core(c,p,yaw):
    """Local white-hot core, NOT a damage-radius effect.

    The engine creates the full-sized blast after this row. Keep a visible
    core to the last sample so the body never vanishes before the blast.
    """
    if p.dead<.35:return
    u=smooth((p.dead-.35)/.65)
    at=(CX,(BODY_BOX[1]+BODY_BOX[3]-1)*.5)
    with c.part('rupture_core',key=('rupture_core',round(9*u)),at=at):
        if not c.cached:
            k=round(9*u)/9
            r=4.+11*k
            # Angular pixel-stepped flash, confined to the body.
            pts=[(-r,-r*.27),(-r*.45,-r*.27),(-r*.45,-r*.72),(-r*.16,-r*.72),
                 (-r*.16,-r),(r*.17,-r),(r*.17,-r*.51),(r*.61,-r*.51),
                 (r*.61,-r*.22),(r,-r*.22),(r,r*.25),(r*.52,r*.25),
                 (r*.52,r*.58),(r*.19,r*.58),(r*.19,r),(-r*.18,r),
                 (-r*.18,r*.54),(-r*.60,r*.54),(-r*.60,r*.22),(-r,r*.22)]
            c.poly(pts,MAGENTA,INK,.65)
            c.poly([(x*.71,y*.71) for x,y in pts],HOT,None)
            c.poly([(x*.46,y*.46) for x,y in pts],WHITE,None)
    # Independent square fragments separate from the local core, then the
    # engine burst takes over. Their extents stay within the existing frame.
    for i in range(8):
        a=math.tau*i/8
        d=8.+18*u
        x=at[0]+math.cos(a)*d
        y=at[1]+math.sin(a)*d*.72+3*u*u
        with c.part(f'rupture_pixel_{i}',key=('rupture_pixel',i%3),at=(x,y),degrees=90*u*(1 if i%2 else -1)):
            if c.cached:continue
            r=1.5+.5*(i%3)
            c.poly([(-r,-r),(r,-r),(r,r),(-r,r)],(PINK,HOT,SHELL)[i%3],INK,.6)
            c.poly([(-r,-r),(0,-r),(0,0),(-r,0)],WHITE if i%3==1 else RIDGE,None)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    if p.gone:return c.finish()
    f=body_transform(p,yaw);ang=pitch(p,yaw)
    far=-1 if math.cos(math.radians(yaw))>=0 else 1;near=-far
    stage=min(3,int(p.charge*3.999))
    pressure=round(p.unstable*3)/3
    legs(c,p,yaw,far,True);antenna(c,p,yaw,far,True)
    bodies=[('abdomen',-12.,23.,16.,15.5),('thorax',12.,12.,12.,10.5),('head',24.,10.,8.5,8.4)]
    for name,x,rx,rz,ry in sorted(bodies,key=lambda b:depth((b[1],0.,0.),yaw)):
        k=pressure if name=='abdomen' else 0
        with c.part(name,key=(name,yaw,stage,k),at=f(x,0,0),degrees=ang):
            if not c.cached:shell(c,yaw,rx,rz,ry,name,stage,k)
    draw_vent(c,p,yaw)
    legs(c,p,yaw,near,False);antenna(c,p,yaw,near,False)
    if p.dead:
        # Part-local fragments, no composite postprocess. The core persists
        # until the engine emits the death blast. No extra damaging event.
        dissolve_parts(c,p.dead,lambda name:0. if name.startswith(('vent','antenna','leg')) else .14,
                       start=.38,end=.98,fall=4.,tile_px=3)
        rupture_core(c,p,yaw)
    else:
        pressure_fx(c,p,yaw)
    return c.finish()


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Logic Bomb','Multileg','Standard','Medium','Walk',
    ['bug','beetle','glitch','volatile'],'Three status lights warn of detonation. A killed Logic Bomb also bursts after a short fuse.')
ACTOR_METADATA['tags']=['enemy','automaton','bug','beetle','volatile']
ACTOR_METADATA['actions']={'default_preset':'logic_bomb_detonate'}
for semantic,row in [('locomotion.run','run'),('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side')]:
    ACTOR_METADATA['animation_bindings'][semantic]={'animation':row,'events':[]}
# Detonate is a gameplay event in the move preset, not an art hitbox.
# The death finale owns the explosion, including its damage and sound.
TRACK_PARENTS={'abdomen':'thorax','head':'thorax','vent_0':'abdomen','vent_1':'vent_0','vent_2':'vent_1'}
for i in range(5):TRACK_PARENTS[f'pressure_{i}']='abdomen'
for side in (-1,1):
    for i in range(3):
        name=f'leg_{i}_{side:+d}';TRACK_PARENTS[name+'_upper']='thorax';TRACK_PARENTS[name+'_lower']=name+'_upper'
    name=f'antenna_{side:+d}_';TRACK_PARENTS[name+'0']='head';TRACK_PARENTS[name+'1']=name+'0'


def render(out_dir: str|Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
