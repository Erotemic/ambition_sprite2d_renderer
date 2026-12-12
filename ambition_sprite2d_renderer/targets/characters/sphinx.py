"""Winged lion with a humanlike face and a ceremonial collar.

The lion painters are shared with the manticore. Independent head, wing,
limb and tail tracks give the sphinx its own poses and personality.
"""
from __future__ import annotations

import math
from pathlib import Path
from dataclasses import dataclass
import sys

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ...core.slash_envelope import convex_hull
from ._leonine_art import leg, leg_track, torso, INK, FUR, GOLD, PALE, SHADOW, LEG_TRACK_PARENTS
from ._imp_parts import bone

TARGET_NAME = 'sphinx'
FRAME_SIZE = (640, 520)
CX, GROUND = 319.5, 465.
BODY_BOX = (210, 172, 430, 466)
POUNCE_CONTACT = (5, 6, 7)
GUST_CONTACT = (8, 9, 10)
BASE_ROWS = [('idle',12,120), ('walk',16,90), ('run',16,65),
             ('talk',12,105), ('notice',8,80), ('sit',12,80),
             ('sit_idle',12,120), ('sit_talk',12,105), ('stand',12,80),
             ('attack_side',14,65), ('wing_gust',16,60), ('block',8,85), ('jump',10,80),
             ('fly_idle',16,80), ('fly',16,65), ('fall',10,85),
             ('land',10,75), ('hit',8,70), ('death',14,85),
             ('death_idle',1,200), ('turnaround',5,100)]
MIRROR_OF = {a+'~mirrored':a for a,_,_ in BASE_ROWS if a != 'turnaround'}
ROWS = BASE_ROWS + [(a+'~mirrored',n,ms) for a,n,ms in BASE_ROWS if a!='turnaround']
LOOPS = {'idle','walk','run','talk','sit_idle','sit_talk','block','fly','fly_idle','fall','death_idle'}
TWEENS = [a for a,_,_ in ROWS if MIRROR_OF.get(a,a) not in ('death_idle','turnaround')]
TRAITS = ['fantasy','sphinx','quadruped','winged','intelligent']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Sphinx'},
    'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'capabilities': {'traversal': {'walk':True,'jump':True,'fly':True},
                     'interactions':{'talk':True}},
    'brain':{'default_preset':'patrol_peaceful'}, 'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'animation_bindings':{k:{'animation':a,'events':[]} for k,a in [
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('locomotion.jump','jump'),
        ('locomotion.fly','fly'),('locomotion.fall','fall'),('interaction.talk','talk'),
        ('action.melee.primary','attack_side'),('action.defense.block','block'),
        ('combat.hurt','hit'),('combat.death','death')]},
    'tags':TRAITS,
    'authoring_description':'A tawny lion with a humanlike face, dark mane, gold and indigo ornaments, and two articulated feathered wings.',
    'gameplay_description':'A peaceful creature by default. It can sit, speak, fly, or defend itself. Dialogue and combat rules belong to the game.',
}

HAIR='#51312f'; HAIR_L='#81503a'; HAIR_D='#37242a'
SKIN='#d3a071'; SKIN_L='#edbb8d'; SKIN_D='#a96e51'
CREAM='#f3ddac'; FEATHER='#e3b76e'; FEATHER_D='#ac7c4d'; FEATHER_L='#f7e6bd'
FAR_FEATHER='#b89362'; FAR_LIGHT='#e3c38b'; FAR_DARK='#8d6548'
METAL='#d9af55'; METAL_L='#ffe1a0'; METAL_D='#986633'; BLUE='#514e76'; BLUE_D='#36334f'; GEM='#b55338'


def shape(c,pts,fill,edge=INK,w=1.8):
    c.poly(catmull_rom_path(pts,steps=9),fill,edge,w)


def line(c,pts,fill,w=1.2):
    c.line(catmull_rom_path(pts,closed=False,steps=8),fill,w)


