"""A one-eyed giant with a stone club and a genuinely monocular face rig.

Anatomical parts use fixed-length IK and independent local rasters. The club
belongs to one physical hand in both facings. The game chooses whether this
character is a shepherd, smith, guard, or hostile giant.
"""
from __future__ import annotations

import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'cyclops'
FRAME_SIZE = (500, 436)
CX, GROUND = 242., 392.
BODY_BOX = (180, 112, 300, 393)
ARM_LENGTHS = (53., 50.)
LEG_LENGTHS = (48., 47.)
STANCE = .64
GRIP_OFFSET = (0., 13.)
BASE_ROWS = [
    ('idle', 12, 125), ('walk', 16, 95), ('run', 16, 70),
    ('talk', 12, 105), ('notice', 8, 90), ('sit_idle', 12, 125),
    ('crouch', 8, 90), ('windup', 10, 80), ('attack_side', 16, 65),
    ('slam', 18, 70), ('block', 8, 90), ('jump', 8, 80),
    ('fall', 8, 95), ('land', 8, 65), ('hit', 8, 75),
    ('death', 14, 85), ('death_idle', 1, 200), ('turnaround', 5, 100),
]
MIRROR_OF = {r+'~mirrored': r for r, _, _ in BASE_ROWS if r != 'turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored', n, ms) for r, n, ms in BASE_ROWS if r != 'turnaround']
LOOPS = {'idle','walk','run','talk','sit_idle','crouch','block','fall','death_idle'}
TWEENS = [r for r, _, _ in ROWS if MIRROR_OF.get(r,r) not in ('turnaround','death_idle')]

INK = '#3b3031'
SKIN = '#bb8466'
SKIN_L = '#d5a081'
SKIN_D = '#98644f'
SKIN_DEEP = '#795046'
FAR = '#946451'
FAR_L = '#b67f63'
HAIR = '#493630'
HAIR_L = '#735044'
HAIR_D = '#35292b'
FUR = '#b4a48b'
FUR_L = '#d7c8ad'
FUR_D = '#857662'
CLOTH = '#8f554a'
CLOTH_L = '#af7060'
CLOTH_D = '#69403a'
LEATHER = '#664837'
LEATHER_L = '#967151'
BRONZE = '#c1a272'
LINEN = '#cbbba0'
LINEN_L = '#e6d7bb'
LINEN_D = '#a39178'
BONE = '#ece0c5'
EYE_WHITE = '#f8edc9'
IRIS = '#ce9a49'
MOUTH = '#56343a'

TRAITS = ['fantasy', 'cyclops', 'humanoid', 'giant', 'heavy']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Cyclops'},
    'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Standard',
             'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'jump': True}, 'interactions': {'talk': True}},
    'brain': {'default_preset': 'patrol_peaceful'}, 'actions': {'default_preset': 'peaceful'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {key: {'animation': row, 'events': []} for key,row in [
        ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'), ('locomotion.jump','jump'), ('locomotion.fall','fall'),
        ('interaction.talk','talk'), ('action.melee.primary','attack_side'),
        ('action.defense.block','block'), ('combat.hurt','hit'), ('combat.death','death')]},
    'tags': TRAITS,
    'authoring_description': 'A barrel-chested one-eyed giant with a broad jaw, dark hair, sheepskin shoulder mantle, patched red kilt, wrapped wrists and a stone-headed club. The single eye and moving jaw have separate expression tracks.',
    'gameplay_description': 'A peaceful giant by default, with conversation, seated, club swing and ground slam art. The game chooses its occupation, faction, combat behavior and attack effects.',
}


def shape(c, points, fill, edge=INK, width=2.):
    c.poly(catmull_rom_path(points, steps=9), fill, edge, width)


def line(c, points, fill, width=1.3):
    c.line(catmull_rom_path(points, closed=False, steps=8), fill, width)


def down_angle(a, b):
    x,y = sub(b,a)
    return math.degrees(math.atan2(-x,y))


