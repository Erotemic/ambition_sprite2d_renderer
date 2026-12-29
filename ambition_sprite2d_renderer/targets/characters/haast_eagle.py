"""Haast's eagle: broad articulated wings, large grasping feet and a stoop.

The wing and leg bones have fixed lengths in the side view.
The game owns the movement of the actor through the world.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import math
from pathlib import Path
import sys

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, lerp, lerp_tuple, smoothstep
from ...authoring.sheet_build import build_sheet
from ...core.curves import catmull_rom_path
from ...core.slash_envelope import convex_hull
from . import _art_cast_kit as K
from . import _history_americas_kit as A

TARGET_NAME = 'haast_eagle'
FRAME_SIZE = (576, 472)
ROOT = (290., 235.)
STOOP_FRAMES = 12
STOOP_CONTACT = (4, 5, 6)
ROWS = [('attack_side', STOOP_FRAMES, 65) if row == 'attack_side'
        else ('brain_windup', count, ms) if row == 'windup' else (row, count, ms)
        for row, count, ms in K.ENEMY_ROWS]
ROWS += [('turnaround', 5, 85), ('glide', 8, 100)]
LOOPS = (K.LOOPS - {'windup'}) | {'brain_windup', 'glide'}
TWEENS = [name for name, _, _ in ROWS if name != 'turnaround']
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Haast's Eagle", 'aotearoa', 'Avian', 'Large', 'Medium', 'Float',
    ['bird', 'eagle', 'floating', 'stoop', 'talons'],
    "Haast's eagle of Aotearoa. Broad wings, a deep hooked bill and powerful "
    "feet distinguish this moa hunter. It raises its wings, reaches with its "
    "feet, then stoops and grasps with its talons.",
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#30251f'
DEEP = '#292b2d'
DARK = '#443c39'
FAR = '#59473d'
FAR_LIGHT = '#847361'
BODY = '#73513d'
MID = '#94725a'
LIGHT = '#b3a088'
NAPE = '#856047'
GOLD = '#a58261'
CREAM = '#c8b49a'
BILL = '#b0a290'
BILL_LIGHT = '#d2c1a2'
BILL_DARK = '#474648'
CERE = '#dfb744'
FOOT = '#d6ab50'
FOOT_LIGHT = '#edc76a'
FOOT_DARK = '#a87b37'
CLAW = '#3b3633'
CLAW_LIGHT = '#81736a'
IRIS = '#dcb34e'
MOUTH = '#773c37'
ARM, HAND = 76., 90.
THIGH, SHANK = 31., 29.


def shape(c, points, color, edge=None, w=1.5):
    c.poly(catmull_rom_path(points, steps=7), color, edge, w)


def line(c, points, color, w=1.1):
    c.line(catmull_rom_path(points, closed=False, steps=6), color, w)


def track(t, keys):
    for (ta, a), (tb, b) in zip(keys, keys[1:]):
        if t <= tb:
            u = smoothstep((t-ta)/(tb-ta))
            return lerp_tuple(a, b, u)
    return keys[-1][1]


@dataclass
class Pose:
    root: tuple[float, float] = ROOT
    pitch: float = -3.
    wing: float = -35.
    wrist: float = -23.
    tail: float = -4.
    thigh: float = -52.
    shank: float = 43.
    foot: float = 10.
    grip: float = .83
    head: float = 3.
    gape: float = 0.
    eye: str = 'open'
    opacity: float = 1.
    alarm: bool = False
    swipe: bool = False


def pose(anim, i, n):
    t = frame_phase(i, n, anim in LOOPS)
    a = math.tau*t
    p = Pose()
    if anim in ('idle', 'walk'):
        # The hand trails on the upstroke and opens on the downstroke.
        fast = anim == 'walk'
        a *= 2 if fast else 1
        p.root = (ROOT[0]+(4 if fast else 0), ROOT[1]+(3 if fast else 5)*math.sin(a-.5))
        p.pitch = (7 if fast else -5) + 3*math.sin(a)
        p.wing = -81 + (68 if fast else 60)*math.cos(a)
        p.wrist = -18 - 24*math.sin(a)
        p.tail = 5*math.sin(a-.5)
        p.head = -p.pitch*.6
        p.thigh = -48 + 7*math.sin(a)
        p.shank = 109 + 7*math.sin(a+.3)
        p.foot = 35
        p.grip = .92
    elif anim == 'notice':
        k = math.sin(math.pi*t)**.7
        p.root = (ROOT[0]-4*k, ROOT[1]-5*k)
        p.pitch = -6-12*k; p.wing = -48+32*k; p.wrist = -12-19*k
        p.head = -8*k; p.gape = .82*k; p.grip = .5; p.eye = 'wide'; p.alarm = True
    elif anim == 'brain_windup':
        p.root = (ROOT[0]-9, ROOT[1]-7+2*math.sin(a))
        p.pitch = 14+3*math.sin(a); p.head = 8.; p.wing = -55+5*math.sin(a)
        p.wrist = -19; p.tail = -88; p.thigh = -32; p.shank = -57
        p.foot = -12; p.grip = .14; p.eye = 'narrow'; p.gape = .2
    elif anim == 'attack_side':
        (dx,dy,p.pitch,p.wing,p.wrist,p.tail,p.thigh,p.shank,p.foot,p.grip,p.head,p.gape) = track(t,[
            (0.,(-9,-7,14,-55,-19,-88,-32,-57,-12,.14,8,.2)),
            (.32,(12,9,28,-73,-31,-32,-71,-76,-13,.03,-8,.48)),
            (.60,(21,14,17,-102,-18,-20,-75,-81,-17,.08,-6,.35)),
            (.81,(10,4,-14,-69,-7,5,-32,-24,-2,.64,4,.1)),
            (1.,(0,0,-5,-35,-23,-4,-48,109,35,.92,3,0)),
        ])
        p.root = add(ROOT,(dx,dy)); p.eye = 'narrow'
        p.swipe = .32 <= t <= .60
    elif anim == 'hit':
        k = math.sin(math.pi*(i+1)/(n+1))
        p.root = add(ROOT,(-13*k,-3*k)); p.pitch = -19*k
        p.wing = -30-30*k; p.wrist = -32; p.head = -10*k
        p.eye = 'shut'; p.gape = .7*k; p.thigh = -15; p.shank = 17; p.grip = .45
    elif anim == 'death':
        k = smoothstep(t)
        p.root = add(ROOT,(-12*k,42*k)); p.pitch = -28-111*k
        p.wing = -28-47*k; p.wrist = -33+18*k; p.tail = 21*k
        p.thigh = 5; p.shank = -12; p.foot = -25; p.grip = .3; p.eye = 'shut'
        p.head = -18*k; p.gape = .37; p.opacity = max(0.,1-max(0.,t-.7)/.3)
    elif anim == 'glide':
        p.root = add(ROOT,(0,2*math.sin(a))); p.pitch = 1+2*math.sin(a)
        p.wing = -77+4*math.sin(a); p.wrist = -12; p.tail = 4*math.sin(a)
        p.thigh = -48; p.shank = 109; p.foot = 35; p.grip = .92
    return p


def body_point(p, offset):
    return add(p.root,rot(offset,p.pitch))


def feather(c, a, b, width, color, shaft=None, edge=INK):
    dx,dy = sub(b,a); d = math.hypot(dx,dy) or 1.
    nx,ny = -dy/d,dx/d
    def pt(t,k):
        return (lerp(a[0],b[0],t)+nx*width*k,lerp(a[1],b[1],t)+ny*width*k)
    shape(c,[pt(0,0),pt(.22,-.62),pt(.57,-.70),pt(.88,-.40),pt(.99,-.12),b,
             pt(.91,.45),pt(.55,.74),pt(.18,.51)],color,edge,1.05)
    if shaft:
        line(c,[pt(.18,0),pt(.56,.08),pt(.87,0)],shaft,.9)


def wing_geometry(p, near, view='side'):
    if view=='side':
        shoulder = body_point(p,(-7 if near else 7,-13 if near else -17))
        spread = 20+12*(1-p.grip)
        upper = p.pitch+p.wing+(0 if near else spread)
        hand = upper+p.wrist+(0 if near else 17)
        mirror = False
    elif view=='quarter':
        shoulder = body_point(p,(-13 if near else 17,-15 if near else -18))
        upper,hand = (-51,-83) if near else (44,73)
        mirror = not near
    else:
        shoulder = body_point(p,(-22 if near else 22,-13))
        upper,hand = (-69,-85) if near else (69,85)
        mirror = not near
    wrist = add(shoulder,rot((0,-ARM),upper))
    tip = add(wrist,rot((0,-HAND),hand))
    return shoulder,wrist,tip,upper,hand,mirror


def wing(c,p,near,view):
    name='near' if near else 'far'
    shoulder,wrist,_,upper,hand,mirror=wing_geometry(p,near,view)
    # The front view shows the same illumination on both sides.
    shaded=not near and view!='front'
    col='#594438' if shaded else '#81644e'
    cover='#786552' if shaded else '#a38c73'
    flight=DEEP if shaded else DARK
    shaft='#625a51' if shaded else '#857567'
    def P(q):return (-q[0],q[1]) if mirror else q
    def poly(pts,color,edge=None,w=1.5):shape(c,[P(q) for q in pts],color,edge,w)
    def fe(a,b,w,color,s=None,edge=INK):feather(c,P(a),P(b),w,color,s,edge=edge)
    # The primary fan extends well beyond the wrist, with separated tips.
    with c.part(name+'_hand',at=wrist,degrees=hand,parent=name+'_wing',key=('hand',shaded,mirror)):
        tips=[(-67,-33),(-68,-62),(-55,-89),(-35,-104),(-13,-111),(8,-105),(25,-89),(32,-67)]
        for j,b in enumerate(tips):
            a=(-12+j*3.2,-7-j*3.7)
            fe(a,b,12.2 if j<6 else 10.,flight if j%3 else DARK,shaft)
        poly([(-27,20),(15,15),(23,-10),(21,-36),(13,-57),(1,-64),(-17,-51),(-32,-20)],col,INK,1.1)
        # Two overlapping rows of short coverts conceal the primary roots.
        for j in range(7):
            fe((11-j*4,-9-j*5),(-25-j*2,-35-j*5),10.1,cover if j%3==0 else col,edge=None)
            line(c,[P((-16-j*2,-27-j*5)),P((-24-j*2,-34-j*5))],flight,1.0)
        poly([(10,15),(18,-13),(15,-36),(6,-55),(-1,-53),(-8,-25),(-11,4)],cover)
        for j in range(4):
            fe((10-j*4,-12-j*9),(-12-j*4,-26-j*9),6.4,col,edge=None)
    with c.part(name+'_wing',at=shoulder,degrees=upper,parent='torso',key=('wing',shaded,mirror)):
        # Broad inner wing, tapering at the wrist. Secondaries overlap, but
        # their separate rounded distal ends give the trailing edge a fan.
        for j in range(9):
            y=4-j*8.3
            fe((-5,y),(-46-2.1*j,y-17-2*j),13.5 if j<7 else 11.5,flight if j%3 else DARK,shaft)
        poly([(-27,15),(12,10),(26,-13),(23,-36),(15,-59),(7,-82),(-10,-85),(-27,-61),(-37,-32),(-37,-9)],col,INK,1.1)
        poly([(10,5),(22,-15),(18,-39),(8,-66),(-2,-76),(-10,-57),(-15,-23),(-23,-4)],cover)
        for j in range(8):
            y=3-j*9
            fe((-7,y-7),(-38-j*.9,y-18),10.1,col if j%3 else cover,edge=None)
            line(c,[P((-24-j*.9,y-12)),P((-34-j*.9,y-17)),P((-38-j*.9,y-18))],flight,1.1)
        for j in range(5):
            y=-10-j*12
            fe((6,y),(-18,y-12),7.0,cover if j%2 else col,edge=None)


def tail(c,p,view):
    offset=(-50,9) if view=='side' else (-19,12) if view=='quarter' else (0,18)
    root=body_point(p,offset)
    with c.part('tail',at=root,degrees=p.pitch+p.tail,parent='torso',key=('tail',view)):
        if view=='front':
            for j in range(7):
                x=(j-3)*8
                feather(c,(x*.28,0),(x,45-abs(j-3)*2),7.5,DARK,LIGHT)
            for y in (23,34):line(c,[(-22,y-3),(0,y),(22,y-3)],CREAM,2.8)
        else:
            length=78 if view=='side' else 49
            for j in range(6):
                y=(j-2.5)*7.0
                feather(c,(0,y*.5),(-length+abs(j-2.5)*2,y+4),10.1,DARK if j%2 else FAR,shaft=LIGHT)
            for x in (-length*.46,-length*.75):
                line(c,[(x,-17),(x-3,0),(x,21)],CREAM,2.3)


def torso(c,p,view):
    with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
        if view=='side':
            outline=[(-60,1),(-47,-16),(-20,-31),(10,-34),(36,-29),(53,-17),(59,3),(55,25),(39,45),(14,48),(-18,36),(-42,20)]
            back=[(-54,-2),(-39,-18),(-15,-27),(11,-29),(35,-22),(29,-10),(5,-14),(-24,-8)]
            belly=[(-45,10),(-19,14),(4,6),(33,-4),(54,0),(55,21),(39,42),(14,45),(-14,33),(-34,19)]
            marks=[(-19,19),(-5,20),(9,14),(24,9),(38,7),(1,31),(16,27),(31,23)]
        elif view=='quarter':
            outline=[(-47,0),(-35,-22),(-12,-32),(16,-33),(39,-20),(48,1),(43,25),(23,42),(-9,40),(-35,24)]
            back=[(-43,-5),(-27,-25),(-4,-29),(20,-26),(25,-13),(0,-14),(-24,-10)]
            belly=[(-32,8),(-9,1),(22,-4),(44,2),(40,23),(20,39),(-7,36),(-28,23)]
            marks=[(-17,10),(0,9),(16,6),(31,6),(-8,26),(9,26),(25,20)]
        else:
            outline=[(-46,-6),(-35,-27),(0,-33),(35,-27),(46,-6),(42,24),(24,42),(0,47),(-24,42),(-42,24)]
            back=[(-40,-8),(-25,-26),(0,-30),(25,-26),(40,-8),(0,-15)]
            belly=[(-36,-1),(-21,-9),(0,-11),(21,-9),(36,-1),(30,27),(0,43),(-30,27)]
            marks=[(-23,4),(-8,3),(8,3),(23,4),(-17,20),(0,17),(17,20),(-8,32),(8,32)]
        shape(c,outline,BODY,INK,2.2)
        shape(c,back,MID)
        shape(c,belly,LIGHT)
        # Broken, tapered chest markings follow the feather direction, rather
        # than forming a row of separate pale dots.
        for j,(x,y) in enumerate(marks):
            d=-1 if view=='side' else 0
            shape(c,[(x-4,y-5),(x+3,y-4),(x+4+d*2,y+2),(x+d*4,y+8),(x-3+d*2,y+2)],MID if j%3 else BODY)
        for x,y in ([(-41,-7),(-25,-17),(-8,-22),(13,-22),(-35,9)] if view=='side' else [(-31,-7),(27,-7),(-25,3),(24,3)]):
            line(c,[(x+10,y-4),(x+2,y),(x-7,y+4)],GOLD,1.1)


def leg_geometry(p,near,view='side'):
    if view=='side':
        hip=body_point(p,(-3 if near else -24,24 if near else 18))
        reach=1.-p.grip
        a=p.pitch+p.thigh+(0 if near else 9+7*reach)
        b=p.pitch+p.shank+(0 if near else -10+12*reach)
    elif view=='quarter':
        hip=body_point(p,(-10 if near else 20,27 if near else 22));a,b=-9,9
    else:
        hip=body_point(p,(-21 if near else 21,29));a,b=12 if near else -12,-8 if near else 8
    knee=add(hip,rot((0,THIGH),a));foot=add(knee,rot((0,SHANK),b))
    return hip,knee,foot,a,b


def claw_outline(start,angle,length,width):
    return [add(start,rot(q,angle)) for q in [(0,-width*.55),(length*.54,-width*.68),(length*.89,-width*.2),
            (length*.94,width*.57),(length*.60,width*1.40),(length*.45,width*1.44),
            (length*.62,width*.52),(length*.28,width*.40),(0,width*.45)]]


def claw(c,start,angle,length,width):
    def T(q):return add(start,rot(q,angle))
    shape(c,claw_outline(start,angle,length,width),CLAW,INK,1.0)
    line(c,[T((length*.12,-width*.3)),T((length*.55,-width*.34)),T((length*.76,width*.02))],CLAW_LIGHT,.9)


def side_digits(grip):
    for j,(angle,length) in enumerate([(-29,25),(4,30),(36,24),(164,22)]):
        a=angle+(grip*24 if j<3 else -grip*17)
        base=(4,2) if j<3 else (-3,1)
        joint=add(base,rot((length*.58,0),a))
        bend=a+(grip*55 if j<3 else -grip*43)
        tip=add(joint,rot((length*.42,0),bend))
        yield base,joint,tip,a,bend+(12 if j<3 else -12),19 if j in (1,3) else 16


def talon_hitbox():
    frames=[{'poly':[]} for _ in range(STOOP_FRAMES)]
    for i in STOOP_CONTACT:
        p=pose('attack_side',i,STOOP_FRAMES)
        points=[]
        for near in (True,False):
            _,_,foot,_,_=leg_geometry(p,near)
            digits=list(side_digits(p.grip))
            local=[(-6,-5),(5,-6),(6,7),(-6,6)]
            for _,_,tip,_,angle,length in digits[:3]:
                local.extend(claw_outline(tip,angle,length,5.2))
            points.extend(add(foot,rot(v,p.pitch+p.foot)) for v in local)
        frames[i]['poly']=convex_hull(points)
    return {'frames':frames,'poly':convex_hull(point for frame in frames for point in frame['poly'])}


def foot_art(c,near,view,grip):
    shade=not near and view!='front'
    col=FOOT_DARK if shade else FOOT
    light=FOOT if shade else FOOT_LIGHT
    # Three forward digits and an opposing hallux. Curl the distal joints.
    if view=='front':
        digits=[(-.9,14),(0.,21),(.9,17),(-2.55 if near else 2.55,12)]
        for j,(a,L) in enumerate(digits):
            theta=math.degrees(a)+90
            start=rot((0,4),math.degrees(a))
            end=add(start,rot((L,0),theta))
            line(c,[start,add(start,rot((L*.58,0),theta)),end],INK,7)
            line(c,[start,end],col,5)
            claw(c,end,theta+18,12,4.2)
        c.oval((0,1),9,8,col,INK,1.3)
        c.oval((-2,-1),4,3,light,None)
    else:
        for j,(base,joint,tip,a,angle,length) in enumerate(side_digits(grip)):
            line(c,[base,joint,tip],INK,9.3 if j==1 else 7.8)
            line(c,[base,joint,tip],col,6.9 if j==1 else 5.7)
            for u in (.30,.68):
                loc=(lerp(base[0],joint[0],u),lerp(base[1],joint[1],u))
                line(c,[add(loc,rot((0,-2.1),a)),add(loc,rot((0,2.1),a))],FOOT_DARK,1.)
            claw(c,tip,angle,length,5.2)
        shape(c,[(-10,-6),(4,-8),(13,-4),(15,3),(6,8),(-7,7),(-12,1)],col,INK,1.5)
        line(c,[(-5,-3),(1,-4),(5,-2)],light,1.3)


def leg(c,p,near,view):
    name='near' if near else 'far'
    hip,knee,foot,a,b=leg_geometry(p,near,view)
    shade=not near and view!='front'
    col=FAR if shade else BODY
    with c.part(name+'_thigh',at=hip,degrees=a,parent='torso',key=('thigh',shade)):
        shape(c,[(-17,-8),(13,-8),(18,5),(15,19),(9,29),(1,35),(-10,29),(-17,15),(-18,3)],col,INK,1.5)
        for j,x in enumerate((-11,-3,6,12)):
            feather(c,(x,5),(x-3,28-abs(j-1)*2),6.5,MID if not shade else FAR_LIGHT,edge=None)
    with c.part(name+'_shank',at=knee,degrees=b,parent=name+'_thigh',key=('shank',shade)):
        shape(c,[(-8,-3),(8,-3),(9,9),(7,23),(9,30),(-9,30),(-8,16)],FOOT_DARK if shade else FOOT,INK,1.5)
        for y in (6,12,18,24):line(c,[(-7,y),(0,y+1),(7,y)],FOOT_DARK,1.3)
        line(c,[(-4,3),(-3,14),(-4,26)],FOOT if shade else FOOT_LIGHT,1.0)
    g=round(p.grip,6) if view=='side' else .26
    angle=p.pitch+p.foot if view=='side' else 0.
    with c.part(name+'_foot',at=foot,degrees=angle,parent=name+'_shank',key=('foot',near,view,g)):
        foot_art(c,near,view,g)


def head(c,p,view):
    if view=='side':
        at=body_point(p,(38,-23)); pitch=p.pitch+p.head
        skull=[(-38,17),(-27,4),(-20,-9),(-9,-17),(9,-20),(23,-17),(30,-8),(29,2),(22,13),(7,18),(-9,22),(-26,23)]
        cap=[(-33,11),(-19,-8),(-7,-15),(10,-17),(24,-14),(14,-11),(-2,-7),(-21,7)]
        cheek=[(-23,9),(-9,-1),(13,-3),(24,5),(15,13),(-1,18),(-18,19)]
        eyes=[(17,-8,4.5,3.7)]
    elif view=='quarter':
        at=body_point(p,(15,-24));pitch=0.
        skull=[(-32,12),(-27,-10),(-15,-22),(-1,-25),(19,-23),(31,-16),(36,-3),(30,12),(12,22),(-8,25),(-24,19)]
        cap=[(-27,-1),(-17,-20),(-1,-25),(19,-22),(29,-14),(11,-15),(-8,-11)]
        cheek=[(-21,4),(-5,-1),(15,-1),(30,6),(19,17),(1,22),(-15,16)]
        eyes=[(25,-11,3.4,3.5),(2,-10,4.9,3.8)]
    else:
        at=body_point(p,(0,-25));pitch=0.
        skull=[(-28,3),(-25,-12),(-16,-19),(0,-21),(16,-19),(25,-12),(28,3),(20,17),(0,25),(-20,17)]
        cap=[(-24,-5),(-16,-17),(0,-20),(16,-17),(24,-5),(0,-13)]
        cheek=[(-23,4),(-12,-2),(0,3),(12,-2),(23,4),(15,17),(0,22),(-15,17)]
        eyes=[(-15,-10,4.9,3.7),(15,-10,4.9,3.7)]
    with c.part('head',at=at,degrees=pitch,parent='torso',key=('head',view)):
        shape(c,skull,NAPE,INK,1.8)
        shape(c,cap,GOLD)
        shape(c,cheek,MID)
        for x,y in ([(-22,1),(-15,-5),(-18,9),(-7,13)] if view!='front' else [(-23,4),(-17,12),(17,12),(23,4)]):
            line(c,[(x+5,y-4),(x,y),(x-4,y+5)],MID,1.4)
        if view=='side':
            for x,y in [(-24,13),(-15,18),(-5,19)]:
                feather(c,(x+6,y-8),(x-9,y+4),4.2,MID,edge=None)
    if view=='side':
        hinge=(25,0); upper=[(-5,-10),(7,-14),(21,-12),(33,-5),(36,4),(32,14),(25,20),(23,18),(27,6),(12,2),(-5,3)]
        lower=[(-4,-1),(8,-1),(22,4),(17,8),(6,8),(-5,5)]
        cere=[(-5,-10),(5,-12),(9,-7),(8,2),(-5,3)]
        tip=[(21,-11),(33,-5),(36,4),(32,14),(25,20),(23,18),(27,6),(18,1)]
    elif view=='quarter':
        hinge=(25,0); upper=[(-11,-10),(-3,-13),(11,-11),(23,-3),(22,7),(14,15),(10,12),(13,5),(0,4),(-12,2)]
        lower=[(-10,-1),(5,-1),(18,6),(10,11),(-1,8),(-11,5)]
        cere=[(-11,-10),(-3,-13),(9,-10),(12,-3),(7,3),(-11,3)]
        tip=[(12,-8),(23,-3),(22,7),(14,15),(10,12),(13,5)]
    else:
        hinge=(0,-1);upper=[(-12,-8),(-7,-14),(0,-16),(7,-14),(12,-8),(10,4),(5,13),(0,16),(-5,13),(-10,4)]
        lower=[(-10,0),(10,0),(7,9),(0,13),(-7,9)]
        cere=[(-12,-8),(-7,-14),(0,-16),(7,-14),(12,-8),(8,-1),(0,1),(-8,-1)]
        tip=[(-9,3),(0,0),(9,3),(5,13),(0,16),(-5,13)]
    jaw=add(at,rot(hinge,pitch))
    with c.part('mandible',at=jaw,degrees=pitch+33*p.gape,parent='head',key=('mandible',view)):
        shape(c,lower,BILL_DARK,INK,1.3)
    if p.gape>.04:
        with c.part('mouth',at=jaw,degrees=pitch,parent='head',key=('mouth',round(p.gape,6))):
            shape(c,[(-4,1),(21,4),(15,5+12*p.gape),(2,5+6*p.gape)],MOUTH,INK,1.)
    with c.part('bill',at=jaw,degrees=pitch,parent='head',key=('bill',view)):
        shape(c,upper,BILL,INK,1.5)
        shape(c,cere,CERE)
        shape(c,tip,BILL_DARK)
        if view=='front':
            for x in (-5,5):c.oval((x,-7),2.2,1.25,DARK,None,angle=25 if x<0 else -25)
            line(c,[(0,-10),(1,-1),(0,8)],BILL_LIGHT,1.3)
        else:
            c.oval((2,-6),2.5,1.2,DARK,None,angle=18)
            line(c,[(9,-9),(18,-6),(23,-1)],BILL_LIGHT,1.6)
            line(c,[(18,-5),(25,0),(23,8)],'#938580',.9)
    with c.part('eyes',at=at,degrees=pitch,parent='head',key=('eyes',view,p.eye)):
        for x,y,rx,ry in eyes:
            if p.eye=='shut':
                line(c,[(x-rx,y),(x,y+1),(x+rx,y)],INK,1.6)
                continue
            r=ry*({'open':1.,'narrow':.72,'wide':1.15}[p.eye])
            c.oval((x,y),rx+1,r+1,DARK,INK,.8)
            c.oval((x,y),rx,r,IRIS,None)
            px=x+(1.1 if view!='front' else 0)
            c.disk((px,y+.4),r*.65,INK,None)
            c.disk((px-1,y-1.1),1.1,'#fff4ce',None)
            # The brow follows the beak, not the screen.
            d=(1 if view!='front' or x<0 else -1)
            shape(c,[(x-d*rx-3,y-3),(x-d*rx*.55,y-r-4),(x+d*rx*.6,y-r-1),(x+d*rx+2,y+1),(x+d*rx*.3,y-r*.05),(x-d*rx*.8,y-r*.7)],MID)
            line(c,[(x-d*rx-1,y-2),(x-d*rx*.35,y-r-1),(x+d*rx+1,y-.5)],DARK,1.5)
    return at


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':
        p=Pose(root=(turn_center(),ROOT[1]),pitch=0,grip=.26,head=0)
    c=PartScene(sys.modules[__name__],subpixel=True)
    c.contour=CARTOON
    wing(c,p,False,view)
    tail(c,p,view)
    leg(c,p,False,view)
    torso(c,p,view)
    leg(c,p,True,view)
    wing(c,p,True,view)
    at=head(c,p,view)
    t=frame_phase(i,n,anim in LOOPS)
    if p.alarm:
        with c.part('notice_mark',at=add(at,(26,-49)),key='notice'):
            c.poly([(-3,-9),(3,-9),(2,2),(-2,2)],'#d14b38',INK,1.1)
            c.disk((0,7),2.5,'#d14b38',INK,1.)
    if p.swipe:
        _,_,ft,_,_=leg_geometry(p,True)
        with c.part('talon_sweep',at=add(ft,(27,0)),degrees=p.pitch-7,key='sweep'):
            for j in range(3):line(c,[(-9,-14+j*7),(7,-6+j*7),(19,5+j*7)],(244,222,165,166),2.1)
        with c.part('speed',at=add(p.root,(-83,-12)),key='speed'):
            for j in range(3):c.line([(-30+j*4,j*12-11),(3,j*12-15)],(238,221,199,135),1.9)
    if anim in ('hit','death'):
        for j,(x,y,dx,dy) in enumerate([(-49,-27,-24,-26),(-64,11,-22,-12),(-13,-48,-11,-28),(33,20,21,-12),(17,-55,12,-14)]):
            with c.part(f'loose_feather_{j}',at=add(p.root,(x+dx*t,y+dy*t)),degrees=30+j*45+90*t,key=('loose_feather',j%2)):
                feather(c,(7,0),(-12,-3),4.,LIGHT if j%2 else DARK,shaft=MID)
    return c,p


@cache
def turn_center():
    c,_=draw_scene('idle',0,6)
    return c.visible_center_x()


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        if view=='side':c,_=draw_scene('idle',0,6)
        else:c,_=draw_scene('idle',0,6,view)
        im=c.finish()
        if i<2:
            out=Image.new('RGBA',FRAME_SIZE)
            rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),(int(2*turn_center()-FRAME_SIZE[0]),0))
            return out
        return im
    c,p=draw_scene(anim,i,n);im=c.finish()
    return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im


_render_frame=render_frame


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    animation_key_map={name:name for name,_,_ in ROWS},
                    attack_hitboxes={'attack_side':talon_hitbox()},
                    parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
