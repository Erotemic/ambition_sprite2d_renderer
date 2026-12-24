"""A bridge troll with large hands, a stooped back, and a separate jaw.

The troll can talk, guard a crossing, or fight. The game assigns its policy.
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
from ...core.slash_envelope import convex_hull
from ._rat_parts import limb_segment

TARGET_NAME = 'troll'
FRAME_SIZE = (432, 360)
CX, GROUND = 216., 320.
BODY_BOX = (159, 87, 274, 321)
ARM_LENGTHS = (53., 58.)
LEG_LENGTHS = (40., 42.)
STANCE = .66
STRIDE = {'walk': 24., 'run': 37.}  # half of one step, in frame pixels
FIST_OUTLINE = [(-12,-6),(-17,4),(-17,15),(-10,25),(2,28),(13,25),(19,16),(18,5),(11,-3)]
SWEEP_CONTACT = (5, 6, 7)
SLAM_CONTACT = (9, 10)
BASE_ROWS = [('idle',12,125), ('walk',16,100), ('run',16,70),
             ('talk',12,105), ('sit_idle',12,125), ('notice',8,90),
             ('crouch',6,90), ('raise_fist',10,75), ('attack_side',16,65),
             ('slam',16,75), ('block',8,90), ('jump',8,80), ('fall',8,95),
             ('land',8,65), ('hit',8,75), ('death',14,85),
             ('death_idle',1,200), ('turnaround',5,100)]
MIRROR_OF = {row+'~mirrored':row for row,_,_ in BASE_ROWS if row!='turnaround'}
ROWS = BASE_ROWS + [(row+'~mirrored',n,ms) for row,n,ms in BASE_ROWS if row!='turnaround']
LOOPS = {'idle','walk','run','talk','sit_idle','crouch','block','fall','death_idle'}
GAIT_CYCLES = {row+side: 2.*STRIDE[row]/STANCE for row in STRIDE for side in ('','~mirrored')}
TWEENS = [row for row,_,_ in ROWS if MIRROR_OF.get(row,row) not in ('turnaround','death_idle')]

INK = '#303332'
SKIN = '#7c8968'
SKIN_LIGHT = '#a9b18a'
SKIN_SHADE = '#596d59'
SKIN_DEEP = '#495c51'
FAR = '#5b6a57'
FAR_LIGHT = '#86957a'
FACE = '#a1a886'
FACE_SHADE = '#737d65'
NOSE = '#9f9c79'
NOSE_SHADE = '#787e61'
HAIR = '#494b40'
HAIR_L = '#7e816a'
HAIR_D = '#343b33'
CLOTH = '#a2724e'
CLOTH_L = '#c29c6e'
CLOTH_D = '#715039'
LEATHER = '#594635'
LEATHER_L = '#957453'
ROPE = '#c4ae83'
TOOTH = '#e2d6b5'
NAIL = '#c1b798'
EYE = '#d5bc6b'

ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME, 'display_name':'Troll'},
    'body': {'body_plan':'HumanoidBiped', 'body_kind':'Standard', 'mass_class':'Heavy',
             'locomotion_hint':'Walk', 'traits':['fantasy','troll','humanoid','heavy']},
    'capabilities': {'traversal':{'walk':True,'jump':True}, 'interactions':{'talk':True}},
    'brain': {'default_preset':'patrol_peaceful'},
    'actions': {'default_preset':'peaceful'},
    'visual': {'default_pose':'idle', 'portrait':{'animation':'idle','frame':0}},
    'animation_bindings': {key:{'animation':row,'events':[]} for key,row in [
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('locomotion.jump','jump'),('locomotion.fall','fall'),
        ('interaction.talk','talk'),('action.melee.primary','slam'),('action.melee.run','attack_side'),('action.defense.block','block'),
        ('combat.hurt','hit'),('combat.death','death')]},
    'tags': ['fantasy','troll','humanoid','heavy'],
    'authoring_description':'A large olive-grey troll with a broad stooped torso, long arms, a heavy brow, a long nose, and rough cloth at the waist. The face has separate eyelids and jaw art.',
    'gameplay_description':'A heavy biped. Idle, seated, talk, strike and ground-slam poses are available. The game defines the toll keeper, resident or hostile actor policy and attack effects.',
}


def shape(c, points, fill, edge=INK, width=2.):
    c.poly(catmull_rom_path(points,steps=10),fill,edge,width)


def line(c, points, color, width=1.4):
    c.line(catmull_rom_path(points,closed=False,steps=8),color,width)


def down_angle(a,b):
    x,y=sub(b,a)
    return math.degrees(math.atan2(-x,y))


def torso(c,root,pitch,view):
    """Paint a broad shoulder girdle, tapered belly and a low back."""
    with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
        if view=='front':
            outline=[(-30,8),(-43,-8),(-43,-39),(-61,-66),(-58,-89),
                     (-40,-104),(-18,-106),(0,-101),(18,-106),(40,-104),
                     (58,-89),(61,-66),(43,-39),(43,-8),(30,8),(0,16)]
            shape(c,outline,SKIN,INK,2.6)
            for s in (-1,1):
                shape(c,[(s*8,-91),(s*30,-100),(s*49,-87),(s*49,-70),
                         (s*31,-57),(s*9,-60),(s*3,-73)],SKIN_LIGHT,None)
                shape(c,[(s*50,-65),(s*42,-43),(s*39,-18),(s*29,-7),
                         (s*24,-25),(s*27,-49)],SKIN_SHADE,None)
                line(c,[(s*6,-59),(s*24,-55),(s*43,-61)],SKIN_DEEP,1.7)
            line(c,[(0,-89),(0,-75),(0,-60)],SKIN_SHADE,1.8)
            shape(c,[(-20,-47),(0,-51),(23,-47),(32,-23),(23,-5),
                     (0,0),(-23,-5),(-32,-23)],FACE,None)
            line(c,[(-22,-26),(0,-20),(22,-26)],FACE_SHADE,1.65)
            line(c,[(-13,-12),(0,-9),(13,-12)],FACE_SHADE,1.3)
        else:
            q=view=='quarter'; w=49 if q else 38
            outline=[(-w*.61,10),(-w*.90,-13),(-w*.88,-35),(-w-6,-66),
                     (-w-8,-88),(-w+6,-105),(-w+32,-109),(14,-102),
                     (35 if q else 34,-90),(w+5,-66),(w+6,-44),
                     (w+11,-22),(w-4,3),(12,15),(-w*.18,15)]
            shape(c,outline,SKIN,INK,2.6)
            shape(c,[(-w-1,-86),(-w+7,-100),(-w+30,-103),
                     (13,-96),(24,-83),(18,-64),(-9,-59),(-w+4,-70)],SKIN_LIGHT,None)
            shape(c,[(-w-1,-72),(-w+4,-50),(-w+4,-20),(-w*.50,0),
                     (-w*.25,9),(-w*.20,-24),(-w*.38,-50)],SKIN_SHADE,None)
            shape(c,[(15,-62),(w+1,-58),(w+6,-40),(w+8,-22),
                     (w-8,-5),(7,-5),(-5,-22),(2,-49)],FACE,None)
            line(c,[(4,-61),(19,-56),(w-3,-62)],SKIN_DEEP,1.6)
            line(c,[(9,-29),(23,-25),(w+3,-30)],FACE_SHADE,1.5)
            line(c,[(12,-13),(26,-12),(w-6,-14)],FACE_SHADE,1.2)
            if q:
                line(c,[(-9,-90),(-6,-74),(-4,-64)],SKIN_SHADE,1.55)
        # The upper back has clusters of raised, irregular calluses.
        for x,y in ([(-42,-85),(42,-85)] if view=='front' else [(-30,-96),(-14,-100)]):
            c.poly([(x-8,y-1),(x-3,y-6),(x+3,y-5),(x+7,y+1),
                    (x+2,y+5),(x-5,y+3)],SKIN_SHADE,None)
            c.line([(x-7,y-2),(x-3,y-5),(x+2,y-4)],FAR_LIGHT,1.)
            c.line([(x+1,y-4),(x-1,y),(x+2,y+3)],SKIN_DEEP,.85)
        # A simple stone pendant gives the otherwise bare torso a personal detail.
        nx=0 if view=='front' else 21
        line(c,[(nx-19,-97),(nx-12,-82),(nx,-69),(nx+9,-82),(nx+13,-96)],LEATHER,2.6)
        line(c,[(nx-17,-94),(nx-11,-81),(nx,-70)],ROPE,1.)
        c.poly([(nx,-75),(nx+6,-70),(nx+4,-60),(nx-3,-57),(nx-7,-67)],'#a5a59a',INK,1.35)
        c.line([(nx-5,-67),(nx,-72),(nx+4,-69)],'#d5d1b9',1.4)


def wrap(c,root,pitch,view,sway):
    """A woven waist wrap with a leather belt and a repair patch."""
    w=43 if view=='front' else 39 if view=='quarter' else 33
    with c.part('wrap',at=root,degrees=pitch+sway,parent='torso',key=('wrap',view)):
        outline=[(-w,-9),(w,-9),(w+5,11),(w+3,24),(w-8,30),(w-15,24),
                 (6,32),(-5,26),(-15,31),(-w+10,25),(-w-3,23),(-w-6,7)]
        shape(c,outline,CLOTH,INK,2.1)
        shape(c,[(-w,-4),(-w-3,11),(-w+4,22),(-w+11,24),(-w+15,10),(-w+11,-5)],CLOTH_D,None)
        shape(c,[(w-14,-4),(w-1,1),(w+1,17),(w-8,25),(w-14,21),(w-12,8)],CLOTH_D,None)
        for x in (-w*.45,w*.30):
            line(c,[(x,-1),(x-2,10),(x+1,22)],CLOTH_L,1.5)
        # The wide belt holds the wrap at the hip pivot.
        shape(c,[(-w-1,-13),(-w*.35,-11),(w*.32,-11),(w+1,-13),
                 (w+2,-3),(w*.35,0),(-w*.35,0),(-w-2,-3)],LEATHER,INK,1.8)
        line(c,[(-w+1,-11),(-w*.3,-9),(w*.35,-9),(w-1,-11)],LEATHER_L,1.7)
        bx=0 if view=='front' else 9 if view=='quarter' else 17
        c.oval((bx,-5),7,5.5,'#b9a77c',INK,1.5)
        c.oval((bx,-5),4,2.8,LEATHER,None)
        c.line([(bx-2,-5),(bx+6,-5)],'#dbcca6',1.4)
        # The patch is placed toward the front of the wrap in every yaw.
        px=0 if view=='front' else 21
        c.poly([(px-5,6),(px+8,5),(px+10,17),(px-3,19)],CLOTH_D,LEATHER,1.1)
        for x,y in [(px-4,9),(px-3,14),(px+6,7),(px+8,14)]:
            c.line([(x-1,y-2),(x+1,y+2)],ROPE,.9)


def ear(c,name,at,angle,near,view,side=1):
    col=SKIN if near or view=='front' else FAR
    with c.part(name,at=at,degrees=angle,parent='head',key=('ear',near,view,side)):
        pts=[(side*x,y) for x,y in [(1,-9),(10,-13),(21,-16),(25,-10),(21,0),(11,9),(0,6)]]
        shape(c,pts,col,INK,2.)
        shape(c,[(side*x,y) for x,y in [(4,-5),(12,-8),(19,-10),(17,-2),(11,4),(5,4)]],SKIN_DEEP,None)
        line(c,[(side*9,-7),(side*16,-9),(side*20,-10)],SKIN_LIGHT,1.2)


def hair(c,at,angle,view):
    with c.part('hair',at=at,degrees=angle,parent='head',key=('hair',view)):
        if view=='front':
            # Receding hairline, irregular temples, and a few coarse top locks.
            pts=[(-27,14),(-37,2),(-35,-17),(-28,-32),(-19,-36),(-18,-43),
                 (-7,-39),(-3,-47),(5,-40),(15,-43),(23,-36),(31,-32),
                 (36,-17),(35,0),(29,13),(25,-10),(20,-23),(12,-28),
                 (1,-30),(-10,-28),(-20,-21),(-24,-8)]
            accents=[[(-30,3),(-32,-15),(-24,-27)],[(-16,-34),(-12,-37),(-8,-33)],
                     [(-3,-39),(0,-42),(3,-36)],[(26,-26),(32,-15),(30,-1)]]
        else:
            pts=[(-28,21),(-41,13),(-39,2),(-45,-5),(-38,-11),(-43,-20),
                 (-32,-29),(-27,-38),(-16,-39),(-13,-46),(-4,-41),
                 (1,-48),(9,-40),(16,-43),(23,-32),(18,-27),
                 (6,-32),(-7,-29),(-15,-21),(-18,-7),(-22,4),(-20,16)]
            accents=[[(-34,12),(-35,-1),(-30,-16)],[(-31,-21),(-24,-31),(-18,-34)],
                     [(-13,-37),(-8,-41),(-4,-37)],[(1,-41),(4,-43),(7,-38)]]
        c.poly(pts,HAIR,INK,1.8)
        for path in accents:
            line(c,path,HAIR_L,1.9)


def jaw(c,at,angle,view):
    """The lower jaw moves about its own hinge, including its lower lip."""
    front=view=='front'; q=view=='quarter'
    # Use a rotating jaw and a separate mouth-interior raster. Do not stretch teeth.
    if front:
        contour=[(-26,-5),(-25,9),(-17,21),(0,25),(17,21),(25,9),(26,-5),(0,-2)]
        chin=[(-16,11),(-8,15),(0,16),(8,15),(16,11),(10,20),(0,22),(-10,20)]
    else:
        end=36 if q else 40
        contour=[(-23,-7),(-26,5),(-19,17),(-1,25),(21,23),(end,12),(end+1,4),
                 (end-5,-1),(18,-2),(0,-4)]
        chin=[(-12,11),(0,15),(17,14),(end-6,10),(end-5,14),(18,20),(0,21),(-10,17)]
    with c.part('jaw',at=at,degrees=angle,parent='head',key=('jaw',view)):
        shape(c,contour,FACE,INK,2.1)
        shape(c,chin,SKIN_SHADE,None)
        if front:
            line(c,[(-18,11),(0,14),(18,11)],FACE_SHADE,1.5)
        else:
            line(c,[(7,12),(20,13),(34,8)],FACE_SHADE,1.6)


def tusks(c,at,angle,view):
    with c.part('tusks',at=at,degrees=angle,parent='jaw',key=('tusks',view)):
        xs=(-19,19) if view=='front' else (19,37) if view=='quarter' else (27,)
        for x in xs:
            # Roots are on the lower jaw; the tips curve over the upper lip.
            shape(c,[(x-4,8),(x-5,3),(x-4,-3),(x-1,-8),
                     (x+2,-7),(x+3,-1),(x+5,5),(x+3,8)],TOOTH,INK,1.2)
            c.line([(x-2,4),(x-2,0),(x,-4)],'#fff0cd',1.1)


def head(c,at,angle,view,mouth,expression):
    """Author a side, quarter or front projection of the same face."""
    f=view=='front';q=view=='quarter'
    def H(p):return add(at,rot(p,angle))
    if f:
        ear(c,'far_ear',H((-26,-10)),angle,False,view,-1)
    elif q:
        ear(c,'far_ear',H((18,-19)),angle-19,False,view,1)
    # The jaw pivots behind the cheek, not at the end of the mouth.
    pivot=(0,8) if f else (-14,9)
    if f:
        # Front view uses a vertical opening with the same separate jaw track.
        lower=H((pivot[0],pivot[1]+mouth*.28))
        jaw_angle=angle
    else:
        lower=H(pivot);jaw_angle=angle+mouth
    # A dark interior bridges the skull to the moving lower jaw.
    # Draw it behind both, so no teeth or chin detail are stretched.
    with c.part('mouth_interior',at=H(pivot),degrees=angle,
                scale_y=1.+mouth*.08,parent='head',key=('mouth_interior',view)):
        if f:
            shape(c,[(-20,-4),(20,-4),(18,5),(0,8),(-18,5)],HAIR_D,None)
        else:
            shape(c,[(0,-3),(30,-4),(51 if not q else 47,-2),(48 if not q else 44,5),(20,5),(0,3)],HAIR_D,None)
    jaw(c,lower,jaw_angle,view)
    with c.part('head',at=at,degrees=angle,parent='neck',key=('head',view)):
        if f:
            outline=[(-26,-25),(-16,-36),(0,-38),(16,-36),(26,-25),(31,-10),
                     (30,5),(23,17),(12,19),(0,16),(-12,19),(-23,17),(-30,5),(-31,-10)]
            shape(c,outline,SKIN,INK,2.3)
            shape(c,[(-19,-23),(0,-28),(19,-23),(23,-11),(19,0),(0,4),(-19,0),(-23,-11)],FACE,None)
            for s in (-1,1):
                shape(c,[(s*15,-2),(s*27,-1),(s*27,9),(s*20,15),(s*8,13),(s*7,6)],FACE,None)
                line(c,[(s*26,4),(s*24,10),(s*17,13)],SKIN_SHADE,1.4)
        else:
            end=32 if q else 35
            outline=[(-28,-25),(-16,-36),(1,-38),(16,-31),(24,-18),(26,-8),
                     (end,-3),(end+1,8),(end-3,12),(22,14),(8,16),(-11,19),(-26,10),(-31,-6)]
            shape(c,outline,SKIN,INK,2.3)
            shape(c,[(-22,-21),(-11,-31),(5,-30),(17,-22),(18,-9),(9,0),
                     (-5,-4),(-18,-6)],FACE,None)
            shape(c,[(-9,2),(8,-2),(22,0),(32,7),(24,13),(4,16),(-13,11)],FACE,None)
            line(c,[(-19,6),(-11,11),(-4,11)],SKIN_SHADE,1.5)
    hair(c,at,angle,view)
    if f:
        ear(c,'near_ear',H((26,-10)),angle,True,view,1)
    else:
        ear(c,'near_ear',H((-24,-7) if q else (-23,-7)),angle+8,True,view,-1)
    # Eye and brow poses use a small reusable set of expressions.
    with c.part('eyes',at=at,degrees=angle,parent='head',key=('eyes',view,expression)):
        eyes=[(-12,-10,7,5),(12,-10,7,5)] if f else ([(-7,-11,7,5),(20,-10,4,4)] if q else [(8,-12,7.5,5)])
        for x,y,rx,ry in eyes:
            if expression in ('blink','hurt','dead'):
                line(c,[(x-rx,y),(x,y+1),(x+rx,y-1)],INK,1.9)
            else:
                c.oval((x,y),rx+1.5,ry+1,SKIN_DEEP,None)
                c.oval((x,y),rx,ry,EYE,INK,1.5)
                c.oval((x+1.2,y+.25),2.6,3.7,INK,None)
                c.disk((x+.2,y-1.4),1.1,'#f7edce',None)
            slant=3.0 if expression=='angry' else -1.0 if expression=='notice' else 0.
            if f: slant*= -1 if x>0 else 1
            shape(c,[(x-rx-5,y-3-slant),(x-rx-2,y-9-slant),
                     (x+1,y-10),(x+rx+4,y-5+slant),(x+rx+2,y-2+slant),
                     (x+2,y-3)],SKIN_SHADE,INK,1.15)
            c.poly([(x-rx-3,y-5-slant),(x-rx-1,y-8-slant),(x,y-9),
                    (x+rx+3,y-5+slant),(x+rx,y-3+slant),(x-1,y-6)],HAIR_D,None)
            line(c,[(x-rx-1,y+6),(x,y+7),(x+rx-1,y+5)],FACE_SHADE,1.15)
    # A lower lip and two blunt lower tusks establish the expression.
    with c.part('upper_lip',at=at,degrees=angle,parent='head',key=('lip',view,expression)):
        if f:
            line(c,[(-19,16),(-8,14),(0,15),(8,14),(19,16)],INK,1.9)
            line(c,[(-16,12),(-10,13)],FACE_SHADE,1.2)
            line(c,[(10,13),(16,12)],FACE_SHADE,1.2)
        else:
            line(c,[(6,16),(14,13),(24,13),(31 if q else 34,14)],INK,1.9)
            line(c,[(5,10),(9,12),(13,12)],FACE_SHADE,1.1)

    tusks(c,lower,jaw_angle,view)
    # The large hooked nose overlays the brow and upper lip.
    with c.part('nose',at=at,degrees=angle,parent='head',key=('nose',view)):
        if f:
            pts=[(-8,-12),(-7,-5),(-11,2),(-12,9),(-7,13),(0,14),(7,13),
                 (12,9),(11,2),(7,-5),(8,-12),(0,-15)]
            shape(c,pts,NOSE,INK,1.8)
            c.oval((-5,9),3.2,1.8,SKIN_DEEP,None,angle=15)
            c.oval((5,9),3.2,1.8,SKIN_DEEP,None,angle=-15)
            shape(c,[(-5,-9),(-2,-12),(3,-9),(5,-2),(3,4),(-4,5),(-6,1)],FACE,None)
        else:
            x=23 if q else 26
            pts=[(x-11,-17),(x-4,-13),(x+3,-3),(x+13,2),(x+16,9),
                 (x+12,17),(x+4,19),(x-4,14),(x-9,7),(x-10,-4)]
            shape(c,pts,NOSE,INK,1.9)
            shape(c,[(x-7,-11),(x-3,-10),(x+4,0),(x+11,4),(x+12,9),
                     (x+5,12),(x-2,6)],FACE,None)
            c.oval((x+3,14),3.8,2.1,SKIN_DEEP,None,angle=-15)


def foot(c,name,at,angle,near,view,parent):
    col,light=(SKIN,SKIN_LIGHT) if near or view=='front' else (FAR,FAR_LIGHT)
    with c.part(name,at=at,degrees=angle,parent=parent,key=('foot',near,view)):
        if view=='front':
            pts=[(-13,-8),(13,-8),(17,-2),(19,5),(15,11),(6,10),(0,12),(-7,10),(-16,11),(-19,5)]
            shape(c,pts,col,INK,2.)
            for x in (-11,-4,4,11):
                c.oval((x,6),3.1,3.1,NAIL,INK,.85)
            line(c,[(-12,-3),(0,-4),(12,-3)],light,1.65)
        else:
            toe=29 if view=='side' else 23
            pts=[(-12,-8),(9,-9),(14,-4),(toe-2,-1),(toe+2,5),(toe-1,11),
                 (12,12),(-7,11),(-13,6)]
            shape(c,pts,col,INK,2.)
            shape(c,[(1,-5),(11,-2),(toe-4,0),(toe-2,4),(10,6),(1,3)],light,None)
            for x,y in [(toe-4,2),(toe-1,7)]:
                c.oval((x,y),3.5,2.7,NAIL,INK,.85,angle=18)


def leg(c,name,hip,target,near,view,foot_angle):
    col,light=(SKIN,SKIN_LIGHT) if near or view=='front' else (FAR,FAR_LIGHT)
    bend=1. if view!='front' or near else -1.
    knee,ankle=two_bone_ik_points(hip,target,*LEG_LENGTHS,bend=bend,extension_margin=.12)
    limb_segment(c,name+'_thigh',hip,knee,20.,14.,col,light,INK,parent='torso')
    limb_segment(c,name+'_shin',knee,ankle,14.,11.,col,light,INK,parent=name+'_thigh')
    foot(c,name+'_foot',ankle,foot_angle,near,view,name+'_shin')
    return knee


def hand(c,name,at,angle,near,view,gesture,parent):
    col,light=(SKIN,SKIN_LIGHT) if near or view=='front' else (FAR,FAR_LIGHT)
    with c.part(name,at=at,degrees=angle,parent=parent,key=('hand',near,view,gesture)):
        if gesture=='fist':
            shape(c,FIST_OUTLINE,col,INK,2.1)
            shape(c,[(-10,-2),(4,-1),(13,5),(12,12),(2,15),(-10,11)],light,None)
            for x in (-9,-1,7):
                line(c,[(x+2,10),(x,17),(x+1,21)],SKIN_DEEP,1.3)
            shape(c,[(9,0),(16,3),(18,10),(12,15),(5,10),(7,5)],col,INK,1.4)
        else:
            spread=gesture=='open'
            tips=(-14,-5,4,13) if spread else (-11,-4,3,10)
            pts=[(-11,-7),(10,-7),(13,0),(17,5),(18,12),(15,16),(10,12),
                 (tips[3]+4,26),(tips[3],31),(tips[3]-3,27),
                 (tips[2]+3,33),(tips[2]-1,35),(tips[2]-4,30),
                 (tips[1]+3,32),(tips[1]-1,33),(tips[1]-4,28),
                 (tips[0]+3,27),(tips[0]-1,28),(tips[0]-4,23),(-16,12),(-14,2)]
            shape(c,pts,col,INK,2.)
            shape(c,[(-9,-3),(7,-2),(10,5),(5,14),(-8,15),(-11,7)],light,None)
            for x,y in zip(tips,(23,28,29,25)):
                c.oval((x,y),2.6,3.1,NAIL,INK,.8)
            line(c,[(7,3),(2,10),(8,14)],SKIN_DEEP,1.35)


def arm_skin(c,name,a,b,near,view,upper,parent,sleeve=None):
    """Paint the full muscle contour in a local bone frame."""
    col,light=(SKIN,SKIN_LIGHT) if near or view=='front' else (FAR,FAR_LIGHT)
    L=ARM_LENGTHS[0 if upper else 1]
    with c.part(name,at=a,degrees=down_angle(a,b),scale_y=math.dist(a,b)/L,
                parent=parent,key=('arm_skin',upper,near,view)):
        if upper:
            left=[(-15,-8),(-22,4),(-23,16),(-20,30),(-17,43),(-13,L+5)]
            right=[(13,-8),(21,5),(20,18),(18,30),(15,44),(13,L+5)]
            hi=[(-14,1),(-18,10),(-17,23),(-14,32),(-7,37),(-2,29),(-3,13),(-9,1)]
            sh=[(16,7),(19,15),(17,30),(14,42),(12,L+1),(5,L+1),(8,33),(9,16)]
        else:
            left=[(-12,-6),(-17,6),(-20,18),(-17,31),(-13,44),(-11,L+5)]
            right=[(13,-6),(16,5),(18,18),(16,30),(13,46),(11,L+5)]
            hi=[(-10,1),(-14,8),(-15,19),(-12,33),(-7,46),(-3,41),(-5,22),(-2,9)]
            sh=[(13,3),(16,17),(13,32),(11,46),(10,L+2),(4,L+2),(6,36),(8,19)]
        shape(c,left+right[::-1],col,None)
        shape(c,hi,light,None)
        shape(c,sh,SKIN_SHADE if near or view=='front' else SKIN_DEEP,None)
        line(c,left[1:],INK,1.8)
        line(c,right[1:],INK,1.8)
        if upper:
            line(c,[(-13,31),(-7,36),(-4,42)],SKIN_SHADE,1.3)
            # Deltoid crease is on the skin surface, not a separate cap.
            line(c,[(11,6),(5,16),(5,22)],SKIN_SHADE,1.35)
        else:
            c.poly([(-12,1),(-17,7),(-17,15),(-12,17),(-7,10),(-8,4)],SKIN_DEEP,None)
            c.line([(-14,4),(-15,8),(-14,13)],FAR_LIGHT,1.3)
            c.line([(-14,8),(-11,9),(-10,12)],SKIN_SHADE,1.)
            line(c,[(-4,37),(-2,47),(-3,52)],SKIN_SHADE,1.15)
        if sleeve is not None:
            sleeve(c,upper,near,view,left,right,L)


def arm(c,name,shoulder,target,near,view,gesture,hand_angle=None,held=None,sleeve=None):
    """``held(wrist, forearm angle, name)`` paints the hand and what it holds.
    It returns False to keep the bare hand of the rig."""
    bend=-1. if view!='front' or not near else 1.
    elbow,wrist=two_bone_ik_points(shoulder,target,*ARM_LENGTHS,bend=bend,extension_margin=.12)
    arm_skin(c,name+'_upper',shoulder,elbow,near,view,True,'torso',sleeve)
    arm_skin(c,name+'_lower',elbow,wrist,near,view,False,name+'_upper',sleeve)
    if held is not None and held(wrist,down_angle(elbow,wrist),name):return
    hand(c,name+'_hand',wrist,down_angle(elbow,wrist) if hand_angle is None else hand_angle,near,view,gesture,name+'_lower')


class Dress:
    """What covers the rig, and what the hands hold. This one is the bridge
    troll. Another resident of the same body overrides these painters."""
    module = sys.modules[__name__]
    #: The far fist joins the near one in the slam.
    two_fists = True
    #: The near hand's goal from the hip in the rest pose of the side view.
    near_rest = (-19., 17.)
    #: The near hand's goal at the end of the run attack.
    sweep_to = (91., -39.)
    #: The height of the wrists above the floor when the slam lands.
    slam_height = 29.

    def torso(self,c,root,pitch,view): torso(c,root,pitch,view)
    def wrap(self,c,root,pitch,view,sway): wrap(c,root,pitch,view,sway)
    def leg(self,c,name,hip,target,near,view,angle): return leg(c,name,hip,target,near,view,angle)
    def head(self,c,at,angle,view,mouth,expression): head(c,at,angle,view,mouth,expression)
    #: Paint over one arm segment, in its own frame: (scene, upper, near, view, left, right, length).
    sleeve = None
    #: See ``arm``.
    def held(self,c,physical_near,wrist,forearm,name,pose): return False
    def after(self,c,row,i,t,opposite): pass


BRIDGE = Dress()


def scene(row,i,n,view='side',*,opposite=False,dress=BRIDGE):
    t=frame_phase(i,n,row in LOOPS);w=math.tau*t
    c=PartScene(dress.module,subpixel=True)
    f=view=='front';q=view=='quarter'
    moving=row in ('walk','run');speed=1. if row=='walk' else 1.55
    bob=1.1*math.sin(w);pitch=7.+1.3*math.sin(w);nod=0.;mouth=0.;crouch=0.;dead=0.
    wind=0.;strike=0.;slam=0.;block=0.;dx=0.;expression='neutral'
    if moving:
        bob=-1.6+1.6*speed*math.cos(2.*w-1.1);pitch=7.+3.*speed;nod=-3.
    elif row=='talk':
        mouth=2.+18.*max(0.,math.sin(2*w));nod=3.5*math.sin(w);expression='notice'
    elif row=='notice':
        k=math.sin(math.pi*t);nod=-12*k;mouth=6*k;expression='notice'
    elif row=='sit_idle':
        crouch=1.24;pitch=3.+1.6*math.sin(w)
    elif row=='crouch':
        crouch=.72;pitch=19.
    elif row=='raise_fist':
        wind=smooth_track(t,[(0,0),(1,1)]);pitch=7.-18.*wind;mouth=8.*wind;expression='angry'
    elif row=='attack_side':
        wind=smooth_track(t,[(0,0),(.18,1),(.24,1),(.34,0),(1,0)])
        strike=smooth_track(t,[(0,0),(.24,0),(.34,1),(.47,1),(.82,.12),(1,0)])
        pitch=7.-18.*wind+23.*strike;dx=13.*strike;mouth=11.*strike;expression='angry'
    elif row=='slam':
        wind=smooth_track(t,[(0,0),(.36,1),(.50,.85),(.65,0),(1,0)])
        slam=smooth_track(t,[(0,0),(.48,0),(.67,1),(.82,.7),(1,0)])
        pitch=7.-13.*wind+30.*slam;crouch=.56*slam;dx=7.*slam;mouth=13.*max(wind,slam);expression='angry'
    elif row=='block':
        block=1.;pitch=2.;crouch=.15
    elif row in ('jump','fall'):
        bob=-14.;pitch=-3. if row=='jump' else 14.;nod=-pitch*.3;mouth=3.
    elif row=='land':
        crouch=.7*math.sin(math.pi*t);pitch=7.+12.*crouch
    elif row=='hit':
        k=math.sin(math.pi*t);pitch=7.-25.*k;mouth=10.*k;dx=-8*k;expression='hurt'
    elif row in ('death','death_idle'):
        dead=smooth_track(t,[(0,0),(1,1)]) if row=='death' else 1.
        pitch=7.-88.*dead;nod=-9.*dead;mouth=6.*dead;expression='dead' if dead>.6 else 'hurt'
    if row=='idle' and i==n-2:expression='blink'
    root=(CX+dx,GROUND-83+bob+40*crouch+28*dead)
    def B(x,y):return add(root,rot((x,y),pitch))
    hips=[(-24,2),(24,2)] if f else [(13,3),(-13,2)] if q else [(3,2),(-5,1)]
    feet=[-37.,37.] if f else [27.,-23.] if q else [8.,-9.]
    shoulders=[(-48,-79),(48,-79)] if f else [(36,-77),(-34,-78)] if q else [(15,-77),(-21,-80)]

    knees={}

    def draw_leg(j):
        near=bool(j);name='near_leg' if near!=opposite else 'far_leg'
        depth=0. if near or f else -6.
        x=feet[j];lift=0.;pa=0.
        if moving:
            x,lift,pa=sample_step(t+(0 if near else .5),x,STRIDE[row],12.*speed,stance=STANCE,pitch_per_lift=.48)
        if row in ('jump','fall'):
            lift=30. if near else 24.;x+=(12. if near else -12.);pa=11. if near else -10.
        if row in ('attack_side','slam'):
            x+=(15. if near else -8.)*max(strike,slam)
        if row=='sit_idle':
            x+=(43. if near else 54.) if not f else (7. if near else -7.)
        if dead:x+=dead*(49. if near else 37.);pa=-12*dead
        knees[j]=dress.leg(c,name,B(*hips[j]),(CX+x,GROUND-14+depth-lift),near,view,pa)

    def draw_arm(j):
        near=bool(j);physical_near=near!=opposite;name='near_arm' if physical_near else 'far_arm'
        if f: hand_goal=(64. if near else -64.,19.)
        elif q: hand_goal=(-37.,18.) if near else (42.,10.)
        else: hand_goal=dress.near_rest if physical_near and near else (-19.,17.) if near else (43.,6.)
        hx,hy=hand_goal;gesture='relaxed';ha=None
        if moving:
            # Each arm swings against the leg on its side.
            swing=-math.cos(w+(0. if near else math.pi))*20.*speed
            hx+=swing;hy-=abs(swing)*.18
        if row=='talk' and physical_near:
            hx+=30.;hy-=26.+9.*math.sin(w);gesture='open';ha=-75.+9.*math.sin(w)
        if row=='sit_idle':
            hx+=22.;hy-=28.;gesture='relaxed';ha=-16.
        if row=='crouch':hy-=9.;hx+=12.
        slams=physical_near or dress.two_fists
        if wind and (physical_near or (row=='slam' and slams)):
            hx=(1.-wind)*hx+wind*(12. if physical_near else -17.)
            hy=(1.-wind)*hy+wind*(-150. if row=='slam' else -139.)
            gesture='fist'
        if strike and physical_near:
            hx=(1.-strike)*hx+strike*dress.sweep_to[0];hy=(1.-strike)*hy+strike*dress.sweep_to[1];gesture='fist'
        if slam and slams:
            hx=(1.-slam)*hx+slam*(37. if physical_near else 14.)
            hy=(1.-slam)*hy+slam*24.;gesture='fist'
        if block:
            hx=34. if near else 19.;hy=-71. if near else -55.;gesture='fist'
        if row=='notice' and physical_near:hy-=16.*math.sin(math.pi*t)
        if row in ('jump','fall'):hx+=10.;hy-=17.;gesture='open'
        if dead:hx+=(22. if near else -17.)*dead;hy-=14.*dead;gesture='relaxed'
        target=B(hx,hy)
        if row=='sit_idle':
            target=add(knees[j],(-5.,-23.))
            ha=-16.
        if slam and slams:
            floor=(CX+(57. if physical_near else 23.),GROUND-dress.slam_height)
            target=tuple(a+(b-a)*slam for a,b in zip(target,floor))
            ha=down_angle(B(*shoulders[j]),target)*(1.-slam)
        arm(c,name,B(*shoulders[j]),target,near,view,gesture,ha,
                          lambda at,angle,arm_name:dress.held(c,physical_near,at,angle,arm_name,
                              dict(row=row,view=view,near=near,wind=wind,strike=strike,slam=slam,dead=dead,t=t,opposite=opposite)),
                          dress.sleeve)

    draw_leg(0);draw_arm(0)
    dress.torso(c,root,pitch,view)
    draw_leg(1)
    dress.wrap(c,root,pitch,view,2.5*math.sin(w) if moving else 0.)
    # The head sits forward of the hump; its pitch is independent of the body.
    neck=B(0,-98) if f else B(17 if q else 24,-99)
    with c.part('neck',at=neck,degrees=pitch,parent='torso',key=('neck',view)):
        shape(c,[(-19,11),(-23,-7),(-16,-24),(4,-27),(19,-16),(23,4),(17,15)],SKIN,INK,2.)
        shape(c,[(1,-18),(12,-15),(16,-1),(12,11),(2,12),(-3,-2)],FACE,None)
    head_at=add(neck,rot((0,-15) if f else (9,-13),pitch))
    draw_arm(1)
    dress.head(c,head_at,pitch+nod,view,mouth,expression)
    if row == 'slam' and i in SLAM_CONTACT:
        at = (CX+40., GROUND-4.)
        with c.part('slam_dust', at=at, key=('slam_dust', i)):
            drift = (i-SLAM_CONTACT[0]+1)*9.
            for s in (-1, 1):
                c.line([(s*14.,4.),(s*(21.+drift),-2.),(s*(33.+drift),-1.)], '#c8b293', 2.6)
    dress.after(c,row,i,t,opposite)
    return c


def pose(row,i,n,view='side',*,opposite=False,dress=BRIDGE):
    return scene(row,i,n,view,opposite=opposite,dress=dress).finish(ground_lock=row in ('death','death_idle'))


def render_frame(row,i,n,dress=BRIDGE):
    module=dress.module
    if row=='turnaround':
        view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        im=pose('idle',0,12,view,opposite=i<2,dress=dress)
        return reflect(module,im) if i<2 else im
    base=MIRROR_OF.get(row,row)
    im=pose(base,i,n,opposite=row in MIRROR_OF,dress=dress)
    return reflect(module,im) if row in MIRROR_OF else im


def fist_hitbox(row, contact, hands):
    count = next(n for name,n,_ in BASE_ROWS if name == row)
    frames = [{'poly': []} for _ in range(count)]
    for i in contact:
        c = scene(row, i, count)
        points = [add((op.at[0]/c.s, op.at[1]/c.s), rot(p, op.degrees))
                  for op in c.ops if op.name in hands for p in FIST_OUTLINE]
        frames[i]['poly'] = convex_hull(points)
    return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
                    out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                    actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                    animation_key_map={a:a for a,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
                    attack_hitboxes={'attack_side': fist_hitbox('attack_side', SWEEP_CONTACT, ('near_arm_hand',)),
                                     'slam': fist_hitbox('slam', SLAM_CONTACT, ('near_arm_hand','far_arm_hand'))},
                    pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                               tween_rows=TWEENS,require_parts=True,gait_cycle_px=GAIT_CYCLES)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