def torso(c, root, pitch, view):
    f = view == 'front'; q = view == 'quarter'
    w = 65 if f else 57 if q else 47
    center = 0 if f else 13 if q else 22
    with c.part('torso', at=root, degrees=pitch, key=('torso',view)):
        shape(c,[(-w*.56,9),(-w*.78,-12),(-w*.87,-40),(-w-2,-69),
                 (-w,-92),(-w+17,-107),(-20,-112),(center,-108),
                 (w-13,-105),(w+1,-88),(w+3,-65),(w*.92,-37),
                 (w*.74,-8),(w*.50,9),(0,15)],SKIN,INK,2.5)
        shape(c,[(-w+2,-83),(-w+15,-101),(-22,-106),(center-9,-98),
                 (center-8,-78),(center-17,-61),(-w+16,-61),(-w+3,-70)],SKIN_L,None)
        shape(c,[(center+5,-98),(w-12,-101),(w-3,-88),(w-2,-71),
                 (w-16,-62),(center+10,-63),(center+2,-78)],SKIN_L,None)
        shape(c,[(-w+1,-69),(-w+6,-47),(-w*.69,-17),(-w*.54,1),
                 (-w*.30,4),(-w*.35,-24),(-w*.43,-47)],SKIN_D,None)
        shape(c,[(w-2,-56),(w-3,-30),(w*.62,-10),(w*.40,3),
                 (w*.22,-7),(w*.32,-25),(w*.43,-45)],SKIN_D,None)
        line(c,[(center,-94),(center-3,-80),(center,-62)],SKIN_D,1.65)
        line(c,[(-w+12,-65),(center-23,-58),(center-5,-62)],SKIN_DEEP,1.7)
        line(c,[(center+3,-62),(center+18,-59),(w-8,-66)],SKIN_DEEP,1.6)
        # The wide belly is deliberately less sculpted than the chest.
        shape(c,[(center-23,-48),(center-5,-51),(w*.57,-46),(w*.65,-25),
                 (w*.39,-9),(center-14,-9),(center-29,-25)],SKIN_L,None)
        line(c,[(center-18,-30),(center,-25),(center+17,-30)],SKIN_D,1.3)
        c.oval((center,-16),2.7,1.6,SKIN_DEEP,None)
        # The fur collar is symmetric in object space; no mirrored buckle trick.
        fur=[(-w-6,-86),(-w-5,-103),(-w+6,-114),(-w+19,-120),(-20,-116),
             (-14,-103),(-25,-94),(-30,-82),(-40,-87),(-48,-72),(-56,-78)] if f else [(-w-9,-81),(-w-7,-101),(-w+4,-113),(-w+18,-121),(-12,-117),(-8,-105),(-21,-96),(-22,-83),(-35,-86),(-42,-72)]
        if f:
            for s in (-1,1):
                c.poly([(s*x,y) for x,y in fur],FUR,INK,1.8)
                c.poly([(s*x,y) for x,y in [(-62,-100),(-49,-112),(-30,-113),(-24,-103),(-38,-99),(-43,-88)]],FUR_L,None)
                c.poly([(s*x,y) for x,y in [(-56,-84),(-47,-91),(-40,-87),(-37,-97),(-32,-88)]],FUR_D,None)
        else:
            c.poly(fur,FUR,INK,1.8)
            c.poly([(-w-2,-101),(-w+13,-113),(-14,-114),(-19,-103),(-35,-94),(-w+1,-90)],FUR_L,None)
            c.poly([(-w-4,-83),(-w+4,-91),(-35,-85),(-27,-95),(-23,-84),(-42,-73)],FUR_D,None)
        # Two necklace clasps, attached to the collar.
        line(c,[(center-24,-105),(center-16,-88),(center,-81),(center+16,-91),(center+20,-103)],LEATHER,2.4)
        c.poly([(center,-83),(center+6,-79),(center+3,-69),(center-4,-68),(center-7,-78)],BRONZE,INK,1.3)
        c.line([(center-4,-77),(center,-80),(center+3,-78)],LINEN_L,1.1)


