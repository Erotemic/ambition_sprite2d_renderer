"""Great Nettle Cap: a thorn-crowned woodland grotesque with layered serrated foliage, long catkins and a heavy seed-pod mantle.

Final-stage independent procedural character. Earlier forms are not modified.
"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image

from ...authoring import rigdoc
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ._grotesque_great_scene import GrowthScene as PartScene, SCALE, great_density, held, turn
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'nettle_cap_stage3'
LOGICAL_SIZE = (450, 342)
LOGICAL_CX, LOGICAL_GROUND = 225.0, 324.0
FRAME_SIZE = tuple(v*5//3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX*SCALE, LOGICAL_GROUND*SCALE
BODY_BOX = tuple(round(v*SCALE) for v in (142, 166, 308, 326))
SIDE_YAW = 52.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90),('walk',16,130),('talk',20,75),
             ('front_idle',16,90),('front_talk',20,75),('profile_idle',16,90),
             ('back_idle',16,90),('turnaround',9,65),('bristle',20,70),
             ('notice',12,65),('hit',10,55),('transform',20,70),
             ('death',16,65),('death_idle',1,200)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                    for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS=FACING.rows()
MIRROR_OF=FACING.mirror_of
LOOPS={'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}
# Deforming leaves, whiskers and facial rasters are authored at each sample.
# Keep the clips discrete until their interpolated appearance is reviewed.
TWEENS=[]
GAIT=Gait(stride=35.,stance=.73,lift=8.,swing='smoothstep')
INK='#40372a'; FUR='#a48356'; FUR_DARK='#72563e'; FUR_LIGHT='#c4a579'
SKIN='#c3ae88'; SKIN_DARK='#94795b'; SKIN_LIGHT='#e3d0aa'; NAIL='#544436'
LEAF='#687d3e'; LEAF_DARK='#334632'; LEAF_MID='#4c6639'; LEAF_LIGHT='#9caf5b'
RIM='#d0c58a'; VEIN='#a9ab67'; STEM='#746e43'; STEM_LIGHT='#c1b27a'
SEED='#bca056'; SEED_DARK='#87713b'; SEED_LIGHT='#e5ce81'; POD='#a47e4f'
FACE='#c3a67b'; FACE_LIGHT='#e1c7a0'; FACE_DARK='#96714f'; EYE='#211c1b'
MOUTH='#432b23'; TONGUE='#a66e5a'; TOOTH='#e8cda4'

ACTOR_METADATA={
 'actor':{'character_id':TARGET_NAME,'display_name':'Nettle Cap (Stage III)'},
 'body':{'body_plan':'Biped','body_kind':'Large','mass_class':'Heavy',
         'traits':['grotesque','magical','stage_3','nettle_hood'],'locomotion_hint':'Walk'},
 'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                 'interactions':{'talk':True,'open_doors':['public']}},
 'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
 'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
           'face_guide':{'center':{'x':CX,'y':GROUND-122.*SCALE},'size':{'w':168.*SCALE,'h':170.*SCALE},
                         'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
 'tags':['magical','grotesque'],
 'authoring_description':'Great Nettle Cap: a thorn-crowned woodland grotesque with layered serrated foliage, long catkins and a heavy seed-pod mantle.',
 'animation_bindings':{k:{'animation':r,'events':[]} for k,r in {
     'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
     'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}

@dataclass(frozen=True)
class Pose:
    cycle:float=0.
    stride:float=0.
    bob:float=0.
    gape:float=.30
    blink:float=0.
    alert:float=0.
    dead:float=0.

SPEECH=[(0,.30),(.08,.70),(.18,.23),(.29,.92),(.40,.36),(.48,.09),
        (.59,.76),(.70,.96),(.82,.30),(.91,.60),(1,.30)]

def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'bristle',20,10)
    t=frame_phase(i,n,row in LOOPS);a=math.tau*t
    blink={11:.55,12:1.,13:.55}.get(i,0.)
    if row in ('idle','front_idle','profile_idle','back_idle'):
        return Pose(t,bob=.45*math.sin(a),gape=.28+.04*math.sin(a),blink=blink)
    if row=='walk':return Pose(t,1.,-1.0*(1.-math.cos(2*a)),.32+.05*math.sin(a))
    if row in ('talk','front_talk'):
        m=smooth_track(t,SPEECH)
        return Pose(t,bob=-.8*m,gape=m,blink=blink,alert=.12*m)
    if row=='turnaround':return Pose()
    if row=='bristle':
        k=smooth_track(t,[(0,0),(.18,.4),(.34,1),(.66,1),(.88,.3),(1,0)])
        return Pose(t,bob=-4*k,gape=.3+.60*k,alert=k)
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(t,bob=-3*k,gape=.3+.45*k,alert=.6*k)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(t,bob=3*k,gape=.3+.5*k,blink=k,alert=-.45*k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(k if row=='death_idle' else t,gape=.3*(1-k),blink=k,alert=-.6*k,dead=k)
    raise ValueError(row)


def shape(c,pts,fill,edge=INK,w=1.2):c.spline_polygon(pts,fill,edge,w,steps=5)
def line(c,pts,fill,w=1.):c.spline_line(pts,fill,w,steps=5)
def mix(a,b,t):return a+(b-a)*t

def camera(yaw,p):
    P,depth=yaw_camera(yaw,LOGICAL_CX,depth_to_y=.08)
    def Q(q):
        x,y,z=q
        return P((x,LOGICAL_GROUND+y*(1-.45*p.dead)+p.bob,z))
    return Q,depth

def local(Q,at):
    def L(q):
        x,y=Q(q);return x-at[0],y-at[1]
    return L

def radial(a,r,y,u=0.,z=0.):return (r*math.sin(a)+u*math.cos(a),y,z+r*math.cos(a)-u*math.sin(a))

# The hood and its stem share one attachment above the skull.
HOOD_ROOT=(0.,-157.,8.)

# Pointed overlapping leaves, not flower petals. The jagged margins are
# actual silhouette geometry. The front pair forms an open face arch.
ANGLES=tuple(math.tau*(j+.5)/13 for j in range(13))
LENGTHS=(89.,99.,115.,132.,139.,147.,145.,147.,139.,132.,115.,99.,89.)
WIDTHS=(27.,32.,34.,37.,41.,42.,44.,42.,41.,37.,34.,32.,27.)

def step(v,size=.5):
    """``v`` on steps of ``size``: art that moves by less keeps one raster."""
    return round(v/size)*size

def leaf_bend(j,p):
    """The bend of a leaf and its raise."""
    a=ANGLES[j];phase=math.tau*p.cycle
    flex=(.6*math.sin(phase-.6-.4*math.sin(a))+
          p.stride*(2.2*math.sin(phase-1.1-.35*math.cos(a))+.9*math.sin(2*phase-.6)))
    return flex,p.alert

def leaf_state(j,p):
    """The bend and raise that a leaf is drawn at; ``draw_leaf`` turns it by the rest."""
    flex,alert=leaf_bend(j,p)
    return held(flex,2.),held(alert,.25)

def leaf_point(j,u,v,p,cloak=False,state=leaf_state):
    a=ANGLES[j];front=max(0.,math.cos(a));back=max(0.,-math.cos(a))
    flex,alert=state(j,p)
    flare=alert*7
    if cloak:
        root=-91.;tip=-11.-16*front;length=LENGTHS[j]*.98;width=WIDTHS[j]*1.06;z=-15.
    else:
        root=HOOD_ROOT[1];tip=-115.-25*front+95*back-flare
        length=LENGTHS[j]*.96+10*max(0,alert);width=WIDTHS[j]*1.10;z=HOOD_ROOT[2]
    r=3.+length*math.sin(math.pi*v*.5)**.96
    # Broad basal shoulder, narrowing to an individual pointed leaf tip.
    w=width*max(0.,math.sin(math.pi*v)**.64)*(.88+.40*v)
    y=mix(root,tip,(1-math.cos(math.pi*v*.5))**.83 if cloak else v**1.30)
    y+=(-6.5*u*u+flex+2.4*math.sin(3*math.pi*u+1.2*j))*v**2
    if not cloak:y-=(25.+24.*back)*math.sin(math.pi*v)*(1.-.55*front)
    # The long mature cloak hangs close to the ground and sweeps rearward.
    # It never participates in the foot grounding calculation.
    if cloak:
        r*=1.-.20*v*v*front
        y-=6.*v**3*back
        y-=alert*16.*v*v
        r+=alert*8.*v*v
    return radial(a,r,y,u*w,z)

def leaf_outline():
    l=[(0.,0.)]
    for k in range(1,10):
        v=k/10
        l.extend([(-.79,v-.045),(-1.07,v),(-.77,v+.035)])
    l.append((0.,1.))
    for k in reversed(range(1,10)):
        v=k/10;l.extend([(.77,v+.035),(1.07,v),(.79,v-.045)])
    return l
OUTLINE=leaf_outline()

def draw_leaf(c,p,yaw,Q,j,cloak=False):
    name=('cloak_' if cloak else 'leaf_')+str(j)
    at=Q(leaf_point(j,0,0,p,cloak));L=local(Q,at)
    def P(u,v):return L(leaf_point(j,u,v,p,cloak))
    dot=math.cos(ANGLES[j]+math.radians(yaw))
    outer=dot>=-.25
    root,tip=(Q(leaf_point(j,0,v,p,cloak,leaf_bend)) for v in (0,.85));drawn=P(0,.85)
    degrees=turn(root,tip,(root[0]+drawn[0],root[1]+drawn[1]))
    with c.part(name,at=root,degrees=degrees,parent='body' if cloak else 'head',
                key=('leaf',cloak,j,yaw,leaf_state(j,p),round(p.dead,4))):
        if c.cached:return
        c.poly([P(u,v) for u,v in OUTLINE],LEAF if outer else LEAF_DARK,INK,1.15)
        # Each half of the leaf has its own material value and a pale edge.
        c.poly([P(0,0)]+[P(u*.91,v) for u,v in OUTLINE[1:28]]+[P(0,1),P(0,.67),P(0,.32)],LEAF_LIGHT if outer else LEAF_MID,None)
        # Continuous light field across the curved leaf. Stippling follows
        # the parametric leaf coordinates rather than the screen.
        image=c.local.image;box=image.getbbox()
        if box:
            pix=np.asarray(image.crop(box)).copy()
            x=(np.arange(box[0],box[2])+.5)/c.s-c.center[0]
            y=(np.arange(box[1],box[3])+.5)/c.s-c.center[1]
            tx,ty=P(0,1);ll=max(1.,math.hypot(tx,ty))
            v=np.clip((x[None,:]*tx+y[:,None]*ty)/(ll*ll),0,1)
            u=(x[None,:]*ty-y[:,None]*tx)/ll
            light=.91+.17*np.exp(-((v-.47)/.37)**2)-.10*np.clip(abs(u)/25,0,1)
            warm=np.maximum(0,v-.68)/.32
            rgb=pix[:,:,:3]*light[:,:,None]+warm[:,:,None]*np.array([12,7,-5])
            pix[:,:,:3]=np.clip(np.rint(rgb),0,255).astype(np.uint8)
            image.paste(Image.fromarray(pix),box[:2])
        line(c,[P(0,.03),P(0,.25),P(0,.55),P(0,.84),P(0,.99)],VEIN if outer else STEM,1.45)
        for k in range(2,9):
            v=k/10
            for s in (-1,1):
                line(c,[P(0,v-.14),P(s*.43,v-.045),P(s*.82,v)],VEIN if outer else LEAF_MID,.63)
        # Subtle stippling remains on the same leaf surface through turns.
        rng=random.Random(903+j+100*cloak)
        for k in range(19):
            u=rng.uniform(-.60,.60);v=rng.uniform(.19,.85);q=P(u,v)
            c.oval(q,rng.uniform(.40,1.15),.55,LEAF_MID if outer else '#778052',None)
        # Keep the finest stinging hairs sparse enough to survive downsampling.
        if not cloak:
            for k in range(2,9,1):
                for s in (-1,1):
                    v=k/10; q=P(s*1.08,v);inside=P(s*.65,v)
                    dx,dy=q[0]-inside[0],q[1]-inside[1];ll=max(.1,math.hypot(dx,dy))
                    if ll>.4:c.line([q,(q[0]+4.6*dx/ll,q[1]+4.6*dy/ll-1.)],STEM_LIGHT,.85)

# Shared stem geometry; catkins and pods hang from points on this exact curve.
def stem_sway(p):return step((1.1+2.8*p.stride)*math.sin(math.tau*p.cycle-.85)*(1-p.dead))

def stem_points(p,branch=0):
    sw=stem_sway(p)
    # Lift the curling nettle stalk out of the same crown as the leaves.
    return [(HOOD_ROOT[0]+x,HOOD_ROOT[1]+y,HOOD_ROOT[2]+z) for x,y,z in
            ([(0,0,0),(-8,-24,1),(-23+sw*.35,-51,-2),
             (-52+sw*.65,-69,-4),(-78+sw,-65,-5),(-102+sw,-45,-5)] if branch==0 else
             [(0,0,0),(13,-24,-5),(35-sw*.35,-50,-8),(59-sw*.65,-60,-12),(80-sw,-51,-13),(96-sw,-30,-13)])]

def draw_stem(c,p,yaw,Q,branch=0):
    world=stem_points(p,branch);at=Q(world[0]);L=local(Q,at)
    with c.part('stem' if branch==0 else 'stem_branch',at=at,parent='head',
                key=('stem',branch,yaw,stem_sway(p),round(p.dead,4))):
        if c.cached:return
        q=list(map(L,world));line(c,q,INK,7.2);line(c,q,STEM,5.3)
        line(c,[(x-.7,y-.6) for x,y in q],STEM_LIGHT,1.)
        for k in range(1,len(q)-1):
            x,y=q[k];sgn=-1 if branch==0 else 1
            # Thorn spurs grow from the thicker arched stems.
            shape(c,[(x-2.2,y+1),(x+sgn*5,y-6),(x+sgn*10,y-14),(x+sgn*9,y-4),(x+2.4,y+3)],STEM_LIGHT,INK,.85)
        for index in (2,3):
            x,y,z=world[index];sgn=-1 if branch==0 else 1
            twig=[L((x,y,z)),L((x+sgn*10,y-13,z-5)),L((x+sgn*20,y-26,z-10)),L((x+sgn*31,y-32,z-14))]
            line(c,twig,INK,4.2);line(c,twig,STEM,3.0);line(c,[(a-.5,b-.6) for a,b in twig],STEM_LIGHT,.8)
            a,b=twig[-2];d,e=twig[-1]
            shape(c,[(a,b),(a+sgn*2,b-8),(d+sgn*1,e-9),(d,e),(a+sgn*4,b+1)],STEM_LIGHT,INK,.8)

CATKIN_ANCHORS=((0,2),(0,3),(0,4),(0,5),(1,2),(1,3),(1,4),(1,5))
CATKIN_LENGTHS=(30.,48.,68.,54.,32.,50.,63.,52.)
def draw_catkin(c,p,yaw,Q,j):
    branch,index=CATKIN_ANCHORS[j];root=stem_points(p,branch)[index];at=Q(root);L=local(Q,at)
    phase=math.tau*p.cycle
    # Bend from gravity; no free-floating endpoints or per-frame randomness.
    moving=(.8+3.8*p.stride+2.3*max(0.,p.alert))*math.sin(phase-.95-j*.27);swing=held(moving,2.)
    away=step(1.8*math.sin(phase-j*.4),.9)
    length=CATKIN_LENGTHS[j]
    def W(t):return (root[0]+swing*t*t-1.5*t,root[1]+length*t,root[2]+away*t*t)
    pts=[L(W(i/12)) for i in range(13)]
    drawn=W(1.)
    degrees=turn(at,Q((drawn[0]+moving-swing,*drawn[1:])),Q(drawn))
    with c.part(f'catkin_{j}',at=at,degrees=degrees,parent='stem' if branch==0 else 'stem_branch',
                key=('catkin',j,yaw,swing,away,round(p.dead,4))):
        if c.cached:return
        line(c,pts,STEM,1.25)
        for k in range(1,12):
            x,y=pts[k];s=-1 if k%2 else 1;r=3.0-.12*k
            c.oval((x+s*r*.53,y),r,2.2,SEED,SEED_DARK,.55,angle=s*25)
            c.oval((x+s*r*.53-.4,y-.6),.7,.65,SEED_LIGHT,None)
        x,y=pts[-1];c.oval((x,y),1.7,2.2,SEED,SEED_DARK,.6)

def draw_seedpod(c,p,yaw,Q,j):
    branch=0 if j<2 else 1;root=stem_points(p,branch)[(3,4,4)[j]];phase=math.tau*p.cycle
    sw=(1.1+3*p.stride+2*max(0,p.alert))*math.sin(phase-1.3-j*.4)
    at=Q(root);end=Q((root[0]+7+sw,root[1]+(16 if j==0 else 20),root[2]+5))
    dx,dy=end[0]-at[0],end[1]-at[1];angle=math.degrees(math.atan2(-dx,dy))
    with c.part(f'pod_stalk_{j}',at=at,parent='stem' if branch==0 else 'stem_branch'):
        line(c,[(0,0),(dx*.8,dy*.35),(dx,dy)],STEM,1.3)
    with c.part(f'pod_{j}',at=end,degrees=angle,parent=f'pod_stalk_{j}',key=('pod',j)):
        shape(c,[(-1,-1),(-5,2),(-6,7),(-3.5,12),(0,10.8),(3.5,12),(6,7),(5,2),(1,-1)],POD,INK,1.)
        for x in (-3,0,3):line(c,[(x*.35,0),(x,5),(x*.7,10)],SEED_DARK,.8)
        line(c,[(-3,2),(-4,5),(-3,8)],SEED_LIGHT,.9)
        c.oval((0,10.4),3.4,1.6,FUR_DARK,None)


def limb(c,name,a,b,d,radii,far):
    pts=[(0.,0.),(b[0]-a[0],b[1]-a[1]),(d[0]-a[0],d[1]-a[1])]
    fill=SKIN_DARK if far else SKIN;light=SKIN if far else SKIN_LIGHT
    with c.part(name,at=a,parent='body'):
        left=[];right=[]
        for i,(x,y) in enumerate(pts):
            v=pts[max(0,i-1)];w=pts[min(2,i+1)];dx,dy=w[0]-v[0],w[1]-v[1]
            ll=max(.1,math.hypot(dx,dy));nx,ny=-dy/ll,dx/ll;r=radii[i]
            left.append((x+nx*r,y+ny*r));right.append((x-nx*r,y-ny*r))
        dx,dy=pts[1];ll=max(.1,math.hypot(dx,dy));tx,ty=dx/ll,dy/ll;nx,ny=-ty,tx;r=radii[0]
        cap=[(-tx*r*.62-nx*r*.68,-ty*r*.62-ny*r*.68),(-tx*r*.88,-ty*r*.88),(-tx*r*.62+nx*r*.68,-ty*r*.62+ny*r*.68)]
        shape(c,left+[pts[-1]]+right[::-1]+cap,fill,INK,1.25)
        line(c,[(mix(x,rr[0],.5),mix(y,rr[1],.5)) for (x,y),rr in zip(pts,right)],light,2.6)
        for i in range(2):
            x,y=pts[i];xx,yy=pts[i+1]
            for t in (.27,.53,.77):
                px,py=mix(x,xx,t),mix(y,yy,t);line(c,[(px-.8,py-.6),(px+.2,py),(px+.9,py+1.2)],FUR_DARK,.55)


def draw_leg(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    step,lift=GAIT.foot_offset(p.cycle,0 if side<0 else .5)
    hip=(side*39.,-42.,-10.)
    goal=(side*(45.+5*p.dead),-5.-lift*p.stride,14.+step*p.stride)
    # Keep the planted foot on the fixed authored floor despite torso bob.
    goal=(goal[0],(goal[1]-p.bob-.08*(goal[2]*math.cos(math.radians(yaw))-goal[0]*math.sin(math.radians(yaw))))/(1-.45*p.dead),goal[2])
    knee,ankle=two_bone_ik_spatial(hip,goal,37.,34.,(side*1.25,0.,1.7),fold_margin=.4,extension_margin=.4)
    a,b,d=map(Q,(hip,knee,ankle));limb(c,name,a,b,d,(20.5,15.5,8.5),far)
    P,_=yaw_camera(yaw,0.,depth_to_y=0.)
    with c.part(name+'_foot',at=d,parent=name,key=('foot',yaw,far)):
        if c.cached:return
        fill=SKIN_DARK if far else SKIN
        c.oval(P((0,0,6)),17.5,7.2,fill,INK,1.)
        for x in (-9.3,0,9.3):
            q=P((x,1.,10.-abs(x)*.3));r=P((x,2.1,23.-abs(x)*.25));dx,dy=r[0]-q[0],r[1]-q[1]
            c.oval(q,2.5,2.3,fill,INK,.7)
            shape(c,[(q[0]-1.5,q[1]),(q[0]+1.5,q[1]),(r[0]+.8,r[1]),(r[0],r[1]+1),(r[0]-.8,r[1])],NAIL,INK,.65)


def draw_arm(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_arm';sw=math.sin(math.tau*p.cycle+(0 if side<0 else math.pi))*p.stride
    sh=(side*45.,-74.,8.)
    gesture=max(0.,p.alert)
    goal=(side*(53+24*gesture),-20.-24*gesture,46.+11*sw+8*gesture)
    if p.dead:goal=(side*35.,-22.,13.)
    elbow,hand=two_bone_ik_spatial(sh,goal,40.,34.,(side*.8,.8,-.9),fold_margin=.4,extension_margin=.4)
    a,b,d=map(Q,(sh,elbow,hand));limb(c,name,a,b,d,(19.5,15.8,9.5),far)
    # Thorny bracers are living leaves following the forearm joint.
    angle=math.degrees(math.atan2(d[1]-b[1],d[0]-b[0]))-90
    with c.part(name+'_leaf_guard',at=b,degrees=angle,parent=name,key=('leaf_guard',far,side)):
        if not c.cached:
            shape(c,[(-8,-4),(-16,-11),(-20,-5),(-14,1),(-20,8),(-12,11),(-16,20),(-7,22),(0,27),(9,17),(13,5),(8,-4),(3,-8)],LEAF_DARK if far else LEAF,INK,1.0)
            line(c,[(1,-6),(0,5),(-2,16),(0,25)],VEIN,1.3)
            for k in range(3):line(c,[(0,k*7),(-8,k*7-2),(-13,k*7-5)],LEAF_LIGHT,.7)
    ang=math.degrees(math.atan2(d[1]-b[1],d[0]-b[0]))-90
    with c.part(name+'_hand',at=d,degrees=ang,parent=name,key=('hand',far)):
        if c.cached:return
        fill=SKIN_DARK if far else SKIN
        c.oval((0,0),10.5,10.8,fill,INK,1.)
        for x,L in ((-8.2,13.6),(0,16.5),(8.2,13.8)):
            line(c,[(x*.7,1),(x,4),(x+.25,L)],INK,3.5)
            line(c,[(x*.7,1),(x,4),(x+.25,L)],fill,2.35)
            shape(c,[(x-.9,L-1),(x+1.,L-1),(x+1.1,L+2),(x-.1,L+5.8),(x-.4,L+1.5)],NAIL,INK,.55)


def draw_body(c,p,yaw,Q):
    at=Q((0,-48,-5));scale=1-.45*p.dead
    with c.part('body',at=at,key=('body',yaw,round(p.dead,4))):
        if c.cached:return
        def S(q,col,edge=None,w=1):shape(c,[(x*1.75,y*scale) for x,y in q],col,edge,w)
        S([(-31,-3),(-28,-22),(-16,-35),(3,-36),(23,-29),(32,-13),(34,4),(25,24),(3,32),(-19,26),(-30,13)],FUR_DARK,INK,1.4)
        S([(-27,-4),(-24,-20),(-12,-32),(5,-30),(23,-21),(28,-7),(22,13),(3,26),(-19,18)],LEAF_MID)
        S([(-20,-22),(-9,-28),(9,-25),(15,-13),(9,4),(-6,17),(-17,6)],LEAF)
        rng=random.Random(491)
        for k in range(34):
            x=rng.uniform(-25,25);y=rng.uniform(-24,22)
            if (x/29)**2+(y/32)**2>.78:continue
            c.oval((x,y*scale),.9,.55,LEAF_LIGHT if k%3==0 else LEAF_DARK,None)


def draw_pouch(c,p,yaw,Q,depth):
    # A single physical pouch on the creature's left rear flank.
    root=(-43.,-50.,-22.);at=Q(root);L=local(Q,at)
    with c.part('pouch',at=at,parent='body',key=('pouch',yaw,round(p.dead,4))):
        if not c.cached:
            P,_=yaw_camera(yaw,0.,depth_to_y=.08)
            facing=abs(math.cos(math.radians(yaw+55)))
            w=8+8*facing
            c.oval((0,0),w+2,17,FUR_DARK,INK,1.2,angle=-12)
            c.oval((-1,-2),w,14,POD,INK,1.0,angle=-12)
            c.oval((-2,-4),w*.79,11,'#bd9864',None,angle=-12)
            for u,v,r in [(-.45,-.48,3.6),(.35,-.55,3.1),(-.12,-.04,4.),(.56,.07,2.9),(-.55,.36,3.),(.14,.57,3.4)]:
                x,y=u*w,v*13;c.oval((x,y),r*facing+1,r,'#65472e',INK,.6)
                c.oval((x-.35,y+.9),r*.65*facing+.6,r*.45,'#8a6541',None)
    start=Q((-16,-80,-5));end=at
    with c.part('pouch_strap',at=start,parent='body'):
        dx,dy=end[0]-start[0],end[1]-start[1]
        line(c,[(0,0),(dx*.32,dy*.48),(dx,dy)],INK,4.)
        line(c,[(0,0),(dx*.32,dy*.48),(dx,dy)],STEM_LIGHT,2.4)


def draw_head(c,p,yaw,Q):
    at=Q((0,-96,21));co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));s=1 if si>=0 else -1
    f=max(0.,co);side=abs(si);g=round(p.gape*16)/16;blink=round(p.blink*8)/8;scale=1-.45*p.dead
    with c.part('head',at=at,parent='body',key=('head',yaw,g,blink,round(p.alert,3),round(p.dead,4))):
        if c.cached:return
        def P(x,y):return s*x,y*scale
        def O(x,y,rx,ry,col,edge=None,w=1.,angle=0):c.oval(P(x,y),rx,ry*scale,col,edge,w,angle*s)
        def S(q,col,edge=None,w=1.):shape(c,[P(*v) for v in q],col,edge,w)
        w=math.hypot(33*abs(co),30*side)
        S([(-w,-5),(-w*.84,-20),(-w*.37,-30),(w*.24,-29),(w*.83,-17),(w,0),(w*.83,16),(w*.37,28),(-w*.25,30),(-w*.80,19)],FACE_DARK,INK,1.3)
        if co<-.25:
            O(0,-2,w-2,26,FUR,None);return
        S([(-w*.88,-7),(-w*.68,-22),(-w*.18,-27),(w*.43,-24),(w*.88,-10),(w*.93,5),(w*.70,18),(w*.28,25),(-w*.30,25),(-w*.73,14)],FACE)
        S([(-w*.77,-12),(-w*.44,-23),(w*.10,-24),(w*.53,-15),(w*.29,-5),(-w*.12,3),(-w*.63,-1)],FACE_LIGHT)
        mx=13.2*side;my=13.;mw=(12.4+4.6*g)*(1-.20*side);mh=7.4+8.5*g
        # A scalloped seed-like mouth opening with a connected pale lip.
        pts=[]
        for k in range(24):
            a=math.tau*k/24;r=1+.12*math.cos(5*a+.5)+.06*math.sin(3*a)
            pts.append((mx+mw*r*math.cos(a),my+mh*r*math.sin(a)))
        S([(mx+(x-mx)*1.20,my+(y-my)*1.16) for x,y in pts],FACE_LIGHT,FACE_DARK,1.)
        S(pts,MOUTH,INK,.9)
        if g>.24:
            O(mx,my+mh*.55,mw*.60,mh*.32,TONGUE,None)
            for u in (-.50,.16,.63):
                x=mx+mw*u;y=my-mh*.83+abs(u)*2
                S([(x-1.6,y),(x+1.4,y),(x+.5,y+3.9)],TOOTH,None)
        # Both eyes are mounted on the same curved face. Project the eye
        # centers and foreshorten the horizontal aperture using the surface
        # normal. An occluded far eye disappears behind the head, rather
        # than shrinking into a second tiny circular pupil.
        eyes=[]
        yaw_abs=math.radians(abs(yaw))
        for angle in (.76,-.76):
            visible=math.cos(yaw_abs+angle)
            if visible<=.075:continue
            x=23.3*math.sin(yaw_abs+angle)
            y=-9.3+.8*(1-visible)
            r=9.7;rx=r*visible**.55
            eyes.append((x,y,r))
            O(x,y,rx+1.6,r+1.8,FACE_DARK,INK,.6)
            O(x,y,rx+.7,r+.9,FACE_LIGHT,None)
            hh=r*(1-.88*blink)
            O(x,y,rx,hh,EYE,INK,.65)
            if blink<.85:
                O(x-rx*.23,y-hh*.30,rx*.34,hh*.30,'#f9edcf',None)
                O(x+rx*.29,y+hh*.41,rx*.14,hh*.12,'#947763',None)
            line(c,[P(x-rx-1,y-r*.64),P(x,y-r*.99+p.alert*1.8),P(x+rx+1,y-r*.70+p.alert*3.0)],FACE_DARK,2.1)
        O(mx-3,1.2,1.3,1.,FACE_DARK,None);O(mx+2.5,1.3,1.2,.9,FACE_DARK,None)
        rng=random.Random(897)
        for k in range(26):
            x=rng.uniform(-w*.78,w*.76);y=rng.uniform(-22,20)
            if (x/w)**2+(y/29)**2>.70 or any((x-ex)**2+(y-ey)**2<(r+3)**2 for ex,ey,r in eyes) or ((x-mx)/(mw+4))**2+((y-my)/(mh+4))**2<1:continue
            O(x,y,rng.uniform(.40,.85),.6,FACE_DARK if k%3 else FACE_LIGHT,None)


def draw_whisker(c,p,yaw,Q,side,j):
    # Roots emerge from the cheek just outside the lip, not from the
    # center of the mouth. As the head turns, the far cheek is occluded.
    visibility=math.cos(math.radians(yaw)+side*1.25)
    if visibility<=.08:return
    root=(side*(23.+j*.4),-87.8+j*3.6,25.-j*1.3)
    at=Q(root);L=local(Q,at)
    a=math.tau*p.cycle;length=43.+j*8
    droop=step(7+j*12+1.1*math.sin(a-.7-j*.35)+p.stride*1.5*math.sin(a-1.)-p.alert*4)
    def W(t,u):
        return (root[0]+side*length*t,root[1]+droop*t*t+u*3.1*math.sin(math.pi*t),root[2]-(14.+4*j)*t)
    with c.part(f'whisker_{side}_{j}',at=at,parent='head',key=('whisker',side,j,yaw,droop,round(p.dead,4))):
        if c.cached:return
        l=[L(W(t,u)) for t,u in [(0,0),(.18,-.55),(.38,-1),(.62,-.72),(1,0),(.65,.65),(.38,1),(.18,.55)]]
        shape(c,l,LEAF_LIGHT,LEAF_DARK,.65)
        line(c,[L(W(t,0)) for t in (0,.32,.65,1)],RIM,.65)


def draw_hood_core(c,p,yaw,Q):
    at=Q((0,HOOD_ROOT[1]+3.,HOOD_ROOT[2]));scale=1-.45*p.dead
    co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
    front=max(0.,co);rear=max(0.,-co)
    # Dome is broad enough to connect leaf roots, but the front lip is
    # arched upward and behind the forehead. Asymmetric leaves overhang it.
    w=43.;h=34.+23*rear;shift=-1.5*si
    with c.part('hood_core',at=at,parent='head',key=('hood_core',yaw,round(p.dead,4))):
        if c.cached:return
        def P(x,y):return (x+shift,y*scale)
        shape(c,[P(*q) for q in [(-w,h),(-w*.91,h*.38),(-w*.65,0),(-w*.24,-4),(0,-5),
               (w*.34,-4),(w*.73,2),(w*.93,h*.43),(w,h),(w*.60,h*.75),
               (w*.25,h*.30),(0,h*.16),(-w*.31,h*.33),(-w*.70,h*.80)]],LEAF_DARK,INK,1.2)
        line(c,[P(-w*.90,h*.40),P(-w*.62,1),P(-w*.25,-3),P(0,-4)],LEAF_MID,2.)


def draw_mantle(c,p,yaw,Q,depth):
    # Short leaf ruff covering the shoulders, rooted in the same cloak.
    for j in sorted(range(11),key=lambda j:depth(radial(math.tau*j/11,24,-78,z=5))):
        a=math.tau*j/11
        if depth(radial(a,24,-78,z=5))<0:continue
        root=radial(a,18,-85,z=5);at=Q(root);L=local(Q,at)
        moving=math.sin(math.tau*p.cycle-.75-j*.21)*1.5*p.stride-p.alert*4;sway=held(moving,1.)
        def P(r,y,u):return L(radial(a,r*1.38,y,u*1.12,z=5))
        degrees=turn(at,*(Q(radial(a,49*1.38,-39+s,z=5)) for s in (moving,sway)))
        with c.part(f'mantle_{j}',at=at,degrees=degrees,parent='body',key=('mantle',j,yaw,sway,round(p.dead,4))):
            if c.cached:continue
            pts=[P(18,-85,0),P(24,-82,-6),P(28,-80,-10),P(29,-75,-7),P(34,-73,-12),P(34,-67,-8),P(39,-64,-9),P(49,-39+sway,0),P(37,-66,8),P(34,-67,6),P(32,-75,11),P(28,-76,6),P(25,-82,8)]
            c.poly(pts,LEAF,INK,.95)
            line(c,[P(19,-84,0),P(30,-75,0),P(49,-39+sway,0)],VEIN,1.)


def _draw_pose(p,yaw,*,composite=False):
    Q,depth=camera(yaw,p);c=PartScene(sys.modules[__name__],subpixel=True)
    far,near=sorted((-1,1),key=lambda s:depth((s*24,0,0)))
    order=sorted(range(len(ANGLES)),key=lambda j:depth(leaf_point(j,0,.70,p)))
    rear=[j for j in order if depth(leaf_point(j,0,.70,p))<0];front=[j for j in order if j not in rear]
    # Independent cap, body skirt, and limbs, with stable depth groups.
    draw_leg(c,p,yaw,Q,far,abs(yaw)>15)
    for j in rear:draw_leaf(c,p,yaw,Q,j,True)
    if depth((-43,0,-22))<0:draw_pouch(c,p,yaw,Q,depth)
    draw_arm(c,p,yaw,Q,far,abs(yaw)>16)
    rear_view=math.cos(math.radians(yaw))<-.25
    if rear_view:draw_arm(c,p,yaw,Q,near,False)
    draw_body(c,p,yaw,Q)
    draw_leg(c,p,yaw,Q,near,False)
    for j in front:
        if math.cos(ANGLES[j])<.65:draw_leaf(c,p,yaw,Q,j,True)
    if depth((-43,0,-22))>=0:draw_pouch(c,p,yaw,Q,depth)
    if not rear_view:draw_mantle(c,p,yaw,Q,depth);draw_arm(c,p,yaw,Q,near,False)
    # Rear cap leaves form the visible hood behind the head.
    for j in rear:draw_leaf(c,p,yaw,Q,j)
    draw_head(c,p,yaw,Q)
    draw_hood_core(c,p,yaw,Q)
    if math.cos(math.radians(yaw))>-.25:
        for s in (far,near):
            for j in (0,1):draw_whisker(c,p,yaw,Q,s,j)
    for j in front:draw_leaf(c,p,yaw,Q,j)
    draw_stem(c,p,yaw,Q);draw_stem(c,p,yaw,Q,1)
    for j in range(len(CATKIN_ANCHORS)):draw_catkin(c,p,yaw,Q,j)
    for j in range(3):draw_seedpod(c,p,yaw,Q,j)
    if not composite:
        return c.finish(ground_lock=False)
    # Rear idle and wilt have tightly overlapping leaf silhouettes. Keep
    # their painted composition as one local raster rather than independently
    # reducing those overlapping rasters. Other views retain named parts.
    return c._render(ground_lock=False,raster_input=True)


@lru_cache(maxsize=40)
def _composite_raster(p,yaw):
    return _draw_pose(p,yaw,composite=True)


def view_frame(p,yaw,*,wilt=False):
    rear=abs(yaw)>135.
    if not wilt and not rear:
        return _draw_pose(p,yaw)
    out=Image.new('RGBA',FRAME_SIZE)
    rigdoc.composite_layer(out,_composite_raster(p,yaw),name='wilt_body' if wilt else 'rear_body')
    return out


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw,wilt=row in ('death','death_idle'))

TRACK_PARENTS={'head':'body','stem':'head','pouch':'body','pouch_strap':'body','hood_core':'head'}
for j in range(len(ANGLES)):TRACK_PARENTS.update({f'leaf_{j}':'head',f'cloak_{j}':'body'})
TRACK_PARENTS['stem_branch']='head'
for j in range(11):TRACK_PARENTS[f'mantle_{j}']='body'
for j,(branch,_) in enumerate(CATKIN_ANCHORS):TRACK_PARENTS[f'catkin_{j}']='stem' if branch==0 else 'stem_branch'
for j in range(3):TRACK_PARENTS.update({f'pod_stalk_{j}':'stem' if j<2 else 'stem_branch',f'pod_{j}':f'pod_stalk_{j}'})
for s in (-1,1):
    for j in (0,1):TRACK_PARENTS[f'whisker_{s}_{j}']='head'
for side in ('left','right'):
    for name,tip in (('arm','hand'),('leg','foot')):
        track=f'{side}_{name}';TRACK_PARENTS.update({track:'body',track+'_'+tip:track})
        if name=='arm':TRACK_PARENTS[track+'_leaf_guard']=track


@great_density()
def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:SCALE*GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