def feather(c,a,b,width,fill,light,dark,*,edge_width=1.05,shaft=True):
    """Overlapping tapered vanes, with a restrained rachis and edge shadow."""
    dx,dy=sub(b,a); length=math.hypot(dx,dy); nx,ny=-dy/length,dx/length
    def p(t,w): return (a[0]+dx*t+nx*w,a[1]+dy*t+ny*w)
    shape(c,[p(0,-width*.20),p(.22,-width*.43),p(.61,-width*.40),
             p(.87,-width*.23),b,p(.88,width*.23),p(.61,width*.46),
             p(.25,width*.48),p(.04,width*.24)],fill,INK if edge_width else None,edge_width)
    # The lit half of the vane follows its long axis, rather than a stripe
    # with a hard transverse end. The trailing half has one soft shadow.
    shape(c,[p(.13,-width*.22),p(.38,-width*.34),p(.76,-width*.25),p(.96,0),
             p(.67,-width*.04),p(.34,-width*.02)],light,None)
    shape(c,[p(.21,width*.22),p(.58,width*.39),p(.86,width*.18),p(.98,0),
             p(.57,width*.17),p(.30,width*.10)],dark,None)
    if shaft:
        line(c,[p(.21,0),p(.54,0),p(.84,0)],dark,.65)


WING_LENGTHS=(82.,132.)
TAIL_LENGTHS=(27.,29.,30.,28.,25.)
LEG_LENGTHS=(57.,55.)
# The turnaround views are orthographic projections. In front, fore-aft
# elbow and hock flexion projects into depth, not sideways bow-leggedness.
FRONT_LEG_LENGTHS={True:(53.,52.),False:(52.,49.)}
QUARTER_LEG_LENGTHS=(55.,53.)
STANCE=.66
BODY_RISE=123.


def wing_joints(at,angle,fold):
    wrist=add(at,rot((WING_LENGTHS[0],0),angle))
    return wrist, angle+fold, add(wrist,rot((WING_LENGTHS[1],0),angle+fold))


def wing(c,name,at,angle,fold,far,sign):
    """A layered avian wing with a broad shoulder and a tapered primary fan.

    The proximal coverts occlude the wrist joint; the distal fan rotates as
    its own rigid part. Both maintain a small overlap at every authored fold.
    """
    fill,light,dark=(FAR_FEATHER,FAR_LIGHT,FAR_DARK) if far else (FEATHER,FEATHER_L,FEATHER_D)
    wrist,tip_angle,_=wing_joints(at,angle,fold)
    def S(p):return (p[0],sign*p[1])
    with c.part(name+'_fan',at=wrist,degrees=tip_angle,parent=name+'_arm',key=('wing_fan',far,sign)):
        # The longest primaries lie toward the leading edge, with a graded
        # trailing edge rather than a separate row of identical spear tips.
        tips=[(147,4),(146,22),(135,40),(119,55),(99,65),(78,66),(57,60)]
        for i in reversed(range(len(tips))):
            feather(c,S((-8+i*4.,-6+i*4.2)),S(tips[i]),28.-i*1.2,fill,light,dark)
        # A continuous leading-edge skin/feather base hides the feather roots.
        shape(c,[S(p) for p in [(-16,-10),(-1,-20),(22,-18),(46,-10),
                 (65,4),(56,23),(37,39),(12,41),(-10,25)]],fill,INK,1.45)
        shape(c,[S(p) for p in [(-10,-13),(5,-17),(24,-15),(46,-6),
                 (57,3),(32,3),(10,9),(-11,10)]],light,None)
        # Greater coverts overlap the primary quills; each has a tapered tip.
        for i in reversed(range(5)):
            feather(c,S((-3+i*8,-9+i*2)),S((26+i*9,27+i*3)),
                    17.-i*.7,fill,light,dark,edge_width=.65,shaft=False)
    with c.part(name+'_arm',at=at,degrees=angle,parent='torso',key=('wing_arm',far,sign)):
        # Secondaries grow along the forearm. Longer inner feathers make the
        # wing read as a single continuous surface instead of two separate fans.
        for i in reversed(range(7)):
            x=5+11*i
            feather(c,S((x,-1)),S((x+13,66-1.4*i)),30.-.8*i,fill,light,dark)
        # Wide scapular cover with a scalloped lower edge, no capsule-like rim.
        shape(c,[S(p) for p in [(-15,-3),(-13,-19),(6,-27),(25,-25),
                 (46,-19),(68,-14),(83,-11),(91,1),(88,15),(77,25),
                 (62,30),(50,34),(38,37),(23,39),(8,34),(-8,23)]],fill,INK,1.75)
        shape(c,[S(p) for p in [(-8,-17),(6,-23),(23,-21),(43,-15),(68,-10),
                 (84,-6),(74,4),(50,9),(25,13),(3,15),(-8,8)]],light,None)
        for i in reversed(range(5)):
            x=5+16*i
            feather(c,S((x-6,-7)),S((x+8,33-1.2*i)),19.-i*.6,
                    fill,light,dark,edge_width=.65,shaft=False)
        # Small overlapping scapular feathers make the shoulder merge into
        # the larger covert row. Avoid a circular plate over the joint.
        for i in (2,1,0):
            feather(c,S((-11+5*i,-12+4*i)),S((10+5*i,16+4*i)),
                    15.-i*.9,fill,light,dark,edge_width=.5,shaft=False)