def kilt(c,root,pitch,view,sway):
    w=46 if view=='front' else 42 if view=='quarter' else 37
    cx=0 if view=='front' else 11 if view=='quarter' else 19
    with c.part('kilt',at=root,degrees=pitch+sway,parent='torso',key=('kilt',view)):
        c.poly([(-w,-10),(w,-10),(w+7,17),(w+2,38),(w-13,30),(w-23,40),
                (4,36),(-6,43),(-19,35),(-w+7,38),(-w-7,20)],CLOTH,INK,2.1)
        c.poly([(-w,-4),(-w+16,0),(-w+18,18),(-w+10,34),(-w-5,20)],CLOTH_D,None)
        c.poly([(cx-9,-1),(cx+10,-1),(cx+12,24),(cx+5,39),(cx-7,32)],CLOTH_L,None)
        c.poly([(cx-7,10),(cx+7,9),(cx+8,23),(cx-7,25)],'#ad9470',LEATHER,1.)
        for x,y in [(cx-7,12),(cx-7,19),(cx+7,12),(cx+7,22)]:
            c.line([(x-2,y-1),(x+2,y+1)],LINEN_L,.9)
        shape(c,[(-w-2,-15),(-w*.4,-12),(w*.4,-12),(w+2,-15),
                 (w+4,-3),(w*.4,2),(-w*.4,2),(-w-4,-3)],LEATHER,INK,2.)
        line(c,[(-w,-12),(0,-9),(w,-12)],LEATHER_L,1.5)
        c.poly([(cx-10,-13),(cx+10,-13),(cx+10,0),(cx-10,0)],BRONZE,INK,1.4)
        c.poly([(cx-7,-10),(cx+7,-10),(cx+7,-3),(cx-7,-3)],LEATHER,None)
        c.line([(cx-3,-6),(cx+10,-6)],LINEN_L,1.6)


def ear(c,name,at,angle,view,s):
    with c.part(name,at=at,degrees=angle,parent='head',key=('ear',view,s)):
        shape(c,[(s*x,y) for x,y in [(0,-9),(9,-12),(17,-8),(18,1),(10,11),(1,8)]],SKIN,INK,1.7)
        shape(c,[(s*x,y) for x,y in [(4,-5),(11,-7),(13,-1),(8,5),(4,4)]],SKIN_D,None)


