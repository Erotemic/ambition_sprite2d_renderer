"""Shared rabbit anatomy, bounding gait, and optional branched antlers."""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.rig import (add, sub, mul, unit, perp, rotate_point as rot,
                            frame_phase as phase, smooth_track as track)
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

FRAME_SIZE = (280, 250)
GROUND = 229.
BODY_BOX = (73, 130, 206, 230)
ROWS = [('idle', 12, 110), ('walk', 16, 60), ('run', 16, 42),
        ('turnaround', 5, 70), ('notice', 6, 85), ('jump_squat', 6, 50),
        ('jump', 7, 50), ('fall', 6, 80), ('land', 6, 45),
        ('hit', 6, 65), ('death', 10, 85), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'fall', 'death_idle'}
TWEENS = ['idle', 'walk', 'run', 'fall']
STANCE = .38


def gait_phase(t, fore, near):
    return (t + (.5 if fore else 0.) + (0. if near else (.025 if fore else .055))) % 1.


@dataclass(frozen=True)
class Coat:
    ink: str
    fur: str
    light: str
    shade: str
    far: str
    far_light: str
    belly: str
    pale: str
    ear: str
    ear_dark: str
    nose: str
    iris: str


COATS = {
    'rabbit': Coat('#352d2c', '#937c69', '#baa18a', '#6f5b52',
                   '#6f6059', '#9a877b', '#d0bca3', '#f0e2cf',
                   '#c2928f', '#996a6d', '#66484a', '#735042'),
    'jackalope': Coat('#382c29', '#af8053', '#d4ac77', '#865d42',
                      '#826047', '#ad8962', '#d8be91', '#f1dfbd',
                      '#c58e80', '#955f57', '#684543', '#975c30'),
}


def shape(c, pts, fill, edge=None, w=1.8):
    c.poly(catmull_rom_path(pts, steps=9), fill, edge, w)


def angle_down(a, b):
    dx, dy = sub(b, a)
    return math.degrees(math.atan2(-dx, dy))