def tail_points(root,t,dead,air):
    angles=(-151,-157,-139,-101,-64)
    points=[root]
    for i,(L,a) in enumerate(zip(TAIL_LENGTHS,angles)):
        angle=(1-dead)*a+dead*(-178+8*i)+11*math.sin(math.tau*t-i*.55)*(1-dead)+air*10
        points.append(add(points[-1],rot((L,0),angle)))
    return points


def tail(c,points):
    a=points[-1]; d=sub(a,points[-2]); angle=math.degrees(math.atan2(d[1],d[0]))
    with c.part('tail_tuft',at=a,degrees=angle,parent='tail_4',key='tuft'):
        shape(c,[(-7,-5),(3,-12),(15,-13),(27,-8),(38,0),(24,10),(13,13),(0,8)],HAIR,INK,1.8)
        shape(c,[(0,-7),(11,-9),(23,-5),(30,0),(13,2),(2,4)],HAIR_L,None)
        line(c,[(5,5),(17,7),(27,2)],HAIR_D,1.2)
    for i in reversed(range(len(points)-1)):
        a,b=points[i:i+2]
        r=9.4-i*1.2
        # The shared soft-contour painter carries each fixed-length link.
        bone(c,f'tail_{i}',a,b,r,r-.6,FUR,GOLD,INK,bulk=1.)


def neck(c,at,angle,view):
    """A compact throat widening into a furred lion chest."""
    with c.part('neck',at=at,degrees=angle,parent='torso',key=('neck',view)):
        if view=='front':
            pts=[(-43,20),(-38,-5),(-28,-27),(-19,-47),(0,-53),(19,-47),
                 (28,-27),(38,-5),(43,20),(31,37),(14,44),(0,43),(-14,44),(-31,37)]
        else:
            pts=[(-39,25),(-38,3),(-27,-21),(-18,-48),(1,-53),(22,-47),
                 (33,-23),(38,4),(37,25),(28,40),(10,43),(-15,38)]
        shape(c,pts,FUR,None)
        line(c,pts[:9],INK,1.7)
        shape(c,[(-17,-45),(-25,-20),(-22,3),(-22,22),(-8,32),(0,42),
                 (13,33),(24,19),(20,3),(15,-19),(13,-44)],PALE,None)
        # Soft short fur marks in the throat-to-chest transition.
        line(c,[(-14,28),(-10,34),(-8,30)],GOLD,1.15)
        line(c,[(6,30),(9,35),(13,29)],GOLD,1.15)
        line(c,[(-31,-4),(-28,11),(-20,24)],SHADOW,1.4)


def hair(c,at,angle,view):
    """Rear mane silhouette, with foreground locks painted separately."""
    with c.part('mane',at=at,degrees=angle,parent='head',key=('mane',view)):
        shape(c,[(-39,-17),(-44,-41),(-28,-56),(-4,-60),(20,-55),(37,-42),
                 (44,-18),(43,2),(47,24),(42,41),(43,58),(28,50),(20,60),
                 (8,19),(-9,19),(-18,59),(-29,47),(-44,57),(-47,38),
                 (-53,24),(-45,4)],HAIR_D,INK,2.2)
        for side in (-1,1):
            x=side*30
            shape(c,[(x*.45,-51),(x,-47),(x*1.2,-23),(x*.9,-3),
                     (x*1.35,28),(x*.82,51),(x*.64,37),(x*.65,10),(x*.42,-17)],HAIR,None)
            line(c,[(x*.7,-45),(x,-18),(x*.88,8),(x*1.08,36)],HAIR_L,1.7)


