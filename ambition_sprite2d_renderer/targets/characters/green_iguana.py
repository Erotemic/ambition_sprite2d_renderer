"""Green iguana with articulated limbs, a flexible tail and a throat fan.

The tail has a fixed-length chain. Its outline and markings use the
local coordinates of each segment. The body, jaw, eye and limb rasters
are independent of the tail samples.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cache
import math
from pathlib import Path
import sys

from PIL import Image

from ...authoring import rigdoc
from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, frame_phase, lerp, lerp_tuple, rotate_point as rot, sub
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.slash_envelope import convex_hull
from . import _art_cast_kit as K
from . import _history_americas_kit as A

TARGET_NAME = 'green_iguana'
FRAME_SIZE = (352, 224)
GROUND = 209.
ROOT = (219., 147.)
WHIP_FRAMES = 12
WHIP_CONTACT = (5, 6, 7)
ROWS = [('attack_side', WHIP_FRAMES, 75) if row == 'attack_side' else (row, n, ms)
        for row, n, ms in K.ENEMY_ROWS if row != 'windup'] + [('turnaround', 5, 85)]
TWEENS = [name for name, _, _ in ROWS if name != 'turnaround']
WALK = Gait(29., .66, 11., swing='cosine')
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Green Iguana', 'maya_city', 'Quadruped', 'Standard', 'Medium', 'Walk',
    ['lizard', 'iguana', 'tail_whip'],
    'A green iguana with a long banded tail, a row of dorsal spines, '
    'a round cheek scale and an expandable dewlap. It raises its head and '
    'spreads its throat fan before whipping its tail over its back.',
)
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}

INK = '#2c3b2c'
GREEN = '#799f49'
LIGHT = '#a5bc62'
DORSAL = '#8faa50'
SHADE = '#54763b'
FAR = '#49643a'
FAR_LIGHT = '#6d8948'
BAND = '#45613a'
BELLY = '#d4d29b'
BELLY_SHADE = '#b1ba7e'
CHEEK = '#e1dbab'
SPINE = '#b48d51'
SPINE_LIGHT = '#e0bf72'
DEWLAP = '#cf9859'
DEWLAP_LIGHT = '#e6bc7a'
DEWLAP_DARK = '#a36b43'
CLAW = '#514b38'
EYE = '#e9ad48'
MOUTH = '#5e3734'

TAIL_SEG = 13.1
TAIL_N = 12
# Angles remain unwrapped through the strike. The return takes the
# reverse path through the lifted tail instead of rotating through ground.
TAIL_REST = (160,166,171,175,179,183,185,186,184,181,177,173)
TAIL_COCKED = (202,219,236,250,265,279,294,309,322,334,341,346)
TAIL_OVER = (249,267,286,303,318,331,342,351,359,364,371,380)
TAIL_FORWARD = (252,296,328,350,357,369,378,387,394,405,415,435)
TAIL_DOWN = (270,321,350,361,374,382,391,399,405,410,415,421)


def shape(c, pts, fill, edge=None, w=1.7):
    c.spline_polygon(pts, fill, edge, w, steps=7)


def line(c, pts, color, w=1.2):
    c.spline_line(pts, color, w, steps=6)


@dataclass
class Pose:
    root: tuple[float,float] = ROOT
    pitch: float = 0.
    head_pitch: float = 0.
    dew: float = .24
    jaw: float = 0.
    eyes: str = 'open'
    walk: float | None = None
    tail: tuple = TAIL_REST
    sink: float = 0.
    opacity: float = 1.
    alarm: bool = False
    crack: bool = False


def pose(anim,i,n):
    t=frame_phase(i,n,anim in K.LOOPS)
    a=math.tau*t
    p=Pose()
    if anim=='idle':
        p.root=(ROOT[0],ROOT[1]+.8*math.sin(a))
        p.head_pitch=2.5*math.sin(a+.2)
        p.dew=.24+.08*math.sin(a)
        p.tail=tuple(x+4*(j/TAIL_N)**2*math.sin(a-j*.26) for j,x in enumerate(TAIL_REST))
        p.eyes='shut' if i==3 else 'open'
    elif anim=='walk':
        p.walk=t
        p.root=(ROOT[0],ROOT[1]-1.7*abs(math.sin(2*a)))
        p.pitch=2*math.sin(2*a)
        p.head_pitch=2.7*math.sin(2*a+.6)
        p.tail=tuple(x+5*(j/TAIL_N)*math.sin(a-j*.48) for j,x in enumerate(TAIL_REST))
    elif anim=='notice':
        k=math.sin(math.pi*min(1.,t*1.3))
        p.root=(ROOT[0],ROOT[1]-3*k)
        p.pitch=-7*k;p.head_pitch=-9*k;p.dew=.24+.76*k
        p.eyes='wide';p.alarm=True
        p.tail=lerp_tuple(TAIL_REST,TAIL_COCKED,.25*k)
    elif anim=='attack_side':
        i = round(t * (WHIP_FRAMES - 1))
        if i < WHIP_CONTACT[0]:
            lift = (0.0, .48, .83, 1.0, 1.0)[i]
            p.root = (ROOT[0] - 4*lift, ROOT[1] - 3*lift)
            p.pitch = -11*lift
            p.head_pitch = -13*lift
            p.dew = .24 + .76*lift
            p.jaw = .20*lift
            p.tail = lerp_tuple(TAIL_REST, TAIL_COCKED, lift)
        else:
            settle = (0.0, .8, 1.0, .82, .54, .24, 0.0)[i - WHIP_CONTACT[0]]
            p.root = (ROOT[0] - 11*settle, ROOT[1] + 6*settle)
            p.pitch = 5*settle
            p.head_pitch = 16*settle
            p.dew = .24 + .23*settle
            p.tail = (TAIL_OVER, TAIL_FORWARD, TAIL_DOWN, TAIL_FORWARD,
                      TAIL_OVER, TAIL_COCKED, TAIL_REST)[i - WHIP_CONTACT[0]]
        p.eyes = 'narrow'
        p.crack = i in WHIP_CONTACT
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        p.root=(ROOT[0]-7*k,ROOT[1]-2*k)
        p.pitch=-5*k;p.head_pitch=-12*k;p.jaw=.7*k;p.eyes='shut'
        p.tail=lerp_tuple(TAIL_REST,TAIL_COCKED,.15*k)
    elif anim=='death':
        p.sink=min(1.,t/.8)
        p.root=(ROOT[0],ROOT[1]+24*p.sink)
        p.pitch=3*p.sink;p.head_pitch=9*p.sink;p.eyes='shut'
        p.dew=.24*(1-p.sink)
        p.tail=lerp_tuple(TAIL_REST,(180,)*TAIL_N,.9*p.sink)
        p.opacity=max(0.,1-max(0.,t-.75)/.25)
    return p


def tail_geometry(p,view):
    offset=(-48.,7.) if view=='side' else (-39.,4.) if view=='quarter' else (-5.,-10.)
    base=add(p.root,rot(offset,p.pitch))
    if view=='side':
        angles=p.tail;length=TAIL_SEG
    elif view=='quarter':
        angles=(170,177,184,191,202,215,231,245,260,279,300,319);length=TAIL_SEG*.60
    else:
        angles=(222,226,233,244,259,276,296,317,336,348,352,355);length=TAIL_SEG*.34
    pts=[base]
    for angle in angles:
        pts.append(add(pts[-1],rot((length,0),angle)))
    return pts


def whip_hitbox():
    frames = [{} for _ in range(WHIP_FRAMES)]
    for i in WHIP_CONTACT:
        tip = tail_geometry(pose('attack_side', i, WHIP_FRAMES), 'side')[-5:]
        points = [(x + dx, y + dy) for x, y in tip
                  for dx, dy in ((-4, -4), (-4, 4), (4, -4), (4, 4))]
        frames[i] = {'poly': convex_hull(points)}
    return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame.get('poly', []))}


def draw_tail(c,p,view,foreground=False):
    points=tail_geometry(p,view)
    base=points[0]
    # Sample the entire curve before offsetting its sides. Stripes stay in
    # material coordinates along the tail instead of sliding over it.
    pts=catmull_rom_path([sub(q,base) for q in points],closed=False,steps=7)
    n=len(pts)-1
    widths=[.3+12.5*(1-j/n)**1.28 for j in range(n+1)]
    left=[];right=[]
    for j,(x,y) in enumerate(pts):
        dx,dy=sub(pts[min(n,j+1)],pts[max(0,j-1)])
        d=math.hypot(dx,dy) or 1
        nx,ny=-dy/d,dx/d
        w=widths[j]
        left.append((x+nx*w,y+ny*w));right.append((x-nx*w,y-ny*w))
    # The last four segments cross in front of the face at the peak of
    # the whip. Draw that section again above the skull, not the hip.
    start = (TAIL_N-4)*7 if foreground else 0
    name = 'whip_tip' if foreground else 'tail'
    l, r = left[start:], right[start:]
    key = ('tail',name,view,tuple(round(a,7) for a in p.tail) if view=='side' else view)
    with c.part(name,at=base,parent='torso',key=key):
        c.poly(l+r[::-1],GREEN,None)
        c.poly(l+[(lerp(x,a,.38),lerp(y,b,.38)) for (x,y),(a,b) in zip(l[::-1],r[::-1])],DORSAL,None)
        c.poly(r+[(lerp(x,a,.38),lerp(y,b,.38)) for (x,y),(a,b) in zip(r[::-1],l[::-1])],SHADE,None)
        for k in range(1,TAIL_N):
            lo=max(start,int((k-.18)*n/TAIL_N));hi=min(n,int((k+.27)*n/TAIL_N))
            if hi>lo:
                c.poly(left[lo:hi+1]+right[lo:hi+1][::-1],BAND,None)
        if not foreground:
            for k in range(4):
                j=int((k+.65)*7)
                a,b=left[max(0,j-2)],left[min(n,j+3)]
                x,y=left[j];dx,dy=sub(left[j],pts[j]);d=math.hypot(dx,dy) or 1
                tip=(x+dx/d*(9-1.7*k)-3,y+dy/d*(9-1.7*k))
                c.poly([a,tip,b],SPINE,INK,1.)
        c.line(l,INK,1.35);c.line(r,INK,1.35)
    return points[-1]


def spine(c,x,y,h,w,lean=-.45):
    c.spline_polygon([(x-w,y+2),(x+lean*h*.65-w*.45,y-h*.5),
                      (x+lean*h,y-h),(x+w*.38,y-h*.43),(x+w,y+2)], SPINE, INK, 1.2, steps=5)
    line(c,[(x-w*.55,y),(x+lean*h*.67,y-h*.57),(x+lean*h,y-h+2)],SPINE_LIGHT,1.)


def torso(c,p,view):
    with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
        if view=='side':
            contour=[(-58,4),(-51,-14),(-31,-26),(-7,-28),(17,-29),
                     (35,-35),(48,-38),(58,-24),(55,-7),(44,7),(28,20),
                     (4,26),(-22,25),(-43,17)]
            dorsal=[(-52,-7),(-30,-21),(-7,-23),(18,-24),(37,-30),(49,-31),
                    (50,-20),(26,-12),(3,-12),(-22,-13),(-43,-6)]
            belly=[(-49,10),(-28,14),(-3,16),(22,9),(43,0),(53,-4),
                   (44,8),(27,20),(5,24),(-22,23),(-42,15)]
            spines=[(-44,-18,6),(-34,-23,8),(-23,-26,10),(-12,-28,11),
                    (0,-28,13),(12,-29,15),(23,-32,17),(34,-35,18),(45,-36,17)]
            stripes=[(-42,-19,-36,6),(-24,-24,-15,10),(-5,-26,1,13),(15,-26,22,6)]
        elif view=='quarter':
            contour=[(-53,3),(-43,-17),(-22,-28),(1,-29),(25,-33),(43,-32),
                     (57,-17),(56,2),(43,17),(19,26),(-8,29),(-35,21)]
            dorsal=[(-45,-7),(-23,-22),(0,-24),(25,-27),(39,-26),(45,-17),
                    (24,-12),(1,-12),(-21,-11),(-38,-5)]
            belly=[(-45,10),(-22,15),(0,16),(29,9),(51,-1),(47,12),(25,23),(0,27),(-25,23)]
            spines=[(-41,-16,6),(-31,-23,8),(-19,-27,10),(-7,-29,12),(5,-30,14),(17,-32,16),(30,-32,17)]
            stripes=[(-39,-20,-32,10),(-23,-25,-14,14),(-4,-28,6,13)]
        else:
            contour=[(-35,-7),(-30,-24),(-17,-33),(0,-35),(17,-33),(30,-24),(35,-7),
                     (33,12),(23,26),(0,30),(-23,26),(-33,12)]
            dorsal=[(-28,-14),(-18,-26),(0,-30),(18,-26),(28,-14),(12,-10),(0,-13),(-12,-10)]
            belly=[(-28,3),(-14,10),(0,9),(14,10),(28,3),(23,20),(0,28),(-23,20)]
            spines=[(0,-35,18),(0,-31,10)]
            stripes=[]
        for x,y,h in spines:
            spine(c,x,y,h,4.4 if view!='front' else 5.,lean=-.35 if view!='front' else 0.)
        shape(c,contour,GREEN,INK,2.0)
        shape(c,dorsal,DORSAL)
        shape(c,belly,BELLY)
        for x,y,xx,yy in stripes:
            shape(c,[(x-4,y),(x+4,y-1),(x+5,lerp(y,yy,.55)),(xx+3,yy),
                     (xx-2,yy-3),(x-5,lerp(y,yy,.5))],SHADE)
        if view=='front':
            for sign in (-1,1):
                shape(c,[(sign*28,-14),(sign*22,-18),(sign*18,-7),(sign*24,1),(sign*32,-5)],SHADE)
        # Short scales follow the shoulder and flank, not a uniform grid.
        for x,y,r in ([(-40,-7,2.6),(-33,-10,2.1),(-29,-4,2.),(-15,-15,2.8),(-8,-9,2.2),
                      (10,-13,2.7),(19,-17,2.),(28,-13,2.4),(36,-21,2.2)] if view!='front' else
                      [(-23,-11,2.4),(-17,-5,2.1),(23,-11,2.4),(17,-5,2.1)]):
            c.oval((x,y),r,r*.62,SHADE,None,angle=-25)
        line(c,[(-27,18),(0,21),(25,15)] if view!='front' else [(-17,20),(0,24),(17,20)],BELLY_SHADE,1.4)


def leg_geometry(p,front,near,view):
    if view=='side':
        offset=((34 if front else -35)+(0 if near else -6),8 if near else 4)
        foot_x=ROOT[0]+(40 if front else -38)+(0 if near else -16)
        pole=(-1.,0.) if front else (1.,0.)
    elif view=='quarter':
        offset=((28 if front else -32)+(0 if near else 13),10 if near else 2)
        foot_x=p.root[0]+(39 if front else -39)+(0 if near else 17)
        pole=(-1.,0.) if front else (1.,0.)
    else:
        side=-1 if near else 1
        offset=(side*(22 if front else 28),8 if front else 1)
        foot_x=p.root[0]+side*(44 if front else 36)
        pole=(side,0.)
    root=add(p.root,rot(offset,p.pitch))
    foot_y=GROUND-11-(0 if near or view=='front' else 7)-(9 if view=='front' and not front else 0)
    foot_angle=0.
    if p.walk is not None:
        phase=(0. if front else .75)+(0. if near else .5)
        dx,lift=WALK.foot_offset(p.walk,phase)
        foot_x+=dx;foot_y-=lift;foot_angle=-12*lift/WALK.lift
    if p.sink:
        foot_x+=(10 if front else -13)*p.sink
    # The foreleg elbow bends rearward and the hind knee forward.
    lengths=(32.,31.) if front else (34.,30.)
    knee,foot=two_bone_ik_points(root,(foot_x,foot_y),*lengths,pole=pole)
    return root,knee,foot,foot_angle,lengths,(foot_x,foot_y)


def limb(c,name,a,b,length,front,near,upper,parent,view):
    dx,dy=sub(b,a)
    angle=math.degrees(math.atan2(-dx,dy))
    col,light,shade=(GREEN,LIGHT,SHADE) if near else (FAR,FAR_LIGHT,'#384e30')
    r0=(12.5 if front else 16.) if upper else (7.8 if front else 9.5)
    r1=(8.2 if front else 9.8) if upper else 5.2
    L=length
    with c.part(name,at=a,degrees=angle,parent=parent,key=('limb',front,near,upper,view)):
        shape(c,[(-r0*.72,-5),(-r0,5),(-r0*.88,L*.36),(-r1,L-2),(-r1*.7,L+5),
                 (r1*.7,L+5),(r1,L-2),(r0*.71,L*.35),(r0*.85,3),(r0*.63,-5)],col,INK,1.6)
        shape(c,[(r0*.28,-2),(r0*.75,6),(r0*.56,L*.38),(r1*.72,L),(r1*.13,L+2),
                 (-r0*.05,L*.40)],shade)
        shape(c,[(-r0*.69,2),(-r0*.71,11),(-r1*.47,L*.70),(-r1*.2,L*.68),
                 (-r0*.30,L*.27),(-r0*.28,2)],light)
        if upper:
            shape(c,[(-r0*.8,9),(-r0*.34,7),(r0*.13,11),(r0*.32,16),(-r0*.3,18),(-r0*.73,15)],shade)
            for x,y in [(-r0*.36,21),(r0*.2,24)]:
                c.oval((x,y),2.3,1.5,shade,None)
        else:
            for y in (10,17,24):
                line(c,[(-r1*.58,y),(-.4,y+1.3),(r1*.6,y)],shade,.85)


def foot(c,name,at,angle,front,near,view,parent):
    col,light,shade=(GREEN,LIGHT,SHADE) if near else (FAR,FAR_LIGHT,'#384e30')
    with c.part(name,at=at,degrees=angle,parent=parent,key=('foot',front,near,view)):
        shape(c,[(-7,-4),(0,-6),(6,-2),(9,3),(4,8),(-5,7),(-8,2)],col,INK,1.45)
        if view=='front':
            tips=[(-15,8),(-9,12),(0,13),(10,12),(15,7)]
        elif view=='quarter':
            tips=[(-10,8),(4,12),(16,11),(23,5),(18,-1)]
        elif front:
            tips=[(-8,6),(5,10),(16,10),(23,5),(18,-2)]
        else:
            tips=[(-13,5),(2,11),(15,11),(24,6),(19,-1)]
        for j,tip in enumerate(tips):
            a=(-3+(j%3)*2,2+(j%2)*1.3)
            dx,dy=sub(tip,a);d=math.hypot(dx,dy) or 1
            b=(tip[0]-dx/d*4,tip[1]-dy/d*4)
            mid=(lerp(a[0],b[0],.5),lerp(a[1],b[1],.5)-1.2)
            c.line([a,mid,b],INK,4.8)
            c.line([a,mid,b],col,3.1)
            c.line([mid,b],light,1.)
            nx,ny=-dy/d,dx/d
            c.poly([(b[0]+nx*1.8,b[1]+ny*1.8),tip,(b[0]-nx*1.8,b[1]-ny*1.8)],CLAW,INK,.85)


def draw_leg(c,p,front,near,view):
    a,b,d,angle,lengths,_=leg_geometry(p,front,near,view)
    name=('near' if near else 'far')+('_fore' if front else '_hind')
    lit=near or view=='front'
    limb(c,name+'_upper',a,b,lengths[0],front,lit,True,'torso',view)
    limb(c,name+'_lower',b,d,lengths[1],front,lit,False,name+'_upper',view)
    foot(c,name+'_foot',d,angle,front,lit,view,name+'_lower')


def head_geometry(p,view):
    offset=(44,-29) if view=='side' else (26,-29) if view=='quarter' else (0,-32)
    return add(p.root,rot(offset,p.pitch)),p.pitch+p.head_pitch


def draw_head(c,p,view):
    at,angle=head_geometry(p,view)
    dew=round(p.dew,6)
    with c.part('dewlap',at=at,degrees=angle,parent='head',key=('dewlap',view,dew)):
        depth=11+24*dew
        if view=='side':
            contour=[(-17,8),(-3,13),(20,9),(23,14),(14,depth+11),(3,depth+15),(-12,depth+2),(-22,15)]
        elif view=='quarter':
            contour=[(-21,9),(-5,13),(20,11),(27,16),(17,depth+14),(3,depth+17),(-13,depth+5),(-24,17)]
        else:
            contour=[(-20,10),(0,14),(20,10),(23,17),(13,depth+13),(0,depth+16),(-13,depth+13),(-23,17)]
        shape(c,contour,DEWLAP,INK,1.7)
        shape(c,[(-14,14),(-4,18),(12,14),(8,depth+8),(0,depth+11),(-8,depth+3)],DEWLAP_LIGHT)
        for x in (-11,-4,4,11):
            line(c,[(x,15),(x*.77,depth*.65+10),(x*.35,depth+9)],DEWLAP_DARK,1.)
    # Mouth interior is behind the two mandibles.
    with c.part('head',at=at,degrees=angle,parent='torso',key=('head',view)):
        if view=='side':
            skull=[(-21,4),(-23,-8),(-18,-18),(-7,-25),(9,-26),(21,-23),(35,-18),
                   (43,-12),(44,-3),(37,2),(19,5),(6,16),(-9,16),(-18,11)]
            cheek=[(-18,2),(-15,-9),(-4,-13),(9,-10),(16,-2),(11,9),(2,14),(-10,12)]
            brow=[(-9,-20),(4,-23),(17,-20),(25,-15),(16,-14),(7,-16),(-4,-15)]
            discs=[(-9,6,7.2)]
            eyes=[(16,-14,5.5)]
            nostrils=[(36,-8)]
            crest=[(-19,-16,12),(-12,-23,15),(-3,-25,12)]
        elif view=='quarter':
            skull=[(-25,5),(-26,-8),(-20,-21),(-7,-26),(9,-25),(21,-23),(32,-18),
                   (43,-11),(46,-2),(40,7),(24,12),(6,17),(-12,15),(-21,10)]
            cheek=[(-22,3),(-18,-9),(-8,-13),(5,-10),(17,-2),(10,12),(-3,16),(-16,12)]
            brow=[(-15,-20),(-5,-23),(6,-21),(14,-16),(4,-15),(-4,-17),(-13,-15)]
            discs=[(-12,6,7.4),(33,4,3.8)]
            eyes=[(28,-15,3.7),(1,-14,5.5)]
            nostrils=[(35,-7),(41,-5)]
            crest=[(-22,-16,12),(-14,-23,15),(-5,-25,12)]
        else:
            skull=[(-29,0),(-27,-14),(-18,-23),(-8,-26),(0,-22),(8,-26),(18,-23),
                   (27,-14),(29,0),(23,13),(11,17),(0,17),(-11,17),(-23,13)]
            cheek=[(-25,-2),(-18,-10),(-7,-5),(0,0),(7,-5),(18,-10),(25,-2),(19,13),(0,16),(-19,13)]
            brow=[(-24,-15),(-17,-22),(-8,-21),(0,-16),(8,-21),(17,-22),(24,-15),(0,-12)]
            discs=[(-20,6,6.3),(20,6,6.3)]
            eyes=[(-17,-13,5.2),(17,-13,5.2)]
            nostrils=[(-7,-3),(7,-3)]
            crest=[(0,-24,18)]
        for x,y,h in crest:
            spine(c,x,y,h,4.2,lean=-.45 if view!='front' else 0)
        shape(c,skull,GREEN,INK,2.)
        shape(c,cheek,DORSAL)
        shape(c,brow,LIGHT)
        for x,y,r in discs:
            c.oval((x,y),r+1.6,r+1.3,SHADE,INK,1.1)
            c.oval((x,y),r,r*.92,CHEEK,INK,.95)
            c.oval((x-r*.15,y-r*.22),r*.65,r*.5,'#eee5b5',None)
        for x,y in nostrils:
            c.oval((x,y),2.3,1.4,SHADE,INK,.75,angle=10)
        for x,y,r in ([(-13,-9,2.5),(-6,-13,2.3),(-2,-5,1.9),(25,-8,2.1),(29,-12,1.6)]
                       if view!='front' else [(-24,-5,1.9),(24,-5,1.9),(-9,-17,1.5),(9,-17,1.5)]):
            c.oval((x,y),r,r*.70,SHADE,None)
        if view!='front':
            c.oval((-14,-7),3.3,3.8,SHADE,INK,.9)
            c.oval((-14,-7),1.9,2.4,DORSAL,None)
    jaw_at=add(at,rot((3,4) if view!='front' else (0,7),angle))
    opening=round(p.jaw,6)
    with c.part('mouth',at=jaw_at,degrees=angle,parent='head',key=('mouth',view,opening)):
        if opening>.03:
            if view!='front':
                shape(c,[(0,0),(39,-3),(36,4+12*opening),(16,7+5*opening)],MOUTH,INK,1.2)
            else:
                c.oval((0,3),18,2+5*opening,MOUTH,INK,1.2)
    with c.part('jaw',at=jaw_at,degrees=angle+20*p.jaw if view!='front' else angle,parent='head',key=('jaw',view)):
        if view=='side':
            shape(c,[(-6,0),(10,1),(28,-3),(40,-3),(38,2),(27,7),(13,10),(2,9),(-6,5)],BELLY,INK,1.6)
            line(c,[(3,1),(17,2),(30,-1),(39,-2)],INK,1.15)
        elif view=='quarter':
            shape(c,[(-10,0),(6,1),(25,-2),(41,-2),(39,5),(26,10),(8,12),(-4,9),(-10,5)],BELLY,INK,1.6)
            line(c,[(-3,1),(14,3),(29,1),(40,-1)],INK,1.15)
        else:
            shape(c,[(-25,-2),(-12,1),(0,2),(12,1),(25,-2),(23,5),(13,9),(0,11),(-13,9),(-23,5)],BELLY,INK,1.6)
            line(c,[(-23,-1),(-11,3),(0,4),(11,3),(23,-1)],INK,1.2)
    with c.part('eyes',at=at,degrees=angle,parent='head',key=('eyes',view,p.eyes)):
        for x,y,r in eyes:
            c.oval((x,y),r+1.5,r*.79+1.6,SHADE,INK,1.2)
            if p.eyes=='shut':
                line(c,[(x-r,y),(x,y+1.5),(x+r,y)],INK,1.65)
            else:
                ry=r*({'open':.68,'wide':.85,'narrow':.42}[p.eyes])
                c.oval((x,y),r,ry,EYE,INK,1.)
                px=x+(1.3 if view!='front' else 0.)
                c.oval((px,y+.1),r*.29,ry*.95,INK,None)
                c.disk((px-.65,y-ry*.40),max(.8,r*.17),'#fff0c8',None)
                line(c,[(x-r-1,y-ry*.52),(x-r*.28,y-ry-1),(x+r,y-ry*.54)],INK,1.4)


def draw_scene(anim,i,n,view='side'):
    p=pose(anim,i,n)
    if view!='side':
        p=Pose(root=(turn_center(),ROOT[1]),dew=.28)
    c=PartScene(sys.modules[__name__],subpixel=True)
    tip=draw_tail(c,p,view)
    draw_leg(c,p,False,False,view)
    if view=='front':
        draw_leg(c,p,False,True,view)
        torso(c,p,view)
        draw_leg(c,p,True,False,view)
        draw_leg(c,p,True,True,view)
    else:
        draw_leg(c,p,True,False,view)
        torso(c,p,view)
        draw_leg(c,p,False,True,view)
        draw_leg(c,p,True,True,view)
    draw_head(c,p,view)
    if p.crack:
        draw_tail(c,p,view,foreground=True)
        with c.part('whip_effect',at=tip,key='whip_effect'):
            for j in (-1,0,1):
                c.line([(3,2+j*4),(14,4+j*8)],(255,244,205,190),1.7)
    if p.alarm:
        at,_=head_geometry(p,view)
        with c.part('notice_mark',at=add(at,(26,-39)),key='notice'):
            c.poly([(-3,-10),(3,-10),(2,2),(-2,2)],'#d84c39',INK,1.2)
            c.disk((0,7),2.7,'#d84c39',INK,1.)
    if anim=='death' and .3<frame_phase(i,n,False)<1.:
        with c.part('dust',at=(p.root[0],GROUND-3),key='dust'):
            for x,y,r in [(-43,-3,5),(-29,-5,7),(-8,-3,5),(16,-7,6),(37,-2,5)]:
                c.oval((x,y),r,r*.45,(177,146,100,105),None)
    return c,p


@cache
def turn_center():
    scene,_=draw_scene('idle',0,6)
    return scene.visible_center_x()


def render_frame(anim,i,n):
    if anim=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c,_=draw_scene('idle',0,6,view)
        im=c.finish()
        if i<2:
            out=Image.new('RGBA',FRAME_SIZE)
            rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),(int(2*turn_center()-FRAME_SIZE[0]),0))
            return out
        else:
            return im
    else:
        c,p=draw_scene(anim,i,n)
        im=c.finish()
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im


_render_frame=render_frame


def render(out_dir: str | Path, **opts) -> list[Path]:
    out_dir=Path(out_dir)
    out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,
                    animation_key_map={name:name for name,_,_ in ROWS},
                    attack_hitboxes={'attack_side': whip_hitbox()},
                    parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,
                               out_dir,tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                             'canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
