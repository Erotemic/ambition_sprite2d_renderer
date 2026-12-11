"""Coconut crab: a shell-less adult member of the hermit crab lineage.

Solve the three large walking-leg pairs and both chelipeds in body space.
The small posterior pair folds against the armored abdomen. Project the
same anatomical left and right sides in both facings and in the turnaround.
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
from . import _history_americas_kit as A
from ._hermit_crab_lineage import chitin_section, pinch_rows, pinch_sample

TARGET_NAME = 'coconut_crab'
FRAME_SIZE = (352, 256)
CX, GROUND = 176., 221.
BODY_BOX = (119, 123, 225, 222)
PINCH_START = 9
BASE_ROWS = pinch_rows(K.ENEMY_ROWS, 70, PINCH_START, 9) + [('turnaround', 5, 90)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored', n, ms) for row, n, ms in BASE_ROWS]
TURN_YAWS = (-90, -45, 0, 45, 90)
LOOPS = K.LOOPS
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r, r) in LOOPS]
BIG_SIDE = -1
LEG_LENGTHS = ((44., 52.), (47., 55.), (44., 52.))
ARM_LENGTHS = (34., 38.)
INK = '#292537'
BLUE = '#655a9b'
BLUE_LIGHT = '#9b8dc4'
BLUE_DARK = '#403c70'
VIOLET = '#795479'
RUST = '#a6513e'
RED = '#c87150'
RED_LIGHT = '#e99b70'
RED_DARK = '#79433f'
JOINT = '#66415b'
HORN = '#423039'
FAR = '#94513f'
FAR_LIGHT = '#c37a60'
CREAM = '#eac6a0'

ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, 'Coconut Crab', 'lapita_voyagers', 'Multileg', 'Standard', 'Medium', 'Walk',
    ['crab', 'claw', 'pinch', 'island'],
    'A terrestrial hermit crab relative with an armored abdomen, long orange legs, a blue-violet shield, and a massive left claw. It raises the claw, lunges, and pinches.',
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
    reach: float = 0.
    opening: float = .12
    small_open: float = .12
    spread: float = 0.
    curl: float = 0.
    feel: float = 0.
    blink: bool = False
    slump: float = 0.
    fade: float = 1.
    alarm: bool = False
    snap: bool = False
    hurt: float = 0.
    dust: float = 0.


def pose(row, i, n):
    t = phase(i, n, row in LOOPS)
    q = math.tau*t
    if row == 'idle':
        return Pose(bob=.8*math.sin(q), opening=.12+.08*math.sin(q), feel=math.sin(q))
    if row == 'walk':
        return Pose(bob=-1.7*abs(math.sin(2*q)), lean=1.7*math.sin(q), gait=t,
                    stride=1., feel=math.sin(2*q))
    if row == 'turnaround':
        return Pose()
    if row == 'notice':
        k=math.sin(math.pi*t)
        return Pose(bob=-4*k, raise_claw=.85*k, opening=.12+.65*k,
                    small_open=.12+.4*k, spread=k, feel=k, alarm=True)
    if row == 'windup':
        rise = smooth(min(1., (i + 1) / 5))
        return Pose(bob=-3.*rise, lean=-7.*rise, shift=-5.*rise, raise_claw=rise, reach=-.65*rise,
                    opening=.12+(.73+.10*math.sin(q))*rise, small_open=.12+.34*rise, spread=.5*rise, feel=.6)
    if row == 'attack_side':
        # The claw closes on frame 2 of the reach.
        reach=(-.65,.35,1.,.92,.42,0.)[i] if n==6 else math.sin(math.pi*t)
        opening=(.95,.8,0.,0.,.07,.12)[i] if n==6 else (.85 if t<.33 else .05)
        k=max(0.,reach)
        return Pose(bob=-3.+3*k, lean=-7+13*k, shift=11*reach, gait=t*1.5,
                    stride=.7*k, raise_claw=max(0.,1.-1.4*k)*(1.-t), reach=reach,
                    opening=opening, small_open=.36, spread=.45*(1.-t), feel=-k, snap=i in (2,3))
    if row == 'hit':
        k=math.sin(math.pi*(i+1)/(n+1))
        return Pose(bob=3*k, lean=-11*k, shift=-6*k, opening=.4, small_open=.3,
                    curl=.65*k, blink=True, feel=-k, hurt=k)
    if row == 'death':
        k=smooth(min(1., t*1.4))
        return Pose(bob=27*k, lean=-8*k, curl=k, slump=k, blink=True,
                    opening=.25, small_open=.2, feel=-k,
                    fade=1.-max(0.,t-.72)/.28, dust=max(0.,min(1.,(t-.3)*2.)))
    raise ValueError(row)


def body_point(p, u, y, z):
    z,y=rot((z,y),p.lean)
    return (u,GROUND-76+p.bob+y,z+p.shift)


def leg_chain(p, side, j):
    # Three fully developed pereiopod pairs. Each pair has its own phase.
    z=(25.,-5.,-34.)[j]
    root=body_point(p,side*(20.-j*1.5),7.+j*2,z)
    if p.stride:
        step,lift,_=sample_step(p.gait+j/3.+(.5 if side>0 else 0),0.,
                                 13.*p.stride,11.*p.stride,stance=.67)
    else:
        step,lift=0.,0.
    u=side*((57.,69.,63.)[j]+5*p.spread-17*p.curl)
    forward=(54.,-17.,-65.)[j]+step+p.shift+side*5+(7 if j==0 else -4 if j==2 else 0)*p.spread
    foot=(u,GROUND-5-lift-2*p.slump,forward)
    return root,*two_bone_ik_spatial(root,foot,*LEG_LENGTHS[j],
                                    (side*.65,-.9,(.95,-.66,-1.0)[j]),
                                    fold_margin=.4,extension_margin=.4)


def arm_chain(p,side):
    large=side==BIG_SIDE
    root=body_point(p,side*17,0.,31.)
    raise_=p.raise_claw if large else p.raise_claw*.55
    reach=p.reach if large else 0.
    wrist=body_point(p,side*(35.+3*p.spread-9*p.curl),
                     22.-40*raise_+12*p.slump,62.+24*reach-17*p.curl)
    return root,*two_bone_ik_spatial(root,wrist,*ARM_LENGTHS,(side,1.,-.45),
                                    fold_margin=.4,extension_margin=.4)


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


def leg(c,p,side,j,proj,far):
    a,b,d=map(proj,leg_chain(p,side,j))
    name=f'leg_{side:+d}_{j}'
    r=(8.4,7.6,6.8)[j]*(.84 if far else 1.)
    _section(c,name+'_merus',a,b,r,far,parent='shield',taper=.72)
    _section(c,name+'_propodus',b,d,r*.73,far,parent=name+'_merus',taper=.64)
    # Hooked dactyl, with its point below the contact joint.
    sign=1 if d[0]>=b[0] else -1
    with c.part(name+'_dactyl',key=('foot',j,far,sign),at=d,degrees=0.,parent=name+'_propodus'):
        C(c,[(sign*x,y) for x,y in [(-4,-7),(-5,-2),(-3,3),(1,5),(5,4),(4,1),(1,-3),(3,-7)]],
          HORN,INK,1.15)
        c.line([(sign*x,y) for x,y in [(-2,-4),(-1,1),(2,3)]],FAR_LIGHT,1.0)


def abdomen(c,yaw):
    # The hardened abdomen is broad, folded and visibly segmented.
    q=abs(math.sin(math.radians(yaw))); sign=1 if yaw>=0 else -1
    def P(x,y):return (sign*x,y)
    def B(pts,col,edge=INK,w=1.9):C(c,[P(*pt) for pt in pts],col,edge,w)
    if q>.95:
        outline=[(-49,-13),(-42,-33),(-21,-40),(4,-34),(27,-22),(32,-2),
                 (20,15),(-1,25),(-27,27),(-44,15),(-50,2)]
    else:
        w=34+12*q
        outline=[(-w,-13),(-w*.72,-31),(-12,-36),(12,-36),(w*.72,-31),(w,-11),
                 (w*.91,11),(w*.54,24),(0,28),(-w*.66,24),(-w*.92,12)]
    B(outline,BLUE_DARK,INK,2.3)
    if q>.95:
        for x,y,w in [(-35,-6,11),(-20,-12,13),(-3,-13,14),(13,-9,13)]:
            B([(x-w*.6,y-15),(x+2,y-20),(x+w*.6,y-12),(x+w*.5,y+12),
               (x,y+19),(x-w*.6,y+12),(x-w*.8,y)],BLUE if x>-24 else '#57507e')
            c.line([P(x-w*.4,y-11),P(x-2,y-15),P(x+w*.35,y-10)],BLUE_LIGHT,1.4)
    else:
        for y,w in [(-17,26),(-5,32),(8,30),(19,21)]:
            B([(-w,y-7),(0,y-11),(w,y-7),(w*.85,y+4),(0,y+8),(-w*.85,y+4)],BLUE,INK,1.5)
            c.line([P(-w*.7,y-3),P(0,y-7),P(w*.7,y-3)],BLUE_LIGHT,1.4)


def shield(c,yaw):
    q=abs(math.sin(math.radians(yaw))); sign=1 if yaw>=0 else -1
    def P(x,y):return (sign*x,y)
    def B(pts,col,edge=INK,w=1.9):C(c,[P(*pt) for pt in pts],col,edge,w)
    def L(pts,col,w=1.3):c.line([P(*pt) for pt in pts],col,w)
    if q>.95:
        outline=[(-47,5),(-48,-11),(-35,-30),(-13,-37),(9,-35),(30,-29),
                 (43,-12),(46,0),(37,12),(19,20),(-6,21),(-31,17)]
        top=[(-41,-10),(-28,-28),(-9,-33),(15,-30),(34,-20),(38,-9),
             (19,-11),(7,-16),(-12,-16),(-29,-12)]
        shade=[(-43,4),(-20,10),(6,10),(26,4),(42,-4),(40,7),(26,16),
               (4,20),(-23,17),(-38,12)]
    elif q>.1:
        outline=[(-51,0),(-48,-17),(-28,-32),(-7,-37),(19,-32),(41,-22),
                 (50,-8),(48,8),(30,21),(2,25),(-27,20),(-43,13)]
        top=[(-44,-13),(-27,-28),(-8,-32),(18,-28),(35,-19),(41,-12),
             (20,-14),(8,-21),(-13,-20),(-27,-16)]
        shade=[(-47,1),(-24,10),(0,15),(27,11),(44,1),(44,10),(23,20),
               (0,24),(-26,19),(-43,12)]
    else:
        outline=[(-48,3),(-47,-13),(-31,-29),(-14,-35),(0,-33),(14,-35),
                 (31,-29),(47,-13),(48,3),(39,16),(18,23),(0,21),(-18,23),(-39,16)]
        top=[(-39,-13),(-24,-27),(-12,-30),(0,-25),(12,-30),(24,-27),(39,-13),
             (23,-15),(0,-18),(-23,-15)]
        shade=[(-45,0),(-25,11),(0,13),(25,11),(45,0),(39,14),(20,21),
               (0,19),(-20,21),(-39,14)]
    B(outline,BLUE,INK,2.5);B(top,BLUE_LIGHT,None);B(shade,BLUE_DARK,None)
    # Furrows define the cephalothorax and cheek plates.
    for x in (-20,18):
        L([(x-3,-26),(x+1,-15),(x-4,-4),(x-9,5)],BLUE_DARK,1.7)
        L([(x-1,-23),(x+3,-14),(x-2,-5)],BLUE_LIGHT,1.0)
    L([(-34,8),(-18,13),(7,15),(29,9)],VIOLET,2.1)
    for x,y in [(-31,-5),(-24,-9),(-9,1),(8,-4),(20,-8),(28,-4)]:
        c.oval(P(x,y),1.7,1.2,BLUE_LIGHT,None)


def palm(c,large,far,chirality):
    # The coconut crab has a wider crushing palm than the hermit pilgrim.
    s=1. if large else .64; h=chirality
    def P(x,y):return (h*x*s,y*s)
    def B(pts,col,edge=INK,w=1.8):C(c,[P(*pt) for pt in pts],col,edge,w)
    color=FAR if far else RED; light=FAR_LIGHT if far else RED_LIGHT
    B([(-9,-9),(-19,-2),(-24,14),(-19,30),(-12,37),(3,37),(17,28),
       (22,13),(19,0),(10,-10),(0,-12)],color,INK,2.2)
    B([(-17,0),(-10,-6),(3,-8),(11,-3),(9,5),(0,9),(-8,12),(-17,10)],light,None)
    B([(-21,16),(-16,29),(-10,34),(4,35),(15,28),(19,16),(10,25),(-3,26),(-12,22)],RED_DARK,None)
    # The fixed finger is continuous with the palm.
    B([(-17,23),(-25,35),(-24,48),(-15,58),(-4,58),(2,53),(0,49),
       (-7,51),(-12,45),(-11,37),(-6,30),(-8,23)],color,INK,2.)
    B([(-15,57),(-4,58),(2,53),(0,49),(-7,51),(-11,48)],HORN,INK,1.25)
    for x,y in [(-10,38),(-9,44),(-6,49)]:
        c.oval(P(x,y),2.1*s,1.6*s,CREAM,None)
    for x,y in [(-12,4),(-7,1),(-2,-1),(3,-1),(-14,10)]:
        c.oval(P(x,y),1.7*s,1.3*s,light,None)
    c.line([P(-17,27),P(-21,36),P(-20,45)],light,1.5)


def moving_finger(c,large,far,chirality):
    s=1. if large else .64; h=chirality
    def P(x,y):return (h*x*s,y*s)
    color=FAR if far else RED
    C(c,[P(*pt) for pt in [(-7,-5),(4,-7),(12,1),(14,12),(10,23),(0,31),
                            (-10,34),(-12,28),(-4,25),(2,18),(3,11),(-4,7)]],color,INK,2.)
    C(c,[P(*pt) for pt in [(-10,34),(-12,28),(-4,25),(0,27),(0,31)]],HORN,INK,1.15)
    c.oval((0,0),4.1*s,4.1*s,JOINT,INK,1.0)
    c.line([P(6,3),P(8,12),P(5,21)],FAR_LIGHT if far else RED_LIGHT,1.6)


def arm(c,p,side,yaw,proj,far):
    a,b,d=map(proj,arm_chain(p,side)); name=f'claw_{side:+d}'
    large=side==BIG_SIDE
    _section(c,name+'_upper',a,b,8.5 if large else 6.4,far,parent='shield',taper=.73)
    _section(c,name+'_fore',b,d,9. if large else 6.5,far,parent=name+'_upper',taper=.82)
    # Aim the pincer away from the animal, not along the elbow's fold.
    lift=p.raise_claw*(1 if large else .55)
    aim=proj(body_point(p,side*43.,16.-57*lift,105.+20*(p.reach if large else 0.)))
    ang=direction_degrees(d,aim)-90
    chirality=1 if side==BIG_SIDE else -1
    with c.part(name+'_palm',key=('palm',large,far,chirality),at=d,degrees=ang,parent=name+'_fore'):
        palm(c,large,far,chirality)
    s=1. if large else .64
    hinge=rot((chirality*11*s,24*s),ang)
    at=(d[0]+hinge[0],d[1]+hinge[1])
    opening=p.opening if large else p.small_open
    with c.part(name+'_finger',key=('finger',large,far,chirality),at=at,
                degrees=ang-chirality*46*opening,parent=name+'_palm'):
        moving_finger(c,large,far,chirality)
    if large and p.snap:
        with c.part(name+'_snap',key=('snap',),at=d,degrees=ang,parent=name+'_palm'):
            for a in (-65.,-20.,25.,70.):
                v=rot((0.,1.),a)
                c.line([(v[0]*5.,58.+v[1]*5.),(v[0]*14.,58.+v[1]*14.)],CREAM,1.8)


def face(c,p,yaw,proj,far,near):
    # Eye stalks and antennae retain independent anatomical attachments.
    for side in (far,near):
        a=proj(body_point(p,side*13,-19,34))
        b=proj(body_point(p,side*19,-39-3*p.raise_claw+8*p.slump,43+2*p.feel))
        L=max(3,round(math.dist(a,b)))
        with c.part(f'eye_{side:+d}',key=('eye',L,side==far,p.blink),at=a,
                    degrees=direction_degrees(a,b)-90,parent='shield'):
            C(c,[(-3,-4),(-4,2),(-3,L),(0,L+3),(3,L),(4,2),(3,-4)],VIOLET,INK,1.3)
            c.line([(-1,1),(-1,L-1)],BLUE_LIGHT,1.1)
            c.oval((0,L),5.7,5.,HORN,INK,1.4)
            if p.blink:
                c.line([(-3,L),(3,L)],CREAM,1.1)
            else:
                c.oval((0,L+.4),3.4,3.5,'#a98451',None)
                c.disk((.6,L+.5),2.,INK,None)
                c.disk((-1.1,L+1.7),1.,CREAM,None)
        base=proj(body_point(p,side*8,-10,43))
        mid=proj(body_point(p,side*(23+3*p.feel),-26+6*p.slump,56))
        tip=proj(body_point(p,side*(37+5*p.feel),-35+10*p.slump,82+3*p.feel))
        local=[(x-base[0],y-base[1]) for x,y in (base,mid,tip)]
        with c.part(f'antenna_{side:+d}',key=('antenna',tuple((round(x,1),round(y,1)) for x,y in local)),at=base,parent='shield'):
            a0,a1,a2=local
            c.line(bezier(a0,a1,a1,a2),RED_DARK,1.85)
            c.line(bezier(a0,a1,a1,a2),RED_LIGHT,.85)
    at=proj(body_point(p,0,4,43))
    with c.part('mouthparts',key=('mouth',yaw),at=at,parent='shield'):
        c.oval((0,2),10 if abs(yaw)<80 else 7,5.2,BLUE_DARK,INK,1.4)
        for s in (-1,1):
            C(c,[(s*2,-3),(s*7,-2),(s*9,3),(s*6,9),(s*2,7)],RUST,INK,1.)
            c.line([(s*4,0),(s*5,5)],RED_LIGHT,1.)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__]); proj,depth=yaw_camera(yaw,CX,depth_to_y=.18)
    far,near=sorted((-1,1),key=lambda side:depth(body_point(p,side*20,0,0)))
    tilt=math.sin(math.radians(yaw))*p.lean
    at=proj(body_point(p,0,-5,-22))
    # Bind the parent before any dependent limbs are painted.
    root=proj(body_point(p,0,-7,10))
    c.bind('shield',root,degrees=tilt)
    for side in (far,near):
        a=proj(body_point(p,side*12,13,-47));b=proj(body_point(p,side*23,23,-54))
        _section(c,f'reduced_leg_{side:+d}',a,b,4.4,side==far,parent='shield',taper=.72)
    for j in (2,1,0):leg(c,p,far,j,proj,True)
    arm(c,p,far,yaw,proj,True)
    with c.part('abdomen',key=('abdomen',yaw),at=at,degrees=tilt,parent='shield'):
        abdomen(c,yaw)
    with c.part('shield',key=('shield',yaw)):
        shield(c,yaw)
    for j in (2,1,0):leg(c,p,near,j,proj,False)
    face(c,p,yaw,proj,far,near)
    arm(c,p,near,yaw,proj,False)
    if p.alarm:
        with c.part('alarm',key=('alarm',),at=(root[0],root[1]-58),parent='shield'):
            c.line([(0,-8),(0,1)],'#ed795d',3.)
            c.disk((0,6),1.65,'#ed795d',None)
    if p.hurt:
        with c.part('hurt_fx',key=('hurt',round(p.hurt,2)),at=root,parent='shield'):
            for x,y in [(-34,-31),(-14,-42),(16,-38),(34,-24)]:
                c.line([(x,y),(x+4,y-7*p.hurt)],CREAM,1.45)
    if p.dust:
        with c.part('dust_fx',key=('dust',round(p.dust,2)),at=(root[0],GROUND-10),parent='shield'):
            for x,y,r in [(-42,-1,4),(-25,0,5),(21,0,4),(39,-2,3)]:
                c.oval((x*(.8+.2*p.dust),y-3*p.dust),r*p.dust+1,2.2,'#b6a38b',None)
    image=c.finish(ground_lock=True)
    return rigdoc.faded_canvas(image,max(0.,p.fade)) if p.fade<1. else image


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    sample = pinch_sample(i, PINCH_START) if base == 'attack_side' else (base, i, n)
    return view_frame(pose(*sample),yaw)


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
