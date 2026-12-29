"""Retro cerebral aliens: one shared anatomy, civilian and psychic roles.

The enormous brain is visible through a translucent cranial membrane. The
little body braces the head on a reinforced collar. Independent limb chains,
head, facial expression and psychic effect tracks publish as runtime parts.
This is authored art, not an implementation of psychic abilities.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring.part_scene import CARTOON, PartScene, reflect
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, frame_phase, rotate_point, smooth_track, two_bone_ik_spatial, yaw_camera
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

INK = '#26313b'
SKIN = '#739c91'
SKIN_L = '#bad1a9'
SKIN_D = '#456d70'
GOLD = '#c2a273'
GOLD_L = '#ead7a5'
GLASS = '#a6cece'
GLASS_D = '#517c83'
BRAIN = '#c97e83'
BRAIN_D = '#8d4c65'
BRAIN_L = '#f0b6a3'
FRAME_SIZE = (232, 216)
CX, GROUND = 116., 195.
LEG = (20., 23.)
ARM = (16., 20.)
ROWS = [('idle', 8, 150), ('walk', 12, 95), ('run', 12, 66),
        ('talk', 8, 125), ('turnaround', 5, 100), ('notice', 5, 100),
        ('crouch', 4, 100), ('jump', 5, 90), ('fall', 4, 100),
        ('land', 5, 75), ('windup', 5, 100), ('attack_side', 8, 80),
        ('hit', 5, 90), ('death', 8, 130), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'fall', 'death_idle'}


@dataclass(frozen=True)
class BrainSpec:
    name: str
    display: str
    suit: str
    light: str
    dark: str
    trim: str
    psychic: bool = False


CIVILIAN = BrainSpec('brain_alien', 'Brain Alien', '#997344', '#d5b178', '#594e43', '#dbbf8a')
PSYCHIC = replace(CIVILIAN, name='brain_alien_psychic', display='Brain Alien Psychic',
                  suit='#574b7e', light='#9482b0', dark='#37344f', trim='#b5c9d4', psychic=True)


def shape(c, pts, color, edge=INK, width=1.4):
    c.spline_polygon(pts, color, edge, width, steps=8)


def line(c, pts, color, width=1.1):
    c.spline_line(pts, color, width, steps=8)


# The folds describe the visible cortex in profile, not a texture scattered
# over a sphere. Each path is a sulcus between raised gyri. The frontal
# drawing uses a separate set for the two hemispheres.
PROFILE_FOLDS = (
    ((-42,-55),(-34,-62),(-23,-63),(-18,-69),(-22,-77),(-15,-81)),
    ((-35,-43),(-28,-47),(-25,-55),(-15,-55),(-10,-62),(-9,-72),(-1,-77)),
    ((-26,-32),(-19,-40),(-9,-41),(-7,-48),(-13,-52)),
    ((-6,-30),(-2,-36),(8,-39),(10,-46),(5,-52),(2,-59),(10,-65),(20,-64),(24,-71)),
    ((5,-80),(11,-75),(10,-69)),
    ((16,-32),(20,-38),(29,-39),(32,-46),(26,-51),(17,-50),(14,-56)),
    ((37,-58),(29,-57),(23,-60)),
    ((-42,-47),(-37,-51),(-39,-57)),
    ((-29,-71),(-33,-66),(-29,-62)),
    ((-20,-47),(-14,-45),(-11,-42)),
    ((1,-54),(-2,-49),(-1,-45)),
    ((30,-32),(34,-37),(38,-39)),
    ((-39,-59),(-36,-55),(-32,-55)),
    ((-17,-76),(-12,-73),(-13,-68)),
    ((-23,-36),(-17,-34),(-13,-36)),
    ((12,-58),(17,-55),(22,-57)),
    ((31,-70),(28,-65),(30,-62)),
    ((5,-31),(7,-34),(12,-35)),
    ((-5,-83),(-2,-79),(-4,-75)),
)
FRONT_HALF = (
    ((-38,-52),(-30,-57),(-24,-55),(-18,-61),(-21,-69),(-15,-77)),
    ((-30,-37),(-26,-44),(-15,-47),(-13,-54),(-6,-57)),
    ((-8,-80),(-11,-72),(-6,-65),(-8,-60)),
    ((-35,-62),(-29,-67),(-30,-72)),
    ((-20,-33),(-16,-39),(-8,-39),(-5,-46)),
    ((-31,-48),(-25,-50),(-20,-47)),
    ((-21,-57),(-16,-54),(-15,-50)),
    ((-23,-76),(-24,-72),(-19,-69)),
    ((-39,-56),(-35,-52),(-36,-48)),
    ((-4,-51),(-6,-46),(-4,-42)),
)


class BrainArt:
    FRAME_SIZE = FRAME_SIZE
    GROUND = GROUND
    BODY_BOX = (CX-51, 16, CX+51, GROUND)

    def __init__(self, spec: BrainSpec):
        self.spec = spec
        self.TARGET_NAME = spec.name
        self.base_rows = ROWS + ([('cast', 10, 90), ('guard', 6, 100)] if spec.psychic else [])
        self.mirror_of = {r+'~mirrored':r for r,_,_ in self.base_rows if r != 'turnaround'}
        self.rows = self.base_rows + [(r+'~mirrored',n,ms) for r,n,ms in self.base_rows if r != 'turnaround']
        self.tweens = [r for r,_,_ in self.rows if self.mirror_of.get(r,r) in LOOPS]
        bindings = {'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
                    'locomotion.turnaround':'turnaround','locomotion.jump':'jump','locomotion.fall':'fall',
                    'dialogue.talk':'talk','interaction.talk':'talk','combat.notice':'notice',
                    'combat.windup':'windup','action.melee.primary':'attack_side',
                    'combat.hurt':'hit','combat.death':'death'}
        if spec.psychic:
            bindings['action.ranged.primary'] = 'cast'
        self.metadata = {
            'actor': {'character_id':spec.name,'display_name':spec.display},
            'body': {'body_plan':'HumanoidBiped','body_kind':'Standard','mass_class':'Light',
                     'locomotion_hint':'Walk','traits':['alien','cerebral','top_heavy']},
            'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':['alien','townsfolk']+(['psychic'] if spec.psychic else []),
            'actions':{'default_preset':'peaceful'},
            'animation_bindings':{k:{'animation':v,'events':[]} for k,v in bindings.items()},
            'authoring_description':('A massive pink brain beneath a pale translucent cranial membrane, '
                                     'on a tiny green-blue biped. The collar carries the head and the '
                                     'long fingers steady or gesture. The psychic wears a focus harness.'),
        }

    def head(self, c, at, pitch, view, blink, mouth, charge):
        front = view == 'front'
        quarter = view == 'quarter'
        # The profile is rear-heavy. In the quarter view the far hemisphere
        # is visible and the face lies off centre; the frontal view is bilateral.
        sx = .96 if front else 1. if quarter else 1.04
        shift = 0 if front else -4 if quarter else -9
        def P(p): return (p[0]*sx+shift,p[1])
        def S(pts,col,edge=None,w=1.3): shape(c,[P(p) for p in pts],col,edge,w)
        def L(pts,col,w=1.1): line(c,[P(p) for p in pts],col,w)
        with c.part('cranium',at=at,degrees=pitch,parent='torso',key=('cranium',view)):
            # Membrane, with a thicker blue rim around the cortical mass.
            S([(-46,-24),(-52,-42),(-51,-63),(-42,-79),(-25,-90),(-4,-94),
               (20,-90),(39,-77),(48,-58),(48,-39),(40,-24),(23,-16),
               (0,-15),(-26,-18)],GLASS,INK,2.0)
            S([(-48,-43),(-47,-62),(-37,-77),(-22,-86),(-3,-90),(18,-86),
               (34,-74),(43,-57),(43,-41),(35,-27),(20,-22),(0,-21),
               (-24,-24),(-40,-31)],'#799ca2',None)
            # Main cortical mass. Lobed outer contour and cerebellum.
            S([(-43,-45),(-43,-58),(-36,-70),(-27,-77),(-15,-81),(-6,-86),
               (7,-84),(17,-82),(29,-74),(35,-64),(40,-54),(39,-42),
               (32,-34),(19,-29),(7,-28),(-6,-29),(-20,-28),(-33,-33)],BRAIN,BRAIN_D,1.6)
            S([(-42,-53),(-37,-67),(-27,-75),(-14,-80),(-6,-83),(7,-82),
               (17,-79),(28,-72),(31,-65),(16,-70),(5,-68),(-7,-72),
               (-19,-64),(-29,-62),(-36,-50)],'#e6a397')
            S([(-39,-42),(-26,-38),(-14,-38),(-4,-40),(9,-37),(23,-40),
               (34,-47),(39,-42),(32,-34),(18,-29),(5,-28),(-9,-30),(-22,-29),(-33,-34)],'#ac6177')
            # The brain stem and small cerebellar lobes below the cerebral mass.
            if not front:
                c.oval(P((-31,-32)),10*sx,8,'#a45d74',BRAIN_D,1.,20)
                for j in range(3):L([(-38+j*2,-35),(-32+j*2,-31),(-28+j*2,-29)],'#dc9995',1.1)
            S([(-7,-32),(2,-33),(10,-27),(9,-20),(4,-17),(-3,-22)],'#ab687b',BRAIN_D,.9)
            # Broad regional planes of the cortex, under the fine gyri.
            for pts,col in [
                ([(-38,-65),(-30,-75),(-18,-78),(-14,-73),(-21,-65),(-31,-61)],'#edaa9b'),
                ([(-31,-57),(-22,-62),(-13,-59),(-9,-51),(-17,-45),(-28,-48)],'#d9938d'),
                ([(-9,-76),(-1,-83),(9,-80),(14,-73),(9,-66),(0,-66)],'#f0b4a0'),
                ([(12,-62),(22,-69),(29,-65),(33,-56),(27,-52),(17,-54)],'#df968e'),
                ([(2,-46),(11,-48),(19,-42),(15,-34),(6,-32),(-1,-38)],'#d58a89'),
                ([(-25,-41),(-16,-44),(-10,-38),(-14,-33),(-23,-33)],'#d88b8c'),
            ]:S(pts,col)
            folds = PROFILE_FOLDS if not front else FRONT_HALF+tuple(tuple((-x,y) for x,y in p) for p in FRONT_HALF)
            for j,path in enumerate(folds):
                # A broad soft sidewall, narrow dark groove, and asymmetric
                # upper bevel. Short broken highlights avoid a maze pattern.
                L([(x+.8,y+.8) for x,y in path],'#ac6272',3.4)
                L(path,'#86495e',1.45)
                lightpath=[(x-1.2,y-2.0) for x,y in path]
                L(lightpath,BRAIN_L,1.8)
                if len(path)>4:
                    L(lightpath[1:4],'#f6c6ad',1.0)
            if front or quarter:
                seam = [(0,-84),(-2,-75),(1,-65),(-1,-54),(2,-43),(0,-31)]
                if quarter:seam=[(x+12+(y+84)*.16,y) for x,y in seam]
                L(seam,'#79495f',2.2);L([(x-2,y) for x,y in seam],'#e8aa9d',1.4)
            # A membrane rim and short specular reflections leave most of the
            # cortex unobstructed. These are optical cues, not an opaque helmet.
            L([(-47,-52),(-44,-68),(-34,-81),(-21,-87),(-8,-89)],'#e9f5df',2.3)
            L([(3,-90),(15,-87),(23,-83)],'#d7f0df',1.3)
            L([(44,-62),(45,-50),(42,-41)],'#d6f2e6',1.8)
            L([(-43,-33),(-27,-23),(-10,-20),(10,-21),(29,-24),(40,-33)],GLASS_D,1.4)
            L([(-47,-43),(-47,-49)],'#f3f9e9',1.4)
            # A narrow lower cranial rim terminates behind the facial bone.
            S([(-42,-27),(-24,-20),(-1,-17),(21,-19),(39,-26),(37,-21),(20,-14),(-4,-12),(-27,-16)],'#679299',INK,1.)
        # Distinct face, with small nose, protruding round eyes and a narrow
        # tapered chin. Not the almond-eye facial geometry of the Greys.
        mx=0 if front else 13 if quarter else 22
        with c.part('face',at=at,degrees=pitch,parent='cranium',key=('face',view,blink,mouth)):
            if front:
                face=[(-26,-30),(-15,-35),(0,-31),(15,-35),(26,-30),(25,-17),(17,-7),(7,3),(0,6),(-8,3),(-17,-7),(-25,-17)]
                eyes=[(-13,-22,10,10),(13,-22,10,10)]
            elif quarter:
                face=[(-22,-29),(-10,-35),(5,-31),(21,-33),(30,-26),(30,-15),(24,-8),(15,3),(6,6),(-8,0),(-17,-10)]
                eyes=[(-2,-23,10,10),(22,-22,7.4,9)]
            else:
                face=[(-25,-30),(-11,-35),(4,-30),(18,-31),(31,-25),(33,-17),(39,-12),(33,-9),(30,-2),(22,4),(11,7),(-5,2),(-17,-9)]
                eyes=[(22,-22,11.5,10.7)]
            shape(c,face,SKIN,INK,1.7)
            # Round facial anatomy, a warm brow, light cheek and a shaded
            # lower jaw rather than a single flat dark patch.
            if front:
                shape(c,[(-24,-29),(-16,-32),(-8,-29),(0,-25),(-8,-10),(-18,-12)],'#9bb8a1',None)
                shape(c,[(-23,-16),(-14,-9),(0,2),(14,-9),(23,-16),(16,-5),(6,4),(0,6),(-8,3),(-17,-7)],SKIN_D,None)
            else:
                shape(c,[(-21,-28),(-12,-31),(-2,-27),(mx-8,-24),(mx-9,-13),(-4,-10),(-14,-15)],'#90b2a0',None)
                shape(c,[(-21,-14),(-12,-8),(3,-5),(mx+6,-9),(mx+7,-3),(mx+1,3),(11,6),(-5,1),(-16,-9)],SKIN_D,None)
                shape(c,[(-14,-15),(-5,-13),(5,-9),(mx-7,-11),(mx-3,-5),(6,-3),(-5,-6)],'#8fb4a1',None)
                line(c,[(-13,-24),(-6,-22),(1,-18)],'#b9cfac',1.25)
                line(c,[(-11,-9),(1,-5),(mx-8,-5)],'#567e7b',.9)
            for x,y,rx,ry in eyes:
                c.oval((x,y),rx+2.3,ry+1.9,SKIN_D,INK,.9,-6)
                if blink:
                    line(c,[(x-rx,y),(x,y+2),(x+rx,y)],INK,1.6)
                else:
                    c.oval((x,y-.3),rx,ry,'#e8e5c7',INK,1.15,-7)
                    pupil=x+(1.6 if front else 2.8)
                    c.oval((pupil,y),rx*.47,ry*.81,'#af8754','#60534b',1.)
                    c.oval((pupil+.4,y),rx*.25,ry*.53,'#243b3c',None)
                    c.disk((pupil-1.7,y-3.3),2.0,'#fff9df',None)
                    c.disk((pupil+1.5,y+3),.85,'#ecd2a6',None)
                line(c,[(x-rx-1,y-4),(x-rx*.55,y-ry-2),(x+rx*.45,y-ry-2),(x+rx+1,y-4)],SKIN_L,1.2)
            # Subtle cheek ridge, lip and nostrils.
            if front or quarter:
                shape(c,[(mx-3,-16),(mx-5,-8),(mx,-6),(mx+4,-8),(mx+2,-14)],'#89b39c',SKIN_D,.8)
            c.disk((mx+2,-8),1.05,'#385b60',None)
            if mouth:
                c.oval((mx,-1),5.2,1.3+mouth*.9,'#4f3a4d',INK,.75)
                c.line([(mx-3,-2),(mx+3,-2)],'#e4d7bc',.75)
            else:line(c,[(mx-5,-2),(mx,-.8),(mx+5,-2)],'#3c5b60',1.25)
            line(c,[(mx-4,3),(mx+1,4)],SKIN_L,1.05)
            ex=-22 if front else -24
            c.oval((ex,-12),4.8,6.3,SKIN_D,INK,1.,-15)
            c.oval((ex+.5,-12),2.9,4.1,'#9ebda1',None)
            if front:c.oval((22,-12),4.8,6.3,SKIN,INK,1.,15)
        if self.spec.psychic:
            with c.part('focus_band',at=at,degrees=pitch,parent='cranium',key=('focus_band',view)):
                # Mineral-mounted contacts on the membrane, with fine traces
                # following the contour. No covering over the brain itself.
                x=0 if front else 13 if quarter else 32
                line(c,[(-40,-26),(-46,-43),(-42,-58)],'#56556a',3.5)
                line(c,[(-40,-26),(-46,-43),(-42,-58)],GOLD_L,1.4)
                c.oval((-42,-44),5.3,8.6,'#727783',INK,1.3,-8)
                c.oval((-42,-44),3.1,5.8,'#d9d1ef','#6e6a8e',1.,-8)
                shape(c,[(x,-40),(x+7,-36),(x+6,-29),(x,-24),(x-6,-29),(x-7,-36)],'#c2b4a1',INK,1.2)
                c.poly([(x,-38),(x+4,-34),(x,-27),(x-4,-34)],'#987ac7','#5b5276',.9)
                c.poly([(x,-38),(x,-34),(x-4,-34)],'#f1deff',None)
            if charge:
                # A separate attached part, not an effect baked into every face.
                with c.part('cranial_charge',at=add(at,rotate_point((x,-33),pitch)),degrees=pitch,parent='focus_band',key=('charge',charge)):
                    c.disk((0,0),3.1+charge,'#e3caff','#9678ca',.8)
                    c.disk((0,0),1.4+charge*.45,'#fff1ff',None)
                    for sign in (-1,1):
                        c.line([(sign*5,-4),(sign*10,-9),(sign*8,-14)],'#cfb3f4',1.0)

    def torso(self,c,root,pitch,view):
        s=self.spec; w=12 if view=='front' else 11
        with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
            # Small tapered body, padded shoulder yoke, ribs and waist seam.
            shape(c,[(-w,-2),(-w-1,-17),(-w+1,-24),(-5,-28),(6,-28),(w,-22),(w,-8),(w-2,3),(0,6)],s.dark,INK,1.4)
            shape(c,[(-w+2,-5),(-w+1,-18),(-w+3,-23),(-4,-25),(6,-25),(w-2,-20),(w-2,-9),(4,-3)],s.suit,None)
            shape(c,[(-w+1,-19),(-7,-24),(-2,-25),(2,-14),(-4,-9),(-w+2,-10)],s.light,None)
            for y in (-19,-14,-9):line(c,[(-5,y),(0,y+1),(5,y)],s.dark,.85)
            for sign in (-1,1):
                line(c,[(sign*9,-23),(sign*7,-17),(sign*6,-10)],s.trim,1.4)
                c.disk((sign*8,-22),1.3,'#e4c998',INK,.65)
            shape(c,[(-w,-8),(0,-6),(w,-8),(w-1,-2),(0,1),(-w+1,-2)],'#414c50',INK,.8)
            c.line([(-w+1,-5),(0,-3),(w-1,-5)],s.trim,1.15)
            c.poly([(-2,-7),(4,-7),(4,-1),(-2,-1)],GOLD,INK,.8)
            c.poly([(0,-5),(2,-5),(2,-3),(0,-3)],'#456f6d',None)
            if s.psychic:
                shape(c,[(-w-3,-22),(-7,-29),(0,-24),(8,-29),(w+3,-22),(8,-16),(0,-19),(-8,-16)],'#84729f',INK,1.)
                line(c,[(-w-2,-22),(-7,-26),(0,-21),(8,-26),(w+2,-22)],'#c8b7df',1.3)
            else:
                c.oval((2,-20),4.4,4.7,GOLD,INK,.8)
                c.oval((2,-20),2.7,2.8,'#457579',None)
                c.disk((1.3,-21),.9,'#c8e1bc',None)
        # Separate collar anchors the oversized cranium to the torso.
        at=add(root,rotate_point((0,-28),pitch))
        with c.part('collar',at=at,degrees=pitch,parent='torso',key=('collar',view)):
            shape(c,[(-12,1),(-13,-6),(-9,-9),(8,-9),(13,-6),(12,1),(0,4)],'#52656a',INK,1.2)
            c.oval((0,-6),12,4.7,GOLD,INK,1.)
            c.oval((0,-6),8.4,3.0,'#3c5c63',INK,.7)
            c.oval((0,-6.2),5.3,2.5,SKIN,None)
            c.line([(-10,-3),(0,0),(10,-3)],GOLD_L,1.2)
            for x in (-9,9):c.disk((x,-3),1.3,'#d4e2c8',INK,.65)

    def leg(self,c,name,hip,knee,ankle,near,view):
        s=self.spec
        col=s.suit if near else s.dark;light=s.light if near else s.suit
        limb_segment(c,name+'_thigh',hip,knee,4.5,3.8,col,light,INK,parent='torso')
        limb_segment(c,name+'_shin',knee,ankle,3.8,2.9,col,light,INK,parent=name+'_thigh')
        toe=5.5 if view=='front' else 11
        with c.part(name+'_foot',at=ankle,parent=name+'_shin',key=('boot',near,view)):
            shape(c,[(-4.8,-6),(4,-6),(5,-2),(toe,0),(toe+1,3),(toe-1,5),(-5,5),(-6,2)],'#465960' if near else '#35434b',INK,1.3)
            shape(c,[(-3.5,-4.5),(3,-4.5),(4,-1),(toe-2,0),(toe,2),(3,2),(-3,0)],'#889a98' if near else '#687c80',None)
            c.line([(-4,-4),(3,-4)],s.trim,1.1)
            c.line([(-5,3),(toe,3)],'#2b3d44',1.25)

    def arm(self,c,name,sh,elbow,wrist,near,view,spread,angle):
        s=self.spec
        col=s.suit if near else s.dark;light=s.light if near else s.suit
        limb_segment(c,name+'_upper',sh,elbow,3.8,2.8,col,light,INK,parent='torso')
        limb_segment(c,name+'_lower',elbow,wrist,2.8,2.4,SKIN if near else SKIN_D,SKIN_L if near else SKIN,INK,parent=name+'_upper')
        skin=SKIN if near else SKIN_D
        with c.part(name+'_hand',at=wrist,degrees=angle,parent=name+'_lower',key=('hand',near,spread)):
            shape(c,[(-4,-3),(3,-3),(4.6,1),(3.4,5),(-3.4,5),(-5,1)],skin,INK,1.1)
            for j in (-1,0,1):
                x=j*2.7;flare=j*(5.2 if spread else 1.5)
                pts=[(x,3),(x+flare*.6,7.5),(x+flare,14-2*abs(j))]
                line(c,pts,INK,3.15);line(c,pts,skin,1.95)
                c.disk(pts[-1],.8,SKIN_L,None)
            line(c,[(-4,0),(-7,3),(-8.5,6)],INK,3.1)
            line(c,[(-4,0),(-7,3),(-8.5,6)],skin,1.95)
            line(c,[(-2,-1),(-1,2)],SKIN_L,.9)

    def scene(self,row,i,n,view='side',opposite=False):
        t=frame_phase(i,n,row in LOOPS);phase=math.tau*t
        yaw=0 if view=='front' else 40 if view=='quarter' else 74
        sy=math.sin(math.radians(yaw));project,depth=yaw_camera(yaw,CX,depth_to_y=0.)
        moving=row in ('walk','run');speed=1. if row=='walk' else 1.45
        bob=0.7*math.sin(phase);pitch=1.0*math.sin(phase);nod=1.8*math.sin(phase+.65)
        crouch=0.;gesture=0.;strike=0.;charge=0.;mouth=0;dead=0.
        if moving:
            bob=1.5+1.0*math.cos(2*phase);pitch=5*speed
            # Large cranium lags the body, then catches up at each footfall.
            nod=-3.5*speed*math.sin(phase-.6)+2.5*speed
        elif row=='talk':
            gesture=.5+.5*math.sin(phase);mouth=round(2*max(0,math.sin(phase*2)));nod=-4*gesture
        elif row=='notice':nod=-11*math.sin(math.pi*t);gesture=math.sin(math.pi*t)
        elif row=='crouch':crouch=.85;pitch=8;nod=-3
        elif row=='jump':bob=-5;pitch=-7;nod=-5
        elif row=='fall':bob=-3;pitch=5;nod=7
        elif row=='land':crouch=math.sin(math.pi*t);pitch=10*crouch;nod=9*crouch
        elif row=='windup':strike=-smooth_track(t,[(0,0),(1,1)]);pitch=6*strike;nod=8*strike
        elif row=='attack_side':
            strike=smooth_track(t,[(0,-1),(.22,-.65),(.47,1),(.62,1),(1,0)]);pitch=11*strike;nod=-6*strike
        elif row in ('cast','guard'):
            gesture=smooth_track(t,[(0,0),(.28,1),(.74,1),(1,0)]);charge=round(3*gesture)
            pitch=-6*gesture;nod=-5*gesture;crouch=.35*gesture
        elif row=='hit':pitch=-16*math.sin(math.pi*t);nod=11*math.sin(math.pi*t);mouth=2
        elif row in ('death','death_idle'):
            dead=1. if row=='death_idle' else smooth_track(t,[(0,0),(.22,.1),(1,1)])
            pitch=-81*dead;nod=-8*dead
        # Shift the pelvis forward as the massive head falls backward.
        # This keeps the fallen silhouette around the original body anchor.
        if dead:project,depth=yaw_camera(yaw,CX+32*dead,depth_to_y=0.)
        yroot=GROUND-45+bob+9*crouch+23*dead
        a=math.radians(pitch);co,si=math.cos(a),math.sin(a)
        def B(p):
            lat,y,fw=p
            return lat,yroot+y*co+fw*si,fw*co-y*si
        c=PartScene(self,subpixel=True)
        c.contour = CARTOON
        limbs=[]
        for side in (-1,1):
            # Physical limb identities do not change when the view mirrors.
            right=(side<0)!=opposite; label='right' if right else 'left'
            hip=B((side*6.5,0,0));fore=6 if right else -6;lift=0.
            if moving:fore,lift,_=sample_step(t+(.5 if right else 0),0,8*speed,7*speed,stance=.62)
            if row in ('jump','fall'):fore+=9 if right else -6;lift=12 if right else 8
            if dead:fore-=14*dead if right else 6*dead
            goal=(side*8.2,GROUND-5.7-lift,fore)
            knee,ankle=two_bone_ik_spatial(hip,goal,*LEG,(side*.08,0,1),extension_margin=.12)
            limbs.append((depth(hip),'leg',label+'_leg',hip,knee,ankle,0.,False))
            sh=B((side*10,-24,0));lat=side*13;yy=3.;fw=5. if right else -5.
            if moving:fw+=7*speed*math.sin(phase+(0 if right else math.pi));yy-=2
            if row in ('talk','notice'):fw+=14*gesture;yy-=8*gesture
            if row in ('windup','attack_side') and right:fw+=20*strike;yy=-10-6*max(0,strike)
            if row in ('cast','guard'):
                lat+=side*7*gesture;fw+=(17 if right else 10)*gesture;yy-=(19 if right else 24)*gesture
            if row in ('jump','fall'):yy-=9;fw+=7
            if dead:fw+=12*dead;yy-=5*dead
            elbow,wrist=two_bone_ik_spatial(sh,B((lat,yy,fw)),*ARM,(side*.65,0,-1),extension_margin=.12)
            angle=-30*gesture*sy-50*max(0,strike)*sy if right else -20*gesture*sy
            if row in ('cast','guard'):angle=-60*gesture*sy+(side*25*gesture if view=='front' else 0)
            limbs.append((depth(sh)*.6+depth(wrist)*.4,'arm',label+'_arm',sh,elbow,wrist,angle,charge>0))
        limbs.sort(key=lambda p:p[0])
        def paint(item):
            z,kind,name,p,q,r,angle,spread=item
            pts=(project(p),project(q),project(r));near=z>=0 or view=='front'
            if kind=='leg':self.leg(c,name,*pts,near,view)
            else:self.arm(c,name,*pts,near,view,spread,angle)
        for item in limbs:
            if item[0]<0:paint(item)
        root=project(B((0,0,0)));screen_pitch=pitch*sy
        self.torso(c,root,screen_pitch,view)
        for item in limbs:
            if item[0]>=0:paint(item)
        at=project(B((0,-34,0)))
        self.head(c,at,screen_pitch+nod*sy,view,row=='idle' and i==n-2,mouth,charge)
        if row=='cast' and charge:
            # Psychic gesture reads as an effect, not a promised hitbox.
            focus=(CX+46*sy, yroot-30)
            with c.part('psychic_field',at=focus,key=('field',charge)):
                radius=7+charge*2.5
                c.oval((0,0),radius,radius*.73,'#645384','#b4a1df',1.3,-25)
                c.oval((0,0),radius*.68,radius*.46,'#9d83c7','#e1cafa',1.,25)
                c.poly([(0,-5),(5,0),(0,5),(-5,0)],'#f7e6ff',None)
                for sign in (-1,1):
                    line(c,[(sign*radius,-6),(sign*(radius+4),-1),(sign*radius,6)],'#e6d1ff',1.1)
        return c

    def render_frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            frame=self.scene('idle',0,8,view,opposite=i<2).finish()
            return reflect(self,frame) if i<2 else frame
        base=self.mirror_of.get(row,row); mirrored=row in self.mirror_of
        frame=self.scene(base,i,n,opposite=mirrored).finish(ground_lock=base in ('death','death_idle'))
        return reflect(self,frame) if mirrored else frame

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        outputs=build_sheet(target=self.TARGET_NAME,rows=self.rows,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=self.metadata,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={r:r for r,_,_ in self.base_rows},mirror_of=self.mirror_of,
            pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=self.tweens)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.rows,self.render_frame,outputs,transform,out_dir,
            tween_rows=self.tweens,require_parts=True)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


ART = {s.name:BrainArt(s) for s in (CIVILIAN,PSYCHIC)}
TARGETS = {name:{'render':art.render,'actor_metadata':art.metadata} for name,art in ART.items()}
