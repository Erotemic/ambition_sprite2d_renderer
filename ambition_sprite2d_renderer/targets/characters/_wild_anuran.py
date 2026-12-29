"""Small quadrupedal amphibians: shared anatomy and articulated hop cycle.

These are wildlife, not alternate poses or costumes of Frog and Toad.
Animation moves the local body and limbs; world motion is engine-owned.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

FRAME_SIZE = (320, 210)
GROUND = 186.
ROWS = [('idle', 12, 115), ('walk', 16, 75), ('run', 16, 55),
        ('turnaround', 5, 75), ('notice', 6, 90), ('jump_squat', 6, 55),
        ('jump', 8, 55), ('fall', 6, 85), ('land', 6, 55),
        ('swim', 16, 75), ('croak', 10, 95), ('hit', 5, 65),
        ('death', 8, 95), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'swim', 'fall', 'death_idle'}
TWEENS = ['idle', 'walk', 'run', 'swim', 'fall', 'jump', 'land']


@dataclass(frozen=True)
class Skin:
    name: str
    stout: bool
    ink: str
    base: str
    light: str
    shade: str
    far: str
    far_light: str
    belly: str
    mark: str
    iris: str
    web: str


FROG = Skin('wild_frog', False, '#263a2d', '#6b9d42', '#a1c55d', '#49713d',
            '#496c3e', '#7a984e', '#e0df9d', '#365a35', '#e7b653', '#b6c67b')
TOAD = Skin('wild_toad', True, '#46372c', '#96815a', '#c5ac7d', '#776047',
            '#705e49', '#9e8965', '#e2d3b1', '#6b5944', '#dc9e52', '#b7a17b')


def shape(c, pts, fill, edge=None, w=1.6):
    c.poly(catmull_rom_path(pts, steps=9), fill, edge, w)


class AnuranArt:
    FRAME_SIZE, GROUND, ROWS, TWEENS = FRAME_SIZE, GROUND, ROWS, TWEENS

    def __init__(self, skin):
        self.p = skin
        self.TARGET_NAME = skin.name
        self.BODY_BOX = (106, 99 if skin.stout else 94, 235, 187)
        species = 'Toad' if skin.stout else 'Frog'
        traits = ['animal', 'amphibian', 'quadruped', 'no_hands', species.lower()]
        self.ACTOR_METADATA = {
            'actor': {'character_id': skin.name, 'display_name': 'Wild ' + species},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
                     'mass_class': 'Light', 'locomotion_hint': 'Walk', 'traits': traits},
            'capabilities': {'traversal': {'walk': True, 'jump': True, 'swim': True}},
            'actions': {'default_preset': 'peaceful'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': {key: {'animation': row, 'events': []} for key, row in [
                ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
                ('locomotion.turnaround', 'turnaround'), ('traversal.jump', 'jump'),
                ('traversal.fall', 'fall'), ('locomotion.swim', 'swim'),
                ('combat.hurt', 'hit'), ('combat.death', 'death')]},
            'tags': traits,
            'authoring_description': ('A squat, warty terrestrial toad with short webbed toes.' if skin.stout else
                                      'A green pond frog with long folded hind legs, webbed toes and prominent eyes.'),
        }

    def wart(self, c, x, y, r):
        p = self.p
        c.oval((x, y), r, r*.67, p.shade, None)
        c.oval((x-.5, y-.65), r*.65, r*.37, p.light, None)

    def torso(self, c, root, pitch, view):
        p = self.p
        with c.part('torso', at=root, degrees=pitch, key=('torso', view)):
            if view == 'side':
                outline = ([(-52,10),(-54,-14),(-39,-36),(-13,-40),(17,-30),
                            (39,-16),(47,8),(31,29),(-1,34),(-35,27)] if p.stout else
                           [(-49,8),(-47,-10),(-29,-24),(-6,-29),(17,-23),
                            (38,-14),(46,8),(26,24),(-2,28),(-33,23)])
                dorsal = [(-46,-7),(-33,-20 if not p.stout else -31),(-10,-24 if not p.stout else -35),
                          (13,-19 if not p.stout else -26),(32,-12),(21,-8),(-1,-10),(-25,-12)]
                belly = [(-43,12),(-18,18),(6,15),(31,5),(43,7),(30,24),(3,29 if p.stout else 24),(-25,24)]
                spots = [(-36,-9),(-28,-20),(-15,-26),(-8,-11),(5,-20),(17,-9),(-33,5),(-15,4),(12,2)]
            elif view == 'quarter':
                outline = [(-47,6),(-42,-20),(-22,-35 if p.stout else -28),(-3,-35 if p.stout else -28),
                           (23,-23),(43,-5),(41,16),(25,30),(-10,33),(-36,22)]
                dorsal = [(-39,-12),(-22,-26),(-4,-28),(16,-19),(23,-8),(0,-11),(-24,-9)]
                belly = [(-30,10),(-8,17),(19,10),(37,1),(38,15),(22,26),(-7,29),(-27,22)]
                spots = [(-33,-10),(-24,-20),(-9,-25),(4,-16),(-28,7),(-11,3),(12,0)]
            else:
                w = 46 if p.stout else 38
                outline = [(-w,4),(-w*.85,-20),(-19,-33),(0,-35),(19,-33),(w*.85,-20),
                           (w,4),(w*.7,23),(0,32),(-w*.7,23)]
                dorsal = [(-w*.78,-10),(-22,-24),(0,-29),(22,-24),(w*.78,-10),(0,-13)]
                belly = [(-w*.6,0),(0,-9),(w*.6,0),(w*.58,19),(0,29),(-w*.58,19)]
                spots = [(-31,0),(-25,-13),(-15,-20),(15,-20),(25,-13),(31,0)]
            shape(c, outline, p.base, p.ink, 2.2)
            shape(c, dorsal, p.light)
            shape(c, belly, p.belly)
            if p.stout:
                for i, (x,y) in enumerate(spots):
                    self.wart(c, x, y, 2.4 + i%3*.6)
            elif view != 'front':
                # A pond frog's dorsolateral fold, with interrupted dark mottling.
                c.line(catmull_rom_path([(-43,-4),(-31,-12),(-10,-16),(12,-13),(31,-9)],closed=False,steps=7), p.mark, 2.7)
                c.line(catmull_rom_path([(-42,-7),(-30,-15),(-10,-19),(12,-16),(31,-12)],closed=False,steps=7),p.light,1.5)
                for i,(x,y) in enumerate(spots[::2]):
                    c.oval((x,y+5),3+i%2,2.,p.shade,None,angle=-18)

    def head(self, c, root, pitch, view, blink):
        p = self.p
        # The paired eye domes are part of the skull outline, not stalks.
        with c.part('head', at=root, degrees=pitch, key=('head',view)):
            if view == 'side':
                c.oval((7,-17),12,12,p.far,p.ink,1.5)
                outline = [(-24,4),(-22,-11),(-13,-21),(-5,-25),(9,-22),(18,-12),
                           (35,-6),(42,3),(39,13),(22,22),(-3,21),(-19,15)]
                if p.stout:
                    outline = [(-28,7),(-28,-11),(-20,-22),(-6,-26),(11,-23),
                               (22,-12),(37,-7),(43,2),(40,14),(21,25),(-5,25),(-23,19)]
                belly = [(-21,11),(-5,13),(17,9),(36,5),(41,9),(26,19),(1,22),(-17,17)]
                mouth = [(-20,8),(-4,12),(17,7),(31,4),(40,3)]
                highlight = [(-20,-7),(-15,-17),(-4,-19),(10,-17),(21,-9),(34,-5),(16,-5),(-4,-7)]
            elif view=='quarter':
                # The camera-side brow projects back toward the body; the
                # opposite brow is farther forward and higher on screen.
                outline = [(-32,1),(-30,-13),(-23,-24),(-13,-28),(-2,-21),(7,-17),
                           (17,-23),(26,-25),(33,-19),(42,-10),(51,1),
                           (45,12),(27,22),(4,25),(-19,20),(-31,12)]
                belly = [(-29,7),(-12,12),(8,12),(29,9),(48,3),(42,15),(25,21),(3,24),(-19,17)]
                mouth = [(-28,5),(-9,10),(10,12),(32,8),(48,2)]
                highlight = [(-27,-6),(-23,-19),(-13,-23),(-1,-15),(9,-12),
                             (19,-20),(27,-20),(40,-5),(7,-5)]
            else:
                w = 43
                outline = [(-w,1),(-w*.86,-13),(-25,-24),(-13,-25),(0,-17),(14,-24),(27,-24),
                           (w*.91,-12),(w,3),(w*.82,15),(16,23),(0,25),(-19,22),(-w*.83,14)]
                belly = [(-w*.91,6),(-20,11),(0,12),(20,10),(w*.91,5),(w*.72,17),(0,24),(-w*.73,17)]
                mouth = [(-w*.91,4),(-22,10),(0,12),(22,10),(w*.91,4)]
                highlight = [(-w*.86,-6),(-25,-19),(-13,-20),(0,-10),(15,-20),(27,-19),(w*.85,-5),(0,-5)]
            shape(c,outline,p.base,p.ink,2.1)
            shape(c,highlight,p.light)
            shape(c,belly,p.belly)
            c.line(catmull_rom_path(mouth,closed=False,steps=8),p.ink,1.55)
            if view=='side':
                c.oval((33,-3),1.8,1.15,p.ink,None,angle=15)
                # Tympanum behind eye, a distinct patch on the skull.
                c.oval((-15,-3),7.5,6.8,p.shade,p.mark,1.0)
                c.oval((-16,-4),4.9,3.9,p.base,None)
                if p.stout:
                    # Parotoid gland just behind the brow/ear.
                    c.oval((-22,-10),11,6,p.shade,p.ink,.85,angle=35)
                    c.oval((-24,-12),7.5,3.0,p.light,None,angle=35)
                    for j,(x,y) in enumerate([(-21,1),(-12,10),(9,-6),(21,0)]):
                        self.wart(c,x,y,2.+j%2*.45)
                else:
                    c.line([(-20,3),(-12,1),(-4,-1)],p.mark,1.3)
            else:
                for x in (-7,7):
                    c.oval((x+(5 if view=='quarter' else 0),-2),1.5,1.,p.ink,None)
                if p.stout:
                    for x,y in [(-31,0),(-24,8),(27,0),(22,9)]:
                        self.wart(c,x,y,2.5)
        if view=='side':
            eye_specs = [('near',(-3,-17),11.,10.)]
        elif view=='quarter':
            # In a right-facing three-quarter view the visible flank is
            # on the left of the muzzle. The opposite eye is farther away
            # and its outward-facing iris is seen more obliquely.
            eye_specs = [('far',(22,-20),8.5,8.7),('near',(-15,-17),11.5,11.)]
        else:
            eye_specs = [('far',(-21,-15),11.,10.),('near',(22,-15),11.,10.)]
        for name,(x,y),rx,ry in eye_specs:
            loc=add(root,rot((x,y),pitch))
            with c.part(name+'_eye',at=loc,degrees=pitch,parent='head',key=('eye',view,name,blink)):
                quarter = view == 'quarter'
                far = quarter and name == 'far'
                dome = p.far_light if far else p.base
                c.oval((0,0),rx+2.8,ry+2.5,dome,p.ink,1.4)
                if blink:
                    c.line([(-rx*.80,1),(0,3),(rx*.80,1)],p.ink,1.7)
                    c.line([(-rx*.55,-4),(rx*.4,-5)],p.light,1.2)
                else:
                    if quarter:
                        # The far eye is foreshortened and the near eye's
                        # pupil follows the direction of the snout. Keep
                        # both catchlights within their respective pupils.
                        iris_x = .6 if far else 1.1
                        iris_rx = rx*.87 if far else rx*.92
                        pupil_x = iris_x + (1.0 if far else 1.7)
                        pupil_rx = iris_rx*(.73 if far else .72)
                        c.oval((iris_x,0),iris_rx,ry,p.iris,p.mark,1.3)
                        c.oval((pupil_x,1.),pupil_rx,ry*.45,p.ink,None)
                        c.oval((pupil_x-pupil_rx*.35,-.9),
                               1.4 if far else 2.4,1.4 if far else 1.7,'#f8efcc',None)
                    else:
                        c.oval((0,0),rx,ry,p.iris,p.mark,1.3)
                        c.oval((1.1,1.),rx*.76,ry*.45,p.ink,None)
                        c.oval((-2.7,-1.5),2.4,1.7,'#f8efcc',None)
                    if p.stout:
                        # Heavier brow and more horizontal lid on the toad.
                        shape(c,[(-rx,-2),(-rx*.7,-ry*.8),(0,-ry),(rx*.8,-ry*.6),(rx,-2),(0,-4)],dome)
                        c.line([(-rx,-2),(0,-4),(rx,-2)],p.ink,1.)
                    else:
                        c.line([(-rx*.7,-ry*.65),(-1,-ry*.9),(rx*.55,-ry*.7)],p.light,1.0)

    def foot(self, c, name, at, angle, fore, near, view):
        p = self.p
        col,light=(p.base,p.light) if near or view=='front' else (p.far,p.far_light)
        # Toes radiate from the metatarsal pivot. The pond frog has longer
        # rear toes and a continuous web; toad has shorter, separate tips.
        with c.part(name+'_foot',at=at,degrees=angle,key=('foot',fore,near,view)):
            if view=='front':
                toe_len=(10 if fore else (15 if p.stout else 19))
                direction=-1 if not near else 1
                shape(c,[(-6,-3),(5,-3),(9,3),(6,8),(-6,8),(-9,3)],col,p.ink,1.3)
                for i in range(4 if fore else 5):
                    x=(i-(1.5 if fore else 2))*3.5
                    tip=(x*1.4+direction*2, min(9.,toe_len*.55-abs(x)*.20))
                    c.line([(x*.6,3),tip],p.ink,3.1)
                    c.line([(x*.6,3),tip],light,1.8)
                    c.disk(tip,1.65,light,p.ink,.65)
            else:
                length=(15 if fore else (21 if p.stout else 31))*(.8 if view=='quarter' else 1.)
                shape(c,[(-5,-3),(3,-4),(length*.40,-2),(length*.52,2),(length*.28,5),(-5,4)],col,p.ink,1.3)
                count=4 if fore else 5
                tips=[]
                for i in range(count):
                    f=i/(count-1)
                    tips.append((length*(.73+.27*math.sin(math.pi*f)), -5+10*f))
                if not fore and not p.stout:
                    web=[(length*.23,0)]
                    for tip in tips:
                        web.append((tip[0]*.83,tip[1]*.80))
                    c.poly(web,p.web,p.shade,.9)
                for i,tip in enumerate(tips):
                    start=(length*.27, (i-(count-1)*.5)*1.7)
                    mid=((start[0]+tip[0])*.5,(start[1]+tip[1])*.5-1.)
                    c.line([start,mid,tip],p.ink,3.1)
                    c.line([start,mid,tip],light,1.8)
                    c.disk(tip,1.5,light,p.ink,.65)

    def limb(self, c, name, top, target, fore, near, view, angle):
        p=self.p
        col,light=(p.base,p.light) if near or view=='front' else (p.far,p.far_light)
        if fore:
            l1,l2=(22.,25.) if p.stout else (24.,27.)
            pole=(1.,.1) if near else (-1.,.1)
        else:
            l1,l2=(31.,32.) if p.stout else (43.,43.)
            pole=(1.,0.) if near else (-1.,0.)
        if view=='front':
            l1*=.70 if not fore else .85
            l2*=.70 if not fore else .85
        # Fixed bend sign in profile avoids a knee flip when the target
        # crosses the world-space pole during a swimming stroke.
        if view == "front":
            joint, ankle = two_bone_ik_points(top, target, l1, l2, pole=pole, extension_margin=.3)
        else:
            joint, ankle = two_bone_ik_points(top, target, l1, l2, bend=-1. if fore else 1., extension_margin=.3)
        limb_segment(c,name+'_shank',joint,ankle,5.4 if fore else (9.5 if p.stout else 9.),
                     3.7 if fore else 4.8,col,light,p.ink)
        if fore:
            limb_segment(c,name+'_upper',top,joint,7.5,5.5,col,light,p.ink)
        else:
            dx,dy=sub(joint,top)
            degrees=math.degrees(math.atan2(-dx,dy))
            # Rounded muscular thigh follows a constant-length femur.
            width=17.5 if p.stout else 15.5
            if not near and view!='front': width*=.86
            with c.part(name+'_thigh',at=top,degrees=degrees,key=('thigh',near,view)):
                outline=[(-width*.65,-9),(0,-13),(width*.73,-7),(width,9),
                         (width*.73,l1*.58),(8,l1+4),(-6,l1+5),(-width*.74,l1*.64),(-width,7)]
                shape(c,outline,col,p.ink,1.65)
                shape(c,[(-width*.64,-6),(0,-9),(width*.56,-3),(width*.63,10),
                         (width*.32,l1*.54),(-width*.37,l1*.58),(-width*.72,12)],light)
                if p.stout:
                    for x,y,r in [(-7,5,2.5),(5,11,3),(-4,19,2.2)]:self.wart(c,x,y,r)
                else:
                    for y in (7,18,29):
                        shape(c,[(-width*.87,y-4),(-width*.5,y-6),(width*.62,y+1),
                                 (width*.44,y+4),(-width*.42,y)],p.shade)

        self.foot(c,name,ankle,angle,fore,near,view)

    def scene(self, anim, i, n, view='side'):
        c=PartScene(self, subpixel=True)
        c.contour=CARTOON
        p=self.p
        t=frame_phase(i,n,anim in LOOPS)
        tr=lambda keys:smooth_track(t,keys)
        bob=pitch=head_nod=stretch=tuck=air=0.
        blink=anim=='idle' and .5<t<.61
        hop=anim=='run' or (anim=='walk' and not p.stout)
        walk=anim=='walk' and p.stout
        if hop:
            # Compress, extend rear legs, gather, catch with forelegs, recover.
            # The two hind legs push as a pair, unlike a four-beat gait.
            amp=.65 if p.stout else (1. if anim=='run' else .75)
            bob=amp*tr([(0,0),(.15,7),(.21,-10),(.29,-26),(.34,-24),(.50,-24),(.70,-6),(.84,5),(1,0)])
            pitch=tr([(0,0),(.16,5),(.32,-18),(.50,-9),(.70,14),(.84,5),(1,0)])
            stretch=amp*tr([(0,0),(.15,0),(.34,1),(.49,.85),(.66,.15),(.80,0),(1,0)])
            tuck=tr([(0,0),(.16,1),(.34,0),(.50,0),(.67,.75),(.82,.5),(1,0)])
            air=amp*tr([(0,0),(.18,0),(.30,25),(.39,28),(.57,23),(.72,0),(1,0)])
        elif walk:
            bob=1.7*math.sin(math.tau*t*2)
            pitch=2*math.sin(math.tau*t)
        elif anim=='idle':
            bob=1.3*math.sin(math.tau*t)
            head_nod=1.2*math.sin(math.tau*t+.4)
        elif anim=='notice':
            head_nod=-10*tr([(0,0),(1,1)])
        elif anim=='jump_squat':
            tuck=tr([(0,0),(1,1)]); bob=7*tuck; pitch=4*tuck
        elif anim=='jump':
            stretch=tr([(0,.55),(.28,1),(1,.25)]); air=tr([(0,3),(.4,28),(1,22)])
            bob=-7-18*stretch; pitch=tr([(0,-8),(.3,-18),(1,-2)])
        elif anim=='fall':
            air=17; tuck=.5; pitch=12
        elif anim=='land':
            tuck=tr([(0,.35),(.32,1),(1,0)]); bob=8*tuck; pitch=9*tuck
        elif anim=='swim':
            # Bilateral breaststroke: extend rear legs together, then fold.
            stretch=tr([(0,0),(.22,0),(.49,1),(.68,.9),(1,0)])
            tuck=1-stretch; air=22; bob=-10-4*stretch; pitch=-4+6*stretch
        elif anim=='croak':
            bob=-2*math.sin(math.pi*t); head_nod=-5*math.sin(math.pi*t)
        elif anim=='hit':
            tuck=math.sin(math.pi*t); bob=6*tuck; pitch=-12*tuck; blink=tuck>.3
        elif anim in ('death','death_idle'):
            tuck=t if anim=='death' else 1.; bob=18*tuck; pitch=9*tuck; blink=tuck>.4
        root=(160., 143.+bob-(3 if p.stout else 0))
        B=lambda pt:add(root,rot(pt,pitch))
        if view=='side':
            limbs=[('far_hind',(-32,0),-47,-6,False,False),('far_fore',(27,0),35,-6,True,False),
                   ('near_hind',(-29,1),-40,0,False,True),('near_fore',(30,2),38,0,True,True)]
            head=B((31,-20 if p.stout else -18))
        elif view=='quarter':
            limbs=[('far_hind',(-30,0),-47,-9,False,False),('far_fore',(24,0),38,-7,True,False),
                   ('near_hind',(-25,3),-38,-1,False,True),('near_fore',(13,4),20,0,True,True)]
            head=B((24,-20))
        else:
            limbs=[('far_hind',(-27,2),-47,-5,False,False),('near_hind',(27,2),47,-5,False,True),
                   ('far_fore',(-14,3),-19,0,True,False),('near_fore',(14,3),19,0,True,True)]
            head=B((0,-23))
        def draw(spec):
            name,top,x,depth,fore,near=spec
            lift=air; angle=0.
            if walk:
                off={ 'far_hind':.0,'near_fore':.15,'near_hind':.5,'far_fore':.65 }[name]
                x,lift,angle=sample_step(t+off,x,8.,9.,stance=.62)
            elif hop or anim in ('jump','fall','swim','land','jump_squat','hit','death','death_idle'):
                if fore:
                    x += 6*tuck+12*stretch
                    angle=-9*stretch
                    if hop:
                        lift+=amp*tr([(0,0),(.15,0),(.24,9),(.39,0),(1,0)])
                else:
                    x += 10*tuck - (47 if p.stout else 67)*stretch
                    angle=145*stretch
                    if anim!='swim':
                        # The foot rolls onto its toes during push-off.
                        # Lift the ankle by the downward projection of the
                        # long toes, rather than rotating them through soil.
                        toe_length=21 if p.stout else 31
                        lift+=max(0.,math.sin(math.radians(angle)))*toe_length
                if anim=='swim':
                    if fore:
                        x -= 22*stretch; lift+=12*tuck
                    else:
                        lift+=10*stretch
                        angle=-175*stretch
            if anim=='swim' and not fore:
                # Nearly horizontal hind-leg thrust along the swimming axis.
                goal=(root[0]+x,root[1]+26*(1-stretch)+4*stretch+depth)
            else:
                goal=(root[0]+x,GROUND-(10 if view=='front' else 7)+depth-lift)
            self.limb(c,name,B(top),goal,fore,near,view,angle)
        for spec in limbs[:2]: draw(spec)
        self.torso(c,root,pitch,view)
        for spec in limbs[2:]: draw(spec)
        if anim=='croak':
            f=math.sin(math.pi*t)
            # Local throat inflation, discrete reusable component samples.
            if f>.05:
                k=round(f*5)/5
                with c.part('throat',at=add(head,rot((14,17),pitch+head_nod)),degrees=pitch+head_nod,
                            key=('throat',k,view)):
                    c.oval((0,4*k),12+7*k,5+11*k,p.belly,p.ink,1.3)
                    c.oval((-4,2*k),7+5*k,3+5*k,'#eee6c0',None)
        self.head(c,head,pitch+head_nod,view,blink)
        return c

    def pose(self,anim,i,n,view='side'):
        return self.scene(anim,i,n,view).finish(ground_lock=anim in ('death','death_idle'))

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
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,
            actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,
            out_dir,tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                                'canonical_transparent') if out.get(k)]+list(parts.values())
