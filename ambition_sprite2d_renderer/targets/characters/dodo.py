"""Flightless dodo with a hinged bill, small wings and ground-bird legs.

The art is a stylized reconstruction, not a claim about exact plumage.
The motion is local to the actor. The game controls world movement.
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
from ...authoring.part_scene import PartScene
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.measure import visible_bbox

TARGET_NAME = 'dodo'
FRAME_SIZE = (320, 256)
GROUND = 246.
ROOT = (136., 167.)
ROWS = [('idle', 8, 120), ('walk', 12, 85), ('run', 12, 62),
        ('turnaround', 5, 85), ('notice', 6, 90), ('forage', 10, 100),
        ('windup', 4, 90), ('attack_side', 6, 75), ('hit', 4, 85),
        ('death', 8, 110), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'forage', 'death_idle'}
TWEENS = [name for name, _, _ in ROWS if name not in ('turnaround', 'death_idle')]
WALK = Gait(29., .64, 9., swing='cosine')
RUN = Gait(42., .52, 14., swing='cosine')
UPPER, LOWER = 27., 32.
NECK_LENGTH = 49.

ACTOR_METADATA = {
    'actor': {'character_id': 'dodo', 'display_name': 'Dodo'},
    'body': {'body_plan': 'AvianBiped', 'body_kind': 'Standard',
             'mass_class': 'Medium', 'locomotion_hint': 'Walk',
             'traits': ['animal', 'bird', 'ground_bird', 'flightless', 'dodo']},
    'brain': {'default_preset': 'patrol_peaceful'},
    'actions': {'default_preset': 'peaceful'},
    'capabilities': {'traversal': {'walk': True}},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {key: {'animation': clip, 'events': []} for key, clip in [
        ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
        ('locomotion.turnaround', 'turnaround'), ('combat.hurt', 'hit'),
        ('combat.death', 'death'), ('emote.taunt', 'notice')]},
    'tags': ['animal', 'bird', 'flightless', 'dodo', 'history'],
    'authoring_description': 'A flightless Mauritian pigeon relative with a curved bill, '
                             'small wings, strong feet and a short pale tail. It forages '
                             'on the ground and can run or defend itself with its bill.',
}

INK = '#393634'
PLUME = '#92969c'
MID = '#a3a6aa'
LIGHT = '#c4c3bd'
SHADE = '#747983'
DEEP = '#555a64'
BREAST = '#b6ab9b'
BREAST_SHADE = '#928980'
TAIL = '#ded4bd'
TAIL_SHADE = '#aaa494'
FACE = '#696e6c'
FACE_LIGHT = '#888b80'
BILL = '#75766a'
BILL_TIP = '#9c8b60'
BILL_LIGHT = '#c1ac7d'
BILL_DARK = '#53544e'
JAW = '#b4a380'
LEG = '#bda076'
LEG_DARK = '#867251'
LEG_LIGHT = '#d9bf96'
CLAW = '#50483c'
IRIS = '#d9b665'


def shape(c, pts, fill, edge=None, width=1.6):
    c.poly(catmull_rom_path(pts, steps=7), fill, edge, width)


def line(c, pts, color, width=1.1):
    c.line(catmull_rom_path(pts, closed=False, steps=7), color, width)


def feather(c, a, b, width, col, shaft=None):
    """Draw a round tapered feather along its shaft."""
    dx, dy = sub(b, a)
    length = math.hypot(dx, dy)
    ux, uy = dx/length, dy/length
    nx, ny = -uy, ux
    def q(t, w):
        return (a[0]+dx*t+nx*w, a[1]+dy*t+ny*w)
    shape(c, [q(0,0),q(.24,-width*.46),q(.66,-width*.50),q(.93,-width*.25),
              b,q(.94,width*.30),q(.62,width*.49),q(.22,width*.40)], col)
    if shaft:
        line(c, [q(.24,-.25),q(.57,.2),q(.86,0)], shaft, .85)


@dataclass
class Pose:
    root: tuple[float, float] = ROOT
    pitch: float = 0.
    neck_angle: float = 17.
    head_pitch: float = 4.
    gape: float = 0.
    wing: float = 0.
    tail: float = 0.
    eye: str = 'open'
    gait: Gait | None = None
    phase: float = 0.
    collapse: float = 0.


def ease(t):
    t=max(0.,min(1.,t))
    return t*t*(3-2*t)


def pose(anim, i, n):
    t = frame_phase(i, n, anim in LOOPS)
    a = math.tau*t
    p = Pose()
    if anim == 'idle':
        p.root = (ROOT[0], ROOT[1]+.7*math.sin(a))
        p.neck_angle = 17+4*math.sin(a+.4)
        p.head_pitch = 4+3*math.sin(a+.8)
        p.tail = 4*math.sin(a+.5)
        p.eye = 'shut' if i==n-2 else 'open'
    elif anim in ('walk', 'run'):
        running = anim == 'run'
        p.gait = RUN if running else WALK
        p.phase = t
        p.root = (ROOT[0], ROOT[1]-(3.5 if running else 1.8)*abs(math.sin(a)))
        p.pitch = (9 if running else 2)+2*math.sin(a)
        p.neck_angle = (43 if running else 21)+7*math.sin(2*a+.4)
        p.head_pitch = 4+4*math.sin(2*a)
        p.wing = .25 if running else .05
        p.tail = 8*math.sin(a)
    elif anim == 'notice':
        k=ease(t*1.5)
        p.root=(ROOT[0],ROOT[1]-3*k)
        p.neck_angle=17-21*k
        p.head_pitch=4-9*k
        p.wing=.6*k
        p.eye='wide'
        p.gape=.3*k
    elif anim == 'forage':
        k=math.sin(math.pi*t)**2
        p.root=(ROOT[0]+2*k,ROOT[1]+3*k)
        p.pitch=14*k
        p.neck_angle=17+101*k
        p.head_pitch=4+42*k
        p.gape=.28*max(0.,math.sin(2*a))*k
        p.tail=-14*k
    elif anim == 'windup':
        k=ease(t)
        p.root=(ROOT[0]-3*k,ROOT[1]+1*k)
        p.pitch=-5*k
        p.neck_angle=17-33*k
        p.head_pitch=4-11*k
        p.wing=.28+.3*k
        p.gape=.25*k
        p.eye='narrow'
    elif anim == 'attack_side':
        k=math.sin(math.pi*t)**1.2
        p.root=(ROOT[0]+6*k,ROOT[1]+2*k)
        p.pitch=13*k
        p.neck_angle=17+74*k
        p.head_pitch=4+18*k
        p.gape=.1+.75*k
        p.wing=.35*k
        p.eye='narrow'
    elif anim == 'hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        p.root=(ROOT[0]-5*k,ROOT[1])
        p.pitch=-7*k
        p.neck_angle=17-19*k
        p.head_pitch=-11*k
        p.wing=.7*k
        p.eye='shut'
    elif anim in ('death','death_idle'):
        k=1. if anim=='death_idle' else ease(t)
        p.root=(ROOT[0]-4*k,ROOT[1]+20*k)
        p.pitch=24*k
        p.neck_angle=17+83*k
        p.head_pitch=4+23*k
        p.wing=.32*k
        p.eye='shut'
        p.tail=-15*k
        p.collapse=k
    return p


def body(c,p,view):
    with c.part('body',at=p.root,degrees=p.pitch,key=('body',view)):
        if view=='side':
            outline=[(-65,-6),(-61,-27),(-43,-43),(-16,-49),(12,-45),(37,-34),
                     (50,-21),(59,-12),(62,6),(54,25),(39,38),(19,45),
                     (-8,47),(-32,41),(-53,28),(-65,12)]
            shade=[(-62,7),(-39,22),(-14,30),(17,29),(44,18),(58,1),
                   (55,25),(35,39),(6,46),(-27,41),(-53,26)]
            breast=[(22,-32),(44,-24),(58,-9),(59,8),(49,28),(33,38),
                    (18,35),(11,23),(17,4)]
            dorsal=[(-56,-17),(-40,-35),(-14,-43),(13,-38),(33,-29),
                    (6,-28),(-22,-24),(-44,-11)]
        elif view=='quarter':
            outline=[(-53,-8),(-46,-30),(-27,-45),(-2,-49),(23,-40),(44,-27),
                     (57,-9),(59,10),(48,29),(25,42),(0,46),(-27,39),(-45,25),(-54,8)]
            shade=[(-50,4),(-31,21),(-3,31),(26,25),(49,12),(56,17),(38,37),(8,45),(-27,38),(-45,24)]
            breast=[(5,-35),(26,-30),(47,-17),(57,0),(50,21),(30,38),(7,40),(-9,25),(-8,0)]
            dorsal=[(-45,-15),(-29,-35),(-5,-43),(18,-34),(35,-23),(8,-26),(-22,-20)]
        else:
            outline=[(-48,-3),(-41,-25),(-25,-41),(0,-49),(25,-41),(41,-25),
                     (48,-3),(46,17),(34,35),(12,44),(0,46),(-12,44),(-34,35),(-46,17)]
            shade=[(-46,8),(-29,25),(0,34),(29,25),(46,8),(35,34),(0,45),(-35,34)]
            breast=[(-25,-31),(0,-37),(25,-31),(36,-15),(39,8),(27,29),(0,40),(-27,29),(-39,8),(-36,-15)]
            dorsal=[(-38,-17),(-23,-36),(0,-44),(23,-36),(38,-17),(0,-25)]
        shape(c,outline,PLUME,INK,2.2)
        shape(c,shade,SHADE)
        shape(c,dorsal,MID)
        shape(c,breast,BREAST)
        # Small, overlapping contour feathers. Do not outline each feather.
        if view=='side':
            for j,(x,y) in enumerate([(-47,-22),(-31,-32),(-13,-34),(5,-30),
                                      (-52,-7),(-38,-10),(-21,-13),(-6,-13),
                                      (-42,9),(-26,16),(-8,20),(13,22)]):
                feather(c,(x+6,y-3),(x-6,y+9),9,(MID,PLUME,MID,PLUME)[j%4])
            for x,y in [(45,-13),(44,-1),(39,11),(29,20),(20,26)]:
                line(c,[(x-7,y),(x-3,y+4),(x+2,y+3)],BREAST_SHADE,.95)
        else:
            for x,y in [(-20,-12),(-8,-16),(8,-16),(22,-12),(-23,1),(-9,5),(9,5),(23,1),(-13,19),(13,19)]:
                line(c,[(x-5,y),(x,y+3),(x+5,y)],BREAST_SHADE,.9)


def tail(c,p,view):
    offset=(-55,-23) if view=='side' else (-40,-24) if view=='quarter' else (0,-34)
    at=add(p.root,rot(offset,p.pitch))
    with c.part('tail',at=at,degrees=p.pitch+p.tail,parent='body',key=('tail',view)):
        if view=='front':
            tips=[(-12,-18),(-5,-23),(4,-25),(12,-18)]
        else:
            tips=[(-28,2),(-31,-8),(-27,-17),(-18,-21),(-10,-17)]
        for j,tip in enumerate(tips):
            feather(c,(2,-2),tip,13 if view!='front' else 9,TAIL_SHADE if j==0 else TAIL)
            # A short curved rim indicates the soft tuft, not a rooster fan.
            if view!='front' and j>0:
                line(c,[(tip[0]+5,tip[1]+4),tip,(tip[0]+5,tip[1]-3)],TAIL_SHADE,1.1)


def wing(c,p,near,view):
    name='near_wing' if near else 'far_wing'
    if view=='side':
        offset=(-3,-22) if near else (8,-26)
    elif view=='quarter':
        offset=(-21,-21) if near else (32,-22)
    else:
        offset=(-26,-12) if near else (26,-12)
    at=add(p.root,rot(offset,p.pitch))
    side=1 if view=='front' and not near else -1
    if view=='side' and not near:
        side=-1
    angle=p.pitch+(32*p.wing if side<0 else -32*p.wing)
    with c.part(name,at=at,degrees=angle,parent='body',key=('wing',near,view)):
        # The very small wing folds down and back, clear of the tail.
        pts=[(8,-5),(-4,-10),(-16,-6),(-24,5),(-32,20),(-34,36),
             (-26,34),(-20,37),(-14,32),(-7,33),(2,24),(12,11),(14,1)]
        if view=='front' and not near:
            pts=[(-x,y) for x,y in pts]
        col=SHADE if near or view=='front' else DEEP
        shape(c,pts,col,INK,1.35)
        for j in range(5):
            x=-8-j*3.8
            end=(x-6,29-j*.30)
            start=(x+6,5+j*.8)
            if view=='front' and not near:
                start=(-start[0],start[1]);end=(-end[0],end[1])
            feather(c,start,end,9, (TAIL_SHADE,TAIL,MID,MID,TAIL_SHADE)[j] if near or view=='front' else SHADE)
        top=[(8,-4),(-4,-7),(-15,-2),(-22,8),(-16,17),(-7,19),(4,14),(11,6)]
        if view=='front' and not near:
            top=[(-x,y) for x,y in top]
        shape(c,top,MID if near or view=='front' else SHADE)
        for j in range(3):
            x=-13+j*9
            if view=='front' and not near:
                x=-x
            line(c,[(x-4,5),(x,10),(x+3,11)],SHADE,.9)


def neck_geometry(p,view):
    off=(38,-23) if view=='side' else (23,-29) if view=='quarter' else (0,-33)
    base=add(p.root,rot(off,p.pitch))
    angle=p.neck_angle+p.pitch*.32 if view=='side' else (9. if view=='quarter' else 0.)
    return base,add(base,rot((0,-NECK_LENGTH),angle)),angle


def neck(c,base,angle,view):
    with c.part('neck',at=base,degrees=angle,parent='body',key=('neck',view)):
        pts=[(-22,11),(-23,-3),(-19,-18),(-14,-33),(-14,-51),
             (10,-55),(15,-41),(13,-27),(20,-6),(25,10),(9,21),(-9,21)]
        if view=='front':
            pts=[(-20,12),(-17,-5),(-14,-30),(-14,-51),(14,-51),
                 (14,-30),(17,-5),(20,12),(0,21)]
        shape(c,pts,BREAST)
        if view=='front':
            shape(c,[(-14,-51),(-6,-49),(-9,-28),(-15,-12),(-17,-4),
                     (-17,-13),(-14,-30)],PLUME)
            shape(c,[(14,-51),(6,-49),(9,-28),(15,-12),(17,-4),
                     (17,-13),(14,-30)],PLUME)
        else:
            shape(c,[(-14,-51),(3,-53),(-5,-36),(-9,-20),(-16,-9),
                     (-20,0),(-22,-4),(-19,-18),(-14,-33)],PLUME)
        # Edge only the exposed neck. The base overlaps the breast with no
        # transverse line, so that the contour reads as one animal.
        line(c,[(-22,-4),(-19,-18),(-14,-33),(-14,-49)],INK,1.65)
        line(c,[(14,-48),(13,-28),(19,-9),(24,8)],INK,1.65)
        for j in range(4):
            y=-42+j*11
            line(c,[(-11,y),(-6,y+4),(-1,y+3)],SHADE,.9)


def head(c,at,p,view):
    pitch=p.head_pitch if view=='side' else 0.
    with c.part('head',at=at,degrees=pitch,parent='neck',key=('head',view)):
        if view=='side':
            outline=[(-22,-3),(-19,-17),(-7,-26),(7,-26),(19,-20),(25,-9),
                     (24,6),(14,17),(0,21),(-14,15),(-21,6)]
            mask=[(-3,-13),(8,-19),(19,-15),(25,-7),(26,5),(18,13),(6,12),(-3,5)]
        elif view=='quarter':
            outline=[(-23,-3),(-19,-17),(-7,-26),(9,-26),(22,-18),(27,-7),
                     (27,7),(15,18),(-1,21),(-16,15)]
            mask=[(-6,-12),(8,-19),(22,-15),(27,-7),(27,7),(16,15),(2,12),(-8,5)]
        else:
            outline=[(-23,-1),(-19,-17),(-8,-25),(0,-27),(8,-25),(19,-17),(23,-1),
                     (19,13),(9,19),(0,21),(-9,19),(-19,13)]
            mask=[(-20,-8),(-13,-16),(0,-14),(13,-16),(20,-8),(18,8),(8,14),(-8,14),(-18,8)]
        shape(c,outline,MID)
        # No dark line across the lower neck attachment.
        if view=='front':
            line(c,outline[:-2],INK,1.9)
        else:
            line(c,outline[:9],INK,1.9)
        shape(c,[(-18,-7),(-12,-19),(0,-23),(11,-21),(7,-15),(-5,-12),(-13,-1)],LIGHT)
        shape(c,mask,FACE,INK,1.15)
        shape(c,[(-1,-10),(7,-16),(16,-12),(12,-6),(3,-4)],FACE_LIGHT)
        for x,y in [(-16,1),(-12,8),(-8,12)]:
            if view!='front':
                line(c,[(x-3,y-3),(x,y),(x+2,y+2)],SHADE,.9)
    hinge=(15,5) if view=='side' else (15,6) if view=='quarter' else (0,7)
    jaw=add(at,rot(hinge,pitch))
    with c.part('jaw',at=jaw,degrees=pitch+25*p.gape if view!='front' else pitch,
                parent='head',key=('jaw',view)):
        if view=='front':
            pts=[(-15,-3),(15,-3),(13,5),(6,12),(0,14),(-6,12),(-13,5)]
        else:
            length=42 if view=='side' else 29
            pts=[(-6,-2),(8,-2),(length*.65,-1),(length,2),(length-4,9),
                 (length*.55,13),(9,10),(-6,5)]
        shape(c,pts,JAW,INK,1.9)
        if view!='front':
            line(c,[(0,6),(12,8),(length*.72,8)],BILL_LIGHT,1.3)
    with c.part('bill',at=at,degrees=pitch,parent='head',key=('bill',view)):
        if view=='side':
            pts=[(14,-12),(26,-11),(39,-7),(52,-6),(63,-1),(66,8),(63,17),
                 (58,20),(56,10),(46,7),(30,7),(16,8),(11,2)]
            tip=[(45,-6),(54,-6),(63,-1),(66,8),(63,17),(58,20),(56,10),(46,7),(43,1)]
            nostril=(34,-3.5)
        elif view=='quarter':
            pts=[(10,-11),(23,-11),(31,-7),(43,-3),(48,6),(46,14),(40,19),(35,12),
                 (26,9),(13,9),(8,4)]
            tip=[(29,-7),(43,-3),(48,6),(46,14),(40,19),(35,12),(28,9),(26,2)]
            nostril=(23,-3)
        else:
            pts=[(-15,-10),(-9,-15),(0,-16),(9,-15),(15,-10),(19,1),(15,11),
                 (5,17),(0,21),(-5,17),(-15,11),(-19,1)]
            tip=[(-17,-1),(-10,-4),(0,-5),(10,-4),(17,-1),(15,11),(0,21),(-15,11)]
            nostril=None
        shape(c,pts,BILL,INK,2.)
        shape(c,tip,BILL_TIP)
        if view=='front':
            for x in (-7,7):
                c.oval((x,-5),2.4,1.4,BILL_DARK,None)
            shape(c,[(-8,-2),(0,-5),(8,-2),(5,7),(0,14),(-5,7)],BILL_LIGHT)
            line(c,[(-9,6),(-4,10),(0,16),(4,10),(9,6)],BILL_DARK,1.0)
        else:
            x,y=nostril
            c.oval((x,y),3.,1.8,BILL_DARK,None,angle=15)
            line(c,[(16,-7),(26,-6),(36,-3),(42,-3)],FACE_LIGHT,1.5)
            tx=57 if view=='side' else 40
            line(c,[(tx-7,0),(tx,1),(tx+3,6)],BILL_LIGHT,1.8)
            line(c,[(tx-8,6),(tx-2,8),(tx+2,12)],BILL_DARK,1.0)
    with c.part('eyes',at=at,degrees=pitch,parent='head',key=('eye',view,p.eye)):
        if view=='side':
            specs=[(5,-9,1.)]
        elif view=='quarter':
            specs=[(-5,-9,1.),(20,-12,.60)]
        else:
            specs=[(-13,-9,.88),(13,-9,.88)]
        for x,y,s in specs:
            if p.eye=='shut':
                line(c,[(x-4.5*s,y),(x,y+1*s),(x+4.5*s,y)],INK,1.5)
            else:
                ry={'open':4.3,'wide':5.3,'narrow':2.7}[p.eye]*s
                c.oval((x,y),5.6*s,ry+1.1*s,FACE_LIGHT,INK,1.2)
                c.oval((x,y),4.4*s,ry,IRIS,INK,1.)
                px=x+(.9*s if view!='front' else 0)
                c.oval((px,y),2.25*s,min(ry*.88,2.9*s),INK,None)
                c.disk((px-.6*s,y-1*s),1.0*s,'#f3e5c4',None)
                if p.eye=='narrow':
                    line(c,[(x-5*s,y-3*s),(x+4*s,y-1.5*s)],INK,1.3)


def leg_geometry(p,near,view):
    if view=='side':
        hip_off=(5,22) if near else (-12,19)
        foot_x=ROOT[0]+(13 if near else -19)
    elif view=='quarter':
        hip_off=(-14,23) if near else (22,17)
        foot_x=p.root[0]+(-17 if near else 23)
    else:
        hip_off=(-19,22) if near else (19,22)
        foot_x=p.root[0]+(-22 if near else 22)
    hip=add(p.root,rot(hip_off,p.pitch))
    foot_y=GROUND-10-(2 if view!='front' and not near else 0)
    angle=0.
    if p.gait:
        dx,lift=p.gait.foot_offset(p.phase,0. if near else .5)
        foot_x+=dx;foot_y-=lift
        angle=16*lift/p.gait.lift
    foot_x += p.collapse * (16 if near else -8)
    if view=='front':
        pole=(-1. if near else 1.,0.)
    else:
        pole=(-1.,0.)
    knee,ankle=two_bone_ik_points(hip,(foot_x,foot_y),UPPER,LOWER,pole=pole)
    if view=='front':
        # The backward bend is mostly in depth in this view.
        knee=(hip[0]+(ankle[0]-hip[0])*.38,hip[1]+UPPER*.8)
    elif view=='quarter':
        mid=(hip[0]+ankle[0])/2
        knee=(mid+.58*(knee[0]-mid),knee[1])
    return hip,knee,ankle,angle


def bone_angle(a,b):
    x,y=sub(b,a)
    return math.degrees(math.atan2(-x,y))


def limb(c,name,a,b,length,parent,near,thigh,view):
    col=PLUME if thigh else LEG
    shadow=SHADE if thigh else LEG_DARK
    highlight=MID if thigh else LEG_LIGHT
    if not near and view!='front':
        col,shadow,highlight=shadow,DEEP if thigh else '#65543f',col
    with c.part(name,at=a,degrees=bone_angle(a,b),scale_y=math.dist(a,b)/length,
                parent=parent,key=('limb',thigh,near,view)):
        L=length
        if thigh:
            shape(c,[(-14,-5),(-16,6),(-13,16),(-8,L+4),(-1,L+2),(5,L+4),
                     (9,L-4),(12,11),(13,0),(9,-5)],col,INK,1.7)
            shape(c,[(1,1),(10,6),(7,L-3),(2,L+1),(-3,18)],shadow)
            feather(c,(-8,1),(-7,L-3),8,highlight)
            feather(c,(-1,4),(-1,L-5),7,col)
        else:
            shape(c,[(-6,-5),(-7,2),(-6,L*.48),(-5,L-4),(-7,L+3),
                     (7,L+3),(6,L-3),(5,L*.46),(7,3),(6,-5)],col,INK,1.6)
            line(c,[(-3,1),(-3,L*.42),(-2,L-3)],highlight,1.3)
            for y in range(5,int(L)-3,5):
                line(c,[(-5,y),(0,y+1),(5,y)],shadow,.85)


def foot(c,name,at,angle,near,view,parent):
    col=LEG if near or view=='front' else LEG_DARK
    hi=LEG_LIGHT if near or view=='front' else LEG
    with c.part(name,at=at,degrees=angle,parent=parent,key=('foot',near,view)):
        shape(c,[(-7,-4),(1,-6),(8,-1),(8,5),(1,8),(-7,6),(-9,1)],col,INK,1.4)
        if view=='front':
            toes=[((-3,3),(-12,6),(-17,8)),((0,4),(0,8),(0,10)),((4,3),(12,6),(17,8))]
        elif view=='quarter':
            toes=[((3,0),(21,-1),(25,1)),((3,3),(20,6),(25,8)),((1,5),(11,7),(15,9))]
        else:
            toes=[((2,0),(20,-1),(24,1)),((3,3),(24,5),(28,7)),((1,5),(16,7),(20,9))]
        # The fourth toe (hallux) points back, as in other pigeons.
        if view!='front':
            toes.insert(0,((-4,2),(-12,5),(-16,7)))
        for j,(a,b,tip) in enumerate(toes):
            dx,dy=sub(b,a);length=math.hypot(dx,dy)
            nx,ny=-dy/length,dx/length
            def q(p,w):
                return (p[0]+nx*w,p[1]+ny*w)
            shape(c,[q(a,-2.6),q(b,-2.5),q(b,2.1),q(a,2.6)],col,INK,1.0)
            shape(c,[q(b,-2.1),tip,q(b,2.0)],CLAW,INK,.9)
            line(c,[q(a,-1),q(b,-1)],hi,.9)
            for u in (.45,.72):
                point=(a[0]+dx*u,a[1]+dy*u)
                c.line([q(point,-1.8),q(point,1.8)],LEG_DARK,.65)


def draw_leg(c,p,near,view):
    name='near' if near else 'far'
    hip,knee,ankle,angle=leg_geometry(p,near,view)
    limb(c,name+'_thigh',hip,knee,UPPER,'body',near,True,view)
    limb(c,name+'_shank',knee,ankle,LOWER,name+'_thigh',near,False,view)
    foot(c,name+'_foot',ankle,angle,near,view,name+'_shank')


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':
        p.root=(turn_center(),ROOT[1]);p.pitch=0.
    c=PartScene(sys.modules[__name__],subpixel=True)
    tail(c,p,view)
    draw_leg(c,p,False,view)
    draw_leg(c,p,True,view)
    if view!='front':
        wing(c,p,False,view)
    base,at,angle=neck_geometry(p,view)
    body(c,p,view)
    neck(c,base,angle,view)
    if view=='front':
        wing(c,p,False,view)
    wing(c,p,True,view)
    head(c,at,p,view)
    return c


@cache
def turn_center():
    x0,_,x1,_=visible_bbox(draw_scene('idle',0,8).finish())
    return (x0+x1-1)/2


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=draw_scene('idle',0,8,view).finish()
        if i<2:
            out=Image.new('RGBA',FRAME_SIZE)
            rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),
                                    (int(2*turn_center()-FRAME_SIZE[0]),0))
            return out
        else:
            return im
    else:
        return draw_scene(anim,i,n).finish()


_render_frame=render_frame


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    animation_key_map={name:name for name,_,_ in ROWS},
                    parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
