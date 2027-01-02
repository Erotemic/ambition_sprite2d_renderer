"""Shared authoring family for large organic fantasy bipeds.

An immutable appearance spec controls anatomy, materials and equipment. The
woodland scene, fixed-length IK, surface gait, handgen and part publication
remain shared. Species are combinations of authored values, not new rigs.
Coordinates and proportions are authored relative to the original oni.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import lru_cache
import math
from pathlib import Path
from typing import Literal

from PIL import ImageColor, ImageDraw

from ... import handgen as HG
from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import rotate_point as rot, frame_phase as phase, smooth_track as track, direction_degrees
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._woodland_parts import ImpScene, bone, local, finish, metadata
from . import _brute_forms as forms

INK='#36262b'; GOLD='#edc26b'; EYE='#f8deb0'; PUPIL='#3b2a2b'; MOUTH='#522b30'
ROPE='#c4a46d'; ROPE_L='#f0d49c'; ROPE_D='#846641'
WRAP='#e3d6ba'; WRAP_D='#b7a487'; WRAP_L='#f8edd3'
WOOD='#80563d'; WOOD_L='#b98c5d'; WOOD_D='#503a32'; IRON='#54505a'; IRON_L='#9a9297'
STRIPE='#40323b'
HANDLE_RADIUS=4.
BASE_ROWS = [('idle',8,120),('walk',12,105),('run',12,85),('turnaround',5,80),
             ('notice',6,90),('windup',13,50),('attack_side',20,50),
             ('hit',6,85),('death',14,85),('death_idle',1,200),('talk',8,120),
             # Thrown by a blow, and up from the floor (he lies as death_idle).
             ('launch',4,80),('getup',10,75)]
LOOPS = {'idle','walk','run','talk','death_idle'}
UNARMED_STRIKE_ROWS = {
    'low_punch': (10, 24, 40),
    'rake': (11, 26, 40),
}


@dataclass(frozen=True)
class Material:
    base: str
    light: str
    dark: str


@dataclass(frozen=True)
class Skin:
    base: str
    light: str
    dark: str
    far: str
    far_light: str
    belly: str
    seam: str
    far_shade: str
    far_seam: str
    nail: str

    def hand_style(self, far: bool) -> HG.HandStyle:
        def rgba(color):
            return ImageColor.getrgb(color) + (255,)
        return HG.HandStyle(flesh=rgba(self.far if far else self.base),
            shade=rgba(self.far_shade if far else self.dark),
            highlight=rgba(self.far_light if far else self.light),
            seam=rgba(INK), seam_width=1.5, ink=rgba(INK),
            nail=rgba(self.nail), ink_width=2.1, palm_lines=False, light_strength=0.)


RED = Skin('#b95848','#e18b69','#893c38','#98443c','#bb6a55','#c26651',
           '#843936','#74302e','#70302e','#79483f')


@dataclass(frozen=True)
class Body:
    """Scale actual joint landmarks and local shapes before solving poses."""
    width: float = 1.
    depth: float = 1.
    torso_height: float = 1.
    arm_length: float = 1.
    arm_bulk: float = 1.
    leg_length: float = 1.
    leg_bulk: float = 1.
    hand_breadth: float = 1.
    hand_size: float = 1.
    foot_width: float = 1.
    head_width: float = 1.
    head_height: float = 1.
    stoop: float = 0.
    head_forward: float = 0.
    head_drop: float = 0.
    stance_width: float = 1.
    torso_form: Literal['barrel','arched','massive'] = 'barrel'
    upper_arm_length: float = 1.
    forearm_length: float = 1.
    upper_arm_bulk: float = 1.
    forearm_bulk: float = 1.
    thigh_bulk: float = 1.
    calf_bulk: float = 1.
    finger_length: float = 1.
    foot_form: Literal['standard','heavy','clawed'] = 'standard'
    limb_form: Literal['smooth','muscular','craggy'] = 'smooth'

    def __post_init__(self):
        # The family owns a bounded cartoon proportion range. Outside it
        # author a new silhouette and review frame bounds before publishing.
        for field in ('width','depth','torso_height','arm_length','arm_bulk',
                      'leg_length','leg_bulk','hand_breadth','hand_size','foot_width','head_width','head_height','stance_width',
                      'upper_arm_length','forearm_length','upper_arm_bulk','forearm_bulk','thigh_bulk','calf_bulk','finger_length'):
            if not .65 <= getattr(self, field) <= 1.5:
                raise ValueError(f'{field} outside supported brute proportion range')
        if not 0 <= self.stoop <= 24 or not 0 <= self.head_forward <= 24 or not 0 <= self.head_drop <= 25:
            raise ValueError('Unsupported brute posture')
        if self.limb_form not in ('smooth','muscular','craggy'):
            raise ValueError('Unknown limb contour')
        if self.foot_form not in ('standard','heavy','clawed'):
            raise ValueError('Unknown foot form')
        if self.torso_form not in ('barrel','arched','massive'):
            raise ValueError('Unknown torso form')


@dataclass(frozen=True)
class Horn:
    length: float = 1.
    width: float = 1.
    sweep: float = 0.
    placement: Literal['brow','crown','temple'] = 'brow'

    def __post_init__(self):
        if not .15 <= self.length <= 1.5 or not .35 <= self.width <= 1.4 or not -.5 <= self.sweep <= .6:
            raise ValueError('Unsupported horn dimensions')
        if self.placement not in ('brow','crown','temple'):
            raise ValueError('Unknown horn attachment')


@dataclass(frozen=True)
class Face:
    eyes: Literal[1,2] = 2
    left_horn: Horn | None = Horn()
    right_horn: Horn | None = Horn()
    center_horn: Horn | None = None
    left_tusk: float = 1.
    right_tusk: float = 1.
    ear_length: float = 1.
    nose_length: float = 1.
    hair_style: Literal['wild','cropped','bald','shaggy','mohawk'] = 'wild'
    beard: bool = True
    skull: Literal['broad','domed','long_jawed','giant','craggy'] = 'broad'
    nose_form: Literal['bulb','flat','hooked'] = 'bulb'
    ear_form: Literal['pointed','round'] = 'pointed'
    eye_scale: float = 1.
    surface: Literal['smooth','weathered'] = 'smooth'
    brow_style: Literal['skin','hair'] = 'skin'

    def __post_init__(self):
        if self.eyes not in (1,2) or self.hair_style not in ('wild','cropped','bald','shaggy','mohawk'):
            raise ValueError('Unknown face layout')
        if any(not 0 <= n <= 1.4 for n in (self.left_tusk,self.right_tusk)):
            raise ValueError('Unsupported tusk length')
        if not .3 <= self.ear_length <= 1.4 or not .65 <= self.nose_length <= 1.5:
            raise ValueError('Unsupported ear or nose proportions')
        if self.skull not in ('broad','domed','long_jawed','giant','craggy') or self.nose_form not in ('bulb','flat','hooked'):
            raise ValueError('Unknown skull or nose form')
        if self.ear_form not in ('pointed','round') or self.surface not in ('smooth','weathered'):
            raise ValueError('Unknown ear form or surface')
        if self.brow_style not in ('skin','hair'):
            raise ValueError('Unknown brow construction')
        if not .75 <= self.eye_scale <= 1.35:
            raise ValueError('Unsupported eye scale')


@dataclass(frozen=True)
class Outfit:
    sash_width: float = 1.
    sash_side: Literal[-1,1] = 1
    beads: bool = True
    earrings: bool = True
    stripe_positions: tuple[float,...] = (.09,.30,.53,.76,.93)
    belt: Literal['rope','plain_rope','leather'] = 'rope'
    wraps: bool = True
    barefoot: bool = False
    torso_cover: Literal['bare','tunic'] = 'bare'
    waist_style: Literal['hide','ragged','apron','tunic','patchwork'] = 'hide'
    mantle: bool = False
    bare_thighs: bool = False
    pendant: bool = False

    def __post_init__(self):
        if not 0 <= self.sash_width <= 1.5 or self.sash_side not in (-1,1):
            raise ValueError('Unsupported sash')
        if self.belt not in ('rope','plain_rope','leather') or any(not .06 <= t <= .94 for t in self.stripe_positions):
            raise ValueError('Unsupported belt or stripe placement')
        if self.torso_cover not in ('bare','tunic') or self.waist_style not in ('hide','ragged','apron','tunic','patchwork'):
            raise ValueError('Unknown garment construction')


@dataclass(frozen=True)
class Motion:
    """Locomotion accents; contact trajectories still come from shared Gait."""
    stride: float = 1.
    lift: float = 1.
    stance: float = .68
    bob: float = 1.
    swing: float = 1.
    hang: float = 0.
    strike_angles: tuple[float,float,float] = (-5.,18.,38.)
    strike_lift: float = 0.
    relaxed_curl: float = 0.
    strike_turn: float = 0.

    def __post_init__(self):
        if not 0 <= self.relaxed_curl <= .45:
            raise ValueError('Unsupported relaxed hand curl')
        if not .65 <= self.stride <= 1.4 or not .5 <= self.lift <= 1.6:
            raise ValueError('Unsupported gait range')
        if not .55 <= self.stance <= .82 or not .5 <= self.bob <= 2.:
            raise ValueError('Unsupported gait stance or bob')
        if not .3 <= self.swing <= 1.7 or not -8 <= self.hang <= 18:
            raise ValueError('Unsupported arm carriage')
        if len(self.strike_angles)!=3 or any(not -60 <= a <= 45 for a in self.strike_angles) or not 0 <= self.strike_lift <= 24:
            raise ValueError('Unsupported club strike arc')
        if not 0 <= self.strike_turn <= 1:
            raise ValueError('Unsupported strike shoulder turn')


@dataclass(frozen=True)
class BruteSpec:
    name: str
    display: str
    species: str = 'oni'
    skin: Skin = RED
    hair: Material = Material('#342d36','#60505a','#27222a')
    horn: Material = Material('#e3cca0','#fff0ca','#a58b6b')
    tusk: str = '#f2e5c6'
    cloth: Material = Material('#4c455c','#797088','#363044')
    sash: Material = Material('#735285','#ac80b5','#573e70')
    hide: Material = Material('#ca9952','#f0c678','#926437')
    body: Body = Body()
    face: Face = Face()
    outfit: Outfit = Outfit()
    equipment: Literal['kanabo','club','stone_club','none'] = 'kanabo'
    carry: Literal['raised','shoulder','low','ready','trailing'] = 'raised'
    weapon_hand: Literal['right','left'] = 'right'
    mass: Literal['Heavy','Medium'] = 'Heavy'
    description: str = ''
    gameplay_description: str = ''
    mantle: Material = Material('#6c5140','#9c7b59','#46352d')
    motion: Motion = Motion()
    club_startup_frames: int = 0
    unarmed_strike: Literal['low_punch', 'rake'] | None = None
    contact_frames: tuple[int, int] | None = None

    def __post_init__(self):
        if self.equipment not in ('kanabo','club','stone_club','none'):
            raise ValueError('Unknown brute equipment')
        if self.carry not in ('raised','shoulder','low','ready','trailing') or self.weapon_hand not in ('right','left'):
            raise ValueError('Unknown carry pose or weapon hand')
        if not self.name.isidentifier() or self.mass not in ('Heavy','Medium'):
            raise ValueError('Invalid brute target identity or mass class')
        if self.club_startup_frames and (self.equipment=='none' or self.club_startup_frames<2):
            raise ValueError('A club windup needs a weapon and at least two frames')
        if self.unarmed_strike is not None and self.equipment != 'none':
            raise ValueError('An unarmed strike needs an empty hand')


def scaled_local(c,pivot,sx,sy):
    """Paint scaled local control points, retaining the original part pivot."""
    shape,poly,line,oval=local(c,pivot)
    if sx==sy==1.:
        return shape,poly,line,oval

    def P(p):
        return p[0]*sx,p[1]*sy

    def s(a,*segments,**kw):
        shape(P(a),*(tuple(P(v) for v in seg) for seg in segments),**kw)

    def p(points,*args,**kw):
        poly([P(v) for v in points],*args,**kw)

    def l(points,*args,**kw):
        line([P(v) for v in points],*args,**kw)

    def o(x,y,rx,ry,*args,**kw):
        oval(x*sx,y*sy,rx*sx,ry*sy,*args,**kw)
    return s,p,l,o


@lru_cache(maxsize=64)
def grip_geometry(breadth,scale,mirrored,weapon,finger_length=1.,relaxed_curl=0.):
    """Grip the unchanged handle radius with the actual hand dimensions."""
    spec=HG.SPECS['broad'].scaled(.94,1.40*breadth)
    if finger_length != 1.:
        spec=replace(spec,fingers=tuple(replace(f,bones=tuple(n*finger_length for n in f.bones)) for f in spec.fingers))
    if mirrored:
        spec=spec.mirrored()
    if weapon:
        pose,rod=HG.grip(spec,HANDLE_RADIUS/scale,HG.HandPose(hook=.45,thumb_cross=.65))
        return HG.HandGeometry(spec,pose),rod.centre
    else:
        pose=HG.HandPose(tuple(x+relaxed_curl for x in (.33,.39,.43,.48)),.35,spread=.13-relaxed_curl*.19)
        return HG.HandGeometry(spec,pose),None


class BruteScene(ImpScene):
    """Woodland scene with a cache owned by the immutable appearance's art.

    Previewing thousands of sampled individuals must not retain them in the
    process-wide woodland cache. Each BruteArt reuses only its own rasters.
    """
    def __init__(self, art, origin, pitch):
        super().__init__(art.TARGET_NAME,art.FRAME_SIZE,origin,pitch)
        self._cache=art._part_cache


class BruteArt:
    """One immutable appearance, with private part-cache identity."""
    def __init__(self,spec: BruteSpec):
        self.spec=spec
        self._part_cache={}
        self.TARGET_NAME=spec.name
        b=spec.body
        # Preserve the existing oni's exact frame and floor contract. Larger
        # family bodies receive more room for their limbs and club sweeps.
        self.FRAME_SIZE=(460,424) if b==Body() else (540,500)
        self.GROUND=float(self.FRAME_SIZE[1]-35)
        self.ORIGIN=(self.FRAME_SIZE[0]/2,self.GROUND-(96*b.leg_length+11))
        cx,cy=self.ORIGIN
        self.BODY_BOX=(round(cx-57*b.depth),round(cy-182*b.torso_height),
                       round(cx+57*b.depth),round(self.GROUND+1))
        self.ARMS=(41*b.arm_length*b.upper_arm_length,39*b.arm_length*b.forearm_length)
        self.LEGS=(50*b.leg_length,49*b.leg_length)
        m=spec.motion
        self.WALK=Gait(39*b.leg_length*m.stride,m.stance,10*b.leg_length*m.lift)
        self.RUN=Gait(52*b.leg_length*m.stride,.58,17*b.leg_length*m.lift)
        self.HAND_SCALE=.70*b.hand_size
        self.SKIN,self.LIGHT,self.SHADE=spec.skin.base,spec.skin.light,spec.skin.dark
        self.FAR,self.FAR_L=spec.skin.far,spec.skin.far_light
        self.HAND_STYLE=spec.skin.hand_style(False)
        self.FAR_HAND_STYLE=spec.skin.hand_style(True)
        self.HAIR,self.HAIR_L,self.HAIR_D=spec.hair.base,spec.hair.light,spec.hair.dark
        self.HORN,self.HORN_L,self.HORN_D=spec.horn.base,spec.horn.light,spec.horn.dark
        self.TUSK=spec.tusk
        self.CLOTH,self.CLOTH_L,self.CLOTH_D=spec.cloth.base,spec.cloth.light,spec.cloth.dark
        self.PURPLE,self.PURPLE_L=spec.sash.base,spec.sash.light
        self.TIGER,self.TIGER_L,self.TIGER_D=spec.hide.base,spec.hide.light,spec.hide.dark
        self.BASE_ROWS=list(BASE_ROWS)
        if spec.equipment=='none':
            # Existing striker_swipe timing, not a new game action preset.
            self.BASE_ROWS=[('windup',7,40) if a=='windup' else ('attack_side',10,40) if a=='attack_side' else (a,n,ms) for a,n,ms in BASE_ROWS]
        if spec.unarmed_strike is not None:
            _, count, period = UNARMED_STRIKE_ROWS[spec.unarmed_strike]
            self.BASE_ROWS = [row for row in self.BASE_ROWS if row[0] != 'windup']
            self.BASE_ROWS.append((spec.unarmed_strike, count, period))
        if spec.club_startup_frames:
            self.BASE_ROWS=[row for row in self.BASE_ROWS if row[0]!='windup']
            count, period=next((n,ms) for a,n,ms in self.BASE_ROWS if a=='attack_side')
            self.BASE_ROWS.append(('club_drop', spec.club_startup_frames+count, period))
        self.MIRROR_OF={a+'~mirrored':a for a,_,_ in self.BASE_ROWS}
        self.ROWS=self.BASE_ROWS+[(a+'~mirrored',n,ms) for a,n,ms in self.BASE_ROWS]
        self.TWEENS=[a for a,_,_ in self.ROWS if self.MIRROR_OF.get(a,a)!='turnaround']
        self.parents={'head':'torso'}
        if spec.equipment!='none':
            self.parents['kanabo']=spec.weapon_hand+'_arm_hand'
        for side in ('left','right'):
            for limb,end in (('arm','hand'),('leg','foot')):
                name=side+'_'+limb
                self.parents.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_'+end:name+'_lower'})
                if spec.outfit.wraps:
                    self.parents[name+'_wrap']=name+'_lower'
            if spec.body.limb_form == 'smooth' or spec.outfit.mantle:
                self.parents[side+'_arm_deltoid']=side+'_arm_upper'
        armed=spec.equipment!='none'
        traits=['fantasy',spec.species,'npc','heavy' if spec.mass=='Heavy' else 'humanoid']
        if spec.species=='oni': traits.insert(2,'ogre')
        self.ACTOR_METADATA=metadata(spec.name,spec.display,'Biped',spec.mass,
            'bugbear_club' if armed else 'striker_swipe',traits,
            spec.description or 'A large humanoid from the shared brute family.',
            spec.gameplay_description or 'A talkative humanoid. Placement determines allegiance; can fight or inhabit a town.',
            active=.20 if armed else .08,recover=.80 if armed else .32)
        self.ACTOR_METADATA['animation_bindings']['interaction.talk']={'animation':'talk','events':[]}
        if spec.contact_frames is not None:
            attack = spec.unarmed_strike or 'club_drop'
            count = next(n for name, n, _ in self.BASE_ROWS if name == attack)
            start, stop = spec.contact_frames
            self.ACTOR_METADATA['actions']['default_preset'] = 'peaceful'
            self.ACTOR_METADATA['animation_bindings']['action.melee.primary'] = {
                'animation': attack,
                'events': [
                    {'t': start / count, 'event': 'hitbox_active_start', 'source': spec.name + '.melee'},
                    {'t': stop / count, 'event': 'hitbox_active_end', 'source': spec.name + '.melee'},
                ],
            }

    def torso_width(self,view):
        b=self.spec.body
        if view=='side':
            return b.depth
        elif view=='quarter':
            return math.sqrt((b.width*b.width+b.depth*b.depth)/2)
        else:
            return b.width

    @staticmethod
    def horn_layout(view,opposite):
        if view=='front':
            return 'right','left'
        far,near=('right','left') if opposite else ('left','right')
        if view=='quarter':
            return near,far
        else:
            return far,near

    def horn(self,shape,poly,line,x,y,side,spec):
        if spec is None:
            return
        def P(u,v):
            # Sweep is independent of attachment location and horn length.
            return (x+side*u*spec.width + side*max(0.,-v)*spec.sweep,y+v*spec.length)
        shape(P(-9,2),(P(-12,-8),P(-7,-23),P(4,-29)),
              (P(10,-35),P(15,-39),P(21,-40)),(P(15,-31),P(13,-15),P(10,-7)),
              (P(10,3),P(-3,8),P(-9,2)),fill=self.HORN,w=1.9)
        shape(P(3,1),(P(6,-10),P(7,-21),P(21,-40)),(P(15,-31),P(13,-15),P(10,-7)),
              (P(10,3),P(6,5),P(3,1)),fill=self.HORN_D,edge=None)
        line([P(-6,-5),P(-2,-17),P(6,-29),P(16,-36)],self.HORN_L,2.2)
        for j in range(3): line([P(-7+j*2,-5-j*7),P(8,-1-j*8)],self.HORN_D,.9)


    def head(self,c,p,view,tilt,expression,opposite=False):
        with c.part('head',p,key=(view,expression,opposite),degrees=tilt):
            shape,poly,line,oval=scaled_local(c,p,self.spec.body.head_width,self.spec.body.head_height)
            if self.spec.face.skull in ('giant','craggy'):
                forms.paint_craggy_head(self,(shape,poly,line,oval),view,expression,opposite)
                return
            # The broad jaw and low brow read independently of the hair silhouette.
            if view == 'front':
                ears=[(-31,-1,-1),(31,-1,1)]; horns=[(-19,-27,-1),(19,-27,1)]
                eyes=[(-15,-9,8.,1),(15,-9,8.,-1)]; nose=(0,4); mouth=(0,21,23)
                outline=(-31,-21); segs=[((-23,-40),(22,-40),(31,-21)),((39,-5),(36,19),(25,28)),((15,40),(-15,40),(-25,28)),((-36,19),(-39,-5),(-31,-21))]
            elif view == 'quarter':
                ears=[(-30,-1,-1),(25,-4,1)]; horns=[(-19,-28,-1),(17,-31,1)]
                eyes=[(-9,-9,9.,1),(22,-11,5.,-1)]; nose=(15,4); mouth=(10,21,21)
                outline=(-30,-21);segs=[((-21,-40),(15,-41),(28,-21)),((34,-14),(30,-2),(36,9)),((42,25),(22,37),(4,36)),((-16,37),(-32,22),(-33,5)),((-37,-5),(-37,-15),(-30,-21))]
            else:
                ears=[(-28,-2,-1)];horns=[(7,-33,-1),(-7,-28,-1)]
                eyes=[(14,-10,8.,1)];nose=(25,3);mouth=(22,22,17)
                outline=(-29,-22);segs=[((-18,-38),(11,-38),(24,-22)),((32,-12),(25,-2),(36,10)),((43,17),(37,25),(26,30)),((12,43),(-15,35),(-25,23)),((-35,12),(-39,-8),(-29,-22))]
            face=self.spec.face
            # Skull proportions and eye layout are independent. The domed and
            # long-jawed forms author complete view-specific silhouettes.
            if face.skull=='domed':
                if view=='front':
                    outline=(-31,-16);segs=[((-40,-37),(-29,-56),(0,-57)),((29,-56),(40,-37),(31,-16)),((37,5),(35,23),(24,33)),((13,42),(-13,42),(-24,33)),((-35,23),(-37,5),(-31,-16))]
                    ears=[(-33,2,-1),(33,2,1)]
                elif view=='quarter':
                    outline=(-34,-17);segs=[((-40,-40),(-24,-57),(1,-57)),((27,-57),(36,-34),(30,-16)),((38,-5),(38,17),(32,28)),((25,42),(0,43),(-15,35)),((-34,26),(-40,1),(-34,-17))]
                    ears=[(-32,3,-1),(26,0,1)]
                else:
                    outline=(-32,-15);segs=[((-43,-38),(-22,-58),(3,-57)),((24,-56),(34,-37),(29,-16)),((34,-8),(29,-2),(37,8)),((41,21),(32,34),(18,39)),((-6,46),(-29,34),(-33,15)),((-40,3),(-37,-6),(-32,-15))]
                    ears=[(-25,3,-1)]
                mouth=(mouth[0],25,mouth[2]*.91)
            elif face.skull=='long_jawed':
                if view=='front':
                    outline=(-28,-23);segs=[((-23,-43),(23,-43),(28,-23)),((31,-10),(25,4),(25,12)),((32,29),(25,44),(13,48)),((4,53),(-13,52),(-22,44)),((-33,34),(-31,17),(-25,10)),((-25,0),(-32,-10),(-28,-23))]
                elif view=='quarter':
                    outline=(-29,-23);segs=[((-20,-44),(12,-42),(26,-22)),((30,-11),(26,-3),(31,9)),((41,27),(36,43),(17,48)),((0,54),(-20,46),(-27,32)),((-34,15),(-32,1),(-29,-23))]
                else:
                    outline=(-32,-23);segs=[((-23,-43),(9,-40),(23,-23)),((31,-13),(23,-5),(29,9)),((46,23),(45,35),(29,43)),((15,55),(-10,49),(-23,38)),((-31,27),(-31,5),(-32,-23))]
                mouth=(mouth[0],29,mouth[2]*1.04)
            # One central eye, with size independent of the skull envelope.
            if face.eyes==1:
                eyes=[({'front':0,'quarter':9,'side':17}[view],-16 if face.skull=='domed' else -13,{'front':17.,'quarter':15.,'side':10.5}[view]*face.eye_scale,0)]
                nose=(nose[0],9 if face.skull=='domed' else 8)
            elif face.eye_scale!=1.:
                eyes=[(x,y,r*face.eye_scale,d) for x,y,r,d in eyes]
            # In the canonical front, screen-left is anatomical right. In
            # a rightward quarter view the near horn is screen-left, but in
            # profile the near horn is the second anchor. The view is mirrored
            # only after these anatomical features are selected.
            far_id,near_id=('left','right') if not opposite else ('right','left')
            layout=self.horn_layout(view,opposite)
            def horn_at(index):
                identity=layout[index]
                h=getattr(face,identity+'_horn')
                x,y,d=horns[index]
                if h is not None:
                    y+= {'crown':-6.,'temple':8.,'brow':0.}[h.placement]
                self.horn(shape,poly,line,x,y,d,h)
            # Retain the original paired symmetric art, but for asymmetric
            # quarter horns paint the actual far horn behind the forehead.
            back_index=1 if view=='quarter' and face.left_horn!=face.right_horn else 0
            # Large, swept clumps of hair frame the skull, not a helmet border.
            if face.hair_style=='wild':
                shape((-39,9),((-48,-7),(-44,-26),(-27,-37)),((-25,-49),(-6,-48),(4,-39)),
                      ((21,-49),(40,-38),(40,-21)),((50,-8),(46,8),(34,17)),
                      ((29,35),(14,40),(0,33)),((-12,47),(-36,31),(-39,9)),fill=self.HAIR,w=2.4)
                poly([(-37,-22),(-51,-12),(-40,-9),(-53,4),(-40,4),(-49,18),(-31,13),(-32,29),(-17,20),(-17,37),(-5,29)],self.HAIR,INK,1.5)
                poly([(19,-32),(33,-39),(31,-27),(45,-28),(39,-17),(52,-10),(41,-6),(46,10),(32,5),(32,20)],self.HAIR,INK,1.5)
            elif face.hair_style=='shaggy':
                # A draping, irregular mane with broad overlapping locks,
                # rather than the oni's radial spikes.
                shape((-32,-32),((-49,-18),(-48,12),(-44,29)),
                      ((-49,44),(-47,54),(-56,62)),
                      ((-40,61),(-32,52),(-28,43)),
                      ((-28,61),(-13,62),(-8,54)),
                      ((4,63),(17,48),(20,36)),
                      ((36,39),(47,18),(40,-6)),
                      ((42,-35),(16,-55),(-9,-52)),
                      ((-20,-52),(-27,-44),(-32,-32)),fill=self.HAIR,w=2.1)
                for x,y in ((-38,2),(-33,18),(-20,39)):
                    line([(x,y),(x-5,y+13),(x-3,y+23)],self.HAIR_D,1.6)
                    line([(x+3,y),(x,y+9),(x+1,y+18)],self.HAIR_L,1.2)
            elif face.hair_style=='cropped':
                shape((-32,-16),((-42,-34),(-22,-44),(0,-43)),
                      ((22,-44),(37,-34),(34,-17)),((20,-28),(-16,-29),(-32,-16)),fill=self.HAIR,w=1.8)
            for x,y,d in ears:
                if face.ear_form=='round':
                    oval(x+d*3,y,8.5*face.ear_length,10.5,self.SKIN,INK,1.6,angle=d*12)
                    oval(x+d*4,y+1,4.4*face.ear_length,6.1,self.SHADE,None,angle=d*12)
                    continue
                d*=face.ear_length
                shape((x-d*4,y-8),((x+d*5,y-11),(x+d*16,y-11),(x+d*22,y-16)),
                      ((x+d*17,y-1),(x+d*10,y+11),(x,y+11)),((x-d*7,y+10),(x-d*8,y-2),(x-d*4,y-8)),fill=self.SKIN,w=1.7)
                poly([(x,y-5),(x+d*13,y-9),(x+d*4,y+6)],self.SHADE,None)
            # Far horn sits behind the forehead.
            horn_at(back_index)
            shape(outline,*segs,fill=self.SKIN,w=2.1)
            shape((-26,-20),((-19,-29),(-8,-34),(4,-32)),((11,-24),(5,-19),(-4,-15)),((-11,-9),(-21,-11),(-26,-20)),fill=self.LIGHT,edge=None)
            shape((-28,5),((-16,10),(-12,29),(3,31)),((17,35),(25,28),(29,24)),((15,43),(-17,35),(-25,24)),((-29,20),(-32,9),(-28,5)),fill=self.SHADE,edge=None)
            # Tousled frontal hair locks and sideburns.
            if face.hair_style=='wild':
                poly([(-31,-23),(-24,-35),(-14,-40),(-17,-31),(-4,-44),(4,-34),(17,-40),(28,-29),(30,-20),(19,-26),(9,-24),(2,-16),(-4,-26),(-15,-20),(-25,-9)],self.HAIR,INK,1.5)
                line([(-25,-29),(-12,-34),(-16,-27)],self.HAIR_L,1.7);line([(1,-35),(5,-29),(1,-25)],self.HAIR_L,1.5)
            elif face.hair_style=='shaggy':
                shape((-33,-15),((-37,-37),(-17,-51),(1,-47)),
                      ((23,-52),(37,-33),(31,-12)),
                      ((22,-19),(19,-27),(14,-30)),
                      ((17,-18),(8,-10),(5,-8)),
                      ((5,-20),(-3,-25),(-10,-30)),
                      ((-7,-17),(-16,-10),(-19,1)),
                      ((-23,-13),(-27,-17),(-33,-15)),fill=self.HAIR,w=1.4)
                line([(-26,-29),(-16,-39),(-10,-34)],self.HAIR_L,2.)
                line([(3,-42),(12,-36),(12,-24)],self.HAIR_L,1.5)
            elif face.hair_style=='cropped':
                poly([(-31,-22),(-23,-34),(2,-39),(25,-32),(30,-21),
                      (17,-27),(8,-24),(-8,-28),(-21,-23)],self.HAIR,INK,1.4)
                line([(-19,-31),(-4,-34),(13,-31)],self.HAIR_L,1.3)
            elif face.hair_style=='mohawk':
                if view=='front':
                    poly([(-9,-35),(-12,-52),(-4,-49),(0,-60),(7,-50),(12,-53),(10,-35)],self.HAIR,INK,1.8)
                    line([(-4,-45),(0,-53),(3,-40)],self.HAIR_L,1.3)
                else:
                    poly([(-31,-23),(-33,-36),(-23,-50),(-16,-45),(-6,-59),(2,-47),
                          (12,-55),(19,-42),(23,-38),(11,-33),(-9,-34)],self.HAIR,INK,1.8)
                    line([(-22,-40),(-12,-47),(-4,-43),(9,-45)],self.HAIR_L,1.5)
            horn_at(1-back_index)
            if face.center_horn is not None:
                # Central horn sits in the median forehead plane, even in profile.
                x={'front':0.,'quarter':5.,'side':17.}[view]
                self.horn(shape,poly,line,x,-29.+{'crown':-6.,'temple':8.,'brow':0.}[face.center_horn.placement],-1 if view=='side' else 1,face.center_horn)
            for x,y,r,d in eyes:
                if face.eyes==1:
                    # One large eye with a continuous brow and rounded lid.
                    if expression=='closed':
                        line([(x-r,y),(x,y+3),(x+r,y)],INK,2.8)
                    else:
                        k=face.eye_scale
                        h=10*k
                        shape((x-r,y),((x-r*.67,y-.9*h),(x+r*.65,y-h),(x+r,y)),
                              ((x+r*.62,y+h),(x-r*.64,y+h),(x-r,y)),fill=EYE,w=1.5)
                        iris_rx=5.5*k*(.77 if view=='side' and face.skull=='domed' else 1.)
                        oval(x+1.5,y,iris_rx,7.0*k,GOLD,INK,.8)
                        oval(x+2.,y,2.5*k,5.2*k,PUPIL,None)
                        oval(x-.2,y-2.7,1.5*k,1.6*k,'#fff5d8',None)
                        brow_y=y-11*k+(2 if expression=='angry' else 0)
                        shape((x-r-3,brow_y+3),((x-r*.5,brow_y-8),(x+r*.5,brow_y-8),(x+r+3,brow_y+3)),
                              ((x+r*.45,brow_y-1),(x-r*.45,brow_y-1),(x-r-3,brow_y+3)),fill=self.SHADE if face.skull=='domed' else self.HAIR,w=1.1)
                        if face.skull=='domed':
                            line([(x-r*.78,brow_y),(x,brow_y-4),(x+r*.78,brow_y)],self.LIGHT,1.6)
                    continue
                if expression == 'closed': line([(x-r,y),(x,y+1),(x+r,y)],INK,2.3)
                else:
                    # Low brows, visible upper lids, restrained pupil size.
                    k=1.5 if expression=='angry' else 0.
                    poly([(x-r,y-4-d*2),(x+r,y-3+d*2),(x+r-1,y+2),(x+1,y+5),(x-r+2,y+3)],EYE,INK,1.1)
                    oval(x+(1.4 if view!='front' else 0),y+.1,2.9,3.8,GOLD,None)
                    oval(x+(1.7 if view!='front' else .2),y+.3,1.65,3.1,PUPIL,None)
                    oval(x-.3,y-1.2,.8,.9,'#fff5d8',None)
                    poly([(x-r-3,y-8-d*3),(x-2,y-11),(x+r+3,y-7+d*4+k),(x+r+1,y-3+d*2+k),(x-1,y-5),(x-r-3,y-5-d*2)],self.HAIR,INK,.9)
            nx,ny=nose
            nose_scale=face.nose_length
            def N(u,v):
                return nx+u*nose_scale,ny+v*(.9+.1*nose_scale)
            if face.nose_form=='hooked' and view=='front':
                # In front the bridge is centered, with the hook projecting
                # down rather than toward the creature's left cheek.
                shape(N(-6,-11),(N(-3,-15),N(3,-15),N(6,-11)),
                      (N(7,-3),N(12,3),N(11,9)),
                      (N(10,15),N(4,19),N(0,19)),
                      (N(-4,19),N(-10,15),N(-11,9)),
                      (N(-12,3),N(-7,-3),N(-6,-11)),fill=self.SKIN,w=1.3)
                line([N(-4,-9),N(-3,0),N(-1,10),N(2,14)],self.LIGHT,1.8)
                oval(*N(-6,11),2.6,1.7,self.SHADE,None)
                oval(*N(6,11),2.6,1.7,self.SHADE,None)
            elif face.nose_form=='hooked':
                # A long downturned nose with a defined bridge; the tip
                # projects further in profile, not just a stretched bulb.
                reach=17 if view=='front' else 25 if view=='quarter' else 29
                shape(N(-8,-10),(N(-4,-14),N(3,-12),N(6,-6)),
                      (N(9,-1),N(reach,-2),N(reach,9)),
                      (N(reach-1,16),N(reach-10,18),N(4,11)),
                      (N(-3,14),N(-11,9),N(-9,3)),
                      (N(-11,-2),N(-8,-4),N(-8,-10)),fill=self.SKIN,w=1.3)
                line([N(-4,-8),N(3,-5),N(reach-5,4),N(reach-4,8)],self.LIGHT,1.8)
                oval(*N(3,9),3.2,1.8,self.SHADE,None)
            elif face.nose_form=='flat':
                shape(N(-8,-7),(N(-3,-10),N(3,-10),N(7,-6)),
                      (N(13,-3),N(15,3),N(9,6)),
                      (N(3,9),N(-8,8),N(-12,5)),
                      (N(-15,0),N(-10,-3),N(-8,-7)),fill=self.SKIN,w=1.3)
                line([N(-6,-3),N(0,-5),N(7,-2)],self.LIGHT,2.)
                oval(*N(-5,4),3.0,1.5,self.SHADE,None)
                if view!='side':oval(*N(6,4),3.0,1.5,self.SHADE,None)
            else:
                shape(N(-8.0,-10.0),(N(-3.0,-14.0),N(3.0,-10.0),N(6.0,-5.0)),
                      (N(16.0,-2.0),N(14.0,8.0),N(6.0,9.0)),(N(0.0,12.0),N(-12.0,9.0),N(-11.0,3.0)),
                      (N(-12.0,-2.0),N(-9.0,-5.0),N(-8.0,-10.0)),fill=self.SKIN,w=1.3)
                line([N(-5.0,-5.0),N(-1.0,-7.0),N(6.0,-3.0)],self.LIGHT,2.)
                oval(*N(5,6),2.8,1.6,self.SHADE,None);oval(*N(-5,6),2.5,1.3,self.SHADE,None)
            mx,my,mw=mouth; gap=5 if expression in ('talk','angry') else 1.5
            shape((mx-mw*.7,my),((mx-5,my-3),(mx+5,my-3),(mx+mw*.7,my-1)),
                  ((mx+mw*.55,my+gap),(mx-mw*.45,my+gap),(mx-mw*.7,my)),fill=MOUTH,w=1.1)
            # Beard follows the chin, leaving the lower lip and tusk roots exposed.
            if face.beard:
                shape((mx-12,my+11),((mx-6,my+14),(mx-2,my+12),(mx,my+12)),
                      ((mx+5,my+13),(mx+9,my+12),(mx+12,my+10)),
                      ((mx+13,my+18),(mx+7,my+21),(mx+1,my+24)),
                      ((mx-4,my+21),(mx-10,my+19),(mx-12,my+11)),fill=self.HAIR,w=1.2)
            # Both tusks grow upward from the lower jaw. In profile only the
            # near tusk is exposed; the far one is occluded by the muzzle.
            tusks = [(-1,mx-mw*.54,my+3,1.)] if view=='side' else [
                (-1,mx-mw*.57,my+3,1.), (1,mx+mw*.57,my+3,.70 if view=='quarter' else 1.)]
            for d,x,y,k in tusks:
                if view=='side': identity=near_id
                elif view=='front': identity='right' if d<0 else 'left'
                else: identity=near_id if d<0 else far_id
                length=getattr(face,identity+'_tusk')
                if length==0: continue
                def T(u,v): return x+d*u*k,y+v*k*length
                shape(T(-4,2),(T(-6,-2),T(-2,-6),T(2,-11)),
                      (T(3,-14),T(4,-17),T(3,-19)),
                      (T(8,-14),T(9,-7),T(6,-1)),
                      (T(4,4),T(0,5),T(-4,2)),fill=self.TUSK,w=1.1)
                shape(T(3,2),(T(5,-3),T(7,-9),T(3,-19)),
                      (T(8,-14),T(9,-7),T(6,-1)),
                      (T(5,1),T(4,2),T(3,2)),fill=self.HORN_D,edge=None)
            line([(mx-5,my+8),(mx+2,my+9),(mx+7,my+8)],self.SHADE,1.2)
            line([(-25,5),(-19,12),(-19,16)],self.SHADE,1.3)
            if face.skull=='long_jawed':
                line([(mx-mw*.72,my+13),(mx-2,my+17),(mx+mw*.5,my+13)],self.SHADE,1.8)
            if face.surface=='weathered':
                for x,y,r in ((-23,4,2.8),(-20,11,1.8),(-13,15,1.4),(-25,-15,1.9)):
                    oval(x,y,r,r*.75,self.SHADE,None)
                    oval(x-.5,y-.6,r*.55,r*.38,self.LIGHT,None)
                if view=='front':
                    for x,y,r in ((22,10,2.5),(17,15,1.5)):
                        oval(x,y,r,r*.72,self.SHADE,None)
            # A little earring on each visible ear.
            for x,y,d in ears if self.spec.outfit.earrings else ():
                oval(x+d*7,y+9,4.8,5.7,ROPE,INK,1.3);oval(x+d*7,y+9,2.4,3.2,self.SHADE,None)


    def torso(self,c,view,opposite):
        with c.part('torso',(0,0),key=(view,opposite)):
            shape,poly,line,oval=scaled_local(c,(0,0),self.torso_width(view),self.spec.body.torso_height)
            w={'side':36,'quarter':47,'front':50}[view]
            f=8 if view=='side' else 4 if view=='quarter' else 0
            # An arched trunk keeps the shoulder root at the same authored
            # joint while raising and rounding the dorsal silhouette.
            if self.spec.body.torso_form=='arched' and view!='front':
                back=((-w-15,-71),(-w-14,-96),(-w+4,-100)) if view=='side' else ((-w-7,-68),(-w-7,-88),(-w+9,-89))
                shape((-w+6,17),((-w+1,5),(-w-1,-9),(-w-5,-28)),
                      ((-w-10,-43),(-w-10,-60),(-w-8,-65)),back,
                      ((-w+20,-105),(-6,-101),(13,-94)),
                      ((30,-89),(w+1,-75),(w+1,-57)),
                      ((w-2,-38),(w+7,-17),(w+5,3)),
                      ((w+2,23),(19,30),(-12,27)),
                      ((-24,25),(-w+7,24),(-w+6,17)),fill=self.SKIN,w=2.5)
                shape((-w-6,-58),((-w-4,-83),(-w+1,-91),(7,-90)),
                      ((18,-85),(19,-78),(13,-76)),
                      ((-4,-80),(-w+4,-69),(-w-6,-58)),fill=self.LIGHT,edge=None)
            elif self.spec.body.torso_form=='arched':
                # Front of a hunched body: the raised trapezius and shoulder
                # mass sit around a head that hangs in front of the chest.
                shape((-w-4,-74),((-w-5,-88),(-w+9,-100),(-22,-100)),
                      ((-14,-106),(14,-106),(23,-100)),
                      ((w-6,-100),(w+6,-88),(w+5,-73)),
                      ((w+9,-54),(w+6,-38),(w-2,-24)),
                      ((w+4,-8),(w+6,11),(w-1,23)),
                      ((12,32),(-15,31),(-w+2,21)),
                      ((-w-7,9),(-w+5,-12),(-w+2,-26)),
                      ((-w-8,-43),(-w-9,-60),(-w-4,-74)),fill=self.SKIN,w=2.5)
                shape((-w,-76),((-w+6,-90),(-26,-96),(-18,-96)),
                      ((-11,-86),(-19,-76),(-24,-70)),
                      ((-w+15,-66),(-w+5,-69),(-w,-76)),fill=self.LIGHT,edge=None)
                shape((18,-96),((w-12,-97),(w+2,-86),(w,-76)),
                      ((w-6,-68),(w-16,-66),(24,-70)),
                      ((17,-78),(16,-86),(18,-96)),fill=self.LIGHT,edge=None)
            elif self.spec.body.torso_form=='massive':
                shape((-w-5,-69),((-w-11,-53),(-w-5,-30),(-w+1,-15)),
                      ((-w+7,-1),(-w-1,16),(-w+5,23)),
                      ((-19,33),(19,32),(w+4,22)),
                      ((w+12,13),(w+11,-7),(w+7,-25)),
                      ((w+14,-42),(w+17,-59),(w+7,-73)),
                      ((w-2,-84),(23,-90),(15,-94)),
                      ((9,-102),(-14,-102),(-23,-93)),
                      ((-30,-83),(-w,-85),(-w-5,-69)),fill=self.SKIN,w=2.5)
                shape((-w-3,-65),((-w+8,-81),(-w*.31,-81),(f-5,-71)),
                      ((f+2,-61),(f-6,-48),(-w+10,-46)),
                      ((-w-1,-47),(-w-5,-55),(-w-3,-65)),fill=self.LIGHT,edge=None)
                if view!='side':
                    shape((f+6,-70),((f+22,-79),(w-2,-80),(w+3,-67)),
                          ((w+8,-50),(f+22,-43),(f+7,-49)),
                          ((f+1,-54),(f+2,-64),(f+6,-70)),fill=self.LIGHT,edge=None)
            else:
                shape((-w,-74),((-w-12,-63),(-w-8,-39),(-w+2,-19)),
                  ((-w+6,-8),(-w+1,6),(-w+6,17)),((-16,32),(22,30),(w+2,14)),
                  ((w+11,-7),(w+7,-28),(w+7,-44)),((w+12,-68),(w-1,-79),(24,-84)),
                  ((17,-87),(18,-94),(12,-99)),((0,-101),(-16,-101),(-19,-91)),
                  ((-23,-82),(-w+8,-82),(-w,-74)),fill=self.SKIN,w=2.5)
            if self.spec.body.torso_form=='barrel':
                shape((-w,-68),((-w+9,-78),(-18,-78),(f-5,-68)),((f-1,-56),(f-12,-45),(-w+15,-46)),
                  ((-w+4,-47),(-w+1,-55),(-w,-68)),fill=self.LIGHT,edge=None)
            if view!='side' and self.spec.body.torso_form=='barrel':
                shape((f+4,-69),((f+14,-77),(w-4,-78),(w+1,-61)),((w+2,-46),(f+17,-42),(f+6,-49)),((f+2,-55),(f+1,-62),(f+4,-69)),fill=self.LIGHT,edge=None)
            if view!='side':line([(f,-72),(f-1,-57),(f+1,-48)],self.SHADE,1.35)
            line([(-w+15,-43),(-w*.43,-40),(f-4,-44)],self.SHADE,1.35)
            if view!='side':line([(f+4,-44),(w*.47,-40),(w-7,-46)],self.SHADE,1.35)
            shape((-w+6,-29),((-w+9,-39),(w-11,-42),(w+3,-21)),((w+12,1),(w-7,13),(8,17)),
                  ((-18,19),(-w+10,9),(-w+6,-29)),fill=self.spec.skin.belly,edge=None)
            shape((-w+5,6),((-w+17,15),(w-11,19),(w+4,4)),((w+6,13),(w-2,25),(12,26)),
                  ((-10,27),(-w+12,24),(-w+5,6)),fill=self.SHADE,edge=None)
            oval(f+3,-6,2.7,1.9,self.SHADE,None)
            # The sash lies on the chest surface. The visible part of the
            # front wrap is clipped at the tangent meridian in profile, rather
            # than drawing the front-view diagonal over the side of the body.
            if self.spec.outfit.torso_cover=='tunic':
                self.tunic(shape,poly,line,w,f,view,opposite)
            if self.spec.outfit.sash_width:
                self.sash(shape,poly,line,view,opposite)
            # Prayer beads hang along a shallow catenary; the side views show
            # only the near arc. The cord is visible in the gaps.
            if view=='front':
                beads=[(math.cos(a)*33,-83+math.sin(a)*25) for a in (math.pi*i/10 for i in range(11))]
            elif view=='quarter':
                beads=[(4+math.cos(a)*30,-83+math.sin(a)*24) for a in (math.pi*i/9 for i in range(10))]
            else:
                beads=[(x,y) for x,y in ((-19,-83),(-10,-79),(0,-74),(10,-69),(20,-66),(29,-67),(35,-72))]
            if self.spec.outfit.beads: line(beads,WOOD_D,2.5)
            for x,y in beads if self.spec.outfit.beads else ():
                oval(x,y,5.5,5.7,WOOD,INK,1.1)
                oval(x-1.5,y-1.9,2.2,1.9,WOOD_L,None)
            if self.spec.outfit.mantle:
                forms.paint_mantle(self,(shape,poly,line,oval),w,view)
            if self.spec.body.limb_form == 'craggy':
                forms.paint_calluses(self,(shape,poly,line,oval),w,view)
            if self.spec.outfit.pendant:
                forms.paint_pendant(self,(shape,poly,line,oval),w,view)
            self.waistcloth(shape,poly,line,oval,w,f,view)


    def tunic(self,shape,poly,line,w,f,view,opposite):
        """A one-shoulder draped garment; coverage, not a narrow sash."""
        # The near shoulder changes with facing; the garment is on the
        # anatomical side selected by sash_side. Reflect in local coords.
        sign=(-1 if opposite else 1)*self.spec.outfit.sash_side
        def P(x,y): return (sign*x,y)
        def S(a,*segments,**kwargs):
            shape(P(*a),*(tuple(P(*p) for p in seg) for seg in segments),**kwargs)
        def L(pts,*args): line([P(*p) for p in pts],*args)
        # Profile shows the near shoulder panel, or the bare far shoulder
        # with the fold turning around the ribs.
        high=-81 if view!='side' or sign>0 else -59
        S((-w+3,-55),((-w+9,-52),(-w*.32,-47),(0,-58)),
          ((w*.37,-65),(w*.42,high+6),(w*.51,high)),
          ((w*.69,high-2),(w*.88,high+1),(w*.96,high+9)),
          ((w*.75,-46),(w*.91,-28),(w+3,-9)),
          ((w+7,6),(w-5,17),(w-2,23)),
          ((w*.48,29),(-w*.58,29),(-w+5,18)),
          ((-w+1,7),(-w+4,-31),(-w+3,-55)),fill=self.CLOTH,w=1.8)
        S((-w+7,-45),((-w+23,-41),(2,-38),(w*.60,-64)),
          ((w*.48,-44),(w*.17,-34),(-w*.22,-23)),
          ((-w*.59,-17),(-w+9,-25),(-w+7,-45)),fill=self.CLOTH_L,edge=None)
        S((-w+5,-11),((-w*.52,0),(w*.36,-1),(w*.85,-17)),
          ((w*.97,-6),(w*.84,14),(w-2,23)),
          ((w*.35,28),(-w*.62,27),(-w+5,18)),
          ((-w+2,8),(-w+5,-2),(-w+5,-11)),fill=self.CLOTH_D,edge=None)
        L([(-w+12,-47),(-w*.25,-44),(w*.22,-53),(w*.58,-70)],self.CLOTH_D,1.4)
        L([(w*.48,-58),(w*.35,-28),(w*.56,-8)],self.CLOTH_D,1.6)
        L([(-w*.50,-28),(-w*.42,-7),(-w*.52,12)],self.CLOTH_L,1.5)

    def sash(self,shape,poly,line,view,opposite):
        """Project a cloth band running diagonally around the convex torso."""
        yaw={'front':0.,'quarter':math.pi/4,'side':math.pi/2}[view]
        sign=(-1. if opposite else 1.) * self.spec.outfit.sash_side
        width=self.spec.outfit.sash_width
        limit=math.pi/2-yaw
        # On the far side the fabric disappears at the tangent of the torso.
        # The y-dependent radii follow the rib cage and rounded belly.
        def surface(t,offset):
            y=-79+86*t
            phi=sign*(-1.03+2.01*t)+offset*width
            phi=min(limit,max(-math.pi/2-yaw,phi))
            rx=47.-5.*t+4.*math.sin(math.pi*t)
            rz=28.+11.*math.sin(math.pi*t*.85)
            x=rx*math.sin(phi)*math.cos(yaw)+rz*math.cos(phi)*math.sin(yaw)
            return x,y
        def visible(t,lo,hi):
            a=sign*(-1.03+2.01*t)
            return a+lo*width<limit and a+hi*width>-math.pi/2-yaw
        ts=[i/80 for i in range(81)]
        # Only trace edges where cloth actually has visible width; otherwise
        # the collapsed back-facing strip would ink a stray line on the belly.
        ts=[t for t in ts if visible(t,-.24,.24)]
        left=[surface(t,-.24) for t in ts]
        right=[surface(t,.24) for t in ts]
        # Vanishing width at the tangent prevents fabric from floating beyond
        # the silhouette. The borders and stripe share this same projection.
        poly(left+right[::-1],self.PURPLE,INK,1.3)
        inner=[surface(t,-.15) for t in ts]
        poly(left+inner[::-1],self.spec.sash.dark,None)
        ht=[t for t in ts if visible(t,.13,.185)]
        hi=[surface(t,.13) for t in ht]
        hi2=[surface(t,.185) for t in ht]
        if len(hi)>1:poly(hi+hi2[::-1],self.PURPLE_L,None)


    def waistcloth(self,shape,poly,line,oval,w,f,view):
        # The pants seat overlaps the leg roots, but its lower edge is kept
        # inside the hide wrap. A softer hem avoids a row of little pennants.
        shape((-w+7,6),((-w+8,1),(w-7,1),(w+1,7)),
              ((w+7,18),(w+6,31),(w+1,40)),
              ((w-7,45),(10,43),(0,34)),((-12,43),(-w+4,44),(-w,34)),
              ((-w-4,23),(-w+1,12),(-w+7,6)),fill=self.CLOTH,w=1.9)
        l,r=-w+3,w+2
        style=self.spec.outfit.waist_style
        if style=='patchwork':
            forms.paint_patchwork(self,(shape,poly,line,oval),l,r,f,view)
        elif style=='tunic':
            shape((l,5),((l+19,13),(r-14,12),(r,5)),
                  ((r+4,18),(r+10,35),(r+8,48)),
                  ((r-5,53),(r-17,54),(r-25,51)),
                  ((-4,58),(l+13,55),(l-7,46)),
                  ((l-8,30),(l-4,17),(l,5)),fill=self.CLOTH,w=1.8)
            shape((l+1,19),((l+15,31),(r-15,27),(r+3,18)),
                  ((r+5,32),(r+8,43),(r+8,48)),
                  ((r-8,54),(l+12,56),(l-7,46)),
                  ((l-6,39),(l-4,29),(l+1,19)),fill=self.CLOTH_D,edge=None)
            for u in (.15,.39,.69,.85):
                x=l+(r-l)*u
                line([(x,13),(x-3,30),(x+2,46)],self.CLOTH_L,1.4)
            line([(l-2,45),(l+16,50),(r-13,50),(r+3,46)],self.CLOTH_L,1.7)
        elif style=='ragged':
            # Rough hanging hide, with asymmetrical longer flap and seams.
            shape((l,5),((l+14,12),(r-10,12),(r,6)),
                  ((r+5,17),(r+3,29),(r+5,35)),
                  ((r-4,35),(r-9,39),(r-15,34)),
                  ((r-20,43),(r-22,46),(r-27,48)),
                  ((r-34,40),(r-39,45),(r-46,47)),
                  ((l+19,48),(l+14,38),(l+11,41)),
                  ((l+7,35),(l-6,37),(l-5,28)),
                  ((l-5,17),(l-2,9),(l,5)),fill=self.TIGER,w=1.8)
            line([(l+9,15),(l+15,28),(l+11,36)],self.TIGER_D,2.)
            line([(r-12,15),(r-18,28),(r-20,40)],self.TIGER_D,1.7)
            for x,y in ((l+9,22),(l+14,27),(r-9,24),(r-14,29)):
                line([(x-2,y+1),(x+2,y-1)],self.TIGER_L,1.4)
        elif style=='apron':
            # Leather apron panel over the trousers, without the fur hem.
            x=f; a=max(l,x-27); b=min(r,x+26)
            shape((a,5),((a+13,10),(b-12,10),(b,5)),
                  ((b+2,19),(b-1,35),(b+1,49)),
                  ((b-17,52),(a+11,52),(a-3,47)),
                  ((a-2,33),(a-4,20),(a,5)),fill=self.TIGER,w=1.8)
            line([(a+4,14),(a+3,31),(a+3,45),(b-4,47)],self.TIGER_L,1.4)
            line([(b-6,12),(b-8,31),(b-6,43)],self.TIGER_D,1.7)
        else:
            # A continuous curved skin, broad enough to show its actual weight.
            # Its asymmetrical hem follows the wrap; the fur edge is not a fringe
            # of disconnected triangles.
            shape((l,8),((l+17,12),(r-15,10),(r,6)),
                  ((r+5,14),(r+7,23),(r+5,29)),
                  ((r-3,34),(r-8,29),(r-13,37)),
                  ((r-24,43),(r-30,42),(r-35,46)),
                  ((r-45,43),(l+20,42),(l+13,35)),
                  ((l+6,37),(l,29),(l-5,29)),
                  ((l-6,20),(l-3,13),(l,8)),fill=self.TIGER,w=1.8)
            shape((l-2,20),((l+12,28),(f-12,32),(f+3,33)),
                  ((r-16,32),(r-3,27),(r+5,23)),
                  ((r+6,27),(r+5,29),(r+5,29)),
                  ((r-3,34),(r-8,29),(r-13,37)),
                  ((r-24,43),(r-30,42),(r-35,46)),
                  ((r-45,43),(l+20,42),(l+13,35)),
                  ((l+6,37),(l,29),(l-5,29)),
                  ((l-5,25),(l-4,22),(l-2,20)),fill=self.TIGER_D,edge=None)
            # Curved, tapered stripes: broad roots hidden beneath the rope.
            for t in self.spec.outfit.stripe_positions:
                x=l+(r-l)*t
                k=.74 if view=='side' else 1.
                shape((x-5*k,11),((x+2*k,13),(x+8*k,12),(x+7*k,17)),
                      ((x+5*k,24),(x-3*k,29),(x-8*k,31)),
                      ((x-3*k,24),(x+1*k,18),(x-5*k,11)),fill=STRIPE,edge=None)
        # Belt centerline and each twist use the same curve. Rope is a single
        # material band, not a flat yellow bar with floating diagonal marks.
        def center(t):
            return l+(r-l)*t, 6+6.5*math.sin(math.pi*t)-1.5*t
        belt=[center(i/36) for i in range(37)]
        if self.spec.outfit.belt=='leather':
            line(belt,INK,14.);line(belt,WOOD_D,11.)
            line([(x,y-3.4) for x,y in belt],WOOD_L,1.6)
            kx=f+10 if view=='side' else f
            ky=center((kx-l)/(r-l))[1]
            poly([(kx-7,ky-7),(kx+7,ky-7),(kx+7,ky+7),(kx-7,ky+7)],IRON,INK,1.2)
            poly([(kx-4,ky-4),(kx+4,ky-4),(kx+4,ky+4),(kx-4,ky+4)],WOOD_D,INK,.8)
            line([(kx-5,ky),(kx+4,ky)],IRON_L,1.3)
            return
        line(belt,INK,11.6);line(belt,ROPE,8.8)
        line([(x,y+2.6) for x,y in belt],ROPE_D,2.5)
        line([(x,y-2.7) for x,y in belt],ROPE_L,1.7)
        for i in range(1,19 if view!='side' else 13):
            t=i/(19 if view!='side' else 13);x,y=center(t)
            line([(x-2.5,y-3.2),(x+.5,y-.2),(x+2.5,y+3.1)],ROPE_D,1.0)
        if self.spec.outfit.belt=='plain_rope':
            x,y=center(.55)
            oval(x,y+1,6.5,5.8,ROPE,INK,1.1,angle=-25)
            line([(x-3,y-1),(x+1,y-3),(x+4,y+1)],ROPE_L,1.4)
            line([(x+3,y+5),(x+8,y+15)],ROPE,4.)
            return
        # A compact loop knot and paired, tapered tassels hang from the rope.
        kx=f if view!='side' else f+14
        ky=center((kx-l)/(r-l))[1]
        for d in (-1,1):
            oval(kx+d*7,ky+1,8.2,5.2,ROPE,INK,1.2,angle=d*23)
            line([(kx+d*4,ky-2),(kx+d*10,ky),(kx+d*12,ky+2)],ROPE_L,1.4)
            line([(kx+d*2,ky+4),(kx+d*5,ky+13),(kx+d*8,ky+19)],INK,6.3)
            line([(kx+d*2,ky+4),(kx+d*5,ky+13),(kx+d*8,ky+19)],ROPE,4.6)
            x=kx+d*8;y=ky+17
            shape((x-3,y),((x-2,y-2),(x+2,y-2),(x+3,y)),
                  ((x+3,y+4),(x+6,y+9),(x+5,y+12)),
                  ((x+2,y+13),(x-3,y+13),(x-5,y+11)),
                  ((x-4,y+6),(x-3,y+3),(x-3,y)),fill=ROPE,w=1.)
            line([(x-3,y+1),(x+3,y+1)],ROPE_D,1.8)
            for u in (-2,0,2):line([(x+u,y+3),(x+u*1.7,y+10)],ROPE_D,.85)
        oval(kx,ky+2,5.8,5.2,ROPE,INK,1.1,angle=-25)
        line([(kx-3,ky),(kx+1,ky-1),(kx+3,ky+2)],ROPE_L,1.4)


    def wrapped(self,c,name,at,angle,wide,narrow,length):
        with c.part(name,at,key=(wide,narrow,length),degrees=angle):
            shape,poly,line,oval=local(c,at)
            poly([(-wide,-length),(wide,-length),(narrow,1),(-narrow,1)],WRAP,INK,1.4)
            poly([(wide*.40,-length),(wide,-length),(narrow,1),(narrow*.39,1)],WRAP_D,None)
            for y in (-length*.82,-length*.58,-length*.34,-length*.10):
                r=wide+(narrow-wide)*(1+y/length)
                line([(-r+1,y+1),(r-1,y-2)],WRAP_D,1.4)
                line([(-r+2,y-1),(r*.25,y-3)],WRAP_L,1.1)


    def foot(self,c,name,ankle,view,far,lift,tip):
        with c.part(name,ankle,key=(view,far),degrees=-c.pitch+tip-min(12,lift)):
            shape,poly,line,oval=scaled_local(c,ankle,self.spec.body.foot_width,1.)
            s=self.SKIN if not far else self.FAR
            if self.spec.outfit.barefoot:
                if self.spec.body.foot_form!='standard':
                    forms.paint_bare_foot(self,(shape,poly,line,oval),view,far)
                    return
                if view=='front':
                    shape((-14,-8),((-19,-4),(-19,4),(-17,8)),
                          ((-12,12),(12,12),(17,8)),((19,4),(18,-4),(14,-8)),
                          ((7,-12),(-7,-12),(-14,-8)),fill=s,w=1.8)
                    for x in (-10,-4,3,10):line([(x,3),(x,9)],self.SHADE,1.1)
                    line([(-10,-5),(0,-7),(11,-4)],self.LIGHT,1.7)
                else:
                    toe=23 if view=='quarter' else 30
                    shape((-13,-8),((-16,-2),(-18,4),(-17,7)),
                          ((-10,12),(toe,12),(toe+2,7)),((toe+6,1),(toe-3,-2),(9,-5)),
                          ((5,-10),(-5,-13),(-13,-8)),fill=s,w=1.8)
                    for y in (1,4,7):line([(toe-7,y-1),(toe,y)],self.SHADE,1.1)
                    line([(-10,-4),(-1,-6),(15,0)],self.LIGHT,1.7)
                return
            if view=='front':
                shape((-14,-8),((-18,-4),(-19,4),(-17,8)),
                      ((-12,12),(12,12),(17,8)),((19,4),(18,-4),(14,-8)),
                      ((7,-12),(-7,-12),(-14,-8)),fill=ROPE_D,w=1.7)
                shape((-13,-8),((-16,-4),(-17,3),(-15,5)),
                      ((-9,8),(9,8),(15,5)),((17,3),(16,-4),(13,-8)),
                      ((5,-11),(-5,-11),(-13,-8)),fill=s,w=1.3)
                for x in (-9,-3,3,9):line([(x,2),(x,6)],self.SHADE,1.)
                line([(-15,7),(-7,9),(7,9),(15,7)],ROPE_L,1.6)
                line([(-14,4),(0,-4),(14,4)],INK,4.2)
                line([(-14,4),(0,-4),(14,4)],ROPE,2.8)
                return
            w=13; toe=23 if view=='quarter' else 30
            shape((-w,-8),((-w-2,-1),(-w-5,4),(-w-4,7)),((-w-4,11),(toe,11),(toe+2,7)),
                  ((toe+6,1),(toe-3,-2),(9,-5)),((5,-10),(-5,-13),(-w,-8)),fill=ROPE_D,w=1.8)
            shape((-w,-8),((-w-2,-2),(-w-1,3),(-w,5)),((-3,8),(toe-2,8),(toe+1,4)),
                  ((toe+4,-2),(toe-6,-6),(8,-8)),((4,-12),(-6,-13),(-w,-8)),fill=s,w=1.5)
            for y in (0,3,5):line([(toe-7,y-1),(toe,y)],self.SHADE,.9)
            line([(-w-3,8),(toe+1,8)],ROPE_L,1.6)
            # The straps form a V over the instep and join the sole.
            line([(-w,4),(3,-4),(toe*.74,4)],INK,4.2);line([(-w,4),(3,-4),(toe*.74,4)],ROPE,2.8)
            line([(-w,-3),(-3,-5),(9,-2)],ROPE_L,2.3)


    def club(self,c,placement):
        with c.part(placement.name,placement.at,key=self.spec.equipment):
            shape,poly,line,oval=local(c,placement.at)
            if self.spec.equipment=='stone_club':
                forms.paint_stone_club((shape,poly,line,oval),handle_radius=HANDLE_RADIUS)
                return
            # Grip centered on the handgen contact point; the shaft grows away from it.
            r=HANDLE_RADIUS
            shape((-23,-r),((-27,-r*.8),(-27,r*.8),(-23,r)),((3,r),(11,r),(23,8)),
                  ((46,13),(79,17),(99,17)),((110,15),(110,-15),(99,-17)),
                  ((72,-17),(42,-12),(23,-8)),((11,-r),(3,-r),(-23,-r)),fill=WOOD,w=2.3)
            shape((24,-5),((54,-12),(84,-14),(99,-12)),((105,-8),(104,-4),(100,-3)),((73,-5),(42,-3),(24,-5)),fill=WOOD_L,edge=None)
            shape((22,5),((51,6),(80,10),(104,9)),((104,14),(101,17),(96,16)),((66,15),(39,11),(22,5)),fill=WOOD_D,edge=None)
            for x in (-20,-14,-8,-2,4,10):line([(x,-r),(x+3,r)],WRAP_D,1.8)
            for x,r in ((20,9),(99,17)):
                poly([(x-3,-r),(x+3,-r),(x+3,r),(x-3,r)],IRON,INK,1.4)
                line([(x-1,-r+2),(x-1,r-2)],IRON_L,1.4)
            for x,r in ((34,10),(52,13),(72,15),(89,16)) if self.spec.equipment=='kanabo' else ():
                for d in (-1,1):
                    poly([(x-4,d*(r-2)),(x,d*(r+6)),(x+5,d*(r-2))],IRON,INK,1.1)
                    line([(x-3,d*(r-1)),(x,d*(r+4))],IRON_L,1.)
                poly([(x-4,-3),(x, -7),(x+5,-3),(x,3)],IRON,INK,1.)
                line([(x-3,-3),(x,-6),(x+2,-4)],IRON_L,1.)
            oval(-24,0,4,6,IRON,INK,1.4)


    def hand_geometry(self,mirrored,weapon):
        return grip_geometry(self.spec.body.hand_breadth, self.HAND_SCALE, mirrored, weapon,self.spec.body.finger_length,self.spec.motion.relaxed_curl)


    def arm_joints(self,shoulder,goal,view,far,weapon):
        """Choose the anatomical elbow branch in the canonical rightward view."""
        if view=='side':
            # For a forward grip the elbow stays below and behind the wrist.
            # Use the same rearward elbow branch for the relaxed arm.
            bend=-1
        else:
            # In front/quarter views the positive-x arm bends out to the right.
            bend=1 if shoulder[0]>0 else -1
        return two_bone_ik_points(shoulder,goal,*self.ARMS,bend=bend,extension_margin=.2)


    def limb_segment(self,c,name,a,b,ra,rb,color,light,far,kind,*,bulk):
        if self.spec.body.limb_form == 'smooth':
            bone(c,name,a,b,ra,rb,color,light,INK,bulk=bulk,
                 cap=kind in ('forearm','calf'),overlap=.66 if kind in ('forearm','calf') else .28)
        else:
            forms.paint_muscle_segment(self,c,name,a,b,ra,rb,color,light,far,kind,bulk)

    def weapon_arm_joints(self, shoulder, elbow, wrist, palm_angle, *, elbow_sign=None):
        """Fit a fixed-length arm to the authored grip, not a backwards wrist.

        For a given forearm direction the nearest admissible elbow lies on
        the shoulder circle. Search only the small physiological wrist cone;
        prefer the original wrist trajectory and an uncrossed elbow. When an
        anatomical elbow sign is supplied, the final fit must preserve it;
        a wrist-compatible solution on the opposite branch is not admissible.
        """
        def turn(a,b): return (a-b+180.)%360.-180.
        def correct_branch(e,w):
            return (elbow_sign is None or elbow_sign * turn(
                direction_degrees(e,w),direction_degrees(shoulder,e)) >= -1e-8)
        fore=direction_degrees(elbow,wrist)
        limit=40.
        if abs(turn(fore,palm_angle))<=limit and correct_branch(elbow,wrist):
            return elbow,wrist
        upper_len,lower_len=self.ARMS
        def candidate(delta, constrain=False):
            fore_angle=palm_angle+delta
            a=math.radians(fore_angle)
            dx,dy=lower_len*math.cos(a),lower_len*math.sin(a)
            ex,ey=wrist[0]-dx-shoulder[0],wrist[1]-dy-shoulder[1]
            length=math.hypot(ex,ey)
            if length<1e-6:
                ex,ey=elbow[0]-shoulder[0],elbow[1]-shoulder[1]
                length=math.hypot(ex,ey)
            upper=math.degrees(math.atan2(ey,ex))
            def at_angle(u):
                r=math.radians(u)
                e=(shoulder[0]+upper_len*math.cos(r),shoulder[1]+upper_len*math.sin(r))
                w=(e[0]+dx,e[1]+dy)
                fold=abs(turn(fore_angle,u))
                cost=math.dist(w,wrist)**2+.16*math.dist(e,elbow)**2+max(0.,fold-145.)**2
                return cost,e,w
            if not constrain:
                return at_angle(upper)
            # For this forearm direction, the upper arm may only lie on the
            # anatomical side. Include the closest admissible upper angle
            # and the arc endpoints. A small flex avoids a locked elbow when
            # the target can only be approached from the extension boundary.
            flex=-elbow_sign*turn(upper,fore_angle)
            angles=[fore_angle-elbow_sign*f for f in (5.,145.)]
            if 5. <= flex <= 145.:
                angles.append(upper)
            return min((at_angle(u) for u in angles),key=lambda v:v[0])
        # Keep the ordinary fit exactly when it already respects the hinge.
        _,e,w=min((candidate(d) for d in range(-40,41,2)),key=lambda v:v[0])
        if not correct_branch(e,w):
            # The target and fixed grip angle cannot both be reached on the
            # original branch. Move the wrist as little as practical while
            # enforcing both the wrist cone and the elbow's signed flexion.
            _,e,w=min((candidate(d,True) for d in range(-40,41,2)),key=lambda v:v[0])
        return e,w

    def overhead_weapon_pose(self, shoulder, rest_goal, rest_angle, far, anim, t):
        """Wind up over the head, swing from the shoulder, and settle to carry.

        The ordinary carry IK supplies the exact endpoint poses. Between them
        author the upper arm and signed elbow angle together, with the hand
        following the forearm. Angles are in the right-facing body frame:
        +90 points down, -90 points up. The club exits the thumb side at -90
        degrees to the palm. Do not interpolate wrapped absolute angles.
        """
        e,w=self.arm_joints(shoulder,rest_goal,'side',far,True)
        e,w=self.weapon_arm_joints(shoulder,e,w,rest_angle+90.,elbow_sign=-1)
        if (anim=='windup' and t==0.) or (anim=='attack_side' and t==1.):
            return e,w,rest_angle+90.
        def signed(a):return (a+180.)%360.-180.
        u=direction_degrees(shoulder,e)
        f=direction_degrees(e,w)
        rest=(u,signed(f-u),signed(rest_angle+90.-f))
        # The hand travels above and behind the head, not down behind the
        # shoulder. The elbow leads the first part of the downward swing.
        prep=(5.,-20.,0.)
        cock=(-125.,60.,0.)
        launch=(-50.,45.,10.)
        a0,a1,a2=self.spec.motion.strike_angles
        def strike(a,bend,wrist):return (a+90.-bend-wrist,bend,wrist)
        impact=strike(a0,25.,40.)
        through=strike(min(a1,5.),18.,38.)
        finish=strike(min(a2,10.),12.,26.)
        if anim=='windup':
            keys=[(0.,rest),(.30,prep),(.72,cock),(1.,cock)]
        else:
            keys=[(0.,cock),(.055,launch),(.105,impact),(.20,through),
                  (.42,finish),(.58,finish),(.78,(65.,-18.,10.)),(1.,rest)]
        upper,bend,wrist=(track(t,[(k,v[i]) for k,v in keys]) for i in range(3))
        # The far shoulder projects farther forward and down when the
        # torso leans into a strike. Lift its follow-through slightly so
        # the club clears the floor in both facing directions.
        if far and anim=='attack_side':
            upper-=track(t,[(0.,0.),(.105,0.),(.20,8.),(.42,12.),(.58,8.),(.78,0.),(1.,0.)])
        if anim=='attack_side' and self.spec.motion.strike_lift:
            lift=math.degrees(math.asin(min(1.,self.spec.motion.strike_lift/sum(self.ARMS))))
            upper-=lift*track(t,[(0.,0.),(.105,1.),(.20,1.),(.42,.70),(1.,0.)])
        fore=upper+bend
        def extend(p,length,a):
            a=math.radians(a)
            return p[0]+length*math.cos(a),p[1]+length*math.sin(a)
        desired_e=extend(shoulder,self.ARMS[0],upper)
        desired_w=extend(desired_e,self.ARMS[1],fore)
        palm=fore+wrist
        # The authored tracks describe the accepted club path. Reflect the
        # elbow to its anatomical branch when needed, then constrain the
        # final grip fit as well: that fit must never undo the branch choice.
        if bend > 0.:
            desired_e,desired_w=two_bone_ik_points(
                shoulder,desired_w,*self.ARMS,bend=-1,extension_margin=.2)
        e,w=self.weapon_arm_joints(shoulder,desired_e,desired_w,palm,elbow_sign=-1)
        return e,w,palm

    def arm(self,c,identity,shoulder,goal,view,far,opposite,weapon,club_angle,*,joint_pose=None):
        label=identity+'_arm'
        # Outward elbows in the front, rearward elbows in profile.
        elbow,wrist=(self.arm_joints(shoulder,goal,view,far,weapon)
                     if joint_pose is None else joint_pose[:2])
        fore_angle=direction_degrees(elbow,wrist)
        # From his right side we see the back of his right hand and the palm
        # side of his left hand. The hand model is mirrored to get this.
        mirrored=(identity=='left') == opposite
        geo,contact=self.hand_geometry(mirrored,weapon)
        # The club head exits the index/thumb end of a hammer grip. Keep
        # handed orientation stable within a view, including sampled variants.
        head_side=-1
        if weapon:
            if view!='side':
                head_side=-1 if shoulder[0]<0 else 1
            if self.spec.carry=='trailing':head_side=-head_side
            palm_angle=club_angle-90.*head_side
            if joint_pose is None:
                # The overhead attack must begin/end at its ordinary carry.
                # Use the same anatomical hinge in those side-view poses.
                elbow_sign=-1 if view=='side' and self.spec.carry!='trailing' else None
                elbow,wrist=self.weapon_arm_joints(shoulder,elbow,wrist,palm_angle,
                                                   elbow_sign=elbow_sign)
            else:
                elbow,wrist,palm_angle=joint_pose
            fore_angle=direction_degrees(elbow,wrist)
            # The camera's projected thumb is on the head side of the handle.
            roll=12. if (mirrored==(head_side==1)) else 168.
        else:
            palm_angle=fore_angle
            roll=150. if not far else 25.
            if view=='front':roll=145. if identity=='right' else 215.
        camera=HG.Camera(c.center,0,roll,scale=self.HAND_SCALE)
        # Fit the forearm and cuff to the projected heel of the same hand
        # model, rather than using an unrelated species-scaled wrist radius.
        rcam=math.radians(roll+camera.pitch)
        heel=self.HAND_SCALE*(.95*geo.spec.palm_half_width*abs(math.cos(rcam))+
                              .5*geo.spec.palm_depth*abs(math.sin(rcam)))
        base,light=(self.FAR,self.FAR_L) if far else (self.SKIN,self.LIGHT)
        b=self.spec.body
        r=b.arm_bulk*b.upper_arm_bulk
        lower=b.arm_bulk*b.forearm_bulk
        elbow_bulk=(r+lower)/2
        wrist_radius=min(10.2*lower,heel)
        self.limb_segment(c,label+'_lower',elbow,wrist,15.5*elbow_bulk,wrist_radius,base,light,far,'forearm',bulk=1.25*max(1.,b.forearm_bulk**.45))
        self.limb_segment(c,label+'_upper',shoulder,elbow,21.5*r,15.5*elbow_bulk,base,light,far,'upper_arm',bulk=1.36)
        # Rounded deltoid fills the shoulder root; it follows the upper bone.
        angle=direction_degrees(shoulder,elbow)-90
        if b.limb_form == 'smooth' or self.spec.outfit.mantle:
            with c.part(label+'_deltoid',shoulder,key=far,degrees=angle):
                shape,poly,line,oval=scaled_local(c,shoulder,r,r)
                if b.limb_form == 'smooth':
                    shape((-17,15),((-23,3),(-18,-12),(-6,-15)),((9,-19),(20,-9),(20,5)),
                      ((19,13),(13,20),(7,22)),((-4,25),(-14,22),(-17,15)),fill=base,edge=None)
                    shape((-15,8),((-18,-1),(-10,-11),(0,-11)),((6,-11),(11,-8),(12,-4)),
                      ((5,-6),(-2,-4),(-7,4)),((-9,8),(-12,10),(-15,8)),fill=light,edge=None)
                if self.spec.outfit.mantle:
                    forms.paint_fur_cap(self,(shape,poly,line,oval))
        if self.spec.outfit.wraps:
            self.wrapped(c,label+'_wrap',wrist,fore_angle-90,15.*lower,wrist_radius,23.*b.arm_length*b.forearm_length)
        hand=c.bind(label+'_hand',wrist,degrees=palm_angle,parent=label+'_lower')
        if weapon:
            offset=HG.Camera((0.,0.),0,roll,scale=self.HAND_SCALE).project(contact)
            self.club(c,c.attach('kanabo',hand.name,offset=offset,degrees=90.*head_side))
        with c.part(hand.name,hand.at,key=(identity,far,view,opposite,weapon,head_side)):
            if not c.cached:
                # Keep the weapon as an independent part. At the handgen's
                # depth-sorted held-object step, clear only the narrow shaft
                # footprint; subsequently drawn fingers occlude the shaft.
                def shaft(layer,marks,ss):
                    x,y=camera.project(contact)
                    ImageDraw.Draw(layer).rectangle((round((x-HANDLE_RADIUS+.3)*ss),0,round((x+HANDLE_RADIUS-.3)*ss),layer.height),fill=(0,0,0,0))
                drawing=HG.paint_hand(geo,camera,c.local_size,self.FAR_HAND_STYLE if far else self.HAND_STYLE,c.s,
                    wrist='none',between=shaft if weapon else None,held_at=contact if weapon else None)
                c.local.image.alpha_composite(drawing.image)


    def leg(self,c,identity,hip,goal,view,far,lift,tip):
        """``tip`` is the angle of the foot in the world (positive: heel up)."""
        label=identity+'_leg'
        knee,ankle=two_bone_ik_points(hip,goal,*self.LEGS,bend=(-1 if identity=='right' else 1) if view=='front' else 1,extension_margin=.15)
        b=self.spec.body
        r=b.leg_bulk*b.calf_bulk
        upper=b.leg_bulk*b.thigh_bulk
        knee_bulk=(r+upper)/2
        self.limb_segment(c,label+'_lower',knee,ankle,16.*knee_bulk,11.2*r,self.FAR if far else self.SKIN,self.FAR_L if far else self.LIGHT,far,'calf',bulk=1.16)
        thigh_color=(self.FAR if far else self.SKIN) if self.spec.outfit.bare_thighs else (self.CLOTH_D if far else self.CLOTH)
        thigh_light=(self.FAR_L if far else self.LIGHT) if self.spec.outfit.bare_thighs else self.CLOTH_L
        if self.spec.outfit.bare_thighs:
            self.limb_segment(c,label+'_upper',hip,knee,23.*upper,16.*knee_bulk,thigh_color,thigh_light,far,'thigh',bulk=1.25)
        else:
            bone(c,label+'_upper',hip,knee,23.*upper,16.*knee_bulk,thigh_color,thigh_light,INK,bulk=1.25,overlap=.28)
        if self.spec.outfit.wraps:
            self.wrapped(c,label+'_wrap',ankle,direction_degrees(knee,ankle)-90,15.*r,12.*r,25.*self.spec.body.leg_length)
        self.foot(c,label+'_foot',ankle,view,far,lift,tip)


    def rest_arm(self,view,j,shoulder_x,weapon):
        """Canonical grip goal and angle, independent of the carried item.

        The existing attack contract starts from this stance and recovers
        to it. The held part remains attached to the handgen grip socket.
        """
        if view=='side':
            if not weapon:
                if j==0 and self.spec.equipment!='none' and self.spec.carry!='trailing':
                    # Show the far hand past the chest in the ready pose.
                    return (47.,-9.+self.spec.motion.hang,-63.)
                return (-27 if j else 18,self.spec.motion.hang,-63.)
            return {'raised':(31,-15,-63.),'shoulder':(24,-61,-151.),
                    'low':(19,0,22.),'ready':(39,-21,-19.),'trailing':(-19,-2,-206.)}[self.spec.carry]
        gx,gy=shoulder_x*1.5,1
        a=-115. if view=='front' else -125.
        if not weapon:return gx,gy+self.spec.motion.hang,a
        # A carry is authored on the negative-X side; reflect its direction
        # for the opposite visible arm, not its anatomical handedness.
        def angle(a):return a if shoulder_x<0 else (180.-a+180.)%360.-180.
        if self.spec.carry=='raised':return shoulder_x*1.35,-21,angle(a)
        if self.spec.carry=='shoulder':return shoulder_x*1.25,-60,angle(-145.)
        if self.spec.carry=='low':return shoulder_x*1.12,0,angle(22.)
        if self.spec.carry=='trailing':return shoulder_x*1.20,-4,angle(146.)
        return shoulder_x*1.45,-24,angle(-19.)

    def pose_scene(self,view,anim,t,opposite=False):
        cyc=math.tau*t
        gait=self.WALK if anim=='walk' else self.RUN if anim=='run' else None
        load=track(t,[(0,0),(.72,1),(1,1)]) if anim=='windup' else 0.
        strike=track(t,[(0,0),(.105,1),(.20,1),(.42,.70),(1,0)]) if anim=='attack_side' else 0.
        hurt=math.sin(math.pi*t) if anim=='hit' else 0.
        notice=math.sin(math.pi*t*.8) if anim=='notice' else 0.
        # He staggers, his knees give way, and then he falls on his front.
        # He gets up the same way, from the floor to his knees to his feet.
        dying=anim in ('death','death_idle','getup');fall_t=1. if anim=='death_idle' else 1.-t if anim=='getup' else t
        thrown=track(t,[(0,.5),(.45,1),(1,1)]) if anim=='launch' else 0.
        kneel=track(fall_t,[(0,0),(.12,0),(.42,1),(1,1)]) if dying else 0.
        dead=track(fall_t,[(0,0),(.44,0),(.68,1),(.76,.95),(.84,1),(1,1)]) if dying else 0.
        pitch=(9 if anim=='run' else 3 if gait else 0)-10*load+17*strike-16*hurt+83*dead
        # Thrown, his hips lead and his limbs point back at the blow.
        pitch-=(38+6*t)*thrown
        if dying:pitch+=track(fall_t,[(0,0),(.12,-15),(.42,10),(.68,0),(1,0)])
        if anim=='attack_side':pitch=track(t,[(0,-10),(.105,17),(.20,20),(.42,23),(1,0)])
        if view=='side':pitch+=self.spec.body.stoop*(1.-dead)
        else:pitch=0.
        # The body is lowest just after a foot lands.
        bob=(1.7*self.spec.motion.bob*math.cos(2*cyc-1.25) if gait else 1.0*math.sin(cyc))+7*load+6*strike
        LL=self.spec.body.leg_length
        bob+=40*LL*kneel+(96*LL-66*LL+9)*dead-24*thrown
        if anim=='attack_side':bob=track(t,[(0,7),(.105,6),(.20,6),(1,0)])
        unarmed_strike = self.spec.unarmed_strike
        if unarmed_strike == 'low_punch':
            if anim == 'windup':
                bob += 16 * load
            elif anim == 'attack_side':
                bob += track(t, [(0,16),(.22,31),(.36,31),(.62,22),(1,0)])
                pitch += track(t, [(0,0),(.22,10),(.36,10),(.62,5),(1,0)])
        elif unarmed_strike == 'rake':
            if anim == 'windup':
                bob += 7 * load
            elif anim == 'attack_side':
                bob += track(t, [(0,7),(.26,11),(.42,11),(1,0)])
                pitch -= track(t, [(0,0),(.26,12),(.42,10),(1,0)])
        c=BruteScene(self,(self.ORIGIN[0],self.ORIGIN[1]+bob),pitch)
        near,far=('left','right') if opposite else ('right','left')
        if view=='front':near,far='right','left'
        if view=='side':hips=[(9,7),(-13,8)];shoulders=[(22,-72),(-15,-73)];feet=[(16,96),(-18,96)]
        elif view=='quarter':hips=[(21,8),(-23,8)];shoulders=[(36,-73),(-39,-72)];feet=[(32,96),(-31,96)]
        else:hips=[(24,8),(-24,8)];shoulders=[(45,-73),(-45,-73)];feet=[(34,96),(-34,96)]
        body=self.spec.body
        width=self.torso_width(view)
        hips=[(x*width,y*body.torso_height) for x,y in hips]
        shoulder_rise=-8. if body.torso_form=='arched' and view=='front' else -3. if body.torso_form=='arched' and view=='quarter' else 0.
        shoulders=[(x*width,(y+shoulder_rise)*body.torso_height) for x,y in shoulders]
        if view == 'side' and anim == 'attack_side' and self.spec.motion.strike_turn:
            turn = self.spec.motion.strike_turn * track(t, [(0,0),(.105,1),(.42,1),(.75,0),(1,0)])
            shoulders = [(x * (1 - turn), y) for x, y in shoulders]
        feet=[(x*width*body.stance_width,y*body.leg_length) for x,y in feet]
        ids=(far,near)
        def draw_leg(j):
            x,y=feet[j]; lift=0.
            if gait:
                dx,lift=gait.foot_offset(t,j*.5);x+=dx;y-=lift
            # The shins lie back along the floor as he kneels and falls.
            x-=(50 if j else 34)*LL*kneel+(38 if j else 48)*LL*dead
            y-=5*kneel
            x+=(74 if j else 92)*LL*thrown;y-=(54 if j else 74)*LL*thrown
            x,y=rot((x,y-bob),-pitch)
            self.leg(c,ids[j],hips[j],(x,y),view,j==0 and view!='front',lift,64*kneel+18*dead)
        def draw_arm(j):
            identity=ids[j];action_arm=identity==self.spec.weapon_hand;weapon=action_arm and self.spec.equipment!='none';sx,sy=shoulders[j]
            gx,gy,a=self.rest_arm(view,j,sx/width,weapon)
            rest_x,rest_y,rest_angle=gx,gy,a
            if (view=='side' and weapon and self.spec.carry!='trailing'
                    and anim in ('windup','attack_side')):
                reach=sum(self.ARMS)/80.
                rest_goal=(sx+(gx*width-sx)*reach,
                           sy+(gy-sy/body.torso_height)*reach)
                pose=self.overhead_weapon_pose((sx,sy),rest_goal,a,j==0,anim,t)
                self.arm(c,identity,(sx,sy),rest_goal,view,j==0,opposite,True,a,joint_pose=pose)
                return
            if view=='side':
                # Each arm swings against the leg on its side.
                if gait and not weapon:gx-=18*self.spec.motion.swing*math.cos(cyc+j*math.pi)
                if (not action_arm and self.spec.equipment!='none'
                        and self.spec.carry!='trailing' and anim in ('windup','attack_side')):
                    # The free arm counterbalances the club while remaining
                    # attached to its actual shoulder and anatomical depth.
                    brace_x=sx/width+36.
                    brace_y=-35.
                    if anim=='windup':
                        gx=track(t,[(0.,rest_x),(.40,brace_x-5.),(.72,brace_x),(1.,brace_x)])
                        gy=track(t,[(0.,rest_y),(.40,-22.),(.72,brace_y),(1.,brace_y)])
                    else:
                        gx=track(t,[(0.,brace_x),(.105,brace_x+8.),(.20,brace_x+10.),
                                    (.42,brace_x+5.),(.60,brace_x),(.85,rest_x),(1.,rest_x)])
                        gy=track(t,[(0.,brace_y),(.105,-42.),(.20,-39.),(.42,-30.),
                                    (.60,-26.),(.85,rest_y),(1.,rest_y)])
                if action_arm and weapon:
                    if anim=='windup':
                        gx=rest_x+(-27-rest_x)*load;gy=rest_y+(-96-rest_y)*load
                    elif anim=='attack_side':
                        gx=track(t,[(0,-27),(.055,31),(.105,71),(.20,67),(.42,45),(1,rest_x)])
                        gy=track(t,[(0,-96),(.055,-106),(.105,-44),(.20,-27),(.42,-21),(1,rest_y)])
                    else:gx+=4*math.sin(cyc) if gait else 0
                # An empty hand cocks behind the body, then drives forward.
                if action_arm and not weapon:
                    if anim=='windup':
                        gx=rest_x+(-25-rest_x)*load;gy=-44*load
                    elif anim=='attack_side':
                        gx=track(t,[(0,-25),(.105,76),(.20,67),(1,rest_x)])
                        gy=track(t,[(0,-44),(.105,-52),(.20,-38),(1,rest_y)])
                        if unarmed_strike == 'low_punch':
                            gx = track(t, [(0,-25),(.16,58),(.30,77),(.44,70),(1,rest_x)])
                            gy = track(t, [(0,-44),(.16,-16),(.30,-5),(.44,-4),(1,rest_y)])
                        elif unarmed_strike == 'rake':
                            gx = track(t, [(0,-25),(.16,40),(.29,81),(.43,71),(.64,25),(1,rest_x)])
                            gy = track(t, [(0,-44),(.16,-48),(.29,-30),(.43,-22),(.64,-14),(1,rest_y)])
                            contact = track(t, [(0,0),(.12,0),(.29,1),(.43,1),(.64,0),(1,0)])
                            gy += (8 if j == 1 else -12) * contact
                elif unarmed_strike == 'rake' and not action_arm:
                    if anim == 'windup':
                        gx += 12 * load
                        gy -= 20 * load
                    elif anim == 'attack_side':
                        gx += track(t, [(0,12),(.32,-17),(.58,-13),(1,0)])
                        gy += track(t, [(0,-20),(.32,-8),(.58,-5),(1,0)])
            gx*=width
            base_sy=sy/body.torso_height
            arm_reach=sum(self.ARMS)/80.
            gy=sy+(gy-base_sy)*arm_reach
            gx=sx+(gx-sx)*arm_reach
            gx-=9*hurt
            gx+=(44 if j else 56)*thrown;gy-=(50 if j else 66)*thrown
            if anim=='talk' and not weapon:
                gx+=12*math.sin(cyc);gy-=14*max(0,math.sin(cyc))
            if anim=='windup':a=rest_angle+(-149-rest_angle)*load
            elif anim=='attack_side':
                a0,a1,a2=self.spec.motion.strike_angles
                a=track(t,[(0,-149),(.055,-82),(.105,a0),(.20,a1),(.42,a2),(1,rest_angle)])
                if weapon:
                    gy-=self.spec.motion.strike_lift*strike
            if dying:
                # The arms go loose. One hand lands past the head, and the
                # other lands beside the chest. A held club lies on the floor.
                gx+=track(fall_t,[(0,0),(.12,20),(.42,8),(1,0)])
                gy+=track(fall_t,[(0,0),(.12,-22),(.42,4),(1,0)])
                sx_w,_=rot((sx,sy),pitch)
                land=rot((sx_w+(.66 if j else -.30)*sum(self.ARMS),96*LL-2-bob),-pitch)
                gx+=(land[0]-gx)*dead;gy+=(land[1]-gy)*dead
                a+=((4.-pitch-a+180.)%360.-180.)*dead
            self.arm(c,identity,(sx,sy),(gx,gy),view,j==0 and view!='front',opposite,weapon,a)
        draw_leg(0);draw_leg(1)
        if view!='front':draw_arm(0)
        self.torso(c,view,opposite)
        # In oblique views j=1 is viewer-near, independent of anatomical
        # identity or which hand holds the weapon. In a frontal view there
        # is no near arm; let the armed arm cross the face when necessary.
        foreground = (1 if view != 'front' else
                      ids.index(self.spec.weapon_hand) if self.spec.equipment != 'none' else None)
        if view=='front' and foreground!=0:draw_arm(0)
        if foreground!=1:draw_arm(1)
        expression='closed' if hurt>.5 or dead>.5 or thrown>0 or (anim=='idle' and .7<t<.87) else 'angry' if load>.3 or strike>.3 else 'talk' if anim=='talk' and math.sin(cyc*2)>0 else 'neutral'
        self.head(c,((5 if view=='side' else 2 if view=='quarter' else 0)*width + body.head_forward*(1. if view=='side' else .7 if view=='quarter' else 0.),-107*body.torso_height+body.head_drop),view,-5*notice+6*strike-10*hurt+track(fall_t,[(0,0),(.12,-12),(.42,16),(.68,-24),(1,-18)])*dying,expression,opposite)
        if foreground is not None:draw_arm(foreground)
        return c,1. if dying else 0.

    def paint(self,view,anim,t,opposite=False):
        c,dead=self.pose_scene(view,anim,t,opposite)
        return finish(c,self.GROUND,dead)

    def render_frame(self,row,i,n):
        opposite=row.endswith('~mirrored');anim=row.removesuffix('~mirrored')
        if anim=='turnaround':
            j=4-i if opposite else i
            if j==2:return self.paint('front','idle',0.)
            other=j<2;view='quarter' if j in (1,3) else 'side'
            im=self.paint(view,'idle',0.,other)
            return rigdoc.mirrored_canvas(im) if other else im
        if anim == 'club_drop' or anim in UNARMED_STRIKE_ROWS:
            startup = self.spec.club_startup_frames if anim == 'club_drop' else UNARMED_STRIKE_ROWS[anim][0]
            if i<startup:
                anim,n='windup',startup
            else:
                anim,i,n='attack_side',i-startup,n-startup
        im=self.paint('side',anim,phase(i,n,anim in LOOPS),opposite)
        return rigdoc.mirrored_canvas(im) if opposite else im


    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={a:a for a,_,_ in self.BASE_ROWS},mirror_of=self.MIRROR_OF,
            pose_bodies='authored',sits_on_ground=True,parts=True,frame_transform_out=transform,
            track_parents=self.parents,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,out_dir,
            tween_rows=self.TWEENS,track_parents=self.parents,require_parts=True,
            gait_cycle_px={r+m:g.stride/g.stance for r,g in (('walk',self.WALK),('run',self.RUN)) for m in ('','~mirrored')})
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
