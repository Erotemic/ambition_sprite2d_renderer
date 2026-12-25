"""Great Belle Bloom: a many-tiered coral blossom, golden bell canopy, flowering vines and heavy leaf-clad body.

Final-stage independent procedural character. Earlier forms are not modified.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image

from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ._grotesque_great_scene import GrowthScene as PartScene, SCALE, great_density, held, turn
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'belle_bloom_stage3'
LOGICAL_SIZE = (420, 315)
LOGICAL_CX, LOGICAL_GROUND = 210.0, 297.0
FRAME_SIZE = tuple(v*5//3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX*SCALE, LOGICAL_GROUND*SCALE
# The flower and swinging pendants are ornamental; feet anchor the body.
BODY_BOX = tuple(round(v*SCALE) for v in (128, 166, 292, 298))
SIDE_YAW = 48.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90),('walk',16,130),('talk',20,75),
             ('front_idle',16,90),('front_talk',20,75),('profile_idle',16,90),
             ('back_idle',16,90),('turnaround',9,65),('chime',24,70),
             ('notice',12,65),('hit',10,55),('transform',20,70),
             ('death',16,65),('death_idle',4,150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                    for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}
TWEENS = []
GAIT = Gait(stride=32.,stance=.73,lift=7.,swing='cosine')

INK='#49312b'; FUR='#8f5d43'; FUR_DARK='#634131'; FUR_LIGHT='#b88660'; PALE='#d6a477'
FACE='#50332e'; FACE_SHADE='#382528'; FACE_LIGHT='#744b37'; LIP='#dda76d'; LIP_DARK='#a46c49'
PETAL='#e88175'; PETAL_LIGHT='#ffdbac'; PETAL_DARK='#9a4c50'; PETAL_PINK='#d46b80'
RIM='#ffe6b3'; UNDER='#986152'; UNDER_LIGHT='#cb947b'; FLECK='#b35e55'
LEAF='#9b9148'; LEAF_LIGHT='#c7b765'; LEAF_DARK='#665d31'
GOLD='#e9a933'; GOLD_LIGHT='#ffdc74'; GOLD_DARK='#a56a29'; GOLD_WHITE='#fff7d3'
MOUTH='#352226'; TONGUE='#bf7371'; TOOTH='#f3dbb0'

ACTOR_METADATA = {
    'actor':{'character_id':TARGET_NAME,'display_name':'Belle Bloom (Stage III)'},
    'body':{'body_plan':'Biped','body_kind':'Large','mass_class':'Heavy',
            'traits':['grotesque','magical','stage_3','flower_canopy','bells'],'locomotion_hint':'Walk'},
    'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                    'interactions':{'talk':True,'open_doors':['public']}},
    'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
        'face_guide':{'center':{'x':CX,'y':GROUND-106.*SCALE},'size':{'w':148.*SCALE,'h':154.*SCALE},
                      'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque'],
    'authoring_description':'Great Belle Bloom: a many-tiered coral blossom, golden bell canopy, flowering vines and heavy leaf-clad body.',
    'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}

@dataclass(frozen=True)
class Pose:
    cycle:float=0.
    stride:float=0.
    bob:float=0.
    gape:float=.18
    blink:float=0.
    alert:float=0.
    ring:float=0.
    dead:float=0.

SPEECH=[(0,.18),(.09,.70),(.19,.20),(.28,.86),(.39,.33),(.49,.05),
        (.59,.65),(.69,.95),(.8,.20),(.89,.61),(1,.18)]

def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'chime',24,10)
    t=frame_phase(i,n,row in LOOPS);a=math.tau*t
    blink={11:.6,12:1.,13:.6}.get(i,0.)
    if row in ('idle','front_idle','profile_idle','back_idle'):
        return Pose(t,bob=.5*math.sin(a),gape=.18+.035*math.sin(a),blink=blink)
    if row=='walk':
        return Pose(t,1.,-1.15*(1.-math.cos(2*a)),.22+.055*math.sin(a),ring=.45)
    if row in ('talk','front_talk'):
        m=smooth_track(t,SPEECH)
        envelope=sum(w*smooth_track((t-d)%1.,SPEECH) for d,w in ((.025,.30),(.065,.40),(.12,.30)))
        return Pose(t,bob=-.7*m,gape=m,blink=blink,alert=.14*envelope,ring=.08)
    if row=='turnaround':return Pose()
    if row=='chime':
        k=smooth_track(t,[(0,0),(.12,.55),(.27,1),(.64,1),(.83,.42),(1,0)])
        return Pose(t,bob=-3*k,gape=.18+.60*k,blink=.12*k,alert=k,ring=k)
    if row=='notice':
        k=math.sin(math.pi*t)
        return Pose(t,bob=-2*k,gape=.18+.4*k,alert=.75*k,ring=.4*k)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(t,bob=2*k,gape=.18+.6*k,blink=k,alert=-.5*k,ring=k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(t,gape=.18*(1-k),blink=k,alert=-k,dead=k)
    raise ValueError(row)


def shape(c,points,fill,edge=INK,w=1.25):
    c.spline_polygon(points,fill,edge,w,steps=5)


def mix(a,b,t):return a+(b-a)*t


def camera(yaw,p):
    P,depth=yaw_camera(yaw,LOGICAL_CX,depth_to_y=.10)
    def Q(q):
        x,y,z=q
        return P((x*(1+.10*p.dead),LOGICAL_GROUND+y*(1-.46*p.dead)+p.bob,z))
    return Q,depth


def local(Q,at):
    def L(q):
        x,y=Q(q);return x-at[0],y-at[1]
    return L


def radial(a,r,y,u=0.):
    return (r*math.sin(a)+u*math.cos(a),y,r*math.cos(a)-u*math.sin(a))


# Seven lobes, slightly irregular in length. They form a single flower,
# with cream scalloped margins and a plum-shaded inside surface.
OUTER_COUNT=12
MIDDLE_COUNT=10
ANGLES=(tuple(math.tau*(j+.5)/OUTER_COUNT for j in range(OUTER_COUNT))
        +tuple(math.tau*j/MIDDLE_COUNT for j in range(MIDDLE_COUNT))
        +tuple(math.tau*(j+.5)/6 for j in range(6)))
LENGTHS=(112.,119.,127.,121.,125.,116.,116.,125.,121.,127.,119.,112.,
         82.,85.,88.,83.,85.,87.,83.,87.,86.,84.,45.,49.,48.,53.,47.,50.)
WIDTHS=(34.,33.,36.,36.,35.,34.,34.,35.,36.,36.,33.,34.,
        29.,28.,30.,30.,31.,29.,28.,31.,29.,30.,23.,25.,23.,24.,25.,23.)

# Broad rounded petals rather than flat-ended trapezoids. The tip is a
# single fleshy contour; all pigmentation and bells use its surface.
OUTLINE=[(-.08,0),(-.42,.15),(-.73,.36),(-.94,.58),(-1.,.73),(-.91,.84),
         (-.69,.93),(-.39,.985),(0,1.),(.39,.982),(.70,.928),(.91,.84),
         (1.,.73),(.94,.58),(.72,.35),(.40,.15),(.08,0)]


def petal_point(j,u,v,flare,flex):
    a=ANGLES[j];front=max(0.,math.cos(a));rear=max(0.,-math.cos(a))
    layer=0 if j<OUTER_COUNT else 1 if j<OUTER_COUNT+MIDDLE_COUNT else 2
    root=(-146.,-153.,-163.)[layer]
    # A pendulous outer corolla, a lifted middle crown, and a compact
    # upright inner flower. All remain rooted to a single living stem.
    tip=((-88.-46.*front+9.*rear) if layer==0 else
         (-164.-20.*front+12.*rear) if layer==1 else -190.-8.*front)-7.*flare
    r=3.+(LENGTHS[j]+3.*front+6.*flare)*math.sin(math.pi*.5*v)**.90
    y=mix(root,tip,(1.-math.cos(math.pi*.5*v))**.88)
    y+=(-10.*u*u+5.8*math.sin(2.5*math.pi*u+.8*j))*v**2.4+flex*v**2.5
    if layer:y-=(24. if layer==1 else 12.)*v**5
    w=WIDTHS[j]*(.16+.84*v**.48)*(1.0 if layer==0 else 1.13)
    r-=10.*u*u*v
    return radial(a,r,y,u*w)

def petal_params(j,p):
    phase=math.tau*p.cycle;a=ANGLES[j]
    flare=p.alert
    # A shared delayed flex travelling around the cap, with small distal
    # bends rather than rigid flapping at the flower's centre.
    flex=(.35*math.sin(phase-.55-.24*math.cos(a))
          +p.stride*(1.65*math.sin(2*phase-.85-.35*math.cos(a))
                     +.85*math.sin(phase-.75-.25*math.sin(a)))
          +p.ring*1.3*math.sin(2*phase-1.05-.38*math.cos(a)))
    return flare,flex


def _rgb(hex_color):
    return np.array([int(hex_color[i:i+2],16) for i in (1,3,5)],dtype=float)


def draw_petal(c,p,yaw,Q,j):
    moving=petal_params(j,p);at=Q(petal_point(j,0,0,*moving));a=ANGLES[j]
    # Drawn at a held flare and flex, and turned by the rest.
    flare,flex=held(moving[0],.25),held(moving[1],2.)
    degrees=turn(at,Q(petal_point(j,0,.9,*moving)),Q(petal_point(j,0,.9,flare,flex)))
    # Keep the material and paint order stable throughout a gait cycle.
    dot=math.cos(a+math.radians(yaw));outer=dot>=-.16
    with c.part(f'petal_{j:02d}',at=at,degrees=degrees,parent='head',key=('petal',j,yaw,flare,flex,round(p.dead,3))):
        if c.cached:return
        L=local(Q,at)
        def P(u,v):return L(petal_point(j,u,v,flare,flex))
        outline=[P(*q) for q in OUTLINE]
        shape(c,outline,PETAL if outer else UNDER,None)
        # A continuous coral-to-cream gradient inside the exact petal
        # silhouette, with a subtle longitudinal ridge. No separate flat
        # hem sticker. The gradient is rasterized into this local part.
        im=c.local.image;box=im.getbbox()
        if box:
            pixels=np.asarray(im.crop(box)).copy()
            x=(np.arange(box[0],box[2])+.5)/c.s-c.center[0]
            y=(np.arange(box[1],box[3])+.5)/c.s-c.center[1]
            tx,ty=P(0,1.);length=max(1.,math.hypot(tx,ty))
            along=np.clip((x[None,:]*tx+y[:,None]*ty)/(length*length),0,1)
            cross=(x[None,:]*ty-y[:,None]*tx)/length
            t=np.clip((along-.08)/.92,0,1);t=t*t*(3-2*t)
            colors=(_rgb('#ac5048' if j>=OUTER_COUNT else '#c95d55'),_rgb('#d77f70' if j>=OUTER_COUNT else PETAL),_rgb(RIM)) if outer else (
                _rgb('#79463f'),_rgb(UNDER),_rgb('#d9a98b'))
            mid=np.clip(t/.60,0,1);end=np.clip((t-.60)/.40,0,1)
            rgb=colors[0]+mid[:,:,None]*(colors[1]-colors[0])+end[:,:,None]*(colors[2]-colors[1])
            width=max(5.,WIDTHS[j]*.8)
            shade=.93+.09*np.exp(-((cross/width+.27)*2.2)**2)-.065*np.clip(cross/width,-1,1)
            pixels[:,:,:3]=np.clip(np.rint(rgb*shade[:,:,None]),0,255).astype(np.uint8)
            im.paste(Image.fromarray(pixels),box[:2])
        # Raised central rib and finer secondary veins, tapering before
        # the rolled edge. The freckles are attached to petal coordinates.
        for side in (-1,1):
            c.spline_line([P(0,.10),P(side*.17,.28),P(side*.36,.50),P(side*.63,.71)],
                          '#bf7564' if outer else '#805146',.62,steps=5)
        c.spline_line([P(0,.055),P(-.035,.24),P(.015,.48),P(.05,.76)],
                      '#c27a66' if outer else '#734b41',.90,steps=5)
        if outer:
            c.spline_line([P(-.07,.13),P(-.11,.30),P(-.06,.51),P(-.02,.70)],'#f7b998',.70,steps=5)
            rng=random.Random(912+31*j)
            for _ in range(23):
                u=rng.uniform(-.70,.70);v=rng.uniform(.24,.86);r=rng.uniform(.48,1.45)
                q=P(u,v);rx=max(.35,r*(.48+.52*abs(dot)))
                c.oval(q,rx,r*.75,FLECK if v<.66 else '#d48971',None,angle=13*math.sin(a))
        # A fine lit fold follows the curved distal rim, not a horizontal
        # strip. Draw the outer outline once, after the material fill.
        c.spline_line([P(u,v-.045) for u,v in OUTLINE[5:12]],
                      '#ffe8b6' if outer else '#e3b293',1.2,steps=5)
        c.spline_line(outline+[outline[0]],INK,1.22,steps=5)


def bell_pivot(j,p):
    flare,flex=petal_params(j,p)
    # Attach to the underside close to the petal's distal edge.
    x,y,z=petal_point(j,.16*(1 if math.sin(ANGLES[j])>0 else -1),.91,flare,flex)
    return (x,y+2.,z)


def draw_bell(c,p,yaw,Q,j):
    a=ANGLES[j];root=bell_pivot(j,p);at=Q(root)
    phase=math.tau*p.cycle
    # Pendula use a shared gait impulse and slightly different delays and
    # lengths. Gravity acts down the whole time, not along petal normals.
    length=(34.,42.,38.,46.,36.,42.,36.,46.,38.,42.,35.,40.)[j]
    sw=(.035*math.sin(phase-.9+.28*math.cos(a))
        +p.stride*.18*math.sin(phase-1.10+.30*math.sin(a))
        +p.ring*.23*math.sin(2*phase-1.10+.35*math.cos(a)))*(1-p.dead)
    # Constant-length pendulum with tangential and radial deflections.
    # The bell is never translated independently of the filament end.
    tilt=round(sw*80)/80
    radial_tilt=(.14+.33*max(0.,math.cos(a))+.035*p.stride*math.sin(2*phase-.95)
                 +.33*p.ring*(.65+.35*math.sin(2*phase-.80+.26*math.cos(a))))*(1-p.dead)
    radial_tilt=round(radial_tilt*80)/80
    tangent=length*math.sin(tilt)*math.cos(radial_tilt)
    radius=length*math.sin(radial_tilt)
    tip=(root[0]+tangent*math.cos(a)+radius*math.sin(a),
         root[1]+length*math.cos(tilt)*math.cos(radial_tilt),
         root[2]-tangent*math.sin(a)+radius*math.cos(a))
    end=Q(tip);dx,dy=end[0]-at[0],end[1]-at[1]
    angle=math.degrees(math.atan2(dy,dx))-90.
    L=round(math.hypot(dx,dy)*4)/4
    with c.part(f'filament_{j:02d}',at=at,degrees=angle,parent=f'petal_{j:02d}',key=('filament',L)):
        if not c.cached:
            c.spline_line([(0,0),(-.6,L*.33),(.35,L*.67),(0,L)],INK,2.5,steps=5)
            c.spline_line([(0,0),(-.6,L*.33),(.35,L*.67),(0,L)],GOLD,1.25,steps=5)
    with c.part(f'bell_{j:02d}',at=end,degrees=angle*.80,parent=f'filament_{j:02d}',key=('bell',j%3)):
        if c.cached:return
        w=10.8+(1.8 if j%3==0 else 0.)
        c.oval((0,-1.3),2.2,3.3,GOLD_DARK,INK,.7)
        shape(c,[(-2.7,-.4),(-w*.78,2.3),(-w*.84,6.5),(-w,9.8),(-w*.74,11.5),
                 (0,11.9),(w*.74,11.5),(w,9.8),(w*.83,6.3),(w*.74,2.3),(2.7,-.4)],GOLD,INK,1.)
        shape(c,[(-2.4,.7),(-w*.66,3.4),(-w*.67,7.7),(-w*.81,9.1),(-w*.35,9.5),(-w*.18,5.),(-.5,1.1)],GOLD_LIGHT,None)
        shape(c,[(1.1,.2),(w*.64,2.9),(w*.73,6.4),(w*.84,9.5),(w*.42,9.5),(w*.26,5.2)],GOLD_DARK,None)
        c.oval((0,10.4),w*.84,1.85,'#754924',INK,.65)
        c.oval((.45,12.0),2.1,2.0,GOLD_DARK,INK,.65)
        c.oval((-.15,11.4),1.1,.90,GOLD_LIGHT,None)
        c.spline_line([(-w*.71,8.5),(0,9.7),(w*.71,8.5)],GOLD_LIGHT,.85,steps=5)
        c.oval((-2.4,3.7),1.2,2.1,GOLD_WHITE,None,angle=14)
        # Small engraved flower on the body of the cast bell.
        for k in range(4):
            q=math.tau*k/4
            c.oval((.9+1.08*math.cos(q),5.9+1.08*math.sin(q)),.62,.82,'#b77a2c',None,angle=math.degrees(q))
        c.disk((.9,5.9),.55,GOLD_LIGHT,None)


def draw_canopy_core(c,p,yaw,Q):
    at=Q((0,-135,0));co=math.cos(math.radians(yaw));scale=1-.46*p.dead
    with c.part('canopy_core',at=at,parent='head',key=('canopy_core',yaw,round(p.alert*12)/12,round(p.dead,3))):
        if c.cached:return
        flare=round(p.alert*12)/12
        w=76.+5.*flare;low=20.-5.*flare+13.*max(0.,-co)
        def P(x,y):return x,y*scale
        shape(c,[P(*q) for q in [(-w,low+1),(-w*.90,low*.48),(-w*.66,8),(-w*.30,1),
            (0,0),(w*.31,2),(w*.67,10),(w*.94,low*.58),(w,low+1),
            (w*.68,low*.85),(w*.30,low*.68),(-w*.29,low*.68),(-w*.66,low*.85)]],PETAL_DARK,INK,1.)


def draw_stem(c,p,yaw,Q):
    at=Q((0,-132,0));L=local(Q,at)
    # A botanical curl, bent toward the anatomical left and back, so
    # turning changes the silhouette naturally.
    sway=(.8*math.sin(math.tau*p.cycle-.6)+p.stride*2.2*math.sin(math.tau*p.cycle-1.))*(1-p.dead)
    f=round(sway*4)/4
    world=[(0,-131,0),(-2,-140,-1),(-10+f*.35,-151,-5),(-24+f*.7,-158,-8),
           (-38+f,-154,-9),(-46+f,-142,-8),(-45+f,-132,-6),(-38+f,-128,-5),
           (-31+f,-131,-5),(-30+f,-137,-6),(-35+f,-139,-6),(-38+f,-136,-6)]
    with c.part('stem',at=at,parent='head',key=('stem',yaw,f,round(p.dead,3))):
        if c.cached:return
        q=list(map(L,world))
        c.spline_line(q,INK,7.2,steps=6)
        c.spline_line(q,LEAF_DARK,5.7,steps=6)
        c.spline_line(q,LEAF,3.6,steps=6)
        c.spline_line([(x-.8,y-1.) for x,y in q[:-2]],LEAF_LIGHT,1.25,steps=5)
        # Small green sepals join the stem to the pink flower.
        for j in range(5):
            a=math.tau*j/5
            pts=[L(radial(a,r,y,u)) for r,y,u in [(0,-139,0),(5,-137,-4),(14,-130,-3),(17,-127,0),(10,-127,4),(3,-132,3)]]
            shape(c,pts,LEAF,INK,.9)


def draw_limb(c,name,a,b,d,radii,parent,far):
    # One organic outline across both bones, avoiding a black seam at a
    # bent knee or elbow. An articulated end-effector remains separate.
    pts=[(0.,0.),(b[0]-a[0],b[1]-a[1]),(d[0]-a[0],d[1]-a[1])]
    fill=FUR_DARK if far else FUR;light=FUR if far else FUR_LIGHT
    with c.part(name,at=a,parent=parent):
        left=[];right=[]
        for i,(x,y) in enumerate(pts):
            v=pts[max(0,i-1)];w=pts[min(2,i+1)];dx,dy=w[0]-v[0],w[1]-v[1]
            ll=max(.1,math.hypot(dx,dy));nx,ny=-dy/ll,dx/ll;r=radii[i]
            left.append((x+nx*r,y+ny*r));right.append((x-nx*r,y-ny*r))
        dx,dy=pts[1];ll=max(.1,math.hypot(dx,dy));tx,ty=dx/ll,dy/ll;nx,ny=-ty,tx
        r=radii[0];cap=[(-tx*r*.65-nx*r*.68,-ty*r*.65-ny*r*.68),(-tx*r*.88,-ty*r*.88),(-tx*r*.65+nx*r*.68,-ty*r*.65+ny*r*.68)]
        shape(c,left+[pts[-1]]+right[::-1]+cap,fill,INK,1.25)
        q=[(mix(x,rr[0],.60),mix(y,rr[1],.60)) for (x,y),rr in zip(pts,right)]
        c.spline_line(q,light,2.6,steps=6)
        for j in range(2):
            x,y=pts[j];xx,yy=pts[j+1]
            for t in (.32,.67):
                px,py=mix(x,xx,t),mix(y,yy,t)
                c.spline_line([(px-.7,py-1.1),(px,py),(px+1.0,py+1.7)],FUR_DARK,.65,steps=3)


def draw_leg(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    step,lift=GAIT.foot_offset(p.cycle,0 if side<0 else .5)
    hip=(side*37.,-36.,-7.)
    goal=(side*(42.+6*p.dead),-5.-lift*p.stride,11.+step*p.stride)
    knee,ankle=two_bone_ik_spatial(hip,goal,29.,26.,(side*1.25,0.,.95),fold_margin=.4,extension_margin=.4)
    a,b,d=map(Q,(hip,knee,ankle))
    draw_limb(c,name,a,b,d,(19.,14.,9.0),'body',far)
    with c.part(name+'_foot',at=d,parent=name,key=('foot',yaw,far,side)):
        if c.cached:return
        P,_=yaw_camera(yaw,0.,depth_to_y=.10)
        c.oval(P((0,0,5)),18.5,7.8,FUR_DARK if far else FUR,INK,1.15)
        c.oval(P((0,-1.4,5)),15.2,5.0,FUR if far else FUR_LIGHT,None)
        for x in (-10,0,10):
            q=P((x,1.3,13-abs(x)*.21));c.oval(q,3.5,3.1,PALE,INK,.65)
            c.oval((q[0]-.5,q[1]-.8),1.55,1.25,TOOTH,None)


def draw_body(c,p,yaw,Q):
    at=Q((0,-47,0));side=abs(math.sin(math.radians(yaw)));back=math.cos(math.radians(yaw))<-.7
    scale=1-.46*p.dead
    with c.part('body',at=at,key=('body',yaw,round(p.dead,3))):
        if c.cached:return
        w=math.hypot(64*math.cos(math.radians(yaw)),57*side)
        def P(x,y):return x,y*scale
        def S(q,col,edge=None,sw=1):shape(c,[P(*v) for v in q],col,edge,sw)
        S([(-w,-1),(-w*.86,-17),(-w*.53,-24),(-w*.15,-28),(w*.34,-26),(w*.73,-18),
           (w*.95,-8),(w,3),(w*.80,17),(w*.38,25),(-w*.10,26),(-w*.54,22),(-w*.87,13)],FUR,INK,1.35)
        # Paint fur under a common curved light field, without a separate
        # chest disk or dark horizontal belt.
        image=c.local.image;box=image.getbbox()
        if box:
            pixels=np.asarray(image.crop(box)).copy()
            xx=(np.arange(box[0],box[2])+.5)/c.s-c.center[0]
            yy=(np.arange(box[1],box[3])+.5)/c.s-c.center[1]
            u=np.clip(xx[None,:]/w,-1.,1.);v=np.clip((yy[:,None]/scale+28)/53,0.,1.)
            light=.80+.32*np.sqrt(np.maximum(0.,1.-u*u))-.10*u-.15*v*v+.035*np.exp(-((v-.30)/.27)**2)
            pixels[:,:,:3]=np.clip(np.rint(pixels[:,:,:3]*light[:,:,None]),0,255).astype(np.uint8)
            image.paste(Image.fromarray(pixels),box[:2])
        rng=random.Random(715)
        for k in range(31):
            x=rng.uniform(-w*.73,w*.73);y=rng.uniform(-17,17)
            if (x/w)**2+(y/24)**2>.74:continue
            c.spline_line([P(x-.7,y-1.1),P(x+.2,y),P(x+1.2,y+1.6)],FUR_DARK if k%4 else FUR_LIGHT,.64,steps=3)


def draw_arm(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_arm'
    swing=math.sin(math.tau*p.cycle+(0 if side<0 else math.pi))*p.stride
    sh=(side*48.,-69.,-2.)
    gesture=max(0.,p.alert)
    # In the chime gesture her forearms actually rise away from the belly.
    # Ordinary speech uses only a small fraction of that same articulation.
    goal=(side*(54.+19.*gesture),-18.-30.*gesture,24.+13*swing+13.*gesture)
    if p.dead:goal=(side*35.,-17.,10.)
    elbow,hand=two_bone_ik_spatial(sh,goal,35.,30.,(side*.75,0.,-.7),fold_margin=.4,extension_margin=.4)
    a,b,d=map(Q,(sh,elbow,hand))
    draw_limb(c,name,a,b,d,(18.4,13.5,9.0),'body',far)
    angle=math.degrees(math.atan2(d[1]-b[1],d[0]-b[0]))-90
    with c.part(name+'_hand',at=d,degrees=angle,parent=name,key=('hand',far)):
        if c.cached:return
        fill=FUR_DARK if far else FUR_LIGHT
        c.oval((0,0),11.0,10.8,fill,INK,.95)
        for x,ll in [(-5.2,8),(-.8,10),(4.4,8.5)]:
            c.spline_line([(x*.6,1),(x,4),(x, ll)],INK,3.8,steps=4)
            c.spline_line([(x*.6,1),(x,4),(x,ll)],fill,2.6,steps=4)
            shape(c,[(x-1.5,ll-1),(x+1.5,ll-1),(x+1.,ll+2),(x-.2,ll+4),(x-1.1,ll+1)],PALE,INK,.55)


def draw_head(c,p,yaw,Q):
    at=Q((0,-83,5));co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
    side=abs(si);fr=max(0.,co);s=1 if si>=0 else -1
    g=round(p.gape*12)/12;blink=round(p.blink*6)/6;scale=1-.46*p.dead
    back=co<-.25
    with c.part('head',at=at,parent='body',key=('head',yaw,g,blink,round(p.dead,3))):
        if c.cached:return
        def P(x,y):return (s*x,y*scale)
        def O(x,y,rx,ry,col,edge=None,w=1,angle=0):c.oval(P(x,y),rx,ry*scale,col,edge,w,angle*s)
        def S(q,col,edge=None,w=1.1):shape(c,[P(*v) for v in q],col,edge,w)
        w=math.hypot(37*abs(co),36*side)
        # Dark little mask nestles under the flower like a seed in a husk.
        O(0,0,w,30,FUR_DARK,INK,1.4)
        if back:
            O(-1,-2,w-2,27,FUR,None)
            return
        O(3*side,-3,w-2,26,FACE,INK,.8)
        O(-3*fr,-11,w*.77,18,FACE_LIGHT,None)
        O(6*side,-7,w*.84,23,FACE,None)
        mx=12.5*side;mw=28-5.0*side;top=6.5;bottom=14+11*g
        # The smiling tan lower jaw wraps the dark face, not a floating lip.
        S([(-w*.86,4),(-w*.67,12),(mx-mw*.62,bottom+4),(mx,bottom+5.5),
           (mx+mw*.76,bottom+2),(mx+mw+1,top+2),(mx+mw*.69,top-2),
           (mx,bottom-2),(mx-mw*.72,bottom-4),(-w*.75,0)],LIP_DARK,INK,1.15)
        S([(-w*.77,6),(-w*.53,14),(mx-mw*.59,bottom+2),(mx,bottom+4.0),
           (mx+mw*.72,bottom),(mx+mw-1,top+3),(mx+mw*.58,top+1),
           (mx,bottom),(mx-mw*.64,bottom-2),(-w*.66,3)],LIP)
        h=bottom-top
        S([(mx-mw,top-1),(mx-mw*.58,top+1),(mx-mw*.13,top+2),(mx+mw*.48,top+.5),
           (mx+mw,top-2),(mx+mw*.74,bottom-3),(mx+mw*.32,bottom),(mx-mw*.22,bottom),
           (mx-mw*.70,bottom-2)],MOUTH,INK,.8)
        if g>.3:
            S([(mx-mw*.57,bottom-2),(mx-mw*.38,bottom-h*.35),(mx,bottom-h*.42),
               (mx+mw*.37,bottom-h*.34),(mx+mw*.59,bottom-2),(mx,bottom)],TONGUE,None)
        for i,u in enumerate((-.73,-.38,-.04,.31,.66)):
            x=mx+u*mw;y=top+1.3-abs(u)*1.4;ln=min(4.0+.55*(i%2),h*.46)
            S([(x-2.,y),(x+1.9,y),(x+1.4,y+ln*.60),(x+.15,y+ln),
               (x-1.0,y+ln*.7)],TOOTH,'#ac845f',.45)
        if g>.55:
            for u in (-.42,.10,.52):
                x=mx+u*mw;y=bottom-1.1
                S([(x-1.25,y),(x-.8,y-1.8),(x+.35,y-2.5),(x+1.1,y)],TOOTH,None)
        # Eye sizes and horizontal spacing follow a rounded face. A dark
        # outer rim, soft amber core and one bright catchlight replace the
        # nested hard-edged circles. The far eye narrows as it turns away.
        eyes=[(12.4*side-13.2*fr,-7.6,9.4*(1-.16*side))]
        vis=smoothstep(max(0.,min(1.,(fr-.14)/.75)))
        if vis>.06:eyes.append((12.4*side+13.2*fr,-8.6,9.1*vis))
        for x,y,r in eyes:
            O(x,y,r+1.7,r+2.2,FACE_SHADE,INK,.60)
            if blink>.95:
                c.spline_line([P(x-r,y),P(x,y-1.3),P(x+r,y)],LIP_DARK,1.3,steps=5)
                continue
            hh=r*(1-.84*blink)
            O(x,y,r,hh+1.,'#ad6826',INK,.60)
            # The iris is self-luminous, not a literal lightbulb. Paint
            # smoothly blended concentric ellipses and a single glint.
            for k in range(10,0,-1):
                f=k/10.;t=1-f
                col=_rgb('#e38e24')+t*(_rgb('#ffe19b')-_rgb('#e38e24'))
                fill='#'+''.join(f'{int(v):02x}' for v in col)
                O(x-.85*(1-f),y-1.05*(1-f),max(.25,r*.88*f),max(.24,hh*.88*f),fill,None)
            O(x-r*.23,y-hh*.28,max(.25,r*.27),max(.24,hh*.28),GOLD_WHITE,None)
            if r>5:O(x+r*.30,y+hh*.34,.70,.60,'#f8ca74',None)
        # little paired nostrils, tiny brow ridge and cheek freckles
        nx=7*side
        O(nx-2.5,2.7,1.6,1.05,MOUTH,None,angle=-20)
        O(nx+2.4,2.4,1.45,1.0,MOUTH,None,angle=17)
        for x,y,r in [(-22,4,1.2),(-20,7,.8),(-17,9,.7),(23,4,1.)]:
            O(x,y,r,.7*r,LIP_DARK,None)


def draw_second_stem(c,p,yaw,Q):
    root=(0,-137,-3);at=Q(root);L=local(Q,at)
    sw=math.sin(math.tau*p.cycle-.85)*(.7+1.6*p.stride)*(1-p.dead)
    drawn=held(sw,1.)
    degrees=turn(at,Q((34+sw,-178,-8)),Q((34+drawn,-178,-8)));sw=drawn
    bud=(34+sw,-178,-8)
    q=list(map(L,[root,(4,-154,-5),(17+sw*.4,-181,-9),(28+sw*.8,-185,-9),bud]))
    with c.part('second_stem',at=at,degrees=degrees,parent='head',key=('second_stem',yaw,sw,round(p.dead,3))):
        if c.cached:return
        c.spline_line(q,INK,6.4,steps=6);c.spline_line(q,LEAF_DARK,4.9,steps=6)
        c.spline_line([(x-.6,y-.7) for x,y in q],LEAF_LIGHT,1.0,steps=5)
        # Pendant flower bud on the curved vine, with petals pointing
        # down from the calyx rather than a flat daisy on a straight stem.
        x,y=q[-1]
        c.oval((x,y+4),4.2,4.6,LEAF,INK,.8)
        for k,dx in enumerate((-5.3,0.,5.3)):
            c.oval((x+dx,y+11),5.4,9.2,PETAL_PINK,INK,.75,angle=(k-1)*-17.)
            c.oval((x+dx-.7,y+14),3.4,4.6,RIM,None,angle=(k-1)*-17.)
        c.oval((x,y+18.4),4.5,2.5,GOLD,INK,.75)


def draw_leaf_ruff(c,p,yaw,Q,depth):
    aphase=math.tau*p.cycle
    for j in sorted(range(12),key=lambda j:depth(radial(math.tau*j/12,30,-74))):
        a=math.tau*j/12
        root=radial(a,19,-82)
        at=Q(root);L=local(Q,at)
        droop=4*math.sin(aphase-.9-j*.13)*p.stride-5*p.alert
        drawn=held(droop,2.)
        degrees=turn(at,Q(radial(a,55*1.28,-10+droop)),Q(radial(a,55*1.28,-10+drawn)))
        tip=-18+drawn
        def P(r,y,u):return L(radial(a,r*1.28,y,u*1.14))
        with c.part(f'ruff_{j}',at=at,degrees=degrees,parent='body',key=('ruff',j,yaw,drawn,round(p.dead,3))):
            if c.cached:continue
            q=[P(19,-80,0),P(31,-73,-10),P(44,-63,-16),P(43,-55,-11),P(52,-47,-14),P(49,tip,-5),P(55,tip+8,0),P(49,tip,5),P(52,-47,14),P(43,-55,11),P(44,-63,16),P(31,-73,10)]
            shape(c,q,LEAF_DARK if depth(radial(a,30,-74))<0 else LEAF,INK,1.)
            shape(c,[P(19,-80,0),P(31,-73,-10),P(44,-63,-16),P(43,-55,-11),P(52,-47,-14),P(49,tip,-5),P(55,tip+8,0),P(43,-52,0)],LEAF_DARK,None)
            c.spline_line([P(20,-79,0),P(37,-64,0),P(47,-44,0),P(55,tip+7,0)],LEAF_LIGHT,1.1,steps=5)


def draw_crown(c,p,yaw,Q,depth):
    phase=math.tau*p.cycle
    for j in sorted(range(7),key=lambda j:depth(radial(math.tau*j/7,20,-199))):
        a=math.tau*j/7;root=radial(a,7,-166);at=Q(root);L=local(Q,at)
        moving=2.*math.sin(phase-.6+j*.3)*p.stride;sw=held(moving,1.)
        def end(sway):return radial(a,26.+j%2*6,-207.-j%3*5+sway)
        tip=end(sw);degrees=turn(at,Q(end(moving)),Q(tip))
        mid=radial(a,17.,-190.+sw*.5)
        with c.part(f'crown_anther_{j}',at=at,degrees=degrees,parent='head',key=('crown_anther',j,yaw,sw,round(p.dead,3))):
            if c.cached:continue
            q=L(tip);c.spline_line([(0,0),L(mid),q],INK,3.1,steps=6)
            c.spline_line([(0,0),L(mid),q],GOLD,1.8,steps=6)
            c.oval(q,4.5,6.3,GOLD,INK,.8,angle=math.degrees(math.sin(a)*.4))
            c.oval((q[0]-1.2,q[1]-1.8),1.6,2.3,GOLD_LIGHT,None)


def draw_side_blossoms(c,p,yaw,Q,depth):
    phase=math.tau*p.cycle
    for side in sorted((-1,1),key=lambda s:depth((s*81,0,-15))):
        sw=(.7+2.*p.stride)*math.sin(phase-.7+side*.4)
        root=(side*15.,-149.,-11.);center=(side*(86.+sw),-163.+side*5.,-22.)
        at=Q(root);L=local(Q,at);middle=(side*51.,-183.,-20.)
        drawn=(side*(86.+held(sw,1.)),*center[1:])
        with c.part(f'flower_vine_{side}',at=at,degrees=turn(at,Q(center),Q(drawn)),parent='head',
                    key=('flower_vine',side,yaw,held(sw,1.),round(p.dead,3))):
            q=[(0,0),L((side*36.,-173.,-15.)),L(middle),L((side*75.,-180.,-23.)),L(drawn)]
            c.spline_line(q,INK,6.,steps=6);c.spline_line(q,LEAF_DARK,4.6,steps=6)
            c.spline_line([(a-.5,b-.7) for a,b in q],LEAF_LIGHT,1.0,steps=5)
        at=Q(center);L=local(Q,at)
        # A downward-facing trumpet has six fleshy lobes with curved
        # cream rims. The root is at the exact end of the flowering vine.
        with c.part(f'side_flower_{side}',at=at,parent=f'flower_vine_{side}',key=('side_flower',side,yaw,round(p.dead,3))):
            if c.cached:continue
            for j in sorted(range(6),key=lambda j:depth(radial(math.tau*j/6,13,0))):
                a=math.tau*j/6
                def P(r,y,u):
                    x,yy,z=radial(a,r,y,u);return L((center[0]+x,center[1]+yy,center[2]+z))
                shape(c,[P(2,0,0),P(8,8,-4),P(13,14,-9),P(22,25,-10),P(23,30,-5),P(24,31,0),P(23,30,5),P(22,25,10),P(13,14,9),P(8,8,4)],PETAL_PINK,INK,.9)
                shape(c,[P(13,18,-5),P(21,24,-8),P(23,30,-5),P(24,31,0),P(23,30,5),P(21,24,8),P(15,21,0)],RIM,None)
                c.spline_line([P(3,2,0),P(12,14,0),P(22,26,0)],FLECK,.7,steps=5)
            c.oval((0,0),6.,4.,LEAF,INK,.85)
            c.oval((0,31),4.0,3.8,GOLD,INK,.8)


def view_frame(p,yaw):
    Q,depth=camera(yaw,p)
    c=PartScene(sys.modules[__name__],subpixel=True)
    far,near=sorted((-1,1),key=lambda s:depth((s*24,0,0)))
    draw_leg(c,p,yaw,Q,far,abs(yaw)>14);draw_leg(c,p,yaw,Q,near,False)
    # Stable view-dependent overlap order based on rest petal positions.
    order=sorted(range(len(ANGLES)),key=lambda j:depth(petal_point(j,0,.70,0.,0.)))
    rear=[j for j in order if depth(petal_point(j,0,.70,0.,0.))<0]
    front=[j for j in order if j not in rear]
    for j in rear:
        if j<OUTER_COUNT:draw_bell(c,p,yaw,Q,j)
        draw_petal(c,p,yaw,Q,j)
    if abs(yaw)>18:draw_arm(c,p,yaw,Q,far,True)
    draw_body(c,p,yaw,Q);draw_leaf_ruff(c,p,yaw,Q,depth);draw_head(c,p,yaw,Q)
    if abs(yaw)<=18:draw_arm(c,p,yaw,Q,far,False)
    draw_arm(c,p,yaw,Q,near,False)
    draw_canopy_core(c,p,yaw,Q)
    for j in front:
        if j<OUTER_COUNT:draw_bell(c,p,yaw,Q,j)
        draw_petal(c,p,yaw,Q,j)
    draw_crown(c,p,yaw,Q,depth);draw_side_blossoms(c,p,yaw,Q,depth);draw_second_stem(c,p,yaw,Q);draw_stem(c,p,yaw,Q)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'head':'body','stem':'head','second_stem':'head','canopy_core':'head'}
for j in range(7):TRACK_PARENTS[f'crown_anther_{j}']='head'
for side in (-1,1):TRACK_PARENTS.update({f'flower_vine_{side}':'head',f'side_flower_{side}':f'flower_vine_{side}'})
for j in range(len(ANGLES)):
    TRACK_PARENTS[f'petal_{j:02d}']='head'
    if j<OUTER_COUNT:
        TRACK_PARENTS.update({f'filament_{j:02d}':f'petal_{j:02d}',f'bell_{j:02d}':f'filament_{j:02d}'})
for j in range(12):TRACK_PARENTS[f'ruff_{j}']='body' 
for side in ('left','right'):
    for limb,tip in (('arm','hand'),('leg','foot')):
        name=f'{side}_{limb}'
        TRACK_PARENTS.update({name:'body',name+'_'+tip:name})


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