def foreground_hair(c,at,angle,view):
    """Near temple locks sit over the skull and tuck under the jewelry."""
    with c.part('mane_front',at=at,degrees=angle,parent='head',key=('mane_front',view)):
        for side in ((-1,1) if view=='front' else (-1,)):
            def S(x,y):return (side*x,y)
            shape(c,[S(x,y) for x,y in [(13,-46),(29,-43),(37,-29),(34,-10),
                     (30,9),(35,23),(39,36),(29,50),(21,42),(19,26),
                     (24,8),(23,-10),(20,-26)]],HAIR,INK,1.55)
            shape(c,[S(x,y) for x,y in [(18,-40),(28,-36),(31,-23),(27,-5),
                     (25,12),(30,28),(29,40),(24,34),(23,14),(24,-8),(23,-24)]],HAIR_L,None)
            line(c,[S(x,y) for x,y in [(30,-27),(30,-9),(27,10),(33,29)]],HAIR_D,1.15)
        # The forehead's hairline rounds the crown and covers the scalp seam.
        shape(c,[(-29,-31),(-25,-44),(-8,-51),(11,-49),(26,-40),(28,-32),
                 (12,-40),(-7,-42),(-22,-34)],HAIR,INK,1.2)


def head(c,at,angle,view,opening,eyes,angry):
    front=view=='front';quarter=view=='quarter'; off=0 if front else 9 if quarter else 22
    def H(p):return add(at,rot(p,angle))
    hair(c,at,angle,view)
    with c.part('head',at=at,degrees=angle,parent='neck',key=('head',view)):
        if front:
            pts=[(-27,-26),(-20,-39),(0,-43),(20,-39),(27,-26),(27,-5),(21,13),
                 (12,24),(0,29),(-12,24),(-21,13),(-27,-5)]
        elif quarter:
            pts=[(-30,-23),(-20,-38),(0,-43),(19,-37),(28,-24),(31,-7),
                 (30,7),(24,19),(13,27),(2,30),(-13,24),(-25,12),(-30,-3)]
        else:
            pts=[(-30,-23),(-19,-39),(0,-43),(19,-37),(26,-25),(28,-12),
                 (32,-4),(36,1),(33,5),(28,5),(30,12),(25,19),(17,26),
                 (6,29),(-11,24),(-24,13),(-30,-3)]
        shape(c,pts,SKIN,INK,2.)
        shape(c,[(-23,-24),(-14,-35),(3,-38),(17,-30),(12,-22),(-4,-23),(-16,-16)],SKIN_L,None)
        if front:
            for s in (-1,1):
                shape(c,[(s*25,-4),(s*19,2),(s*12,12),(s*10,21),(s*17,20),(s*23,11)],SKIN_D,None)
        else:
            shape(c,[(-26,-7),(-20,4),(-12,14),(2,25),(-7,24),(-20,15),(-25,7)],SKIN_D,None)
        for s in ((-1,1) if front else (-1,)):
            x=s*(28 if front else 30)
            shape(c,[(x,-12),(x+s*12,-22),(x+s*17,-16),(x+s*9,-4),(x+s*2,1)],SKIN,INK,1.4)
            line(c,[(x+s*3,-11),(x+s*9,-15),(x+s*5,-6)],SKIN_D,1.3)
            c.oval((x+s*5,-1),4,6,METAL,INK,1.2)
            c.oval((x+s*5,-1),2,4,HAIR_D,None)
    # Face rasters are finite expression shapes, not full-frame textures.
    with c.part('face',at=at,degrees=angle,parent='head',key=('face',view,eyes,angry)):
        coords=[(-12,-12,8.),(12,-12,8.)] if front else ([(-3,-12,8.5),(19,-13,5.3)] if quarter else [(17,-13,8.)])
        for x,y,r in coords:
            if eyes=='closed':
                line(c,[(x-r,y),(x,y+2),(x+r,y)],HAIR_D,2.1)
            else:
                high=2.5 if angry else 4.0
                shape(c,[(x-r,y),(x-r*.3,y-high),(x+r*.44,y-high*.6),(x+r,y),(x+r*.2,y+3.6),(x-r*.35,y+3.4)],CREAM,HAIR_D,1.25)
                gaze=.15 if front else .9
                iris=min(2.8,r*.42)
                c.oval((x+gaze,y),iris,3.05,METAL,HAIR_D,.7)
                c.oval((x+gaze+.15,y),iris*.49,2.45,HAIR_D,None)
                c.oval((x+gaze-.5,y-1.2),.7,.8,FEATHER_L,None)
                line(c,[(x-r-1,y-.4),(x-r*.2,y-high),(x+r,y-1)],HAIR_D,1.6)
            line(c,[(x-r,y-7+(2 if angry else 0)),(x,y-9),(x+r*.8,y-7)],HAIR,2.4)
        if front:
            line(c,[(-2,-5),(-3,2),(0,5),(3,2)],SKIN_D,1.15)
            c.oval((-3,4),1.35,.7,SKIN_D,None)
            c.oval((3,4),1.35,.7,SKIN_D,None)
        elif quarter:
            line(c,[(10,-7),(13,-2),(16,2),(14,5),(10,5)],SKIN_D,1.15)
        else:
            line(c,[(26,-4),(28,1),(25,5)],SKIN_D,1.15)
        # Cheek light is subdued enough not to read as a second eye.
        if front:
            for x in (-15,15):line(c,[(x-3,1),(x,0),(x+3,1)],SKIN_L,1.25)
        else:
            line(c,[(-1,0),(4,-1),(8,0)],SKIN_L,1.25)
    mouth=(0,14) if front else (off,14)
    with c.part('mouth',at=H(mouth),degrees=angle,parent='head',key=('mouth',view,opening,angry)):
        w=10.5 if front else 9. if quarter else 7.5
        if opening:
            shape(c,[(-w,0),(0,-2),(w,0),(w*.65,opening),(0,opening+1),(-w*.6,opening)],'#632e33',HAIR_D,1.)
            c.poly([(-w*.65,0),(w*.65,0),(w*.4,2),(-w*.4,2)],CREAM,None)
        else:
            line(c,[(-w,0),(0,1),(w,-1 if not angry else 1)],'#804439',1.6)
        line(c,[(-4,opening+3),(3,opening+3)],SKIN_D,.9)
    foreground_hair(c,at,angle,view)
    with c.part('diadem',at=at,degrees=angle,parent='head',key=('diadem',view)):
        # The gold band follows the hairline. Its central stone is on the forehead.
        x=0 if front else 8 if quarter else 19
        shape(c,[(-29,-31),(-24,-43),(-8,-48),(12,-47),(27,-38),(29,-31),
                 (12,-36),(-8,-36),(-20,-30)],METAL,INK,1.4)
        line(c,[(-26,-36),(-10,-44),(10,-43),(25,-36)],METAL_L,1.5)
        c.poly([(x-9,-40),(x,-61),(x+9,-40),(x,-29)],METAL,INK,1.4)
        c.poly([(x-5,-40),(x,-53),(x+5,-40),(x,-33)],GEM,METAL_D,.9)
        c.line([(x-3,-40),(x,-49)],METAL_L,1.)
        # Banded temple ornaments fall over the mane.
        for s in ((-1,1) if front else (-1,)):
            bx=s*(29 if front else 31)
            c.poly([(bx-5,-34),(bx+5,-34),(bx+8,22),(bx-7,24)],BLUE,INK,1.5)
            for y in (-30,-14,4,19):
                c.poly([(bx-5.5,y),(bx+5.5,y),(bx+7,y+4),(bx-7,y+4)],METAL,INK,.65)
            line(c,[(bx-3,-29),(bx-3,19)],METAL_L,.85)