def head(c,at,angle,view,opening,expression):
    f=view=='front';q=view=='quarter'
    ex=0 if f else 10 if q else 23
    # One eye lies on the midsagittal plane; the side projection narrows it.
    def H(p): return add(at,rot(p,angle))
    if f or q:
        ear(c,'far_ear',H((-29,-3) if f else (27,-5)),angle,view,-1 if f else 1)
    pivot=(0,13) if f else (-14,13)
    jaw_at=H((0,13+opening*.37)) if f else H(pivot)
    jaw_angle=angle if f else angle+opening
    with c.part('mouth_interior',at=H(pivot),degrees=angle,scale_y=1+opening*.085,
                parent='head',key=('mouth_interior',view)):
        if f: shape(c,[(-24,0),(0,-2),(24,0),(18,8),(0,12),(-18,8)],MOUTH,None)
        else: shape(c,[(0,0),(26,-2),(49,-1),(48,8),(22,10),(0,5)],MOUTH,None)
    with c.part('jaw',at=jaw_at,degrees=jaw_angle,parent='head',key=('jaw',view)):
        if f:
            outline=[(-28,-4),(-29,6),(-21,20),(0,26),(21,20),(29,6),(28,-4)]
            beard=[(-25,7),(-15,13),(-8,15),(0,13),(8,15),(15,13),(25,7),
                   (22,19),(11,27),(0,32),(-12,27),(-22,19)]
            lip=[(-20,-1),(-8,1),(0,0),(8,1),(20,-1)]
        else:
            outline=[(-14,-5),(-15,6),(-7,18),(9,26),(29,24),(48,14),(48,5),(40,-2),(16,-3)]
            beard=[(-11,8),(0,14),(12,17),(26,15),(43,9),(45,16),(30,26),(19,32),(4,28),(-6,20)]
            lip=[(8,-1),(24,1),(44,-1)]
        shape(c,outline,SKIN_L,INK,2.)
        c.poly(beard,HAIR,INK,1.55)
        x=0 if f else 20
        line(c,[(x-8,17),(x-4,24),(x,27)],HAIR_L,1.5)
        line(c,[(x+9,16),(x+6,24),(x+3,28)],HAIR_L,1.1)
        line(c,lip,SKIN_DEEP,1.5)
    with c.part('head',at=at,degrees=angle,parent='neck',key=('head',view)):
        if f:
            outline=[(-30,-29),(-19,-44),(0,-48),(19,-44),(30,-29),(33,-8),(31,9),
                     (22,18),(9,16),(0,18),(-9,16),(-22,18),(-31,9),(-33,-8)]
            hi=[(-25,-28),(-14,-39),(0,-42),(15,-38),(24,-26),(21,-17),(0,-21),(-20,-17)]
        else:
            outline=[(-30,-30),(-17,-44),(1,-47),(20,-39),(28,-23),(30,-10),
                     (35,1),(38,11),(32,18),(15,16),(0,19),(-20,15),(-31,2),(-33,-14)]
            hi=[(-23,-28),(-14,-39),(1,-42),(17,-35),(23,-23),(16,-20),(-5,-23),(-20,-17)]
        shape(c,outline,SKIN,INK,2.2)
        shape(c,hi,SKIN_L,None)
        shape(c,[(-29,-13),(-20,-4),(-18,9),(-8,15),(-20,13),(-29,3)],SKIN_D,None)
        if f: shape(c,[(29,-13),(20,-4),(18,9),(8,15),(20,13),(29,3)],SKIN_D,None)
        # Cropped shaggy curls frame a high forehead, leaving the eye exposed.
        if f:
            hair=[(-31,-17),(-36,-30),(-29,-43),(-19,-45),(-14,-51),(-5,-47),
                  (1,-55),(10,-48),(19,-51),(27,-44),(35,-36),(34,-19),
                  (28,-27),(21,-35),(10,-38),(0,-39),(-12,-37),(-23,-31)]
        else:
            hair=[(-28,9),(-34,17),(-39,4),(-39,-4),(-35,-14),(-40,-21),(-33,-36),(-24,-45),
                  (-12,-47),(-7,-53),(2,-48),(9,-54),(19,-46),(26,-42),(25,-32),
                  (15,-37),(1,-40),(-12,-36),(-23,-28),(-25,-12)]
        c.poly(hair,HAIR,INK,1.8)
        line(c,[(-29,-25),(-25,-37),(-16,-42)],HAIR_L,1.7)
        line(c,[(-7,-45),(1,-48),(8,-44)],HAIR_L,1.4)
        if not f: line(c,[(-34,-14),(-31,-6),(-30,0)],HAIR_L,1.5)
    ear(c,'near_ear',H((29,-3) if f else (-27,-1)),angle,view,1 if f else -1)
    # Exactly one lid/sclera/pupil group in each view, with a central brow.
    with c.part('eye',at=H((ex,-13)),degrees=angle,parent='head',key=('single_eye',view,expression)):
        rx,ry=(20,12) if f else (17,11) if q else (13,10)
        if expression in ('blink','dead','hurt'):
            line(c,[(-rx,-1),(0,2),(rx,-1)],INK,2.6)
        else:
            height=ry*(.65 if expression=='angry' else 1.15 if expression=='notice' else 1.)
            shape(c,[(-rx-3,1),(-rx*.78,-height),(0,-height-3),(rx*.80,-height),(rx+2,1),
                     (rx*.55,height),(0,height+1),(-rx*.65,height-1)],SKIN_DEEP,None)
            shape(c,[(-rx,0),(-rx*.6,-height*.8),(0,-height),(rx*.65,-height*.7),(rx,0),
                     (rx*.56,height*.75),(0,height),(-rx*.61,height*.72)],EYE_WHITE,INK,1.65)
            gaze=0. if f else rx*.20
            if expression=='notice': gaze-=rx*.18
            c.oval((gaze,-.5),min(6.5,rx*.42),height*.74,IRIS,SKIN_DEEP,1.0)
            c.oval((gaze,-.5),min(3.5,rx*.23),height*.59,INK,None)
            c.disk((gaze-1.6,-height*.37),1.65,'#fff7dc',None)
        brow_y=-ry-(2 if expression!='notice' else 6)
        shape(c,[(-rx-5,brow_y+4),(-rx-3,brow_y-3),(-rx*.45,brow_y-6),(0,brow_y-6),
                 (rx*.45,brow_y-6),(rx+3,brow_y-3),(rx+5,brow_y+4),
                 (rx*.45,brow_y+1),(0,brow_y+3 if expression=='angry' else brow_y),(-rx*.45,brow_y+1)],HAIR,INK,1.35)
        line(c,[(-rx*.7,brow_y-2),(0,brow_y-4),(rx*.66,brow_y-2)],HAIR_L,1.1)
    with c.part('nose',at=H((ex,4)),degrees=angle,parent='head',key=('nose',view)):
        if f:
            shape(c,[(-6,-5),(0,-8),(6,-5),(11,1),(10,7),(0,9),(-10,7),(-11,1)],SKIN_L,INK,1.6)
            for x in (-5,5):c.oval((x,5),2.8,1.5,SKIN_DEEP,None)
        else:
            shape(c,[(-6,-6),(0,-8),(7,-3),(13,2),(12,7),(5,10),(-5,7)],SKIN_L,INK,1.6)
            c.oval((5,6),3.1,1.6,SKIN_DEEP,None)
    with c.part('lip',at=at,degrees=angle,parent='head',key=('lip',view)):
        if f: line(c,[(-22,16),(-9,14),(0,16),(9,14),(22,16)],INK,1.85)
        else: line(c,[(5,17),(17,15),(32,16),(37,14)],INK,1.85)


