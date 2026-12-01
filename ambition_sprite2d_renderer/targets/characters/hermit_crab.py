"""The Hermit Crab, a reclusive coastal pilgrim.

Draw a crab with an upright chest that comes out of a borrowed gastropod
shell. The shell, limbs, clothing, face and walking stick have separate
tracks. Solve limb joints in body space before projection. The large claw
and the staff stay on their anatomical sides as the character turns.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

import numpy as np

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from ...authoring.common_draw import draw_curve as curve
from ...authoring.rig import frame_phase as phase, rotate_point as rot, smoothstep as smooth
from ...core.curves import bezier
from ...authoring.part_scene import PartScene
from . import _art_cast_kit as K

TARGET_NAME = 'hermit_crab'
FRAME_SIZE = (320, 288)
CX, GROUND = 160., 251.
BODY_BOX = (126, 69, 194, 252)
TURN_YAWS = (-90, -45, 0, 45, 90)
ARM_LENGTHS = (31., 34.)
LEG_LENGTHS = (28., 40.)
STAFF_SIDE = -1
BASE_ROWS = [('idle', 6, 150), ('walk', 10, 100), ('turnaround', 5, 100),
             ('talk', 8, 115), ('gesture', 8, 110), ('think', 6, 180),
             ('notice', 4, 100), ('windup', 4, 100), ('attack_side', 10, 100),
             ('hit', 4, 95), ('death', 7, 120), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'talk', 'think'}

INK = '#302722'
RUST = '#ad5944'
RED = '#d17c59'
RED_LIGHT = '#eaa780'
RED_DARK = '#7d453d'
JOINT = '#684238'
HORN = '#5d3f31'
SHELL = '#bc9367'
SHELL_LIGHT = '#e1c29a'
SHELL_DARK = '#8f6950'
SHELL_EDGE = '#6f5140'
CREAM = '#f3d8af'
CLOTH = '#67796b'
CLOTH_DARK = '#45574d'
CLOTH_LIGHT = '#899381'
LINEN = '#c9b79b'
ROPE = '#bba47c'
BEARD = '#e2d4bb'
BEARD_DARK = '#a69c88'
WOOD = '#8e6541'
GOLD = '#cba06b'


@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    lean: float = 0.
    gait: float = 0.
    stride: float = 0.
    gesture: float = 0.
    reach: float = 0.
    eye: float = 0.
    mouth: int = 0
    blink: bool = False
    slump: float = 0.


def attack_pose(ms):
    if ms < 400:
        k = smooth(ms/400)
        return Pose(bob=4*k, lean=-8*k, reach=-k, eye=k)
    if ms < 600:
        k = smooth((ms-400)/200)
        return Pose(bob=4-7*k, lean=-8+21*k, reach=-1+2*k, eye=1, mouth=1)
    k = 1-smooth((ms-600)/400)
    return Pose(bob=-3*k, lean=13*k, reach=k, eye=k)


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); q=math.tau*t
    if row=='idle':return Pose(bob=1.2*math.sin(q),blink=i==n-2)
    if row=='walk':return Pose(bob=1.7*math.cos(2*q),lean=5,gait=t,stride=1)
    if row=='turnaround':return Pose()
    if row=='talk':return Pose(bob=1.5*math.sin(q),gesture=.35+.2*math.sin(q),mouth=(0,1,2,1,0,2,1,0)[i%8],eye=.15)
    if row=='gesture':
        k=math.sin(math.pi*t);return Pose(gesture=k,eye=.5*k,mouth=int(k>.4))
    if row=='think':return Pose(bob=1.0*math.sin(q),lean=-3,gesture=.55,eye=-.5,blink=i==n-2)
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(bob=-4*k,lean=-7*k,eye=k,mouth=int(k>.5))
    if row in ('windup','attack_side'):return attack_pose(i*100)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(bob=5*k,lean=-14*k,eye=-k,blink=True)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=31*k,lean=20*k,slump=k,blink=True,eye=-1)
    raise ValueError(row)


def camera(yaw):
    a=math.radians(yaw); f,co=math.sin(a),math.cos(a)
    return (lambda p:(CX+p[0]*co+p[2]*f,p[1]),lambda p:p[2]*co-p[0]*f)


def body_point(p,u,y,z):
    z,y=rot((z,y),p.lean)
    return (u,GROUND-73+p.bob+y,z)


def chain(root,target,lengths,pole):
    """Use the shared two-bone solver in the plane of the joint."""
    root=np.asarray(root,dtype=float); d=np.asarray(target)-root
    length=float(np.linalg.norm(d)); axis=d/max(length,1e-8)
    pole=np.asarray(pole,dtype=float); across=pole-axis*np.dot(axis,pole)
    across=across/np.linalg.norm(across)
    joint,tip=two_bone_ik_points((0.,0.),(length,0.),*lengths,-1.,
                                 fold_margin=.5,extension_margin=.5)
    def lift(q):return tuple(root+q[0]*axis+q[1]*across)
    return tuple(root),lift(joint),lift(tip)


def arm_chain(p,side):
    # Seat the shoulders slightly wider and lower on the mantle opening so the
    # upper arms feel planted rather than pasted on the chest.
    root=body_point(p,side*24,-35,12+2*(1 if side>0 else -1))
    if side==STAFF_SIDE:
        u,_,z=body_point(p,side*47,-16,40+11*p.stride*math.cos(math.tau*p.gait))
        target=(u,GROUND-96-5*p.stride*max(0.,math.sin(math.tau*p.gait)),z)
    else:
        positive=max(0,p.reach); negative=max(0,-p.reach)
        target=body_point(p,side*(39-14*positive+6*p.gesture),
                          -15-30*p.gesture-8*negative,
                          28+45*positive-15*negative+10*p.gesture)
    return chain(root,target,ARM_LENGTHS,(side*.9,1.,-.45))


def leg_chain(p,side,j):
    # Stagger the front and rear sockets so the walking legs wrap around the
    # lower robe instead of all emerging from the same flat strip.
    root=body_point(p,side*(24+2*j),5+4*j,-2-29*j)
    q=math.tau*(p.gait+.5*(side>0)+.5*j)
    foot=(side*(49+5*j-11*p.slump),GROUND-3-8*p.stride*max(0,math.sin(q)),
          18-45*j+14*p.stride*math.cos(q))
    return chain(root,foot,LEG_LENGTHS,(side*.9,-1.,.24 if j==0 else -.28))


def C(c,pts,fill,edge=INK,w=1.9):curve(c,pts,fill,edge,w)


def shell(c,yaw):
    """A gastropod shell with a broad body whorl and a tapered spire."""
    # The profile shows the shell axis along the forward direction. In the
    # front view the aperture is wider and the spire recedes behind it.
    a=math.radians(yaw); f=math.sin(a); co=math.cos(a)
    sign=1 if yaw>=0 else -1; q=abs(f)
    def P(x,y):return (sign*x*(.76+.24*q)+6*co,y)
    def B(pts,fill,edge=INK,w=1.9):C(c,[P(x,y) for x,y in pts],fill,edge,w)
    def L(pts,col,w=1.2):c.line([P(x,y) for x,y in pts],col,w)
    B([(30,48),(-5,66),(-59,43),(-65,9),(-74,-18),(-55,-47),(-43,-52),
       (-38,-62),(-29,-69),(-26,-69),(-32,-80),(-18,-89),(-19,-99),
       (-9,-94),(-10,-84),(-5,-78),(6,-72),(1,-65),(13,-58),
       (26,-53),(39,-36),(45,-16),(65,11),(55,34),(30,48)],SHELL,INK,2.5)
    # Body whorl, shadow along the underside, and the pale aperture lip.
    B([(-60,8),(-52,29),(-30,45),(-3,47),(15,49),(38,35),(46,20),
       (49,35),(43,44),(30,48),(-5,66),(-53,46),(-60,8)],SHELL_DARK,None)
    B([(-57,-15),(-52,-39),(-23,-54),(-1,-51),(22,-46),(39,-27),(39,-12),
       (26,-35),(5,-42),(-16,-40),(-35,-39),(-48,-29),(-57,-15)],SHELL_LIGHT,None)
    # The spire and suture are continuous with the large whorl, rather than
    # a stack of concentric ovals. The opposite side has no copied spiral.
    for pts in [[(-28,-82),(-22,-85),(-13,-84),(-10,-81)],
                [(-26,-70),(-19,-77),(-5,-76),(-1,-69)],
                [(-42,-53),(-28,-62),(-2,-63),(13,-57)],
                [(-53,-34),(-34,-48),(-12,-51),(6,-42)]]:
        L(bezier(*pts),SHELL_EDGE,1.7)
    if yaw>=0:
        pts=[]
        for i in range(110):
            t=i/109; th=.24+math.tau*1.62*t; r=1.0-.91*t
            pts.append((-7+49*r*math.cos(th),-5+46*r*math.sin(th)))
        L(pts,SHELL_EDGE,2.6);L([(x-.8,y-1.5) for x,y in pts],SHELL_LIGHT,1.2)
    else:
        for pts in [[(-55,-9),(-37,-35),(-14,-38),(13,-32)],
                    [(-60,7),(-41,-20),(-4,-30),(25,-14)],
                    [(-54,28),(-28,7),(5,-9),(35,5)]]:
            L(bezier(*pts),SHELL_EDGE,1.6)
    # Growth bands and chipped outer lip.
    for x,y in [(-47,12),(-38,-22),(-24,31),(-18,-38),(9,39),(24,-18)]:
        L(bezier((x-5,y-3),(x-1,y-1),(x+2,y+1),(x+5,y+5)),SHELL_DARK,1.3)
    B([(37,-18),(47,-13),(56,1),(54,17),(52,33),(44,41),(34,43),
       (31,38),(39,27),(41,15),(42,5),(37,-4),(37,-18)],CREAM,SHELL_EDGE,1.9)
    # Growth ridges follow the outer curvature of the body whorl.
    for pts in [[(-61,-7),(-58,-26),(-45,-34),(-37,-36)],
                [(-57,17),(-54,32),(-40,41),(-28,43)],
                [(-22,43),(-8,51),(15,50),(29,42)]]:
        L(bezier(*pts),SHELL_LIGHT,2.0)
    # Tiny chips and shell freckles, limited to the broad whorl.
    for x,y,r in [(-41,17,2.2),(-31,22,1.4),(-40,30,1),(-21,-35,1.8),(-18,-29,1.1),(12,31,1.4)]:
        c.disk(P(x,y),r,SHELL_DARK,None)


def cloth(c,yaw):
    """Patched wool mantle, belted at the opening of the shell."""
    f=math.sin(math.radians(yaw)); co=math.cos(math.radians(yaw)); q=abs(f)
    s=1 if yaw>=0 else -1
    def P(x,y):return (s*x*(1-.23*q)+8*q*s,y)
    def B(pts,col,edge=INK,w=1.8):C(c,[P(x,y) for x,y in pts],col,edge,w)
    def L(pts,col,w=1.2):c.line([P(x,y) for x,y in pts],col,w)
    B([(-20,-53),(-39,-47),(-44,-27),(-36,-11),(-32,0),(-33,19),(-40,32),
       (-29,29),(-20,40),(-7,35),(4,39),(9,30),(19,36),(32,35),(31,23),(35,14),
       (28,1),(38,-9),(38,-27),(34,-46),(15,-52),(-3,-55),(-10,-56),(-15,-55),(-20,-53)],CLOTH,INK,2.3)
    B([(-27,-40),(-38,-23),(-29,-14),(-19,-7),(-22,12),(-31,26),(-34,30),
       (-23,27),(-20,37),(-7,34),(-16,20),(-9,4),(-11,-11),(-19,-25),(-23,-31),(-27,-40)],CLOTH_DARK,None)
    B([(17,-45),(29,-39),(30,-26),(27,-15),(16,-6),(19,18),(27,29),
       (17,24),(11,10),(8,-6),(9,-19),(17,-30),(17,-45)],CLOTH_LIGHT,None)
    # The rough linen lapels frame the chest rather than covering its face.
    B([(-22,-48),(-15,-49),(-7,-44),(-3,-36),(-6,-26),(-7,-18),(-4,-7),
       (-14,-16),(-20,-28),(-25,-36),(-28,-42),(-26,-47),(-22,-48)],LINEN,INK,1.3)
    B([(15,-46),(24,-45),(25,-40),(22,-34),(17,-27),(12,-17),(5,-13),
       (10,-27),(7,-35),(9,-40),(10,-44),(12,-46),(15,-46)],LINEN,INK,1.3)
    L(bezier((-28,-6),(-9,-3),(14,-2),(30,-9)),ROPE,4.7)
    L(bezier((-28,-7),(-9,-4),(14,-3),(30,-10)),INK,.9)
    c.oval(P(-4,-4),4,4,ROPE,INK,1.2)
    L([(-6,-1),(-9,7),(-7,17)],ROPE,2.3)
    L([(-2,-1),(2,7),(0,16)],ROPE,2.3)
    # Sewn patch and visible stitch holes, not texture noise.
    patch=[P(x,y) for x,y in [(12,12),(24,13),(23,25),(11,23)]]
    c.poly(patch,'#a29c7c',CLOTH_DARK,1.2)
    for x,y in [(14,14),(18,14),(22,15),(13,20),(21,22)]:L([(x-1,y-1),(x+1,y+1)],CLOTH_DARK,1.1)
    L([(-33,25),(-26,25),(-21,30),(-13,30),(-7,32)],LINEN,1.7)
    L([(16,31),(22,31),(29,28)],LINEN,1.5)
    for pts in [[(-23,3),(-22,13),(-27,22),(-26,27)],[(5,2),(9,9),(7,21),(10,29)]]:
        L(bezier(*pts),CLOTH_DARK,1.35)


def hood(c,yaw):
    f=math.sin(math.radians(yaw)); q=abs(f); s=1 if yaw>=0 else -1
    def P(x,y):return (s*x*(1-.19*q),y)
    def B(pts,col,edge=INK,w=1.8):C(c,[P(x,y) for x,y in pts],col,edge,w)
    # Deep folded hood around the back of the head. Keep the eyes outside.
    B([(-32,20),(-47,8),(-46,-16),(-34,-30),(-20,-47),(-5,-44),(4,-40),
       (19,-40),(33,-30),(39,-14),(44,1),(36,15),(23,26),
       (10,31),(-19,31),(-32,20)],CLOTH_DARK,INK,2.2)
    B([(-36,12),(-40,-9),(-33,-25),(-21,-33),(-14,-40),(-6,-39),(2,-37),
       (-3,-32),(-22,-31),(-26,-16),(-37,1),(-29,11),(-24,19),
       (-27,21),(-31,18),(-36,12)],CLOTH_LIGHT,None)
    B([(-32,5),(-27,-23),(-9,-32),(8,-28),(24,-26),(34,-15),(33,4),
       (30,18),(15,24),(-1,25),(-17,26),(-28,19),(-32,5)],'#393b34',INK,1.7)


def profile_face(c,yaw,mouth):
    """Draw the lateral carapace and mouthparts from the side."""
    s=1 if yaw>0 else -1
    def P(x,y):return (s*x,y)
    def B(pts,col,edge=INK,w=1.6):C(c,[P(x,y) for x,y in pts],col,edge,w)
    def L(pts,col,w=1.2):c.line([P(x,y) for x,y in pts],col,w)
    B([(-24,3),(-34,-16),(-19,-30),(-5,-29),(11,-34),(23,-24),(30,-14),
       (35,-9),(39,-2),(35,6),(34,15),(21,19),(8,21),(-6,24),(-20,15),(-24,3)],RED,INK,2.1)
    B([(-20,-7),(-18,-19),(-8,-25),(1,-25),(13,-27),(22,-20),(26,-13),
       (12,-19),(7,-14),(1,-12),(-6,-12),(-11,-8),(-20,-7)],RED_LIGHT,None)
    B([(-22,1),(-15,-2),(-6,1),(-1,6),(3,12),(-1,20),(-10,17),
       (-18,15),(-23,7),(-22,1)],RUST,None)
    L(bezier((-17,0),(-10,-6),(0,-8),(7,-3)),RED_DARK,1.35)
    L(bezier((20,-12),(28,-10),(31,-6),(30,-3)),RED_DARK,1.1)
    for x,y in [(-8,4),(-12,7),(0,5),(19,-1)]:c.disk(P(x,y),1.15,RED_DARK,None)
    # The lower mouth remains visible below the pale maxillipeds.
    c.oval(P(26,12),8,3+2*mouth,RED_DARK,INK,1.2)
    if mouth:c.oval(P(28,13),4.7,2.2,'#5c3028',None)
    B([(-9,10),(-18,16),(-14,31),(-10,37),(-7,44),(-1,48),(3,47),
       (7,55),(15,55),(16,47),(25,39),(29,27),(27,18),(27,10),(16,10),(8,15),
       (1,14),(-3,9),(-9,10)],BEARD_DARK,INK,1.6)
    for x,y,tip in [(-8,17,36),(0,19,44),(9,18,50),(17,17,42),(23,16,29)]:
        B([(x-4,y),(x-8,y+8),(x-4,tip-8),(x+1,tip),
           (x+5,tip-7),(x+6,y+8),(x+3,y),(x+1,y-2),(x-2,y-2),(x-4,y)],BEARD,None)
        L(bezier((x-1,y+4),(x-2,y+11),(x+2,tip-8),(x+1,tip-4)),BEARD_DARK,1.)
    # One broad moustache on the visible side; a shorter tuft on the far lip.
    B([(28,5),(34,-1),(38,7),(39,10),(42,13),(39,19),(34,20),
       (32,15),(30,14),(28,12),(25,11),(25,7),(28,5)],BEARD,INK,1.3)
    B([(28,5),(21,-1),(15,5),(10,8),(1,12),(-6,11),(-10,5),
       (-12,18),(3,24),(13,20),(23,17),(25,11),(28,5)],BEARD,INK,1.3)
    L(bezier((-7,14),(4,17),(15,9),(23,9)),BEARD_DARK,1.)


def face(c,yaw,mouth):
    """The exposed crab face, cheek plates, moustache and beard."""
    if abs(yaw)==90:
        profile_face(c,yaw,mouth)
        return
    q=abs(math.sin(math.radians(yaw))); s=1 if yaw>=0 else -1
    def P(x,y):return (s*(x*(1-.18*q) + 9*q + (4*q if x>0 else -2*q)),y)
    def B(pts,col,edge=INK,w=1.6):C(c,[P(x,y) for x,y in pts],col,edge,w)
    def L(pts,col,w=1.2):c.line([P(x,y) for x,y in pts],col,w)
    B([(-26,-7),(-32,-20),(-20,-30),(-4,-26),(7,-29),(24,-23),(29,-11),
       (36,2),(25,18),(12,21),(1,26),(-18,20),(-24,12),(-31,8),(-31,0),(-26,-7)],RED,INK,2.1)
    B([(-23,-8),(-20,-19),(-9,-23),(3,-21),(15,-23),(22,-15),(22,-11),
       (12,-15),(7,-11),(0,-11),(-11,-13),(-16,-7),(-23,-8)],RED_LIGHT,None)
    B([(-26,4),(-16,5),(-12,11),(-10,18),(-21,18),(-29,11),(-26,4)],RUST,None)
    B([(16,2),(26,0),(30,3),(26,11),(22,17),(18,17),(10,18),
       (9,12),(15,8),(16,2)],RUST,None)
    # A prominent downward mouth line sits between the mouthparts.
    c.oval(P(2,8),9,3.3+2*mouth,RED_DARK,INK,1.2)
    if mouth:c.oval(P(2,10),5,1.8,'#5c3028',None)
    # Beard locks have unequal lengths and a common root under the mouth.
    # Draw the large mass first and cut it into curved tapered locks.
    B([(-19,12),(-28,23),(-18,28),(-17,38),(-12,43),(-10,49),(-5,48),
       (-6,54),(5,57),(7,51),(14,50),(15,42),(18,39),(24,32),(25,20),(17,13),
       (10,13),(6,16),(0,17),(-6,17),(-13,11),(-19,12)],BEARD_DARK,INK,1.6)
    for x,y,tip in [(-16,18,38),(-8,19,46),(0,18,53),(8,18,46),(16,17,34)]:
        B([(x-5,y),(x-9,y+9),(x-6,tip-9),(x-2,tip),
           (x+4,tip-8),(x+6,y+8),(x+3,y),(x+1,y-2),(x-2,y-2),(x-5,y)],BEARD,None)
        L(bezier((x-1,y+4),(x-2,y+12),(x+1,tip-8),(x,tip-4)),BEARD_DARK,1.)
    # The pale maxilliped tufts form an elderly moustache without obscuring
    # the mouth. Each curls away from its root.
    B([(1,6),(-8,1),(-11,4),(-18,6),(-25,10),(-29,8),(-30,5),
       (-33,18),(-18,22),(-10,17),(-4,15),(-2,11),(1,6)],BEARD,INK,1.3)
    B([(3,6),(11,0),(18,5),(21,8),(28,12),(32,10),(33,6),
       (35,18),(22,22),(13,18),(8,15),(6,11),(3,6)],BEARD,INK,1.3)
    L(bezier((-27,13),(-16,16),(-12,8),(-5,9)),BEARD_DARK,1.)
    L(bezier((8,9),(16,10),(21,17),(29,13)),BEARD_DARK,1.)
    L(bezier((-24,-8),(-24,-5),(-21,-4),(-18,-3)),RED_DARK,1.1)
    L(bezier((21,-8),(23,-6),(24,-3),(22,-1)),RED_DARK,1.1)
    for x,y in [(-18,-1),(16,-3),(-14,1),(20,0)]:c.disk(P(x,y),1.2,RED_DARK,None)


def eye_stalk(c,length,far,blink,eye):
    col=RUST if far else RED
    # Stalk along local +y, with a broad eye bulb at its tip.
    C(c,[(-5,-3),(-7,4),(-5,length*.5),(-5,length),
         (-4,length+3),(5,length+3),(6,length),(7,length*.5),(6,3),(5,-3),
         (2,-5),(-3,-5),(-5,-3)],col,INK,1.4)
    c.line([(-2,1),(-2,length-2)],RED_LIGHT,1.7)
    c.oval((0,length),10.5,9.,col,INK,1.6)
    c.oval((0,length+1),8.2,6.7,'#f3dfb1',INK,1.1)
    if blink:
        c.oval((0,length+1),8.0,6.5,col,None)
        c.line([(-6,length+1),(0,length+3),(6,length+1)],INK,1.5)
    else:
        c.oval((1.1,length+1),4.8,5.0,'#896345',INK,.9)
        c.oval((1.1,length+1),2.5,3.7,'#282721',None)
        c.disk((-.1,length+3),1.3,'#f9f1d9',None)
        # The aged lid follows the bulb, and leaves the eye visible.
        c.poly([(-8,length-2-eye),(0,length-4-eye),(8,length-2-eye),(7,length-5),(0,length-7),(-7,length-5)],RED_DARK,None)
    # A bushy brow on the top (local distal) side of the eye.
    c.poly([(-10,length+5),(-9,length+9),(-4,length+10),(0,length+8),(4,length+11),(9,length+8),(10,length+5),(2,length+6),(-3,length+6)],BEARD,INK,1.)


def segment(c,length,kind,far):
    """Open-ended chitin sections overlap at dark articulated joints."""
    r={'upper':9,'fore':7,'thigh':8,'shin':6}[kind]; tip=r*.63
    color=RUST if far else RED; shade=RED_DARK if far else RUST
    if kind=='upper':
        C(c,[(-r,-5),(-r-4,3),(-r-1,length*.6),(-tip,length+4),
             (-3,length+7),(3,length+7),(tip,length+4),(r+1,length*.5),(r+4,4),(r,-5),
             (r,-9),(-r,-9),(-r,-5)],CLOTH_DARK if far else CLOTH,INK,1.8)
        c.line([(-r+2,4),(-r+4,length*.54),(-tip+1,length-1)],CLOTH_LIGHT,1.6)
        c.line([(-tip-1,length-3),(tip+1,length-3)],LINEN,3.5)
        return
    C(c,[(-r,-4),(-r-2,3),(-r,length*.5),(-tip,length+3),(-2,length+6),
         (2,length+6),(tip,length+3),(r,length*.5),(r+2,4),(r,-4),
         (r*.5,-7),(-r*.5,-7),(-r,-4)],color,INK,1.7)
    C(c,[(-r+2,0),(-r+1,length*.35),(-tip,length*.72),(-tip+1,length),
         (-2,length*.62),(-r+5,length*.3),(-r+5,1),(-r+5,-2),(-r+3,-2),(-r+2,0)],RED_LIGHT if not far else RED,None)
    c.line([(r-2,2),(r-2,length*.42),(tip-1,length-2)],shade,2.)
    c.line([(-tip,length-4),(tip,length-4)],JOINT,1.3)


def claw(c,big,opening,far,side):
    """Palm and pincers, with a small gap for the staff grip."""
    scale=1. if big else .72; s=1 if side>0 else -1
    color=RUST if far else RED
    def P(x,y):return (s*x*scale,y*scale)
    def B(pts,col,ed=INK,w=1.7):C(c,[P(x,y) for x,y in pts],col,ed,w)
    B([(-7,-8),(-14,-3),(-19,11),(-15,24),(-13,31),(-8,36),(0,35),
       (8,35),(15,29),(16,19),(19,9),(15,-4),(8,-8),(4,-11),(-4,-11),(-7,-8)],color,INK,2.)
    B([(-13,4),(-12,0),(-6,-2),(0,1),(2,5),(-2,13),(-9,14),(-13,13),(-15,9),(-13,4)],RED_LIGHT,None)
    # Fixed finger and jointed dactyl. Both are real curved pincers.
    B([(-14,22),(-23,36),(-20,50),(-5,55),(-2,54),(5,50),(5,46),
       (-2,48),(-7,44),(-6,37),(-4,30),(-8,24),(-14,22)],color,INK,1.9)
    gap=8*opening
    B([(10,22),(20,24),(24+gap,35),(20+gap,43),
       (14+gap,48),(8+gap,51),(3+gap,48),(10+gap,42),(11+gap,37),(5,32),
       (3,29),(6,24),(10,22)],color,INK,1.9)
    c.line([P(-13,27),P(-17,37),P(-14,44)],RED_LIGHT,1.6)
    c.line([P(11,28),P(17+gap,34),P(16+gap,40)],RED_LIGHT,1.6)
    c.oval(P(10,25),3.5*scale,3.5*scale,RED_DARK,INK,1.1)
    c.line([P(-8,-4),P(1,-6),P(9,-3)],RED_DARK,1.3)


def staff(c,length,angle):
    """Weathered driftwood, wrapped grip and a small hanging shell charm."""
    # Local pivot is in the claw. The stick extends below the grip.
    def P(x,y):return rot((x,y),angle)
    def B(pts,col,ed=INK,w=1.5):C(c,[P(x,y) for x,y in pts],col,ed,w)
    B([(-3,length),(-5,length-21),(-4,-10),(-5,-40),(-5,-60),(-8,-79),(-15,-85),
       (-22,-91),(-14,-104),(-2,-104),(4,-105),(7,-96),(3,-92),
       (0,-97),(-5,-97),(-8,-92),(-11,-86),(-1,-81),(1,-70),
       (4,-45),(4,0),(4,length),(2,length+2),(-2,length+2),(-3,length)],WOOD,INK,1.8)
    c.line([P(-2,length-2),P(-2,-17),P(-3,-54),P(-4,-76),P(-12,-87),P(-11,-94)],GOLD,1.5)
    for y in range(-8,10,4):c.line([P(-4,y),P(4,y+2)],ROPE,2.8)
    c.line([P(-12,-85),P(-17,-70)],ROPE,1.4)
    c.oval(P(-17,-65),4,6,CREAM,INK,1.1,angle)
    c.line([P(-19,-67),P(-17,-64),P(-15,-67)],SHELL_DARK,.9)


def _angle(a,b):return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))-90


def _segment(c,name,a,b,kind,far):
    length=max(2,round(math.dist(a,b)))
    with c.part(name,key=('segment',length,kind,far),at=a,degrees=_angle(a,b)):
        segment(c,length,kind,far)


def _leg(c,p,side,j,yaw,far):
    proj,_=camera(yaw); a,b,d=map(proj,leg_chain(p,side,j))
    name=f'leg_{side:+d}_{j}'
    _segment(c,name+'_upper',a,b,'thigh',far)
    _segment(c,name+'_lower',b,d,'shin',far)
    # A dark tapered dactyl points forward and down at the floor.
    with c.part(name+'_tip',key=('tip',far),at=d,degrees=_angle(b,d)):
        C(c,[(-4,-6),(-6,1),(-3,6),(0,7),(3,5),(5,0),(4,-6),
             (2,-8),(-2,-8),(-4,-6)],HORN,INK,1.2)


def _arm(c,p,side,yaw,far):
    proj,_=camera(yaw); a,b,d=map(proj,arm_chain(p,side))
    name=f'arm_{side:+d}'; _segment(c,name+'_upper',a,b,'upper',far)
    _segment(c,name+'_fore',b,d,'fore',far)
    # The free claw follows the forearm. The other one grips its cane.
    ang=_angle(b,d)
    if side==STAFF_SIDE:
        # Point the gripping claw out from its anatomical side and forward.
        # Use the same local grip point for the staff in all directions.
        f,co=math.sin(math.radians(yaw)),math.cos(math.radians(yaw))
        dx=30*f-50*co
        if abs(dx)<9:dx=9 if dx>=0 else -9
        ang=-90 if dx>0 else 90
        gx,gy=rot((0.,27.),ang)
        grip=(d[0]+gx,d[1]+gy)
        tilt=4*math.sin(math.tau*p.gait)*p.stride+(12 if dx<0 else -12)*p.slump
        length=91
        with c.part('staff',key=('staff',length,round(tilt,1)),at=grip):staff(c,length,round(tilt,1))
    else:
        ang-=p.gesture*18*(1 if yaw>=0 else -1)
    opening=round(.28+.55*p.gesture+.4*max(0,-p.reach)-.20*max(0,p.reach),1) if side!=STAFF_SIDE else .28
    with c.part(name+'_claw',key=('claw',side,far,opening),at=d,degrees=ang):
        claw(c,side!=STAFF_SIDE,opening,far,side)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__]); proj,depth=camera(yaw)
    tilt=math.sin(math.radians(yaw))*p.lean
    # Shell stays behind the chest. The torso grows out of the aperture.
    shell_root=proj(body_point(p,5,-19,-36))
    with c.part('shell',key=('shell',yaw),at=shell_root,degrees=tilt*.4):shell(c,yaw)
    # Depth-sort anatomical sides; never mirror the shell or the cane.
    far,near=sorted((-1,1),key=lambda s:depth(arm_chain(p,s)[0]))
    for j in (1,0):_leg(c,p,far,j,yaw,True)
    _arm(c,p,far,yaw,True)
    torso=proj(body_point(p,0,-10,8))
    with c.part('mantle',key=('cloth',yaw),at=torso,degrees=tilt):cloth(c,yaw)
    for j in (1,0):_leg(c,p,near,j,yaw,False)
    h=proj(body_point(p,0,-67,18))
    with c.part('hood',key=('hood',yaw),at=h,degrees=tilt):hood(c,yaw)
    with c.part('face',key=('face',yaw,p.mouth),at=h,degrees=tilt):face(c,yaw,p.mouth)
    # Eye stalks start wider apart on the carapace and cant outward a little,
    # which helps the head read in three-quarter views.
    for s in (far,near):
        root_x = s*15 + (2 if s==near else -1)
        root_z = 18 + (8 if s==near else -2)
        tip_x = s*22 + (3 if s==near else -2)
        tip_y = -107 - 4*p.eye - (3 if s==far else 0)
        tip_z = 26 + (10 if s==near else -6)
        a=proj(body_point(p,root_x,-81,root_z))
        b=proj(body_point(p,tip_x,tip_y,tip_z))
        length=max(4,round(math.dist(a,b)))
        with c.part(f'eye_{s:+d}',key=('eye',length,s==far,p.blink,round(p.eye,1)),at=a,degrees=_angle(a,b)):
            eye_stalk(c,length,s==far,p.blink,round(p.eye,1))
    _arm(c,p,near,yaw,False)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    return view_frame(pose(base,i,n),yaw)


ACTOR_METADATA=K.enemy_metadata(TARGET_NAME,'Hermit Crab','Multileg','Standard','Medium','Walk',
    ['aquatic','crustacean','hermit','wanderer'], 'A reclusive hermit crab with a patched mantle, a borrowed shell and a driftwood walking stick.')
ACTOR_METADATA['tags']=['story','npc','aquatic','hermit']
ACTOR_METADATA['brain']={'default_preset':'patrol_peaceful'}
ACTOR_METADATA['actions']={'default_preset':'peaceful'}
ACTOR_METADATA['capabilities']={'interactions':{'talk':True}}
ACTOR_METADATA['animation_bindings']['interaction.talk']={'animation':'talk','events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}
TRACK_PARENTS={'mantle':'shell','hood':'mantle','face':'hood','staff':f'arm_{STAFF_SIDE:+d}_claw'}
for side in (-1,1):
    a=f'arm_{side:+d}'
    TRACK_PARENTS.update({a+'_upper':'mantle',a+'_fore':a+'_upper',a+'_claw':a+'_fore',f'eye_{side:+d}':'face'})
    for j in (0,1):
        l=f'leg_{side:+d}_{j}'
        TRACK_PARENTS.update({l+'_upper':'mantle',l+'_lower':l+'_upper',l+'_tip':l+'_lower'})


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