def collar(c,at,angle,view):
    """A broad, perspective-specific necklace laid against the chest."""
    with c.part('collar',at=at,degrees=angle,parent='neck',key=('collar',view)):
        # Side views project the far edge of the necklace toward the muzzle.
        # Build curved bands from corresponding points, not a flat pentagon.
        if view=='front':
            top=[(-35,-8),(-25,5),(-12,13),(0,16),(12,13),(25,5),(35,-8)]
            bottom=[(-41,-1),(-32,16),(-16,25),(0,29),(16,25),(32,16),(41,-1)]
        elif view=='quarter':
            top=[(-34,-8),(-23,6),(-10,13),(5,16),(20,11),(30,2),(34,-9)]
            bottom=[(-39,-2),(-29,16),(-13,26),(5,30),(23,22),(35,11),(39,-4)]
        else:
            top=[(-34,-10),(-25,3),(-12,12),(9,16),(24,12),(32,3),(35,-7)]
            bottom=[(-40,-3),(-31,12),(-15,24),(9,30),(28,24),(38,13),(40,-2)]
        def band(lo,hi):
            return [(a[0]+(b[0]-a[0])*lo,a[1]+(b[1]-a[1])*lo) for a,b in zip(top,bottom)]+[(a[0]+(b[0]-a[0])*hi,a[1]+(b[1]-a[1])*hi) for a,b in reversed(list(zip(top,bottom)))]
        shape(c,band(0.,1.),METAL,INK,1.45)
        shape(c,band(.22,.77),BLUE,BLUE_D,.8)
        for a,b in zip(top[1:-1],bottom[1:-1]):
            c.line([(a[0]+(b[0]-a[0])*u,a[1]+(b[1]-a[1])*u) for u in (.20,.79)],METAL_L,1.6)
        line(c,top,METAL_L,1.35)
        line(c,bottom,METAL_D,1.)
        x=0 if view=='front' else 5 if view=='quarter' else 9
        c.poly([(x-7,22),(x,15),(x+7,22),(x,34)],METAL,INK,1.)
        c.poly([(x-4,22),(x,18),(x+4,22),(x,30)],GEM,METAL_D,.65)


