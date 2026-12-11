"""Coral crab: a broad-bodied true crab carrying a living reef.

The chitin paint comes from the hermit/coconut crab lineage. The carapace,
four full walking-leg pairs, sideways gait and reef attachments are authored
for this species. Object-space handedness survives all five views.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring.rig import (direction_degrees, frame_phase as phase, rotate_point as rot,
                             smoothstep as smooth, yaw_camera)
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.surface_gait import sample_step
from ...core.curves import bezier, catmull_rom_path
from ...core.measure import body_metrics_for_box
from . import _art_cast_kit as K
from ._hermit_crab_lineage import chitin_section, pinch_rows, pinch_sample

TARGET_NAME = 'coral_crab'
FRAME_SIZE = (288, 210)
CX, GROUND = 144., 182.
BODY_BOX = (103, 119, 185, 183)
PINCH_START = 7
BASE_ROWS = pinch_rows(K.ENEMY_ROWS, 50, PINCH_START, 8) + [('turnaround', 5, 90)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored', n, ms) for row, n, ms in BASE_ROWS]
TURN_YAWS = (-90, -45, 0, 45, 90)
PLAY_YAW = 42.
LOOPS = K.LOOPS
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in ('idle', 'walk')]
BIG_SIDE = -1
LEG_LENGTHS = ((26., 38.), (31., 42.), (35., 46.), (29., 41.))
ARM_LENGTHS = (28., 35.)
INK = '#4a2c32'
RUST = '#ac4a43'
RED = '#d8624e'
RED_LIGHT = '#f4a078'
RED_DARK = '#a6413e'
JOINT = '#803b3c'
HORN = '#653538'
FAR = '#a94d43'
FAR_LIGHT = '#d77d66'
CREAM = '#ffecd8'
CORAL = '#e99496'
CORAL_LIGHT = '#ffc1ae'
CORAL_DARK = '#b65572'
BRAIN = '#dc967d'
BRAIN_LIGHT = '#f6bba0'
BRAIN_DARK = '#aa645c'
FAN = '#ae79bd'
FAN_LIGHT = '#d6a6d8'
FAN_DARK = '#805687'
SPONGE = '#ebbb62'
SPONGE_LIGHT = '#ffdf86'
SPONGE_DARK = '#a87346'

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, 'Coral Crab', 'Multileg', 'Small', 'Light', 'Walk',
    ['history', 'monsoon', 'crab', 'coral', 'sea'],
    'A crab of the Monsoon Coast in the History dimension with a small reef of coral for a shell. '
    'It scuttles sideways, lifts its claws, and snaps the big one shut on what is in front of it.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}


@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    lean: float = 0.
    shift: float = 0.
    gait: float = 0.
    stride: float = 0.
    raise_claw: float = 0.
    small_up: float = 0.
    reach: float = 0.
    opening: float = .15
    small_open: float = .15
    feel: float = 0.
    eyes: str = 'open'
    flip: float = 0.
    fade: float = 1.
    alarm: bool = False
    snap: bool = False
    hurt: float = 0.


def pose(row, i, n):
    t=phase(i,n,row in LOOPS); q=math.tau*t
    if row == 'idle':
        return Pose(bob=.65*math.sin(q),opening=.15+.18*max(0.,math.sin(q)),
                    small_open=.15+.16*max(0.,math.sin(q+2)),feel=math.sin(q))
    elif row == 'walk':
        return Pose(bob=-1.3*abs(math.sin(2*q)),gait=t,stride=1.,feel=math.sin(q))
    elif row == 'notice':
        k=math.sin(math.pi*min(1.,t*1.3))
        return Pose(bob=-3*k,raise_claw=k,small_up=k,opening=.15+.65*k,
                    small_open=.15+.55*k,feel=1.6*k,eyes='wide',alarm=True)
    elif row == 'windup':
        rise = smooth(min(1., (i + 1) / 3))
        return Pose(bob=-3.*rise,shift=-6.*rise,lean=-5.*rise,raise_claw=.95*rise,small_up=.8*rise,
                    opening=.15+(.69+.10*math.sin(2*q))*rise,small_open=.15+.49*rise,reach=-.4*rise,eyes='narrow')
    elif row == 'attack_side':
        # The claw stays closed through the two strike frames.
        u=min(1.,t/.5); back=max(0.,(t-.5)/.5)
        return Pose(bob=-2.+2*u,shift=-8.+13*math.sin(math.pi*.5*u)-5*back,
                    lean=4*u*(1-back),gait=t*2,stride=.8,raise_claw=1.-.90*u,
                    small_up=.55,opening=.9 if i<2 else 0.,small_open=.4,
                    reach=(-.45,.3,1.,.9,.38,0.)[i] if n==6 else math.sin(math.pi*t),
                    eyes='narrow',snap=i in (2,3))
    elif row == 'hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        return Pose(bob=2*k,shift=-7*k,lean=-12*k,opening=.6,small_open=.6,
                    feel=-2*k,eyes='shut',hurt=k)
    elif row == 'death':
        f=min(1.,t*1.5)
        return Pose(flip=f,lean=180*f,bob=-10*math.sin(math.pi*f),shift=3*f,
                    opening=.5,small_open=.5,eyes='x',fade=max(0.,1.-max(0.,t-.7)/.3))
    elif row == 'turnaround':
        return Pose()
    else:
        raise ValueError(row)


def body_point(p,u,y,z,direction=1):
    return (u+direction*p.shift,GROUND-39+p.bob+y,z)


def foot_goal(p,side,j,direction=1):
    if p.stride:
        step,lift,_=sample_step(p.gait+.5*((j+(side>0))%2),0.,9*p.stride,9*p.stride,stance=.65)
    else:
        step,lift=0.,0.
    u=(59.,77.,88.,68.)[j]; z=(39.,13.,-16.,-42.)[j]
    if p.flip:
        return body_point(p,side*u*(1-.4*p.flip),35.-24*p.flip,z*(1-.3*p.flip),direction)
    else:
        # The stride travels along the crab's lateral axis, not its snout.
        return (side*u+direction*(step+p.shift),GROUND-6-lift,z)


def leg_chain(p,side,j,direction=1):
    root=body_point(p,side*(29.,32.,31.,25.)[j],8.,(17.,3.,-11.,-22.)[j],direction)
    end=foot_goal(p,side,j,direction)
    return root,*two_bone_ik_spatial(root,end,*LEG_LENGTHS[j],
                                    (side*.18,-1.,(.8,.25,-.25,-.9)[j]),
                                    fold_margin=.35,extension_margin=.35)


def arm_chain(p,side,direction=1):
    large=side==BIG_SIDE
    up=p.raise_claw if large else p.small_up
    reach=p.reach if large else 0.
    root=body_point(p,side*24,2.,21.,direction)
    wrist=body_point(p,side*(45.-36*reach),0.-32*up+12*p.flip,
                     39.+21*reach-7*p.flip,direction)
    return root,*two_bone_ik_spatial(root,wrist,*ARM_LENGTHS,(side*.85,.7,-.7),
                                    fold_margin=.35,extension_margin=.35)


def C(c,pts,fill,edge=INK,w=1.9):
    c.poly(catmull_rom_path(pts,steps=8),fill,edge,w)


def _section(c,name,a,b,r,far,*,parent,taper=.63):
    length=max(1.,math.dist(a,b))
    L=max(4.,4.*round(length/4.))
    ang=direction_degrees(a,b)-90.
    color,light=(FAR,FAR_LIGHT) if far else (RED,RED_LIGHT)
    with c.part(name,key=('chitin',L,r,far,taper),at=a,degrees=ang,
                scale_y=length/L,parent=parent):
        chitin_section(c,L,r,color,light,RED_DARK,JOINT,INK,taper=taper)
    return ang


def leg(c,p,side,j,proj,far,direction,roll):
    a,b,d=map(proj,leg_chain(p,side,j,direction)); name=f'leg_{side:+d}_{j}'
    r=(4.7,5.1,5.,4.5)[j]*(.86 if far else 1.)
    _section(c,name+'_merus',a,b,r,far,parent='carapace',taper=.72)
    _section(c,name+'_propodus',b,d,max(4.,r*.78),far,parent=name+'_merus',taper=.59)
    sign=1 if d[0]>=b[0] else -1
    with c.part(name+'_dactyl',key=('foot',far,sign),at=d,degrees=roll,parent=name+'_propodus'):
        C(c,[(sign*x,y) for x,y in [(-2.7,-5.5),(-3,-.6),(-1,3),(2,5),(4.4,4),(2.8,1),(1,-3)]],
          FAR if far else RED,INK,1.1)
        C(c,[(sign*x,y) for x,y in [(-1,3),(2,5),(4.4,4),(2.8,1),(1.4,2)]],HORN,None)


def L(c,pts,col,w=1.3):
    c.line(catmull_rom_path(pts,closed=False,steps=7),col,w)


def carapace(c,yaw):
    a=math.radians(yaw); w=math.hypot(39*math.cos(a),28*math.sin(a)); f=math.sin(a)
    def P(x,y):return (x*w/39+f*(3 if y>0 else -2),y)
    def B(pts,col,edge=INK,stroke=1.8):C(c,[P(*pt) for pt in pts],col,edge,stroke)
    B([(-38,2),(-38,-9),(-31,-18),(-17,-23),(0,-25),(18,-23),(31,-17),
       (38,-8),(38,3),(31,12),(18,18),(0,20),(-19,18),(-32,12)],RED,INK,2.2)
    B([(-35,0),(-22,8),(-1,11),(20,8),(35,-1),(32,9),(20,16),(0,19),(-20,16),(-32,9)],RED_DARK,None)
    B([(-31,-11),(-18,-19),(-1,-21),(17,-19),(29,-11),(14,-12),(-2,-15),(-18,-13)],RED_LIGHT,None)
    B([(-21,13),(-9,16),(8,16),(21,12),(15,19),(0,23),(-13,20)],'#e89975',INK,1.15)
    for side in (-1,1):
        for x,y in [(35,-8),(36,-1),(31,7)]:
            B([(side*(x-3),y-2),(side*(x+3),y-1),(side*x,y+3)],RED_LIGHT,INK,1.15)
    L(c,[P(*pt) for pt in [(-27,0),(-16,3),(0,4),(18,3),(27,0)]],JOINT,1.2)
    for x,y in [(-27,-7),(-19,-4),(-8,-9),(11,-7),(22,-5),(28,-10)]:
        c.oval(P(x,y),1.5,1.,RED_LIGHT,None)


def palm(c,large,far,chirality):
    """True-crab chela: the fixed finger is part of the palm silhouette."""
    s=.78 if large else .54; h=chirality
    # The smaller feeding claw is more slender, not merely a resized crusher.
    width=1. if large else .87
    def P(x,y):return (h*x*s*width,y*s)
    def B(pts,col,edge=INK,w=1.7):C(c,[P(*pt) for pt in pts],col,edge,w)
    color=FAR if far else RED; light=FAR_LIGHT if far else RED_LIGHT
    B([(0,-8),(-13,-5),(-19,5),(-18,20),(-17,28),(-22,37),(-20,46),
       (-13,54),(-5,55),(1,52),(0,48),(-7,48),(-11,42),(-10,35),(-4,30),
       (7,30),(15,24),(19,13),(16,1),(9,-7)],color,INK,2.)
    B([(-15,2),(-8,-4),(2,-4),(10,0),(12,6),(4,12),(-5,14),(-13,11)],light,None)
    B([(-17,19),(-9,23),(2,25),(14,19),(16,13),(14,25),(5,29),(-5,29),(-14,34),(-18,42),(-20,38),(-17,28)],RED_DARK,None)
    B([(-14,53),(-6,55),(1,52),(0,48),(-7,48),(-10,45)],HORN,None)
    L(c,[P(-17,29),P(-19,37),P(-16,45)],light,1.25)
    for x,y in [(-8,36),(-8,40),(-5,45)]:c.oval(P(x,y),1.8*s,1.3*s,CREAM,None)
    for x,y in [(-10,7),(-5,3),(1,2),(-12,12)]:c.oval(P(x,y),1.4*s,1.1*s,light,None)


def moving_finger(c,large,far,chirality):
    s=.78 if large else .54; h=chirality; width=1. if large else .87
    def P(x,y):return (h*x*s*width,y*s)
    color,light=(FAR,FAR_LIGHT) if far else (RED,RED_LIGHT)
    C(c,[P(*pt) for pt in [(-6,-4),(3,-6),(10,0),(12,10),(8,20),(1,27),
                            (-10,28),(-11,24),(-4,21),(1,15),(2,8),(-3,4)]],color,INK,1.7)
    C(c,[P(*pt) for pt in [(-10,28),(-11,24),(-4,21),(1,24),(1,27)]],HORN,None)
    c.oval((0,0),3.5*s,3.5*s,JOINT,INK,1.0)
    L(c,[P(5,2),P(8,9),P(4,18)],light,1.35)


def arm(c,p,side,proj,far,direction):
    a,b,d=map(proj,arm_chain(p,side,direction)); name=f'claw_{side:+d}'
    large=side==BIG_SIDE
    _section(c,name+'_upper',a,b,6.5 if large else 4.9,far,parent='carapace',taper=.73)
    _section(c,name+'_fore',b,d,6.9 if large else 5.,far,parent=name+'_upper',taper=.82)
    # Aim the pincer away from the animal, not along the elbow's fold.
    lift=p.raise_claw if large else p.small_up
    reach=max(0.,p.reach) if large else 0.
    aim=proj(body_point(p,side*(91.-79*reach-25*lift),-3.-65*lift,
                        55.+58*reach+7*lift,direction))
    ang=direction_degrees(d,aim)-90
    chirality=1 if side==BIG_SIDE else -1
    with c.part(name+'_palm',key=('palm',large,far,chirality),at=d,degrees=ang,parent=name+'_fore'):
        palm(c,large,far,chirality)
    s=.78 if large else .54
    hinge=rot((chirality*11*s*(1. if large else .87),24*s),ang)
    at=(d[0]+hinge[0],d[1]+hinge[1])
    opening=p.opening if large else p.small_open
    with c.part(name+'_finger',key=('finger',large,far,chirality),at=at,
                degrees=ang-chirality*46*opening,parent=name+'_palm'):
        moving_finger(c,large,far,chirality)
    if large and p.snap:
        with c.part(name+'_snap',key=('snap',),at=d,degrees=ang,parent=name+'_palm'):
            for a in (-65.,-20.,25.,70.):
                v=rot((0.,1.),a)
                c.line([(v[0]*5.,43.+v[1]*5.),(v[0]*14.,43.+v[1]*14.)],CREAM,1.8)


def brain_coral(c):
    C(c,[(-32,5),(-33,-3),(-26,-13),(-17,-18),(-5,-19),(10,-16),(22,-12),
         (29,-4),(28,4),(19,9),(1,11),(-17,9)],BRAIN,INK,1.7)
    C(c,[(-30,1),(-18,5),(0,6),(18,3),(27,-2),(25,5),(13,9),(-4,10),(-22,7)],BRAIN_DARK,None)
    # Meandering ridges follow the dome instead of reading as a striped rock.
    for pts in [[(-27,-4),(-23,-9),(-18,-6),(-19,-1),(-13,1),(-9,-4),(-11,-10),(-5,-14)],
                [(-17,-14),(-12,-15),(-8,-11),(-3,-9),(2,-13),(8,-12),(9,-7),(4,-4),(5,0)],
                [(-5,2),(-1,-4),(3,-4),(8,1),(15,0),(18,-5),(13,-9),(17,-12)],
                [(16,4),(21,1),(23,-4),(20,-8)]]:
        L(c,pts,BRAIN_DARK,1.65)
        L(c,[(x-.5,y-.8) for x,y in pts],BRAIN_LIGHT,.7)
    for x,y in [(-22,-12),(-7,-3),(0,-16),(13,-4),(22,-9)]:c.disk((x,y),1.1,BRAIN_LIGHT,None)


def sea_fan(c,hand):
    def P(x,y):return (hand*x,y)
    outline=[(-2,2),(-7,-8),(-17,-16),(-24,-24),(-25,-31),(-20,-36),(-11,-38),
             (-3,-36),(5,-33),(9,-26),(6,-17),(3,-8),(2,2)]
    C(c,[P(*pt) for pt in outline],FAN,INK,1.6)
    C(c,[P(*pt) for pt in [(-23,-29),(-18,-35),(-10,-36),(-2,-33),(4,-29),(-6,-30),(-15,-29)]],FAN_LIGHT,None)
    for x,y in [(-22,-29),(-16,-34),(-9,-36),(-1,-34),(6,-28)]:
        L(c,[P(0,0),P(x*.46,-15),P(x,y)],FAN_DARK,1.2)
    for y,w in [(-14,10),(-21,16),(-28,19),(-33,14)]:
        L(c,[P(-w,y+2),P(-w*.45,y-2),P(0,y+1),P(w*.28,y+3)],FAN_DARK,.75)
    L(c,[P(0,3),P(-3,-10),P(-7,-21)],FAN_DARK,2.)


def branching_coral(c,small=False):
    s=.74 if small else 1.
    def P(x,y):return (x*s,y*s)
    branches=[[(0,3),(-1,-11),(-1,-22),(2,-32)],
              [(-1,-11),(-9,-19),(-13,-27)],[(-9,-19),(-17,-22)],
              [(-1,-21),(9,-28),(10,-37)],[(9,-27),(17,-31)],
              [(0,-6),(9,-12),(15,-20)]]
    if small:
        branches=[[(0,3),(2,-12),(0,-24),(5,-34)],[(2,-12),(-10,-20),(-14,-30)],
                  [(0,-24),(11,-24),(16,-30)],[(2,-10),(12,-15)]]
    for br in branches:
        c.line([P(*q) for q in catmull_rom_path(br,closed=False,steps=8)],INK,8.6*s)
        c.disk(P(*br[-1]),4.3*s,INK,None)
    for br in branches:
        c.line([P(*q) for q in catmull_rom_path(br,closed=False,steps=8)],CORAL,6.3*s)
        c.disk(P(*br[-1]),3.15*s,CORAL,None)
        L(c,[P(x-1.1,y-.5) for x,y in br],CORAL_LIGHT,1.6*s)
        c.disk(P(*br[-1]),1.5*s,CREAM,None)
    for br in branches[:3]:
        x,y=br[len(br)//2];c.disk(P(x,y),.95*s,CORAL_DARK,None)


def tube_sponges(c):
    for x,y,rx,h in [(-6,0,4.4,17),(4,1,5.,25),(12,3,3.3,13)]:
        C(c,[(x-rx,y),(x-rx*.7,y-h*.65),(x-rx,y-h),(x,y-h-2),
             (x+rx,y-h),(x+rx*.7,y-h*.4),(x+rx,y)],SPONGE,INK,1.3)
        c.oval((x,y-h),rx,2.7,SPONGE_LIGHT,INK,1.2)
        c.oval((x,y-h),rx*.62,1.45,SPONGE_DARK,None)
        L(c,[(x-rx*.55,y-2),(x-rx*.5,y-h*.65)],SPONGE_LIGHT,1.05)


def reef(c,p,proj,direction,roll,depth,yaw):
    root=lambda u,y,z:proj(body_point(p,u,y,z,direction))
    with c.part('reef_base',key=('brain',),at=root(0,-20,-4),degrees=roll,parent='carapace'):
        brain_coral(c)
    ornaments=[('fan',(-23,-24,-15)),('branch_a',(3,-28,-10)),
               ('branch_b',(23,-24,0)),('sponges',(-11,-23,10))]
    # The asymmetrically planted organisms turn with the body, not a mirror.
    for name,loc in sorted(ornaments,key=lambda pair:depth(body_point(p,*pair[1],direction))):
        hand=round(math.cos(math.radians(yaw+15)),3)
        # Keep a sliver of the fan visible when nearly edge-on.
        hand=math.copysign(max(.30,abs(hand)),hand)
        with c.part('reef_'+name,key=('reef',name,hand if name=='fan' else 0),at=root(*loc),
                    degrees=roll+(3*p.feel if name=='fan' else 0.),parent='reef_base'):
            if name=='fan':sea_fan(c,hand)
            elif name=='sponges':tube_sponges(c)
            else:branching_coral(c,name=='branch_b')


def face(c,p,yaw,proj,direction,roll,far,near):
    root=lambda u,y,z:proj(body_point(p,u,y,z,direction))
    for side in (far,near):
        a=root(side*12,-9,24)
        b=root(side*(19+1.4*p.feel),-28-2*p.feel+(6 if p.eyes=='shut' else 0),31)
        length=max(2.,math.dist(a,b)); l=max(3.,round(length)); name=f'eye_{side:+d}'
        with c.part(name+'_stalk',key=('stalk',l,side==far),at=a,degrees=direction_degrees(a,b)-90.,
                    scale_y=length/l,parent='carapace'):
            C(c,[(-3,-3),(-3.7,1),(-2.5,l),(0,l+2),(2.5,l),(3.7,1),(3,-3)],
              FAR if side==far else RED,INK,1.25)
            c.line([(-1,0),(-.8,l-1)],RED_LIGHT,1.)
        with c.part(name,key=('eye',p.eyes,round(yaw),side==far),at=b,degrees=roll,parent=name+'_stalk'):
            r=6.8 if p.eyes=='wide' else 6.1
            c.oval((0,0),r,r,CREAM,INK,1.45)
            if p.eyes=='x':
                c.line([(-2.7,-2.7),(2.7,2.7)],INK,1.4);c.line([(-2.7,2.7),(2.7,-2.7)],INK,1.4)
            elif p.eyes=='shut':
                L(c,[(-3,1),(0,2),(3,1)],INK,1.45)
            else:
                off=1.8*math.sin(math.radians(yaw))
                c.disk((off,.8 if p.eyes=='narrow' else .1),3.2,HORN,None)
                c.disk((off+.2,.1),2.3,INK,None);c.disk((off-.8,-1.),.95,'#ffffff',None)
                if p.eyes=='narrow':L(c,[(-4,-3),(0,-2.1),(4,-3)],RED_DARK,1.5)
    at=root(0,5,28)
    with c.part('mouthparts',key=('mouth',yaw),at=at,degrees=roll,parent='carapace'):
        c.oval((0,1),8.5 if abs(yaw)<75 else 5.6,4.,RED_DARK,INK,1.1)
        for s in (-1,1):
            C(c,[(s*1,-1),(s*5,-1),(s*6,2),(s*3,4),(s*1,3)],RED_LIGHT,INK,.9)


def view_frame(p,yaw,direction=1):
    c=PartScene(sys.modules[__name__],subpixel=True)
    project,depth=yaw_camera(yaw,CX,depth_to_y=.19)
    root=project(body_point(p,0,0,0,direction)); roll=p.lean*direction
    def proj(pt):
        x,y=project(pt); dx,dy=rot((x-root[0],y-root[1]),roll)
        return root[0]+dx,root[1]+dy
    far,near=sorted((-1,1),key=lambda s:depth(body_point(p,s*28,0,0,direction)))
    c.bind('carapace',root,degrees=roll)
    for side in (far,near):
        for j in (3,2,1,0):leg(c,p,side,j,proj,side==far,direction,roll)
    arm(c,p,far,proj,True,direction)
    with c.part('carapace',key=('carapace',yaw)):
        carapace(c,yaw)
    reef(c,p,proj,direction,roll,depth,yaw)
    face(c,p,yaw,proj,direction,roll,far,near)
    arm(c,p,near,proj,False,direction)
    if p.alarm:
        at=proj(body_point(p,0,-78,17,direction))
        with c.part('alarm',key=('alarm',),at=at,parent='carapace'):
            c.line([(0,-7),(0,1)],'#f36d59',3.);c.disk((0,7),1.75,'#f36d59',None)
    if p.hurt:
        with c.part('coral_chips',key=('chips',round(p.hurt,3),direction),at=root,parent='carapace'):
            for x,y,col in [(-30,-59,CORAL),(4,-68,FAN),(31,-48,CORAL_LIGHT)]:
                x=x-12*direction*p.hurt;y=y-9*p.hurt
                C(c,[(x-3,y-1),(x-1,y-3),(x+3,y-2),(x+2,y+2),(x-2,y+2)],col,INK,1.)
    image=c.finish(ground_lock=True)
    return rigdoc.faded_canvas(image,p.fade) if p.fade<1. else image


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else (-PLAY_YAW if left else PLAY_YAW)
    sample = pinch_sample(i, PINCH_START) if base == 'attack_side' else (base, i, n)
    return view_frame(pose(*sample),yaw,-1 if left else 1)


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
