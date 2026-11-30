"""Shared equine anatomy and pose authoring for horse, unicorn and kelpie.

Derived from the original kelpie rig. Species own palettes and optional
anatomical attachments; gait, IK and publication are shared. No gameplay
movement, swimming physics, or magic is implemented here.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from ._magic_character_art import add, sub, rot, bezier, track, phase, mix
from ._part_scene import PartScene
from ._rat_parts import limb_segment
from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...rigbuild.quadruped import gait, WALK_PHASES, GALLOP_PHASES
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (400, 332)
GROUND = 306.
BODY_BOX = (118, 110, 276, 307)
COMMON_ROWS = [('idle',12,120), ('walk',12,90), ('run',16,60),
        ('swim_idle',12,100), ('swim',16,75), ('notice',6,85),
        ('windup',10,75), ('attack_side',12,60), ('rear',12,75),
        ('kick',12,65), ('jump',8,75), ('fall',8,80), ('hit',6,80),
        ('death',12,100), ('death_idle',1,200), ('turnaround',5,100)]
LOOPS = {'idle','walk','run','swim_idle','swim','fall','death_idle'}
COMMON_TWEENS = ['idle','walk','run','swim_idle','swim','fall']

_DEFAULT_EDGE=object()

@dataclass(frozen=True)
class Palette:
    INK: str
    COAT: str
    LIGHT: str
    SHADE: str
    FAR: str
    HIGHLIGHT: str
    MUZZLE: str
    HOOF: str
    HOOF_L: str
    MANE: str
    MANE_D: str
    MANE_L: str
    SEA: str
    FIN: str
    EYE: str
    MOUTH: str
    TEETH: str


PALETTES = {
    'horse': Palette('#35251f','#935b3d','#b77b50','#71412f','#694332',
        '#c58f63','#d8b28b','#322c29','#60524b','#493027','#33221f',
        '#79503a','#b88d68','#a47962','#a46533','#633c3b','#efe1c6'),
    'unicorn': Palette('#4b405b','#e8e5e8','#fff7f4','#bcb2cf','#a69db6',
        '#f9f2fb','#f1dce0','#776983','#b6a6c5','#a89bd4','#7666a5',
        '#d9c9ed','#f4e4fa','#b999a8','#6e94b8','#985f79','#fff4e2'),
    'kelpie': Palette('#19252c','#364b53','#536b70','#293e48','#2b3c45',
        '#78918f','#809a96','#253137','#556769','#234d4d','#183a40',
        '#427e73','#8ac8ac','#588c85','#d6ef9e','#462e39','#e0d9bd'),
}


class EquineArt:
    def __init__(self, species):
        self.TARGET_NAME = species
        self.aquatic = species == 'kelpie'
        self.unicorn = species == 'unicorn'
        self.p = PALETTES[species]
        # Extra tail clearance only where the aquatic anatomy requires it.
        self.x_offset = 48 if self.aquatic else 0
        self.y_offset = 32 if self.unicorn else 0
        self.FRAME_SIZE = (FRAME_SIZE[0]+2*self.x_offset, FRAME_SIZE[1]+self.y_offset)
        self.GROUND = GROUND + self.y_offset
        self.BODY_BOX = (BODY_BOX[0]+self.x_offset, BODY_BOX[1]+self.y_offset, BODY_BOX[2]+self.x_offset, BODY_BOX[3]+self.y_offset)
        # Horses can paddle too, so all three have authored swimming clips.
        self.ROWS = list(COMMON_ROWS)
        self.TWEENS = list(COMMON_TWEENS)
        self.ACTOR_METADATA = self.metadata()

    def metadata(self):
        species = self.TARGET_NAME
        traits = ['animal','quadruped','horse','no_hands']
        traits += ['pvn','pirate','aquatic','amphibious'] if self.aquatic else ['fantasy','magical'] if self.unicorn else ['domestic']
        desc = {
            'horse': 'Chestnut horse with a dark flowing mane, natural hooves and a cream muzzle blaze.',
            'unicorn': 'Pale unicorn with lavender mane, a spiral ivory-gold horn and silver hooves.',
            'kelpie': 'Dark amphibious horse with kelp mane, scaled rump, muscular fish tail, dorsal fins and webbed hind feet.',
        }[species]
        return {
            'actor': {'character_id': species, 'display_name': species.title()},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': traits},
            'capabilities': {'traversal': {'walk': True, 'jump': True, 'swim': True}},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': {k: {'animation': a, 'events': []} for k,a in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
                ('locomotion.swim','swim'),('locomotion.jump','jump'),('locomotion.fall','fall'),
                ('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side'),
                ('combat.hurt','hit'),('combat.death','death'))},
            'tags': traits,
            'authoring_description': desc,
            'gameplay_description': 'Equine walking, galloping, paddling, rearing, biting and kicking poses; behavior is supplied by the game.',
        }

    def shape(self,c,start,*segs,fill,edge=_DEFAULT_EDGE,w=1.6):
        if edge is _DEFAULT_EDGE: edge=self.p.INK
        pts=[start]
        for a,b,d in segs: pts.extend(bezier(pts[-1],a,b,d,n=12)[1:])
        c.poly(pts,fill,edge,w)


    def stroke(self,c,start,*segs,color,width=1.2):
        pts=[start]
        for a,b,d in segs: pts.extend(bezier(pts[-1],a,b,d,n=12)[1:])
        c.line(pts,color,width)


    def torso(self,c,at,pitch,view):
        with c.part('torso',key=('torso',view),at=at,degrees=pitch):
            if view=='front':
                self.shape(c,(-24,-36),((-38,-29),(-39,-7),(-35,13)),((-30,36),(-14,43),(0,43)),((14,43),(30,36),(35,13)),((39,-7),(38,-29),(24,-36)),((10,-42),(-10,-42),(-24,-36)),fill=self.p.COAT)
                self.shape(c,(-21,-27),((-30,-12),(-24,8),(-12,25)),((-7,34),(7,34),(12,25)),((24,8),(30,-12),(21,-27)),((8,-32),(-8,-32),(-21,-27)),fill=self.p.LIGHT,edge=None)
                self.stroke(c,(0,-19),((-2,-1),(-2,18),(0,31)),color=self.p.SHADE,width=1.6)
                return
            q=view=='quarter'
            back=-55 if q else -65
            front=52 if q else 64
            self.shape(c,(back,-15),((back-5,-33),(back+8,-42),(back+26,-38)),((-18,-32),(5,-35),(25,-41)),((42,-45),(front,-33),(front+2,-14)),((front+8,10),(front-7,34),(front-25,37)),((10,47),(-13,43),(-32,34)),((back+12,35),(back-5,17),(back,-15)),fill=self.p.COAT,w=2)
            self.shape(c,(back+4,-18),((back+10,-34),(back+23,-34),(back+34,-27)),((-12,-23),(18,-28),(30,-34)),((43,-38),(52,-30),(54,-20)),((35,-20),(16,-12),(-8,-12)),((-28,-12),(back+16,-23),(back+4,-18)),fill=self.p.LIGHT,edge=None)
            self.shape(c,(back+5,7),((back+22,18),(-31,22),(-12,22)),((15,26),(31,24),(front-2,7)),((front-6,27),(front-21,34),(front-30,35)),((8,43),(-12,39),(-33,32)),((back+12,28),(back+4,17),(back+5,7)),fill=self.p.SHADE,edge=None)
            self.stroke(c,(back+18,-23),((back+31,-22),(back+37,-6),(back+24,7)),color=self.p.HIGHLIGHT,width=1.6)
            self.stroke(c,(26,-23),((41,-19),(44,4),(30,21)),color=self.p.SHADE,width=2.0)
            self.stroke(c,(-20,26),((-9,32),(11,32),(20,28)),color=self.p.HIGHLIGHT,width=1.0)
            if self.aquatic:
                # Overlapping scale rows cover the rump, not the entire horse.
                for row, y in enumerate(range(-25, 27, 9)):
                    for x in range(int(back)+9+(row%2)*5,-12,10):
                        if y>17 and x<back+18: continue
                        self.stroke(c,(x-5,y-2),((x-3,y+4),(x+2,y+4),(x+5,y-2)),color=self.p.MANE_L,width=1.25)
                # A dorsal membrane at the croup blends into the tail anatomy.
                self.shape(c,(back+3,-26),((back-1,-41),(back-3,-52),(back-10,-57)),((back+7,-53),(back+21,-51),(back+30,-40)),((back+38,-52),(back+51,-46),(back+56,-35)),((back+40,-29),(back+17,-27),(back+3,-26)),fill=self.p.FIN,w=1.5)
                for x in (back+3,back+24,back+43):
                    c.line([(x,-31),(x-8,-46)],self.p.SEA,1.1)
            else:
                self.stroke(c,(back+19,-18),((back+29,-12),(back+29,8),(back+19,19)),color=self.p.SHADE,width=1.25)


    def tail(self,c,at,pitch,view,wave,swimming):
        if self.aquatic:
            self.fish_tail(c,at,pitch,view,wave,swimming)
            return
        # Two overlapping, tapered horsehair locks with a soft joint.
        a=pitch+wave+(48 if swimming else 0)
        if view=='front': a-=14
        with c.part('tail_root',key=('tail_root',view),at=at,degrees=a):
            self.shape(c,(7,-7),((-13,-18),(-30,-1),(-32,17)),((-36,35),(-26,47),(-42,65)),((-29,62),(-17,54),(-15,43)),((-8,29),(-5,9),(7,4)),((12,1),(12,-4),(7,-7)),fill=self.p.MANE,w=1.7)
            self.stroke(c,(2,-4),((-22,1),(-23,20),(-26,35)),((-28,48),(-33,53),(-37,58)),color=self.p.MANE_L,width=1.9)
        joint=add(at,rot((-26,36),a))
        with c.part('tail_tip',key=('tail_tip',view),at=joint,degrees=a+wave*.65):
            self.shape(c,(8,-15),((-4,-21),(-14,-7),(-15,10)),((-15,30),(-28,47),(-48,52)),((-31,55),(-15,47),(-9,37)),((-12,50),(-23,60),(-31,64)),((-5,60),(12,37),(10,19)),((13,5),(13,-9),(8,-15)),fill=self.p.MANE)
            self.stroke(c,(-1,-11),((-12,2),(-4,21),(-13,37)),((-22,47),(-27,49),(-39,51)),color=self.p.MANE_L,width=2.0)
            self.stroke(c,(4,-5),((6,14),(1,34),(-18,53)),color=self.p.MANE_D,width=1.4)


    def fish_tail(self,c,at,pitch,view,wave,swimming):
        """Muscular fish tail, with independently posed peduncle and fluke.

        Local x points toward the head. The front view has authored shorter
        segment lengths and a narrower fluke, not a scaled side-view raster.
        """
        front=view=='front'; quarter=view=='quarter'
        lengths=(22,20,16) if front else (36,28,22) if quarter else (45,36,28)
        # Droop on land; swim with a nearly horizontal traveling bend.
        a=pitch+wave+(0 if swimming else -28)
        if front: a-=12
        widths=(16,12,7,4) if front else (22,15,9,5)
        for j,L in enumerate(lengths):
            ra,rb=widths[j:j+2]
            angle=a+(0 if j==0 else wave*(.6 if j==1 else 1.15))
            if j==1 and not swimming:angle+=16
            if j==2 and not swimming:angle+=25
            with c.part(('tail_root','tail_mid','tail_tip')[j],key=('fish_tail',view,j),at=at,degrees=angle):
                # The overlapping skin has no transverse seam outline.
                top=bezier((7,-ra),(-L*.18,-ra-1),(-L*.75,-rb),(-L-4,-rb),n=15)
                bottom=bezier((7,ra),(-L*.18,ra),(-L*.75,rb),(-L-4,rb),n=15)
                c.poly(top+bottom[::-1],self.p.COAT,None)
                c.line(top,self.p.INK,1.6);c.line(bottom,self.p.INK,1.6)
                c.poly([mix(x,y,.56) for x,y in zip(top,bottom)]+bottom[::-1],self.p.FIN,None)
                c.line(bottom,self.p.INK,1.6)
                self.stroke(c,(2,-ra*.60),((-L*.25,-ra*.65),(-L*.7,-rb*.60),(-L,-rb*.62)),color=self.p.HIGHLIGHT,width=1.5)
                for x in range(-6,-L+1,-9):
                    r=ra+(rb-ra)*(-x/L)
                    self.stroke(c,(x+2,-r*.52),((x-4,-r*.48),(x-4,r*.05),(x+2,r*.20)),color=self.p.MANE_L,width=1.05)
                if j<2:
                    self.shape(c,(-3,-ra+2),((-L*.25,-ra-9),(-L*.55,-ra-12),(-L*.80,-ra-18)),((-L*.69,-ra-6),(-L*.95,-rb-7),(-L,-rb)),((-L*.6,-rb+2),(-L*.23,-ra+5),(-3,-ra+2)),fill=self.p.FIN,w=1.25)
            at=add(at,rot((-L,0),angle))
        with c.part('tail_fluke',key=('fluke',view),at=at,degrees=angle+wave*.6):
            span=23 if front else 33
            self.shape(c,(6,-5),((-3,-8),(-12,-span+1),(-34,-span)),((-28,-span*.48),(-28,-8),(-17,-1)),((-27,8),(-32,span*.56),(-38,span*.85)),((-14,span*.87),(-6,12),(6,5)),((9,2),(9,-2),(6,-5)),fill=self.p.FIN,w=1.8)
            self.shape(c,(1,-3),((-9,-9),(-16,-span*.76),(-28,-span*.83)),((-20,-span*.4),(-18,-8),(-13,-1)),((-16,6),(-22,span*.48),(-30,span*.69)),((-12,span*.54),(-7,8),(1,3)),((4,0),(4,-1),(1,-3)),fill=self.p.SEA,edge=None)
            for x,y in ((-30,-span+4),(-25,-span*.45),(-30,span*.62),(-35,span*.8)):
                self.stroke(c,(0,0),((-8,y*.28),(-15,y*.76),(x,y)),color=self.p.MANE_D,width=1.2)


    def neck(self,c,base,pitch,view,sway):
        q=view=='quarter'; f=view=='front'
        with c.part('neck',key=('neck',view),at=base,degrees=pitch):
            if f:
                self.shape(c,(-17,-80),((-24,-65),(-32,-36),(-31,-8)),((-29,14),(-16,25),(0,27)),((16,25),(29,14),(31,-8)),((32,-36),(24,-65),(17,-80)),((8,-89),(-8,-89),(-17,-80)),fill=self.p.COAT,w=1.8)
                self.shape(c,(-12,-67),((-18,-48),(-15,-19),(-11,1)),((-7,12),(7,12),(11,1)),((15,-19),(18,-48),(12,-67)),((6,-74),(-6,-74),(-12,-67)),fill=self.p.LIGHT,edge=None)
            else:
                topx=12 if q else 18
                self.shape(c,(topx-18,-79),((topx-34,-63),(-37,-26),(-31,5)),((-25,20),(0,31),(17,21)),((30,8),(29,-16),(23,-39)),((22,-54),(topx+21,-66),(topx+20,-77)),((topx+12,-89),(topx-8,-89),(topx-18,-79)),fill=self.p.COAT,w=1.9)
                self.shape(c,(topx-15,-76),((topx-26,-54),(-20,-30),(-17,-3)),((-12,9),(0,15),(11,9)),((2,-5),(4,-27),(12,-45)),((18,-62),(18,-72),(topx+7,-79)),((topx+1,-85),(topx-10,-81),(topx-15,-76)),fill=self.p.LIGHT,edge=None)
                self.stroke(c,(22,-48),((14,-31),(25,-17),(22,-6)),color=self.p.SHADE,width=2.)
                self.stroke(c,(-16,-18),((-10,-7),(-3,0),(6,3)),color=self.p.HIGHLIGHT,width=1.3)
        # The neck carries the roots of three independent locks.
        roots=[(-6,-70),(-18,-46),(-25,-20)] if not f else [(-17,-66),(17,-53),(-15,-22)]
        for j,p in enumerate(roots):
            a=pitch+sway*(1+j*.18)+(12 if f and j==1 else -5)
            root=add(base,rot(p,pitch))
            with c.part(f'mane_{j}',key=('mane',view,j),at=root,degrees=a):
                s=1 if not(f and j==1) else -1
                def P(x,y):return (s*x,y)
                pts=[P(5,-15),P(-6,-20),P(-19,-15),P(-22,-4),
                     P(-26,13),P(-21,23),P(-33,35),
                     P(-39,41),P(-42,45),P(-48,49),
                     P(-27,47),P(-20,38),P(-17,27),
                     P(-16,39),P(-20,51),P(-31,63),
                     P(-9,54),P(-3,39),P(1,21),
                     P(7,8),P(11,-9),P(5,-15)]
                self.shape(c,pts[0],*(tuple(pts[k:k+3]) for k in range(1,len(pts),3)),fill=self.p.MANE if j==0 else self.p.MANE_D)
                self.stroke(c,P(1,-10),(P(-14,-7),P(-11,13),P(-20,27)),(P(-26,37),P(-33,43),P(-40,46)),color=self.p.MANE_L,width=2.)
                self.stroke(c,P(-4,0),(P(-16,17),P(-7,36),P(-24,57)),color=self.p.SEA if self.aquatic else self.p.MANE_L,width=1.1)
        return add(base,rot((0 if f else 12 if q else 18,-78),pitch))


    def ear(self,c,name,at,angle,near,front):
        with c.part(name,key=('ear',near,front),at=at,degrees=angle):
            self.shape(c,(-7,4),((-13,-8),(-10,-23),(-4,-29)),((3,-25),(9,-10),(8,1)),((7,8),(-2,10),(-7,4)),fill=self.p.COAT if near else self.p.FAR)
            self.shape(c,(-5,1),((-8,-6),(-7,-17),(-4,-22)),((1,-16),(4,-9),(4,-2)),((3,3),(-2,4),(-5,1)),fill=self.p.FIN,edge=None)
            c.line([(-5,-1),(-6,-12),(-4,-20)],self.p.SEA if self.aquatic else self.p.HIGHLIGHT,1.1)


    def head(self,c,at,angle,view,jaw,blink,ear_sway):
        f=view=='front';q=view=='quarter'
        def H(p):return add(at,rot(p,angle))
        ears=[(-14,-16),(14,-16)] if f else [(-13,-15),(-2,-19)]
        for j,p in enumerate(ears):
            self.ear(c,'ear_far' if j==0 else 'ear_near',H(p),angle+ear_sway+(-19 if j==0 else 9),j==1,f)
        # Draw the jaw below the fixed muzzle. The hinge sits behind the cheek.
        pivot=(0,11) if f else (1,9)
        with c.part('jaw',key=('jaw',view),at=H(pivot),degrees=angle+(0 if f else jaw)):
            if f:
                self.shape(c,(-16,1),((-20,11),(-17,21),(-10,26)),((-4,30),(4,30),(10,26)),((17,21),(20,11),(16,1)),((6,-3),(-6,-3),(-16,1)),fill=self.p.MUZZLE)
            else:
                end=30 if q else 43
                self.shape(c,(-11,-4),((-5,-9),(5,-5),(12,0)),((20,7),(end-5,10),(end,16)),((end+1,24),(end-7,28),(end-15,25)),((13,20),(0,16),(-8,10)),((-13,6),(-14,0),(-11,-4)),fill=self.p.SHADE)
                c.line([(6,2),(end-6,11),(end,14)],self.p.MOUTH,2.6)
                for x in (end-11,end-18):
                    c.poly([(x,9),(x+4,10),(x+2,15)] if self.aquatic else [(x,9),(x+4,10),(x+4,13),(x,12)],self.p.TEETH,None)
        with c.part('head',key=('head',view,blink),at=at,degrees=angle):
            if f:
                self.shape(c,(0,-25),((18,-28),(27,-15),(24,0)),((21,14),(23,23),(18,32)),((12,41),(-12,41),(-18,32)),((-23,23),(-21,14),(-24,0)),((-27,-15),(-18,-28),(0,-25)),fill=self.p.COAT,w=1.8)
                self.shape(c,(-5,-20),((-10,-5),(-6,8),(-10,17)),((-17,21),(-18,32),(-10,35)),((-3,40),(3,40),(10,35)),((18,32),(17,21),(10,17)),((6,8),(10,-5),(5,-20)),((3,-24),(-3,-24),(-5,-20)),fill=self.p.MUZZLE if not self.aquatic else self.p.LIGHT,edge=None)
                c.oval((0,28),18,10,self.p.MUZZLE,self.p.INK,1.2)
                for s in (-1,1):
                    x=s*16
                    if blink:c.line([(x-5,-4),(x,-2),(x+4,-4)],self.p.INK,1.6)
                    else:
                        c.oval((x,-5),5.8,4.3,self.p.EYE,self.p.INK,1.2,angle=s*16)
                        c.oval((x,-5),2.3,2.1 if not self.aquatic else 1.4,self.p.INK,None)
                        c.disk((x-1,-6),.8,'#ffffff',None)
                    c.oval((s*9,26),4,2.7,self.p.INK,None,angle=-s*20)
                c.line([(-12,34),(0,35),(12,34)],self.p.INK,1.25)
            else:
                end=39 if q else 52
                self.shape(c,(-22,-10),((-23,-25),(-8,-30),(7,-25)),((17,-22),(20,-10),(26,-2)),((33,7),(end-5,6),(end,13)),((end+3,21),(end-2,27),(end-11,27)),((end-24,27),(14,20),(3,17)),((-13,15),(-21,6),(-22,-10)),fill=self.p.COAT,w=1.9)
                self.shape(c,(-13,-21),((-2,-25),(11,-20),(16,-12)),((25,4),(33,10),(end-7,13)),((end-14,19),(end-25,15),(15,7)),((10,-4),(1,-9),(-13,-21)),fill=self.p.LIGHT,edge=None)
                self.shape(c,(end-17,10),((end-10,8),(end-2,10),(end,13)),((end+3,21),(end-2,27),(end-11,27)),((end-17,26),(end-22,23),(end-21,18)),((end-21,15),(end-19,12),(end-17,10)),fill=self.p.MUZZLE,edge=None)
                self.stroke(c,(-14,-3),((-13,6),(-3,11),(7,10)),color=self.p.SHADE,width=2.4)
                if not self.aquatic:
                    self.shape(c,(4,-23),((14,-23),(19,-11),(26,-1)),((35,6),(end-8,8),(end-3,14)),((end-8,17),(end-17,14),(end-21,10)),((24,6),(13,-11),(4,-23)),fill=self.p.MUZZLE,edge=None)
                c.oval((end-7,16),4.6,3.1,self.p.INK,None,angle=-24)
                c.line([(end-13,24),(end-4,24)],self.p.INK,1.2)
                if q and not blink:
                    c.oval((-11,-11),3.8,3.5,self.p.EYE,self.p.INK,1.)
                    c.oval((-10,-11),1.7,1.2,self.p.INK,None)
                if blink:c.line([(0,-13),(5,-10),(11,-12)],self.p.INK,1.5)
                else:
                    c.oval((5,-12),6.3,4.5,self.p.EYE,self.p.INK,1.4,angle=12)
                    c.oval((5,-12),2.8,2.6 if not self.aquatic else 1.5,self.p.INK,None)
                    c.disk((3.3,-13.5),.9,'#ffffff',None)
                    self.stroke(c,(-3,-17),((2,-20),(9,-19),(13,-14)),color=self.p.INK,width=1.8)
                self.stroke(c,(9,-5),((15,1),(14,7),(9,11)),color=self.p.HIGHLIGHT,width=1.1)
            # Forelock lies over the poll rather than hiding the eye.
            self.shape(c,(-13,-23),((-9,-35),(8,-33),(13,-25)),((12,-18),(8,-18),(6,-9)),((2,-12),(-2,-15),(-4,-14)),((-6,-9),(-12,-13),(-14,-16)),((-16,-18),(-16,-21),(-13,-23)),fill=self.p.MANE_D)
            self.stroke(c,(-9,-24),((-4,-29),(3,-24),(5,-18)),color=self.p.MANE_L,width=1.8)

        if self.unicorn:
            root=(0,-22) if f else (12,-20) if q else (17,-19)
            with c.part('horn',key=('horn',view),at=H(root),degrees=angle):
                tip=(0,-47) if f else (15,-45) if q else (24,-43)
                self.shape(c,(-7,2),((-5,-17),(tip[0]-3,-32),tip),((tip[0]+1,-34),(11,-8),(7,2)),((4,7),(-4,7),(-7,2)),fill='#dfc899',w=1.4)
                self.stroke(c,(-3,0),((1,-18),(tip[0]-1,-34),tip),color='#fff4d2',width=2.0)
                for t in (.20,.37,.55,.72,.87):
                    x,y=mix((0,0),tip,t); r=6.5*(1-t)
                    c.line([(x-r,y-2),(x+r,y+2)],'#987b65',1.0)


    def leg(self,c,name,top,goal,view,near,fore,swimming,fold=0.,kick=0.):
        col=self.p.COAT if near else self.p.FAR; hi=self.p.LIGHT if near else self.p.SHADE
        f=view=='front'
        # Equine forelimb: a rearward elbow and a carpus that folds forward.
        # Hindlimb: stifle forward, hock behind the fetlock. The cannon is a
        # third link. Use the shared two-bone solver for the upper chain.
        if f:
            l1,l2,l3=(30.,34.,35.)
            shift=0.0 if fore else (-4 if name.startswith('far') else 4)
            distal=add(goal,(shift,-l3))
            knee,hock=two_bone_ik_points(top,distal,l1,l2,bend=-1 if top[0]<192+self.x_offset else 1,extension_margin=.6)
        elif fore:
            l1,l2,l3=29.,33.,37.
            delta=sub(goal,top)
            # Elbow follows shoulder and turns back as the hoof is lifted.
            # The cannon is nearly vertical during support; swing and paddle
            # motion rotate it from the fetlock toward the carpus.
            swing=max(0.,self.GROUND-9-goal[1])
            angle=min(38,max(-32,delta[0]*.9))*min(1.,swing/20.)
            if swimming: angle=40+min(20,max(-25,delta[0]*.4))
            distal=add(goal,rot((0,-l3),angle))
            knee,hock=two_bone_ik_points(top,distal,l1,l2,bend=-1,extension_margin=.7,fold_margin=9.)
        else:
            l1,l2,l3=35.,37.,39.
            distal=add(goal,rot((-8,-38),min(42,max(-35,(goal[0]-top[0])*.45))+(28 if swimming else 0)))
            knee,hock=two_bone_ik_points(top,distal,l1,l2,bend=1,extension_margin=.7,fold_margin=10.)
        # Follow the actual returned joint, not the unattainable IK target.
        # The lower link keeps its length at every phase.
        dx,dy=sub(goal,hock); mag=max(.001,math.hypot(dx,dy)); ankle=add(hock,(dx*l3/mag,dy*l3/mag))
        limb_segment(c,name+'_upper',top,knee,12.5 if not fore else 9.5,7.5 if not fore else 6.5,col,hi,self.p.INK)
        limb_segment(c,name+'_middle',knee,hock,7.8 if not fore else 6.5,4.4,col,hi,self.p.INK)
        limb_segment(c,name+'_cannon',hock,ankle,4.5,3.8,col,hi,self.p.INK)
        a=math.degrees(math.atan2(-dx,dy))
        if self.aquatic:
            with c.part(name+'_fetlock_fin',key=('fetlock',near,view,fore),at=add(ankle,rot((0,-5),a)),degrees=a):
                if f:
                    c.poly([(-5,-9),(-12,-3),(-10,3),(-5,5),(0,2),(5,5),(10,3),(12,-3),(5,-9)],self.p.FIN,self.p.INK,1.05)
                    c.line([(-8,-2),(-3,2)],self.p.SEA,1.)
                    c.line([(8,-2),(3,2)],self.p.SEA,1.)
                else:
                    self.shape(c,(-3,-13),((-8,-10),(-13,-12),(-16,-18)),((-13,-5),(-15,2),(-8,6)),((-2,5),(2,0),(3,-5)),((2,-9),(-1,-13),(-3,-13)),fill=self.p.FIN if near else self.p.MANE, w=1.0)
                    c.line([(-12,-10),(-8,-4),(-5,0)],self.p.SEA if near else self.p.MANE_L,1.0)
            if not fore and not f:
                with c.part(name+'_paddle',key=('paddle',near),at=add(ankle,rot((0,-14),a)),degrees=a):
                    self.shape(c,(-1,-22),((-8,-18),(-16,-19),(-24,-27)),((-21,-13),(-25,-3),(-16,7)),((-9,12),(-3,10),(0,4)),((3,-6),(4,-16),(-1,-22)),fill=self.p.FIN if near else self.p.MANE,w=1.2)
                    for x,y in ((-21,-20),(-21,-5),(-14,6)):
                        c.line([(-1,-14),(-8,-8),(x,y)],self.p.SEA if near else self.p.MANE_L,1.0)
        # Hooves stay level in stance; turn them during airborne motion.
        with c.part(name+'_hoof',key=('hoof',view,near,fore),at=ankle,degrees=(a*.72 if swimming or fold>.2 else 0.)):
            if f:
                pts=[(-5,-5),(5,-5),(8,6),(6,9),(-6,9),(-8,6)]
            else:
                pts=[(-4,-6),(4,-5),(11,6),(10,9),(-6,9),(-7,5)]
            if self.aquatic and not fore:
                # Broad webbed hind feet still carry weight on shore.
                pts=[(-6,-7),(5,-6),(16,4),(16,9),(-11,9),(-12,5)] if not f else [(-5,-7),(5,-7),(15,5),(10,9),(-10,9),(-15,5)]
            c.poly(pts,self.p.HOOF,self.p.INK,1.3)
            c.line([pts[-2],pts[-3]],self.p.HOOF_L,1.1)
            c.line([(-3,-3),(3,-2)],self.p.HOOF_L,1.0)
            if self.aquatic and not fore:
                for x in (-6,0,7):c.line([(0,-3),(x,7)],self.p.FIN,1.1)


    def pose(self,anim,i,n,view='side'):
        t=phase(i,n,anim in LOOPS); w=math.tau*t
        c=PartScene(self,subpixel=True)
        bob=pitch=lean=head_pitch=neck_pitch=jaw=fold=kick=0.; blink=False
        swim=anim in ('swim','swim_idle'); g={}; rear=0.
        rest={'far_hind':135.,'near_hind':129.,'far_fore':242.,'near_fore':254.}
        if anim=='idle': bob=1.0*math.sin(w);head_pitch=2.5*math.sin(w);blink=i==8
        elif anim in ('walk','run'):
            run=anim=='run'; g=gait(t,rest_x=rest,stride=50 if run else 29,lift=26 if run else 15,bob=10 if run else 4,sway=7 if run else 2.8,phases=GALLOP_PHASES if run else WALK_PHASES)
            bob=g['root_y'];pitch=g['pelvis'];head_pitch=g['head'];neck_pitch=g['neck']*.7
        elif swim:
            bob=-19+3*math.sin(w);pitch=-4+4*math.sin(w);neck_pitch=42 if anim=='swim' else 17;head_pitch=-14
        elif anim=='notice':
            k=math.sin(math.pi*t);neck_pitch=-12*k;head_pitch=-10*k;lean=-3*k
        elif anim=='windup':
            k=track(t,[(0,0),(.65,1),(1,1)]);pitch=5*k;neck_pitch=21*k;head_pitch=6*k;lean=-8*k;jaw=12*k
        elif anim=='attack_side':
            k=track(t,[(0,1),(.16,.65),(.34,0),(1,0)]);reach=track(t,[(0,0),(.25,1),(.5,.6),(1,0)])
            pitch=8*k-5*reach;neck_pitch=23*k+23*reach;head_pitch=9*k-8*reach;lean=18*reach-6*k;jaw=35*reach
        elif anim=='rear':
            rear=track(t,[(0,0),(.28,1),(.65,.88),(1,0)]);pitch=-29*rear;bob=-18*rear;neck_pitch=-9*rear;head_pitch=10*rear;jaw=15*rear
        elif anim=='kick':
            kick=track(t,[(0,0),(.25,.5),(.40,1),(.68,.2),(1,0)]);pitch=13*kick;neck_pitch=10*kick;head_pitch=-9*kick;bob=-6*kick
        elif anim in ('jump','fall'):
            fold=.75 if anim=='jump' else .4;pitch=-13 if anim=='jump' else 7;bob=-16;neck_pitch=7;head_pitch=-4
        elif anim=='hit':
            k=math.sin(math.pi*t);pitch=-11*k;neck_pitch=-16*k;head_pitch=-12*k;lean=-10*k;blink=k>.35;jaw=15*k
        elif anim in ('death','death_idle'):
            fold=track(t,[(0,0),(.35,.35),(.76,1),(1,1)]) if anim=='death' else 1.
            bob=65*fold;pitch=10*fold;neck_pitch=54*fold;head_pitch=8*fold;blink=fold>.4
        else: raise ValueError(anim)
        if view=='side':
            origin=(192+lean,197+bob);roots={'far_hind':(-46,-2),'near_hind':(-51,5),'far_fore':(45,-1),'near_fore':(50,4)};tail_root=(-63,-25);neck_root=(44,-14)
        elif view=='quarter':
            origin=(192,197);roots={'far_hind':(-35,-5),'near_hind':(-44,5),'far_fore':(40,-6),'near_fore':(30,5)};rest={'far_hind':158.,'near_hind':143.,'far_fore':240.,'near_fore':225.};tail_root=(-54,-25);neck_root=(32,-16)
        else:
            origin=(192,197);roots={'far_hind':(-27,-4),'near_hind':(27,-4),'far_fore':(-15,4),'near_fore':(15,4)};rest={'far_hind':162.,'near_hind':222.,'far_fore':174.,'near_fore':210.};tail_root=(-12,-30);neck_root=(0,-17)
        origin=add(origin,(self.x_offset,self.y_offset))
        rest={name:x+self.x_offset for name,x in rest.items()}
        if g:
            g={name:(x+self.x_offset if name.endswith('_x') else x) for name,x in g.items()}
        def B(p):return add(origin,rot(p,pitch))
        if self.aquatic:
            tail_root={'side':(-53,-13),'quarter':(-46,-12),'front':(-7,-27)}[view]
        self.tail(c,B(tail_root),pitch,view,(15 if swim and self.aquatic else 6)*math.sin(w-.5)+(20 if anim=='run' and not self.aquatic else 0),swim)
        def L(name):
            fore=name.endswith('fore');near=name.startswith('near');top=B(roots[name])
            gx=g.get(name+'_x',rest[name]);gy=self.GROUND-9-(0 if near else 5)-g.get(name+'_lift',0)
            if view=='front':gy=self.GROUND-9-(0 if fore else 10)
            if swim:
                j=WALK_PHASES[name]*math.tau; u=math.sin(w+j);v=math.cos(w+j)
                goal=add(top,rot((-43+29*u,50+13*v),pitch))
            else:
                gx+=lean*.25;gy-=10*fold
                if rear and fore:gx=top[0]+28*rear;gy=top[1]+65-25*rear
                if kick and not fore:gx-=54*kick;gy-=43*kick
                if anim=='windup' and fore and near:gy-=16*max(0,math.sin(math.pi*t))
                if anim=='attack_side' and fore:gx+=10*math.sin(math.pi*t)
                if anim in ('jump','fall'):gx=top[0]+(24 if fore else -23);gy=top[1]+63
                if anim in ('death','death_idle'):
                    gx,gy=mix((gx,gy),add(top,((40 if fore else -38),25)),fold)
                goal=(gx,gy)
            self.leg(c,name,top,goal,view,near,fore,swim or anim in ('jump','fall'),fold,kick)
        L('far_hind')
        if view=='front':L('near_hind')
        else:L('far_fore')
        self.torso(c,origin,pitch,view)
        if view=='front':L('far_fore')
        else:L('near_hind')
        L('near_fore')
        np=pitch+neck_pitch
        h=self.neck(c,B(neck_root),np,view,4*math.sin(w)+(14 if swim else 0))
        self.head(c,h,np+head_pitch,view,jaw,blink,4*math.sin(w+.4))
        return c.finish(ground_lock=anim in ('death','death_idle'))


    def render_frame(self,anim,i,n):
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.pose('idle',0,12,view)
            return rigdoc.mirrored_canvas(im) if i<2 else im
        return self.pose(anim,i,n)



    def render(self,out_dir,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        parents=dict(TRACK_PARENTS)
        if self.aquatic:
            parents['tail_tip']='tail_mid'
        else:
            for name in list(parents):
                if name in ('tail_mid','tail_fluke') or name.endswith(('_paddle','_fetlock_fin')):
                    parents.pop(name)
        if not self.unicorn: parents.pop('horn')
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,out_dir=out_dir,
            frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            sits_on_ground=True,parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,out_dir,
            track_parents=parents,tween_rows=self.TWEENS)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TRACK_PARENTS={'tail_root':'torso','tail_tip':'tail_root','tail_mid':'tail_root','tail_fluke':'tail_tip','horn':'head','neck':'torso','head':'neck','jaw':'head','ear_far':'head','ear_near':'head'}
for j in range(3):TRACK_PARENTS[f'mane_{j}']='neck'
for side in ('far','near'):
    for kind in ('hind','fore'):
        p=f'{side}_{kind}'
        TRACK_PARENTS.update({p+'_upper':'torso',p+'_middle':p+'_upper',p+'_cannon':p+'_middle',p+'_fetlock_fin':p+'_cannon',p+'_hoof':p+'_cannon',p+'_paddle':p+'_cannon'})