@dataclass(frozen=True)
class Pose:
    t:float; bob:float=0.; pitch:float=0.; seated:float=0.; air:float=0.; dead:float=0.
    reach:float=0.; spread:float=0.; nod:float=0.; opening:int=0; angry:bool=False; eyes:str='open'


def get_pose(row,t):
    w=math.tau*t
    if row=='idle':return Pose(t,bob=math.sin(w),nod=1.5*math.sin(w),eyes='closed' if .82<t<.92 else 'open')
    if row=='walk':return Pose(t,bob=-1.8*math.cos(2*w),pitch=1.6*math.sin(w),nod=-1.7*math.sin(w))
    if row=='run':return Pose(t,bob=1-2*math.sin(w)**2,pitch=1.6*math.sin(w),nod=-1.6*math.sin(w),spread=.12)
    if row=='talk':return Pose(t,bob=.7*math.sin(w),nod=3*math.sin(w),opening=(0,3,6,3)[int(t*12)%4])
    if row=='notice':return Pose(t,nod=-10*math.sin(math.pi*t),spread=.3*math.sin(math.pi*t),opening=3)
    if row in ('sit','sit_idle','sit_talk','stand'):
        u=1. if row in ('sit_idle','sit_talk') else smooth_track(t,[(0,0),(1,1)]) if row=='sit' else smooth_track(t,[(0,1),(1,0)])
        return Pose(t,seated=u,bob=28*u,pitch=-29*u,nod=20*u+math.sin(w)*u, opening=(0,3,6,3)[int(t*12)%4] if row=='sit_talk' else 0)
    if row in ('attack_side','block'):
        k=1. if row=='block' else smooth_track(t,[(0,0),(.27,1),(.39,0),(.60,.48),(1,0)])
        reach=0. if row!='attack_side' else smooth_track(t,[(0,0),(.28,0),(.39,1),(.55,.82),(1,0)])
        return Pose(t,bob=11*k+3*reach,pitch=5*k-5*reach,spread=.55*k+.3*reach,nod=6*k,reach=reach,opening=8 if reach>.25 else 3,angry=True)
    if row == 'wing_gust':
        brace = smooth_track(t, [(0, 0), (.31, 1), (.47, 1), (.58, 0), (.73, .34), (1, 0)])
        beat = smooth_track(t, [(0, 0), (.44, 0), (.58, 1), (.68, 1), (1, 0)])
        return Pose(t, bob=7*brace + 9*beat, pitch=-6*brace + 9*beat,
                    nod=4*brace - 6*beat, angry=True)
    if row in ('fly','fly_idle'):
        return Pose(t,bob=3*math.sin(w),air=1.,pitch=4*math.sin(w) if row=='fly_idle' else -4+3*math.sin(w),spread=1.,nod=-3*math.sin(w))
    if row in ('jump','fall','land'):
        a=1. if row=='fall' else smooth_track(t,[(0,0),(1,1)]) if row=='jump' else smooth_track(t,[(0,1),(1,0)])
        return Pose(t,air=a,pitch=(-12 if row=='jump' else 9)*a,spread=.8*a)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(t,bob=5*k,pitch=-7*k,spread=.35*k,nod=-9*k,eyes='closed' if k>.5 else 'open',opening=3)
    if row in ('death','death_idle'):
        d=1. if row=='death_idle' else smooth_track(t,[(0,0),(.8,1),(1,1)])
        return Pose(t,dead=d,bob=55*d,pitch=6*d,nod=34*d,eyes='closed' if d>.35 else 'open')
    raise ValueError(row)


