"""A sheet-covered ghost horse with the shared equine gait and a saddle point."""
from __future__ import annotations

import math
from ...authoring.rig import add, sub, rotate_point as rot
from ._equine_family import EquineArt, SADDLE, COMMON_ROWS, COMMON_TWEENS
from ._sheet_ghost_cloth import INK, CLOTH, LIGHT, SHADE, FAR, DEEP, HOLE, shape, fold, eye


class SheetGhostHorse(EquineArt):
    def __init__(self):
        super().__init__('horse')
        self.TARGET_NAME = 'sheet_ghost_horse'
        self.ROWS = list(COMMON_ROWS)
        self.TWEENS = [r for r in COMMON_TWEENS if r in {row[0] for row in self.ROWS}]
        self.ACTOR_METADATA = self.ghost_metadata()

    def ghost_metadata(self):
        traits=['animal','quadruped','horse','ghost','sheet_ghost','mount','no_hands']
        return {
            'actor': {'character_id': self.TARGET_NAME,'display_name':'Sheet Ghost Horse'},
            'body': {'body_plan':'Quadruped','body_kind':'Standard','mass_class':'Heavy',
                     'locomotion_hint':'Walk','traits':traits},
            'capabilities': {'traversal': {'walk':True,'jump':True,'swim':True}},
            'actions': {'default_preset':'peaceful'},
            'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'animation_bindings': {k:{'animation':a,'events':[]} for k,a in [
                ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
                ('locomotion.jump','jump'),('locomotion.fall','fall'),
                ('locomotion.swim','swim'),('locomotion.turnaround','turnaround'),
                ('action.melee.primary','attack_side'),('combat.hurt','hit'),('combat.death','death')]},
            'sockets': {'saddle': {'source':'equine.geometry','point':dict(zip(('x','y'),SADDLE))}},
            'tags': traits,
            'authoring_description':'A horse-shaped bedsheet with eye holes, covered ear peaks, cloth folds, and four draped legs. It has no visible hair or exposed skin.',
            'gameplay_description':'A separate equine actor with the same gait and nominal saddle point as the ordinary horse. The game defines its mount class and movement.',
        }

    def torso(self,c,at,pitch,view):
        with c.part('torso',at=at,degrees=pitch,key=('cloth_torso',view)):
            if view=='front':
                pts=[(-25,-35),(-38,-21),(-40,12),(-48,39),(-29,48),(-14,42),
                     (0,51),(17,42),(31,49),(47,40),(38,13),(37,-21),(25,-35),(0,-42)]
                shape(c,pts,CLOTH)
                shape(c,[(-29,-26),(-33,-4),(-34,25),(-42,38),(-28,44),(-22,21),(-20,-3)],SHADE,None)
                shape(c,[(23,-23),(33,-9),(33,18),(39,38),(31,44),(24,28),(19,3)],SHADE,None)
                fold(c,[(0,-24),(-5,-3),(2,21),(0,44)],LIGHT,2.5)
                fold(c,[(-17,-12),(-13,12),(-16,38)],DEEP,1.3)
                fold(c,[(18,-13),(13,6),(18,35)],DEEP,1.3)
                return
            q=view=='quarter'; back=-56 if q else -66; front=52 if q else 64
            pts=[(back,-19),(back+12,-36),(back+32,-37),(-9,-30),(20,-34),
                 (front-12,-40),(front+1,-23),(front+8,0),(front+12,27),(front+5,42),
                 (front-15,48),(front-28,39),(12,51),(-5,42),(-23,50),
                 (back+19,41),(back+3,48),(back-9,33),(back-4,7)]
            shape(c,pts,CLOTH,INK,2.1)
            shape(c,[(back+5,-21),(back+17,-31),(back+35,-32),(-9,-26),(19,-29),
                     (front-9,-35),(front-4,-27),(29,-20),(0,-17),(back+17,-21)],LIGHT,None)
            for x, y, end in [(back+11,-25,41),(-21,-22,45),(13,-27,45),(front-11,-28,41)]:
                shape(c,[(x,y),(x+9,y+18),(x+11,10),(x+17,end-3),(x+10,end),
                         (x+2,19),(x-1,-4)],SHADE,None)
                fold(c,[(x-2,y+8),(x+2,-1),(x+1,17),(x+7,end-7)],DEEP,1.15)
            fold(c,[(back+23,-24),(back+24,-2),(back+29,19)],LIGHT,1.7)

    def tail(self,c,at,pitch,view,wave,swimming):
        if view=='front':
            return
        with c.part('tail',at=at,degrees=pitch+wave,parent='torso',key=('cloth_tail',view)):
            shape(c,[(6,-5),(-10,-10),(-25,0),(-36,17),(-43,36),(-56,53),
                     (-47,57),(-33,47),(-23,35),(-14,13),(6,5)],FAR)
            shape(c,[(0,-5),(-15,-1),(-29,15),(-37,33),(-51,52),(-35,42),(-22,22),(-9,5)],CLOTH,None)
            fold(c,[(-10,0),(-25,14),(-34,35),(-47,51)],LIGHT,1.6)

    def neck(self,c,base,pitch,view,sway):
        f=view=='front';q=view=='quarter';x=0 if f else 12 if q else 18
        with c.part('neck',at=base,degrees=pitch,parent='torso',key=('cloth_neck',view)):
            if f:
                points=[(-16,-80),(-26,-63),(-31,-36),(-35,-5),(-30,22),
                        (-14,33),(0,26),(17,32),(33,20),(35,-5),(29,-36),(25,-63),(16,-80),(0,-86)]
            else:
                points=[(x-18,-80),(x-28,-58),(-30,-26),(-33,-5),(-29,22),
                        (-11,29),(0,24),(17,28),(28,12),(28,-19),(x+20,-56),(x+21,-78),(x,-87)]
            shape(c,points,CLOTH,INK,1.9)
            shape(c,[(x-13,-77),(x-19,-53),(-22,-21),(-23,8),(-14,24),(-5,19),
                     (-9,0),(-8,-22),(x-4,-54),(x+1,-75)],SHADE,None)
            fold(c,[(x+6,-66),(x+2,-40),(7,-12),(15,18)],LIGHT,2.4)
            fold(c,[(x-9,-65),(-16,-27),(-15,2),(-9,21)],DEEP,1.1)
        return add(base,rot((x,-78),pitch))

    def head(self,c,at,angle,view,jaw,blink,ear_sway):
        f=view=='front';q=view=='quarter'
        def H(p):return add(at,rot(p,angle))
        ears=[(-13,-18),(13,-18)] if f else [(-13,-19),(-1,-24)]
        for j,p in enumerate(ears):
            with c.part('ear_far' if j==0 else 'ear_near',at=H(p),degrees=angle+ear_sway+(-12 if j==0 else 9),parent='head',key=('cloth_ear',j,view)):
                shape(c,[(-7,5),(-9,-8),(-5,-24),(0,-27),(5,-17),(8,-1),(5,6)],CLOTH if j else FAR)
                fold(c,[(-4,0),(-3,-8),(-1,-20)],SHADE,1.5)
        with c.part('head',at=at,degrees=angle,key=('cloth_head',view),parent='neck'):
            if f:
                pts=[(-19,-24),(-9,-30),(10,-30),(20,-24),(25,-4),(21,18),(17,36),
                     (9,40),(0,36),(-10,40),(-18,34),(-22,18),(-25,-4)]
                shape(c,pts,CLOTH,INK,2.)
                shape(c,[(-18,-22),(-12,-24),(-15,-4),(-11,19),(-14,34),(-20,21),(-22,-5)],SHADE,None)
                shape(c,[(17,-21),(20,-2),(16,18),(14,32),(8,34),(11,16),(12,-2)],SHADE,None)
                fold(c,[(-2,-23),(0,-11),(-1,8),(0,28)],LIGHT,2.)
                eyes=[(-13,-5,5.5,8.3,-9),(13,-5,5.5,8.3,9)]
                nostrils=[(-9,25),(9,25)]
            else:
                end=39 if q else 52
                pts=[(-21,-14),(-14,-28),(1,-29),(15,-24),(26,-5),(end-7,7),(end+2,15),
                     (end+2,26),(end-6,32),(end-18,29),(end-26,35),(13,26),(-2,22),(-17,15)]
                shape(c,pts,CLOTH,INK,2.)
                shape(c,[(-17,-22),(-5,-24),(8,-21),(16,-11),(28,3),(end-5,14),(end-13,12),(13,-2),(3,-17),(-10,-18)],LIGHT,None)
                shape(c,[(-17,-5),(-11,9),(6,15),(16,20),(end-24,27),(end-26,32),(12,24),(-5,20),(-16,12)],SHADE,None)
                fold(c,[(12,-11),(15,0),(27,12),(end-12,21)],DEEP,1.2)
                eyes=[(6,-12,6.3,8.4,15)] if not q else [(-10,-12,3.8,6.2,-10),(8,-12,5.9,8.0,12)]
                nostrils=[(end-7,20)]
            for x,y,rx,ry,a in eyes:
                eye(c,x,y,rx,ry,a)
            for x,y in nostrils:
                c.oval((x,y),3.0,2.4,HOLE,None,angle=-20)
            # The muzzle's fabric hangs over the jaw instead of showing teeth.
            fold(c,[(nostrils[-1][0]-7,nostrils[-1][1]+7),
                    (nostrils[-1][0],nostrils[-1][1]+8),(nostrils[-1][0]+5,nostrils[-1][1]+6)],DEEP,1.3)

    def leg(self,c,name,top,goal,view,near,fore,swimming,fold=0.,kick=0.):
        knee,hock,ankle,a=self.leg_joints(name,top,goal,view,fore,swimming)
        def piece(label,A,B,r0,r1,parent):
            dx,dy=sub(B,A);length=math.hypot(dx,dy);L=max(4,4*round(length/4))
            angle=math.degrees(math.atan2(-dx,dy))
            with c.part(label,at=A,degrees=angle,scale_y=length/L,parent=parent,key=('cloth_leg',r0,r1,L,near)):
                # The long fold continues into the next piece without a hard joint cap.
                pts=[(-r0*.65,-5),(-r0,L*.18),(-r1*1.2,L*.65),(-r1,L+3),
                     (r1,L+3),(r1*1.1,L*.70),(r0*.92,L*.2),(r0*.60,-5)]
                shape(c,pts,CLOTH if near else FAR,None)
                c.line([(-r0*.7,-2),(-r0*.9,L*.2),(-r1*1.2,L*.65),(-r1,L+1)],INK,1.15)
                c.line([(r0*.65,-2),(r0*.9,L*.2),(r1*1.1,L*.70),(r1,L+1)],INK,1.15)
                c.line([(-r0*.25,0),(-r1*.22,L*.45),(-r1*.35,L+1)],LIGHT if near else SHADE,1.5)
        upper,middle,cannon=name+'_upper',name+'_middle',name+'_cannon'
        piece(upper,top,knee,13 if not fore else 10,8,'torso')
        piece(middle,knee,hock,8,5.7,upper)
        piece(cannon,hock,ankle,5.7,5.5,middle)
        with c.part(name+'_hem',at=ankle,degrees=a*.72 if swimming or fold>.2 else 0.,parent=cannon,key=('foot_hem',near,view,fore)):
            shape(c,[(-5,-7),(5,-7),(9,3),(10,8),(4,7),(-1,10),(-8,7),(-8,1)],CLOTH if near else FAR,INK,1.4)
            c.poly([(-7,6),(-1,8),(4,6),(9,7),(4,9),(-1,11),(-8,8)],DEEP,None)
            c.line([(-3,-5),(-4,1),(-3,6)],SHADE,1.2)


_art = SheetGhostHorse()
TARGET_NAME = _art.TARGET_NAME
FRAME_SIZE = _art.FRAME_SIZE
GROUND = _art.GROUND
BODY_BOX = _art.BODY_BOX
ROWS = _art.ROWS
TWEENS = _art.TWEENS
ACTOR_METADATA = _art.ACTOR_METADATA
render_frame = _art.render_frame


def render(out_dir, **opts):
    return _art.render(out_dir, **opts)
