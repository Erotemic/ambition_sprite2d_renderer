"""Peacock mantis shrimp boxer, with a shell and leather boxing gloves.

Solve the arm and leg chains in body space. Project them into each view.
Publish the carapace, abdomen plates, eye stalks, legs, arms and gloves as
separate parts. The punch rows show anticipation, extension and recovery.
Damage, knockback, and swimming behavior are gameplay tasks.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import (
    frame_phase as phase, rotate_point as rot, smoothstep as smooth, smooth_track as track,
)
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'mantis_shrimp'
FRAME_SIZE = (352, 288)
CX, GROUND = 176., 251.
BODY_BOX = (142, 62, 210, 252)
TURN_YAWS = (-90, -45, 0, 45, 90)
ARM_LENGTHS = (37., 39.)
LEG_LENGTHS = (32., 35.)
SAMPLE_MS = 60
WINDUP_MS, ACTIVE_MS, RECOVER_MS = 360, 240, 360
BASE_ROWS = [('idle', 8, 110), ('walk', 10, 85), ('turnaround', 5, 85),
             ('notice', 5, 90), ('windup', 6, SAMPLE_MS),
             ('attack_side', 16, SAMPLE_MS), ('attack_cross', 16, SAMPLE_MS),
             ('guard', 6, 120), ('swim', 8, 90), ('hit', 5, 80),
             ('death', 8, 100), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'guard', 'swim'}

INK = '#243036'
DEEP = '#19474d'
DARK = '#266365'
GREEN = '#428f6d'
JADE = '#6cb78b'
MINT = '#a3ce91'
BLUE = '#347da3'
CYAN = '#65bad1'
TEAL = '#358b89'
CREAM = '#e5cd92'
GOLD = '#dda75e'
ORANGE = '#cd7145'
RUST = '#964c39'
JOINT = '#703c3d'
RED = '#c74439'
RED_DK = '#842f37'
RED_LT = '#ec7951'
WHITE = '#f0dcc4'
FAR = '#396665'


@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    lean: float = 0.
    shift: float = 0.
    gait: float = 0.
    stride: float = 0.
    reach: float = 0.
    punch_side: int = -1
    lead_side: int = -1
    guard: float = 0.
    eye: float = 0.
    swim: float = 0.
    curl: float = 0.
    slump: float = 0.


def attack_pose(ms, side=-1):
    """Use the same anticipation in the windup and strike clips."""
    if ms < WINDUP_MS:
        k = smooth(ms/WINDUP_MS)
        return Pose(bob=8*k, lean=-13*k, shift=-7*k, reach=-k,
                    punch_side=side, guard=.4*k, eye=.8*k, curl=.25*k)
    if ms < WINDUP_MS+ACTIVE_MS:
        t = (ms-WINDUP_MS)/ACTIVE_MS
        return Pose(bob=track(t,[(0,8),(.25,-4),(1,3)]),
                    lean=track(t,[(0,-13),(.25,25),(1,21)]),
                    shift=track(t,[(0,-7),(.25,12),(1,8)]),
                    reach=track(t,[(0,-1),(.25,1),( .65,1),(1,.72)]),
                    punch_side=side, guard=track(t,[(0,.4),(.25,.9),(1,.8)]),
                    eye=1.,curl=track(t,[(0,.25),(.25,-.2),(1,-.1)]))
    k=1-smooth((ms-WINDUP_MS-ACTIVE_MS)/RECOVER_MS)
    return Pose(bob=3*k, lean=21*k, shift=8*k, reach=.72*k,
                punch_side=side, guard=.8*k, eye=k, curl=-.1*k)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); q=math.tau*t
    if row=='idle':return Pose(bob=2*math.sin(q),eye=.10*math.cos(q),curl=.08*math.sin(q))
    if row=='walk':return Pose(bob=2*math.cos(2*q),lean=8,gait=t,stride=1.,guard=.2,curl=.13*math.sin(q))
    if row=='turnaround':return Pose()
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(bob=-5*k,eye=k,guard=.55*k,lean=-5*k)
    if row in ('windup','attack_side','attack_cross'):
        return attack_pose(i*SAMPLE_MS,1 if row=='attack_cross' else -1)
    if row=='guard':return Pose(bob=7+1.5*math.sin(q),guard=1.,lean=6,eye=.6)
    if row=='swim':return Pose(bob=-19+3*math.sin(q),lean=65+6*math.sin(q),gait=t,swim=1.,curl=.65*math.sin(q),guard=.2)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(bob=4*k,lean=-24*k,shift=-6*k,eye=-k,guard=-.6*k,curl=.3*k)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=52*k,lean=78*k,slump=k,eye=-k,guard=-k,curl=.7*k)
    raise ValueError(row)


def camera(yaw):
    a=math.radians(yaw); f,co=math.sin(a),math.cos(a)
    def project(point):
        u,y,z=point
        return (CX+u*co+z*f,y)
    def depth(point):
        u,_,z=point
        return z*co-u*f
    return project,depth


def body_point(p,u,y,z):
    z,y=rot((z,y),p.lean)
    return (u,GROUND-102+p.bob+y,z+p.shift)


def _add(a,b):return tuple(x+y for x,y in zip(a,b))
def _sub(a,b):return tuple(x-y for x,y in zip(a,b))
def _mul(a,k):return tuple(x*k for x in a)
def _dot(a,b):return sum(x*y for x,y in zip(a,b))
def _unit(a):return _mul(a,1/max(1e-9,math.sqrt(_dot(a,a))))


def chain(root,target,lengths,pole):
    """Solve the two-bone chain in its bend plane with the shared solver."""
    d=_sub(target,root); axis=_unit(d)
    cross=_sub(pole,_mul(axis,_dot(axis,pole)))
    if _dot(cross,cross)<1e-8:
        v=(1.,0.,0.) if abs(axis[0])<.8 else (0.,0.,1.)
        cross=_sub(v,_mul(axis,_dot(v,axis)))
    across=_unit(cross)
    joint,tip=two_bone_ik_points((0.,0.),(math.sqrt(_dot(d,d)),0.),*lengths,-1.,
                                 fold_margin=.5,extension_margin=.5)
    def lift(q):return _add(root,_add(_mul(axis,q[0]),_mul(across,q[1])))
    return root,lift(joint),lift(tip)


def arm_chain(p,side):
    root=body_point(p,side*22,-26,5)
    reach=p.reach if p.punch_side==side else 0.
    positive=max(0.,reach); negative=max(0.,-reach)
    # The rear fist stays beside the cheek. The striking fist travels along
    # the body-forward direction, not the screen x-axis.
    lead = side == p.lead_side
    # Stagger the guard in depth so both gloves read in profile. The lead
    # fist sits a little below the cheek until the high guard closes.
    # During a rear-hand cross, pull the lead glove back to the jaw.
    cover = max(0.,p.reach) if p.punch_side!=side else 0.
    guard_z = 48 if lead else 30
    target=body_point(p,side*(38-14*positive+4*negative),
                      (-27 if lead else -39)+4*positive+17*p.slump-11*p.guard-5*cover,
                      guard_z+(82-guard_z)*positive-27*negative-12*cover-10*p.slump)
    return chain(root,target,ARM_LENGTHS,(side*.9,1.,-.45))


def leg_chain(p,side,j):
    # The two rear pairs attach to the abdomen as it bends. The leading
    # pair attaches to the thorax. Keep each root on its local shell.
    if j == 0:
        root=body_point(p,side*16,19,-9)
    else:
        u,y,z=abdomen_chain(p)[j-1]
        root=(side*(16-2*j),y+4,z-6)
    q=math.tau*(p.gait+.5*(side>0)+j/3)
    foot=(side*(29+5*j),GROUND-5-9*p.stride*max(0.,math.sin(q)),
          14-34*j+12*p.stride*math.cos(q))
    if p.swim:
        foot=body_point(p,side*(22+5*j),33+5*j,-28-15*j+6*math.sin(q))
    if p.slump:
        foot=(side*(23+5*j),GROUND-5,8-33*j)
    return chain(root,foot,LEG_LENGTHS,(side*.7,-.35,1. if j==0 else -.6))


def abdomen_chain(p):
    root=body_point(p,0,17,-13)
    points=[root]
    # Five overlapping abdominal plates curve down and behind the chest.
    for j in range(5):
        a=math.radians(48+6*j+17*p.curl-32*p.swim+12*p.slump+p.lean*.30)
        u,y,z=points[-1]
        points.append((u,y+17*math.cos(a),z-17*math.sin(a)))
    return points


def C(c,points,fill,edge=INK,w=1.8):curve(c,points,fill,edge,w)


def armor(c,length,kind,far):
    """A shell-covered segment with open overlaps at both joint ends."""
    r,end={'upper':(12.,8.5),'fore':(9.,7.0),'thigh':(8.5,5.5),'shin':(5.5,3.1)}[kind]
    col=FAR if far else (GREEN if kind in ('upper','thigh') else TEAL)
    lt=GREEN if far else JADE
    sh=DEEP if far else DARK
    l=length
    pts=[(-r,-2),(-r-2,l*.17),(-r+1,l*.60),(-end,l),
         (-end,l+5),(end,l+5),(end,l),
         (r+1,l*.55),(r+3,l*.19),(r,-2),
         (r,-8),(-r,-8),(-r,-2)]
    C(c,pts,col,INK,1.7)
    C(c,[(-r+1,0),(-r,l*.30),(-end-1,l*.75),(-end+1,l),
         (-end*.3,l+2),(0,l+1),(1,l-1),
         (-2,l*.58),(-3,l*.23),(-4,-1),(-5,-4),(-r+4,-4),(-r+1,0)],sh,None)
    C(c,[(2,-3),(r*.58,-5),(r*.86,l*.09),(r*.65,l*.32),
         (r*.35,l*.48),(r*.1,l*.49),(r*.1,l*.35),
         (r*.3,l*.20),(r*.24,l*.02),(2,-3)],lt,None)
    c.line([(-r*.77,l*.55),(-r*.2,l*.66),(end*.72,l*.63)],BLUE,2.2)
    if kind in ('upper','thigh'):
        c.line([(-r*.62,4),(r*.2,1),(r*.77,5)],MINT if not far else GREEN,1.35)
    c.oval((0,l+1.5),end*.83,4.,RUST if far else ORANGE,INK,1.2)


def glove(c,yaw,side,far):
    """A padded glove with a wrist cuff, palm seam, and attached thumb."""
    # The glove is drawn along the wrist-to-fist axis. Chirality changes the
    # thumb side, not the arm assignment.
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    # At profile the palm of the near glove faces the chest. In the front
    # view the thumbs point inward. Do not mirror an entire character.
    s=side if abs(co)>.35 else (-1 if f*side>0 else 1)
    width=1.-.12*abs(f)
    def P(x,y):return (s*x*width,y)
    def B(pts,col,edge=INK,w=2.):C(c,[P(*q) for q in pts],col,edge,w)
    # A broad cuff sits over the exoskeleton at the wrist.
    B([(-11,-7),(-13,-3),(-13,5),(-12,11),
       (-7,15),(7,15),(12,11),(13,5),(13,-3),(11,-7),
       (4,-9),(-4,-9),(-11,-7)],RED_DK if far else RED,INK,2.)
    B([(-11,-5),(-5,-7),(5,-7),(11,-5),(12,-2),(12,1),(11,4),
       (4,6),(-5,6),(-12,3),(-12,0),(-12,-2),(-11,-5)],CREAM if not far else GOLD,INK,1.2)
    c.line([P(-9,-1),P(8,-1)],WHITE if not far else CREAM,1.3)
    # The thumb is tucked against the fist, not a pincer.
    B([(-14,9),(-23,7),(-29,13),(-28,22),
       (-28,29),(-23,34),(-17,30),(-11,24),(-9,14),(-14,9)],RED_DK if far else RED,INK,2.0)
    B([(-23,10),(-27,12),(-27,17),(-26,21),
       (-25,25),(-23,26),(-22,24),(-24,20),(-24,15),(-23,10)],RED if far else RED_LT,None)
    # Full leather knuckle pad with an uneven rounded top.
    B([(-12,8),(-20,11),(-22,23),(-19,32),
       (-15,42),(-6,45),(3,45),
       (15,45),(23,36),(23,25),(24,15),(16,8),(9,8),
       (3,8),(-4,7),(-12,8)],RED_DK if far else RED,INK,2.2)
    B([(-18,17),(-20,24),(-17,36),(-8,40),
       (2,43),(13,39),(18,32),(7,37),(-6,35),(-9,30),
       (-15,25),(-15,21),(-18,17)],'#632c37' if far else RED_DK,None)
    B([(2,11),(10,8),(19,12),(20,20),(20,25),(17,29),(15,30),
       (17,20),(11,15),(3,15),(-2,15),(-4,13),(2,11)],RED if far else RED_LT,None)
    c.line([P(-11,12),P(-14,18),P(-12,25),P(-7,29)],INK,1.4)
    c.line([P(-6,10),P(5,11),P(13,15)],'#f6a277' if not far else ORANGE,1.45)
    # Small stitches and the wrist strap are leather details, not metal armor.
    for x in (-7,-3,1,5):c.line([P(x,7),P(x+1,9)],RED_LT if not far else RED,1.0)


def torso(c,yaw):
    f=math.sin(math.radians(yaw)); side=abs(f); s=1 if f>=0 else -1
    def P(x,y):return (s*x,y)
    def B(pts,col,edge=INK,w=1.8):C(c,[P(*q) for q in pts],col,edge,w)
    # Broad armored thorax with a narrow waist and raised dorsal collar.
    back=-35+5*side; front=35-10*side
    B([(-22,-43),(back,-39),(back-5,-20),(back-1,0),
       (back+2,19),(-23,33),(-12,40),(0,44),(14,39),(23,32),
       (front+3,13),(front+2,-14),(front,-28),
       (front-4,-39),(19,-45),(0,-45),(-8,-45),(-15,-45),(-22,-43)],GREEN,INK,2.2)
    B([(back+2,-32),(back-1,-19),(back+1,0),(back+7,19),
       (-18,32),(-8,38),(2,40),(-10,23),(-12,9),(-15,-8),
       (-13,-21),(-14,-31),(back+2,-32)],DARK,None)
    B([(-15,-39),(2,-44),(23,-39),(front-2,-28),
       (front-3,-21),(11,-18),(5,-25),(-5,-27),(-13,-26),(-19,-30),
       (-18,-34),(-17,-37),(-15,-39)],JADE,None)
    # Ventral plates follow the chest curve. Their border is orange-red.
    x=8*side; w=23-10*side
    B([(x-w,-24),(x-w-2,-8),(x-w+4,10),(x-10,26),
       (x-6,33),(x+5,35),(x+10,26),(x+w-2,10),(x+w+1,-10),(x+w,-24),
       (x+11,-30),(x-10,-30),(x-w,-24)],RUST,INK,1.6)
    B([(x-w+3,-22),(x-w+1,-8),(x-w+6,9),(x-8,24),
       (x-5,30),(x+4,30),(x+8,23),(x+w-5,8),(x+w-1,-9),(x+w-3,-22),
       (x+8,-26),(x-7,-26),(x-w+3,-22)],GOLD,None)
    for y,q in [(-10,1.),(3,.85),(16,.59),(25,.37)]:
        c.line([P(x-w*q+3,y-1),P(x,y+4),P(x+w*q-3,y-1)],RUST,1.7)
    # Peacock shell stripes trace the rim of the armor.
    c.line([P(back+4,-34),P(back+1,-21),P(back+3,-6),P(back+9,9)],CYAN,3.)
    c.line([P(back+8,-34),P(back+6,-20),P(back+8,-7)],MINT,1.4)
    c.line([P(front-4,-33),P(front-1,-17),P(front-3,-6)],BLUE,3.)
    for j in range(3):
        c.disk(P(back+10,-8+j*10),1.7,DEEP,None)


def abdominal_plate(c,j,length,yaw,far=False):
    # Overlap the next shell segment. The upper surfaces form a green to
    # turquoise band, separated by red-orange flexible joints.
    r=25-j*3.1
    w=r*(.80+.20*abs(math.cos(math.radians(yaw))))
    l=length
    c.oval((0,l),w*.80,7.2,RUST,INK,1.3)
    C(c,[(-w,0),(-w-1,-7),(-w*.55,-9),(0,-8),
         (w*.55,-9),(w+1,-7),(w,0),(w-1,l*.60),(w*.75,l+5),(0,l+5),
         (-w*.75,l+5),(-w+1,l*.60),(-w,0)],GREEN if j%2==0 else TEAL,INK,1.8)
    C(c,[(-w+3,-1),(-w*.50,-5),(w*.50,-5),(w-3,-1),
         (w-4,3),(w*.50,4),(0,3),(-w*.50,4),(-w+4,3),(-w+3,-1)],JADE,None)
    C(c,[(-w+1,l*.43),(-w*.58,l*.82),(-w*.40,l+3),(0,l+3),
         (w*.4,l+3),(w*.65,l*.90),(w-1,l*.43),
         (w*.48,l*.75),(-w*.48,l*.75),(-w+1,l*.43)],DARK,None)
    c.line([(-w*.83,l*.47),(-w*.50,l*.60),(0,l*.68),(w*.50,l*.60),(w*.83,l*.47)],CYAN,2.2)
    c.line([(-w*.66,l*.68),(0,l*.84),(w*.66,l*.68)],ORANGE,1.9)
    for x in (-w*.55,w*.55):
        c.oval((x,1),2.4,3.3,DEEP,None)
        c.line([(x-1.1,-.8),(x+.6,-1.2)],MINT,1.)


def tail_fan(c,yaw):
    # Five connected lobes. They taper into an armored central telson.
    side=abs(math.sin(math.radians(yaw)))
    for j in (-2,-1,1,2):
        x=j*(8-2*side); end=j*(16-4*side)
        C(c,[(x*.28,-3),(x-8,3),(end-8,14),(end-6,24),
             (end-4,28),(end+4,28),(end+6,23),(end+7,14),(x+6,5),(x*.28,-3)],
          BLUE if abs(j)==2 else TEAL,INK,1.65)
        c.line([(x,4),(end,15),(end,23)],CYAN,1.4)
        c.line([(end-5,22),(end,25),(end+5,22)],ORANGE,2.8)
    C(c,[(-7,-4),(-11,1),(-10,12),(-7,18),(-5,24),(-1,28),(0,30),
         (1,28),(5,24),(7,18),(10,12),(11,1),(7,-4),(2,-7),(-2,-7),(-7,-4)],JADE,INK,1.6)
    c.line([(0,-2),(0,14),(0,24)],DARK,1.8)
    c.line([(-6,14),(0,18),(6,14)],CREAM,1.4)


def head(c,yaw):
    f=math.sin(math.radians(yaw)); side=abs(f); s=1 if f>=0 else -1
    def P(x,y):return (s*x,y)
    def B(pts,col,edge=INK,w=1.8):C(c,[P(*q) for q in pts],col,edge,w)
    # The head has a broad shell, a short central rostrum, and two lateral
    # cheek plates. Do not give the shrimp a mammalian nose or lips.
    B([(-26,-17),(-25,-29),(-12,-32),(5,-32),
       (19,-32),(30,-21),(30+7*side,-8),(32+7*side,2),(27+8*side,12),(19+6*side,16),
       (12,21),(0,24),(-12,18),(-23,14),(-31,1),(-26,-17)],GREEN,INK,2.1)
    B([(-24,-15),(-25,-2),(-19,10),(-9,15),(1,20),(10,19),(15,15),
       (1,10),(-5,2),(-5,-10),(-10,-17),(-17,-20),(-24,-15)],DARK,None)
    B([(-18,-23),(-11,-30),(8,-30),(20,-24),(24,-19),(23,-15),(19,-14),
       (5,-22),(-8,-22),(-18,-16),(-21,-18),(-20,-21),(-18,-23)],JADE,None)
    # Rostrum projects between the stalks, with a red ridge and blue edge.
    c.poly([P(-8+14*side,-15),P(4+22*side,-20),P(8+39*side,-5),P(3+22*side,2),P(-6+14*side,-4)],JADE,INK,1.5)
    c.line([P(1+19*side,-14),P(4+28*side,-9),P(6+35*side,-5)],GOLD,2.)
    # Short feeding appendages, tucked under the rostrum.
    for j in range(2):
        x=(2*j-1)*6+16*side
        c.poly([P(x-4,7),P(x+5,6),P(x+8,13),P(x+3,20),P(x-2,18),P(x-5,12)],RUST,INK,1.2)
        c.line([P(x-1,9),P(x+3,12),P(x+1,16)],GOLD,1.1)
    # The lateral carapace has a curved red seam and blue margin.
    c.line([P(-22,-15),P(-24,-6),P(-19,4),P(-11,9)],BLUE,3.)
    c.line([P(-19,3),P(-10,10),P(-3,11)],CYAN,2.2)
    c.line([P(-15,-22),P(-8,-24),P(3,-23)],MINT,1.55)
    c.line([P(-18,9),P(-12,14),P(-3,17)],RUST,2.0)
    for x,y in [(-18,-8),(-17,-3),(-11,-4),(20,4)]:c.disk(P(x,y),1.5,DEEP,None)


def eye(c,length,alert,far):
    l=length
    C(c,[(-5,3),(-6,l*.25),(-6,l*.65),(-5,l),
         (-4,l+4),(4,l+4),(5,l),(6,l*.65),(6,l*.25),(5,3),
         (4,-4),(-4,-4),(-5,3)],DARK if far else TEAL,INK,1.5)
    c.line([(2,2),(3,l*.55),(2,l-1)],CYAN if not far else GREEN,1.5)
    # The compound eye has a transverse dark midband and an inset pupil.
    rx=12.5; ry=11.+1.5*max(0.,alert)
    c.oval((0,l+5),rx,ry,BLUE if far else CYAN,INK,1.9)
    c.oval((0,l+2),rx*.84,ry*.50,GOLD if far else CREAM,None)
    c.poly([(-rx*.91,l+3),(-rx*.53,l+1),(rx*.55,l+1),(rx*.91,l+4),
            (rx*.79,l+8),(-rx*.79,l+8)],DEEP,None)
    c.oval((2,l+4.5),4.1,3.4,INK,None)
    c.disk((1,l+3),1.5,WHITE,None)
    c.line([(-7,l-1),(-3,l-3),(2,l-2)],WHITE if not far else CYAN,1.2)
    c.line([(-7,l+11),(0,l+13),(6,l+11)],BLUE,1.2)


def antenna(c,side,length,sweep):
    # Thin whip and a broad colored scale at its base.
    s=side
    C(c,[(0,0),(-5,-4),(-5,-14),(0,-21),
         (6,-17),(8,-10),(5,-3),(3,1),(1,1),(0,0)],ORANGE,INK,1.3)
    c.line([(1,-4),(2,-14)],CREAM,1.3)
    pts=bezier((0,-15),(s*(8+sweep),-length*.42),(s*(22+sweep),-length*.74),(s*(31+sweep),-length),n=20)
    c.line(pts,INK,2.6);c.line(pts,GOLD,1.3)


def foot(c,yaw,side,far):
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw))
    x=9*f+side*3*co
    col=RUST if far else ORANGE
    c.poly([(-4,-6),(4,-6),(5,0),(x+5,3),(x+8,5),(x+3,6),(-5,4),(-5,-1)],col,INK,1.5)
    c.line([(-2,-2),(x+2,3),(x+5,4)],GOLD,1.2)


def _angle(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))-90


def _segment(c,name,a,b,kind,far):
    length=max(2,round(math.dist(a,b)))
    with c.part(name,key=(kind,length,far),at=a,degrees=_angle(a,b)):
        armor(c,length,kind,far)


def _draw_arm(c,p,side,yaw,far):
    proj,_=camera(yaw); a,b,d=map(proj,arm_chain(p,side))
    name=f'arm_{side:+d}'
    _segment(c,name+'_upper',a,b,'upper',far)
    _segment(c,name+'_fore',b,d,'fore',far)
    # The palm follows the actual wrist position. The guard fists point up;
    # the striking glove rotates toward the target with the forearm.
    ang=_angle(b,d)
    with c.part(name+'_glove',key=('glove',yaw,side,far),at=d,degrees=ang):
        glove(c,yaw,side,far)


def _draw_leg(c,p,side,j,yaw,far):
    proj,_=camera(yaw); a,b,d=map(proj,leg_chain(p,side,j))
    name=f'leg_{side:+d}_{j}'
    _segment(c,name+'_upper',a,b,'thigh',far)
    _segment(c,name+'_lower',b,d,'shin',far)
    with c.part(name+'_foot',key=('foot',yaw,side,far),at=d):foot(c,yaw,side,far)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__]); proj,depth=camera(yaw)
    # Draw the abdominal chain behind the chest. Each plate has a separate
    # pivot at the start of its link.
    points=abdomen_chain(p); projected=list(map(proj,points))
    a,b=projected[-2:]
    with c.part('tail_fan',key=('fan',yaw),at=b,degrees=_angle(a,b)):tail_fan(c,yaw)
    for j in reversed(range(5)):
        a,b=projected[j:j+2]; length=max(3,round(math.dist(a,b)))
        with c.part(f'abdomen_{j}',key=('abdomen',j,length,yaw),at=a,degrees=_angle(a,b)):
            abdominal_plate(c,j,length,yaw)
    # Sort the two sides by their shoulder sockets in camera depth. The
    # visible shoulders and hips must be in front of the carapace.
    sides=sorted((-1,1),key=lambda s:depth(arm_chain(p,s)[0]))
    far,near=sides
    for j in reversed(range(3)):_draw_leg(c,p,far,j,yaw,True)
    _draw_arm(c,p,far,yaw,True)
    center=proj(body_point(p,0,0,0)); tilt=math.sin(math.radians(yaw))*p.lean
    with c.part('thorax',key=('thorax',yaw),at=center,degrees=tilt):torso(c,yaw)
    for j in reversed(range(3)):_draw_leg(c,p,near,j,yaw,False)
    h=proj(body_point(p,0,-51,7))
    # Separate, rooted antennae and stalks follow the head pitch.
    for s in sides:
        a=proj(body_point(p,s*15,-66,9)); b=proj(body_point(p,s*(23+2*p.eye),-93-5*p.eye-(5 if s!=p.lead_side else 0),12+3*p.eye+(10 if s!=p.lead_side else 0)))
        length=max(3,round(math.dist(a,b)))
        with c.part(f'antenna_{s:+d}',key=('antenna',s,yaw),at=proj(body_point(p,s*13,-65,15)),degrees=tilt+math.sin(math.radians(yaw))*26):
            antenna(c,s,61+5*(s>0),int(12*math.sin(math.radians(yaw))))
        with c.part(f'eye_{s:+d}',key=('eye',length,round(p.eye,1),s==far),at=a,degrees=_angle(a,b)):
            eye(c,length,round(p.eye,1),s==far)
    with c.part('head',key=('head',yaw),at=h,degrees=tilt):head(c,yaw)
    _draw_arm(c,p,near,yaw,False)
    return c.finish(ground_lock=not p.swim)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    # Keep the lead punch on the near side in both facings.
    p=pose(base,i,n)
    if left:p=replace(p,punch_side=-p.punch_side,lead_side=-p.lead_side)
    return view_frame(p,yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Mantis Shrimp','Multileg','Standard','Medium','Walk',
    ['aquatic','crustacean','boxer'], 'A peacock mantis shrimp boxer with padded gloves, stalked compound eyes, and a segmented shell. It guards, lunges and punches.')
ACTOR_METADATA['tags']=['enemy','aquatic']
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}
TRACK_PARENTS={'head':'thorax','tail_fan':'abdomen_4',
               **{f'abdomen_{j}':'thorax' if j==0 else f'abdomen_{j-1}' for j in range(5)}}
for s in (-1,1):
    a=f'arm_{s:+d}'
    TRACK_PARENTS.update({a+'_upper':'thorax',a+'_fore':a+'_upper',a+'_glove':a+'_fore',
                          f'eye_{s:+d}':'head',f'antenna_{s:+d}':'head'})
    for j in range(3):
        l=f'leg_{s:+d}_{j}'
        TRACK_PARENTS.update({l+'_upper':'thorax' if j==0 else f'abdomen_{j-1}',l+'_lower':l+'_upper',l+'_foot':l+'_lower'})


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
