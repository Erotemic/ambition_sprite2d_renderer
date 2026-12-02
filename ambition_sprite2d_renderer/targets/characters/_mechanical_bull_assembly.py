"""The articulated chassis shared by the rodeo bull and minotaur.

The forward chassis pitches up; its two shoulder yokes extend on overlapping
rails. The rear chassis folds onto the back while two hip links carry the
hindlegs under the waist. The saddle seat remains on the rump; its skirt
unlatches on a two-link carrier to form the championship belt. A sliding
neck saddle, independent skull bearing and sliding muzzle change the head
posture. The forehooves contain the same articulated digits in both forms.
The form change keeps link lengths and local part rasters constant. The rig
describes the parts in a planar projection.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
import sys

from ...authoring.common_draw import draw_curve as curve, draw_star as star
from ...authoring.part_scene import PartScene
from ...authoring.rig import (
    add, clamp, direction_degrees as angle, frame_phase, lerp_point,
    rotate_point as rot, smooth_track as track, sub, two_bone_ik_points, vec,
)
from . import _mechanical_bull_parts as bull
from ._western_mechanics import (
    BLACK, BRASS, BRASS_D, GOLD, GOLD_L, INK, IRON, RED, RED_D, RED_L,
    STEEL, STEEL_L, beam, box, paint_part, rivet,
)

TARGET_NAME = 'mechanical_bull_assembly'
FRAME_SIZE = (660, 450)
CX, GROUND = 330., 408.
BODY_BOX = (CX-112, GROUND-320, CX+112, GROUND+1)
BODY_FRAMES = 49
FRAME_MS = 55
GEOMETRY_TRACKS = ('head', 'muzzle', 'saddle_seat', 'saddle',
                   'far_palm', 'near_palm', 'far_hoof', 'near_hoof')
# The casings cover these fittings when the chassis is fully folded.
FOLDED_INTERNAL = frozenset({
    'far_ankle', 'far_flap_hinge', 'far_hip', 'far_wrist', 'far_yoke_inner',
    'far_yoke_outer', 'near_ankle', 'near_wrist', 'near_yoke_outer',
    'neck_carriage', 'seat_bearing', 'seat_carrier',
})
UPPER, LOWER = bull.UPPER, bull.LOWER
HIP_LINK = 44.
BELT_LINK = 40.
NECK_LENGTH = 45.
@dataclass(frozen=True)
class Link:
    root:tuple[float,float]
    joint:tuple[float,float]
    tip:tuple[float,float]
    @property
    def upper(self):return angle(self.root,self.joint)
    @property
    def lower(self):return angle(self.joint,self.tip)


@dataclass(frozen=True)
class Limb:
    link:Link
    terminal_angle:float
    goal:tuple[float,float]


@dataclass(frozen=True)
class HoofMotion:
    offset: tuple[float, float] = (0., 0.)
    pitch: float = 0.


@dataclass(frozen=True)
class QuadrupedMotion:
    """Controls of the chassis and the four hooves in the folded pose."""

    chassis: tuple[float, float] = (0., 0.)
    pitch: float = 0.
    rear_pitch: float = 0.
    far_hind: HoofMotion = HoofMotion()
    near_hind: HoofMotion = HoofMotion()
    far_fore: HoofMotion = HoofMotion()
    near_fore: HoofMotion = HoofMotion()
    neck: float = 0.
    head: float = 0.
    jaw: float = 0.
    tail: float = 0.
    blink: float = 0.
    mood: float = .42
    pressure: float = .35
    time: float = 0.
    damage: float = 0.


@dataclass(frozen=True)
class MinotaurMotion:
    """Offsets from the final pose of the form change."""

    pelvis: tuple[float, float] = (0., 0.)
    lean: float = 0.
    far_foot: tuple[float, float] = (0., 0.)
    near_foot: tuple[float, float] = (0., 0.)
    far_hand: tuple[float, float] = (0., 0.)
    near_hand: tuple[float, float] = (0., 0.)


def solve(root,goal,L1,L2,bend):
    joint,tip=two_bone_ik_points(root,goal,L1,L2,bend=bend,fold_margin=4.,extension_margin=.5)
    return Link(root,joint,tip)


def carrier(root,span,axis,sign,L):
    # Two equal rigid links with a continuously keyed fold and sweep.
    half=math.degrees(math.acos(span/(2*L)))
    j=add(root,vec(L,axis+sign*half))
    return Link(root,j,add(j,vec(L,axis-sign*half)))


def geometry(t, motion=MinotaurMotion(), *, beast=QuadrupedMotion()):
    t=clamp(t)

    def k(*keys):
        return track(t, keys)
    # Braced pause, initial lift, a moment to unlock the rear frame, then
    # a faster torso snap and a small overshoot before the final lock.
    a=k((0,0),(.12,4),(.22,-12),(.32,-12),(.53,-62),(.68,-91),(.76,-86),(1,-88)) + motion.lean + beast.pitch
    rear_pitch = beast.pitch + beast.rear_pitch
    r=k((0,0),(.20,0),(.32,-7),(.41,15),(.64,69),(.76,78),(.90,69),(1,69)) + rear_pitch
    x=k((0,0),(.16,-9),(.32,-18),(.49,-9),(.68,4),(.85,0),(1,0))
    y=k((0,0),(.16,12),(.27,10),(.43,3),(.68,-8),(.80,-4),(1,-4))
    origin=add(add((CX+x,GROUND-104+y), motion.pelvis), beast.chassis)
    def f(p):return rot(p,a)
    def b(p):return rot(p,r)
    hips={}
    # Far hip sweeps around the pelvic bearing rather than teleporting
    # across it. The near hip folds along the rear frame first.
    for side in ('far','near'):
        if side=='near':
            span=k((0,82),(.20,82),(.40,60),(.58,37),(.74,32),(1,36))
            axis=k((0,177.2),(.35,177.2),(.62,193),(.78,174),(1,174));sign=1
        else:
            span=k((0,53),(.22,53),(.42,31),(.60,29),(.76,34),(1,38))
            axis=k((0,175.7),(.27,175.7),(.42,140),(.58,76),(.76,12),(1,6));sign=-1
        hips[side]=carrier((0.,0.),span,axis+rear_pitch,sign,HIP_LINK)
    # Shoulder yokes are on a counter-rotating bearing; the two rigid
    # sleeves have 60 px of total travel and overlap at every extension.
    shoulder=f((70,-1))
    slide=k((0,0),(.33,0),(.48,.22),(.63,1),(.73,.88),(.88,1),(1,1))
    arm_roots={side:add(shoulder,rot(((1 if side=='far' else -1)*(15+29*slide),0),beast.pitch)) for side in hips}
    # The actual hind hoof goals; steps are deliberately staggered. There
    # is always a grounded rear hoof when the front feet leave the floor.
    hind_hooves = {'far': beast.far_hind, 'near': beast.near_hind}
    fore_hooves = {'far': beast.far_fore, 'near': beast.near_fore}
    fore_goals = {side: add((CX+x, GROUND-bull.HOOF_BOTTOM), fore_hooves[side].offset)
                  for side,x in (('far',91),('near',62))}
    goals={}
    for side in hips:
        far=side=='far'
        xx=k((0,-58 if far else -87),(.25,-58 if far else -87),(.40,-50 if far else -66),
             (.61,35 if far else -43),(.79,47 if far else -45),(1,43 if far else -43))
        lift=(k((0,0),(.44,0),(.51,18),(.61,15),(.70,0),(1,0)) if far else
              k((0,0),(.21,0),(.32,14),(.43,0),(1,0)))
        offset = motion.far_foot if far else motion.near_foot
        goals[side]=add(add((CX+xx,GROUND-bull.HOOF_BOTTOM-lift), offset), hind_hooves[side].offset)
    # Compress the suspension just enough to reach the actual floor targets.
    # Include the front feet until they release, so the starting stance
    # matches the ordinary bull's wheel-free four-foot support.
    need=0.;reach=UPPER+LOWER-1.
    for side,h in hips.items():
        root=add(origin,h.tip);goal=goals[side];dx=goal[0]-root[0]
        need=max(need,goal[1]-root[1]-math.sqrt(max(0.,reach**2-dx**2)))
    release=k((0,0),(.19,0),(.31,1),(1,1))
    for side,root in arm_roots.items():
        goal=fore_goals[side]
        root=add(origin,root);dx=goal[0]-root[0]
        front_need=goal[1]-root[1]-math.sqrt(max(0.,reach**2-dx**2))
        need=max(need,front_need*(1-release))
    origin=add(origin,(0,need))
    def front(p):return add(origin,f(p))
    def rear(p):return add(origin,b(p))
    legs={};arms={}
    for side,h in hips.items():
        far=side=='far';root=add(origin,h.tip)
        l=solve(root,goals[side],UPPER,LOWER,1.)
        legs[side]=Limb(l,hind_hooves[side].pitch,goals[side])
        root=add(origin,arm_roots[side])
        ground_goal=fore_goals[side]
        # A separate release/reach/tuck/brace path for each hand.
        if far:
            dx=k((0,12),(.31,18),(.42,34),(.56,76),(.67,87),(.78,59),(1,55))
            dy=k((0,88),(.31,60),(.42,46),(.56,14),(.67,9),(.78,47),(1,61))
        else:
            dx=k((0,8),(.31,-12),(.42,-29),(.53,-70),(.64,-84),(.74,-71),(.87,-48),(1,-52))
            dy=k((0,88),(.31,61),(.42,44),(.53,9),(.64,5),(.74,35),(.87,72),(1,75))
        offset = motion.far_hand if far else motion.near_hand
        goal=lerp_point(ground_goal,add(add(root,(dx,dy)), offset),release)
        l=solve(root,goal,UPPER,LOWER,-1.)
        hand=k((0,0),(.30,0),(.48,.8),(.62,1),(1,1))
        # Wrist orientation is independent of the forearm. The branch is
        # unwrapped for a continuous downward-facing palm through the fold.
        wrist_angle=l.lower-90
        if wrist_angle < -180:wrist_angle+=360
        arms[side]=Limb(l,wrist_angle*hand+fore_hooves[side].pitch,goal)
    # Neck slides on a fixed chassis guide, then tips up separately.
    ns=k((0,0),(.35,0),(.48,.30),(.64,1),(.74,1),(1,1))
    neck_root=front(lerp_point((80,-39),(91,-6),ns))
    neck_angle=k((0,-9),(.19,6),(.32,-17),(.52,-46),(.65,-86),(.74,-100),(.86,-88),(1,-85)) + motion.lean * .4 + beast.pitch + beast.neck
    head=add(neck_root,vec(NECK_LENGTH,neck_angle))
    # A separate skull bearing counter-rotates the face. The beast's snout
    # dips to brace, then rotates forward and DOWN into the warrior pose.
    head_angle=k((0,-9),(.17,10),(.31,-6),(.48,-37),(.61,-26),(.74,18),(.86,5),(1,12)) + beast.pitch + beast.neck + beast.head
    muzzle=k((0,0),(.61,0),(.70,.15),(.76,.15),(.86,1),(1,1))
    fingers=k((0,0),(.35,0),(.47,.35),(.57,1),(.70,1),(.82,.68),(.94,.72),(1,.72))
    # Belt skirt travels on a rigid two-link carrier from saddle to waist.
    belt_span=k((0,math.hypot(48,37)),(.30,math.hypot(48,37)),(.47,66),(.60,60),(.80,20),(1,20))
    belt_axis=k((0,math.degrees(math.atan2(-37,-48))),(.30,-142.37),(.47,-102),(.60,-50),(.80,15),(1,15)) + rear_pitch
    belt=carrier(origin,belt_span,belt_axis,-1,BELT_LINK)
    seat_root=rear((-48,-22))
    seat_hinge=r-90+k((0,0),(.32,0),(.49,-24),(.68,-112),(.82,-148),(1,-149))
    seat_at=add(seat_root,vec(35,seat_hinge))
    seat_angle=r+k((0,0),(.35,0),(.50,15),(.68,32),(.86,21),(1,21))
    return dict(t=t,k=k,origin=origin,front=front,rear=rear,body=a,rump=r,hips=hips,shoulder=add(origin,shoulder),
                slide=slide,legs=legs,arms=arms,neck_root=neck_root,neck_angle=neck_angle,head=head,head_angle=head_angle,
                muzzle=muzzle,fingers=fingers,belt=belt,seat_root=seat_root,seat_hinge=seat_hinge,
                seat_at=seat_at,seat_angle=seat_angle,saddle_socket=add(seat_at,rot((0,-10),seat_angle)))


def yoke_shell(c,far):
    # Sliding sleeve and broad red shoulder armor, the same armor that
    # protects the outer foreleg bearing in the beast configuration.
    fill=bull.FAR if far else bull.GUN
    c.poly([(-25,-12),(-18,-29),(4,-35),(23,-29),(32,-13),(28,10),(15,23),(-17,19),(-29,5)],fill,INK,2.5)
    c.poly([(-20,-13),(-13,-25),(4,-29),(20,-24),(25,-11),(12,-5),(-14,-5)],RED_D if far else RED,INK,1.6)
    c.line([(-15,-22),(3,-27),(18,-22)],RED_L,2.4)
    c.poly([(-21,1),(-15,-4),(20,-4),(24,7),(11,16),(-15,13)],IRON,INK,1.5)
    c.line([(-15,0),(18,0)],STEEL_L,1.7)
    for x,y in [(-19,-11),(19,-15),(-15,10),(15,10)]:rivet(c,x,y,2.4,BRASS)
    c.disk((0,0),9,BRASS_D,INK,1.4);c.disk((0,0),4,STEEL,INK,1.2)


def torso_flap(c,far):
    # Rigid flank armor leaf, hinged on the lateral pressure-vessel wall.
    # Downward in beast mode, tilted out as a pectoral plate in robot mode.
    fill=bull.FAR if far else bull.GUN
    c.poly([(-11,-11),(24,-15),(41,-6),(46,13),(35,29),(4,35),(-9,21),(-13,3)],fill,INK,2.4)
    c.poly([(-6,-6),(22,-10),(35,-3),(39,10),(30,20),(3,25),(-6,15)],IRON,INK,1.6)
    c.poly([(4,-5),(22,-7),(33,-1),(35,6),(23,9),(4,9)],RED_D if far else RED,INK,1.3)
    c.line([(7,-3),(21,-5),(31,0)],RED_L,1.8)
    c.line([(4,21),(27,17),(34,10)],STEEL_L,1.8)
    for p in ((-5,1),(25,-6),(29,18),(4,21)):rivet(c,*p,2.1,BRASS)


def palm(c,far):
    # Foot housing with a flat upper knuckle casting. The cloven toe pads
    # below are separate rotating pieces. No mesh swaps at the reveal.
    fill=bull.FAR if far else bull.GUN
    c.poly([(-13,-17),(11,-17),(17,-10),(19,3),(13,10),(-13,10),(-20,2),(-18,-9)],fill,INK,2.2)
    c.poly([(-11,-12),(8,-12),(13,-7),(15,0),(9,5),(-10,5),(-15,0)],IRON,INK,1.4)
    c.line([(-9,-10),(7,-10),(12,-5)],STEEL_L,1.8)
    c.disk((0,-4),5,BRASS_D,INK,1.2);rivet(c,0,-4,2.4,BRASS)
    for x in (-12,12):rivet(c,x,2,1.8)


def toe(c,far):
    c.poly([(-7,-3),(6,-3),(9,2),(9,10),(6,13),(-7,13),(-9,10),(-9,2)],bull.FAR if far else bull.GUN,INK,1.8)
    c.poly([(-6,5),(6,5),(7,11),(-7,11)],BLACK,INK,1.)
    c.line([(-5,0),(5,0)],STEEL_L,1.5)
    rivet(c,0,3,2.,BRASS)


def phalanx(c,far):
    c.poly([(-5,-3),(5,-3),(7,3),(6,9),(1,12),(-5,9),(-7,2)],bull.FAR if far else IRON,INK,1.5)
    c.line([(-3,0),(4,0),(4,7)],STEEL_L,1.3)
    c.disk((0,1),2.6,BRASS_D,INK,.9)


def thumb(c,far):
    c.poly([(-5,-4),(5,-4),(7,4),(6,12),(1,17),(-5,13),(-7,3)],bull.FAR if far else bull.GUN,INK,1.8)
    c.line([(-2,0),(4,4),(3,11)],STEEL_L,1.4);rivet(c,0,2,2.,BRASS)


def saddle_seat(c):
    # Same rodeo silhouette, but the skirt and buckle are on their own
    # carrier. The seat tree and pommel stay on the rotating back assembly.
    c.poly([(-54,-3),(-45,-9),(35,-8),(52,-1),(48,11),(-50,12)],BLACK,INK,1.7)
    curve(c,[(-54,-10),(-58,-18),(-59,-27),(-54,-31),(-47,-33),(-43,-27),(-38,-18),
             (-26,-11),(5,-14),(24,-16),(32,-18),(33,-26),(39,-29),(47,-32),
             (51,-27),(52,-21),(51,-11),(52,-3),(47,1),(25,6),(-25,7),(-42,2),
             (-50,0),(-53,-5),(-54,-10)],bull.LEATHER,INK,2.6)
    c.line([(-53,-25),(-47,-22),(-38,-12),(-23,-7),(9,-9),(27,-12),(43,-22)],bull.LEATHER_L,2.8)
    c.line([(-43,0),(-23,3),(20,3),(45,-2)],GOLD,1.8)
    c.poly([(35,-25),(34,-39),(41,-44),(47,-40),(48,-25)],bull.LEATHER_D,INK,1.7)
    c.oval((41,-42),11,5,bull.LEATHER_L,INK,1.5)
    c.line([(35,-44),(43,-45),(48,-43)],bull.HORN_L,1.4)


def belt_skirt(c):
    c.poly([(-48,-15),(-33,-20),(33,-20),(48,-15),(46,15),(33,25),(-33,25),(-49,15)],bull.LEATHER_D,INK,2.2)
    c.poly([(-40,-12),(-30,-15),(30,-15),(40,-12),(39,12),(30,18),(-30,18),(-40,12)],bull.LEATHER,INK,1.5)
    c.line([(-37,-9),(-36,10),(-27,15),(27,15),(35,10),(36,-9)],GOLD,1.8)
    for x in range(-27,28,7):c.line([(x,21),(x+3,21)],bull.HORN_D,1.1)
    c.oval((0,2),22,14,BRASS_D,INK,1.7);c.oval((0,2),18,10.5,GOLD,INK,1.3)
    star(c,(0,2),8,bull.LEATHER_D,INK,points=5)
    for x in (-28,28):rivet(c,x,2,2.5,GOLD)


def skull(c):
    # Compact cranial casting. The muzzle is a separate sliding carriage,
    # not part of this raster. Its guide stops are exposed when retracted.
    curve(c,[(-24,-23),(-11,-37),(10,-39),(29,-33),(39,-23),(40,-9),(33,4),(32,17),
             (19,29),(-3,27),(-18,18),(-29,9),(-33,1),(-33,-8),(-30,-17),(-24,-23)],bull.GUN,INK,2.5)
    c.poly([(-19,-24),(-5,-32),(12,-34),(29,-27),(35,-13),(27,-9),(6,-16),(-16,-12)],bull.GUN_L,INK,1.5)
    c.line([(-11,-27),(5,-31),(18,-30),(28,-24)],bull.GREY_L,2.2)
    c.poly([(19,-29),(31,-23),(37,-12),(31,-5),(20,-13),(13,-23)],BRASS_D,INK,1.5)
    star(c,(26,-20),4.5,GOLD,None,points=4)
    c.poly([(-27,-4),(-12,-13),(9,-10),(20,5),(14,20),(-5,23),(-24,13)],IRON,INK,1.8)
    c.disk((-5,10),12,BLACK,INK,1.2);c.disk((-5,10),8.8,BRASS_D,INK,1.3);c.disk((-5,10),4,STEEL,INK,1.)
    # Fixed diagonal guide, visible below the eye when the muzzle extends.
    c.line([(10,13),(29,5)],BLACK,10);c.line([(10,13),(29,5)],STEEL,5)
    c.line([(11,11),(28,4)],STEEL_L,1.3)
    for x,y in [(-19,-6),(-13,16),(21,-28)]:rivet(c,x,y,2.1,BRASS)


def muzzle(c):
    # A heavy squared-off nose carriage with a broad nostril casting.
    c.poly([(-9,-12),(13,-15),(29,-10),(41,4),(44,15),(37,23),(21,26),(1,19),(-12,6)],bull.GUN_D,INK,2.4)
    c.poly([(0,-8),(14,-10),(27,-5),(36,4),(35,13),(21,16),(3,10),(-5,2)],bull.GREY,INK,1.5)
    c.line([(2,-6),(14,-7),(26,-2),(33,5)],bull.GREY_L,2.2)
    c.oval((21,0),6.8,3.8,BLACK,INK,1.1,15);c.oval((33,7),3.5,2.4,BLACK,INK,.9,32)
    c.poly([(-6,10),(10,14),(28,18),(40,14),(37,22),(21,25),(1,19)],IRON,INK,1.2)
    rivet(c,-4,2,2.6,BRASS)


def jaw(c):
    c.poly([(-8,-3),(8,-1),(21,5),(40,10),(43,17),(35,24),(14,22),(-4,12),(-11,5)],bull.GUN_D,INK,2.1)
    c.poly([(-3,5),(10,9),(31,16),(36,14),(31,20),(13,19),(1,12)],IRON,None)
    c.line([(0,0),(12,4),(32,11)],STEEL,1.5);rivet(c,0,0,2.6,BRASS)


def guide(c,delta):
    L=math.hypot(*delta)
    beam(c,L,5,IRON)
    c.line([(3,0),(L-3,0)],STEEL_L,2.)
    for x in (3,L-3):rivet(c,x,0,1.7,BRASS)


def frame_at(t,face=1,*,inspect=False,motion=MinotaurMotion(),beast=QuadrupedMotion(),pack_folded=False):
    g=geometry(t, motion, beast=beast);k=g['k'];origin=g['origin'];front=g['front'];rear=g['rear'];a=g['body'];r=g['rump']
    c=PartScene(sys.modules[__name__],subpixel=True);records={}
    folded = g['t'] == 0.
    covered = FOLDED_INTERNAL if folded else ()
    def mount(name,at,paint,key=None,deg=0.,parent=None):
        assert name not in records,name
        p=(CX+face*(at[0]-CX),at[1]);records[name]=(p,deg*face)
        if name not in covered:
            paint_part(c, name, p, (name, face, key), paint, face, deg * face, parent=parent)
    def bearing(name,at,radius,far=False):
        mount(name,at,lambda d:bull.joint(d,radius,far),(radius,far))
    def link(name,at,L,deg,thick=6,fill=IRON):
        mount(name,at,lambda d:beam(d,L,thick,fill),key=(L,thick,fill),deg=deg)
    def carry(name,l,L,far=False):
        upper, lower = name+'_upper', name+'_lower'
        link(upper,l.root,L,l.upper,6,bull.FAR if far else IRON)
        link(lower,l.joint,L,l.lower,5,STEEL)
        bearing(name+'_hinge',l.joint,8,far)
    def hind(side):
        far=side=='far';h=g['hips'][side]
        carrier_name = side+'_hip_carrier'
        h=Link(add(origin,h.root),add(origin,h.joint),add(origin,h.tip))
        carry(carrier_name,h,HIP_LINK,far)
        limb=g['legs'][side];l=limb.link
        thigh, shin = side+'_thigh', side+'_shin'
        mount(thigh,l.root,lambda d:bull.upper(d,UPPER,False,far),far,l.upper)
        mount(shin,l.joint,lambda d:bull.lower(d,LOWER,False,far),far,l.lower)
        bearing(side+'_hip',l.root,15,far)
        bearing(side+'_knee',l.joint,9,far)
        bearing(side+'_ankle',l.tip,8,far)
        mount(side+'_hoof',l.tip,lambda d:bull.hoof(d,far),far,limb.terminal_angle)
    def fore(side):
        far=side=='far';l=g['arms'][side].link;wa=g['arms'][side].terminal_angle
        # Same two 30-px overlapping slide sleeves, 15..44 px extension.
        aa=(0 if far else 180)+beast.pitch
        yoke_outer, yoke_inner = side+'_yoke_outer', side+'_yoke_inner'
        link(yoke_outer,g['shoulder'],30,aa,9,IRON)
        link(yoke_inner,add(l.root,vec(30,aa+180)),30,aa,6,STEEL)
        arm, forearm, palm_track = side+'_upper_arm', side+'_forearm', side+'_palm'
        mount(arm,l.root,lambda d:bull.upper(d,UPPER,True,far),far,l.upper)
        mount(forearm,l.joint,lambda d:bull.lower(d,LOWER,True,far),far,l.lower,parent=arm)
        bearing(side+'_elbow',l.joint,10,far);bearing(side+'_wrist',l.tip,8,far)
        armor_angle=k((0,0),(.28,0),(.46,-12 if far else 17),(.65,29 if far else -24),(.84,13 if far else -14),(1,12 if far else -16))
        mount(side+'_pauldron',l.root,lambda d:yoke_shell(d,far),far,armor_angle+beast.pitch)
        def hp(p):return add(l.tip,rot(p,wa))
        # Two cloven toes become two articulated fingers. Folded distal
        # links and thumb are covered by the palm/hoof in beast mode.
        start = len(c.ops)
        v=g['fingers']
        th=hp((-15,-5));ta=wa+k((0,180),(.37,180),(.54,92),(.69,50),(.85,-28),(1,-22))
        mount(side+'_thumb',th,lambda d:thumb(d,far),far,ta,parent=palm_track)
        mount(palm_track,l.tip,lambda d:palm(d,far),far,wa,parent=forearm)
        for digit,xx in enumerate((-9,9)):
            s=-1 if digit==0 else 1
            pivot=hp((xx,0));pa=wa+s*14*v
            end=add(pivot,rot((0,11),pa))
            # Distal finger unfolds through a full extension, then curls.
            da=pa+k((0,180),(.36,180),(.47,105),(.57,0),(.70,0),(.86,86),(1,86))
            digit_track = side+'_digit_'+str(digit)
            mount(side+'_digit_tip_'+str(digit),end,lambda d:phalanx(d,far),far,da,parent=digit_track)
            mount(digit_track,pivot,lambda d:toe(d,far),far,pa,parent=palm_track)
        if folded and pack_folded:
            c.lock_rigid_run(start, palm_track)
    # Far arms and legs stay behind both torso shells. They emerge as the
    # yoke opens. No orientation-dependent swapping of part identities.
    hind('far');fore('far')
    # Saddle seat, rump and sliding tail carriage are the backpack assembly.
    tail_u=k((0,0),(.33,0),(.52,.36),(.71,1),(1,1))
    tr0=(-106,-31);tr1=(-8,5);tail_at=rear(lerp_point(tr0,tr1,tail_u))
    pos=tail_at;ta=k((0,205),(.21,226),(.40,178),(.61,145),(.75,152),(.88,160),(1,146)) + beast.pitch + beast.rear_pitch + beast.tail
    for j,L in enumerate((21.,19.,17.)):
        track_name='tail_'+str(j)
        mount(track_name,pos,lambda d,L=L:bull.tail_link(d,L),L,ta)
        pos=add(pos,vec(L,ta));ta+=-11+beast.tail*.18 if j==0 else -15
    mount('tail_tuft',pos,bull.tail_tuft,deg=ta)
    mount('rear_chassis',origin,bull.rear_shell,deg=r)
    delta=sub(tr1,tr0);mount('tail_guide',rear(tr0),lambda d:guide(d,delta),deg=r+angle((0,0),delta))
    bearing('tail_carriage',tail_at,8,False)
    seat_at,seat_angle=g['seat_at'],g['seat_angle']
    link('seat_carrier',g['seat_root'],35,g['seat_hinge'],7,IRON)
    bearing('seat_bearing',seat_at,9)
    mount('saddle_seat',seat_at,saddle_seat,deg=seat_angle)
    st=add(seat_at,rot((24,29),seat_angle))
    mount('stirrup',st,bull.stirrup,deg=seat_angle+k((0,0),(.38,0),(.64,-105),(1,-105)))
    # The chassis fold uses the original central bearing and two
    # telescoping piston halves. Fixed sleeve lengths exceed the maximum
    # separation throughout the fold (tested below).
    mount('front_chassis',origin,bull.front_shell,deg=a)
    bearing('bucking_pivot',origin,25)
    p=front((24,20));q=rear((-38,15));aa=angle(p,q)
    link('buck_cylinder',p,47,aa,7,IRON);link('buck_rod',q,45,aa+180,3.8,bull.PISTON)
    bearing('cylinder_pin',p,7);bearing('rod_pin',q,7)
    # Two hinged side armor leaves protect the bull's chest, then rotate
    # into separately visible chest armor on the minotaur's shoulders.
    for side,local in [('far',(44,18)),('near',(42,-32))]:
        far=side=='far';pivot=front(local)
        flap_a=k((0,4 if far else -6),(.32,4 if far else -6),(.49,-30 if far else 28),(.65,10 if far else 62),(.86,16 if far else 52),(1,16 if far else 52))
        mount(side+'_chest_flap',pivot,lambda d:torso_flap(d,far),far,a+flap_a)
        bearing(side+'_flap_hinge',pivot,7,far)
    bearing('shoulder_center',g['shoulder'],18)
    # Articulated neck rail, independent skull and sliding muzzle.
    nr=g['neck_root'];head=g['head'];ha=g['head_angle']
    nd=sub((91,-6),(80,-39));mount('neck_guide',front((80,-39)),lambda d:guide(d,nd),deg=a+angle((0,0),nd))
    bearing('neck_carriage',nr,13)
    mount('neck',nr,bull.neck,deg=g['neck_angle'])
    def hp(p):return add(head,rot(p,ha))
    mount('ear_far',hp((-15,-18)),lambda d:bull.ear(d,True),True,ha-8,parent='head')
    far_horn=k((0,14),(.61,14),(.72,29),(.83,-28),(1,-24))
    near_horn=k((0,-7),(.61,-7),(.72,-40),(.83,-112),(.92,-105),(1,-105))
    mount('horn_far',hp((17,-29)),lambda d:bull.horn(d,True),True,ha+far_horn,parent='head')
    mu=lerp_point((25,8),(13,14),g['muzzle']);mp=hp(mu)
    jaw_a=k((0,0),(.55,0),(.67,12),(.74,12),(.86,0),(1,0)) + beast.jaw
    mount('jaw',add(mp,rot((-5,9),ha)),jaw,deg=ha+jaw_a,parent='muzzle')
    mount('head',head,skull,deg=ha,parent='neck')
    mount('muzzle',mp,muzzle,deg=ha,parent='head')
    bearing('muzzle_pin',add(mp,rot((-4,2),ha)),5)
    mount('ear_near',hp((-19,-16)),lambda d:bull.ear(d,False),False,ha+4,parent='head')
    mount('horn_near',hp((-3,-32)),lambda d:bull.horn(d,False),False,ha+near_horn,parent='head')
    mount('eye',hp((17,-5)),lambda d:bull.eye(d,beast.blink,beast.mood),
          key=(beast.blink,beast.mood),deg=ha,parent='head')
    mount('nose_ring',add(mp,rot((34,24),ha)),bull.nose_ring,deg=ha*.3,parent='muzzle')
    hind('near');fore('near')
    # The skirt starts directly beneath the seat and finishes around the
    # pelvis. Its links remain physically attached, including during holds.
    carry('belt_carrier',g['belt'],BELT_LINK)
    belt_angle=k((0,0),(.30,0),(.48,-32),(.59,-32),(.76,9),(.88,-4),(1,0)) + beast.pitch + beast.rear_pitch
    mount('saddle',g['belt'].tip,belt_skirt,deg=belt_angle)
    bearing('belt_latch',g['belt'].tip,6)
    if beast.pressure > .6 and beast.damage < .5:
        for j in range(3):
            u=(beast.time*2+j/3)%1
            size=round(3+6*u)
            alpha=int((100+45*beast.pressure)*(1-u))//16*16
            if alpha<16:continue
            def steam(d, size=size, alpha=alpha):
                d.oval((0,0),size,size*.64,(195,207,203,alpha),None)
                d.oval((-size*.24,-size*.18),size*.6,size*.42,(235,236,222,alpha),None)
            mount('snort_'+str(j),add(mp,rot((31+14*u,5-5*u),ha)),steam,(size,alpha),ha,parent='muzzle')
    if beast.damage > .15:
        def damage(d):
            d.line([(9,-69),(20,-56),(14,-43),(27,-33)],BLACK,2.8)
            d.line([(11,-68),(22,-56),(16,-43),(27,-33)],STEEL_L,1.3)
            d.line([(75,-15),(63,-8),(68,1),(54,8)],BLACK,2.5)
        mount('damage',origin,damage,deg=a,parent='front_chassis')
    im=c.finish(ground_lock=beast.damage > 0.)
    return (im,records,c.ops) if inspect else im
