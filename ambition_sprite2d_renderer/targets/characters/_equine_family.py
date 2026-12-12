"""Shared equine anatomy and pose authoring for horse, unicorn and kelpie.

Derived from the original kelpie rig. Species own palettes and optional
anatomical attachments; gait, IK and publication are shared. Ignition and
wingless flight use the same body with attached flame rasters. The game
controls ignition state, flight permission, movement and damage.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from ...authoring.rig import (
    add, sub, rotate_point as rot, smooth_track as track, frame_phase as phase, lerp_tuple as mix,
)
from ...core.curves import bezier, bezier_segments
from ...authoring.part_scene import PartScene
from ._rat_parts import limb_segment
from ...authoring import rigdoc
from ...authoring.skeleton import two_bone_ik_points
from ...rigbuild.quadruped import gait, WALK_PHASES, GALLOP_PHASES
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (400, 332)
GROUND = 306.
SADDLE = (184., 175.)
BODY_BOX = (118, 110, 276, 307)
COMMON_ROWS = [('idle',12,120), ('walk',12,90), ('run',16,60),
        ('swim_idle',12,100), ('swim',16,75), ('notice',6,85),
        ('windup',10,75), ('attack_side',12,60), ('rear',12,75),
        ('kick',12,65), ('jump',8,75), ('fall',8,80), ('hit',6,80),
        ('death',12,100), ('death_idle',1,200), ('turnaround',5,100)]
FIRE_ROWS = [('ignite', 12, 80), ('ignited_idle', 12, 100),
             ('ignited_walk', 12, 90), ('ignited_run', 16, 60),
             ('fly_idle', 12, 90), ('fly', 16, 70),
             ('fly_attack', 12, 60), ('extinguish', 12, 80),
             ('ignited_turnaround', 5, 100)]
KELPIE_ROWS = [('kelpie_stamp', 17, 60), ('kelpie_bite', 20, 60)]
FIRE_LOOPS = {'ignited_idle', 'ignited_walk', 'ignited_run', 'fly_idle', 'fly'}
LOOPS = {'idle','walk','run','swim_idle','swim','fall','death_idle'} | FIRE_LOOPS
COMMON_TWEENS = ['idle','walk','run','swim_idle','swim','fall',
                 'ignited_idle','ignited_walk','ignited_run','fly_idle','fly']
# Each palette runs from the outer flame to its hot center.
FIRE_COLORS = {
    'horse': ('#b83b28', '#f47727', '#ffc34d', '#fff1ae'),
    'unicorn': ('#af4b83', '#f78b5c', '#ffd581', '#fff9dc'),
    'kelpie': ('#245f9b', '#3ba8c5', '#8ee9dc', '#f1ffdc'),
}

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


@dataclass(frozen=True)
class EquinePosture:
    """Offsets from the established equine pose, in logical sprite units."""
    body_y: float = 0.
    neck_pitch: float = 0.
    head_pitch: float = 0.
    fore_scale: float = 1.
    hind_scale: float = 1.
    stagger: float = 0.
    shoulder: float = 0.
    barrel_span: float = 1.
    neck_length: float = 1.


LAND_POSTURE = EquinePosture(body_y=-2., neck_pitch=19., head_pitch=17.,
                             fore_scale=1.005, hind_scale=.96, stagger=10.,
                             shoulder=1., barrel_span=1.16, neck_length=.88)


class EquineArt:
    def __init__(self, species, *, posture=EquinePosture(), target_name=None,
                 palette=None, fire_capable=True):
        self.posture = posture
        self.base_species = species
        self.TARGET_NAME = target_name or species
        self.aquatic = species == 'kelpie'
        self.unicorn = species == 'unicorn'
        self.p = palette or PALETTES[species]
        # The aquatic tail and wider burning land rig need extra frame clearance.
        if self.aquatic:
            self.x_offset = 48
        elif fire_capable and posture.barrel_span > 1.:
            self.x_offset = math.ceil((posture.barrel_span-1.)*80)
        else:
            self.x_offset = 0
        self.y_offset = 32 if self.unicorn else 0
        self.FRAME_SIZE = (FRAME_SIZE[0]+2*self.x_offset, FRAME_SIZE[1]+self.y_offset)
        self.GROUND = GROUND + self.y_offset
        self.BODY_BOX = (BODY_BOX[0]+self.x_offset, BODY_BOX[1]+self.y_offset, BODY_BOX[2]+self.x_offset, BODY_BOX[3]+self.y_offset)
        # Horses can paddle too, so all three have authored swimming clips.
        self.ROWS = list(COMMON_ROWS) + (list(FIRE_ROWS) if fire_capable else [])
        if self.aquatic:
            self.ROWS = [row for row in self.ROWS if row[0] != 'windup'] + KELPIE_ROWS
        self.TWEENS = [name for name in COMMON_TWEENS if name in {row[0] for row in self.ROWS}]
        self.ACTOR_METADATA = self.metadata()

    def metadata(self):
        species = self.base_species
        target = self.TARGET_NAME
        traits = ['animal','quadruped','horse','no_hands']
        traits += ['pvn','pirate','aquatic','amphibious'] if self.aquatic else ['fantasy','magical'] if self.unicorn else ['domestic']
        desc = {
            'horse': 'Chestnut horse with a dark flowing mane, natural hooves and a cream muzzle blaze.',
            'unicorn': 'Pale unicorn with lavender mane, a spiral ivory-gold horn and silver hooves.',
            'kelpie': 'Dark amphibious horse with kelp mane, scaled rump, muscular fish tail, dorsal fins and webbed hind feet.',
        }[species]
        metadata = {
            'actor': {'character_id': target, 'display_name': target.title()},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard', 'mass_class': 'Heavy', 'locomotion_hint': 'Walk', 'traits': traits},
            'capabilities': {'traversal': {'walk': True, 'jump': True, 'swim': True}},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': {k: {'animation': a, 'events': []} for k,a in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
                ('locomotion.swim','swim'),('locomotion.fly','fly'),
                ('locomotion.jump','jump'),('locomotion.fall','fall'),
                ('locomotion.turnaround','turnaround'),('action.melee.primary','attack_side'),
                ('combat.hurt','hit'),('combat.death','death'))},
            'tags': traits,
            'authoring_description': desc,
            'gameplay_description': 'Equine walking, galloping, paddling, rearing, biting and kicking poses. All three species have ignition, burning locomotion and wingless flight art. The game must permit flight only during ignition and select the matching clips.',
        }
        if self.aquatic:
            metadata['gameplay_description'] = (
                'The Kelpie lifts its front hoof for a short stamp. From a run, '
                'it lowers its head and snaps its jaws during a lunge.'
            )

        if target == 'horse':
            saddle = (192+(SADDLE[0]-192)*self.posture.barrel_span+self.x_offset,
                      SADDLE[1]+self.y_offset+self.posture.body_y)
            metadata['sockets'] = {'saddle': {'source': 'equine.geometry',
                                               'point': dict(zip(('x', 'y'), saddle))}}
        return metadata

    def shape(self,c,start,*segs,fill,edge=_DEFAULT_EDGE,w=1.6):
        if edge is _DEFAULT_EDGE:
            edge = self.p.INK
        c.poly(bezier_segments(start, segs, samples=12), fill, edge, w)


    def stroke(self,c,start,*segs,color,width=1.2):
        c.line(bezier_segments(start, segs, samples=12), color, width)


    def coat_marks(self, c, region, view):
        """Optional material markings painted into the local anatomy raster."""

    def torso(self,c,at,pitch,view):
        with c.part('torso',key=('torso',view),at=at,degrees=pitch):
            if not c.cached and view != 'front' and self.posture.barrel_span != 1.:
                center = c.center[0]
                scale = self.posture.barrel_span
                c.local.transform = lambda p: (center+(p[0]-center)*scale,p[1])
            if view=='front':
                self.shape(c,(-24,-36),((-38,-29),(-39,-7),(-35,13)),((-30,36),(-14,43),(0,43)),((14,43),(30,36),(35,13)),((39,-7),(38,-29),(24,-36)),((10,-42),(-10,-42),(-24,-36)),fill=self.p.COAT)
                self.shape(c,(-21,-27),((-30,-12),(-24,8),(-12,25)),((-7,34),(7,34),(12,25)),((24,8),(30,-12),(21,-27)),((8,-32),(-8,-32),(-21,-27)),fill=self.p.LIGHT,edge=None)
                self.stroke(c,(0,-19),((-2,-1),(-2,18),(0,31)),color=self.p.SHADE,width=1.6)
                self.coat_marks(c, "torso", view)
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
            self.coat_marks(c, "torso", view)


    def tail(self,c,at,pitch,view,wave,swimming):
        if self.aquatic:
            self.fish_tail(c,at,pitch,view,wave,swimming)
            return
        # Two overlapping, tapered horsehair locks with a soft joint.
        a=pitch+wave+(48 if swimming else 0)
        if view=='front': a-=14
        c.bind('tail_root', at, degrees=a, parent='torso')
        c.attach('tail_tip', 'tail_root', offset=(-26, 36), degrees=wave*.65)
        with c.part('tail_root',key=('tail_root',view)):
            self.shape(c,(7,-7),((-13,-18),(-30,-1),(-32,17)),((-36,35),(-26,47),(-42,65)),((-29,62),(-17,54),(-15,43)),((-8,29),(-5,9),(7,4)),((12,1),(12,-4),(7,-7)),fill=self.p.MANE,w=1.7)
            self.stroke(c,(2,-4),((-22,1),(-23,20),(-26,35)),((-28,48),(-33,53),(-37,58)),color=self.p.MANE_L,width=1.9)
        with c.part('tail_tip',key=('tail_tip',view)):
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
        parent = 'torso'
        for j,(name,L) in enumerate(zip(('tail_root','tail_mid','tail_tip'),lengths)):
            ra,rb=widths[j:j+2]
            angle=a+(0 if j==0 else wave*(.6 if j==1 else 1.15))
            if j==1 and not swimming:angle+=16
            if j==2 and not swimming:angle+=25
            with c.part(name,key=('fish_tail',view,j),at=at,degrees=angle,parent=parent):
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
            parent = name
        with c.part('tail_fluke',key=('fluke',view),at=at,degrees=angle+wave*.6,parent=parent):
            span=23 if front else 33
            self.shape(c,(6,-5),((-3,-8),(-12,-span+1),(-34,-span)),((-28,-span*.48),(-28,-8),(-17,-1)),((-27,8),(-32,span*.56),(-38,span*.85)),((-14,span*.87),(-6,12),(6,5)),((9,2),(9,-2),(6,-5)),fill=self.p.FIN,w=1.8)
            self.shape(c,(1,-3),((-9,-9),(-16,-span*.76),(-28,-span*.83)),((-20,-span*.4),(-18,-8),(-13,-1)),((-16,6),(-22,span*.48),(-30,span*.69)),((-12,span*.54),(-7,8),(1,3)),((4,0),(4,-1),(1,-3)),fill=self.p.SEA,edge=None)
            for x,y in ((-30,-span+4),(-25,-span*.45),(-30,span*.62),(-35,span*.8)):
                self.stroke(c,(0,0),((-8,y*.28),(-15,y*.76),(x,y)),color=self.p.MANE_D,width=1.2)


    def neck(self,c,base,pitch,view,sway):
        q=view=='quarter'; f=view=='front'
        with c.part('neck',key=('neck',view),at=base,degrees=pitch,parent='torso',scale_y=self.posture.neck_length):
            if f:
                self.shape(c,(-17,-80),((-24,-65),(-32,-36),(-31,-8)),((-29,14),(-16,25),(0,27)),((16,25),(29,14),(31,-8)),((32,-36),(24,-65),(17,-80)),((8,-89),(-8,-89),(-17,-80)),fill=self.p.COAT,w=1.8)
                self.shape(c,(-12,-67),((-18,-48),(-15,-19),(-11,1)),((-7,12),(7,12),(11,1)),((15,-19),(18,-48),(12,-67)),((6,-74),(-6,-74),(-12,-67)),fill=self.p.LIGHT,edge=None)
            else:
                topx=12 if q else 18
                back_curve=bezier((topx-18,-79),(topx-34,-63),(-37,-26),(-31,5),n=12)
                chest_curve=bezier((-31,5),(-25,20),(0,31),(17,21),n=12)
                throat_curve=bezier_segments((17,21),[((30,8),(29,-16),(23,-39)),((22,-54),(topx+21,-66),(topx+20,-77)),((topx+12,-89),(topx-8,-89),(topx-18,-79))],samples=12)
                natural=self.posture.neck_length != 1.
                c.poly(back_curve+chest_curve[1:]+throat_curve[1:],self.p.COAT,None if natural else self.p.INK,1.9)
                if natural:
                    c.line(back_curve[:-3],self.p.INK,1.6)
                    c.line(throat_curve[2:],self.p.INK,1.6)
                self.shape(c,(topx-15,-76),((topx-26,-54),(-20,-30),(-17,-3)),((-12,9),(0,15),(11,9)),((2,-5),(4,-27),(12,-45)),((18,-62),(18,-72),(topx+7,-79)),((topx+1,-85),(topx-10,-81),(topx-15,-76)),fill=self.p.LIGHT,edge=None)
                self.stroke(c,(22,-48),((14,-31),(25,-17),(22,-6)),color=self.p.SHADE,width=2.)
                self.stroke(c,(-16,-18),((-10,-7),(-3,0),(6,3)),color=self.p.HIGHLIGHT,width=1.3)
            self.coat_marks(c, "neck", view)
        self.neck_mane(c, base, pitch, view, sway)
        return add(base,rot((0 if f else 12 if q else 18,-78*self.posture.neck_length),pitch))

    def neck_mane(self,c,base,pitch,view,sway):
        f = view == "front"
        # The neck carries the roots of three independent locks.
        roots=[(-6,-70),(-18,-46),(-25,-20)] if not f else [(-17,-66),(17,-53),(-15,-22)]
        natural=self.posture.neck_length != 1.
        if natural:
            roots=[(-12,-70),(-25,-46),(-30,-20)] if not f else [(-19,-73),(20,-56),(-22,-24)]
        for j,p in enumerate(roots):
            a=pitch+sway*(1+j*.18)+(12 if f and j==1 else -5)
            root=add(base,rot((p[0],p[1]*self.posture.neck_length),pitch))
            with c.part(f'mane_{j}',key=('mane',view,j),at=root,degrees=a,parent='neck'):
                s=1 if not(f and j==1) else -1
                def P(x,y):
                    if natural:
                        return (s*x*(.62 if f else .78),y*(.58 if f else .82))
                    return (s*x,y)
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


    def ear(self,c,name,at,angle,near,front):
        with c.part(name,key=('ear',near,front),at=at,degrees=angle,parent='head'):
            self.shape(c,(-7,4),((-13,-8),(-10,-23),(-4,-29)),((3,-25),(9,-10),(8,1)),((7,8),(-2,10),(-7,4)),fill=self.p.COAT if near else self.p.FAR)
            self.shape(c,(-5,1),((-8,-6),(-7,-17),(-4,-22)),((1,-16),(4,-9),(4,-2)),((3,3),(-2,4),(-5,1)),fill=self.p.FIN,edge=None)
            c.line([(-5,-1),(-6,-12),(-4,-20)],self.p.SEA if self.aquatic else self.p.HIGHLIGHT,1.1)


    def face_blaze(self):
        return not self.aquatic

    def eye(self, c, x, y, *, rx, ry, angle=0., blink=False):
        if blink:
            c.spline_line([(x-rx,y-1),(x,y+1),(x+rx,y-1)],self.p.INK,1.5,steps=6)
        elif self.aquatic:
            c.oval((x,y),rx,ry,self.p.EYE,self.p.INK,1.2,angle=angle)
            c.oval((x,y),rx*.45,ry*.37,self.p.INK,None)
            c.disk((x-1,y-1),.8,'#ffffff',None)
        else:
            # A dark, almond-shaped equine eye with a broad pupil, not an iris ring.
            self.shape(c,(x-rx,y),((x-rx*.6,y-ry),(x+rx*.45,y-ry),(x+rx,y-.5)),
                       ((x+rx*.5,y+ry*.75),(x-rx*.55,y+ry*.75),(x-rx,y)),fill=self.p.INK,w=.7)
            c.oval((x+.4,y),rx*.66,ry*.59,self.p.EYE,None,angle=angle)
            c.oval((x+.9,y+.1),rx*.43,ry*.48,self.p.INK,None)
            c.disk((x-rx*.32,y-ry*.34),1.05,'#f7f1e6',None)

    def forelock(self,c,view):
        # Keep the lock on the poll, away from the eyes on the cheeks.
        self.shape(c,(-15,-23),((-12,-34),(5,-33),(11,-25)),((10,-23),(7,-21),(4,-18)),((-1,-20),(-4,-17),(-7,-18)),((-12,-18),(-16,-20),(-15,-23)),fill=self.p.MANE_D)
        self.stroke(c,(-10,-25),((-5,-29),(1,-27),(4,-23)),color=self.p.MANE_L,width=1.3)

    def head(self,c,at,angle,view,jaw,blink,ear_sway):
        f=view=='front';q=view=='quarter'
        def H(p):return add(at,rot(p,angle))
        ears=[(-14,-16),(14,-16)] if f else [(-17,-12),(-4,-21)] if not q else [(-14,-16),(-4,-21)]
        for j,p in enumerate(ears):
            a=angle+ear_sway+(-19 if j==0 else 9)
            if not f:
                a-=self.posture.neck_pitch*.42
            self.ear(c,'ear_far' if j==0 else 'ear_near',H(p),a,j==1,f)
        # Draw the jaw below the fixed muzzle. The hinge sits behind the cheek.
        pivot=(0,11) if f else (1,9)
        with c.part('jaw',key=('jaw',view,self.aquatic or jaw>5),at=H(pivot),degrees=angle+(0 if f else jaw),parent='head'):
            if f:
                self.shape(c,(-16,1),((-20,11),(-17,21),(-10,26)),((-4,30),(4,30),(10,26)),((17,21),(20,11),(16,1)),((6,-3),(-6,-3),(-16,1)),fill=self.p.MUZZLE)
            else:
                end=30 if q else 43
                self.shape(c,(-11,-4),((-5,-9),(5,-5),(12,0)),((20,7),(end-5,10),(end,16)),((end+1,24),(end-7,28),(end-15,25)),((13,20),(0,16),(-8,10)),((-13,6),(-14,0),(-11,-4)),fill=self.p.SHADE)
                self.coat_marks(c, 'jaw', view)
                c.line([(6,2),(end-6,11),(end,14)],self.p.MOUTH,2.6)
                for x in (end-11,end-18) if jaw>5 or self.aquatic else ():
                    c.poly([(x,9),(x+4,10),(x+2,15)] if self.aquatic else [(x,9),(x+4,10),(x+4,13),(x,12)],self.p.TEETH,None)
        with c.part('head',key=('head',view,blink),at=at,degrees=angle,parent='neck'):
            if f:
                self.shape(c,(0,-25),((18,-28),(27,-15),(24,0)),((21,14),(23,23),(18,32)),((12,41),(-12,41),(-18,32)),((-23,23),(-21,14),(-24,0)),((-27,-15),(-18,-28),(0,-25)),fill=self.p.COAT,w=1.8)
                self.shape(c,(-5,-20),((-10,-5),(-6,8),(-10,17)),((-17,21),(-18,32),(-10,35)),((-3,40),(3,40),(10,35)),((18,32),(17,21),(10,17)),((6,8),(10,-5),(5,-20)),((3,-24),(-3,-24),(-5,-20)),fill=self.p.MUZZLE if self.face_blaze() else self.p.LIGHT,edge=None)
                c.oval((0,28),18,10,self.p.MUZZLE,self.p.INK,1.2)
                self.coat_marks(c, 'head', view)
                for s in (-1,1):
                    x=s*16
                    self.eye(c,x,-5,rx=5.1,ry=3.9,angle=s*16,blink=blink)
                    c.oval((s*9,26),4,2.7,self.p.INK,None,angle=-s*20)
                c.line([(-12,34),(0,35),(12,34)],self.p.INK,1.25)
            else:
                end=39 if q else 52
                self.shape(c,(-22,-10),((-23,-25),(-8,-30),(7,-25)),((17,-22),(20,-10),(26,-2)),((33,7),(end-5,6),(end,13)),((end+3,21),(end-2,27),(end-11,27)),((end-24,27),(14,20),(3,17)),((-13,15),(-21,6),(-22,-10)),fill=self.p.COAT,w=1.9)
                self.shape(c,(-13,-21),((-2,-25),(11,-20),(16,-12)),((25,4),(33,10),(end-7,13)),((end-14,19),(end-25,15),(15,7)),((10,-4),(1,-9),(-13,-21)),fill=self.p.LIGHT,edge=None)
                self.shape(c,(end-17,10),((end-10,8),(end-2,10),(end,13)),((end+3,21),(end-2,27),(end-11,27)),((end-17,26),(end-22,23),(end-21,18)),((end-21,15),(end-19,12),(end-17,10)),fill=self.p.MUZZLE,edge=None)
                self.stroke(c,(-14,-3),((-13,6),(-3,11),(7,10)),color=self.p.SHADE,width=2.4)
                if self.face_blaze():
                    self.shape(c,(4,-23),((14,-23),(19,-11),(26,-1)),((35,6),(end-8,8),(end-3,14)),((end-8,17),(end-17,14),(end-21,10)),((24,6),(13,-11),(4,-23)),fill=self.p.MUZZLE,edge=None)
                self.coat_marks(c, 'head', view)
                if q:
                    c.oval((end-15,14),2.6,1.9,self.p.INK,None,angle=-13)
                c.oval((end-7,16),4.6,3.1,self.p.INK,None,angle=-24)
                c.line([(end-13,24),(end-4,24)],self.p.INK,1.2)
                if q:
                    self.eye(c,-15,-10,rx=2.6,ry=2.6,angle=-10,blink=blink)
                self.eye(c,5,-12,rx=5.6,ry=4.0,angle=12,blink=blink)
                self.stroke(c,(9,-5),((15,1),(14,7),(9,11)),color=self.p.HIGHLIGHT,width=1.1)
            self.forelock(c,view)

        if self.unicorn:
            root=(0,-22) if f else (12,-20) if q else (17,-19)
            with c.part('horn',key=('horn',view),at=H(root),degrees=angle,parent='head'):
                tip=(0,-47) if f else (15,-45) if q else (24,-43)
                self.shape(c,(-7,2),((-5,-17),(tip[0]-3,-32),tip),((tip[0]+1,-34),(11,-8),(7,2)),((4,7),(-4,7),(-7,2)),fill='#dfc899',w=1.4)
                self.stroke(c,(-3,0),((1,-18),(tip[0]-1,-34),tip),color='#fff4d2',width=2.0)
                for t in (.20,.37,.55,.72,.87):
                    x,y=mix((0,0),tip,t); r=6.5*(1-t)
                    c.line([(x-r,y-2),(x+r,y+2)],'#987b65',1.0)


    def leg_joints(self, name, top, goal, view, fore, swimming):
        """Return the three distal joints and lower-link angle."""
        f = view == 'front'
        scale = self.posture.fore_scale if fore else self.posture.hind_scale
        # Equine forelimb: a rearward elbow and a carpus that folds forward.
        # Hindlimb: stifle forward, hock behind the fetlock. The cannon is a
        # third link. Use the shared two-bone solver for the upper chain.
        if f:
            l1,l2,l3=(30.*scale,34.*scale,35.*scale)
            shift=0.0 if fore else (-4 if name.startswith('far') else 4)
            distal=add(goal,(shift,-l3))
            knee,hock=two_bone_ik_points(top,distal,l1,l2,bend=-1 if top[0]<192+self.x_offset else 1,extension_margin=.6)
        elif fore:
            l1,l2,l3=29.*scale,33.*scale,37.*scale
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
            l1,l2,l3=35.*scale,37.*scale,39.*scale
            distal=add(goal,rot((-8*scale,-38*scale),min(42,max(-35,(goal[0]-top[0])*.45))+(28 if swimming else 0)))
            knee,hock=two_bone_ik_points(top,distal,l1,l2,bend=1,extension_margin=.7,fold_margin=10.)
        # Follow the actual returned joint, not the unattainable IK target.
        # The lower link keeps its length at every phase.
        dx,dy=sub(goal,hock); mag=max(.001,math.hypot(dx,dy)); ankle=add(hock,(dx*l3/mag,dy*l3/mag))
        return knee, hock, ankle, math.degrees(math.atan2(-dx,dy))

    def limb_marks(self, c, view, near, fore, segment, left, right, length):
        """Optional coat pattern in the local segment frame."""

    def leg(self,c,name,top,goal,view,near,fore,swimming,fold=0.,kick=0.):
        col=self.p.COAT if near else self.p.FAR; hi=self.p.LIGHT if near else self.p.SHADE
        f=view=='front'
        knee,hock,ankle,a = self.leg_joints(name,top,goal,view,fore,swimming)
        upper, middle, cannon = name+'_upper', name+'_middle', name+'_cannon'
        for segment, part, parent, start, end, r0, r1 in (
            ('upper',upper,'torso',top,knee,12.5 if not fore else 9.5,7.5 if not fore else 6.5),
            ('middle',middle,upper,knee,hock,7.8 if not fore else 6.5,4.4),
            ('cannon',cannon,middle,hock,ankle,4.5,3.8),
        ):
            shoulder = self.posture.shoulder if segment == 'upper' else 0.
            def marks(c,left,right,length):
                self.limb_marks(c,view,near,fore,segment,left,right,length)
            decorated = type(self).limb_marks is not EquineArt.limb_marks
            limb_segment(c,part,start,end,r0+shoulder*(5 if fore else 7),r1,col,hi,self.p.INK,
                         parent=parent, extension=shoulder*(16 if fore else 18),
                         markings=marks if decorated else None,
                         mark_key=(view,near,fore,segment) if decorated else None)
        if self.aquatic:
            with c.part(name+'_fetlock_fin',key=('fetlock',near,view,fore),at=add(ankle,rot((0,-5),a)),degrees=a,parent=cannon):
                if f:
                    c.poly([(-5,-9),(-12,-3),(-10,3),(-5,5),(0,2),(5,5),(10,3),(12,-3),(5,-9)],self.p.FIN,self.p.INK,1.05)
                    c.line([(-8,-2),(-3,2)],self.p.SEA,1.)
                    c.line([(8,-2),(3,2)],self.p.SEA,1.)
                else:
                    self.shape(c,(-3,-13),((-8,-10),(-13,-12),(-16,-18)),((-13,-5),(-15,2),(-8,6)),((-2,5),(2,0),(3,-5)),((2,-9),(-1,-13),(-3,-13)),fill=self.p.FIN if near else self.p.MANE, w=1.0)
                    c.line([(-12,-10),(-8,-4),(-5,0)],self.p.SEA if near else self.p.MANE_L,1.0)
            if not fore and not f:
                with c.part(name+'_paddle',key=('paddle',near),at=add(ankle,rot((0,-14),a)),degrees=a,parent=cannon):
                    self.shape(c,(-1,-22),((-8,-18),(-16,-19),(-24,-27)),((-21,-13),(-25,-3),(-16,7)),((-9,12),(-3,10),(0,4)),((3,-6),(4,-16),(-1,-22)),fill=self.p.FIN if near else self.p.MANE,w=1.2)
                    for x,y in ((-21,-20),(-21,-5),(-14,6)):
                        c.line([(-1,-14),(-8,-8),(x,y)],self.p.SEA if near else self.p.MANE_L,1.0)
        # Hooves stay level in stance; turn them during airborne motion.
        c.bind(name+'_hoof', ankle, degrees=(a*.72 if swimming or fold>.2 else 0.), parent=cannon)
        with c.part(name+'_hoof', key=('hoof',view,near,fore)):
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


    def flame(self, c, parent, at, angle, kind, step, strength, flip=False):
        """Draw a reusable, animated flame with its root at the attachment."""
        level = min(4, max(1, math.ceil(strength * 4)))
        size = {'crest': .64, 'mane': .90, 'tail': .90,
                'fin': .78, 'hoof': .57, 'horn': .38}[kind]
        size *= .34 + .66 * level / 4
        sway = math.sin(math.tau * step / 6) * 6
        colors = FIRE_COLORS[self.TARGET_NAME]
        with c.part('fire_' + parent, key=('equine_fire', kind, step, level, flip),
                    at=at, degrees=angle, parent=parent):
            # Curved tongues share a root. The flame grows away from the body.
            # The nested hot core has the same base and a shorter reach.
            for scale, color in zip((1., .79, .54, .29), colors):
                def P(x, y):
                    return ((-1 if flip else 1) * x * size * scale,
                            y * size * scale)
                self.shape(c, P(11, 4),
                    (P(22, -6), P(14, -21), P(9, -29 + sway*.35)),
                    (P(12, -14), P(-2, -10), P(-4, -21)),
                    (P(-8, -30), P(-4, -39), P(-21, -56 + sway)),
                    (P(-13, -36), P(-35, -34), P(-28, -19)),
                    (P(-40, -21), P(-34, -36), P(-52, -34 - sway*.4)),
                    (P(-42, -23), P(-51, -8), P(-34, 1)),
                    (P(-23, 9), P(0, 9), P(11, 4)),
                    fill=color, edge=None)

    def fire_effects(self, c, t, strength, view, flying, hovering):
        """Attach fire to the recorded anatomy, not to fixed frame points.

        Insert the flames immediately behind their anatomical parents. This
        keeps the far limbs behind the body and leaves the hoof silhouettes,
        horn, mane and fluke readable. Flame tracks follow the parent joints
        between keyframes, even when a flicker raster changes.
        """
        if strength <= 0:
            return
        anatomy = list(c.ops)
        effects = {}
        for body in anatomy:
            name, dest, degrees = body.name, body.at, body.degrees
            flip = False
            angle = degrees * .35
            if name.startswith('mane_'):
                kind = 'mane'
                j = int(name[-1])
                flip = view == 'front' and j == 1
                local = (18 if flip else -18, 5)
                angle = degrees*.30 + (-20 if flying and not flip else 0)
            elif name == 'head':
                kind = 'crest'; local = (-10, -21)
                angle = degrees*.25 + (-15 if flying else 0)
            elif name == 'tail_root':
                kind = 'fin' if self.aquatic else 'tail'
                local = (-22, -12) if self.aquatic else (-16, 12)
                angle = degrees*.5 - (25 if flying else 0)
            elif name == 'tail_tip' and not self.aquatic:
                kind = 'tail'; local = (-12, 23)
                angle = degrees*.35 - (18 if flying else 0)
            elif name == 'tail_mid' and self.aquatic:
                kind = 'fin'; local = (-13, -12)
                angle = degrees*.5 - (20 if flying else 0)
            elif name == 'tail_fluke' and self.aquatic:
                kind = 'fin'; local = (-11, -9)
                angle = degrees*.5 - (26 if flying else 0)
            elif name.endswith('_hoof'):
                kind = 'hoof'; local = (0, 1)
                flip = view == 'front' and name.startswith('near')
                angle = -135 if hovering else -100 if flying else 0
            elif name == 'horn' and self.unicorn:
                # Keep the horn point and spiral visible.
                kind = 'horn'; local = (0, -6)
                angle = degrees*.3
            else:
                continue
            at = add(tuple(v / c.s for v in dest), rot(local, degrees))
            step = (int(t * 12 + 1e-7) + sum(map(ord, name))) % 6
            self.flame(c, name, at, angle, kind, step, strength, flip)
            effects[name] = c.ops.pop()
        c.ops[:] = [op for body in anatomy
                    for op in ([effects[body.name], body] if body.name in effects else [body])]

    def pose(self,anim,i,n,view='side',force_fire=False,*,fire_phase: float | None = None):
        t=phase(i,n,anim in LOOPS); w=math.tau*t
        fire_t = t if fire_phase is None else fire_phase
        flying = anim in ('fly_idle', 'fly', 'fly_attack')
        hovering = anim == 'fly_idle'
        fire = float(force_fire or flying or anim.startswith('ignited_'))
        if anim == 'ignite':
            fire = track(fire_t, [(0,0),(.16,0),(.56,.60),(1,1)])
        elif anim == 'extinguish':
            fire = 1-track(fire_t, [(0,0),(.22,.15),(.85,1),(1,1)])
        anim = {'ignite':'idle', 'extinguish':'idle',
                'ignited_idle':'idle', 'ignited_walk':'walk',
                'ignited_run':'run', 'fly_idle':'idle', 'fly':'idle',
                'fly_attack':'attack_side'}.get(anim, anim)
        c=PartScene(self,subpixel=True)
        bob=pitch=lean=head_pitch=neck_pitch=jaw=fold=kick=0.; blink=False
        swim=anim in ('swim','swim_idle'); g={}; rear=0.
        hoof_lift=hoof_reach=0.
        rest={'far_hind':135.,'near_hind':129.,'far_fore':242.,'near_fore':254.}
        if self.posture.barrel_span != 1.:
            rest={name:192+(x-192)*self.posture.barrel_span for name,x in rest.items()}
        if self.posture.stagger:
            rest['far_hind'] += self.posture.stagger
            rest['far_fore'] -= self.posture.stagger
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
        elif anim=='kelpie_stamp':
            hoof_lift=track(t,[(0,0),(.31,1),(.42,.90),(.50,0),(.72,0),(1,0)])
            hoof_reach=track(t,[(0,0),(.31,-.34),(.50,1),(.64,1),(.81,.20),(1,0)])
            lean=9*hoof_reach-9*hoof_lift
            pitch=8*hoof_reach-13*hoof_lift
            neck_pitch=10*hoof_reach-17*hoof_lift
            bob=9*max(0,hoof_reach)-8*hoof_lift
            head_pitch=-6*hoof_reach
        elif anim=='kelpie_bite':
            coil=track(t,[(0,0),(.30,1),(.45,.30),(.54,0),(1,0)])
            reach=track(t,[(0,0),(.35,0),(.54,1),(.64,1),(.80,.39),(1,0)])
            lean=24*reach-15*coil
            pitch=15*reach-9*coil
            bob=14*reach-6*coil
            neck_pitch=70*reach-13*coil
            head_pitch=-43*reach+8*coil
            jaw=track(t,[(0,0),(.35,22),(.46,44),(.54,9),(.62,2),(.76,0),(1,0)])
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
        if flying:
            # In flight, the trunk levels out, the legs fold and the neck
            # reaches forward. These are local poses, not world movement.
            bob = -14 + (3 if hovering else 4)*math.sin(w)
            pitch += (-7 if hovering else -3) + 3*math.sin(w+.6)
            neck_pitch += 8 if hovering else 24
            head_pitch -= 7
            fold = .72
        if view=='side':
            origin=(192+lean,197+bob);roots={'far_hind':(-46,-2),'near_hind':(-51,5),'far_fore':(45,-1),'near_fore':(50,4)};tail_root=(-63,-25);neck_root=(44,-14)
        elif view=='quarter':
            origin=(192,197);roots={'far_hind':(-35,-5),'near_hind':(-44,5),'far_fore':(40,-6),'near_fore':(30,5)};rest={'far_hind':158.,'near_hind':143.,'far_fore':240.,'near_fore':225.};tail_root=(-54,-25);neck_root=(32,-16)
        else:
            origin=(192,197);roots={'far_hind':(-27,-4),'near_hind':(27,-4),'far_fore':(-15,4),'near_fore':(15,4)};rest={'far_hind':162.,'near_hind':222.,'far_fore':174.,'near_fore':210.};tail_root=(-12,-30);neck_root=(0,-17)
        if view != 'front':
            span=self.posture.barrel_span
            roots={name:(x*span,y) for name,(x,y) in roots.items()}
            tail_root=(tail_root[0]*span,tail_root[1])
            neck_root=(neck_root[0]*span,neck_root[1])
            if view=='quarter':
                rest={name:192+(x-192)*span for name,x in rest.items()}
        origin=add(origin,(self.x_offset,self.y_offset+self.posture.body_y))
        rest={name:x+self.x_offset for name,x in rest.items()}
        if g:
            g={name:(x+self.x_offset if name.endswith('_x') else x) for name,x in g.items()}
        def B(p):return add(origin,rot(p,pitch))
        if self.aquatic:
            tail_root={'side':(-53,-13),'quarter':(-46,-12),'front':(-7,-27)}[view]
        tail_wave = (15 if (swim or flying) and self.aquatic else 6)*math.sin(w-.5)
        if flying and not self.aquatic:
            tail_wave -= 8
        elif anim=='run' and not self.aquatic:
            tail_wave += 20
        self.tail(c,B(tail_root),pitch,view,tail_wave,swim or flying)
        def L(name):
            fore=name.endswith('fore');near=name.startswith('near');top=B(roots[name])
            gx=g.get(name+'_x',rest[name]);gy=self.GROUND-9-(0 if near else 5)-g.get(name+'_lift',0)
            if view=='front':gy=self.GROUND-9-(0 if fore else 10)
            if flying:
                # Distinct fore and hind reaches. No planted-foot cycle in air.
                j = WALK_PHASES[name]*math.tau
                u = math.sin(w+j)
                v = math.cos(w+j)
                if hovering:
                    dx,dy = (15+8*u, 53+5*v) if fore else (-26+8*u, 56+5*v)
                else:
                    dx,dy = (34+12*u, 40+8*v) if fore else (-43+12*u, 47+8*v)
                goal = add(top,rot((dx,dy),pitch))
            elif swim:
                j=WALK_PHASES[name]*math.tau; u=math.sin(w+j);v=math.cos(w+j)
                goal=add(top,rot((-43+29*u,50+13*v),pitch))
            else:
                gx+=lean*.25;gy-=10*fold
                if rear and fore:gx=top[0]+28*rear;gy=top[1]+65-25*rear
                if kick and not fore:gx-=54*kick;gy-=43*kick
                if anim=='windup' and fore and near:gy-=16*max(0,math.sin(math.pi*t))
                if anim=='attack_side' and fore:gx+=10*math.sin(math.pi*t)
                if anim=='kelpie_stamp' and fore and near:
                    gx+=31*hoof_reach
                    gy-=53*hoof_lift
                if anim in ('jump','fall'):gx=top[0]+(24 if fore else -23);gy=top[1]+63
                if anim in ('death','death_idle'):
                    gx,gy=mix((gx,gy),add(top,((40 if fore else -38),25)),fold)
                goal=(gx,gy)
            self.leg(c,name,top,goal,view,near,fore,swim or flying or anim in ('jump','fall'),fold,kick)
        L('far_hind')
        if view=='front':L('near_hind')
        else:L('far_fore')
        self.torso(c,origin,pitch,view)
        if view=='front':L('far_fore')
        else:L('near_hind')
        foreground_shoulder = self.posture.shoulder > 0. and view != 'front'
        if not foreground_shoulder:
            L('near_fore')
        # Turn the relaxed neck forward and let the head hang naturally.
        posture_weight = 1. if view=='side' else .62 if view=='quarter' else 0.
        if anim in ('death','death_idle'):
            posture_weight *= 1.-fold
        if rear:
            posture_weight *= 1.-rear*.75
        np=pitch+neck_pitch+self.posture.neck_pitch*posture_weight
        h=self.neck(c,B(neck_root),np,view,4*math.sin(w)+(14 if swim or flying else 0))
        if foreground_shoulder:
            L('near_fore')
        self.head(c,h,np+head_pitch+self.posture.head_pitch*posture_weight,view,jaw,blink,4*math.sin(w+.4))
        if anim == 'kelpie_stamp' and 8 <= i <= 10:
            spread = 7 + 5 * (i - 8)
            c.attach('stamp_splash', 'near_fore_hoof', offset=(3, 6))
            with c.part('stamp_splash', key=('stamp_splash', i)):
                tint = self.p.HOOF_L if i < 10 else self.p.SEA
                for side in (-1, 1):
                    c.spline_line(
                        [(side * 3, 1), (side * spread * .67, -2), (side * spread, -8)],
                        tint, 2.8 if i < 10 else 1.5, steps=5,
                    )
                    c.disk((side * (spread + 3), -11), 1.6 if i < 10 else 1.0, tint, None)
        self.fire_effects(c,fire_t,fire,view,flying,hovering)
        return c.finish(ground_lock=anim in ('death','death_idle'))


    def render_frame(self,anim,i,n,*,fire_phase: float | None = None):
        """Render one frame. Set fire_phase to sample fire at a different time."""
        if anim in ('turnaround','ignited_turnaround'):
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.pose('idle',0,12,view,force_fire=anim=='ignited_turnaround',fire_phase=fire_phase)
            return rigdoc.mirrored_canvas(im) if i<2 else im
        return self.pose(anim,i,n,fire_phase=fire_phase)



    def render(self,out_dir,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,out_dir=out_dir,
            frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            sits_on_ground=True,parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,out_dir,
            tween_rows=self.TWEENS)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