def leg_joints(row,q,view,root,opposite=False):
    def B(p):return add(root,rot(p,q.pitch))
    if view=='side':
        specs=[((-57,-18),(-57,-13),False,False),((68,-18),(79,-13),False,True),
               ((-75,-4),(-75,0),True,False),((49,-4),(56,0),True,True)]
    elif view=='quarter':
        specs=[((-63,-19),(-72,-15),False,False),((61,-18),(76,-13),False,True),
               ((-51,-3),(-47,-4),True,False),((23,-5),(27,0),True,True)]
    else:
        specs=[((-40,-14),(-49,-15),True,False),((40,-14),(49,-15),False,False),
               ((-28,-4),(-29,0),True,True),((28,-4),(29,0),False,True)]
    ret=[]
    for hip,(x,depth),near,fore in specs:
        y=GROUND-10+depth; pa=0.
        if row in ('walk','run'):
            speed=1 if row=='walk' else 1.40
            phase=q.t+(.5 if not near else 0)+(.25 if fore else 0)
            x,lift,pa=sample_step(phase,x,19*speed,15*speed,stance=STANCE if row=='walk' else .56)
            y-=lift
        if not fore:x+=q.seated*29
        if q.dead:x+=(22 if fore else -9)*q.dead
        name = leg_track(near, fore, opposite=opposite)
        if name == 'near_fore':
            x+=q.reach*50;y-=q.reach*34;pa=-20*q.reach
        hip=B(hip)
        foot=(CX+x,y)
        if q.air:
            target=B(((48 if fore else -63)+(12 if not near else 0),49+(12 if fore else 0)))
            foot=tuple(a+(b-a)*q.air for a,b in zip(foot,target));pa+=q.air*20
        toe_offset=0. if view=='front' else 4. if view=='quarter' else 7.
        wrist=add(foot,rot((-toe_offset,-13),pa))
        bend=(-1. if fore else 1.) if view!='front' else (-1. if near else 1.)
        lengths=FRONT_LEG_LENGTHS[fore] if view=='front' else QUARTER_LEG_LENGTHS if view=='quarter' else LEG_LENGTHS
        knee,ankle=two_bone_ik_points(hip,wrist,*lengths,bend=bend,extension_margin=.12)
        foot=add(ankle,rot((toe_offset,13),pa))
        ret.append((name,hip,knee,ankle,foot,near,fore,pa))
    return ret


