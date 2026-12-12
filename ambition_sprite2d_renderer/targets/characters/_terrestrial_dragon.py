"""The original four-legged dragon and drake, on the shared dragon family.

Hydra and Wyvern use the current `_dragon_family` painters and publication
contract. These two body plans retain their original torso, broad limbs,
skull, horns, axial proportions and wing poses. Share scales, spines, eyes,
palette, chain geometry and publication with the other dragon variants.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import (add, sub, mul, rotate_point as rot, frame_phase,
                              smooth_track, direction_degrees as angle)
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import sample_step
from ...core.curves import bezier, catmull_rom_path
from ...core.slash_envelope import convex_hull
from ._rat_parts import limb_segment
from ._dragon_family import DragonArt, WingedDragonPalette, STANCE, LOOPS, chain

FRAME_SIZE = (640, 440)
GROUND = 393.
CX = 320.
BODY_BOX = (220, 215, 420, 394)
BASE_ROWS = [('idle', 12, 110), ('walk', 16, 90), ('run', 16, 65),
             ('notice', 8, 85), ('windup', 10, 75), ('attack_side', 12, 65),
             ('tail_whip', 12, 65), ('brain_windup', 10, 75), ('shoot', 12, 75), ('fire_breath', 16, 75),
             ('jump', 8, 75), ('fall', 8, 80), ('land', 8, 65),
             ('hit', 6, 80), ('death', 12, 100), ('death_idle', 1, 200),
             ('turnaround', 5, 100)]
FLIGHT_ROWS = [('fly_idle', 16, 75), ('fly', 16, 65), ('takeoff', 12, 75), ('dive', 12, 65)]
TAIL_LENGTHS = (38., 35., 33., 30., 27., 24., 20.)
TAIL_RADII = (24., 22., 19., 15., 11., 7.5, 4.5, 1.8)
NECK_LENGTHS = (31., 29., 27.)
NECK_RADII = (26., 24., 21., 17.)
BREATH_RELEASE = 3
CLAW_BITE_FRAME_MS = 65
CLAW_CONTACT = range(8, 11)
BITE_CONTACT = range(13, 16)


@dataclass(frozen=True)
class DragonSpec(WingedDragonPalette):
    name: str
    display: str
    winged: bool = True
    # The drake has a lower, more massive barrel and a flatter neck.
    low: bool = False


FIRE = DragonSpec(name='dragon', display='Dragon',
                  ink='#36262b', skin='#a44538', light='#d16b4c',
                  shade='#713039', far='#693c40', far_light='#a45d4e',
                  belly='#d4a269', belly_dark='#a87850', horn='#ecdbac',
                  horn_dark='#a78d72', eye='#ffc358', membrane='#af775e',
                  membrane_light='#dca482', membrane_dark='#76414a')
DRAKE = DragonSpec(name='drake', display='Drake',
                   ink='#2d3830', skin='#566c49', light='#91a365',
                   shade='#3b5040', far='#414f40', far_light='#708562',
                   belly='#d1bc82', belly_dark='#978657', horn='#e3d4b0',
                   horn_dark='#948467', eye='#e6bc55', membrane='#7d8f60',
                   membrane_light='#b6c394', membrane_dark='#465d43',
                   winged=False, low=True)


def shape(c, pts, fill, edge=None, w=1.8):
    c.poly(catmull_rom_path(pts, steps=10), fill, edge, w)


def line(c, pts, color, width=1.2):
    c.line(catmull_rom_path(pts, closed=False, steps=9), color, width)


class TerrestrialDragonArt(DragonArt):
    """Four-legged variants with their original body and pose silhouettes."""
    FRAME_SIZE, GROUND, BODY_BOX = FRAME_SIZE, GROUND, BODY_BOX

    def __init__(self, spec):
        self.TARGET_NAME = spec.name
        self.DISPLAY_NAME = spec.display
        super().__init__(spec, flight=spec.winged)
        # Retain the original dragon/drake animation vocabulary and timing.
        base = BASE_ROWS if spec.winged else [row for row in BASE_ROWS if row[0] not in ('brain_windup', 'shoot', 'fire_breath')]
        if spec.winged:
            base = [(name, 24, CLAW_BITE_FRAME_MS) if name == 'attack_side' else (name, count, ms)
                    for name, count, ms in base]
        self.base_rows = base + (FLIGHT_ROWS if spec.winged else [])
        self.mirror_of = {a+'~mirrored': a for a, _, _ in self.base_rows if a != 'turnaround'}
        self.ROWS = self.base_rows + [(a+'~mirrored', n, ms) for a, n, ms in self.base_rows if a != 'turnaround']
        self.TWEENS = [a for a, _, _ in self.ROWS if self.mirror_of.get(a,a) in ('idle','walk','run','fly_idle','fly','fall')]
        traits = ['fantasy', 'beast', 'dragon', 'quadruped', 'no_hands']
        if spec.winged:
            traits += ['winged', 'fire']
        else:
            traits += ['drake']
        self.ACTOR_METADATA['body'].update(body_plan='Quadruped', body_kind='Wide', traits=traits)
        self.ACTOR_METADATA['tags'] = traits
        bindings = self.ACTOR_METADATA['animation_bindings']
        bindings['action.special.tail_whip'] = {'animation': 'tail_whip', 'events': []}
        if spec.winged:
            bindings['action.ranged.primary'] = {'animation': 'shoot', 'events': [
                {'t': BREATH_RELEASE / 12, 'event': 'projectile_release', 'source': 'dragon.breath'}]}
            bindings['action.special.dive'] = {'animation': 'dive', 'events': []}
        self.ACTOR_METADATA['authoring_description'] = (
            'A broad-chested four-legged dragon with two membrane wings, articulated jaws and a long spined tail.'
            if spec.winged else
            'A low, wingless terrestrial dragon with armored shoulders, broad skull and four powerful clawed limbs.'
        )
        self.ACTOR_METADATA['gameplay_description'] = 'Authored locomotion and attack visuals only; flight, breath, attacks, collision, and AI are game-owned.'
        if spec.winged:
            self.ACTOR_METADATA['gameplay_description'] = 'The dragon raises its wings, lowers its head and releases a fireball. At close range it rakes with one forepaw, then bites.'

    def torso(self,c,root,pitch,view):
        p=self.p
        with c.part('torso',at=root,degrees=pitch,key=('torso',view)):
            if view=='front':
                outline=[(-55,-25),(-35,-45),(0,-49),(35,-45),(55,-25),(65,0),(48,33),
                         (22,44),(0,45),(-22,44),(-48,33),(-65,0)]
                shape(c,outline,p.skin,p.ink,2.3)
                shape(c,[(-35,-25),(0,-32),(35,-25),(31,14),(17,39),(0,43),(-17,39),(-31,14)],p.belly,p.ink,1.)
                for y in (-18,-5,9,23,34):
                    w=30-abs(y)*.28
                    line(c,[(-w,y-2),(0,y+4),(w,y-2)],p.belly_dark,1.5)
                self.scales(c,[(-47,-11),(-43,5),(-40,20),(47,-11),(43,5),(40,20)],4.)
                return
            q=view=='quarter'; rear=-65 if q else -79; fore=65 if q else 79
            # Rib cage and shoulder mass, distinct from the tapering rump.
            top=-49 if not p.low else -40
            outline=[(rear-6,-4),(rear,-26),(rear+24,-39),(-14,-39),(13,top),
                     (fore-21,top+2),(fore+1,-24),(fore+5,4),(fore-12,31),
                     (19,42),(-19,38),(rear+15,31),(rear-4,17)]
            for x,h in [(-54,17),(-33,20),(-10,23),(13,26),(35,24),(54,18)]:
                self.spine(c,x,top+5 if x>0 else -36,h+(4 if p.low else 0),12)
            shape(c,outline,p.skin,p.ink,2.3)
            shape(c,[(rear+4,-24),(rear+25,-35),(-13,-34),(15,top+5),(fore-22,top+7),
                     (fore-5,-23),(fore-25,-14),(25,-16),(0,-14),(-35,-19),(rear+1,-8)],p.light)
            shape(c,[(rear+4,11),(rear+20,23),(-25,29),(19,26),(fore-12,19),(fore-14,30),
                     (19,40),(-19,36),(rear+14,29),(rear,17)],p.belly)
            shape(c,[(rear+3,18),(rear+22,26),(-10,32),(19,34),(fore-14,27),(fore-17,32),
                     (19,40),(-19,36),(rear+14,29)],p.belly_dark)
            for x in range(-51,62,15):
                line(c,[(x,27),(x+4,33),(x+3,37)],p.belly_dark,1.25)
            self.scales(c,[(x+(j%2)*6,y) for j,y in enumerate((-23,-9,5,17)) for x in range(-55,58,14) if not (x>44 and y>10)],4.5)
            # Larger scutes along the shoulder and flank.
            for x,y in ((-52,-19),(-30,-24),(-8,-23),(20,-29),(42,-31),(55,-17)):
                shape(c,[(x-6,y-4),(x+2,y-6),(x+8,y-1),(x+2,y+5),(x-6,y+2)],p.shade,None)
                line(c,[(x-5,y-3),(x+1,y-5),(x+6,y-1)],p.light,.95)

    def axial(self,c,name,a,b,r0,r1,parent,tail=False):
        """Overlapped tapered sections with no hard cross-joint outline."""
        p=self.p; L=round(math.dist(a,b),4); d=angle(a,b)
        # +x follows the chain. Tail dorsal side is opposite the neck's.
        sign=-1 if tail else 1
        # For tail pointing left, local +y is up. For neck pointing right,
        # local -y is up. Flip the local contour as appropriate.
        def Q(x,y):return (x,y*sign)
        with c.part(name,at=a,degrees=d,parent=parent,key=('axial',L,r0,r1,tail)):
            e=min(9.,r0*.57); ee=min(8.,r1*.63)
            top=[Q(-e,-r0*.7),Q(0,-r0),Q(L*.47,-(r0+r1)*.51),Q(L,-r1),Q(L+ee,-r1*.67)]
            bot=[Q(-e,r0*.7),Q(0,r0),Q(L*.47,(r0+r1)*.5),Q(L,r1),Q(L+ee,r1*.67)]
            c.poly(top+bot[::-1],p.skin,None)
            c.poly(top+[Q(L+ee,-r1*.28),Q(L,-r1*.48),Q(L*.47,-(r0+r1)*.24),Q(0,-r0*.5),Q(-e,-r0*.3)],p.light,None)
            sc=[Q(-e,r0*.31),Q(0,r0*.42),Q(L*.47,(r0+r1)*.21),Q(L,r1*.42),Q(L+ee,r1*.31)]
            c.poly(sc+bot[::-1],p.belly,None)
            c.line(top[1:4],p.ink,1.6);c.line(bot[1:4],p.ink,1.6)
            for u in (.27,.7):
                r=r0+(r1-r0)*u; x=L*u
                line(c,[Q(x,r*.44),Q(x+2,r*.72),Q(x,r*.96)],p.belly_dark,1.2)
                if r>7:
                    for y in (-.56,-.08):
                        c.line([Q(x-3,r*y-1.4),Q(x,r*y+2),Q(x+3,r*y-1.4)],p.shade,.95)
            if r0>5:
                h=min(23.,r0*.95+3); x=L*.36; r=(r0+r1)*.5
                c.poly([Q(x-6,-r+3),Q(x-5,-r-h),Q(x+6,-r+1)],p.horn_dark,p.ink,1.1)
                c.line([Q(x-5,-r+1),Q(x-4,-r-h+4)],p.horn,.9)

    def horn(self,c,name,at,d,far=False,front=False,side=1):
        p=self.p
        with c.part(name,at=at,degrees=d,parent='front_head' if front else 'head',key=('horn',far,front,side)):
            def P(x,y):return (x*side,y)
            points=([P(-6,6),P(-14,-7),P(-25,-18),P(-37,-37),P(-42,-58),P(-33,-52),
                     P(-25,-39),P(-12,-29),P(3,-18),P(9,-5)] if not p.low else
                    [P(-8,5),P(-17,-7),P(-28,-13),P(-46,-20),P(-54,-35),P(-39,-32),P(-26,-27),P(-11,-24),P(7,-10)])
            shape(c,points,p.horn_dark if far else p.horn,p.ink,1.6)
            line(c,[P(-7,0),P(-15,-11),P(-27,-24),P(-37,-44)] if not p.low else [P(-6,0),P(-18,-12),P(-32,-21),P(-47,-30)],p.horn if far else '#fff0cd',1.5)
            for x,y in ((-9,-9),(-18,-20),(-25,-29)):
                if not p.low:line(c,[P(x-4,y+3),P(x,y),P(x+4,y-2)],p.horn_dark,.9)

    def head(self,c,at,d,view,jaw,blink):
        p=self.p; q=view=='quarter'; f=view=='front'
        def H(pt):return add(at,rot(pt,d))
        if f:
            for s,label in ((-1,'near'),(1,'far')):
                self.horn(c,'front_'+label+'_horn',H((s*20,-24)),d,False,True,-s)
            with c.part('front_jaw',at=H((0,16)),degrees=d,parent='front_head',key=('jaw','front')):
                shape(c,[(-29,-5),(-27,16),(-16,25),(0,29),(16,25),(27,16),(29,-5),(0,-12)],p.belly,p.ink,1.7)
            with c.part('front_head',at=at,degrees=d,parent='front_neck',key=('head',view,blink)):
                shape(c,[(-33,-15),(-28,-37),(-12,-39),(0,-32),(12,-39),(28,-37),(33,-15),
                         (40,3),(30,20),(16,23),(0,25),(-16,23),(-30,20),(-40,3)],p.skin,p.ink,2.1)
                shape(c,[(-27,-31),(-12,-34),(0,-26),(12,-34),(27,-31),(17,-18),(0,-12),(-17,-18)],p.light)
                for s in (-1,1):
                    self.eye(c,(s*20,-9),-s*19,blink)
                    c.poly([(s*31,-21),(s*12,-18),(s*7,-9),(s*26,-12)],p.shade,p.ink,1.1)
                shape(c,[(-23,8),(-15,-1),(0,4),(15,-1),(23,8),(18,18),(0,21),(-18,18)],p.belly,p.ink,1.)
                for s in (-1,1):c.oval((s*11,9),3.7,2.6,p.ink,None,angle=s*15)
                line(c,[(-22,18),(-8,21),(0,20),(8,21),(22,18)],p.ink,1.4)
                for s in (-1,1):c.poly([(s*22,18),(s*28,17),(s*25,29)],p.horn,p.ink,.8)
            return
        self.horn(c,'far_horn',H((3,-30)),d+18,True)
        self.horn(c,'near_horn',H((-18,-27)),d-2)
        end=(49 if q else 67) + (7 if p.low else 0)
        # Jaw pivots at the back of the skull and carries the lower teeth.
        with c.part('jaw',at=H((-3,12)),degrees=d+jaw,parent='head',key=('jaw',view)):
            shape(c,[(-23,-3),(-15,-9),(end-10,-6),(end,-1),(end-7,12),(end-23,18),(7,22),(-12,17),(-23,8)],p.belly,p.ink,1.8)
            shape(c,[(-17,-4),(end-2,-1),(end-15,7),(9,12),(-8,8)],'#572a35',p.ink,1.)
            for x in (12,25,end-14):c.poly([(x-4,3),(x+3,4),(x,-5)],p.horn,p.ink,.7)
            line(c,[(-15,12),(7,17),(end-22,13),(end-8,8)],p.horn,.95)
        with c.part('head',at=at,degrees=d,parent='neck_2',key=('head',view,blink)):
            outline=[(-32,-9),(-31,-27),(-18,-36),(1,-34),(18,-24),(31,-17),
                     (end-8,-16),(end+2,-10),(end+5,1),(end-2,9),(end-18,13),
                     (13,13),(-5,23),(-28,15),(-35,4)]
            shape(c,outline,p.skin,p.ink,2.2)
            shape(c,[(-28,-23),(-17,-31),(0,-29),(16,-20),(26,-14),(end-15,-12),
                     (end-4,-9),(end-16,-6),(20,-8),(6,-14),(-10,-14)],p.light)
            shape(c,[(-27,2),(-14,5),(0,8),(18,3),(end-9,1),(end+1,2),(end-3,8),
                     (end-17,12),(13,12),(-5,19),(-22,13)],p.belly)
            if q:self.eye(c,(29,-13),16,blink,small=True)
            self.eye(c,(1,-14),14,blink)
            shape(c,[(-17,-22),(-6,-29),(9,-26),(21,-16),(12,-11),(0,-19),(-11,-17)],p.shade,p.ink,1.2)
            line(c,[(-15,-23),(-6,-25),(8,-22),(15,-17)],p.light,1.2)
            c.oval((end-10,-6),4.5,2.7,p.ink,None,angle=-17)
            if q:c.oval((end-22,-8),2.9,1.8,p.shade,None)
            line(c,[(-9,11),(11,12),(end-21,10),(end-6,7)],p.ink,1.4)
            for x,h in ((20,9),(36,8),(end-9,14)):
                if x<end-4:c.poly([(x-4,9),(x+4,8),(x+1,9+h)],p.horn,p.ink,.75)
            # Angular cheek armor and two rear-facing jaw spikes.
            for x,y in ((-24,-9),(-15,-3),(-22,8)):
                shape(c,[(x-7,y-5),(x+3,y-7),(x+9,y),(x+1,y+6),(x-6,y+3)],p.shade,p.ink,.8)
                line(c,[(x-5,y-4),(x+2,y-5),(x+6,y-1)],p.light,.95)
            for x,y in ((-26,-3),(-27,9)):
                c.poly([(x+4,y-5),(x-15,y-3),(x-3,y+8)],p.horn_dark,p.ink,1.1)
            self.scales(c,[(-11,-28),(3,-26),(18,-16),(34,-10),(45,-10)],3.)

    def front_neck(self,c,at):
        p=self.p
        with c.part('front_neck',at=at,parent='torso',key='front_throat'):
            shape(c,[(-24,7),(-27,27),(-29,50),(-37,73),(-37,91),(-20,99),
                     (0,102),(20,99),(37,91),(37,73),(29,50),(27,27),(24,7)],p.skin,p.ink,2.1)
            shape(c,[(-16,11),(-19,29),(-20,51),(-25,72),(-23,89),(0,98),
                     (23,89),(25,72),(20,51),(19,29),(16,11)],p.belly,p.ink,1.)
            for y in (22,36,50,64,78,91):
                width=17+max(0,y-40)*.12
                line(c,[(-width,y-3),(0,y+3),(width,y-3)],p.belly_dark,1.4)
            self.scales(c,[(-23,32),(-25,48),(-29,65),(-30,81),(23,32),(25,48),(29,65),(30,81)],3.)

    def breath(self,c,at,d,frame,long):
        # Two warm overlapping sheets with a flickering silhouette and hot core.
        L=(91. if long else 54.) + (frame-1.5)*5.
        with c.part('breath',at=at,degrees=d,parent='head',key=('flame',frame,long)):
            shape(c,[(0,-5),(13,-8),(L*.37,-16),(L*.57,-8),(L*.79,-22),
                     (L*.72,-9),(L,-12),(L*.86,2),(L*.96,9),(L*.66,10),
                     (L*.75,23),(L*.43,14),(L*.2,8),(0,5)],'#d8562d','#994032',1.2)
            shape(c,[(0,-3),(L*.22,-5),(L*.43,-9),(L*.59,-3),(L*.79,-10),
                     (L*.71,1),(L*.88,6),(L*.58,8),(L*.36,10),(L*.17,3),(0,3)],'#ff9a37')
            shape(c,[(0,-2),(L*.21,-4),(L*.4,-4),(L*.55,0),(L*.68,-4),(L*.61,3),(L*.33,5),(0,2)],'#ffdf72')
            c.disk((L*.83,-18),2.2,'#ffab41',None)

    def wing(self,c,name,at,angle_,spread,far,view):
        """Rigid proximal arm + distal membrane fan joined at the wrist.

        Fold the distal fan by rotation about its real wrist attachment.
        The inner panel meets the outer one along the shoulder-wrist edge.
        """
        p=self.p; front=view=='front'; q=view=='quarter'
        direction=1 if (front or q) and far else -1
        def W(pt):return (pt[0]*direction,pt[1])
        # Local positive x points away from the shoulder in either view.
        wrist=W((48.,-90.)); elbow=W((27.,-47.))
        shadow=far and not front
        col=p.membrane_dark if shadow else p.membrane
        with c.part(name,at=at,degrees=angle_,parent='torso',key=('wing_arm',far,view)):
            shape(c,[W((-8,6)),W((3,-13)),W((20,-46)),W((37,-72)),wrist,
                     W((57,-87)),W((36,-34)),W((58,7)),W((24,19))],col,p.ink,2.)
            shape(c,[W((3,-8)),W((20,-42)),W((45,-86)),W((39,-58)),W((17,-9)),W((16,8))],p.membrane_light if not shadow else p.membrane)
            c.line([(0,0),elbow,wrist],p.ink,11.)
            c.line([(0,0),elbow,wrist],p.far if shadow else p.skin,8.)
            c.line([W((1,-3)),W((26,-49)),W((46,-91))],p.far_light if shadow else p.light,1.9)
        wrist_world=add(at,rot(wrist,angle_))
        # Fold the fingers behind the body at rest, open on the upstroke.
        flex=direction*(20.-spread*32.)
        with c.part(name+'_fan',at=wrist_world,degrees=angle_+flex,parent=name,key=('wing_fan',far,view)):
            tips=[W((100,-38)),W((139,20)),W((112,79)),W((64,107)),W((9,100))]
            root=(0.,0.)
            pts=[root,W((5,-11)),W((10,-7)),tips[0]]
            for a,b in zip(tips,tips[1:]):
                pts.extend(bezier(a,mul(a,.55),mul(b,.60),b,n=15)[1:])
            pts.extend([W((-10,37)),root])
            c.poly(pts,col,p.ink,2.3)
            for k,(a,b) in enumerate(zip(tips,tips[1:])):
                middle=mul(add(a,b),.32)
                c.poly([root,mul(a,.79),middle,mul(b,.72)],p.membrane_light if not shadow and k%2==0 else p.membrane_dark,None)
                line(c,[mul(a,.24),mul(a,.58),mul(a,.95)],p.ink,2.5 if k==0 else 2.)
                c.line([root,mul(a,.6),a],p.far if shadow else p.skin,3.5 if k==0 else 2.7)
                c.line([mul(a,.08),mul(a,.62),mul(a,.94)],p.far_light if shadow else p.light,.9)
                line(c,[mul(a,.46),middle,mul(b,.51)],p.membrane_dark,.8)
            c.line([root,mul(tips[-1],.55),tips[-1]],p.skin,2.6)
            # Thumb claw protrudes beyond the wrist, not the membrane tip.
            shape(c,[W((-5,1)),W((-4,-8)),W((4,-20)),W((11,-20)),W((8,-12)),W((7,1))],p.horn,p.ink,1.3)
            c.oval((0,0),5.2,5.5,p.far if shadow else p.skin,p.ink,1.2)

    def leg(self,c,name,top,target,fore,near,view,foot_angle=0.):
        p=self.p; f=view=='front'
        lengths=(46.,47.) if fore else (50.,47.)
        bend=(-1. if fore else 1.) if not f else (-1. if 'far' in name else 1.)
        k,ankle=two_bone_ik_points(top,target,*lengths,bend=bend,fold_margin=5.,extension_margin=.7)
        col,light=(p.skin,p.light) if near or f else (p.far,p.far_light)
        # The visible claws belong to a separate weight-bearing paw.
        with c.part(name+'_paw',at=ankle,degrees=foot_angle,parent=name+'_lower',key=('paw',fore,near,view)):
            if f:
                pts=[(-12,-5),(-15,4),(-12,9),(-4,9),(0,11),(5,9),(13,9),(15,4),(12,-5)]
                toes=(-9,0,9)
            else:
                pts=[(-9,-6),(-12,1),(-9,8),(8,8),(22,7),(25,3),(18,-3),(3,-5)]
                toes=(7,14,21)
            shape(c,pts,col,p.ink,1.65)
            for x in toes:
                c.poly([(x-3,4),(x+3,4),(x+1.8,11)],p.horn,p.ink,.85)
                line(c,[(x-3,-1),(x,1),(x+1,4)],p.shade,1.)
        limb_segment(c,name+'_lower',k,ankle,12.5 if fore else 14.,7.5,col,light,p.ink,parent=name+'_upper')
        # Broad overlapping thigh/shoulder muscles instead of stick limbs.
        d=angle(top,k)-90
        L=lengths[0]; width=18. if fore else 25.
        with c.part(name+'_upper',at=top,degrees=d,parent='torso',key=('upper',fore,near,view)):
            shape(c,[(-width*.68,-13),(-width,-3),(-width*.93,12),(-width*.7,L*.61),(-11,L+4),
                     (10,L+5),(width*.72,L*.60),(width,11),(width*.68,-9),(0,-15)],col,p.ink,1.9)
            shape(c,[(-width*.7,-6),(-width*.77,7),(-width*.47,L*.5),(-5,L*.68),
                     (width*.2,9),(width*.42,-5),(0,-10)],light)
            self.scales(c,[(-width*.42,5),(0,7),(width*.38,5),(-width*.28,18),(width*.22,21)],3.7,p.shade,light)
        return k,ankle

    def state(self,anim,t):
        p=self.p; w=math.tau*t
        moving=anim in ('walk','run'); flying=anim in ('fly','fly_idle','dive','takeoff','jump','fall')
        bob=1.1*math.sin(w); pitch=0.; head=0.; jaw=0.; spread=.10; flap=0.; dead=0.; recoil=0.; attack=0.
        if moving:
            bob=(2. if anim=='walk' else 4.)*math.cos(2*w);pitch=2.5*math.sin(w);head=-pitch*.6
        if flying:
            spread=1. if p.winged else 0.; flap=42*math.sin(w);bob=-30.-9*math.cos(w)
            pitch=-6 if anim in ('fly','fly_idle','takeoff','jump') else 13
            if anim=='takeoff':
                u=smooth_track(t,[(0,0),(.30,0),(1,1)]);bob=4-36*u;spread=.10+.90*u;flap*=u
            elif anim=='jump':bob=-28*math.sin(math.pi*t)
            elif anim=='fall':bob=-10;flap*=.35
            elif anim=='dive':pitch=22*math.sin(math.pi*t);bob=-24
        if anim in ('notice','windup','attack_side','brain_windup','shoot','fire_breath','tail_whip','hit','land'):
            u=math.sin(math.pi*t)
            if anim=='notice':head=-17*u;jaw=8*u;spread=.30*u
            elif anim=='windup':head=-30*u;jaw=30*u;pitch=-5*u;spread=.55*u
            elif anim=='attack_side' and not p.winged:attack=u;head=24*u;jaw=36*u;pitch=7*u
            elif anim=='brain_windup':
                brace = smooth_track(t, [(0.,0.),(.26,.64),(.58,1.),(1.,1.)])
                head = smooth_track(t, [(0.,0.),(.24,-18.),(.62,29.),(1.,29.)])
                pitch = 4. * brace
                jaw, spread = 11. * brace, .1 + .45 * brace
            elif anim=='shoot':
                charge = smooth_track(t, [(0.,1.),(.18,1.),(.42,.80),(.65,.25),(1.,0.)])
                snap = smooth_track(t, [(0.,0.),(.18,0.),(.27,1.),(.36,.55),(.60,0.)])
                bob, pitch = 3. * snap, 4. * charge - 2. * snap
                head, jaw, spread = 29. * charge + 7. * snap, 11. * charge + 31. * snap, .1 + .45 * charge
            elif anim=='fire_breath':
                attack=smooth_track(t,[(0,0),(.25,1),(.75,1),(1,0)])
                jaw=38*attack;head=-8*attack;pitch=3*attack;spread=.45*attack+.1
            elif anim=='tail_whip':recoil=u;pitch=-6*u;spread=.35*u
            elif anim=='hit':pitch=-11*u;head=-13*u;jaw=10*u;recoil=.4*u
            elif anim=='land':bob=13*u;pitch=7*u;spread=.2+.5*u
        if anim in ('death','death_idle'):
            dead=t if anim=='death' else 1.;bob=61*dead;pitch=7*dead;head=22*dead;jaw=16*dead;spread=.15;flap=0.
        return bob,pitch,head,jaw,spread,flap,dead,recoil,attack

    def scene(self,anim,i,n,view='side'):
        p=self.p;t=frame_phase(i,n,anim in LOOPS);w=math.tau*t
        bob,pitch,head,jaw,spread,flap,dead,recoil,attack=self.state(anim,t)
        claw_bite = p.winged and anim == 'attack_side'
        if claw_bite:
            seconds = i * CLAW_BITE_FRAME_MS / 1000
            head = smooth_track(seconds, [(0, 0), (.39, -18), (.61, -10), (.78, 22), (.91, 37), (1.02, 31), (1.39, 0)])
            jaw = smooth_track(seconds, [(0, 4), (.61, 5), (.79, 35), (.85, 30), (.94, 0), (1.07, 0), (1.42, 4)])
            pitch = smooth_track(seconds, [(0, 0), (.39, -5), (.60, 6), (.76, 3), (.93, 10), (1.42, 0)])
            bob = smooth_track(seconds, [(0, 0), (.38, 3), (.61, 5), (.8, 1), (.98, 8), (1.42, 0)])
            attack = smooth_track(seconds, [(0, 0), (.67, 0), (.85, .85), (.98, 1), (1.35, 0)])
        c=PartScene(self,subpixel=True)
        ground_y=GROUND-12.; root=(CX,GROUND-(80. if p.low else 87.)+bob)
        f=view=='front';q=view=='quarter'; moving=anim in ('walk','run')
        airborne=anim in ('fly','fly_idle','dive','jump','fall') or anim=='takeoff' and t>.35
        def B(pt):return add(root,rot(pt,pitch))
        if f:
            legs=[('far_hind',(-43,7),-50,-18,False,False),('near_hind',(43,7),50,-18,False,True),
                  ('far_fore',(-30,8),-34,0,True,False),('near_fore',(30,8),34,0,True,True)]
            tail_root=B((0,8)); tail_angles=(175,182,195,209,222,228,241)
            neck_root=B((0,-24));neck_angles=(-92,-89,-82)
            wing_roots=[('far_wing',B((33,-29)),True),('near_wing',B((-33,-29)),False)]
        else:
            legs=[('far_hind',(-59 if not q else -52,7),-65,-11,False,False),
                  ('far_fore',(57 if not q else 59,0),68,-11,True,False),
                  ('near_hind',(-58 if not q else -38,4),-63 if not q else -41,0,False,True),
                  ('near_fore',(55 if not q else 27,1),64 if not q else 34,0,True,True)]
            tail_root=B((-72 if not q else -62,3))
            tail_angles=(165,170,182,197,211,224,233) if not q else (186,193,215,238,255,269,286)
            neck_root=B((52 if not q else 35,-22))
            neck_angles=(-54,-66,-28) if not p.low else (-22,-35,-15)
            wing_roots=[('far_wing',B((26,-38)),True),('near_wing',B((39 if not q else 6,-27)),False)]
        tail_angles=[a+pitch+5*math.sin(w-j*.55)+recoil*(22-6*j)+dead*(-12+3*j) for j,a in enumerate(tail_angles)]
        neck_angles=[a+pitch+head*(.28+.34*j)+2*math.sin(w-j*.45)+attack*(8 if not f else 0)+dead*(21+12*j) for j,a in enumerate(neck_angles)]
        if f: neck_angles=[a+head*.12 for a in neck_angles]
        tp=chain(tail_root,tuple(x*.48 for x in TAIL_LENGTHS) if f else TAIL_LENGTHS,tail_angles)
        np=chain(neck_root,NECK_LENGTHS,neck_angles)
        for j in reversed(range(len(TAIL_LENGTHS))):
            self.axial(c,f'tail_{j}',tp[j],tp[j+1],TAIL_RADII[j],TAIL_RADII[j+1],f'tail_{j-1}' if j else 'torso',True)
        if p.winged:
            label,at,far=wing_roots[0]
            self.wing(c,label,at,pitch-12-flap*.88-dead*23,spread,far,view)
        def draw_leg(spec):
            name,top,x,depth,fore,near=spec; lift=0.; pa=0.
            if moving:
                off=(.5 if fore else 0.)+(.5 if not near else 0.)
                x,lift,pa=sample_step(t+off,x,20. if anim=='walk' else 32.,19. if anim=='walk' else 30.,stance=STANCE,pitch_per_lift=.4)
            sh=B(top)
            target=(CX+x,ground_y+depth-lift)
            if airborne:
                target=add(sh,(-19 if fore else 8,40 if fore else 34));pa=-22 if fore else 13
            elif dead:
                target=(CX+x+(30 if fore else -25)*dead,ground_y+depth-2*dead);pa=8*dead
            elif claw_bite and fore and near:
                forward = smooth_track(seconds, [(0, 0), (.39, -17), (.52, 13), (.585, 42), (.65, 45), (.76, 23), (.85, 0)])
                lift = smooth_track(seconds, [(0, 0), (.39, 44), (.52, 30), (.585, 23), (.65, 13), (.76, 6), (.85, 0)])
                target = add(target, (forward, -lift))
                pa = smooth_track(seconds, [(0, 0), (.39, -23), (.52, -9), (.65, 17), (.85, 0)])
            elif p.winged and anim == 'windup' and fore and near:
                load = smooth_track(t, [(0, 0), (.58, .85), (1, 1)])
                target = add(target, (-17 * load, -44 * load))
                pa = -23 * load
            elif anim=='attack_side' and fore and near:
                target=add(target,(35*attack,-30*attack));pa=12*attack
            self.leg(c,name,sh,target,fore,near,view,pa)
        for spec in legs[:2]:draw_leg(spec)
        self.torso(c,root,pitch,view)
        # Near wing's root is above the shoulder; its lower edge overlaps the rib cage.
        if p.winged:
            label,at,far=wing_roots[1]
            self.wing(c,label,at,pitch+(12 if f else 9)-flap-dead*40,spread,far,view)
        for spec in legs[2:]:draw_leg(spec)
        if f:
            # True ventral neck projection, not a profile segment rotated up.
            self.front_neck(c,np[-1])
        else:
            for j in reversed(range(len(NECK_LENGTHS))):
                self.axial(c,f'neck_{j}',np[j],np[j+1],NECK_RADII[j],NECK_RADII[j+1],f'neck_{j-1}' if j else 'torso')
        # The head pitch is independent of the last neck bone, with its own jaw.
        head_pitch=0. if f else pitch+head*.55+dead*21-attack*3
        self.head(c,np[-1],head_pitch,view,jaw,anim in ('hit','death','death_idle') or anim=='idle' and i==8)
        if p.winged and anim in ('brain_windup', 'shoot', 'fire_breath'):
            end=67. if view=='side' else 49.
            mouth=add(np[-1],rot((end-6,20),head_pitch))
            if anim=='fire_breath' and .28<t<.80:
                self.breath(c,mouth,head_pitch+8.,int(t*10)%4,True)
            else:
                heat = ((anim == 'brain_windup' and i >= 4) or (anim == 'shoot' and i <= BREATH_RELEASE+1))
                if heat:
                    flare = anim=='shoot' and i >= BREATH_RELEASE
                    with c.part('mouth_heat',at=mouth,degrees=head_pitch,parent='head',key=('mouth_heat',flare)):
                        c.oval((-13,0),10,6,'#f48a37',None)
                        c.oval((-8,0),8 if flare else 4,4 if flare else 2,'#ffe19a',None)
                        if flare:
                            c.poly([(-5,-4),(11,-2),(17,2),(2,5),(-5,2)],'#ffd080',None)
        return c

    def pose(self,anim,i,n,view='side'):
        return self.scene(anim,i,n,view).finish(ground_lock=anim in ('death','death_idle'))

    def claw_bite_hitbox(self):
        count = next(count for row, count, _ in self.base_rows if row == 'attack_side')
        frames = [{'poly': []} for _ in range(count)]
        claw = {'near_fore_paw': [(-4, -5), (13, -5), (25, 3), (23, 9), (8, 11), (-4, 7)]}
        bite = {
            'head': [(27, -16), (59, -16), (72, 1), (60, 13), (28, 14)],
            'jaw': [(27, -8), (67, -1), (60, 13), (27, 19)],
        }
        for active_frames, outlines in ((CLAW_CONTACT, claw), (BITE_CONTACT, bite)):
            for index in active_frames:
                scene = self.scene('attack_side', index, count)
                frames[index]['poly'] = convex_hull(
                    add(tuple(x / scene.s for x in part.at), rot(point, part.degrees))
                    for part in scene.ops if part.name in outlines
                    for point in outlines[part.name]
                )
        return {'frames': frames, 'poly': convex_hull(point for frame in frames for point in frame['poly'])}

    def render_frame(self, row, index, count):
        # Keep the original ground-lock for the collapse poses; all other
        # clips and mirrored rows use the common DragonArt implementation.
        source = self.mirror_of.get(row, row)
        if source in ('death', 'death_idle'):
            frame = self.pose(source, index, count)
            return reflect(self, frame) if row in self.mirror_of else frame
        else:
            return super().render_frame(row, index, count)
