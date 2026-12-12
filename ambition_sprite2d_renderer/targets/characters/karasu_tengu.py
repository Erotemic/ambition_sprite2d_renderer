"""Karasu-tengu, a crow-headed mountain ascetic and swordsman.

The wing has two articulated sections. Flight, sword motion and gait change
part transforms, not a set of whole-character rasters. The two side views
keep the sword in the anatomical right hand; the runtime selects the authored
mirror row rather than moving the sword to the other hand. The turnaround
also has independently drawn quarter and front landmarks.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable
from pathlib import Path

from ...authoring.rig import add, sub, rotate_point as rot, frame_phase as phase, smooth_track as track
from ._imp_parts import ImpScene, bone
from ._woodland_parts import local, finish
from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_hierarchy import PartPlacement
from ...core.measure import body_metrics_for_box
from ... import handgen as HG

TARGET_NAME = 'karasu_tengu'
FRAME_SIZE = (360, 316)
ORIGIN = (180., 177.)
GROUND = 265.
BODY_BOX = (146, 64, 211, 266)
BASE_ROWS = [('idle', 8, 120), ('walk', 12, 90), ('run', 12, 60),
             ('fly', 12, 70), ('jump', 8, 65), ('fall', 8, 85),
             ('turnaround', 5, 80), ('notice', 6, 80),
             ('attack_side', 18, 55), ('hit', 7, 65),
             ('death', 12, 80), ('death_idle', 1, 200)]
KARASU_ROWS = BASE_ROWS + [('brain_windup', 8, 55), ('dive_cut', 18, 45)]
ROWS = KARASU_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in KARASU_ROWS]
LOOPS = {'idle', 'walk', 'run', 'fly', 'fall', 'death_idle', 'brain_windup'}
TWEENS = [r+s for s in ('','~mirrored') for r in ('idle','walk','run','fly','fall')]
WALK, RUN = Gait(32,.68,11), Gait(44,.54,20)
TRAITS = ['pvn', 'yokai', 'tengu', 'avian', 'winged', 'npc', 'swordsman']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Karasu-tengu'},
    'body': {'body_plan': 'Biped', 'body_kind': 'Standard', 'mass_class': 'Medium',
             'locomotion_hint': 'Walk', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'jump': True, 'fly': True},
                     'interactions': {'talk': True}},
    # A reusable character asset. Placement determines allegiance; flight
    # artwork does not itself add an autonomous flight controller.
    'brain': {'default_preset': 'patrol_peaceful'},
    'actions': {'default_preset': 'striker_swipe'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'animation_bindings': {
        k: {'animation': a, 'events': []} for k,a in (
            ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
            ('locomotion.fly','fly'),('locomotion.jump','jump'),('locomotion.fall','fall'),
            ('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side'),
            ('combat.hurt','hit'),('combat.death','death'))},
    'tags': TRAITS,
    'authoring_description': ('A crow-headed tengu with black feathered wings, a small tokin, '
        'cream mountain-ascetic vestment, russet kimono, pleated indigo hakama and a sword.'),
    'gameplay_description': ('A mountain wanderer with articulated wing flight and a broad '
        'sword cut. Can be placed as a friendly swordsman or opponent; no intrinsic faction.'),
}

INK='#20232b'; FEATHER='#343c49'; FEATHER_D='#252b36'; FEATHER_L='#5a687b'
BEAK='#3f4653'; BEAK_L='#71808e'; EYE='#efbd65'; CREAM='#e7d9b8'; CLOTH_SHADE='#b3a184'
RUST='#925348'; RUST_L='#bc7863'; RUST_D='#643a3b'; NAVY='#41485e'; NAVY_D='#2e3447'
NAVY_L='#65728a'; CORD='#ad9161'; FOOT='#80706a'; FOOT_L='#b1a08e'; GOLD='#c6a36b'

# A small, dark scaled hand, drawn by the shared anatomical hand generator.
HAND_STYLE = HG.HandStyle(flesh=(98,103,113,255), shade=(62,67,77,255),
    highlight=(139,149,162,255), seam=(50,55,64,255), ink=(28,31,38,255),
    nail=None, claw=(56,59,67,255), claw_length=3.5,
    claw_tip=(164,169,174,255), ink_width=.8, palm_lines=False)


def wing(c, label, root, sign, a, fold):
    """Upper coverts and outer primary fan share a physical wrist pivot."""
    def W(x,y): return (sign*x,y)
    wrist=add(root,rot(W(53,4),a))
    outer=a+sign*fold
    with c.part(label+'_primaries',wrist,key=sign,degrees=outer):
        shape,poly,line,oval=local(c,wrist)
        def P(pts): return [W(x,y) for x,y in pts]
        # Layer the long, individually shaped primaries from the trailing
        # edge to the leading edge. Rounded tips and tapering vanes.
        for j in reversed(range(7)):
            sx=5-j*.8; sy=1+j*2.8
            tx=76-j*6.0; ty=3+j*8.7
            poly(P([(sx,sy-7),(tx-14,ty-7),(tx-3,ty-4),(tx,ty+1),
                    (tx-7,ty+6),(tx-20,ty+5),(sx-5,sy+6)]),
                 FEATHER_D if j%2 else FEATHER,INK,1.35)
            line(P([(sx+9,sy),(tx-17,ty),(tx-6,ty+1)]),FEATHER_L,1.0)
        poly(P([(-9,-10),(7,-13),(28,-8),(35,2),(27,15),(10,21),(-9,13)]),FEATHER,INK,1.6)
        for j in range(4):
            line(P([(1+j*5,-7),(10+j*5,1),(15+j*5,10)]),FEATHER_L,1.1)
    with c.part(label+'_coverts',root,key=sign,degrees=a):
        shape,poly,line,oval=local(c,root)
        def P(pts): return [W(x,y) for x,y in pts]
        # Bulging shoulder and a curved leading edge; secondaries end in
        # a scalloped trailing contour rather than a solid triangle.
        poly(P([(-8,-10),(1,-17),(17,-23),(34,-20),(53,-9),(60,4),
                (52,17),(45,28),(37,34),(31,28),(24,39),(16,33),
                (11,39),(4,26),(-6,18),(-10,3)]),FEATHER,INK,2.)
        for j in reversed(range(5)):
            x=9+j*9; y=18+j*1.2
            poly(P([(x-7,y-11),(x+2,y-13),(x+7,y-1),(x+1,y+14),
                    (x-4,y+18),(x-9,y+11)]),FEATHER_D,INK,.95)
            line(P([(x-3,y-7),(x+1,y+3),(x-2,y+12)]),FEATHER_L,.9)
        poly(P([(-4,-12),(12,-21),(30,-17),(46,-11),(53,-4),
                (42,4),(24,1),(15,8),(3,5),(-3,0)]),'#424c5c',None)
        for j in range(4):
            x=5+j*11
            line(P([(x,-10),(x+6,-5),(x+7,1)]),FEATHER_L,1.3)


def head(c, p, view, angle, hurt):
    with c.part('head',p,key=(view,hurt),degrees=angle):
        shape,poly,line,oval=local(c,p)
        # Neck ruff and skull are bird anatomy, not a human in a mask.
        if view=='side':
            shape((-23,10),((-31,-4),(-26,-25),(-12,-30)),
                  ((6,-36),(23,-23),(24,-10)),((31,7),(15,17),(6,21)),
                  ((-4,27),(-21,24),(-23,10)),fill=FEATHER,w=2.2)
            poly([(-24,6),(-32,15),(-20,14),(-23,25),(-9,18),(-9,29),(3,21),(13,24),(20,10)],FEATHER_D,INK,1.5)
            shape((15,-12),((25,-20),(40,-14),(49,-5)),((51,-2),(50,3),(47,7)),
                  ((47,1),(39,4),(33,5)),((28,13),(20,12),(16,7)),
                  ((12,3),(12,-6),(15,-12)),fill=BEAK,w=1.9)
            poly([(17,2),(32,3),(43,1),(33,8),(24,11),(16,7)],FEATHER_D,None)
            poly([(18,-11),(28,-14),(40,-9),(45,-5),(30,-7),(20,-3)],BEAK_L,None)
            line([(17,2),(30,2),(40,0),(47,1)],INK,1.35)
            oval(28,-8,2.5,1.2,INK,None,angle=-12)
            eyes=[(10,-10,6.3)]
        elif view=='quarter':
            shape((-25,5),((-33,-13),(-18,-33),(3,-31)),
                  ((23,-30),(31,-15),(28,4)),((22,23),(1,27),(-12,21)),
                  ((-24,21),(-30,11),(-25,5)),fill=FEATHER,w=2.2)
            poly([(-23,8),(-28,19),(-15,16),(-16,27),(-4,20),(2,29),(12,22),(22,20),(27,7)],FEATHER_D,INK,1.5)
            shape((7,-10),((18,-18),(31,-11),(37,-4)),((31,4),(25,10),(19,13)),
                  ((12,12),(6,4),(7,-10)),fill=BEAK,w=1.8)
            poly([(10,-9),(21,-12),(33,-5),(22,-3),(12,-1)],BEAK_L,None)
            line([(9,2),(20,6),(35,-4)],INK,1.3)
            oval(21,-7,2,1,INK,None)
            eyes=[(-6,-10,6.2),(22,-12,3.6)]
        else:
            shape((-26,4),((-33,-19),(-16,-34),(0,-32)),
                  ((16,-34),(33,-19),(26,4)),((26,17),(13,27),(0,25)),
                  ((-14,28),(-26,17),(-26,4)),fill=FEATHER,w=2.2)
            poly([(-25,7),(-29,17),(-17,15),(-19,27),(-6,20),(0,29),(6,20),(19,27),(17,15),(29,17),(25,7)],FEATHER_D,INK,1.4)
            shape((0,-17),((-9,-16),(-13,-6),(-11,2)),((-8,9),(-5,16),(0,18)),
                  ((5,16),(8,9),(11,2)),((13,-6),(9,-16),(0,-17)),fill=BEAK,w=1.8)
            poly([(0,-15),(-6,-7),(-4,3),(0,9),(4,3),(5,-7)],BEAK_L,None)
            line([(-10,3),(0,9),(10,3)],INK,1.1)
            eyes=[(-15,-9,6.2),(15,-9,6.2)]
        for x,y,r in eyes:
            if hurt: line([(x-r,y),(x,y+2),(x+r,y)],INK,2.)
            else:
                oval(x,y,r,4.9,'#191e26',INK,1.1)
                oval(x+.9,y,r*.65,3.8,EYE,None)
                oval(x+1.8,y,1.65,2.9,'#2a2525',None)
                oval(x+.5,y-1.8,.8,.8,'#fff1ce',None)
            line([(x-r-2,y-6),(x,y-7),(x+r+1,y-3)],FEATHER_D,3.5)
        # Curved feather highlights break up the black without painting
        # unrelated markings on the face.
        line([(-20,-18),(-14,-24),(-5,-25)],FEATHER_L,1.7)
        line([(-22,-2),(-18,7),(-11,13)],FEATHER_L,1.3)
        if view=='front': line([(20,-18),(14,-24),(5,-25)],FEATHER_L,1.7)
        # Tokin: the small black ascetic cap, not a large helmet.
        x=-3 if view!='front' else 0
        poly([(x-10,-29),(x-8,-41),(x-3,-45),(x+6,-43),(x+10,-30),(x+4,-27),(x-5,-27)],'#26252e',INK,1.5)
        line([(x-7,-39),(x-2,-42),(x+4,-40)],'#626171',1.4)
        line([(x-8,-31),(x+8,-31)],CORD,1.5)


def torso(c, p, view):
    with c.part('torso',p,key=view):
        shape,poly,line,oval=local(c,p)
        w=24 if view=='side' else (29 if view=='quarter' else 33)
        # Continuous kimono body, wrapped collar and obi.
        shape((-w,-53),((-w-5,-40),(-w+1,-18),(-w+5,-6)),
              ((-w+5,1),(-12,8),(0,9)),((13,8),(w-5,6),(w-3,-8)),
              ((w+4,-24),(w+5,-43),(w,-53)),((12,-68),(-12,-68),(-w,-53)),fill=RUST,w=2.0)
        poly([(-w+1,-53),(-13,-62),(14,-27),(7,-12),(-5,-30)],CREAM,INK,1.2)
        poly([(w-2,-53),(13,-62),(-7,-36),(-15,-29),(-4,-21),(15,-39)],CREAM,INK,1.2)
        line([(-w+5,-40),(-w+9,-20),(-w+12,-10)],RUST_D,1.8)
        line([(w-4,-39),(w-10,-22),(w-10,-13)],RUST_L,1.8)
        # Yamabushi-style pom-pom cord, clipped to the garment.
        for x in (-w*.56,w*.45):
            line([(x,-51),(x*.78,-28),(x*.65,-8)],CORD,1.5)
            for y in (-46,-31,-16):
                xx=x*(.90+(y+46)*-.007)
                oval(xx,y,3.5,3.4,CREAM,CLOTH_SHADE,.8)
                line([(xx-1,y-2),(xx+1,y+1)],'#f8eed4',.8)
        poly([(-w+4,-7),(w-4,-7),(w-3,5),(-w+3,5)],NAVY_D,INK,1.4)
        line([(-w+5,-4),(w-5,-4)],CORD,2.7)
        line([(-w+5,0),(w-5,0)],CORD,2.0)
        oval(4 if view!='front' else 0,-2,5,3.2,CORD,INK,1.1)
        # Hakama waistband and split pleats, the legs continue below.
        poly([(-w+5,5),(w-5,5),(w-2,30),(4,34),(0,19),(-4,34),(-w-2,30)],NAVY,INK,1.8)
        for x in (-w+12,-8,8,w-12):
            line([(x,7),(x*1.14,27)],NAVY_L,1.15)


def leg(c,label,hip,goal,view,far,bend,design):
    knee,ankle=two_bone_ik_points(hip,goal,31.5,31.5,bend=bend,extension_margin=.3)
    bone(c,label+'_shin',knee,ankle,8.5,5.4,NAVY,NAVY_L,INK,bulk=1.0)
    bone(c,label+'_thigh',hip,knee,15.,10.5,NAVY_D if far else NAVY,NAVY_L,INK,bulk=1.22)
    # Shin bindings and an actual taloned bird foot, not a human shoe.
    with c.part(label+'_wrap',ankle,key='wrap',degrees=math.degrees(math.atan2(ankle[1]-knee[1],ankle[0]-knee[0]))-90):
        shape,poly,line,oval=local(c,ankle)
        poly([(-6,-14),(6,-14),(5,0),(-5,0)],CREAM,INK,1.1)
        for y in (-11,-7,-3):line([(-5,y),(5,y+1)],CLOTH_SHADE,1.5)
    design.foot(c,label,ankle,view)


def bird_foot(c,label,ankle,view):
    with c.part(label+'_foot',ankle,key=view):
        shape,poly,line,oval=local(c,ankle)
        if view=='front':
            for x in (-8,0,8):
                poly([(-3,-3),(3,-3),(x+3,6),(x+2,10),(x-2,10),(x-3,6)],FOOT,INK,1.1)
                poly([(x-2,8),(x+2,8),(x,12)],'#ddd1b8',INK,.8)
        else:
            shape((-5,-4),((-1,-5),(5,-4),(7,1)),((13,2),(18,4),(18,7)),
                  ((12,10),(3,10),(-5,7)),((-10,4),(-9,-1),(-5,-4)),fill=FOOT,w=1.3)
            for y,x in ((3,16),(6,17),(8,12)):
                line([(3,y-1),(x-4,y),(x,y)],FOOT_L,1.6)
                poly([(x-3,y-1),(x+2,y),(x-1,y+2)],'#ddd1b8',INK,.75)
            line([(-4,3),(-9,6),(-11,5)],FOOT_L,2.3)


def sword(c: ImpScene, placement: PartPlacement) -> None:
    with c.part(placement.name, placement.at, key='sword'):
        shape,poly,line,oval=local(c,placement.at)
        poly([(-16,-3),(10,-3),(10,3),(-16,3)],'#463a3c',INK,1.15)
        for x in range(-13,9,5):poly([(x,-3),(x+2,0),(x,3),(x-2,0)],CREAM,None)
        poly([(-19,-4),(-15,-4),(-15,4),(-19,4)],GOLD,INK,1.)
        oval(11,0,2.8,9,GOLD,INK,1.4)
        # Subtly curved single edge, broad enough to read at game scale.
        shape((13,-4),((36,-5),(66,-8),(90,-12)),((101,-14),(105,-17),(108,-20)),
              ((105,-10),(100,-5),(91,-2)),((58,5),(30,5),(13,5)),
              ((12,2),(12,-1),(13,-4)),fill='#b7c3cc',w=1.5)
        line([(15,2),(42,2),(70,-2),(94,-8),(104,-15)],'#eef0e8',1.6)
        line([(15,-2),(42,-3),(73,-7),(94,-12)],'#7d8998',1.1)


def arm(c,label,shoulder,goal,near,physical,weapon,view,angle,grip,reflected,design,stroke):
    # In profile the far elbow must tuck behind the chest, not project
    # forward as a second, disconnected shoulder. The relaxed near arm
    # bends toward the body; the weapon arm reaches naturally forward.
    if view=='side':
        bend=-1 if weapon or not near else 1
    else:
        bend=-1 if near else 1
    elbow,wrist=two_bone_ik_points(shoulder,goal,30,29,bend=bend,extension_margin=.4)
    colour=design.sleeve if near else design.sleeve_dark
    # A continuous sleeve with a narrower forearm and overlapped elbow.
    bone(c,label+'_forearm',elbow,wrist,8.4,5.8,colour,design.sleeve_light,INK,bulk=1.08)
    bone(c,label+'_sleeve',shoulder,elbow,12.0,8.8,colour,design.sleeve_light,INK,bulk=1.14)
    hand_angle=angle+90 if weapon else math.degrees(math.atan2(wrist[1]-elbow[1],wrist[0]-elbow[0]))
    with c.part(label+'_cuff',wrist,key='cuff',degrees=hand_angle-90):
        shape,poly,line,oval=local(c,wrist)
        poly([(-6,-6),(6,-6),(6,2),(-6,2)],CREAM,INK,1.1)
        line([(-5,-3),(5,-3)],CLOTH_SHADE,1.1)
    # Shared anatomical hands, with a real right/left spec. Paint behind
    # the fingers when held, and anchor the blade to the local palm.
    roll=165. if near else 30.
    if view=='front': roll=100. if physical=='right' else 260.
    spec=HG.SPECS['broad']
    if (physical=='left') != reflected:spec=spec.mirrored()
    pose=HG.HandPose((.86,.88,.90,.94),.82) if grip else HG.HandPose((.28,.35,.42,.46),.32,spread=.15)
    cam=HG.Camera((0.,0.),0,roll,scale=.26)
    hand = c.bind(label+'_hand', wrist, degrees=hand_angle, parent=label+'_forearm')
    geometry = None
    if weapon:
        geometry = HG.HandGeometry(spec, pose)
        offset = cam.project(geometry.grip())
        name = label+('_fan' if design.master else '_sword')
        design.weapon(c, c.attach(name, hand.name, offset=offset, degrees=-90.))
        if stroke:
            at = c.attach('cut_detail',name,offset=(0,0))
            with c.part(at.name,at.at,key=('cut_detail',stroke)):
                _,_,line,_=local(c,at.at)
                if design.master:
                    reach=stroke*5
                    line([(47,-17),(61,-20),(75+reach,-15),(83+reach,-7)],'#bce0d4',2.)
                    line([(51,9),(68,13),(82+reach,6)],'#dceee1',1.5)
                else:
                    line([(63,-4),(88,-9),(106,-17)],'#e2f3ee',1.7)
    with c.part(hand.name, hand.at, key=(physical,roll,grip,reflected)):
        if not c.cached:
            if geometry is None:
                geometry = HG.HandGeometry(spec, pose)
            drawing = HG.paint_hand(geometry, HG.Camera(c.center,0,roll,scale=.26),
                                    c.local_size, design.hand_style, c.s, wrist='none')
            c.local.image.alpha_composite(drawing.image)


@dataclass(frozen=True)
class TenguDesign:
    target: str
    head: Callable
    torso: Callable
    foot: Callable
    weapon: Callable[[ImpScene, PartPlacement], None]
    hand_style: HG.HandStyle
    sleeve: str
    sleeve_dark: str
    sleeve_light: str
    # A master has a slightly taller head, a lower resting fan and geta.
    master: bool = False


KARASU = TenguDesign(TARGET_NAME,head,torso,bird_foot,sword,HAND_STYLE,
                     RUST,RUST_D,RUST_L)


def paint(view, anim, t, opposite=False, *, design=KARASU):
    cyc=math.tau*t
    gait=WALK if anim=='walk' else RUN if anim=='run' else None
    telling = anim == 'brain_windup'
    diving = anim == 'dive_cut'
    flying = anim in ('fly','jump','fall') or telling or diving
    cut = track(t, [(0,0),(.22,0),(.38,1),(.54,.88),(.83,.2),(1,0)]) if diving else 0.
    brake = track(t, [(0,0),(.35,0),(.64,1),(.85,.75),(1,0)]) if diving else 0.
    load=0.
    strike=0.
    stroke=0
    fan_cast = anim == 'fan_cast'
    if fan_cast:
        load = track(t, [(0,0),(.28,1),(.46,1),(.56,0),(1,0)])
        strike = track(t, [(0,0),(.45,0),(.53,1),(.65,1),(.92,0),(1,0)])
    if anim=='attack_side':
        load=track(t,[(0,0),(.25,1),(.33,1),(.44,0),(1,0)])
        strike=track(t,[(0,0),(.33,0),(.47,1),(.61,.85),(1,0)])
        if .40<=t<=.56:
            stroke=1 if t<.47 else 2
    hurt=math.sin(math.pi*t) if anim=='hit' else 0.
    notice=math.sin(math.pi*t*.8) if anim=='notice' else 0.
    dead=1. if anim=='death_idle' else track(t,[(0,0),(.35,.3),(.9,1),(1,1)]) if anim=='death' else 0.
    pitch=(8 if anim=='run' else 0)+8*load+12*strike-18*hurt+78*dead
    if flying:pitch=8 if anim=='fly' else -8 if anim=='jump' else 10
    if telling: pitch = -8
    if diving: pitch = 10 + 22*cut - 19*brake
    if view!='side':pitch=0.
    bob=(1.4*math.cos(2*cyc) if gait else .9*math.sin(cyc))
    if flying:bob=-11+3*math.sin(cyc) if anim=='fly' else -5
    bob+=8*load+3*strike+20*dead
    c=ImpScene(design.target,FRAME_SIZE,(ORIGIN[0],ORIGIN[1]+bob),pitch)
    # Side and quarter use independently authored attachments and different
    # wing silhouettes. The wing's right/left labels are anatomical.
    near_id='left' if opposite else 'right'; far_id='right' if opposite else 'left'
    if view=='side':
        wr=[(far_id,(11,-55),-1, -23.,-38.),(near_id,(-14,-50),-1,-42.,-35.)]
        hips=[(9,17),(-10,18)]; shoulders=[(14,-50),(-16,-49)]
        feet=[(14,73),(-7,77)]
    elif view=='quarter':
        wr=[(far_id,(19,-53),1,39.,48.),(near_id,(-20,-52),-1,-36.,-42.)]
        hips=[(12,17),(-15,18)]; shoulders=[(22,-50),(-24,-50)]
        feet=[(18,73),(-15,77)]
    else:
        wr=[('left',(22,-53),1,34.,45.),('right',(-22,-53),-1,-34.,-45.)]
        hips=[(17,16),(-17,16)]; shoulders=[(30,-50),(-30,-50)]
        feet=[(20,77),(-20,77)]
    for j,(identity,root,sign,base,fold) in enumerate(wr):
        if telling:
            a = base - sign*(67 + 6*math.sin(cyc+j*.65))
            f = 18 + 8*math.cos(cyc+j*.65)
        elif diving:
            a = base - sign*(63-45*cut+51*brake)
            f = 32+17*cut-23*brake
        elif flying:
            # Opposite phase offsets suggest a far wing in profile, while
            # the two wing tips stay joined to their own wrist.
            a=-sign*(12+37*math.sin(cyc+j*.65)+(9 if j==0 else -7))
            f=8+12*(1+math.cos(cyc+j*.65))
        else:
            a=base+sign*(3*math.sin(cyc)+18*notice+23*load-15*dead)
            f=abs(fold)+8*load+10*dead
        wing(c,identity+'_wing',root,sign,a,f)
    # Tail feathers stay below the wing roots and behind the robe.
    with c.part('tail',(-8,14),key=view,degrees=5*math.sin(cyc)-8*strike):
        shape,poly,line,oval=local(c,(-8,14))
        for j in range(5):
            x=(j-2)*5
            end=(-22+x,46-abs(j-2)*4) if view!='front' else (x*1.8,45-abs(j-2)*3)
            poly([(x-4,-4),(x+4,-4),(end[0]+4,end[1]-4),end,(end[0]-4,end[1]-3)],FEATHER_D,INK,1.2)
            line([(x,1),(end[0],end[1]-5)],FEATHER_L,.9)
    def draw_leg(j):
        identity=far_id if j==0 else near_id
        x,y=feet[j]
        if gait:
            dx,lift=gait.foot_offset(t,j*.5);x+=dx;y-=lift
        if flying:
            x-=19+7*j; y-=22+5*math.sin(cyc+j)
        if dead:x+=20*dead;y-=14*dead
        # Compensate the whole body pitch and bob for a grounded foot goal.
        if not flying and not dead:
            x,y=rot((x,y-bob),-pitch)
        if design.master: y-=3
        leg(c,identity+'_leg',hips[j],(x,y),view,j==0,1 if view=='front' and j==0 else -1,design)
    def draw_arm(j):
        identity=far_id if j==0 else near_id
        if view=='front': identity=('left','right')[j]
        weapon=identity=='right'
        if view=='side':
            gx,gy=(25,-13) if weapon else (-8,-6) if j else (7,-5)
            if gait and not weapon: gx+=8*math.sin(cyc+j*math.pi)
            if flying: gx+=(-12 if j else 8);gy-=14
            if weapon:
                if design.master: gx,gy=31,-15
                if telling:
                    gx, gy = 13, -50
                elif diving:
                    gx, gy = 15+30*cut, -45+43*cut-3*brake
                elif fan_cast:
                    gx, gy = 30 + 24*load + 27*strike, -16 - 27*load + 7*strike
                elif anim=='attack_side':
                    gx=25-44*load+20*strike
                    gy=-13-43*load+17*strike
                else: gx+=5*math.sin(cyc) if flying else 0
        else:
            gx,gy=(shoulders[j][0]*.52,-5)
            if weapon: gx=17 if view=='quarter' else -31;gy=-14
        if fan_cast and not weapon:
            gx += 25*load + 10*strike
            gy -= 23*load + 12*strike
        gx-=10*hurt;gy+=12*dead
        a=-45.
        if anim=='attack_side':a=track(t,[(0,-45),(.30,-140),(.40,-28),(.50,27),(.60,46),(1,-45)])
        elif telling: a = -115
        elif diving:
            a = track(t, [(0,-115),(.22,-110),(.34,12),(.45,27),(.57,44),(.8,27),(1,-36)])
        elif flying:a=-32+12*math.sin(cyc)
        if design.master and anim not in ('attack_side','fan_cast'): a=-28
        if fan_cast:
            a = track(t, [(0,-28),(.28,-72),(.45,-72),(.53,3),(.66,8),(1,-28)])
        if view=='front':a=-112 if design.master else -124
        if dead:a+=65*dead
        arm(c,identity+'_arm',shoulders[j],(gx,gy),j==1,identity,weapon,view,a,weapon,opposite,design,stroke)
    draw_leg(0);draw_arm(0);draw_leg(1)
    design.torso(c,(0,0),view)
    draw_arm(1)
    design.head(c,(2,-76 if design.master else -72),view,-5*notice-7*load-12*hurt,hurt>.5)
    return finish(c,GROUND,dead)


TRACK_PARENTS={'head':'torso','tail':'torso'}
for side in ('left','right'):
    for limb,parts in (('wing',('coverts','primaries')),('leg',('thigh','shin','wrap','foot')),
                       ('arm',('sleeve','forearm','cuff'))):
        prefix=side+'_'+limb+'_'
        for j,part in enumerate(parts):
            parent=parts[j-1] if j else None
            if part=='foot':parent='shin'
            TRACK_PARENTS[prefix+part]=prefix+parent if parent else 'torso'


def render_frame(row,i,n,*,design=KARASU):
    opposite=row.endswith('~mirrored'); anim=row.removesuffix('~mirrored')
    if anim=='turnaround':
        j=4-i if opposite else i
        if j==2:return paint('front','idle',0.,design=design)
        view='quarter' if j in (1,3) else 'side'
        other=j<2
        im=paint(view,'idle',0.,other,design=design)
        return rigdoc.mirrored_canvas(im) if other else im
    im=paint('side',anim,phase(i,n,anim in LOOPS),opposite,design=design)
    return rigdoc.mirrored_canvas(im) if opposite else im


def publish_tengu(out_dir,design,actor_metadata,body_box,base_rows=BASE_ROWS):
    def frame(row,i,n):
        return render_frame(row,i,n,design=design)
    mirror_of = {row+'~mirrored': row for row,_,_ in base_rows}
    rows = base_rows + [(row+'~mirrored',n,ms) for row,n,ms in base_rows]
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    out=build_sheet(target=design.target,rows=rows,render_fn=frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=actor_metadata,
        body_metrics_fn=lambda w,h:body_metrics_for_box(body_box,w,h),
        animation_key_map={r:r for r,_,_ in base_rows},mirror_of=mirror_of,
        pose_bodies='authored',parts=True,frame_transform_out=transform,
        track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(design.target,rows,frame,out,transform,out_dir,
                              track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


def render(out_dir,**opts):
    del opts
    return publish_tengu(out_dir,KARASU,ACTOR_METADATA,BODY_BOX,KARASU_ROWS)