def limb(c,name,a,b,near,view,r0,r1,length,parent,wraps=False):
    col,hi=(SKIN,SKIN_L) if near or view=='front' else (FAR,FAR_L)
    with c.part(name,at=a,degrees=down_angle(a,b),scale_y=math.dist(a,b)/length,
                parent=parent,key=('limb',near,view,r0,r1,length,wraps)):
        L=length
        left=[(-r0*.68,-7),(-r0*.95,4),(-r0,L*.28),(-r0*.82,L*.52),(-r1*1.1,L*.82),(-r1*.80,L+5)]
        right=[(r0*.68,-7),(r0*.93,4),(r0*.94,L*.28),(r0*.78,L*.56),(r1*1.08,L*.83),(r1*.8,L+5)]
        shape(c,left+right[::-1],col,None)
        shape(c,[(-r0*.64,0),(-r0*.80,L*.22),(-r0*.62,L*.43),(-r1*.30,L*.70),
                 (r1*.09,L*.64),(r0*.12,L*.26),(-r0*.17,0)],hi,None)
        shape(c,[(r0*.56,5),(r0*.82,L*.25),(r0*.65,L*.52),(r1*.77,L+1),
                 (r1*.25,L+1),(r1*.30,L*.58),(r0*.34,L*.31)],SKIN_D if near or view=='front' else SKIN_DEEP,None)
        line(c,left[1:],INK,1.7);line(c,right[1:],INK,1.7)
        if wraps:
            y=L*.54;w=r1+3
            shape(c,[(-w-1,y),(-w-1,y+7),(-w,L-2),(-w+1,L+2),(w-1,L+2),(w,L-2),(w+1,y+7),(w+1,y)],LINEN,INK,1.45)
            for j in range(4):
                v=y+4+j*(L-y-4)/4
                line(c,[(-w,v),(0,v+2),(w,v-1)],LINEN_D,1.3)
                line(c,[(-w+1,v+1),(0,v+3),(w-2,v)],LINEN_L,.9)
        else:
            line(c,[(-r0*.45,L*.38),(-r0*.25,L*.46),(-r1*.17,L*.55)],SKIN_D,1.2)


def foot(c,name,at,angle,near,view,parent):
    col,hi=(SKIN,SKIN_L) if near or view=='front' else (FAR,FAR_L)
    with c.part(name,at=at,degrees=angle,parent=parent,key=('foot',near,view)):
        if view=='front':
            shape(c,[(-15,-9),(15,-9),(21,0),(22,7),(14,13),(5,12),(0,14),(-8,12),(-18,13),(-22,6)],col,INK,1.9)
            for x in (-13,-5,4,13):
                line(c,[(x,5),(x,10)],SKIN_D,1.0)
                c.oval((x+2,9),2.5,2.,BONE,None)
            line(c,[(-14,-1),(0,-3),(14,-1)],hi,1.5)
        else:
            toe=33 if view=='side' else 26
            shape(c,[(-14,-8),(10,-9),(16,-3),(toe-4,-1),(toe+1,6),(toe-2,12),(12,14),(-9,12),(-15,7)],col,INK,1.9)
            shape(c,[(0,-5),(12,-2),(toe-3,1),(toe-3,5),(12,7),(1,3)],hi,None)
            c.oval((toe-4,4),3.1,2.2,BONE,SKIN_D,.8)
            c.oval((toe-7,9),3.3,2.1,BONE,SKIN_D,.8)