def scene(row,i,n,view='side',*,opposite=False):
    q=get_pose(row,frame_phase(i,n,row in LOOPS)); w=math.tau*q.t
    c=PartScene(sys.modules[__name__],subpixel=True)
    root=(CX,GROUND-BODY_RISE+q.bob-53*q.air)
    def B(p):return add(root,rot(p,q.pitch))
    front=view=='front'; quarter=view=='quarter'
    near_at=B((-5 if not front else -25,-32)); far_at=B((17 if not front else 25,-32 if front else -39))
    # A folded wing sweeps toward the rump. During flight both shoulder
    # and wrist rotate, with the same two bone lengths in every sample.
    near_ang=-158+q.spread*(8+47*math.cos(w))+2*math.sin(w)+q.dead*10
    near_fold=-12+q.spread*(7+11*math.sin(w))
    if front or quarter:
        far_ang=(-38 if front else -52)-q.spread*24; far_fold=19
        near_ang=-142+q.spread*24;near_fold=-19
    else:
        far_ang=-139+q.spread*(-7+44*math.cos(w-.18))+q.dead*14
        far_fold=-9+q.spread*(4+10*math.sin(w-.18))
    if row == 'wing_gust':
        stroke = smooth_track(q.t, [(0, 0), (.31, 1), (.46, 1), (.58, -.70), (.67, -.61), (1, 0)])
        near_ang += 77.*stroke
        far_ang += 63.*stroke
        near_fold -= 18.*stroke
        far_fold -= 13.*stroke
    wing(c,'near_wing' if opposite else 'far_wing',far_at,far_ang+q.pitch,far_fold,not front,1 if front or quarter else -1)
    if not front:
        tail(c,tail_points(B((-86,-4) if not quarter else (-70,-4)),q.t,q.dead,q.air))
    limbs=leg_joints(row,q,view,root,opposite)
    def draw(l):
        name,h,k,a,p,near,fore,pa=l
        leg(c,name,h,k,a,p,near=near or front,fore=fore,view=view,angle=pa)
        if fore:
            # The bracelet is rigidly attached to the wrist, not the floor.
            angle=math.degrees(math.atan2(-(p[0]-a[0]),p[1]-a[1]))
            with c.part(name+'_cuff',at=a,degrees=angle,parent=name+'_wrist',key=('cuff',view)):
                shape(c,[(-9,-4),(9,-4),(10,2),(9,7),(-9,7),(-10,2)],METAL,INK,1.1)
                c.poly([(-7,-2),(7,-2),(7,1),(-7,1)],METAL_L,None)
                c.poly([(-3,2),(0,-1),(3,2),(0,5)],GEM,METAL_D,.75)
    # Order by projected depth, not anatomical track name: mirrored rows
    # keep the same physical paw identities but swap which side is visible.
    background=[l for l in limbs if (not l[6] if front else not l[5])]
    foreground=[l for l in limbs if (l[6] if front else l[5])]
    for l in background:draw(l)
    torso(c,root,view=view,angle=q.pitch)
    # The near wing covers the flank and rear leg. In flight it also lies
    # over the tucked foreleg during the downstroke. On the ground the
    # weight-bearing foreleg is in front of the wing shoulder.
    airborne=row in ('fly','fly_idle','jump','fall','land')
    for l in foreground:
        if not l[6] or airborne:draw(l)
    wing(c,'far_wing' if opposite else 'near_wing',near_at,near_ang+q.pitch,near_fold,False,-1)
    for l in foreground:
        if l[6] and not airborne:draw(l)
    if row == 'wing_gust' and i in GUST_CONTACT:
        drift = i - GUST_CONTACT[0]
        with c.part('gust', at=(CX + 66. + 12.*drift, GROUND - 39.), parent='torso',
                    key=('gust', drift)):
            c.poly([(0, 7), (19, -4), (40, -11), (67, -13), (60, -7),
                    (37, -4), (16, 2)], '#e9ce94', None)
            c.poly([(12, 18), (26, 10), (52, 4), (60, 3), (55, 8),
                    (34, 11), (26, 15)], '#c99e65', None)
            c.poly([(33, 21), (47, 15), (55, 13), (52, 17)], '#e9ce94', None)
    x=0 if front else 39 if quarter else 63
    neck_at=B((x,-31))
    neck(c,neck_at,q.pitch,view)
    head_at=add(neck_at,rot((0 if front else 8,-60),q.pitch))
    collar(c,add(neck_at,rot((0,-7),q.pitch)),q.pitch,view)
    head(c,head_at,q.pitch+q.nod,view,q.opening,q.eyes,q.angry)
    return c


TRACK_PARENTS = dict(LEG_TRACK_PARENTS)
for i in range(5):TRACK_PARENTS[f'tail_{i}']='torso' if i==0 else f'tail_{i-1}'


def pose(row,i,n,view='side',*,opposite=False):
    return scene(row,i,n,view,opposite=opposite).finish(ground_lock=row in ('death','death_idle'))


def render_frame(row,i,n):
    if row=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view,opposite=i<2)
        return reflect(sys.modules[__name__],im) if i<2 else im
    im=pose(MIRROR_OF.get(row,row),i,n,opposite=row in MIRROR_OF)
    return reflect(sys.modules[__name__],im) if row in MIRROR_OF else im


def pounce_hitbox():
    count = next(n for row,n,_ in BASE_ROWS if row == 'attack_side')
    frames = [{'poly': []} for _ in range(count)]
    for i in POUNCE_CONTACT:
        q = get_pose('attack_side', frame_phase(i, count, False))
        root = (CX, GROUND-BODY_RISE+q.bob)
        _, _, _, _, foot, _, _, pitch = next(limb for limb in leg_joints('attack_side', q, 'side', root)
                                               if limb[0] == 'near_fore')
        outline = ((-11, -13), (5, -13), (19, -7), (21, 4), (10, 10), (-11, 8))
        frames[i]['poly'] = convex_hull(add(foot, rot(p, pitch)) for p in outline)
    return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True); transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
                    frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                    body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={a:a for a,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                    attack_hitboxes={'attack_side': pounce_hitbox()},
                    pose_bodies='authored',parts=True,frame_transform_out=transform,
                    tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True,track_parents=TRACK_PARENTS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
