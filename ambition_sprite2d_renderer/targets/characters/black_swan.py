"""Black swan with a flexible neck, layered plumage and webbed feet.

The original enemy clips keep their names and timings. The neck uses a
fixed-length chain. The feather groups on the wings move with the wings.
Swim and fly are visual clips; the actor's movement remains game-owned.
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
from . import _art_cast_kit as K
from . import _history_americas_kit as A

TARGET_NAME = 'black_swan'
FRAME_SIZE = (432, 256)
GROUND = 247.
ROOT = (203., 194.)
ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 85), ('swim', 12, 95), ('fly', 12, 85)]
LOOPS = set(K.LOOPS) | {'swim', 'fly'}
TWEENS = [name for name, _, _ in ROWS if name != 'turnaround']
WALK = Gait(21., .64, 9., swing='cosine')
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Black Swan', 'budj_bim', 'Avian', 'Medium', 'Light', 'Walk',
    ['bird', 'swan', 'hiss', 'wings', 'lunge'],
    'The black swan of Budj Bim. Its long curved neck, curled black coverts, '
    'white flight feathers and red bill with a pale band distinguish it. '
    'It spreads its wings, draws back its head and lunges with its bill open.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#19191f'
PLUME = '#393842'
DARK = '#27262e'
DEEP = '#222129'
MID = '#45444e'
LIGHT = '#56555f'
CURL = '#72707a'
FAR = '#2f2e36'
FAR_LIGHT = '#41404a'
WHITE = '#eae6dc'
WHITE_SHADE = '#c4c2c0'
BILL = '#c94b43'
BILL_LIGHT = '#e16d5b'
BILL_DARK = '#8e3538'
BAND = '#eee5d5'
LEG = '#48464d'
LEG_LIGHT = '#68636b'
LEG_DARK = '#2a2930'
IRIS = '#b74539'
MOUTH = '#6d303b'

NECK_LENGTHS = (13.,) * 9
NECK_RADII = (17., 14., 10.8, 9.0, 8.4, 8.0, 7.8, 7.6, 8.0, 8.5)
NECK_REST = (58., 36., 10., -17., -29., -18., 7., 38., 67.)
NECK_TALL = (32., 13., -7., -16., -11., -3., 10., 32., 58.)
NECK_COCKED = (54., 16., -37., -65., -48., -8., 33., 69., 88.)
NECK_REACH = (74., 70., 77., 88., 96., 96., 90., 82., 82.)
NECK_FLY = (78., 83., 87., 89., 90., 91., 92., 90., 88.)
NECK_DOWN = (75., 84., 91., 97., 99., 99., 96., 91., 89.)
UPPER, LOWER = 23., 24.


def shape(c, pts, fill, edge=None, w=1.6):
    c.poly(catmull_rom_path(pts, steps=7), fill, edge, w)


def line(c, pts, color, w=1.1):
    c.line(catmull_rom_path(pts, closed=False, steps=7), color, w)


def lerp(a, b, t):
    return a+(b-a)*t


def mix(a,b,t):
    return tuple(lerp(x,y,t) for x,y in zip(a,b))


def ease(t):
    t=min(1.,max(0.,t))
    return t*t*(3-2*t)


def key_angles(t, keys):
    for (ta,a),(tb,b) in zip(keys, keys[1:]):
        if t<=tb:
            return mix(a,b,ease((t-ta)/(tb-ta)))
    return keys[-1][1]


@dataclass
class Pose:
    root: tuple[float,float] = ROOT
    pitch: float = 0.
    neck: tuple = NECK_REST
    head_pitch: float = 12.
    wing: float = 0.
    wing_angle: float = 0.
    gape: float = 0.
    eye: str = 'open'
    walk: float | None = None
    swim: float | None = None
    flight: float | None = None
    sink: float = 0.
    opacity: float = 1.
    alarm: bool = False
    hiss: bool = False


def pose(anim,i,n):
    t=frame_phase(i,n,anim in LOOPS)
    a=math.tau*t
    p=Pose()
    if anim=='idle':
        p.root=(ROOT[0],ROOT[1]+.6*math.sin(a))
        p.neck=tuple(v+3*math.sin(a+j*.4) for j,v in enumerate(NECK_REST))
        p.head_pitch=12+4*math.sin(a+.5)
        p.eye='shut' if i==3 else 'open'
    elif anim=='walk':
        p.root=(ROOT[0],ROOT[1]-1.8*abs(math.sin(a)))
        p.walk=t
        p.pitch=2.4*math.sin(a)
        p.neck=tuple(v+4*math.sin(2*a+j*.4) for j,v in enumerate(mix(NECK_REST,NECK_REACH,.22)))
        p.head_pitch=8+4*math.sin(2*a)
        p.gape=.16*max(0.,math.sin(2*a));p.hiss=p.gape>.08
    elif anim=='notice':
        k=ease(t*1.4)
        p.neck=mix(NECK_REST,NECK_TALL,k)
        p.head_pitch=12-15*k
        p.wing=.57*k;p.wing_angle=47*k
        p.eye='wide';p.alarm=True
    elif anim=='windup':
        p.root=(ROOT[0]-4,ROOT[1]+1)
        p.pitch=-4
        p.neck=tuple(v+2.5*math.sin(2*a+j*.2) for j,v in enumerate(NECK_COCKED))
        p.head_pitch=4.;p.wing=.86;p.wing_angle=52+7*math.sin(2*a)
        p.gape=.45;p.eye='narrow';p.hiss=True
    elif anim=='attack_side':
        k=math.sin(math.pi*t)**1.3
        p.neck=key_angles(t,[(0.,NECK_COCKED),(.34,NECK_REACH),(.57,NECK_REACH),(1.,NECK_REST)])
        p.root=(ROOT[0]+8*k,ROOT[1]-1.2*k)
        p.pitch=6*k-3*(1-t)
        p.head_pitch=4-6*k;p.gape=.2+.75*k;p.eye='narrow'
        p.wing=.85*(1-.4*ease((t-.65)/.35));p.wing_angle=34+32*math.cos(2*math.pi*t)
        p.hiss=k>.4
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        p.root=(ROOT[0]-6*k,ROOT[1]);p.pitch=-6*k
        p.neck=mix(NECK_REST,NECK_TALL,k);p.head_pitch=-12*k
        p.eye='shut';p.wing=.38*k;p.wing_angle=32*k
    elif anim=='death':
        p.sink=ease(t/.8);k=p.sink
        p.root=(ROOT[0]-4*k,ROOT[1]+21*k);p.pitch=3*k
        p.neck=mix(NECK_REST,NECK_DOWN,k);p.head_pitch=9*k
        p.wing=.22*k;p.wing_angle=8*k;p.eye='shut'
        p.opacity=max(0.,1-max(0.,t-.75)/.25)
    elif anim=='swim':
        p.root=(ROOT[0],ROOT[1]+13+.65*math.sin(a))
        p.swim=t;p.neck=tuple(v+3*math.sin(a+j*.3) for j,v in enumerate(NECK_REST))
        p.head_pitch=11+2*math.sin(a)
    elif anim=='fly':
        p.root=(ROOT[0],147.+3*math.cos(a))
        p.flight=t;p.neck=tuple(v+2*math.sin(a+j*.2) for j,v in enumerate(NECK_FLY))
        p.pitch=-3+2*math.sin(a);p.head_pitch=1.
        p.wing=1.;p.wing_angle=25+52*math.cos(a)
    return p


def neck_geometry(p,view):
    if view=='side':
        offset=(36.,-12.); angles=p.neck
    elif view=='quarter':
        offset=(19.,-15.);angles=tuple(v*.55 for v in NECK_REST)
    else:
        offset=(0.,-16.);angles=(0.,)*len(NECK_LENGTHS)
    points=[add(p.root,rot(offset,p.pitch))]
    for length, angle in zip(NECK_LENGTHS,angles):
        points.append(add(points[-1],rot((0.,-length),angle)))
    return points,NECK_LENGTHS


def neck_outline(points,radii):
    # Smooth the centre line, then offset it on both sides. The skeleton
    # keeps its length even when the neck bends into a tight S curve.
    curve=catmull_rom_path(points,closed=False,steps=6)
    r=[lerp(radii[min(j//6,len(radii)-2)],radii[min(j//6+1,len(radii)-1)],(j%6)/6)
       for j in range(len(curve)-1)]+[radii[-1]]
    normals=[]
    for j in range(len(curve)):
        dx,dy=sub(curve[min(j+1,len(curve)-1)],curve[max(j-1,0)])
        d=math.hypot(dx,dy) or 1.
        normals.append((-dy/d,dx/d))
    def edge(k):
        return [(x+nx*rad*k,y+ny*rad*k) for (x,y),(nx,ny),rad in zip(curve,normals,r)]
    return edge(-1),edge(1),edge(-.3),edge(.55)


def draw_neck(c,p,view):
    points,_=neck_geometry(p,view)
    base=points[0]
    local=[sub(q,base) for q in points]
    key=('neck',view,tuple(round(v,5) for q in local for v in q))
    with c.part('neck',at=base,parent='torso',key=key):
        l,r,lmid,rmid=neck_outline(local,NECK_RADII)
        c.poly(l+r[::-1],PLUME,INK,1.75)
        c.poly(lmid+l[::-1],DARK,None)
        c.poly(rmid+lmid[::-1],MID,None)
        c.line(rmid[8:-8],LIGHT,.85)
        # Short feather marks at the neck root, not transverse joint seams.
        if view!='front':
            for j in (4,8,12):
                c.line([lmid[j],lmid[j+3]],LIGHT,.9)
    return points[-1]


def feather(c,a,b,w,col,edge=None,shaft=None):
    dx,dy=sub(b,a);d=math.hypot(dx,dy) or 1
    nx,ny=-dy/d,dx/d
    def pt(t,k):
        return (lerp(a[0],b[0],t)+nx*w*k,lerp(a[1],b[1],t)+ny*w*k)
    shape(c,[pt(0,0),pt(.21,-.68),pt(.65,-.49),pt(.93,-.27),b,
             pt(.93,.34),pt(.55,.62),pt(.17,.55)],col,edge,.95)
    if shaft:
        line(c,[pt(.20,0),pt(.6,.08),pt(.88,0)],shaft,.85)


def flight_feather(c,a,b,w,col,edge):
    dx,dy=sub(b,a);d=math.hypot(dx,dy) or 1.
    nx,ny=-dy/d,dx/d
    def q(t,k):return (lerp(a[0],b[0],t)+nx*w*k,lerp(a[1],b[1],t)+ny*w*k)
    # The broad tip rounds into the trailing edge of the open wing.
    shape(c,[q(0,0),q(.25,-.52),q(.67,-.58),q(.91,-.45),q(1,-.14),
             q(.99,.23),q(.88,.51),q(.53,.60),q(.16,.43)],col,edge,.9)
    line(c,[q(.21,0),q(.59,0),q(.89,-.06)],edge,.65)


def tail(c,p,view):
    if view=='front':
        return
    off=(-46,-6) if view=='side' else (-32,-9)
    at=add(p.root,rot(off,p.pitch))
    with c.part('tail',at=at,degrees=p.pitch,parent='torso',key=('tail',view)):
        scale=1 if view=='side' else .68
        for j in range(5):
            feather(c,(4,4-j*3),(-34*scale-j*1.1,-9-j*3.7),8.,
                    (DARK,PLUME,MID,PLUME,DARK)[j],INK,LIGHT if j==2 else None)


def torso(c,p,view):
    with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
        if view=='side':
            outline=[(-67,-10),(-53,-26),(-29,-34),(0,-35),(27,-31),(45,-19),
                     (52,1),(45,20),(25,30),(-2,32),(-30,26),(-54,15)]
            shade=[(-61,1),(-39,12),(-14,18),(10,18),(36,9),(49,0),(45,19),
                   (25,29),(-3,31),(-30,25),(-51,15)]
            breast=[(27,-25),(43,-17),(49,0),(42,13),(30,18),(18,8),(20,-8)]
        elif view=='quarter':
            outline=[(-53,-10),(-42,-27),(-16,-35),(11,-34),(32,-26),(47,-11),
                     (51,5),(43,23),(25,32),(-3,33),(-28,26),(-45,14)]
            shade=[(-49,1),(-29,14),(0,20),(26,14),(48,0),(43,23),
                   (24,31),(-3,32),(-28,25),(-44,14)]
            breast=[(9,-27),(30,-23),(45,-10),(46,7),(32,20),(12,20),(1,9),(0,-9)]
        else:
            outline=[(-39,-14),(-26,-29),(0,-34),(26,-29),(39,-14),(44,7),
                     (34,24),(18,33),(0,35),(-18,33),(-34,24),(-44,7)]
            shade=[(-40,3),(-22,15),(0,20),(22,15),(40,3),(34,23),(18,32),(0,34),(-18,32),(-34,23)]
            breast=[(-23,-20),(0,-25),(23,-20),(32,-2),(22,15),(0,22),(-22,15),(-32,-2)]
        shape(c,outline,PLUME,INK,2.)
        shape(c,shade,DARK)
        shape(c,breast,MID)
        if view=='front':
            for y,w in [(-5,20),(7,25),(18,16)]:
                line(c,[(-w,y),(0,y+4),(w,y)],PLUME,1.1)
        else:
            for x,y in [(25,-6),(29,2),(22,11),(13,18)]:
                line(c,[(x-7,y-2),(x,y+1),(x+6,y-1)],PLUME,1.05)


def wing(c,p,near,view):
    name=('near' if near else 'far')+'_wing'
    s=p.wing if view=='side' else 0.
    if view=='side':
        at=add(p.root,rot((12,-19) if near else (20,-24),p.pitch))
        angle=p.pitch+p.wing_angle*(1 if near else .72)+(16*s if not near else 0)
        scale=1. if near else .90
    elif view=='quarter':
        at=add(p.root,rot((-5,-17) if near else (21,-25),p.pitch))
        angle=p.pitch+(0 if near else 15);scale=.77 if near else .54
    else:
        at=add(p.root,(-28 if near else 28,-13));angle=0;scale=.38
    col=PLUME if near else FAR
    hi=LIGHT if near else FAR_LIGHT
    dark=DARK if near else DEEP
    with c.part(name,at=at,degrees=angle,parent='torso',key=('wing',view,near,round(s,6))):
        if view=='front':
            sign=-1 if near else 1
            def Q(pts):return [(x*sign,y) for x,y in pts]
            shape(c,Q([(-6,-12),(7,-15),(15,-3),(12,13),(4,28),(-8,22),(-10,6)]),col,INK,1.6)
            for j in range(3):
                line(c,Q([(2+j*2,-4+j*5),(9-j,4+j*5),(6-j,11+j*5)]),hi,1.25)
            return
        def P(q):return (q[0]*scale,q[1]*scale)
        def S(pts):return [P(q) for q in pts]
        # The hand extends from the folded back line. Draw the white
        # primaries and secondaries under the black coverts.
        if s>.025:
            for j in range(10):
                u=j/9
                a=P((-9-56*u,-1-7*u))
                b=P((-19-64*u-38*s*u,12+37*s*math.sin(math.pi*(.18+.70*u))))
                flight_feather(c,a,b,(8.2+3.3*s)*scale,WHITE if near else WHITE_SHADE,
                               WHITE_SHADE if near else '#9f9ea4')
        end=-79-30*s
        outline=[(9,-2),(0,-16),(-24,-20),(-48-11*s,-19),
                 (end,-7-3*s),(end+9,3),(-58-8*s,10+5*(1-s)),
                 (-37,20-3*s),(-15,20),(3,12)]
        shape(c,S(outline),col,INK,1.65)
        shape(c,S([(2,-10),(-21,-16),(-45-10*s,-16),(end+11,-7),(-49,-8),(-21,-5)]),hi)
        shape(c,S([(4,6),(-17,12),(-39,15),(-60-10*s,7),(end+11,1),
                   (-48,15),(-32,18),(-12,19)]),dark)
        # Overlapping curved coverts, with pale curled tips near the back.
        for row in range(3):
            for j in range(4):
                x=-5-15*j-7*row-4*s*j;y=-11+row*8+j*.5
                feather(c,P((x+4,y-4)),P((x-14-5*s,y+5)),(5.1-row*.35)*scale,
                        (MID if (j+row)%3!=2 else col) if near else FAR,
                        dark,None)
                if near:
                    line(c,S([(x-5,y-1),(x-11-5*s,y+1),(x-14-5*s,y+5),(x-10-5*s,y+7)]),CURL if row==0 else LIGHT,1.05)


def leg_geometry(p,near,view):
    if view=='side':
        hip_off=(3 if near else -7,14 if near else 10)
        x=ROOT[0]+(4 if near else -12);y=GROUND-6-(0 if near else 3)
    elif view=='quarter':
        hip_off=(-11 if near else 21,13 if near else 9)
        x=p.root[0]+(-9 if near else 21);y=GROUND-7-(0 if near else 3)
    else:
        hip_off=(-17 if near else 17,14);x=p.root[0]+(-19 if near else 19);y=GROUND-7
    hip=add(p.root,rot(hip_off,p.pitch));angle=0.
    if p.walk is not None:
        dx,lift=WALK.foot_offset(p.walk,0. if near else .5)
        x+=dx;y-=lift;angle=-10*lift/WALK.lift
    if p.swim is not None:
        a=math.tau*(p.swim+(0 if near else .5))
        x=p.root[0]-19+17*math.sin(a);y=p.root[1]+31+3*math.cos(a)
        angle=-14+18*math.cos(a)
    if p.flight is not None:
        x=p.root[0]-35-(6 if not near else 0);y=p.root[1]+24+(3 if near else 0)
        angle=155.
    if p.sink:
        x+=p.sink*(-12 if near else -15);y-=p.sink*8
    knee,ankle=two_bone_ik_points(hip,(x,y),UPPER,LOWER,bend=1. if view=='front' and not near else -1.)
    return hip,knee,ankle,angle


def draw_leg(c,p,near,view):
    name='near' if near else 'far';hip,knee,foot,angle=leg_geometry(p,near,view)
    col=LEG if near else LEG_DARK;hi=LEG_LIGHT if near else LEG
    for j,(a,b,l) in enumerate([(hip,knee,UPPER),(knee,foot,LOWER)]):
        dx,dy=sub(b,a);deg=math.degrees(math.atan2(-dx,dy))
        with c.part(name+('_thigh' if j==0 else '_shank'),at=a,degrees=deg,
                    parent='torso' if j==0 else name+'_thigh',key=('leg',near,j)):
            if j==0:
                shape(c,[(-8,-5),(7,-5),(9,6),(5,l-1),(3,l+4),(-4,l+4),(-7,l-3),(-9,7)],
                      PLUME if near else FAR,INK,1.5)
                line(c,[(-4,3),(-3,11),(-1,l-3)],MID if near else FAR_LIGHT,1.)
            else:
                shape(c,[(-4,-3),(4,-3),(4,l*.36),(3,l-4),(5,l+3),(-4,l+3),(-5,l-3),(-4,l*.45)],col,INK,1.25)
                line(c,[(-2,1),(-1,l*.4),(-2,l-3)],hi,1.)
                for y in range(5,int(l)-3,5):c.line([(-3,y),(3,y+1)],LEG_DARK,.8)
    with c.part(name+'_foot',at=foot,degrees=angle,parent=name+'_shank',key=('foot',near,view)):
        if view=='front':
            pts=[(-4,-3),(4,-3),(7,1),(14,7),(5,6),(0,10),(-6,6),(-14,7),(-7,1)]
            toes=[(14,7),(0,10),(-14,7)]
        elif view=='quarter':
            pts=[(-5,-3),(4,-3),(14,-1),(22,3),(14,4),(14,9),(4,6),(-5,7),(-8,2)]
            toes=[(22,3),(14,9),(-5,7)]
        else:
            pts=[(-4,-3),(3,-3),(12,-1),(23,2),(17,3),(20,5),(9,5),(-5,5),(-8,1)]
            toes=[(23,2),(20,5),(9,5)]
        shape(c,pts,col,INK,1.15)
        for tip in toes:line(c,[(0,1),(tip[0]*.55,tip[1]*.55),tip],hi,.95)


def draw_head(c,p,at,view):
    pitch=p.head_pitch if view=='side' else 0.
    with c.part('head',at=at,degrees=pitch,parent='neck',key=('head',view)):
        if view=='side':
            outline=[(-13,0),(-14,-8),(-9,-14),(2,-16),(12,-12),(17,-5),(15,5),(7,10),(-6,10),(-12,6)]
            cheek=[(-11,-4),(-7,-10),(4,-11),(12,-7),(11,3),(5,7),(-7,6)]
            eyes=[(6,-6,3.8)]
        elif view=='quarter':
            outline=[(-16,0),(-14,-10),(-6,-15),(6,-16),(17,-12),(23,-3),(19,7),(9,12),(-7,11),(-14,6)]
            cheek=[(-12,-6),(-5,-11),(8,-12),(16,-8),(16,2),(7,8),(-8,7)]
            eyes=[(-4,-6,4.0),(15,-8,2.7)]
        else:
            outline=[(-17,-1),(-14,-11),(-7,-16),(0,-17),(7,-16),(14,-11),(17,-1),(13,9),(0,13),(-13,9)]
            cheek=[(-12,-8),(0,-12),(12,-8),(13,2),(0,10),(-13,2)]
            eyes=[(-10,-6,3.6),(10,-6,3.6)]
        shape(c,outline,PLUME,INK,1.75)
        shape(c,cheek,MID)
        line(c,[(-9,-11),(0,-13),(8,-11)],LIGHT,1.25)
    if view=='side':
        hinge=(12,2);upper=[(-2,-6),(5,-6),(15,-4),(26,-2),(28,1),(23,4),(9,3),(-2,3)]
        lower=[(-2,-1),(13,-1),(26,0),(24,3),(10,4),(-2,3)]
        band=[(18,-3.5),(22,-2.8),(22,3.5),(18,3.4)]
        nostril=(8,-2);mouth_tip=(25,2)
    elif view=='quarter':
        hinge=(13,3);upper=[(-7,-6),(2,-7),(13,-4),(23,0),(22,4),(13,6),(-4,4),(-8,0)]
        lower=[(-6,-1),(9,-1),(21,2),(18,5),(7,6),(-5,4)]
        band=[(12,-4),(17,-2),(17,5),(12,6)]
        nostril=(5,-3);mouth_tip=(20,3)
    else:
        hinge=(0,5);upper=[(-11,-6),(-6,-9),(0,-10),(6,-9),(11,-6),(9,3),(0,9),(-9,3)]
        lower=[(-8,0),(8,0),(6,5),(0,7),(-6,5)]
        band=[(-8,2),(0,4),(8,2),(6,5),(0,6),(-6,5)]
        nostril=None;mouth_tip=(0,6)
    jaw=add(at,rot(hinge,pitch))
    with c.part('mandible',at=jaw,degrees=pitch+26*p.gape if view!='front' else 0,parent='head',key=('mandible',view)):
        shape(c,lower,BILL_DARK,INK,1.2)
    if p.gape>.08:
        with c.part('mouth',at=jaw,degrees=pitch,parent='head',key=('mouth',view,round(p.gape,6))):
            shape(c,[(-1,0),mouth_tip,(mouth_tip[0]*.86,mouth_tip[1]+9*p.gape),(6,3+5*p.gape)],MOUTH,INK,1.)
    with c.part('bill',at=jaw,degrees=pitch,parent='head',key=('bill',view)):
        shape(c,upper,BILL,INK,1.3)
        shape(c,band,BAND)
        if view!='front':
            line(c,[(0,-4),(8,-4),(13,-2.7)],BILL_LIGHT,1.)
            c.oval(nostril,2.0,1.,BILL_DARK,None,angle=12)
        else:
            for x in (-4,4):c.oval((x,-4),1.2,1.8,BILL_DARK,None)
        line(c,[upper[-1],upper[-2],upper[-3]],BILL_DARK,.85)
    with c.part('eyes',at=at,degrees=pitch,parent='head',key=('eyes',view,p.eye)):
        for x,y,r in eyes:
            if p.eye=='shut':
                line(c,[(x-r,y),(x,y+1),(x+r,y)],CURL,1.2)
            else:
                ry=r*({'open':.85,'wide':1.,'narrow':.52}[p.eye])
                c.oval((x,y),r+.7,ry+.6,DEEP,INK,.75)
                c.oval((x,y),r-.35,ry-.2,IRIS,None)
                c.disk((x+(1.0 if view!='front' else 0),y),r*.43,INK,None)
                c.disk((x-.6,y-.9),.65,'#f6e9d8',None)
                line(c,[(x-r-.6,y-1),(x-r*.2,y-ry-.5),(x+r,y-ry*.4)],DARK,1.2)


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':p=Pose(root=(turn_center(),ROOT[1]))
    c=PartScene(sys.modules[__name__],subpixel=True)
    draw_leg(c,p,False,view)
    if view!='front':
        wing(c,p,False,view)
    tail(c,p,view)
    draw_leg(c,p,True,view)
    at=draw_neck(c,p,view)
    torso(c,p,view)
    if view=='front':
        wing(c,p,False,view)
    wing(c,p,True,view)
    draw_head(c,p,at,view)
    t=frame_phase(i,n,anim in LOOPS)
    if p.alarm:
        with c.part('notice_mark',at=add(at,(28,-28)),key='notice'):
            c.poly([(-3,-9),(3,-9),(2,2),(-2,2)],'#cf493d',INK,1.)
            c.disk((0,7),2.6,'#cf493d',INK,.8)
    if p.hiss:
        with c.part('hiss',at=add(at,rot((43,1),p.head_pitch)),key='hiss'):
            for j in (-1,0,1):c.line([(0,j*4),(8,j*7)],(239,232,216,155),1.2)
    if anim=='hit':
        for j,(x,y,dx,dy) in enumerate([(-42,-24,-14,-18),(-28,-42,-11,-16),(13,-29,5,-22)]):
            with c.part(f'loose_feather_{j}',at=add(p.root,(x+t*dx,y+t*dy)),degrees=12+j*35+50*t,key=('loose_feather',j)):
                feather(c,(4,3),(-8,-4),3.8,WHITE if j==1 else LIGHT,INK)
    if anim=='attack_side' and .15<t<.65:
        with c.part('lunge_sweep',at=add(at,(-34,18)),key='sweep'):
            for j in range(2):line(c,[(-14,j*5),(2,j*5-2),(15,j*5-4)],(235,226,215,130),1.3)
    if anim=='death' and .3<t<1.:
        with c.part('dust',at=(p.root[0],GROUND-3),key='dust'):
            for x,y,r in [(-36,-4,5),(-17,-7,7),(1,-3,4),(24,-6,6)]:
                c.oval((x,y),r,r*.42,(166,147,121,100),None)
    return c,p


@cache
def turn_center():
    c,_=draw_scene('idle',0,6)
    x0,_,x1,_=visible_bbox(c.finish())
    return (x0+x1-1)/2


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c,_=draw_scene('idle',0,6,view);im=c.finish()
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
                    parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