def hand(c,name,at,angle,near,view,gesture,parent):
    col,hi=(SKIN,SKIN_L) if near or view=='front' else (FAR,FAR_L)
    with c.part(name,at=at,degrees=angle,parent=parent,key=('hand',near,view,gesture)):
        if gesture=='grip' or gesture=='fist':
            shape(c,[(-12,-6),(-18,4),(-18,15),(-12,24),(0,28),(12,25),(18,18),(18,6),(11,-4)],col,INK,2.)
            shape(c,[(-12,0),(4,-1),(12,5),(10,12),(-3,16),(-13,9)],hi,None)
            for x in (-10,-2,6):line(c,[(x+1,10),(x,17),(x+1,21)],SKIN_DEEP,1.2)
            shape(c,[(9,0),(16,4),(18,10),(12,16),(5,11),(7,5)],col,INK,1.3)
        else:
            shape(c,[(-12,-6),(10,-6),(15,2),(19,10),(16,18),(11,13),
                     (13,25),(8,31),(4,26),(1,34),(-4,33),(-7,28),(-12,30),(-17,25),(-20,12),(-15,0)],col,INK,2.)
            shape(c,[(-12,-1),(6,0),(11,9),(6,18),(-10,16),(-14,7)],hi,None)
            for x in (-11,-4,3):line(c,[(x,18),(x+1,25)],SKIN_D,1.1)


def club(c,at,angle,parent):
    """Wooden handle and bound stone, with the grip at the origin."""
    with c.part('club',at=at,degrees=angle,parent=parent,key='stone_club'):
        shape(c,[(-5,-25),(5,-25),(7,-5),(8,30),(9,56),(-8,56),(-7,25),(-6,-3)],LEATHER,INK,2.)
        line(c,[(-2,-22),(-3,-6),(0,15),(-1,36),(1,51)],LEATHER_L,2.1)
        c.poly([(-19,37),(-5,29),(16,34),(27,50),(25,69),(10,84),(-9,85),(-26,72),(-29,52)],'#77716b',INK,2.3)
        c.poly([(-19,37),(-5,29),(16,34),(18,48),(3,51),(-13,45)],'#aaa298',None)
        c.poly([(18,48),(27,50),(25,69),(10,84),(7,66),(3,51)],'#5a5756',None)
        c.poly([(-29,52),(-13,45),(3,51),(7,66),(-9,85),(-26,72)],'#89837b',None)
        c.line([(-19,38),(-13,45),(3,51),(18,48),(16,34)],'#c2b7a8',1.2)
        c.line([(3,51),(7,66),(-9,84)],'#615d58',1.5)
        # Two leather lashings visibly secure the stone to the shaft.
        for y in (39,54):
            c.poly([(-27,y+5),(-20,y),(24,y+5),(26,y+11),(-19,y+6),(-26,y+11)],LEATHER,INK,1.15)
            c.line([(-23,y+5),(-19,y+2),(23,y+7)],LEATHER_L,1.3)
        c.line([(-4,28),(-2,36),(4,41),(7,37),(3,30)],LINEN,2.)


