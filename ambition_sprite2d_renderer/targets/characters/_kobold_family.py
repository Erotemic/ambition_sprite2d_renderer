"""Small draconic bipeds with shared anatomy, civilian equipment and wings.

The cloth, scales, limbs, jaw, horns, tail and equipment use local part
rasters. All variants share the gait, geometry and attachment hierarchy;
weapons and actor policy are authored per variant, not engine behavior.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring.common_draw import cartoon
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, direction_degrees, frame_phase, rotate_point as rot, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...core.curves import bezier
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

FRAME_SIZE = (300, 210)
CX, GROUND = 150., 187.
BODY_BOX = (128, 63, 172, 188)
STANCE = .64
TAIL_LENGTHS = (20., 19., 17., 14., 11.)
TAIL_RADII = (9., 8., 6., 4.6, 2.8, 1.)
BASE_ROWS = [('idle', 12, 120), ('walk', 16, 80), ('run', 16, 55),
             ('talk', 8, 100), ('notice', 6, 90), ('crouch', 6, 90),
             ('windup', 8, 75), ('attack_side', 12, 60), ('jump', 8, 70),
             ('fall', 8, 85), ('land', 6, 65), ('hit', 6, 75),
             ('death', 12, 90), ('death_idle', 1, 200), ('turnaround', 5, 90)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'crouch', 'fall', 'death_idle', 'fly', 'fly_idle', 'work', 'trade'}


@dataclass(frozen=True)
class KoboldSpec:
    name: str
    display: str
    ink: str
    skin: str
    light: str
    shade: str
    far: str
    far_light: str
    belly: str
    belly_dark: str
    horn: str
    horn_dark: str
    eye: str
    cloth: str
    cloth_light: str
    armed: bool = False
    role: str = ''
    tool: str = ''
    winged: bool = False

    @property
    def equipment(self):
        return 'spear' if self.armed else self.tool


COMMON = KoboldSpec('kobold', 'Kobold', '#33292b', '#b26e45', '#db9e64', '#845036',
                    '#80503b', '#aa7852', '#e3bf86', '#b28d5f', '#eee0b9', '#a98d6e',
                    '#ffc85e', '#496e70', '#78a5a0')
SPEAR = KoboldSpec('kobold_spearman', 'Kobold Spearman', '#303030', '#817d50', '#b2aa70',
                   '#5e6342', '#585c3c', '#929069', '#dfc79b', '#aa9467', '#e8d9b7',
                   '#9d8c6f', '#f6b957', '#713f42', '#ad655b', True)

MINER = replace(COMMON, name='kobold_miner', display='Kobold Miner', role='miner',
                tool='pickaxe', skin='#a87958', light='#d6a57a', shade='#7b523f',
                far='#7b5645', far_light='#af8567', cloth='#695747', cloth_light='#ad9271')
MERCHANT = replace(COMMON, name='kobold_merchant', display='Kobold Merchant', role='merchant',
                   tool='ledger', skin='#bb9956', light='#e1bf7a', shade='#88673d',
                   far='#8a6d44', far_light='#b89b64', cloth='#49685e', cloth_light='#83ad91')
SHAMAN = replace(COMMON, name='kobold_shaman', display='Kobold Shaman', role='shaman',
                 tool='staff', skin='#726f89', light='#a9a2bc', shade='#4c4b66',
                 far='#505168', far_light='#8b87a4', belly='#c4b7a4', belly_dark='#968b85',
                 cloth='#654e77', cloth_light='#a48ab9', eye='#efd087')
INVENTOR = replace(COMMON, name='kobold_inventor', display='Kobold Inventor', role='inventor',
                   tool='wrench', skin='#798c73', light='#adc39a', shade='#51684f',
                   far='#566953', far_light='#8d9e80', cloth='#435a70', cloth_light='#7798ae')
WINGED = replace(COMMON, name='kobold_winged', display='Winged Kobold', role='winged',
                 winged=True, skin='#a65a51', light='#d98e76', shade='#743d40',
                 far='#754145', far_light='#b17b6c', belly='#e1b68e', belly_dark='#ac856d',
                 cloth='#535875', cloth_light='#888daf')
ROLE_ROWS = {'miner': [('work', 12, 85)], 'merchant': [('trade', 8, 115)],
             'shaman': [('brain_windup', 8, 65), ('cast', 12, 70)], 'inventor': [('work', 12, 85)],
             'winged': [('fly_idle', 16, 65), ('fly', 16, 55), ('brain_windup', 10, 50),
                        ('talon_rake', 16, 50)]}
ROLE_DESCRIPTIONS = {
    'miner': ' A fitted leather mining cap with a lamp, heavy apron and hand-carried pickaxe.',
    'merchant': ' A layered wool vest, brass clasps, travel pack and ledger.',
    'shaman': ' A woven mantle, tooth necklace and a forked crystal staff.',
    'inventor': ' Brass goggles, a tool apron and a hand-held open-ended wrench.',
    'winged': ' Paired batlike wings attach at the shoulder blades and fold at the wrists.',
}


def shape(c, points, color, edge=None, width=1.6):
    c.spline_polygon(points, color, edge, width, steps=8)


def line(c, points, color, width=1.1):
    c.spline_line(points, color, width, steps=8)


class KoboldArt:
    FRAME_SIZE, GROUND, BODY_BOX = FRAME_SIZE, GROUND, BODY_BOX

    def __init__(self, spec):
        self.p = spec
        self.TARGET_NAME = spec.name
        self.base_rows = list(BASE_ROWS) + ROLE_ROWS.get(spec.role, [])
        self.mirror_of = {a+'~mirrored': a for a, _, _ in self.base_rows if a != 'turnaround'}
        self.ROWS = self.base_rows + [(a+'~mirrored', n, ms) for a, n, ms in self.base_rows if a != 'turnaround']
        self.TWEENS = [a for a, _, _ in self.ROWS if self.mirror_of.get(a, a) in {'idle','walk','run','talk','fall','windup','attack_side','fly','fly_idle','work','trade','cast'}]
        traits = ['fantasy', 'kobold', 'draconic', 'humanoid'] + (['spearman'] if spec.armed else ([spec.role] if spec.role else []))
        self.ACTOR_METADATA = {
            'actor': {'character_id': spec.name, 'display_name': spec.display},
            'body': {'body_plan': 'HumanoidBiped', 'body_kind': 'Standard', 'mass_class': 'Light',
                     'locomotion_hint': 'Walk', 'traits': traits},
            'capabilities': {'traversal': {'walk': True, 'jump': True, **({'fly': True} if spec.winged else {})}, 'interactions': {'talk': True}},
            'actions': {'default_preset': 'peaceful'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'tags': traits,
            'animation_bindings': {k: {'animation': a, 'events': []} for k,a in [
                ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
                ('locomotion.turnaround','turnaround'), ('locomotion.jump','jump'), ('locomotion.fall','fall'),
                ('action.melee.primary','attack_side'), ('interaction.talk','talk'),
                ('combat.hurt','hit'), ('combat.death','death')]},
            'authoring_description': 'Small draconic humanoid with a blunt muzzle, short paired horns, clawed hands and feet, and a long tapering tail.' + (' Carries a stone-headed spear and paired leather shoulder guards.' if spec.armed else ' Wears simple cloth and a leather belt.') + ROLE_DESCRIPTIONS.get(spec.role, ''),
            'gameplay_description': 'Locomotion, dialogue and role-specific poses are authored. Faction, behavior and damage are game-owned.',
        }

        if spec.winged:
            self.ACTOR_METADATA['animation_bindings']['locomotion.fly'] = {'animation': 'fly', 'events': []}

    def scutes(self, c, pts, size=2.4):
        p=self.p
        for x,y in pts:
            line(c,[(x-size,y-1),(x,y+size*.5),(x+size,y-1)],p.shade,.85)
            line(c,[(x-size*.7,y-1.6),(x,y-2.2),(x+size*.6,y-1.4)],p.light,.6)

    def tail(self,c,root,pitch,view,w,dead):
        p=self.p
        if view=='front':
            angles=(160,186,213,240,268)
            lengths=tuple(L*.66 for L in TAIL_LENGTHS)
        elif view=='quarter':
            angles=(160,177,196,218,238)
            lengths=tuple(L*.83 for L in TAIL_LENGTHS)
        else:
            angles=(165,174,190,213,230)
            lengths=TAIL_LENGTHS
        pts=[root]
        for j,(L,a) in enumerate(zip(lengths,angles)):
            d=a+pitch*.25+7*math.sin(w-j*.65)+dead*(4-6*j)
            pts.append(add(pts[-1],rot((L,0),d)))
        for j in reversed(range(len(lengths))):
            L=lengths[j];r0,r1=TAIL_RADII[j:j+2]
            parent='torso' if j==0 else f'tail_{j-1}'
            with c.part(f'tail_{j}',at=pts[j],degrees=direction_degrees(pts[j],pts[j+1]),parent=parent,key=('tail',j,view)):
                # In the left-pointing tail's frame, positive y is dorsal.
                e=min(3.,r0*.7); f=min(3.,r1*.7)
                top=[(-e,r0*.6),(0,r0),(L*.5,(r0+r1)*.5),(L,r1),(L+f,r1*.65)]
                bottom=[(-e,-r0*.6),(0,-r0),(L*.5,-(r0+r1)*.5),(L,-r1),(L+f,-r1*.65)]
                c.poly(top+bottom[::-1],p.skin,None)
                c.poly(top+[(L+f,r1*.13),(L,r1*.4),(L*.5,(r0+r1)*.23),(0,r0*.42),(-e,r0*.25)],p.light,None)
                c.poly(bottom+[(L+f,-r1*.25),(L,-r1*.4),(L*.5,-(r0+r1)*.23),(0,-r0*.4),(-e,-r0*.25)],p.belly,None)
                c.line(top[1:4],p.ink,1.25);c.line(bottom[1:4],p.ink,1.25)
                if j<3:
                    c.poly([(L*.2,r0*.8),(L*.38,r0+4),(L*.62,r0*.7)],p.horn_dark,p.ink,.9)
                if j==len(lengths)-1:
                    c.line([top[-2],(L+f,0),bottom[-2]],p.ink,1.1)

    def torso(self,c,root,pitch,view):
        p=self.p;f=view=='front';q=view=='quarter'
        with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
            outline=([(-11,12),(-17,3),(-18,-19),(-16,-28),(-8,-36),(7,-36),
                      (16,-28),(18,-19),(17,3),(11,12)] if f else
                     [(-13,11),(-16,-2),(-17,-20),(-12,-31),(-3,-37),(10,-34),
                      (17,-25),(19,-14),(14,0),(15,9),(3,14)])
            shape(c,outline,p.skin,p.ink,1.8)
            if f:
                vent=[(-10,-31),(-13,-14),(-10,2),(0,8),(10,2),(13,-14),(10,-31),(0,-35)]
            else:
                vent=[(3,-32),(13,-27),(17,-17),(10,2),(4,8),(-3,2),(-2,-15)]
            shape(c,vent,p.belly,None)
            for y in (-26,-18,-10,-2):
                line(c,[(-9 if f else 2,y),(0 if f else 7,y+2),(9 if f else 13,y-1)],p.belly_dark,1.1)
            self.scutes(c,[(-10,-24),(-11,-15),(-10,-7)] + ([(10,-24),(11,-15)] if f else []))
            # A small leather belt and a cloth wrap, separate from the skin.
            pts=[(-16,0),(-11,2),(1,3),(15,0),(18,14),(8,20),(1,16),(-9,20),(-19,14)]
            shape(c,pts,p.cloth,p.ink,1.5)
            shape(c,[(-11,5),(-4,7),(-6,17),(-12,16)],p.cloth_light,None)
            line(c,[(6,6),(8,10),(7,16)],p.ink,.9)
            shape(c,[(-16,-2),(-1,0),(15,-2),(16,4),(0,6),(-17,4)],'#634739',p.ink,1.2)
            bx=0 if f else 9
            c.poly([(bx-3.5,-1),(bx+3.5,-1),(bx+3.5,5),(bx-3.5,5)],'#c5a064',p.ink,1.)
            c.poly([(bx-1.8,.4),(bx+1.8,.4),(bx+1.8,3.5),(bx-1.8,3.5)],'#634739',None)
            self.clothing(c,view)
            if p.armed:
                # Diagonal harness, with stitched leather guarding the shoulder.
                c.poly([(-13,-30),(-8,-33),(13,-3),(8,0)],'#78503c',p.ink,1.1)
                line(c,[(-10,-29),(-3,-17),(5,-7)],'#bf9566',1.)
                for x,y in ((-8,-24),(-3,-17),(3,-9)):
                    c.disk((x,y),1.1,'#d7b17b',None)

    def clothing(self,c,view):
        """Role-specific garments over the common anatomical torso."""
        p=self.p; f=view=='front'; role=p.role
        if role in ('miner','inventor'):
            # Split leather apron and crossed straps. Leave scale margins visible.
            x=0 if f else 4
            for sign in (-1,1):
                c.poly([(x+sign*9,-34),(x+sign*12,-31),(x+sign*5,-16),
                        (x+sign*2,-17)],'#70523e',p.ink,.8)
            shape(c,[(x-10,-20),(x+10,-20),(x+11,1),(x+14,18),
                     (x+2,23),(x-3,19),(x-13,22),(x-12,1)],p.cloth,p.ink,1.25)
            line(c,[(x-8,-18),(x-9,-4),(x-8,13),(x-10,18)],p.cloth_light,1.05)
            c.poly([(x-9,3),(x+9,3),(x+8,13),(x-7,14)],p.shade,p.ink,.9)
            line(c,[(x-8,4),(x,5),(x+8,4)],p.cloth_light,.85)
            for j in (-6,6):c.disk((x+j,-17),1.4,'#c5ab7b',p.ink,.6)
            if role=='inventor':
                c.poly([(x-3,4),(x-2,-4),(x,-4),(x+1,5)],'#a4abb0',p.ink,.6)
                c.poly([(x+4,5),(x+5,-2),(x+7,-1),(x+6,5)],'#d6a35b',p.ink,.6)
        elif role=='merchant':
            # Open wool vest with its lapels and a row of brass fasteners.
            x=0 if f else 4
            for sign in (-1,1):
                shape(c,[(x+sign*3,-35),(x+sign*12,-32),(x+sign*16,-18),
                         (x+sign*12,0),(x+sign*13,12),(x+sign*3,10),
                         (x+sign*5,-7),(x+sign*4,-23)],p.cloth,p.ink,1.2)
                line(c,[(x+sign*4,-32),(x+sign*8,-25),(x+sign*5,-12),
                        (x+sign*4,7)],p.cloth_light,1.2)
            for y in (-12,-5,2):c.disk((x+5,y),1.6,'#d2ac62',p.ink,.6)
            shape(c,[(x-13,0),(x-6,2),(x-6,13),(x-12,16),(x-18,10),(x-17,3)],'#8c633f',p.ink,1.1)
            c.disk((x-12,4),1.5,'#d4ad6b',p.ink,.65)
        elif role=='shaman':
            # Short mantle, handwoven border and suspended bone ornaments.
            x=0 if f else 3
            shape(c,[(-16,-31),(-9,-36),(8,-36),(17,-29),(21,-18),
                     (10,-21),(4,-14),(-4,-20),(-13,-16),(-20,-23)],p.cloth,p.ink,1.4)
            line(c,[(-18,-24),(-13,-20),(-4,-24),(4,-18),(10,-25),(19,-21)],p.cloth_light,1.5)
            line(c,[(x-11,-31),(x,-22),(x+10,-31)],'#ad895a',1.55)
            for j in (-6,0,6):
                y=-23-abs(j)*.43
                c.poly([(x+j-2,y),(x+j+2,y),(x+j,y+7)],p.horn,p.ink,.8)
            c.disk((x,-18),2.2,'#62b2a8',p.ink,.8)

    def back_gear(self,c,at,pitch,view):
        p=self.p
        if p.role not in ('merchant','inventor','miner') or view=='front':
            return
        with c.part('pack',at=at,degrees=pitch,parent='torso',key=('pack',view)):
            if p.role=='merchant':
                shape(c,[(-5,-17),(-17,-19),(-25,-12),(-25,8),(-20,19),(-6,18),(3,11),(2,-11)],'#a58251',p.ink,1.4)
                shape(c,[(-23,-12),(-13,-15),(-3,-10),(-7,1),(-20,2)],'#c6a473',p.ink,1.0)
                c.poly([(-17,-12),(-13,-12),(-13,16),(-17,17)],'#76563d',p.ink,.7)
                c.disk((-15,3),1.7,'#dec184',p.ink,.6)
            else:
                shape(c,[(-5,-11),(-17,-13),(-22,-6),(-21,9),(-16,13),(-4,12),(1,4)],'#78624a',p.ink,1.2)
                line(c,[(-18,-6),(-13,-9),(-5,-7)],'#b9a17b',1.2)
                c.poly([(-19,-6),(-16,-6),(-16,10),(-19,10)],'#4f4438',None)
                c.disk((-17,-1),1.6,'#baa26e',p.ink,.65)

    def headgear(self,c,at,d,view):
        p=self.p; f=view=='front';q=view=='quarter'
        if p.role not in ('miner','inventor','shaman'):
            return
        with c.part('headgear',at=at,degrees=d,parent='head',key=('headgear',view)):
            if p.role=='miner':
                # Skull cap fitted between the horns; lamp faces the muzzle.
                shape(c,[(-17,-12),(-16,-19),(-8,-24),(7,-24),(16,-18),(18,-12),
                         (9,-10),(-2,-11),(-12,-9)],'#a27b45',p.ink,1.25)
                line(c,[(-14,-17),(-6,-21),(5,-21),(13,-17)],'#d9b775',1.4)
                c.poly([(-17,-14),(15,-14),(18,-10),(-15,-10)],'#674d37',p.ink,.8)
                x=0 if f else 11
                c.oval((x,-15),5.1,5.2,'#7d6845',p.ink,1.2)
                c.oval((x+.4,-15),3.1,3.3,'#f7de96',p.ink,.7)
                c.disk((x-.5,-16),1.0,'#fff6cc',None)
            elif p.role=='inventor':
                # Goggles sit above the eyes rather than obscuring expression.
                line(c,[(-17,-14),(0,-18),(16,-14)],'#664c39',3.3)
                xs=(-8,8) if f or q else (0,12)
                for x in xs:
                    y=-17 if x==xs[0] or f else -15
                    c.oval((x,y),5.8,4.6,'#c7a461',p.ink,1.1)
                    c.oval((x,y),3.9,3.0,'#406576',p.ink,.8)
                    line(c,[(x-2,y+1),(x+1,y-2)],'#b4e1e2',1.05)
            else:
                line(c,[(-16,-14),(0,-18),(16,-13)],p.cloth,3.3)
                x=0 if f else 3
                c.poly([(x,-20),(x+3,-16),(x,-11),(x-3,-16)],'#72c1ae',p.ink,.8)
                c.disk((x,-17),1.0,'#def3cf',None)

    def held_tool(self,c,at,d,parent):
        p=self.p; tool=p.equipment
        if tool=='spear':
            self.spear(c,at,d,parent)
            return
        with c.part(tool,at=at,degrees=d,parent=parent,key=('tool',tool)):
            if tool in ('pickaxe','staff'):
                lo,hi=(-27,26) if tool=='pickaxe' else (-43,34)
                c.poly([(lo,-2.4),(hi,-2.4),(hi,2.4),(lo,2.4)],'#8d6846',p.ink,1.1)
                c.line([(lo+2,-1),(hi-1,-1)],'#cfac75',.95)
                for x in range(hi-9,hi+1,3):c.line([(x,-3),(x+1,3)],'#dbc38d',1.1)
                if tool=='pickaxe':
                    shape(c,[(hi-3,-5),(hi+2,-16),(hi-5,-28),(hi+7,-18),
                             (hi+9,-4),(hi+9,6),(hi+3,20),(hi-5,25),
                             (hi,10),(hi-3,4)],'#929ba2',p.ink,1.2)
                    line(c,[(hi+3,-18),(hi+6,-6),(hi+4,12)],'#d0d8d7',1.3)
                else:
                    for sign in (-1,1):
                        line(c,[(hi-2,0),(hi+5,8*sign),(hi+17,9*sign),(hi+21,5*sign)],p.ink,4.1)
                        line(c,[(hi-2,0),(hi+5,8*sign),(hi+17,9*sign),(hi+21,5*sign)],'#bd9157',2.5)
                    c.poly([(hi+5,0),(hi+14,-6),(hi+22,0),(hi+14,6)],'#6ec5b7',p.ink,1.1)
                    c.poly([(hi+5,0),(hi+14,-6),(hi+14,0)],'#d3eed0',None)
                    c.poly([(hi+14,0),(hi+22,0),(hi+14,6)],'#348b8d',None)
            elif tool=='ledger':
                c.poly([(-12,-11),(14,-11),(14,12),(-12,12)],'#72533c',p.ink,1.3)
                c.poly([(-8,-9),(12,-9),(12,9),(-8,9)],'#e4d1a1',p.ink,.9)
                c.poly([(-12,-12),(-7,-12),(-7,11),(-12,11)],'#a57c4e',p.ink,.8)
                for y in (-5,-1,3,7):c.line([(-4,y),(9,y)],'#968362',.8)
                c.line([(5,1),(5,11)],'#865452',1.3)
            elif tool=='wrench':
                shape(c,[(-15,-3),(10,-3),(15,-8),(23,-9),(19,-3),(19,3),
                         (23,9),(15,8),(10,3),(-15,3)],'#909d9e',p.ink,1.3)
                c.line([(-13,-1),(10,-1),(15,-5)],'#cdd8d5',1.1)
                c.disk((-12,0),1.6,'#626f72',None)

    def wings(self,c,B,pitch,view,row,w,dead,opposite):
        """Two fixed-length wing bones and a separate membrane fan per wrist."""
        p=self.p; f=view=='front'
        flying=row in ('fly','fly_idle','brain_windup','windup','talon_rake')
        for near in (False,True):
            name=('near' if near!=opposite else 'far')+'_wing'
            side=1 if f and near else -1
            shadow=not near and not f
            skin=p.far if shadow else p.skin; lit=p.far_light if shadow else p.light
            membrane='#8b665e' if shadow else '#c38c7d'; shade='#72545c' if shadow else '#9f6a66'
            shoulder=B(((11 if near else -11),-28) if f else (-10 if near else 0,-29))
            # Side view wings overlap at different angles; front view spreads symmetrically.
            elevation=(42+30*math.sin(w)) if flying else 52+4*math.sin(w)
            if dead:elevation=5.
            d1=pitch+(-elevation if side>0 else 180.+elevation)
            if not f and not near:d1+=13.
            d2=d1+side*((-24+22*math.sin(w+.65)) if flying else 72.)
            elbow=add(shoulder,rot((19.,0),d1));wrist=add(elbow,rot((21.,0),d2))
            # A triangular inner web follows the shoulder, elbow and wrist.
            span = math.dist(shoulder, wrist)
            chord = direction_degrees(shoulder, wrist)
            # Bone endpoints are exact; the inner membrane is bucketed in shape only.
            k=round((d2-d1)/5)*5
            L=math.hypot(19+21*math.cos(math.radians(k)),21*math.sin(math.radians(k)))
            elbow_local=rot((19.,0),-math.degrees(math.atan2(21*math.sin(math.radians(k)),19+21*math.cos(math.radians(k)))))
            with c.part(name+'_web',at=shoulder,degrees=chord-90,scale_y=span/L,parent='torso',key=('wing_web',k,shadow)):
                ex,ey=-elbow_local[1],elbow_local[0]
                shape(c,[(0,0),(ex,ey),(0,L),(-8*side,L*.64),(-15*side,L*.25)],membrane,p.ink,1.1)
            limb_segment(c,name+'_upper',shoulder,elbow,3.6,2.7,skin,lit,p.ink,parent='torso')
            limb_segment(c,name+'_lower',elbow,wrist,2.7,1.9,skin,lit,p.ink,parent=name+'_upper')
            fan_angle=pitch+((-10-27*math.sin(w)) if side>0 else (190+27*math.sin(w))) if flying else d2+side*40
            with c.part(name+'_fan',at=wrist,degrees=fan_angle,scale_y=(1. if flying else .68),parent=name+'_lower',key=('wing_fan',shadow,side)):
                # The side determines membrane handedness without changing the root.
                def P(x,y):return x,y*side
                tips=[P(39,-9),P(45,17),P(30,33),P(9,40)]
                outline=[(0,0),P(4,-7),tips[0]]
                for a,b in zip(tips,tips[1:]):
                    outline.extend(bezier(a,(a[0]*.53,a[1]*.53),(b[0]*.63,b[1]*.63),b,n=12)[1:])
                outline.extend([P(-5,16),(0,0)])
                c.poly(outline,membrane,p.ink,1.5)
                for a,b in zip(tips,tips[1:]):
                    c.poly([(0,0),(a[0]*.78,a[1]*.78),((a[0]+b[0])*.29,(a[1]+b[1])*.29),(b[0]*.75,b[1]*.75)],shade,None)
                for a in tips:
                    c.line([(0,0),a],p.ink,2.2);c.line([(0,0),a],skin,1.4)
                c.poly([P(-2,0),P(-2,-7),P(2,-12),P(5,-7),P(3,0)],p.horn,p.ink,.8)
                c.disk((0,0),2.3,skin,p.ink,.8)

    def horn(self,c,name,at,d,view,near,side=1):
        p=self.p
        with c.part(name,at=at,degrees=d,parent='head',key=('horn',view,near,side)):
            pts=[(-5,3),(-8,-5),(-12,-12),(-12,-22),(-7,-18),(-5,-12),(2,-6),(4,0)]
            if view=='front':pts=[(side*x,y) for x,y in pts]
            shape(c,pts,p.horn if near else p.horn_dark,p.ink,1.25)
            def P(x,y):return (x*side,y) if view=='front' else (x,y)
            line(c,[P(-6,-3),P(-9,-10),P(-11,-18)],p.horn if not near else '#fff2d0',1.)
            line(c,[P(-7,-6),P(-2,-8)],p.horn_dark,.8)

    def ear(self,c,name,at,d,view,near,side=1):
        p=self.p
        with c.part(name,at=at,degrees=d,parent='head',key=('ear',view,near,side)):
            def P(x,y):return (x*side,y) if view=='front' else (x,y)
            c.poly([P(4,3),P(-10,-1),P(-18,-8),P(-14,5),P(-5,9),P(3,7)],p.skin if near else p.far,p.ink,1.3)
            c.poly([P(0,3),P(-11,-4),P(-12,3),P(-5,6)],p.shade,None)
            c.line([P(-14,-4),P(-6,1),P(0,2)],p.light,1.)

    def eye(self,c,x,y,rx,ry,blink,slant=0):
        p=self.p
        if blink:
            line(c,[(x-rx,y),(x,y+1),(x+rx,y-1)],p.ink,1.7)
        else:
            c.oval((x,y),rx,ry,p.eye,p.ink,1.2,angle=slant)
            c.oval((x+.6,y+.2),max(1.,rx*.29),ry*.78,p.ink,None,angle=slant*.4)
            c.disk((x-1.1,y-2.1),.9,'#fff3c2',None)

    def head(self,c,at,d,view,jaw,blink,angry):
        p=self.p; f=view=='front';q=view=='quarter';end=21. if q else 28.
        def H(xy):return add(at,rot(xy,d))
        if f:
            for name,side in [('far',-1),('near',1)]:
                self.horn(c,name+'_horn',H((side*10,-13)),d,view,True,-side)
                self.ear(c,name+'_ear',H((side*15,-1)),d,view,True,-side)
            joint=(0,7)
            with c.part('jaw',at=H(joint),degrees=d,parent='head',key=('jaw',view)):
                shape(c,[(-15,-4),(-14,9),(-8,13),(0,15),(8,13),(14,9),(15,-4),(0,-8)],p.belly,p.ink,1.4)
            with c.part('head',at=at,degrees=d,parent='neck',key=('head',view,blink,angry)):
                shape(c,[(-19,-9),(-15,-19),(-5,-21),(0,-17),(5,-21),(15,-19),(19,-9),(20,4),(15,12),(0,15),(-15,12),(-20,4)],p.skin,p.ink,1.8)
                shape(c,[(-14,-16),(-5,-18),(0,-14),(5,-18),(14,-16),(7,-9),(0,-7),(-7,-9)],p.light,None)
                for s in (-1,1):
                    self.eye(c,s*10,-5,4.4,5.1,blink,s*14)
                    line(c,[(s*15,-11),(s*9,-13),(s*4,-9 if angry else -12)],p.shade,2.2)
                shape(c,[(-14,2),(-10,-1),(0,2),(10,-1),(14,2),(14,10),(0,14),(-14,10)],p.belly,p.ink,.9)
                for s in (-1,1):
                    c.oval((s*7,5),2.1,1.5,p.ink,None,angle=s*15)
                    c.poly([(s*12,10),(s*9,11),(s*11,15)],p.horn,p.ink,.55)
                line(c,[(-14,10),(0,12),(14,10)],p.ink,1.1)
            self.headgear(c,at,d,view)
            return
        self.horn(c,'far_horn',H((0,-15)),d+13,view,False)
        self.horn(c,'near_horn',H((-11,-14)),d,view,True)
        self.ear(c,'far_ear',H((3,-4)),d+14,view,False)
        self.ear(c,'near_ear',H((-13,-1)),d,view,True)
        joint=(-7,6)
        with c.part('jaw',at=H(joint),degrees=d+jaw,parent='head',key=('jaw',view)):
            shape(c,[(-9,-3),(-4,-7),(end+1,-4),(end+8,0),(end+3,8),(end-5,11),(3,13),(-9,7)],p.belly,p.ink,1.5)
            shape(c,[(-3,-4),(end+6,0),(end-5,4),(5,5)],'#5b353b',None)
            for x in (11,end-1):c.poly([(x-2,1),(x+2,2),(x,-3)],p.horn,p.ink,.55)
        with c.part('head',at=at,degrees=d,parent='neck',key=('head',view,blink,angry)):
            outline=[(-19,-5),(-18,-16),(-9,-21),(3,-20),(12,-13),(end-4,-10),
                     (end+2,-6),(end+4,2),(end-2,7),(11,8),(0,13),(-14,10)]
            shape(c,outline,p.skin,p.ink,1.8)
            shape(c,[(-15,-14),(-8,-18),(2,-17),(10,-11),(end-5,-8),(end,-5),
                     (end-8,-3),(8,-6),(-3,-9)],p.light,None)
            shape(c,[(-16,1),(-6,3),(5,4),(end-6,1),(end+2,3),(end-3,7),(10,8),(0,12),(-12,8)],p.belly,None)
            if q:self.eye(c,12,-8.8,3.2,4.2,blink,15)
            self.eye(c,0,-7,4.8,5.3,blink,-10)
            shape(c,[(-9,-13),(-4,-17),(4,-15),(10,-10 if angry else -13),(4,-10),(0,-12),(-7,-10)],p.shade,None)
            line(c,[(-8,-13),(-3,-15),(5,-13)],p.light,1.15)
            c.oval((end-3,-3),2.3,1.55,p.ink,None,angle=18)
            line(c,[(2,7),(10,6),(end-3,5),(end+1,3)],p.ink,1.1)
            c.poly([(end-8,6),(end-3,6),(end-5,11)],p.horn,p.ink,.55)
            self.scutes(c,[(-10,1),(8,-13),(end-10,-5)],1.8)
        self.headgear(c,at,d,view)

    def paw(self,c,name,at,d,near,view,parent):
        p=self.p;col=p.skin if near or view=='front' else p.far
        with c.part(name,at=at,degrees=d,parent=parent,key=('paw',near,view)):
            if view=='front':
                pts=[(-6,-5),(6,-5),(9,1),(10,5),(5,7),(0,6),(-5,7),(-10,4),(-8,0)]
                shape(c,pts,col,p.ink,1.3)
                for x in (-6,0,6):c.poly([(x-2,4),(x+2,4),(x,8)],p.horn,p.ink,.65)
            else:
                toe=13 if view=='side' else 10
                shape(c,[(-6,-5),(4,-6),(7,-2),(toe,1),(toe+2,5),(5,7),(-5,6),(-7,1)],col,p.ink,1.4)
                line(c,[(1,-2),(6,0),(toe-1,2)],p.light,1.)
                for y in (2,5):c.poly([(toe-2,y-1),(toe+2,y-1),(toe+5,y+1),(toe,y+2)],p.horn,p.ink,.6)

    def leg(self,c,name,hip,target,near,view,foot_angle):
        p=self.p;col,lit=(p.skin,p.light) if near or view=='front' else (p.far,p.far_light)
        bend=1. if view!='front' or near else -1.
        lengths=(22.,25.) if view=='front' else (24.,26.)
        knee,ankle=two_bone_ik_points(hip,target,*lengths,bend=bend,extension_margin=.12)
        limb_segment(c,name+'_thigh',hip,knee,8.3,6.4,col,lit,p.ink,parent='torso')
        limb_segment(c,name+'_shin',knee,ankle,6.4,4.8,col,lit,p.ink,parent=name+'_thigh')
        self.paw(c,name+'_paw',ankle,foot_angle,near,view,name+'_shin')

    def spear(self,c,at,d,parent):
        p=self.p
        with c.part('spear',at=at,degrees=d,parent=parent,key='spear'):
            c.poly([(-42,-2.4),(39,-2.4),(39,2.4),(-42,2.4)],'#966e44',p.ink,1.1)
            c.line([(-40,-1.1),(38,-1.1)],'#d2a775',.9)
            c.poly([(31,-4.5),(43,-5),(56,0),(43,5),(31,4.5)],'#a2a39b',p.ink,1.2)
            c.poly([(40,-4),(56,0),(41,0),(33,-2)],'#c3c6bb',None)
            c.line([(41,0),(56,0)],'#777c73',.85)
            for x in range(29,40,3):c.line([(x-1,-3),(x+1,3)],'#dfc89b',1.3)

    def arm(self,c,name,shoulder,target,near,view,hand_d,armed,*,supporting=False):
        p=self.p;col,lit=(p.skin,p.light) if near or view=='front' else (p.far,p.far_light)
        elbow,wrist=two_bone_ik_points(shoulder,target,17.,16.,bend=-1. if view!='front' or not near else 1.,extension_margin=.12)
        limb_segment(c,name+'_upper',shoulder,elbow,6.5,5.,col,lit,p.ink,parent='torso')
        limb_segment(c,name+'_lower',elbow,wrist,5.,4.,col,lit,p.ink,parent=name+'_upper')
        if p.armed:
            with c.part(name+'_guard',at=shoulder,degrees=direction_degrees(shoulder,elbow)-90,parent=name+'_upper',key=('guard',near,view)):
                shape(c,[(-8,-5),(-6,-11),(1,-13),(8,-8),(9,2),(4,7),(-7,4)],'#8b5b42' if near or view=='front' else '#644534',p.ink,1.4)
                line(c,[(-5,-7),(1,-10),(6,-6)],'#d0a477',1.2)
                for x in (-4,3):c.disk((x,3),1.3,'#cdb187',p.ink,.6)
        if armed:
            self.held_tool(c,wrist,hand_d,name+'_hand')
        grips = armed or supporting
        with c.part(name+'_hand',at=wrist,degrees=hand_d if grips else direction_degrees(elbow,wrist)-90,
                    parent=name+'_lower',key=('hand',near,grips,view)):
            if grips:
                shape(c,[(-5,-5),(4,-6),(7,-2),(6,4),(1,7),(-5,5),(-7,0)],col,p.ink,1.25)
                for y in (-2,1,4):line(c,[(1,y),(4,y+.6),(5,y)],p.shade,.9)
                c.poly([(4,-3),(6,-1),(7,-3)],p.horn,p.ink,.55)
            else:
                shape(c,[(-5,-4),(4,-4),(6,2),(5,7),(2,8),(0,6),(-2,8),(-5,6),(-7,1)],col,p.ink,1.25)
                for x in (-3,1,4):c.poly([(x-1.3,5),(x+1.2,5),(x+.4,9)],p.horn,p.ink,.55)
                line(c,[(-3,-2),(0,-3),(3,-1)],lit,1.)

    def scene(self,row,i,n,view='side',*,opposite=False):
        t=frame_phase(i,n,row in LOOPS);w=math.tau*t
        c=PartScene(self,subpixel=True)
        c.contour = cartoon('#33292b')
        talon_pose = self.p.winged and row in ('brain_windup', 'windup', 'talon_rake')
        talon_extension = 0.
        brake = 0.
        moving=row in ('walk','run');speed=1. if row=='walk' else 1.55
        bob=1.1*math.sin(w);pitch=1.8*math.sin(w);nod=0.;jaw=0.;attack=0.;dead=0.;crouch=0.
        if moving:bob=-2.0*abs(math.sin(w));pitch=4.*speed;nod=-pitch*.6
        elif row=='talk':jaw=5+11*max(0.,math.sin(w*2));nod=2.4*math.sin(w)
        elif row=='notice':nod=-9*math.sin(math.pi*t);jaw=8*math.sin(math.pi*t)
        elif row=='crouch':crouch=1.;pitch=9.
        elif row=='windup' and not talon_pose:attack=-smooth_track(t,[(0,0),(1,1)]);pitch=-8*abs(attack);jaw=8*abs(attack)
        elif row=='attack_side':
            attack=smooth_track(t,[(0,-1),(.20,-.85),(.43,1),(.58,1),(.82,.1),(1,0)])
            pitch=14*attack;nod=-5*attack;jaw=12*max(0.,attack)
        elif row in ('jump','fall'):
            bob=-10.;pitch=-9. if row=='jump' else 8.;nod=-pitch*.5
        elif row in ('fly','fly_idle'):
            bob=-19.+3.*math.cos(w);pitch=10. if row=='fly' else -4.;nod=-pitch*.6
        elif talon_pose:
            if row == 'brain_windup':
                gather = smooth_track(t, [(0, 0), (.7, 1), (1, 1)])
                bob = -19. + 6. * gather
                pitch = -4. - 19. * gather
                nod = 22. * gather
                w = math.tau * (.25 + .18 * gather)
            elif row == 'windup':
                bob = -16.
                pitch = 19.
                nod = -9.
                w = math.tau * (.59 + .1 * t)
            else:
                talon_extension = smooth_track(t, [(0, 0), (.16, .13), (.33, 1), (.47, 1), (.67, 0), (1, 0)])
                brake = smooth_track(t, [(0, 0), (.47, 0), (.67, 1), (.8, .85), (1, 0)])
                bob = -17. + 14. * talon_extension
                pitch = 10. + 18. * talon_extension - 27. * brake
                nod = -13. * talon_extension + 10. * brake
                jaw = 13. * talon_extension
                w = math.tau * smooth_track(t, [(0, .4), (.32, .77), (.48, .8), (.7, 1.25), (1, 1.55)])
        elif row=='work':
            pitch=6.*math.sin(w);nod=3.*math.sin(w)
        elif row=='trade':
            jaw=5.+8.*max(0.,math.sin(w*2));nod=3.*math.sin(w)
        elif row in ('brain_windup','cast'):
            if row=='brain_windup':
                charge=smooth_track(t,[(0,0),(.8,1),(1,1)])
                release=0.
            else:
                charge=smooth_track(t,[(0,1),(.25,1),(.53,0),(1,0)])
                release=smooth_track(t,[(0,0),(.24,0),(.46,1),(.63,.4),(1,0)])
            pitch=-5.*charge+9.*release;nod=-6.*charge;jaw=9.*charge+7.*release
        elif row=='land':crouch=math.sin(math.pi*t);pitch=12*crouch
        elif row=='hit':pitch=-20*math.sin(math.pi*t);jaw=16*math.sin(math.pi*t)
        elif row in ('death','death_idle'):
            dead=smooth_track(t,[(0,0),(1,1)]) if row=='death' else 1.
            pitch=-82*dead;nod=15*dead; jaw=4*dead
        f=view=='front';q=view=='quarter'
        spear_thrust = self.p.armed and row in ('windup', 'attack_side') and view == 'side'
        if spear_thrust:
            attack = (-smooth_track(t, [(0, 0), (.58, 1), (1, 1)]) if row == 'windup'
                      else smooth_track(t, [(0, -1), (.35, -1), (.48, 1), (.58, 1), (.78, .15), (1, 0)]))
            pitch = 8 * attack
            nod = -4 * attack
        stride = 18 if spear_thrust else 7
        root=(CX+stride*max(0.,attack),GROUND-55+bob+11*crouch+30*dead)
        def B(xy):return add(root,rot(xy,pitch))
        # The leg targets are world-relative and the stance stroke is rearward.
        hips=[(-8,1), (8,1)] if f else [(4,1),(-5,1)] if q else [(-2,1),(1,1)]
        feet=[-13,13] if f else [8,-7] if q else [6,-4]
        shoulders=[(-14,-27),(14,-27)] if f else [(11,-28),(-9,-27)] if q else [(9,-29),(-6,-28)]
        def draw_leg(j):
            near=bool(j);name='near_leg' if near != opposite else 'far_leg';depth=0. if near or f else -5.
            x=feet[j];lift=0.;pa=0.
            if moving:x,lift,pa=sample_step(t+(0. if near else .5),x,10.*speed,9.*speed,stance=STANCE,pitch_per_lift=.7)
            if row in ('jump','fall','fly','fly_idle'):x+=10. if near else -8.;lift=(36. if near else 30.) if row in ('fly','fly_idle') else (20. if near else 15.);pa=14. if near else -12.
            if talon_pose:
                x += (10. if near else -8.) + (23. if near else 22.) * talon_extension
                lift = (36. if near else 30.) - (35. if near else 25.) * talon_extension
                pa = (14. if near else -12.) + (8. if near else 31.) * talon_extension
            if spear_thrust:
                if near:
                    x += 17 * max(0., attack)
                    lift = smooth_track(t, [(0, 0), (.36, 0), (.44, 4), (.50, 0), (1, 0)]) if row == 'attack_side' else 0.
                else:
                    x -= 4
            elif row=='attack_side':x+=(10. if near else -9.)*max(0.,attack)
            if dead:x+=dead*(18 if near else 29);pa=-12*dead
            self.leg(c,name,B(hips[j]),(CX+x,GROUND-9+depth-lift),near,view,pa)
        self.tail(c,B((-11,3) if not f else (0,5)),pitch,view,w,dead)
        if self.p.winged:
            self.wings(c,B,pitch,view,row,w,dead,opposite)
        self.back_gear(c,B((-13,-18) if not f else (0,-18)),pitch,view)
        draw_leg(0)
        def draw_arm(j):
            near=bool(j);physical_near=near != opposite
            name='near_arm' if physical_near else 'far_arm';armed=physical_near and bool(self.p.equipment)
            if spear_thrust:
                carry = (1.0 - smooth_track(t, [(0, 0), (.82, 0), (1, 1)]) if row == 'attack_side'
                         else smooth_track(t, [(0, 0), (.40, 1), (1, 1)]))
                spear_angle = -59. + carry * (57. + 10. * min(0., attack))
                load = (7. + 10. * attack, -23.)
                wrist = B((21. + (load[0] - 21.) * carry, -8. + (load[1] + 8.) * carry))
                if armed:
                    self.arm(c, name, B(shoulders[j]), wrist, near, view, spear_angle, True)
                else:
                    grip = add(wrist, rot((13., 0.), spear_angle))
                    rest = B((4., 5.) if near else (18., 0.))
                    target = tuple(a + (b - a) * carry for a, b in zip(rest, grip))
                    shoulder = add(shoulders[j], (3. * carry, 0.))
                    self.arm(c, name, B(shoulder), target, near, view, spear_angle, False,
                             supporting=carry >= .9)
                return
            if f: hand=(19 if near else -19,0.)
            elif q: hand=(10 if near else 20,-5.)
            else: hand=(4 if near else 18,5. if near else 0.)
            if armed and not f:
                hand=(21.,-8.) if self.p.equipment != 'ledger' else (19.,-13.)
                if self.p.equipment in ('staff','pickaxe','wrench'):
                    hand=(25.,-5.)
            if moving:
                swing=math.sin(w+(math.pi if physical_near else 0))*(3.5 if armed else 9.)*speed
                hand=(hand[0]+swing,hand[1]-.65*abs(swing))
            if row=='talk' and not armed:hand=(hand[0]+7,hand[1]-6*max(0.,math.sin(w)))
            if row in ('windup','attack_side') and physical_near and not talon_pose:
                hand=(18+14*attack,-14-9*max(0.,attack))
            if row in ('work','trade') and physical_near:
                hand=(20.+5.*math.sin(w), -12.-9.*math.sin(w))
            if row in ('brain_windup','cast') and armed:
                hand=(25.-4.*charge+7.*release, -5.-9.*charge)
            if row in ('fly','fly_idle'):
                hand=(9. if near else 14., 5.)
            if talon_pose:
                hand = (hand[0] - 6. * talon_extension, 5. - 8. * brake)
            if row=='notice':hand=(hand[0]+4,hand[1]-10*math.sin(math.pi*t))
            if dead:hand=(14 if near else 20,2.)
            spear_angle=-59.+3.*math.sin(w) if moving else -59.
            if f: spear_angle=-79.
            if row in ('windup','attack_side'):spear_angle=-10.+18*min(0.,attack)-6*max(0.,attack)
            if self.p.equipment=='ledger':spear_angle=-12.+7.*math.sin(w)
            elif self.p.equipment=='wrench':spear_angle=-32.+8.*math.sin(w)
            elif self.p.equipment=='staff':spear_angle=-52.
            elif self.p.equipment=='pickaxe':spear_angle=-39.
            if row=='work':spear_angle=-60.+55.*math.sin(w)
            elif self.p.role == 'shaman' and row in ('brain_windup','cast'):spear_angle=-52.-10.*charge+46.*release
            if f and self.p.equipment!='ledger':spear_angle=-79.
            if dead:spear_angle=-6.-10*(1-dead)
            self.arm(c,name,B(shoulders[j]),B(hand),near,view,spear_angle,armed)
        draw_arm(0)
        self.torso(c,root,pitch,view)
        draw_leg(1)
        # Neck follows the body but the head has its own independent pitch.
        neck=B((0,-32) if f else (5,-33)); head=add(neck,rot((0,-10) if f else (4,-9),pitch))
        with c.part('neck',at=neck,degrees=pitch,parent='torso',key=('neck',view)):
            shape(c,[(-8,5),(-8,-6),(-4,-12),(6,-12),(10,-4),(8,5)],self.p.skin,self.p.ink,1.4)
            shape(c,[(1,-7),(7,-7),(9,1),(5,5),(0,4)],self.p.belly,None)
        draw_arm(1)
        self.head(c,head,pitch+nod,view,jaw,(row=='idle' and i==n-2) or dead>.6,talon_pose or row in ('windup','attack_side'))
        if self.p.role == 'shaman' and ((row=='brain_windup' and i>=3) or (row=='cast' and i<=5)):
            staff=next(part for part in c.ops if part.name=='staff')
            tip=add(tuple(x/c.s for x in staff.at),rot((48,0),staff.degrees))
            level=min(3,i-2) if row=='brain_windup' else 3 if i<5 else 1
            with c.part('staff_light',at=tip,parent='staff',degrees=staff.degrees,key=('staff_light',level)):
                r=3+2*level
                c.poly([(-r,0),(0,-r),(r,0),(0,r)],'#7fe9cc',None)
                c.poly([(-r*.55,0),(0,-r*.62),(r*.55,0),(0,r*.62)],'#e7ffd7',None)
        return c

    def pose(self,row,i,n,view='side',*,opposite=False):
        return self.scene(row,i,n,view,opposite=opposite).finish(ground_lock=row in ('death','death_idle'))

    def render_frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.pose('idle',0,12,view,opposite=i<2)
            return reflect(self,im) if i<2 else im
        base=self.mirror_of.get(row,row)
        im=self.pose(base,i,n,opposite=row in self.mirror_of)
        return reflect(self,im) if row in self.mirror_of else im

    def render(self,out_dir,**opts):
        from ...authoring.sheet_build import build_sheet
        from ...authoring.part_flipbook import publish_rig_flipbook
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
                        out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,
                        actor_metadata=self.ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
                        animation_key_map={a:a for a,_,_ in self.base_rows},mirror_of=self.mirror_of,
                        pose_bodies='authored',parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,out_dir,
                                   tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
