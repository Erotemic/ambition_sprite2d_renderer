"""Neighbour Moore: a quiet resident of the Life field in CELLS.

The inspiration is the eight-cell Moore neighbourhood of Conway's Life.
The amber centre is Moore himself, the cyan neighbours form a blinker.
His head and torso are projected solid cuboids; the cell lamps, eyes and
antenna are attached in object space. The limbs are reusable articulated
parts. His ordinary AI remains stationary; the turnaround is visual only.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...chargen.geometry import View, hull, smoothstep
from ...core.measure import body_metrics_for_box
from . import _picture_palace_kit as M
from ...authoring.part_scene import PartScene

TARGET_NAME = 'automaton_neighbour_moore'
FRAME_SIZE = (96, 128)
GROUND = 123.
# The previous canonical idle's measured body contract, including its antenna.
BODY_BOX = (14, 12, 82, 125)
SIDE_YAW = 42.
TURN_YAWS = tuple(SIDE_YAW*(1-i/4) for i in range(9))
BASE_ROWS = [('idle',8,150),('talk',6,110),('hit',3,90),('death',8,160),
             ('turnaround',len(TURN_YAWS),40)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
TWEENS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','talk')]
INK='#161a2e'; DARK='#222740'; FACE='#404b70'; SIDE='#303650'; TOP='#7885a6'
BEVEL='#9aaac5'; STEEL='#697d99'; STEEL_DARK='#39445f'; VOID='#101a29'
CYAN='#87e8f3'; CYAN_DARK='#236c88'; CYAN_HI='#d6ffff'; OFF='#304b65'
AMBER='#ffbb59'; AMBER_DARK='#95602e'; AMBER_HI='#ffedb4'
BLINKER = ({(1,0),(1,2)}, {(0,1),(2,1)})

ACTOR_METADATA = M.machine_metadata(
    'npc_automaton_neighbour_moore','Neighbour Moore','Biped','Small',
    ['automaton','cellular','cubes'],
    'A civilian automaton inspired by the Moore neighbourhood of cellular automata and the period-two blinker of Conway\'s Life. '
    'Nine recessed chest cells rotate with a projected indigo chassis. The amber centre represents Moore; the cyan neighbours alternate. '
    'His visor, cube antenna and articulated piston limbs are invented character design.', walks=False)
ACTOR_METADATA['tags']=['townsfolk','automaton','peaceful','machine']
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
TRACK_PARENTS={'head':'torso','neck':'torso','visor':'head','eye_left':'head','eye_right':'head',
               'antenna':'head','antenna_cell':'antenna','display':'torso'}
for y in range(3):
    for x in range(3): TRACK_PARENTS[f'cell_{x}_{y}']='display'
for label in ('left','right'):
    TRACK_PARENTS[label+'_shoulder']='torso'
    for upper,joint,lower,end in [('upper_arm','elbow','forearm','hand'),('thigh','knee','shin','foot')]:
        TRACK_PARENTS.update({f'{label}_{upper}':'torso',f'{label}_{joint}':f'{label}_{upper}',
                              f'{label}_{lower}':f'{label}_{joint}',f'{label}_{end}':f'{label}_{lower}'})


@dataclass(frozen=True)
class Pose:
    bob: float=0.
    tilt: float=0.
    nod: float=0.
    gesture: float=0.
    sit: float=0.
    power: float=1.
    generation: int=0
    blink: bool=False
    antenna: float=0.


def pose(row,i,n):
    t=i/max(1,n if row in ('idle','talk') else n-1)
    a=math.tau*t
    if row=='idle':
        return Pose(bob=.75*math.sin(a),nod=1.5*math.sin(a),generation=(i//2)%2,blink=i==6,antenna=2*math.sin(a))
    if row=='talk':
        g=math.sin(math.pi*t)**2
        return Pose(bob=-.8*g,tilt=-2*g,nod=4*math.sin(a),gesture=g,generation=(i//2)%2,antenna=5*g)
    if row=='hit':
        g=math.sin(math.pi*t)
        return Pose(tilt=-9*g,nod=6*g,power=1-.8*g,blink=g>.5,antenna=-12*g)
    if row=='death':
        d=smoothstep(0.,.72,t)
        return Pose(bob=16*d,tilt=9*d,nod=12*d,gesture=-.5*d,sit=d,
                    power=1-smoothstep(.12,.88,t),generation=(i//2)%2,blink=d>.45,antenna=35*d)
    if row=='turnaround': return Pose()
    raise ValueError(row)


def rot(p,a):
    a=math.radians(a);x,y=p
    return x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)


def tint(a,b,t):
    a=bytes.fromhex(a[1:]);b=bytes.fromhex(b[1:]);t=max(0.,min(1.,t))
    return tuple(round(x+(y-x)*t) for x,y in zip(a,b))+(255,)


def face_rect(view,z,x0,y0,x1,y1):
    return [view.project((x,y,z)) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))]


def plate(c,pts,color,edge=INK,bevel=BEVEL):
    """A planar inset bevel, projected with its parent surface."""
    c.poly(pts,color,edge,.9)
    mid=(sum(p[0] for p in pts)/4,sum(p[1] for p in pts)/4)
    inner=[(mid[0]+.85*(x-mid[0]),mid[1]+.85*(y-mid[1])) for x,y in pts]
    c.line([inner[3],inner[0],inner[1]],bevel,.7)


def cuboid(c,view,w,h,d,*,front=FACE,side=SIDE,top=TOP,details=True):
    """One solid orthographic cuboid with consistent visible face planes."""
    x,y,z=w/2,h/2,d/2
    faces=[]
    for sign in (-1,1):
        if view.depth((sign,0.,0.))>1e-6:
            faces.append(([(sign*x,-y,-z),(sign*x,-y,z),(sign*x,y,z),(sign*x,y,-z)],side))
        if view.depth((0.,0.,sign))>1e-6:
            faces.append(([(-x,-y,sign*z),(x,-y,sign*z),(x,y,sign*z),(-x,y,sign*z)],front if sign>0 else side))
    faces.append(([(-x,-y,-z),(x,-y,-z),(x,-y,z),(-x,-y,z)],top))
    # A silhouette outline plus narrow inset edges reads cleanly at 1x.
    c.poly(hull(view.project((a*x,b*y,k*z)) for a in (-1,1) for b in (-1,1) for k in (-1,1)),DARK,INK,1.5)
    for corners,col in faces:
        pts=[view.project(p) for p in corners]
        c.poly(pts,col,INK,.8)
        if details:
            mid=(sum(p[0] for p in pts)/4,sum(p[1] for p in pts)/4)
            q=[(mid[0]+.88*(a-mid[0]),mid[1]+.88*(b-mid[1])) for a,b in pts]
            c.line([q[3],q[0],q[1]],BEVEL if col==top else STEEL,.65)
            c.line([q[1],q[2],q[3]],DARK,.75)


def shell_art(c,v):
    cuboid(c,v,38,37,26)
    # Service seams and recessed ventilation on the actual lateral face.
    for side in (-1,1):
        if v.depth((side,0,0))<=1e-6: continue
        def p(y,z): return v.project((side*19.04,y,z))
        c.poly([p(-10,-8),p(-10,8),p(10,8),p(10,-8)],STEEL_DARK,INK,.8)
        for y in (-5,-1,3,7):
            c.line([p(y,-5),p(y,5)],VOID,1.3)
            c.line([p(y-1,-5),p(y-1,5)],STEEL,.55)


def display_art(c,v):
    z=13.18
    plate(c,face_rect(v,z,-17,-16,17,16),STEEL_DARK,INK,STEEL)
    c.poly(face_rect(v,z+.05,-15.8,-14.8,15.8,14.8),VOID,INK,.7)


def cell_art(c,v,state,power):
    # The lamp is drawn about its own centre on the chest plane. The
    # complete grid shares the exact same view and body transform.
    def rect(a,b,d,e): return face_rect(v,0,a,b,d,e)
    col,low,hi=(AMBER,AMBER_DARK,AMBER_HI) if state=='amber' else (CYAN,CYAN_DARK,CYAN_HI)
    bright=power if state!='off' else 0.
    c.poly(rect(-4.65,-4.35,4.65,4.35),tint(OFF,low,bright),INK,.75)
    c.poly(rect(-3.85,-3.5,3.85,3.5),tint(OFF,col,bright),None)
    c.line([v.project((-3.3,2.9,0)),v.project((-3.3,-2.9,0)),v.project((3.3,-2.9,0))],tint(STEEL,hi,bright),.75)
    c.line([v.project((-3.1,3.,0)),v.project((3.1,3.,0))],tint(DARK,low,bright),.65)
    if state=='amber' and power>.05:
        c.poly(rect(-1.15,-1.15,1.15,1.15),tint(AMBER_DARK,AMBER_HI,power),None)


def head_art(c,v):
    cuboid(c,v,29,24,24)
    # A physical rear corner panel/ear, visible as the head turns.
    for side in (-1,1):
        if v.depth((side,0.,0.))<=1e-6: continue
        def p(y,z):return v.project((side*14.55,y,z))
        c.poly([p(-5,-7),p(-5,5),p(5,5),p(5,-7)],STEEL_DARK,INK,.8)
        c.poly([p(-3,-3),p(-3,3),p(3,3),p(3,-3)],STEEL,INK,.65)


def visor_art(c,v):
    plate(c,face_rect(v,12.15,-12,-6,12,5),STEEL_DARK,INK,STEEL)
    c.poly(face_rect(v,12.22,-10.8,-4.9,10.8,3.8),VOID,INK,.6)
    c.line([v.project((-9.7,-4.1,12.3)),v.project((9.7,-4.1,12.3))],CYAN_DARK,.6)
    # A quiet, friendly mouth seam below the visor.
    c.line([v.project(p) for p in [(-4,7.2,12.2),(0,8.4,12.2),(4,7.2,12.2)]],STEEL,.85)


def eye_art(c,v,power,blink):
    height=.6 if blink else 2.45
    c.poly(face_rect(v,0,-2.7,-height,2.7,height),tint(VOID,CYAN,power),None)
    if not blink:
        c.poly(face_rect(v,0,-2.05,-1.8,.6,-.75),tint(VOID,CYAN_HI,power),None)


def segment(c,name,a,b,width,key):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=max(2.,round(math.hypot(dx,dy)*2)/2)
    ang=math.degrees(math.atan2(dy,dx)); half=length/2
    with c.part(name,at=((a[0]+b[0])/2,(a[1]+b[1])/2),degrees=ang,key=('limb',key,length,width)):
        c.poly([(-half,-width*.55),(half,-width*.55),(half,width*.55),(-half,width*.55)],STEEL_DARK,INK,.85)
        c.poly([(-half+1,-width),(half-1,-width),(half,width*.65),(half-1,width),(-half+1,width),(-half,-width*.65)],FACE,INK,.9)
        c.line([(-half+1,-width*.62),(half-1,-width*.62)],BEVEL,.7)
        c.line([(-half+1,width*.62),(half-1,width*.62)],DARK,.8)


def joint(c,name,at,r):
    with c.part(name,at=at,key=('joint',r)):
        c.disk((0,0),r,STEEL_DARK,INK,.9)
        c.disk((0,0),r*.64,STEEL,INK,.55)
        c.line([(-r*.35,-r*.25),(r*.28,-r*.25)],BEVEL,.65)


def view_frame(p:Pose,yaw:float):
    v=View('moore',yaw,'Moore',pitch=9.)
    key=round(yaw,4); power=round(p.power,3)
    c=PartScene(sys.modules[__name__],subpixel=True)
    center=(48.,74.+p.bob)
    def body_xy(xy):
        x,y=rot(xy,p.tilt);return center[0]+x,center[1]+y
    def body(point):return body_xy(v.project(point))
    def part(name,at,draw,cache,angle=None):
        with c.part(name,at=at,degrees=p.tilt if angle is None else angle,key=cache):
            if not c.cached:draw(c)
    def chain(root,lateral,forward,drop,lengths,bend):
        # Shared 2-link IK in a fixed local plane, projected only afterward.
        reach=max(.001,math.hypot(lateral,forward))
        knee,tip=two_bone_ik_points((0.,0.),(reach,drop),*lengths,bend=bend,fold_margin=.5,extension_margin=.6)
        def point(q):return (root[0]+q[0]*lateral/reach,root[1]+q[1],root[2]+q[0]*forward/reach)
        return point(knee),point(tip)
    def limbs(sign):
        label='left' if sign>0 else 'right'
        hip=(sign*9.5,16.,-1.)
        # The bent legs support the body as the shutdown pose settles.
        knee,ankle=chain(hip,sign*2.,3.+8*p.sit,29.-p.bob,(16.,15.),-1.)
        a,b,d=map(body,(hip,knee,ankle))
        segment(c,label+'_thigh',a,b,5.,'thigh');joint(c,label+'_knee',b,3.7)
        segment(c,label+'_shin',b,d,4.2,'shin')
        foot=(ankle[0],ankle[1]+2.5,ankle[2]+3.)
        part(label+'_foot',body(foot),lambda q:cuboid(q,v,13,7,17,front=STEEL_DARK,side=DARK,top=STEEL),('shoe',key))
        shoulder=(sign*21.,-11.5,0.)
        gesture=p.gesture if sign<0 else 0.
        elbow,hand=chain(shoulder,sign*(4.8+13.*max(0.,gesture)),4.+2.*max(0.,gesture),26.-19.*gesture,(15.,14.),1.)
        a,b,d=map(body,(shoulder,elbow,hand))
        joint(c,label+'_shoulder',a,4.6)
        segment(c,label+'_upper_arm',a,b,3.6,'upper');joint(c,label+'_elbow',b,3.)
        segment(c,label+'_forearm',b,d,3.6,'forearm')
        part(label+'_hand',d,lambda q:cuboid(q,v,9,10,9,front=FACE,side=DARK,top=STEEL),('hand',key))
    # All limb identities are fixed to their own object-space sockets.
    signs=sorted((-1,1),key=lambda s:v.depth((s,0.,0.)))
    limbs(signs[0])
    part('torso',center,lambda q:shell_art(q,v),('shell',key))
    part('display',center,lambda q:display_art(q,v),('display',key))
    lit=BLINKER[p.generation%2]
    for y in range(3):
        for x in range(3):
            state='amber' if (x,y)==(1,1) else 'cyan' if (x,y) in lit else 'off'
            at=body(((x-1)*10.3,(y-1)*9.55,13.4))
            part(f'cell_{x}_{y}',at,lambda q:cell_art(q,v,state,power),('cell',key,state,power if state!='off' else 0.))
    part('neck',body((0,-20,0)),lambda q:cuboid(q,v,13,7,12,front=STEEL_DARK,side=DARK,top=STEEL),('neck',key))
    head_at=body((0,-34.,0)); head_angle=p.tilt+p.nod
    def hp(point):
        x,y=rot(v.project(point),head_angle);return head_at[0]+x,head_at[1]+y
    part('head',head_at,lambda q:head_art(q,v),('head',key),head_angle)
    part('visor',head_at,lambda q:visor_art(q,v),('visor',key),head_angle)
    for sign,label in [(-1,'right'),(1,'left')]:
        part('eye_'+label,hp((sign*5.3,-.5,12.5)),lambda q:eye_art(q,v,power,p.blink),('eye',key,power,p.blink),head_angle)
    root=hp((-6,-11,-2.)); tip=hp((-6,-24,-2.))
    dx,dy=rot((tip[0]-root[0],tip[1]-root[1]),p.antenna); tip=(root[0]+dx,root[1]+dy)
    segment(c,'antenna',root,tip,1.35,'antenna')
    part('antenna_cell',tip,lambda q:cuboid(q,v,6,6,6,front=tint(OFF,AMBER,power),side=tint(STEEL_DARK,AMBER_DARK,power),top=tint(STEEL,AMBER_HI,power)),('antenna_cell',key,power),head_angle+p.antenna)
    limbs(signs[1])
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    source=MIRROR_OF.get(row,row)
    if source=='turnaround': yaw=TURN_YAWS[n-1-i if row in MIRROR_OF else i]
    else: yaw=-SIDE_YAW if row in MIRROR_OF else SIDE_YAW
    return view_frame(pose(source,i,n),yaw)


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
                        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                        parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,
                               tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