def scene(row,i,n,view='side',*,opposite=False):
    t=frame_phase(i,n,row in LOOPS); w=math.tau*t
    c=PartScene(sys.modules[__name__],subpixel=True)
    f=view=='front';q=view=='quarter'
    moving=row in ('walk','run'); speed=1. if row=='walk' else 1.35
    bob=1.3*math.sin(w); pitch=2.+1.4*math.sin(w); nod=0.; opening=0.; crouch=0.;dead=0.
    wind=strike=slam=block=dx=0.; expression='neutral'
    if moving:
        bob=-2.5*abs(math.sin(w)); pitch=4.+3.*speed; nod=-pitch*.4
    elif row=='talk':
        opening=3.+17.*max(0,math.sin(2*w));nod=3.5*math.sin(w)
    elif row=='notice':
        k=math.sin(math.pi*t);nod=-11*k;expression='notice';opening=5*k
    elif row=='sit_idle':crouch=1.12;pitch=1.
    elif row=='crouch':crouch=.7;pitch=17.
    elif row=='windup':
        # Hold the club overhead when the windup repeats.
        wind=.91+.025*math.sin(w)
        pitch=2.-12*wind
        expression='angry'
        opening=8*wind
    elif row=='attack_side':
        wind=smooth_track(t,[(0,1),(.27,0),(1,0)])
        strike=smooth_track(t,[(0,0),(.27,1),(.52,.9),(.85,.14),(1,0)])
        pitch=2.-16*wind+22*strike;dx=9*strike;expression='angry';opening=12*strike
    elif row=='slam':
        wind=smooth_track(t,[(0,0),(.37,1),(.52,.9),(.68,0),(1,0)])
        slam=smooth_track(t,[(0,0),(.51,0),(.70,1),(.83,.65),(1,0)])
        pitch=2.-12*wind+24*slam;crouch=.5*slam;dx=8*slam;expression='angry';opening=12*max(wind,slam)
    elif row=='block':block=1.;pitch=-3.;crouch=.15;expression='angry'
    elif row in ('jump','fall'):bob=-16.;pitch=-7. if row=='jump' else 8.;nod=-pitch*.4
    elif row=='land':crouch=.75*math.sin(math.pi*t);pitch=2.+12*crouch
    elif row=='hit':
        k=math.sin(math.pi*t);pitch=2.-23*k;opening=14*k;dx=-8*k;expression='hurt'
    elif row in ('death','death_idle'):
        dead=smooth_track(t,[(0,0),(1,1)]) if row=='death' else 1.
        pitch=2.-86*dead;nod=-8*dead;expression='dead' if dead>.6 else 'hurt';opening=5*dead
    if row=='idle' and i==n-2:expression='blink'
    root=(CX+dx,GROUND-96+bob+39*crouch+27*dead)
    def B(x,y):return add(root,rot((x,y),pitch))
    hips=[(-28,2),(28,2)] if f else [(18,2),(-18,2)] if q else [(7,2),(-8,2)]
    feet=[-39.,39.] if f else [29.,-25.] if q else [13.,-11.]
    shoulders=[(-54,-91),(54,-91)] if f else [(43,-88),(-40,-90)] if q else [(24,-89),(-20,-92)]
    knees={}

    def draw_leg(j):
        near=bool(j);name='near_leg' if near!=opposite else 'far_leg'
        x=feet[j];depth=0. if near or f else -6.;lift=0.;pa=0.
        if moving:x,lift,pa=sample_step(t+(0 if near else .5),x,19*speed,14*speed,stance=STANCE,pitch_per_lift=.46)
        if row in ('jump','fall'):lift=28. if near else 23.;x+=12. if near else -10.;pa=8. if near else -8.
        if row in ('attack_side','slam'):x+=(12. if near else -9.)*max(strike,slam)
        if row=='sit_idle':x+=(50. if near else 62.) if not f else (8. if near else -8.)
        if dead:x+=dead*(64 if near else 47);pa=-10*dead
        hip=B(*hips[j]);target=(CX+x,GROUND-15+depth-lift)
        knee,ankle=two_bone_ik_points(hip,target,*LEG_LENGTHS,bend=1. if not f or near else -1.,extension_margin=.12)
        limb(c,name+'_thigh',hip,knee,near,view,23.,17.,LEG_LENGTHS[0],'torso')
        limb(c,name+'_shin',knee,ankle,near,view,17.,12.,LEG_LENGTHS[1],name+'_thigh',wraps=True)
        foot(c,name+'_foot',ankle,pa,near,view,name+'_shin');knees[j]=knee

    def draw_arm(j):
        near=bool(j);armed=near!=opposite;name='near_arm' if armed else 'far_arm'
        hx,hy=(70. if near else -70.,1.) if f else ((-53.,-5.) if near else (56.,-3.)) if q else ((-12.,-6.) if near else (45.,-5.))
        gesture='grip' if armed else 'relaxed'; club_angle=-54.
        if moving:
            swing=math.sin(w+(0 if near else math.pi))*17*speed
            hx+=swing;hy-=abs(swing)*.21;club_angle-=swing*.36
        if row=='talk' and not armed:
            hx+=23.;hy-=34+9*math.sin(w);gesture='open'
        if row=='notice' and not armed:hy-=22*math.sin(math.pi*t)
        if wind and armed:
            hx=(1-wind)*hx+wind*(-10.);hy=(1-wind)*hy+wind*(-168.)
            club_angle=-54.-126.*wind
        if strike and armed:
            hx=(1-strike)*hx+strike*85.;hy=(1-strike)*hy+strike*(-58.)
            club_angle=-54.-126.*wind-19.*strike
        if slam and armed:
            hx=(1-slam)*hx+slam*62.;hy=(1-slam)*hy+slam*(-64.)
            club_angle=-54.-126.*wind+38.*slam
        if block and armed:hx=35.;hy=-73.;club_angle=-151.
        if block and not armed:hx=48.;hy=-58.;gesture='fist'
        if row in ('jump','fall'):hy-=18.;hx+=9.;club_angle=-52.
        if row=='sit_idle' and armed:club_angle=-86.;hy-=6.
        if dead:club_angle=-89.;hx+=15*dead;hy-=15*dead
        target=B(hx,hy)
        if row=='sit_idle' and not armed:target=add(knees[j],(-9,-22))
        if slam and armed:
            # Place the striking stone head near the ground, not inside it.
            impact=(CX+78.,GROUND-90.)
            target=tuple(a+(b-a)*slam for a,b in zip(target,impact))
        shoulder=B(*shoulders[j])
        elbow,wrist=two_bone_ik_points(shoulder,target,*ARM_LENGTHS,bend=-1. if not f or not near else 1.,extension_margin=.12)
        hand_angle=down_angle(elbow,wrist)
        limb(c,name+'_upper',shoulder,elbow,near,view,25.,16.,ARM_LENGTHS[0],'torso')
        limb(c,name+'_lower',elbow,wrist,near,view,19.,13.,ARM_LENGTHS[1],name+'_upper',wraps=True)
        if armed:
            club(c,add(wrist,rot(GRIP_OFFSET,hand_angle)),club_angle,name+'_hand')
        hand(c,name+'_hand',wrist,hand_angle,near,view,gesture,name+'_lower')

    draw_leg(0);draw_arm(0)
    torso(c,root,pitch,view)
    draw_leg(1);kilt(c,root,pitch,view,1.8*math.sin(w) if moving else 0.)
    neck=B(0 if f else 8 if q else 12,-108)
    with c.part('neck',at=neck,degrees=pitch,parent='torso',key=('neck',view)):
        shape(c,[(-22,11),(-26,-6),(-20,-24),(0,-29),(20,-23),(25,-7),(22,11)],SKIN,INK,1.9)
        shape(c,[(-15,-14),(-2,-23),(12,-19),(17,2),(9,8),(-8,5)],SKIN_L,None)
    head_at=add(neck,rot((0,-18) if f else (5,-18),pitch))
    head(c,head_at,pitch+nod,view,opening,expression)
    # Paint the viewer-near arm (and its held club, if any) over the
    # complete face. The opposite-facing pose swaps anatomical identities,
    # not the depth order: draw_arm(0) is still behind the body and head.
    draw_arm(1)
    return c


def pose(row,i,n,view='side',*,opposite=False):
    return scene(row,i,n,view,opposite=opposite).finish(ground_lock=row in ('death','death_idle'))


def render_frame(row,i,n):
    module=sys.modules[__name__]
    if row=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view,opposite=i<2)
        return reflect(module,im) if i<2 else im
    im=pose(MIRROR_OF.get(row,row),i,n,opposite=row in MIRROR_OF)
    return reflect(module,im) if row in MIRROR_OF else im


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={a:a for a,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                    pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
