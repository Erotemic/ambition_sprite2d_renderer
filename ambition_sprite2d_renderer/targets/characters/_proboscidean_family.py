"""Articulated elephant and mammoth anatomy, with separate species silhouettes.

The body and head use authored side, quarter and front projections. The leg
solver uses floor contacts. The trunk is a fixed-length chain with a soft,
continuous contour. World translation belongs to the actor, not the sprite.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_scene import CARTOON, PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, lerp_point
from ...authoring.skeleton import two_bone_ik_points
from ...authoring.surface_gait import Gait
from ...authoring.sheet_build import build_sheet
from ...core.curves import catmull_rom_path
from . import _art_cast_kit as K
from . import _history_cast_kit as H

FRAME_SIZE = (352, 304)
GROUND = 288.
ROOT_X = 143.
ROOT_Y = 158.
ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 85)]
TWEENS = [row for row, _, _ in K.ENEMY_ROWS]
TUSK_SWEEP_FRAMES = 31
TUSK_SWEEP_FRAME_MS = 80
TUSK_CONTACT_FRAMES = range(11, 14)
WALK = Gait(34., .76, 9., swing='cosine')
CHARGE = Gait(46., .65, 13., swing='cosine')
LEG_LENGTHS = (55., 54.)
# Lateral-sequence walk: rear foot, ipsilateral front foot, other rear, other front.
PHASES = {'near_hind': 0., 'near_fore': .75, 'far_hind': .5, 'far_fore': .25}


@dataclass(frozen=True)
class Species:
    name: str
    title: str
    woolly: bool
    ink: str
    base: str
    light: str
    highlight: str
    shade: str
    deep: str
    far: str
    skin: str
    skin_light: str
    ear_inner: str


MAMMOTH = Species('woolly_mammoth', 'Woolly Mammoth', True,
                  '#352720', '#98603b', '#b47c4e', '#d09c64', '#75452f',
                  '#51352a', '#63422f', '#665043', '#a68b71', '#826049')
ELEPHANT = Species('elephant', 'Elephant', False,
                  '#35383b', '#81888c', '#a0a8aa', '#bbc2bd', '#656f76',
                  '#505b62', '#5e6a70', '#858d91', '#b0b7b3', '#a89b99')
IVORY = '#f4e4c1'
IVORY_SHADE = '#c5aa85'
IVORY_DARK = '#a28b70'


def shape(c, points, fill, edge=None, width=1.8):
    c.poly(catmull_rom_path(points, steps=6), fill, edge, width)


def line(c, points, color, width=1.2):
    c.line(catmull_rom_path(points, closed=False, steps=6), color, width)


def ribbon(points, start, end, power=1.):
    """Sample both sides of a soft tapered centerline."""
    path = catmull_rom_path(points, closed=False, steps=6)
    left, right = [], []
    for j, (x,y) in enumerate(path):
        a,b=path[max(j-1,0)],path[min(j+1,len(path)-1)]
        dx,dy=sub(b,a); l=math.hypot(dx,dy) or 1.
        u=j/(len(path)-1); r=end+(start-end)*(1-u)**power
        left.append((x-dy*r/l,y+dx*r/l));right.append((x+dy*r/l,y-dx*r/l))
    return left,right


def tuft(c,x,y,w,h,slant,col,accent=None):
    """A curved lock of coarse hair, with a tapered free end."""
    shape(c,[(x-w*.52,y),(x+w*.18,y-3),(x+w*.47+slant*.3,y+h*.43),
             (x+slant,y+h),(x-w*.35+slant*.6,y+h*.53)],col)
    if accent:
        line(c,[(x-w*.19,y+1),(x-w*.12+slant*.35,y+h*.4),
                (x+slant*.83,y+h*.83)],accent,1.)


@dataclass
class Pose:
    root: tuple[float,float] = (ROOT_X, ROOT_Y)
    pitch: float = 0.
    head_pitch: float = 0.
    phase: float = 0.
    gait: str = ''
    curl: float = 0.
    raise_trunk: float = 0.
    swing: float = 0.
    ear: float = 0.
    stamp: float = 0.
    sink: float = 0.
    blink: str = 'open'
    opacity: float = 1.
    alarm: bool = False
    puff: float = 0.
    dust: float = 0.


def pose(anim, i, n):
    t=frame_phase(i,n,anim in K.LOOPS)
    a=math.tau*t
    p=Pose()
    if anim=='idle':
        p.root=(ROOT_X,ROOT_Y+.8*math.sin(a));p.head_pitch=2.2*math.sin(a)
        p.swing=math.sin(a+.25);p.ear=.55*math.sin(a+.8);p.puff=max(0.,math.sin(a))
        p.blink='shut' if i==4 else 'open'
    elif anim=='walk':
        p.gait='walk';p.phase=t
        p.root=(ROOT_X,ROOT_Y-1.2*(1-math.cos(4*a)))
        p.pitch=1.7*math.sin(2*a);p.head_pitch=3.3*math.sin(a+.2)
        p.swing=.85*math.sin(a+.5);p.ear=.25*math.sin(a)
    elif anim=='notice':
        k=math.sin(math.pi*t)
        p.raise_trunk=min(1.,1.25*k);p.root=(ROOT_X-5*k,ROOT_Y);p.head_pitch=-8*k;p.pitch=-2*k;p.ear=.9*k
        p.blink='wide';p.alarm=True
    elif anim=='windup':
        p.root=(ROOT_X-4,ROOT_Y+3);p.pitch=4.;p.head_pitch=17.;p.curl=.85
        p.stamp=max(0.,math.sin(a));p.ear=.7;p.blink='narrow';p.dust=p.stamp
    elif anim=='attack_side':
        k=math.sin(math.pi*t)
        sweep=max(0.,math.sin(math.pi*(t-.35)/.65)) if t>.35 else 0.
        p.root=(ROOT_X+11*k,ROOT_Y-2*k);p.pitch=4-7*sweep
        p.head_pitch=18-29*sweep;p.gait='charge';p.phase=t*1.25
        p.curl=.85*(1-sweep);p.raise_trunk=.08*sweep;p.ear=.75
        p.blink='narrow';p.dust=k
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));p.root=(ROOT_X-7*k,ROOT_Y+2*k)
        p.pitch=-3*k;p.head_pitch=-12*k;p.swing=-k;p.ear=-k;p.blink='shut'
    elif anim=='death':
        p.sink=min(1.,t/.8);k=p.sink
        p.root=(ROOT_X-3*k,ROOT_Y+50*k);p.pitch=12*k;p.head_pitch=18*k
        p.curl=.86*k;p.blink='shut';p.dust=max(0.,math.sin(math.pi*k))
        p.opacity=max(0.,1-max(0.,t-.75)/.25)
    return p


class ProboscideanArt:
    FRAME_SIZE, GROUND, ROWS, TWEENS = FRAME_SIZE, GROUND, ROWS, TWEENS

    def __init__(self,species):
        self.p=species;self.TARGET_NAME=species.name
        if species.woolly:
            self.ROWS = [(row, TUSK_SWEEP_FRAMES, TUSK_SWEEP_FRAME_MS) if row == 'attack_side' else (row, n, ms)
                         for row, n, ms in ROWS if row != 'windup']
            self.TWEENS = [row for row in TWEENS if row not in ('windup', 'attack_side')]
        description=('A woolly mammoth with a high shoulder hump, a sloping back, '
                     'small ears, shaggy hair and long curling tusks.' if species.woolly else
                     'An African-type elephant with broad fan-shaped ears, folded gray skin, '
                     'a long flexible trunk and forward-curving tusks.')
        traits=['tusks','charge','mammoth' if species.woolly else 'elephant']
        self.ACTOR_METADATA=H.enemy_metadata(species.name,species.title,'Quadruped','Large','Heavy',
            'Walk',traits+(['ice_age'] if species.woolly else ['animal']),
            description+' It trumpets, stamps and charges.', 'ice_age' if species.woolly else 'africa')
        self.ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}

    def pose(self, anim, i, n):
        if not self.p.woolly or anim != 'attack_side':
            return pose(anim, i, n)

        contact = TUSK_CONTACT_FRAMES.start
        if i < contact - 3:
            weight = math.sin(math.pi / 2 * min(1., (i + 1) / 6))
            stamp = math.sin(math.pi * min(1., i / 8))
            return Pose(root=(ROOT_X-5*weight, ROOT_Y+3*weight), pitch=4*weight,
                        head_pitch=16*weight, curl=.82*weight, stamp=stamp,
                        ear=.55*weight, blink='narrow', dust=.5*stamp)
        if i < TUSK_CONTACT_FRAMES.stop:
            step = i - contact + 3
            return Pose(root=(ROOT_X+(0, 3, 7, 10, 11, 10)[step], ROOT_Y+(3, 4, 7, 9, 8, 5)[step]),
                        pitch=(6, 9, 12, 14, 12, 9)[step], head_pitch=(20, 28, 35, 43, 40, 30)[step],
                        gait='charge', phase=.14*step, curl=.95, ear=.72,
                        blink='narrow', dust=.85)
        weight = 1 - (i-TUSK_CONTACT_FRAMES.stop)/(n-TUSK_CONTACT_FRAMES.stop-1)
        rise = math.sin(math.pi*weight)
        return Pose(root=(ROOT_X+7*weight, ROOT_Y+5*weight), pitch=7*weight-6*rise,
                    head_pitch=25*weight-14*rise, curl=.82*weight, ear=.72*weight,
                    blink='narrow', dust=.4*weight)

    def torso(self,c,at,pitch,view):
        p=self.p; w=p.woolly
        with c.part('torso',at=at,degrees=pitch,key=('torso',view)):
            if view=='side':
                if w:
                    outline=[(-91,1),(-89,-24),(-74,-45),(-47,-60),(-17,-74),
                             (15,-88),(36,-84),(54,-68),(72,-39),(78,-5),(68,27),
                             (56,47),(44,54),(29,58),(15,53),(2,62),(-12,56),(-23,63),
                             (-39,55),(-51,59),(-65,48),(-80,42),(-91,22)]
                    shadow=[(-85,12),(-59,28),(-28,37),(3,34),(39,25),(68,9),
                            (65,32),(52,47),(27,55),(3,57),(-27,58),(-57,49),(-77,35)]
                    light=[(-80,-22),(-64,-39),(-43,-51),(-11,-64),(14,-79),(35,-75),
                           (48,-59),(22,-57),(-5,-49),(-37,-39),(-64,-25)]
                else:
                    outline=[(-89,-9),(-85,-38),(-62,-57),(-34,-64),(-5,-59),
                             (20,-56),(42,-64),(61,-57),(76,-38),(81,-9),(72,23),
                             (58,39),(32,48),(4,49),(-28,46),(-57,39),(-78,25)]
                    shadow=[(-83,7),(-60,23),(-34,30),(2,31),(40,24),(75,4),
                            (66,26),(52,40),(27,45),(-2,46),(-33,43),(-59,35),(-77,22)]
                    light=[(-78,-30),(-57,-49),(-32,-54),(-7,-51),(18,-47),(40,-55),
                           (58,-48),(53,-34),(27,-34),(-8,-39),(-40,-39),(-62,-25)]
                folds=[(-66,-10),(-47,-24),(-20,-28),(6,-25),(32,-21),(57,-18)]
                locks=[(-71,-23,25,45,-9),(-48,-41,27,61,-9),(-23,-53,29,67,-7),
                       (2,-66,30,75,-9),(27,-69,29,76,-5),(49,-52,27,68,4),
                       (-68,7,27,41,-8),(-43,9,28,50,-6),(-17,7,29,52,-7),
                       (10,4,29,51,-4),(34,0,27,49,-3),(57,-8,23,40,3)]
            elif view=='quarter':
                if w:
                    outline=[(-76,-1),(-70,-34),(-47,-54),(-20,-71),(8,-85),(32,-80),
                             (55,-60),(71,-33),(77,-2),(65,34),(50,52),(36,57),(20,53),
                             (8,63),(-7,55),(-21,62),(-35,53),(-48,54),(-64,39),(-75,20)]
                else:
                    outline=[(-77,-9),(-72,-36),(-52,-55),(-29,-63),(-5,-59),(19,-64),
                             (44,-59),(65,-43),(76,-13),(70,17),(56,38),(28,49),
                             (0,48),(-29,44),(-54,34),(-71,16)]
                shadow=[(-70,7),(-45,24),(-17,34),(13,36),(43,25),(69,5),(58,33),
                        (36,48),(6,54 if w else 46),(-23,49 if w else 43),(-49,34)]
                light=[(-64,-31),(-43,-51),(-18,-66 if w else -52),(9,-74 if w else -53),
                       (35,-68 if w else -52),(54,-46),(35,-39),(9,-45),(-20,-42),(-46,-26)]
                folds=[(-56,-11),(-36,-23),(-10,-29),(17,-25),(40,-21),(60,-14)]
                locks=[(x,-55+abs(x)*.38,25,60,-3) for x in (-52,-28,-4,20,44)]
                locks += [(x,4+abs(x)*.12,25,46,-4) for x in (-54,-30,-6,18,42)]
            else:
                wide=70 if w else 65
                outline=[(-wide,6),(-wide*.9,-34),(-42,-65),(0,-84 if w else -68),
                         (42,-65),(wide*.9,-34),(wide,6),(wide*.8,38),(44,49),(25,56 if w else 46),
                         (0,60 if w else 49),(-25,56 if w else 46),(-44,49),(-wide*.8,38)]
                shadow=[(-wide*.9,10),(-35,27),(0,32),(35,27),(wide*.9,10),
                        (51,40),(22,51),(0,56 if w else 45),(-22,51),(-51,40)]
                light=[(-53,-27),(-30,-50),(0,-60),(30,-50),(53,-27),(22,-36),(0,-36),(-22,-36)]
                folds=[(-50,-6),(-30,-15),(0,-20),(30,-15),(50,-6)]
                locks=[(x,-45+abs(x)*.32,25,55,-x*.10) for x in (-49,-25,0,25,49)]
                locks += [(x,7,25,45,-x*.08) for x in (-48,-24,0,24,48)]
            shape(c,outline,p.base,p.ink,2.5)
            shape(c,shadow,p.shade)
            shape(c,light,p.light)
            if w:
                # Broad irregular overlapping masses, then selected strand accents.
                for j,(x,y,ww,h,s) in enumerate(locks):
                    tuft(c,x,y,ww,h,s,(p.light,p.base,p.base,p.base)[j%4],
                         p.highlight if j%3==0 else None)
                    tuft(c,x+ww*.25,y+5,ww*.53,h*.76,s*.72,p.base if j%2 else p.light,p.shade)
                for j,(x,y,ww,h,s) in enumerate(locks[-5:]):
                    tuft(c,x-ww*.25,y+12,ww*.45,h*.70,s-3,p.base if j%2 else p.light,p.shade)
            else:
                # Restrained skin creases follow the shoulder and belly contours.
                for j,(x,y) in enumerate(folds):
                    if j in (1,2,4):
                        line(c,[(x-9,y-13),(x-12,y+1),(x-8,y+17)],p.shade,1.4)
                        line(c,[(x-7,y-12),(x-9,y+1)],p.light,1.15)
                line(c,[(-52,23),(-25,31),(5,32),(31,26)],p.deep,1.1)
                if view!='front':
                    line(c,[(-63,-22),(-68,-6),(-62,10)],p.deep,1.25)
                    line(c,[(48,-30),(43,-15),(44,6),(51,21)],p.shade,1.55)

    def tail(self,c,at,pitch,swing,view):
        p=self.p
        if view=='front': return
        length=36 if p.woolly else 66
        at=add(at,rot((-82 if view=='side' else -65,-13),pitch))
        with c.part('tail',at=at,degrees=pitch+10*swing,parent='torso',key=('tail',view)):
            pts=[(0,0),(-9,10),(-15,length*.55),(-12,length*.93)]
            l,r=ribbon(pts,4.6 if p.woolly else 3.4,1.7)
            c.poly(l+r[::-1],p.deep,p.ink,1.3)
            tuft(c,-12,length*.82,10 if p.woolly else 7,15 if p.woolly else 12,-2,p.deep,p.light)

    def leg_specs(self,view):
        # name, body attachment, nominal foot column, depth row, fore, near
        if view=='side':
            return [('far_hind',(-70,4),-74,-7,False,False),('far_fore',(36,4),37,-7,True,False),
                    ('near_hind',(-57,10),-56,0,False,True),('near_fore',(56,10),58,0,True,True)]
        if view=='quarter':
            return [('far_hind',(-56,-1),-57,-13,False,False),('far_fore',(53,2),58,-9,True,False),
                    ('near_hind',(-45,9),-45,-1,False,True),('near_fore',(23,10),24,0,True,True)]
        return [('far_hind',(-35,10),-38,-12,False,False),('far_fore',(35,10),38,-12,True,False),
                ('near_hind',(-28,13),-32,0,True,True),('near_fore',(28,13),32,0,True,True)]

    def leg_target(self,p,spec,view):
        name,offset,nominal,depth,fore,near=spec
        hip=add(p.root,rot(offset,p.pitch))
        x=(ROOT_X if view=='side' else p.root[0])+nominal
        lift=0.
        if p.gait:
            gait=WALK if p.gait=='walk' else CHARGE
            dx,lift=gait.foot_offset(p.phase,PHASES[name]);x+=dx
        if name=='near_fore' and p.stamp:
            x+=6*p.stamp;lift+=17*p.stamp
        if p.sink:
            x+=(18 if fore else -14)*p.sink
        return hip,(x,GROUND-12+depth-lift)

    def supported_pose(self,p,view):
        # Lower the body just enough to keep every target within reach.
        # Preserve the absolute floor contacts rather than stretching the legs.
        if view=='side':
            drop=0.
            for spec in self.leg_specs(view):
                hip,goal=self.leg_target(p,spec,view)
                dx=goal[0]-hip[0]
                reach=math.sqrt(max(0.,(sum(LEG_LENGTHS)-.15)**2-dx*dx))
                drop=max(drop,goal[1]-hip[1]-reach)
            p.root=add(p.root,(0.,drop))
        return p

    def leg_geometry(self,p,spec,view):
        _,_,_,_,fore,_=spec
        hip,goal=self.leg_target(p,spec,view)
        if view=='front':
            # Front view projects the sagittal flexion into depth, not sideways.
            knee=lerp_point(hip,goal,.52);ankle=goal
        else:
            knee,ankle=two_bone_ik_points(hip,goal,*LEG_LENGTHS,pole=(-1.,0.) if fore else (1.,0.))
            if view=='quarter':
                mid=lerp_point(hip,ankle,.52);knee=(mid[0]+(knee[0]-mid[0])*.64,knee[1])
        return hip,knee,ankle,goal

    def leg_segment(self,c,name,a,b,r0,r1,col,li,sh,parent,view,upper):
        p=self.p
        dx,dy=sub(b,a); length=math.hypot(dx,dy)
        L=LEG_LENGTHS[0 if upper else 1]
        angle=math.degrees(math.atan2(-dx,dy))
        with c.part(name,at=a,degrees=angle,scale_y=length/L,parent=parent,
                    key=('limb',r0,r1,col,view,upper)):
            left=catmull_rom_path([(-r0*.97,-9),(-r0,-1),(-r0*.97,L*.28),
                                   (-r1*1.06,L*.66),(-r1*.98,L+6)],closed=False,steps=6)
            right=catmull_rom_path([(r0*.97,-9),(r0,-1),(r0*.95,L*.28),
                                    (r1*1.04,L*.66),(r1*.98,L+6)],closed=False,steps=6)
            c.poly(left+right[::-1],col,None)
            c.poly(right+[lerp_point(a,b,.68) for a,b in zip(left,right)][::-1],sh,None)
            c.line(left[5:-5],p.ink,1.45);c.line(right[5:-5],p.ink,1.45)
            # Use a soft broad light patch, not an artificial straight stripe.
            c.line([lerp_point(a,b,.24) for a,b in zip(left,right)][7:-7],li,1.45)
            if p.woolly and upper:
                for j in range(3):
                    tuft(c,-r0*.55+j*r0*.55,5,12,L*.62,-2,col,li)
                for j in range(3):
                    tuft(c,-r1*.6+j*r1*.6,L*.62,9,18,-1,sh if j%2==0 else col,li)
            elif not p.woolly:
                for y in ((L*.68,) if upper else (L*.38,L*.82)):
                    rr=r0+(r1-r0)*y/L
                    line(c,[(-rr*.65,y-1),(-rr*.25,y+1),(rr*.35,y)],sh,.9)

    def foot(self,c,name,at,near,view,fore,parent):
        p=self.p
        col=p.skin if near or view=='front' else p.far
        shade=p.deep if p.woolly else p.shade
        # Flat weight-bearing sole, wide column and distinct toenails.
        with c.part(name,at=at,parent=parent,key=('foot',near,view,fore)):
            r=15.5 if fore else 14.4
            if view=='front':
                pts=[(-r*.65,-7),(r*.65,-7),(r,1),(r*.95,9),(r*.65,11),(-r*.65,11),(-r*.95,9),(-r,1)]
                nailxs=[-9,-3,3,9] if fore else [-7,0,7]
            else:
                pts=[(-r*.75,-7),(r*.64,-7),(r*.88,-1),(r+3,5),(r+2,10),
                     (r*.52,11),(-r*.76,11),(-r,7),(-r*.92,0)]
                nailxs=[2,8,14] if fore else [3,9,14]
            shape(c,pts,col,p.ink,1.55)
            shape(c,[(-r*.72,4),(0,5),(r*.92,4),(r*.96,10),(-r*.65,10)],shade)
            for x in nailxs:
                shape(c,[(x-2.1,6),(x+1.9,5.8),(x+2.2,9.8),(x-2.2,9.8)],
                      '#c1b1a0' if near else '#9b9386',p.ink,.65)
            line(c,[(-r*.62,-2),(0,0),(r*.52,-1)],p.skin_light,1.05)

    def draw_leg(self,c,p,spec,view):
        name,_,_,_,fore,near=spec
        hip,knee,ankle,_=self.leg_geometry(p,spec,view)
        s=self.p;lit=near or view=='front'
        col,li,sh=(s.base,s.light,s.shade) if lit else (s.far,s.base,s.deep)
        r0=(19 if fore else 21)*(1 if lit else .9);r1=15*(1 if lit else .9)
        # The distal column is wider than a horse's and ends in a padded foot.
        self.leg_segment(c,name+'_lower',knee,ankle,r1,14.0,col,li,sh,name+'_upper',view,False)
        self.leg_segment(c,name+'_upper',hip,knee,r0,r1,col,li,sh,'torso',view,True)
        self.foot(c,name+'_foot',ankle,lit,view,fore,name+'_lower')

    def head_anchor(self,p,view):
        w=self.p.woolly
        offset=(62,-48 if w else -45) if view=='side' else (42,-48 if w else -45) if view=='quarter' else (0,-52 if w else -47)
        return add(p.root,rot(offset,p.pitch))

    def ear(self,c,at,pitch,view,near,flap):
        p=self.p;w=p.woolly
        if view=='side' and not near: return
        if view=='side': off=(-24,-2);direction=-1
        elif view=='quarter': off=(-29,-4) if near else (27,-5);direction=-1 if near else 1
        else: off=(-31,-3) if near else (31,-3);direction=-1 if near else 1
        pos=add(at,rot(off,pitch))
        sc=1. if near or view=='front' else .70
        d=direction
        with c.part(('near' if near else 'far')+'_ear',at=pos,degrees=pitch+d*flap*8,parent='head',key=('ear',near,view)):
            def q(points):return [(x*d*sc,y*sc) for x,y in points]
            if w:
                rim=[(-3,-13),(13,-16),(25,-8),(26,7),(18,17),(5,16),(-3,7)]
                inner=[(2,-8),(13,-10),(20,-5),(19,6),(12,11),(5,8)]
            else:
                # African-type pinna: broad superior wing, tapered lower lobe.
                rim=[(-5,-22),(11,-39),(32,-46),(55,-40),(70,-22),(74,0),
                     (60,23),(42,45),(24,63),(12,49),(5,29),(-4,12)]
                inner=[(0,-16),(14,-29),(32,-35),(52,-29),(62,-13),(61,8),
                       (45,28),(26,48),(15,37),(11,14)]
            shape(c,q(rim),p.base if near or view=='front' else p.far,p.ink,2.0)
            shape(c,q(inner),p.ear_inner)
            if w:
                line(c,q([(4,-8),(10,0),(8,8)]),p.deep,1.25)
                tuft(c,d*9,5,10,13,d*2,p.base,p.light)
            else:
                shape(c,q([(2,-17),(15,-28),(29,-29),(19,-8),(15,13),(25,44),(12,29)]),p.shade)
                for path in [[(8,-17),(25,-15),(53,-24)],[(11,-4),(32,3),(61,0)],[(13,9),(30,18),(44,24)],[(15,20),(24,34),(27,42)]]:
                    line(c,q(path),p.shade,1.2)
                line(c,q([(19,-34),(36,-39),(54,-31),(65,-17)]),p.light,1.6)

    def skull(self,c,at,pitch,view,eyes):
        p=self.p;w=p.woolly
        with c.part('head',at=at,degrees=pitch,parent='torso',key=('head',view)):
            if view=='side':
                if w:
                    outline=[(-40,7),(-39,-18),(-28,-40),(-7,-52),(14,-49),(30,-36),
                             (39,-17),(41,4),(36,26),(21,41),(1,44),(-19,36),(-35,24)]
                else:
                    outline=[(-37,0),(-35,-25),(-18,-41),(6,-43),(25,-34),(39,-18),
                             (43,2),(36,25),(20,39),(-1,41),(-24,26)]
                light=[(-31,-21),(-18,-37),(-4,-43 if w else -36),(14,-41 if w else -34),
                       (27,-29),(15,-24),(-4,-27),(-24,-18)]
                shade=[(-30,9),(-13,19),(9,18),(31,5),(35,23),(17,38),(-2,40),(-22,30)]
                ep=[(19,-13,1.)];ridge=[(7,-21),(17,-24),(28,-20)]
            elif view=='quarter':
                outline=[(-40,1),(-38,-21),(-24,-42 if w else -34),(-5,-52 if w else -44),
                         (18,-48 if w else -40),(37,-32),(48,-12),(47,12),(34,32),(15,43),
                         (-6,45),(-26,34),(-38,18)]
                light=[(-31,-22),(-18,-36),(-2,-43 if w else -37),(17,-40 if w else -33),
                       (35,-27),(18,-20),(-5,-23),(-24,-16)]
                shade=[(-30,8),(-11,21),(12,22),(39,10),(36,28),(17,39),(-4,40),(-24,28)]
                ep=[(-9,-13,1.),(36,-16,.68)];ridge=[(-20,-21),(-9,-24),(2,-21)]
            else:
                outline=[(-39,1),(-37,-21),(-23,-44 if w else -35),(0,-53 if w else -44),
                         (23,-44 if w else -35),(37,-21),(39,1),(32,26),(17,42),(0,45),(-17,42),(-32,26)]
                light=[(-29,-25),(-17,-37),(0,-43 if w else -35),(17,-37),(29,-25),(10,-23),(0,-28),(-10,-23)]
                shade=[(-29,9),(-16,21),(0,25),(16,21),(29,9),(24,32),(0,40),(-24,32)]
                ep=[(-23,-13,1.),(23,-13,1.)];ridge=[]
            shape(c,outline,p.base,p.ink,2.25)
            shape(c,shade,p.shade);shape(c,light,p.light)
            if w:
                # Long forelock and cheek hair, rather than a flat beard block.
                for j,(x,y,ww,h,s) in enumerate([(-23,-27,17,38,-5),(-9,-34,20,39,-4),
                        (6,-37,20,37,-4),(-21,16,17,32,-5),(-7,22,18,29,-5),(7,26,17,25,-2)]):
                    tuft(c,x,y,ww,h,s,(p.light,p.base,p.shade)[j%3],p.highlight if j%2==0 else p.light)
            else:
                for pts in [[(-22,-17),(-13,-21),(-5,-20)],[(-23,3),(-15,7),(-10,12)],
                            [(4,12),(11,16),(19,14)]]:
                    line(c,pts,p.shade,1.15)
            if ridge:line(c,ridge,p.deep,2.)
        with c.part('eyes',at=at,degrees=pitch,parent='head',key=('eyes',view,eyes)):
            for x,y,sc in ep:
                # Small recessed eyes and a heavy brow, not a circular decal.
                if eyes=='shut':
                    line(c,[(x-5*sc,y),(x,y+1.6*sc),(x+4.5*sc,y)],p.ink,1.8)
                else:
                    ry=(3.6 if eyes=='open' else 4.6 if eyes=='wide' else 2.2)*sc
                    c.oval((x,y),5.7*sc,ry+1.8*sc,p.shade,None)
                    c.oval((x+.4*sc,y),4.5*sc,ry,'#d6ae77',p.ink,1.1)
                    c.oval((x+(1.2 if view!='front' else 0)*sc,y+.2*sc),2.45*sc,ry*.88,'#362b26',None)
                    c.disk((x-.6*sc,y-1.15*sc),.95*sc,'#f4e4cc',None)
                    line(c,[(x-6*sc,y-ry-1),(x,y-ry-2),(x+5*sc,y-ry)],p.deep,1.4)
                    line(c,[(x-5*sc,y+ry+2),(x,y+ry+3),(x+4*sc,y+ry+1)],p.shade,1.1)

    def tusk_ribbon(self, view, near):
        p=self.p;w=p.woolly
        if view=='side':
            pts=([(23,21),(33,40),(55,57),(78,53),(93,36),(92,16),(82,4)] if w else
                 [(25,20),(38,37),(60,46),(79,38),(89,23)])
            if not near:
                pts=[(x+5,y-9) for x,y in pts]
        elif view=='quarter':
            if near:
                pts=([(1,22),(9,47),(29,63),(51,58),(67,40),(67,20),(58,8)] if w else
                     [(3,24),(13,42),(34,49),(53,37),(61,25)])
            else:
                pts=([(33,18),(48,34),(65,41),(81,32),(85,13),(75,4)] if w else
                     [(34,17),(49,31),(65,34),(77,24)])
        else:
            d=-1 if near else 1
            pts=[(d*x,y) for x,y in ([(19,25),(28,49),(49,65),(65,61),(68,43),(57,22),(43,15)] if w else
                     [(19,25),(28,48),(39,58),(50,50),(55,33)])]
        start=(8.4 if w else 7.3)*(1. if near or view=='front' else .81)
        return ribbon(pts, start, .65, .85)

    def tusk(self,c,at,pitch,view,near):
        p=self.p
        with c.part(('near' if near else 'far')+'_tusk',at=at,degrees=pitch,parent='head',key=('tusk',view,near)):
            l,r=self.tusk_ribbon(view,near)
            c.poly(l+r[::-1],IVORY if near or view=='front' else IVORY_SHADE,p.ink,1.4)
            c.poly(r+[lerp_point(a,b,.57) for a,b in zip(l,r)][::-1],IVORY_SHADE if near or view=='front' else IVORY_DARK,None)
            c.line([lerp_point(a,b,.23) for a,b in zip(l,r)][2:-2],'#fff1d2' if near else IVORY,1.3)
            for j in (5,12):
                c.line([lerp_point(l[j],r[j],.12),lerp_point(l[j],r[j],.81)],IVORY_DARK,.85)

    def tusk_hitbox(self):
        frames = [{'poly': []} for _ in range(TUSK_SWEEP_FRAMES)]
        left, right = self.tusk_ribbon('side', True)
        for index in TUSK_CONTACT_FRAMES:
            p = self.supported_pose(self.pose('attack_side', index, TUSK_SWEEP_FRAMES), 'side')
            head = self.head_anchor(p, 'side')
            pitch = p.pitch + p.head_pitch
            # Cover the front bend that leads the sweep.
            frames[index]['poly'] = [add(head, rot(point, pitch)) for point in
                                     (right[18], right[24], left[25], left[23], left[19])]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def trunk_geometry(self,p,view):
        # Fixed-length centerline; changing the angles cannot stretch the trunk.
        hang=(-24,-11,-2,3,5,-8,-26,-62)
        raised=(-63,-120,-154,-176,-185,-169,-132,-95)
        curl=(-8,15,38,60,93,128,162,200)
        if view=='front': hang=(0,0,0,2,6,9,12,13)
        elif view=='quarter': hang=(-15,-7,-1,3,5,-3,-16,-37)
        angles=[]
        for j,(a,b,d) in enumerate(zip(hang,raised,curl)):
            x=a+(b-a)*p.raise_trunk+(d-a)*p.curl
            x+=p.swing*(4+j*2)*math.sin(j*.42+.4)
            angles.append(x)
        points=[(0.,-4.)];length=14.3 if self.p.woolly else 16.3
        for angle in angles:
            points.append(add(points[-1],rot((0,length),angle)))
        return points, length

    def trunk(self,c,p,at,pitch,view):
        s=self.p
        base=(28,20) if view=='side' else (21,23) if view=='quarter' else (0,25)
        base_at=add(at,rot(base,pitch))
        points,_=self.trunk_geometry(p,view)
        # A single local deformable sample keeps a seamless contour. The
        # rest of the animal remains reusable and articulated at runtime.
        key=('trunk',view,tuple((round(x,4),round(y,4)) for x,y in points))
        with c.part('trunk',at=base_at,degrees=pitch,parent='head',key=key):
            left,right=ribbon(points,15.2 if s.woolly else 16.1,5.4,.83)
            c.poly(left+right[::-1],s.base if not s.woolly else s.skin,None)
            c.poly(right+[lerp_point(a,b,.66) for a,b in zip(left,right)][::-1],s.shade if not s.woolly else s.deep,None)
            c.line(left[2:],s.ink,1.7);c.line(right[2:],s.ink,1.7)
            c.line([lerp_point(a,b,.27) for a,b in zip(left,right)][4:-4],s.light if not s.woolly else s.skin_light,1.05)
            for j in range(6,len(left)-3,6):
                a,b=left[j],right[j];m=lerp_point(a,b,.55)
                line(c,[lerp_point(a,b,.15),(m[0],m[1]+1.35),lerp_point(a,b,.9)],s.shade if not s.woolly else s.deep,.9)
            tip=points[-1];a=points[-2];dx,dy=sub(tip,a)
            angle=math.degrees(math.atan2(-dx,dy));tip_rot=lambda v:add(tip,rot(v,angle))
            c.oval(tip,5.5,3.8,s.skin_light if s.woolly else s.skin,s.ink,1.25,angle=angle)
            for x in (-2.0,2.0):c.oval(tip_rot((x,.35)),1.3,1.7,s.deep,None,angle=angle)
            if s.woolly:
                # Short hair at the root flows into the bare distal trunk.
                for j in range(3):tuft(c,-9+j*8,-3,10,19,-2,s.base,s.light if j==1 else None)
        return add(base_at,rot(points[-1],pitch))

    def scene(self,anim,i,n,view='side'):
        p=self.pose(anim,i,n)
        if view!='side':p=Pose(root=(self.turn_center,ROOT_Y))
        p=self.supported_pose(p,view)
        c=PartScene(self,subpixel=True)
        c.contour=CARTOON
        specs=self.leg_specs(view)
        self.tail(c,p.root,p.pitch,p.swing,view)
        for spec in specs[:2]:self.draw_leg(c,p,spec,view)
        # The near legs start inside the shoulder and hip. Paint them under
        # the body to avoid a hard seam at the tops of the columns.
        for spec in specs[2:]:self.draw_leg(c,p,spec,view)
        self.torso(c,p.root,p.pitch,view)
        head=self.head_anchor(p,view);hp=p.pitch+p.head_pitch
        self.ear(c,head,hp,view,False,p.ear)
        if view=='front':
            self.ear(c,head,hp,view,True,p.ear)
        self.tusk(c,head,hp,view,False)
        self.skull(c,head,hp,view,p.blink)
        if view!='front':
            self.ear(c,head,hp,view,True,p.ear)
        tip=self.trunk(c,p,head,hp,view)
        self.tusk(c,head,hp,view,True)
        if p.alarm:
            with c.part('notice_mark',at=(head[0]-12, max(16.,head[1]-70)),key='notice'):
                shape(c,[(-3,-10),(3,-10),(2,2),(-2,2)],'#c94b36',self.p.ink,1.1)
                c.disk((0,7),2.6,'#c94b36',self.p.ink,1.)
        if p.raise_trunk>.3:
            with c.part('trumpet',at=tip,key='trumpet'):
                for j in range(3):
                    line(c,[(6+j*5,-5-j*4),(11+j*6,-11-j*6)],'#f0d6a4',1.4)
        if self.p.woolly and p.puff>.12:
            with c.part('breath',at=add(tip,(9+12*p.puff,-4)),key=('breath',i)):
                for j in range(3):c.oval((j*5,-j*2),5+j*1.5,3+j*.6,(223,233,237,100),None)
        if p.dust>.05:
            for j,spec in enumerate(specs[2:]):
                _,_,foot,_=self.leg_geometry(p,spec,view)
                with c.part('dust_'+str(j),at=(foot[0]-12*p.dust,GROUND-5),key=('dust',j)):
                    for k in range(3):c.oval((-k*9, -k*2),7+k*2,3+k*.5,
                            (200,214,221,105) if self.p.woolly else (173,145,112,110),None)
        return c,p

    @cached_property
    def turn_center(self):
        c,_=self.scene('idle',0,6)
        return c.visible_center_x()

    def render_frame(self,anim,i,n):
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            c,_=self.scene('idle',0,6,view)
            im=c.finish()
            if i<2:
                from PIL import Image
                out=Image.new('RGBA',FRAME_SIZE)
                rigdoc.composite_canvas(out,rigdoc.mirrored_canvas(im),(round(2*self.turn_center-FRAME_SIZE[0]),0))
                return out
            return im
        c,p=self.scene(anim,i,n)
        im=c.finish()
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
                        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
                        actor_metadata=self.ACTOR_METADATA,
                        animation_key_map={name:name for name,_,_ in self.ROWS},
                        attack_hitboxes={'attack_side': self.tusk_hitbox()} if self.p.woolly else None,
                        parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,
                                  out_dir,tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
                                 'canonical_transparent') if out.get(k)]+list(parts.values())
