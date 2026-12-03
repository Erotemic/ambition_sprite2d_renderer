"""The mountain guard of the Epic of Gilgamesh, as a part-first chimera.

Human arms replace the scorpion's pedipalps. The eight walking legs and
segmented metasoma share their kinematics and armor construction with
Dangling Pointer, not its cursor, warning marker or software materials.
The human half uses the same local muscle/hand rig as the woodland centaurs.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene
from ...authoring import rigdoc
from ...authoring.rig import (add, sub, norm, rotate_point as rot, lerp_tuple as mix,
                              smooth_track as track, frame_phase as phase, smoothstep as smooth)
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._appliance_art import projection
from ._scorpion_parts import ArmorPalette, armored_segment, leg_joints, tail_chain
from ._woodland_parts import limb, hand, local
from . import _history_ancient_kit as H

TARGET_NAME = 'scorpion_man'
FRAME_SIZE = (320, 230)
CX, GROUND = 160., 207.
# The tail, extended feet and arm gestures are not the standing collision body.
BODY_BOX = (102, 46, 219, 208)
SIDE_YAW = 12.
TURN_YAWS = (168., 149., 130., 110., 90., 70., 50., 31., 12.)
# Match the existing catalog Slam, keeping the stinger in place through active.
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 550, 120, 600
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
BASE_ROWS = [('idle',8,105),('walk',12,60),('turnaround',9,50),
             ('notice',6,80),('windup',11,50),('attack_side',26,50),
             ('hit',6,60),('death',12,70),('death_idle',4,180)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','death_idle'}

INK = '#35231f'; DARK = '#633b28'; SHELL = '#a76738'; MID = '#ce9050'; RIDGE = '#efbc77'; FAR = '#805033'
ARMOR = ArmorPalette(INK, DARK, SHELL, MID, RIDGE, FAR)
SKIN = '#c98c61'; SKIN_LIGHT = '#e8b687'; SKIN_DARK = '#a66949'; SKIN_FAR = '#ad704d'
BEARD = '#302c40'; BEARD_LIGHT = '#5c526a'; BEARD_DARK = '#211f2d'
LAPIS = '#2d5187'; LAPIS_LIGHT = '#638bb7'; LAPIS_DARK = '#243450'
GOLD = '#e0a848'; GOLD_L = '#ffe0a0'; GOLD_D = '#99602a'
AMBER = '#e5a03a'
TAIL_LENGTHS = (29.,31.,33.,34.,34.,32.,28.,25.)
REST_ANGLES = (-146.,-120.,-98.,-65.,-18.,27.,75.,115.)
COCKED_ANGLES = (-154.,-133.,-102.,-76.,-40.,-5.,40.,80.)
STRIKE_ANGLES = (-91.,-74.,-50.,-24.,4.,40.,65.,83.)
DEAD_ANGLES = (-165.,-165.,-150.,-103.,-15.,26.,75.,130.)
LEG_XS = (-25.,-9.,8.,25.)
LEG_SPREADS = (-22.,-10.,10.,23.)
LEG_LENGTHS = (26.,30.)


@dataclass(frozen=True)
class Pose:
    gait: float = 0.
    stride: float = 0.
    notice: float = 0.
    load: float = 0.
    strike: float = 0.
    hurt: float = 0.
    dead: float = 0.
    fade: float = 1.


def attack_pose(ms):
    if ms < WINDUP_MS:
        u=ms/WINDUP_MS
        strike=smooth(max(0.,(u-.87)/.13))
        return Pose(load=track(u,[(0,0),(.35,.48),(.78,1),(1,1)])*(1-strike),strike=strike)
    if ms < WINDUP_MS+ACTIVE_MS:
        return Pose(strike=1.)
    u=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(strike=1.-smooth(u))


def pose(row,i,n):
    t=phase(i,n,row in LOOPS)
    if row=='idle': return Pose(gait=t)
    if row=='walk': return Pose(gait=t,stride=1.)
    if row=='turnaround': return Pose()
    if row=='notice': return Pose(notice=track(t,[(0,0),(.4,1),(1,.8)]))
    if row=='windup': return attack_pose(i*WINDUP_MS/n)
    if row=='attack_side':
        # The attack clip is a complete move, with the separate windup row
        # available to the generic enemy preview/AI animation bindings.
        return attack_pose(i*50)
    if row=='hit': return Pose(hurt=math.sin(math.pi*t))
    if row=='death': return Pose(dead=smooth(t),fade=1.-max(0.,t-.75)/.25)
    if row=='death_idle': return Pose(dead=1.,fade=0.)
    raise ValueError(row)


def body_origin(p,yaw):
    P=projection(yaw)
    depth_floor=max(P(x+spread,z,0)[1] for x,spread in zip(LEG_XS,LEG_SPREADS) for z in (-30.,30.))
    bob=-2.2*p.stride*abs(math.sin(math.tau*p.gait*2))+.6*math.sin(math.tau*p.gait)*(1-p.stride)
    return (CX,GROUND-36-depth_floor+bob+17*p.dead+2*p.load+2*p.hurt)


def transform(p,yaw):
    P=projection(yaw); origin=body_origin(p,yaw)
    return lambda x,z,y:add(origin,P(x,z,y))


def leg_geometry(i,side,p,yaw):
    P=projection(yaw)
    # Keep the authored knee branch when the foot crosses the hip during
    # a stride. Re-solving the bend sign every frame would flip the knee.
    bend=1. if P(LEG_SPREADS[i],side*(30.-13.),0.)[0]>=0 else -1.
    return leg_joints(i,side,p.gait,p.stride,p.dead,P,
        body_origin(p,yaw),body_origin(Pose(),yaw),xs=LEG_XS,spreads=LEG_SPREADS,
        hip_depth=13.,foot_depth=30.,hip_y=6.,foot_y=35.,lengths=LEG_LENGTHS,
        step_size=8.,lift_size=7.,bend=bend)


def draw_leg(c,i,side,p,yaw,far):
    a,b,d=leg_geometry(i,side,p,yaw); name=f'leg_{i}_{side:+d}'
    armored_segment(c,name+'_upper',a,b,4.0,2.9,'leg',ARMOR,far=far)
    armored_segment(c,name+'_lower',b,d,3.0,1.05,'leg',ARMOR,far=far)


def tail_geometry(p,yaw):
    angles=[]
    for k,(rest,cock,hit,dead) in enumerate(zip(REST_ANGLES,COCKED_ANGLES,STRIKE_ANGLES,DEAD_ANGLES)):
        a=rest+(cock-rest)*p.load
        a+=(hit-a)*p.strike
        a+=p.notice*(3+k)-p.hurt*(11-1.1*k)
        a+=2.4*math.sin(math.tau*p.gait-.48*k)*(1-p.load)*(1-p.strike)*(1-p.dead)
        a+=(dead-a)*smooth(p.dead/.8)
        angles.append(a)
    points=tail_chain((-39.,0.,-4.),TAIL_LENGTHS,angles)
    f=transform(p,yaw); P=projection(yaw)
    screen=[f(*q) for q in points]
    a=math.radians(angles[-1]); direction=P(math.cos(a),0.,math.sin(a))
    length=max(.001,norm(direction)); axis=(direction[0]/length,direction[1]/length)
    return points,screen,axis


def draw_tail(c,p,yaw,indices=None,stinger=True):
    _,pts,axis=tail_geometry(p,yaw)
    for i in reversed(range(len(pts)-1) if indices is None else indices):
        armored_segment(c,f'tail_{i}',pts[i],pts[i+1],9.2-i*.67,8.35-i*.68,'tail',ARMOR)
    if not stinger: return
    angle=math.degrees(math.atan2(-axis[0],axis[1]))
    # The bulb overlaps the final armor collar; the aculeus is a continuous
    # curved amber hook rather than the pointer's detached arrowhead.
    hot=p.load>.82 or p.strike>.7
    with c.part('stinger',at=pts[-1],degrees=angle,key=('stinger',hot)):
        if not c.cached:
            c.spline_polygon([(-5,-5),(-7,1),(-5,9),(1,12),(6,8),(7,2),(4,-5)],SHELL,INK,1.4,steps=9)
            c.oval((-2,1),3,4,MID,None,angle=-22)
            c.spline_polygon([(-2,8),(4,7),(8,11),(9,17),(6,23),(4,24),(5,18),(3,14),(-1,12)],AMBER if hot else GOLD_D,INK,1.25,steps=8)
            c.spline_line([(2,10),(6,13),(7,18)],GOLD_L if hot else MID,1.1,steps=8)


def hull(points):
    """Convex contour of projected ring samples (monotonic chain)."""
    def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    pts=sorted(set(points)); halves=[]
    for seq in (pts,pts[::-1]):
        h=[]
        for q in seq:
            while len(h)>1 and cross(h[-2],h[-1],q)<=0:h.pop()
            h.append(q)
        halves.extend(h[:-1])
    return halves


def carapace_plate(c,yaw,rx,rz,ry):
    """Rounded, overlapping chitin plate with broad matte highlight."""
    P=projection(yaw)
    rings=[[(x,rz*r*math.cos(j*math.tau/32),ry*r*math.sin(j*math.tau/32)) for j in range(32)]
           for x,r in ((-rx,.73),(-.46*rx,1.),(.33*rx,.98),(rx,.76))]
    c.poly(hull([P(*q) for ring in rings for q in ring]),SHELL,INK,1.45)
    # A single curved highlight, rather than outlining every projected facet.
    side=1 if math.cos(math.radians(yaw))>=0 else -1
    top=[P(x,z*side,y) for x,z,y in [(-rx*.78,rz*.17,-ry*.66),(-rx*.39,rz*.37,-ry*.9),
         (rx*.22,rz*.41,-ry*.88),(rx*.67,rz*.27,-ry*.68),(rx*.51,rz*.56,-ry*.61),
         (-rx*.24,rz*.73,-ry*.48),(-rx*.65,rz*.54,-ry*.43)]]
    c.spline_polygon(top,MID,None,0,steps=6)
    c.spline_line([P(-rx*.6,side*rz*.35,-ry*.81),P(0,side*rz*.41,-ry*.89),P(rx*.5,side*rz*.33,-ry*.74)],RIDGE,1.,steps=8)
    # Ventral lip belongs to the shell, not a ground shadow.
    c.spline_line([P(-rx*.76,side*rz*.70,ry*.2),P(0,side*rz*.88,ry*.44),P(rx*.73,side*rz*.69,ry*.25)],DARK,1.1,steps=8)


def draw_shell(c,p,yaw):
    f=transform(p,yaw)
    specs=[('abdomen',-26.,17.,14.5,13.),('plate_1',-15.,13.,16.8,14.),
           ('plate_2',-4.,13.,18.,14.),('plate_3',7.,13.,18.,14.),
           ('thorax',23.,19.,18.,15.)]
    for name,x,rx,rz,ry in specs:
        with c.part(name,at=f(x,0,-1),key=('carapace',yaw,rx,rz,ry)):
            if not c.cached:carapace_plate(c,yaw,rx,rz,ry)


def upper_geometry(p,yaw):
    f=transform(p,yaw); P=projection(yaw); co=math.cos(math.radians(yaw))
    pivot=f(24.,0.,-10.)
    pitch=(-10*p.load+17*p.strike-13*p.hurt+56*p.dead)*co
    # Upper half of the chimera pivots at its belt. Actual shoulders remain
    # separated in object-space depth as the animal turns.
    def T(x,z,y):return add(pivot,rot(P(x,z,y),pitch))
    return pivot,pitch,T


def torso(c,p,yaw,pivot,pitch):
    a=math.radians(yaw); co=math.cos(a); si=math.sin(a)
    w=math.hypot(13*co,20*si); waist=math.hypot(10*co,15*si)
    face=1 if co>=0 else -1
    with c.part('torso',at=pivot,degrees=pitch,key=('torso',yaw)):
        if not c.cached:
            shape,poly,line,oval=local(c,(0,0))
            # A rounded shoulder transitions into the neck. The hip is buried
            # in the front shell, not balanced on a separate circular joint.
            shape((-waist,4),((-waist-3,-7),(-w+5,-17),(-w,-33)),
                  ((-w-4,-42),(-w+3,-47),(-7,-49)),((-7,-54),(7,-54),(7,-49)),
                  ((w-2,-47),(w+4,-42),(w,-33)),((w-4,-19),(waist+2,-6),(waist,4)),
                  ((waist*.5,10),(-waist*.5,10),(-waist,4)),fill=SKIN,w=1.65)
            shape((-w+3,-36),((-w+3,-43),(-9,-46),(-4,-43)),((3,-36),(4,-28),(0,-24)),
                  ((-8,-24),(-w+7,-28),(-w+3,-36)),fill=SKIN_LIGHT,edge=None)
            shape((w-2,-36),((w-1,-43),(10,-46),(5,-42)),((1,-37),(1,-28),(5,-25)),
                  ((11,-26),(w-4,-30),(w-2,-36)),fill=SKIN_LIGHT,edge=None)
            # Torso detail should read as skin planes, not disconnected abs.
            line([(-w*.65,-29),(-5,-25),(0,-26),(6,-25),(w*.65,-29)],SKIN_DARK,1.1)
            line([(0,-24),(face*1.6,-18),(face*1.6,-11)],SKIN_DARK,.95)
            # Broad lapis sash with a gold edge follows the actual waist.
            shape((-waist-1,-9),((-5,-7),(5,-7),(waist+1,-9)),
                  ((waist+2,-6),(waist+2,1),(waist+1,3)),((5,8),(-5,8),(-waist-1,3)),
                  ((-waist-2,0),(-waist-2,-6),(-waist-1,-9)),fill=LAPIS,w=1.5)
            line([(-waist,-6),(0,-3),(waist,-6)],GOLD,1.7)
            line([(-waist+1,1),(0,4),(waist-1,1)],GOLD_D,1.2)
            oval(face*waist*.48*abs(co),0,4,4.3,GOLD,INK,1.)
            oval(face*waist*.48*abs(co),0,2.1,2.2,LAPIS_LIGHT,None)
            # The necklace frames the beard and ties the palette together.
            line([(-w*.67,-45),(-7,-35),(0,-32),(7,-35),(w*.67,-45)],GOLD_D,3.4)
            line([(-w*.67,-46),(-7,-36),(0,-33),(7,-36),(w*.67,-46)],GOLD_L,1.6)


def face_art(c,yaw,expression):
    """Projected facial landmarks; retain two eyes as the view opens."""
    co=math.cos(math.radians(yaw)); si=math.sin(math.radians(yaw)); sign=1 if co>=0 else -1
    front=abs(si); profile=abs(co)
    # Art is symmetric in object space. Local x is flipped for a left profile.
    def Q(x,y):return (sign*x,y)
    def poly(pts,fill,edge=INK,w=1.3):c.poly([Q(*v) for v in pts],fill,edge,w)
    def shape(pts,fill,edge=INK,w=1.3):c.spline_polygon([Q(*v) for v in pts],fill,edge,w,steps=9)
    def line(pts,fill,w=1.1):c.spline_line([Q(*v) for v in pts],fill,w,steps=7)
    def oval(x,y,rx,ry,fill,edge=INK,w=1.,angle=0):c.oval(Q(x,y),rx,ry,fill,edge,w,angle*sign)
    dx=5*profile; nose=7*profile
    # Hair and beard silhouette first; the visible neck overlaps the torso.
    shape([(-13,-9),(-11,-19),(9,-21),(15,-9),(12,9),(14,19),(5,24),(-8,20),(-15,8)],BEARD)
    shape([(-12,-15),(-3,-20),(9,-17),(13,-9),(13+nose*.26,-1),(9+nose*.4,9),(2,13),(-10,10),(-14,0)],SKIN)
    if profile>.45:
        oval(-11,0,4,5,SKIN_DARK,INK,1.1)
        oval(-11.4,.1,1.9,2.6,SKIN_LIGHT,None)
    else:
        for x in (-13,13):oval(x,0,3.7,5,SKIN_DARK,INK,1.)
    oval(dx-4,3,5,3.1,SKIN_LIGHT,None,angle=-18)
    # Eye count follows facial visibility; no second floating eye in profile.
    eyes=[(dx+5,-4,4.2)]
    if front>.37:eyes.insert(0,(dx-8,-4,3.8*min(1.,(front-.27)/.55)))
    if front>.95:eyes=[(-5.6,-4,4.0),(5.6,-4,4.0)]
    for x,y,r in eyes:
        if expression=='hurt':line([(x-r,y),(x,y+1),(x+r,y-.6)],INK,1.5)
        else:
            oval(x,y,r,2.5 if expression!='stern' else 1.9,'#f8e3c1',INK,.9)
            oval(x+profile*1.1,y,.95,1.75,BEARD_DARK,None)
        line([(x-r,y-4),(x,y-5.1),(x+r,y-3.7+(1 if expression=='stern' else 0))],BEARD,2.2)
    # A short angular nose in profile, broader nostrils in front.
    poly([(dx+1,-4),(dx+nose+2,2),(dx+nose+1,4.5),(dx-2,4)],SKIN,INK,.9)
    line([(dx-1,4.1),(dx+2,4.7)],SKIN_DARK,.9)
    # Layered, squared Assyrian-style beard with small rows of curls.
    shape([(-10,4),(-6,8),(dx,9),(9+dx*.5,5),(12+dx*.4,10),(12,18),(9,29),(-1,32),(-10,28),(-13,17)],BEARD)
    shape([(-9,7),(-4,5),(dx+1,6),(dx+5,4),(dx+10,6),(dx+8,10),(dx,10),(-6,11)],BEARD_DARK,None,0)
    if expression in ('hurt','notice'):
        oval(dx+2,11.3,3.3,2.2,'#7d3d35',BEARD_DARK,1.)
    else:line([(dx-1,11),(dx+5,11.3)],BEARD_LIGHT,1.)
    for row in range(4):
        for col in range(4):
            x=-8+col*5.1+(1.1 if row%2 else 0); y=15+row*4.2
            if abs(x)>9 and row>1:continue
            line([(x-1.5,y+.7),(x-1.1,y-1),(x+.7,y-1.2),(x+1.5,y+.1),(x+.4,y+1.4)],BEARD_LIGHT,.85)
    # Tall horned cap. The horns curve out from each tier, with lapis inlay
    # and a single crest. Their visibility changes with yaw, not the body pose.
    shape([(-13,-10),(-12,-19),(-10,-33),(10,-33),(13,-19),(13,-10),(0,-7)],GOLD,INK,1.45)
    shape([(-9,-12),(-9,-25),(-7,-30),(-2,-30),(-2,-12)],GOLD_L,None,0)
    shape([(5,-10),(5,-30),(10,-31),(12,-12)],GOLD_D,None,0)
    for k in range(3):
        y=-13-k*6.; spread=12-k*.65
        line([(-spread,y),(0,y+2.5),(spread,y)],GOLD_D,3.1)
        line([(-spread,y-1),(0,y+1.1),(spread,y-1)],GOLD_L,1.55)
        for s in (-1,1):
            if s==-1 and profile>.8:continue
            x=s*spread
            shape([(x,y),(x+s*4.0,y-1),(x+s*5.6,y-5),(x+s*1.0,y-3),(x-s*1,y-2)],GOLD_L,INK,.9)
    poly([(-11,-33),(-9,-36),(9,-36),(11,-33),(9,-30),(-9,-30)],LAPIS,INK,1.)
    oval(0,-35.5,3.5,3.,GOLD_L,INK,.9)


def arm_goal(side,p,T,yaw):
    # +1 is always the guard's raised hand, even when it is the far hand.
    if side>0:
        # The halt is a forward-and-outward palm. During the presentation
        # turn, the hand stays on its anatomical side and sweeps away from
        # the beard instead of obscuring the face.
        frontal=smooth((math.sin(math.radians(yaw))-.38)/.42)
        rest=mix((43.,19.,-51.),(7.,40.,-51.),frontal)
        walk=(6.+9*math.sin(math.tau*p.gait),21.,-14.)
        goal=mix(rest,walk,p.stride)
        goal=mix(goal,(45.,24.,-39.),p.notice)
    else:
        goal=(3.-8*math.sin(math.tau*p.gait)*p.stride,-19.,-14.)
        goal=mix(goal,(13.,-21.,-26.),p.notice)
    goal=mix(goal,(15.,side*22.,-29.),max(p.load,p.strike))
    goal=mix(goal,(6.,side*34.,-55.),p.hurt)
    goal=mix(goal,(25.,side*23.,-9.),p.dead)
    return T(*goal)


def draw_arm(c,p,yaw,side,far,T):
    name=f'arm_{side:+d}'; a=T(0.,side*15.,-39.); goal=arm_goal(side,p,T,yaw)
    co=math.cos(math.radians(yaw)); bend=(-1. if side>0 else 1.) if abs(co)<.6 else (-1. if co>0 else 1.)
    color=SKIN_FAR if far else SKIN; light=SKIN if far else SKIN_LIGHT
    b,d=limb(c,name,a,goal,(22.,22.),(6.6,4.6,3.6),color,light,bend)
    v=sub(d,b); angle=math.degrees(math.atan2(v[1],v[0]))
    # Separate bracer and hand tracks stay attached to the actual solved wrist.
    cuff=mix(b,d,.78)
    with c.part(name+'_bracer',at=cuff,degrees=angle+90,key=('bracer',far)):
        if not c.cached:
            c.poly([(-4.4,-4.6),(4.4,-4.6),(4.1,4.6),(-4.1,4.6)],GOLD_D,INK,1.)
            c.poly([(-3.7,-3.4),(3.7,-3.4),(3.4,2.8),(-3.4,2.8)],GOLD if not far else MID,None)
            c.line([(-3.7,-3.5),(3.7,-3.5)],GOLD_L,1.)
            c.line([(-3.5,1.4),(3.5,1.4)],LAPIS,1.2)
    halt=side>0 and max(p.stride,p.notice,p.load,p.strike,p.hurt,p.dead)<.25
    point=side>0 and p.notice>.35 and max(p.load,p.strike,p.hurt,p.dead)<.2
    if halt or point:
        # A real expressive palm/finger silhouette, rather than three lines
        # floating above the generic fist. The thumb retains its side.
        facing=1 if co>=0 else -1
        with c.part(name+'_hand',at=d,degrees=0. if halt else (-9 if facing>0 else 189),key=('gesture',halt,facing,far)):
            if not c.cached:
                if halt:
                    pts=[(-3,3),(-4,-2),(-6,-5),(-5,-7),(-2,-5),(-2,-13),(0,-14),(1,-7),(2,-15),(4,-14),(4,-7),(5,-12),(7,-11),(6,-3),(4,3)]
                    c.poly([(facing*x,y) for x,y in pts],color,INK,1.)
                    c.line([(facing*-2,-3),(facing*2,-4),(facing*4,-3)],light,1.1)
                else:
                    c.spline_polygon([(-3,-3),(2,-6),(6,-5),(8,-3),(18,-4),(19,-2),(8,0),(7,4),(2,5),(-4,3)],color,INK,1.0,steps=7)
                    c.line([(5,0),(7,2),(4,3)],SKIN_DARK,.8)
    else:
        hand(c,name+'_hand',d,color,light,angle,grasp=max(p.load,p.strike,p.hurt)>.2,scale=.7)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    co=math.cos(math.radians(yaw)); far=-1 if co>=0 else 1; near=-far
    # On the far side, limbs disappear beneath the abdomen; on the near side
    # their hip attachments overlap the ventral armor lip.
    for i in range(4):draw_leg(c,i,far,p,yaw,True)
    in_front=p.strike>.44
    if in_front:draw_tail(c,p,yaw,range(5),False)
    else:draw_tail(c,p,yaw)
    draw_shell(c,p,yaw)
    for i in range(4):draw_leg(c,i,near,p,yaw,False)
    pivot,pitch,T=upper_geometry(p,yaw)
    draw_arm(c,p,yaw,far,True,T)
    torso(c,p,yaw,pivot,pitch)
    expression='hurt' if max(p.hurt,p.dead)>.6 else 'notice' if p.notice>.5 else 'stern' if max(p.load,p.strike)>.5 else 'rest'
    with c.part('head',at=T(1.,0.,-62.),degrees=pitch*.82,key=('head',yaw,expression)):
        if not c.cached:face_art(c,yaw,expression)
    draw_arm(c,p,yaw,near,False,T)
    if in_front:draw_tail(c,p,yaw,range(5,len(TAIL_LENGTHS)))
    if p.notice>.55:
        with c.part('alarm',at=T(0.,0.,-107.),key='alarm'):
            if not c.cached:
                c.line([(0,-8),(0,-1)],'#c75139',2.4); c.disk((0,3),1.35,'#c75139',None)
    if p.dead:c.align_ground(GROUND+1,weight=smooth(p.dead))
    frame=c.finish()
    return rigdoc.faded_canvas(frame,p.fade) if p.fade<1. else frame


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else 180-SIDE_YAW if left else SIDE_YAW
    return view_frame(pose(row,i,n),yaw)


ACTOR_METADATA = H.enemy_metadata(TARGET_NAME,'Scorpion Man','crescent','Multileg','Standard','Medium','Walk',
    ['epic','scorpion','guard'],'A bearded mountain guard from the Epic of Gilgamesh: a man above, a scorpion below. '
    'He raises a palm to halt travelers, then cocks his armored tail and stings over his head.')
ACTOR_METADATA['actions']={'default_preset':'scorpion_man_sting'}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
ACTOR_METADATA['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[
    {'t':WINDUP_MS/MOVE_MS,'event':'hitbox_active_start','source':'scorpion_man.sting'},
    {'t':(WINDUP_MS+ACTIVE_MS)/MOVE_MS,'event':'hitbox_active_end','source':'scorpion_man.sting'}]}
TRACK_PARENTS={'plate_1':'abdomen','plate_2':'abdomen','plate_3':'abdomen','thorax':'abdomen',
               'torso':'thorax','head':'torso','tail_0':'abdomen','stinger':f'tail_{len(TAIL_LENGTHS)-1}'}
for i in range(1,len(TAIL_LENGTHS)):TRACK_PARENTS[f'tail_{i}']=f'tail_{i-1}'
for side in (-1,1):
    for i in range(4):
        name=f'leg_{i}_{side:+d}';TRACK_PARENTS[name+'_upper']='abdomen' if i<2 else 'thorax';TRACK_PARENTS[name+'_lower']=name+'_upper'
    name=f'arm_{side:+d}';TRACK_PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',
        name+'_bracer':name+'_lower',name+'_hand':name+'_lower'})


def render(out_dir: str | Path, **opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    tweens=[r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in ('idle','walk','windup','attack_side','hit','death','death_idle')]
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=tweens)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transforms,out_dir,
        tween_rows=tweens,track_parents=TRACK_PARENTS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