def tapered_branch(c, pts, radii, fill, edge, highlight):
    """Draw a curved bone branch with a narrow tip."""
    # Sample the authored centreline and widths with the same spline.
    samples = catmull_rom_path(pts, closed=False, steps=8)
    left, right = [], []
    for i, (x, y) in enumerate(samples):
        k = min(len(radii)-2, i//8)
        f = i/8-k
        r = radii[k]*(1-f)+radii[k+1]*f
        a, b = samples[max(0, i-1)][:2], samples[min(len(samples)-1, i+1)][:2]
        n = perp(unit(sub(b, a)))
        left.append(add((x, y), mul(n, max(.35, r))))
        right.append(add((x, y), mul(n, -max(.35, r))))
    c.poly(left + right[::-1], fill, edge, 1.25)
    c.line([add(mul(a, .72), mul(b, .28)) for a, b in zip(left[1:-2], right[1:-2])],
           highlight, .9)


class LagomorphArt:
    FRAME_SIZE, GROUND, BODY_BOX = FRAME_SIZE, GROUND, BODY_BOX
    ROWS, TWEENS = ROWS, TWEENS

    def __init__(self, species):
        self.TARGET_NAME = species
        self.p = COATS[species]
        self.antlered = species == 'jackalope'
        traits = ['animal', 'lagomorph', 'quadruped', 'no_hands']
        if self.antlered:
            traits += ['fantasy', 'antlered']
        self.ACTOR_METADATA = {
            'actor': {'character_id': species, 'display_name': species.title()},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
                     'mass_class': 'Light', 'locomotion_hint': 'Walk', 'traits': traits},
            'capabilities': {'traversal': {'walk': True, 'jump': True}},
            'actions': {'default_preset': 'peaceful'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'animation_bindings': {key: {'animation': row, 'events': []} for key, row in [
                ('default', 'idle'), ('locomotion.walk', 'walk'), ('locomotion.run', 'run'),
                ('locomotion.turnaround', 'turnaround'), ('locomotion.jump', 'jump'),
                ('locomotion.fall', 'fall'), ('combat.hurt', 'hit'), ('combat.death', 'death')]},
            'tags': traits,
            'authoring_description': ('A tawny hare-like rabbit with paired branched antlers.'
                                      if self.antlered else
                                      'A brown-grey rabbit with long ears, strong hind legs, and a pale cottontail.'),
            'gameplay_description': 'A bounding animal. Its motion and behavior are controlled by the game.',
        }

    def torso(self, c, root, pitch, view):
        p = self.p
        with c.part('torso', at=root, degrees=pitch, key=('torso', view)):
            if view == 'side':
                outline = [(-48, 8), (-47,-12), (-34,-28), (-13,-31), (8,-22),
                           (28,-19), (43,-25), (50,-10), (43,10), (26,24),
                           (1,29), (-30,25), (-45,19)]
                upper = [(-43,-8), (-34,-24), (-13,-27), (6,-18), (26,-15),
                         (36,-17), (25,-7), (8,-6), (-10,-11), (-29,-14)]
                belly = [(-29,13), (-3,16), (20,8), (39,-4), (42,7),
                         (25,21), (1,26), (-23,22)]
            elif view == 'quarter':
                outline = [(-43,0), (-39,-17), (-25,-31), (-8,-29), (7,-19),
                           (26,-19), (36,-10), (42,7), (30,27),
                           (6,32), (-25,24), (-39,15)]
                upper = [(-39,-6), (-25,-26), (-10,-25), (8,-15), (24,-15),
                         (22,-5), (5,-6), (-13,-12), (-30,-9)]
                belly = [(-17,12), (5,12), (24,0), (35,3), (29,19),
                         (9,28), (-13,22)]
            else:
                outline = [(-29,-20), (-18,-30), (0,-31), (18,-30), (29,-20),
                           (37,4), (33,23), (18,30), (0,32), (-18,30), (-33,23), (-37,4)]
                upper = [(-28,-15), (-18,-24), (0,-26), (18,-24), (28,-15),
                         (14,-8), (0,-10), (-14,-8)]
                belly = [(-20,-3), (0,-7), (20,-3), (23,15), (16,27),
                         (0,30), (-16,27), (-23,15)]
            shape(c, outline, p.fur, p.ink, 2.3)
            shape(c, upper, p.light)
            shape(c, belly, p.belly)
            for x, y in ([(-33,-12), (-22,-16), (-12,-12), (-38,4), (-19,5), (7,-10)]
                         if view != 'front' else [(-25,-6), (-28,8), (25,-6), (28,8)]):
                c.line([(x-3,y-2),(x+1,y+1),(x+4,y+1)], p.shade, .85)

    def tail(self, c, root, pitch, view):
        p = self.p
        if view == 'front':
            return
        with c.part('tail', at=root, degrees=pitch, key=('tail', view)):
            shape(c, [(4,4), (-7,8), (-18,3), (-24,-5), (-21,-14),
                      (-13,-16), (-6,-13), (1,-8)], p.pale, p.ink, 1.9)
            shape(c, [(-21,-4),(-17,-9),(-14,-7),(-10,-9),(-6,-3),(1,1),(-7,5),(-16,1)],p.belly)
            c.line([(-20,-5),(-16,-8),(-15,-5)],p.light,1.0)

    def leg(self, c, name, top, goal, fore, near, view, foot_angle):
        p = self.p
        col, light, edge = (p.fur, p.light, p.ink) if near or view == 'front' else (p.far, p.far_light, p.ink)
        # The paired hind limbs have a forward knee and a long hock.
        if view == 'front':
            bend = -1. if 'far' in name else 1.
        else:
            bend = -1. if fore else 1.
        L1, L2 = (25., 26.) if fore else (31., 33.)
        if view == 'front':
            L1, L2 = (18., 22.) if fore else (25., 26.)
        if self.antlered:
            L1 += 2.
            L2 += 2.
        knee, ankle = two_bone_ik_points(top, goal, L1, L2, bend=bend, extension_margin=.15)
        # The paw is a separate rigid piece. In the side view the rear toes
        # extend much farther forward than the front toes.
        with c.part(name+'_paw', at=ankle, degrees=foot_angle,
                    key=('paw', fore, near, view)):
            if view == 'front':
                pts = [(-8,-4), (5,-4), (10,1), (11,5), (5,8), (-6,8), (-10,4)]
                shape(c, pts, col, edge, 1.6)
                c.line([(-3,3),(-3,7)],p.shade, .9)
                c.line([(3,3),(3,7)],p.shade, .9)
            else:
                toe = 14 if fore else 26
                if view == 'quarter':
                    toe *= .72
                shape(c, [(-7,-3),(-3,-6),(6,-3),(toe-3,-1),(toe,3),
                          (toe-3,6),(2,7),(-7,4)], col, edge,1.6)
                shape(c, [(1,-2),(toe-5,0),(toe-3,3),(4,4)], light)
                c.line([(toe-5,3),(toe-2,4)],p.shade, .9)
        limb_segment(c, name+'_lower', knee, ankle,
                     6.1 if fore else 8.1, 4.1 if fore else 5.8,
                     col, light, edge)
        if fore:
            limb_segment(c, name+'_upper', top, knee, 9., 6.1, col, light, edge)
        else:
            # The thigh is a single broad haunch, not a thin rod with a disc.
            a = angle_down(top,knee)
            with c.part(name+'_haunch', at=top, degrees=a,
                        key=('haunch', near, view)):
                length = L1
                width = 18.5 if near or view == 'front' else 15.8
                outline = [(-width*.66,-12),(0,-16),(width*.84,-8),
                           (width,7),(width*.69,length*.67),(7,length+5),
                           (-7,length+5),(-width*.75,length*.59),(-width,5)]
                shape(c, outline,col)
                # The roots blend into the rump; outline the exposed knee.
                c.line(catmull_rom_path(outline[2:]+outline[:1], closed=False,steps=9), edge,1.8)
                shape(c, [(-width*.65,-7),(-3,-12),(width*.30,-9),(width*.50,2),
                          (width*.11,length*.42),(-width*.47,length*.37),(-width*.72,4)],light)
                c.line([(-width*.53,9),(-width*.27,14),(-width*.2,19)],p.shade,1.1)
                c.line([(width*.39,17),(width*.22,23)],p.shade,1.)

    def ear(self, c, name, root, angle, near, view):
        p = self.p
        length = (65. if self.antlered else 57.) * (1. if near or view == 'front' else .93)
        w = 12. if near or view == 'front' else 10.5
        col = p.fur if near or view == 'front' else p.far
        light = p.light if near or view == 'front' else p.far_light
        with c.part(name, at=root, degrees=angle, parent='head',
                    key=('ear', near, view)):
            shape(c, [(-6,6),(-w,-14),(-w*.9,-length*.60),(-w*.55,-length*.87),
                      (0,-length),(w*.65,-length*.88),(w,-length*.55),
                      (w*.78,-12),(5,5)], col,p.ink,2.)
            shape(c, [(-4,0),(-w*.65,-16),(-w*.58,-length*.66),(-1,-length*.89),
                      (w*.51,-length*.71),(w*.60,-length*.43),(4,-10)],
                  p.ear if near or view == 'front' else p.ear_dark)
            shape(c, [(-3,0),(-w*.55,-17),(-w*.32,-length*.57),(0,-length*.69),
                      (-.5,-length*.37),(2,-13)],p.ear_dark)
            c.line([(-w*.66,-length*.30),(-w*.71,-length*.58),(-w*.38,-length*.82)],light,1.4)
            if self.antlered:
                shape(c,[(-w*.55,-length*.87),(0,-length),(w*.65,-length*.88),
                         (w*.85,-length*.75),(1,-length*.85)],p.shade)

    def antler(self, c, name, root, angle, side, view):
        # Independent paired antlers have their own roots on the skull.
        # The outlines branch into three tapered tines, not a forked ear.
        near = name == 'near_antler'
        fill = '#cfb78d' if near or view == 'front' else '#a58d6e'
        light = '#eee0b9' if near or view == 'front' else '#c4af8b'
        edge = '#67503b'
        if view == 'front':
            beam = [(0,0),(side*13,-21),(side*29,-40),(side*41,-57),(side*44,-72)]
            forks = [[(side*13,-21),(side*26,-24),(side*37,-34)],
                     [(side*29,-40),(side*28,-56),(side*23,-67)],
                     [(side*38,-52),(side*52,-53),(side*59,-63)]]
        elif view == 'quarter':
            sign = side
            beam = [(0,0),(sign*9,-22),(sign*23,-40),(sign*34,-57),(sign*36,-72)]
            forks = [[(sign*9,-22),(sign*22,-25),(sign*30,-35)],
                     [(sign*23,-40),(sign*20,-56),(sign*15,-66)],
                     [(sign*31,-52),(sign*44,-54),(sign*50,-64)]]
        else:
            if near:
                beam = [(0,0),(15,-21),(31,-39),(39,-55),(43,-70)]
                forks = [[(15,-21),(30,-23),(42,-32)],
                         [(31,-39),(48,-39),(60,-48)],
                         [(39,-55),(36,-67),(32,-77)]]
            else:
                beam = [(0,0),(3,-22),(6,-43),(6,-66),(1,-79)]
                forks = [[(3,-22),(17,-32),(19,-43)],
                         [(6,-43),(-3,-53),(-5,-64)],
                         [(6,-66),(17,-68),(21,-76)]]
        with c.part(name, at=root, degrees=angle, parent='head',
                    key=('antler', view, near, side)):
            for pts in forks:
                tapered_branch(c,pts,[3.,2.2,.38],fill,edge,light)
            tapered_branch(c,beam,[5.4,4.5,3.7,2.2,.4],fill,edge,light)
            c.line([(-3,-3),(2,-6),(4,-5)], '#967b5a',1.1)

    def head(self, c, root, angle, view, ears, blink):
        p = self.p
        if view == 'side':
            attachments = [('far',(-11,-13),8.,False),('near',(-19,-10),-17.,True)]
            antlers = [('far',(1,-20),1),('near',(13,-16),1)]
        elif view == 'quarter':
            attachments = [('far',(8,-15),12.,False),('near',(-16,-12),-13.,True)]
            antlers = [('far',(13,-17),1),('near',(-6,-20),-1)]
        else:
            attachments = [('far',(-12,-15),-8.,False),('near',(12,-15),8.,True)]
            antlers = [('far',(-18,-13),-1),('near',(18,-13),1)]
        def attach(pt):
            return add(root,rot(pt,angle))
        # Paint the farther appendages first. All appendages use head space.
        for label,pt,a,near in attachments[:1]:
            self.ear(c,label+'_ear',attach(pt),angle+a+ears,near,view)
        if self.antlered:
            for label,pt,s in antlers[:1]:
                self.antler(c,label+'_antler',attach(pt),angle,s,view)
        with c.part('head', at=root,degrees=angle,key=('head',view)):
            if view == 'side':
                outline = [(-28,1),(-24,-17),(-9,-24),(9,-22),(24,-12),
                           (32,-2),(37,8),(32,17),(17,21),(3,26),(-17,19)]
                highlight = [(-23,-8),(-16,-18),(-3,-20),(12,-17),(23,-9),
                             (13,-7),(0,-11),(-13,-10)]
                cheek = [(-14,8),(-1,5),(10,6),(21,0),(32,4),(33,12),
                         (24,18),(9,22),(-7,18)]
            elif view == 'quarter':
                outline = [(-25,-7),(-16,-21),(4,-24),(21,-18),(27,-6),(31,5),
                           (35,12),(27,21),(13,25),(-7,24),(-22,15)]
                highlight = [(-20,-9),(-11,-18),(6,-19),(20,-13),(21,-7),(7,-9),(-9,-10)]
                cheek = [(-18,8),(-4,3),(9,5),(21,0),(29,6),(31,14),(18,22),(3,22),(-11,17)]
            else:
                outline = [(-28,-5),(-20,-21),(0,-24),(20,-21),(28,-5),
                           (29,12),(20,22),(0,27),(-20,22),(-29,12)]
                highlight = [(-23,-10),(-15,-19),(0,-20),(15,-19),(23,-10),
                             (10,-9),(0,-13),(-10,-9)]
                cheek = [(-25,6),(-14,3),(0,8),(14,3),(25,6),(24,16),(12,23),(0,24),(-12,23),(-24,16)]
            shape(c,outline,p.fur,p.ink,2.3)
            shape(c,highlight,p.light)
            shape(c,cheek,p.belly)
            if view == 'side':
                shape(c,[(13,8),(22,3),(32,5),(34,10),(29,15),(20,16)],p.pale)
            elif view == 'quarter':
                shape(c,[(10,9),(23,4),(31,8),(31,14),(22,18),(14,17)],p.pale)
            else:
                for s in (-1,1):
                    shape(c,[(s*2,8),(s*12,5),(s*21,9),(s*18,16),(s*7,20),(s*2,16)],p.pale)
        for label,pt,a,near in attachments[1:]:
            self.ear(c,label+'_ear',attach(pt),angle+a+ears*.8,near,view)
        if self.antlered:
            for label,pt,s in antlers[1:]:
                self.antler(c,label+'_antler',attach(pt),angle,s,view)
        with c.part('face', at=root,degrees=angle,parent='head',key=('face',view,blink)):
            if view=='side':
                eyes=[(10,-6,6.1,7.5)]; nose=(33,7)
            elif view=='quarter':
                eyes=[(-1,-5,6.4,7.6),(22,-4,3.6,5.2)]; nose=(29,10)
            else:
                eyes=[(-14,-3,5.7,7.1),(14,-3,5.7,7.1)]; nose=(0,10)
            for x,y,rx,ry in eyes:
                if blink:
                    c.line([(x-rx,y),(x,y+1.5),(x+rx,y)],p.ink,2.)
                else:
                    c.oval((x,y),rx+1,ry+1,p.shade,None)
                    c.oval((x,y),rx,ry,p.iris,p.ink,1.5)
                    c.oval((x+.8,y+.4),rx*.70,ry*.85,'#2c2424',None)
                    c.oval((x-1.6,y-2.5),1.8,2.1,'#fff5de',None)
                    c.oval((x+2.4,y+2.7),.7,.8,p.light,None)
                c.line([(x-rx-1,y-ry-2),(x,y-ry-3),(x+rx-1,y-ry-1)],p.shade,1.1)
            x,y=nose
            c.poly([(x-5,y-2),(x+4,y-2),(x+3,y+2),(x,y+5),(x-3,y+2)],p.nose,p.ink,1.)
            c.line([(x-2,y-1),(x+1,y-1)],p.ear,1.)
            if view=='front':
                for s in (-1,1):
                    c.line([(x,y+4),(x+s*4,y+9),(x+s*11,y+8)],p.nose,1.1)
                    for d in (-1,3,7):
                        c.line([(s*13,11+d),(s*25,8+d*1.5),(s*37,7+d*2)],p.shade,.75)
            else:
                c.line([(x-1,y+4),(x-6,y+8),(x-13,y+7)],p.nose,1.15)
                for j in range(3):
                    c.oval((x-10-j*2,y-1+j*3),.75,.75,p.shade,None)
                    c.line([(x-10,y+j*2),(x+5,y-5+j*6),(x+15,y-7+j*8)],p.shade,.75)

    def scene(self, anim, i, n, view='side'):
        """Build a named part scene in the selected pose."""
        t=phase(i,n,anim in LOOPS)
        c=PartScene(self,subpixel=True)
        c.contour=CARTOON
        bob=pitch=nod=fold=lift=0.
        ear_swing=3*math.sin(math.tau*t)
        blink = anim=='idle' and .49<t<.59
        gait=anim in ('walk','run')
        if gait:
            speed=1. if anim=='walk' else 1.35
            bob=track(t,[(0,3),(.13,7),(.30,-5*speed),(.40,-13*speed),
                         (.46,-9*speed),(.50,-4),(.61,1),(.72,4),(.85,1),(1,3)])
            pitch=track(t,[(0,6),(.12,-2),(.25,-14),(.35,-13),(.43,3),
                           (.50,13),(.65,10),(.82,3),(1,6)])
            nod=-pitch*.6
            ear_swing=track(t,[(0,-4),(.21,-20),(.45,-27),(.7,9),(1,-4)])*speed
        elif anim=='idle':
            bob=.8*math.sin(math.tau*t)
            nod=1.5*math.sin(math.tau*t+.3)
        elif anim=='notice':
            nod=-12*math.sin(math.pi*t/2); ear_swing=18*math.sin(math.pi*t/2)
        elif anim=='jump_squat':
            fold=track(t,[(0,0),(1,1)])
            bob=8*fold; pitch=-6*fold; ear_swing=-20*fold
        elif anim in ('jump','fall'):
            lift=14 if anim=='jump' else 10
            pitch=track(t,[(0,-19),(1,-3)]) if anim=='jump' else 12
            ear_swing=-30 if anim=='jump' else -12
            nod=-pitch*.45
        elif anim=='land':
            fold=track(t,[(0,0),(.28,1),(1,0)])
            bob=8*fold; pitch=8*fold; ear_swing=15*fold
        elif anim=='hit':
            fold=math.sin(math.pi*t); bob=4*fold; pitch=-13*fold; blink=fold>.35
            ear_swing=-18*fold
        elif anim in ('death','death_idle'):
            fold=t if anim=='death' else 1.
            bob=22*fold; pitch=16*fold; nod=17*fold; ear_swing=-85*fold; blink=fold>.5
        root=(124. if view=='side' else 132.,178.+bob-(3. if self.antlered else 0.))
        B=lambda pt:add(root,rot(pt,pitch))
        if view=='side':
            # x coordinates are relative to the body centre. The two feet
            # on each girdle strike within a small fraction of one another.
            limbs=[('far_hind',(-23,3),-29,-5,False,False),
                   ('far_fore',(32,1),35,-5,True,False),
                   ('near_hind',(-29,1),-35,0,False,True),
                   ('near_fore',(34,-1),38,0,True,True)]
            head=B((43,-28)); tail=B((-45,2))
            if anim in ('death','death_idle'):
                head=add(head,(-5*fold,16*fold))
        elif view=='quarter':
            limbs=[('far_hind',(-28,2),-41,-10,False,False),
                   ('far_fore',(30,2),36,-7,True,False),
                   ('near_hind',(-22,3),-27,-1,False,True),
                   ('near_fore',(10,7),16,0,True,True)]
            head=B((24,-29)); tail=B((-39,-2))
        else:
            limbs=[('far_hind',(-23,2),-33,-6,False,False),
                   ('near_hind',(23,2),33,-6,False,True),
                   ('far_fore',(-13,6),-15,0,True,False),
                   ('near_fore',(13,6),15,0,True,True)]
            head=B((0,-29)); tail=root
        def draw_leg(spec):
            name,top,x,depth,fore,near=spec
            dy=0.; pa=0.
            if gait:
                if not fore:
                    x += 13.
                x,dy,pa=sample_step(gait_phase(t,fore,near),x,(15 if fore else 25)*speed,
                                    (20 if fore else 28)*speed,stance=STANCE,pitch_per_lift=.8)
            elif anim in ('jump','fall'):
                x+=(17 if fore else -12) if anim=='jump' else (4 if fore else 13)
                dy=lift+(4 if fore else 7);pa=20 if fore else -14
            elif fold:
                x+=fold*(-6 if fore else 11); pa=-8*fold
            self.leg(c,name,B(top),(root[0]+x,GROUND-7+depth-dy),fore,near,view,pa)
        self.tail(c,tail,pitch,view)
        for spec in limbs[:2]: draw_leg(spec)
        self.torso(c,root,pitch,view)
        for spec in limbs[2:]: draw_leg(spec)
        self.head(c,head,pitch+nod,view,ear_swing,blink)
        return c

    def pose(self, anim, i, n, view='side'):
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
