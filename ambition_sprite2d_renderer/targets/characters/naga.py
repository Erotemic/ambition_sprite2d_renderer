"""Ember-scaled naga, a serpent chimera with an articulated upper body.

The tail is one smoothly deforming raster: its belly scutes and flame bands
follow the same centerline. The rest is a part-first rig (neck, skull, hinged
jaw, fins, armor, fixed-length arms and hands). No engine-specific movement
or collision is implemented here. The tail painter is intentionally local
until a second snake chimera demonstrates which anatomy is actually shared.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.common_draw import draw_curve as curve
from ...authoring.part_flipbook import publish_rig_flipbook, keep_distinct
from ...authoring.part_scene import PartScene
from ...authoring.rig import (
    add, sub, mul, unit, perp, lerp_tuple as mix, rotate_point as rot,
    frame_phase as phase, smooth_track as track, smoothstep as smooth,
)
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...core.curves import bezier
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment

TARGET_NAME = 'naga'
FRAME_SIZE = (520, 342)
CX, GROUND = 260., 311.
BODY_BOX = (213, 54, 308, 312)
ARM_LENGTHS = (39., 36.)
TURN_YAWS = (-90, -45, 0, 45, 90)
BASE_ROWS = [('idle',8,120),('walk',12,85),('run',12,65),('talk',8,110),
             ('notice',6,90),('windup',8,75),('attack_side',14,70),
             ('attack_claw',12,75),('hit',6,80),('death',10,95),
             ('death_idle',1,200),('turnaround',5,100)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','run','talk','death_idle'}
# The deforming tail must remain synchronized with the sampled rigid body;
# do not tween the whole actor across separately sampled tail shapes.
TWEENS = []
INK='#302435'; SKIN='#603e59'; SKIN_D='#432d46'; SKIN_L='#88556b'; DEEP='#382538'
RED='#b94d43'; RED_D='#863a40'; EMBER='#ed8b47'; EMBER_L='#ffbd68'
BELLY='#e9c8a2'; BELLY_D='#b48878'; BELLY_L='#fae4c6'
GOLD='#d9a252'; GOLD_D='#906139'; GOLD_L='#f8d58a'; GOLD_DEEP='#694631'
HORN='#f4dfb2'; HORN_D='#b99a70'; EYE='#ffc66a'; MOUTH='#713040'; TONGUE='#dc7276'
TRAITS=['fantasy','serpent','reptile','naga','claws']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Naga'},
    'body': {'body_plan':'Serpentine','body_kind':'Snake','mass_class':'Medium',
             'locomotion_hint':'Slither','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': ['enemy',*TRAITS],
    'authoring_description': 'Ember-scaled serpent person with a swept membrane crest, ivory horns, cream belly scutes, layered brass armor and articulate claws. Smooth tapering tail and separately rigged upper anatomy.',
    'gameplay_description': 'Slithers, rears, bites and swipes. Gameplay owns attack selection, damage, actual movement and encounter placement.',
    'animation_bindings': {k:{'animation':a,'events':[]} for k,a in (
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('interaction.talk','talk'),
        ('action.melee.primary','attack_side'),('action.melee.secondary','attack_claw'),
        ('combat.hurt','hit'),('combat.death','death'))},
}

@dataclass(frozen=True)
class Pose:
    bob:float=0.
    lean:float=4.
    head:float=-3.
    jaw:float=0.
    blink:float=0.
    hood:float=.25
    wave:float=0.
    stride:float=0.
    reach:float=0.
    claw:float=.38
    thrust:float=0.
    slump:float=0.
    time:float=0.


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); a=math.tau*t
    p=Pose(bob=1.5*math.sin(a),blink=max(0.,math.cos(a-4.8))**36,time=t,wave=t)
    if row=='turnaround':return Pose()
    if row in ('walk','run'):
        speed=1. if row=='walk' else 1.6
        return replace(p,bob=2.4*math.sin(a),lean=8+speed*3,head=-6,stride=speed,reach=.10*math.sin(a),hood=.19)
    if row=='talk':return replace(p,jaw=(0,8,15,3,11,17,4,0)[i%8],claw=.25,reach=.16+.10*math.sin(a))
    if row=='notice':
        k=smooth(t); return replace(p,bob=-9*k,lean=-8*k,head=-7*k,hood=.8*k+.2,claw=.15)
    if row=='windup':
        k=smooth(t);return replace(p,bob=-8*k,lean=-17*k,head=-9*k,jaw=24*k,hood=.3+.65*k,reach=-.65*k,claw=.15,thrust=-.45*k)
    if row=='attack_side':
        j=lambda keys:track(t,keys)
        return replace(p,bob=j([(0,-8),(.22,-12),(.44,7),(.64,8),(1,0)]),
                       lean=j([(0,-17),(.2,-22),(.44,34),(.60,29),(1,4)]),
                       head=j([(0,-9),(.24,-12),(.44,-4),(.56,8),(1,-3)]),
                       jaw=j([(0,24),(.23,37),(.41,48),(.54,3),(.72,4),(1,0)]),
                       thrust=j([(0,-.45),(.23,-.55),(.44,1),(.62,.85),(1,0)]),
                       reach=j([(0,-.65),(.24,-.6),(.46,.65),(.72,.25),(1,0)]),hood=.9-.6*t,claw=.18)
    if row=='attack_claw':
        r=track(t,[(0,0),(.27,-1),(.43,1),(.62,.85),(1,0)])
        return replace(p,reach=r,claw=track(t,[(0,.38),(.32,.04),(.48,.05),(.66,.75),(1,.38)]),lean=4+22*r,bob=3*abs(r),thrust=.55*r,hood=.7,jaw=9*max(0,r))
    if row=='hit':
        k=math.sin(math.pi*t);return replace(p,bob=4*k,lean=-22*k,head=-13*k,jaw=15*k,blink=k,hood=.5,reach=-.4*k,thrust=-.4*k)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=31*k,lean=4+84*k,head=-13*k,jaw=8*k,blink=k,hood=.25*(1-k),reach=-.3*k,claw=.8*k,thrust=.55*k,slump=k,time=t)
    return p


class Paint:
    """Local reflection for a symmetric animal, not a reflected finished frame."""
    def __init__(self,c,sign):self.c=c;self.sign=sign
    def pt(self,p):return (self.sign*p[0],p[1])
    def poly(self,p,col,edge=INK,w=1.8):self.c.poly([self.pt(x) for x in p],col,edge,w)
    def line(self,p,col,w=1.5):self.c.line([self.pt(x) for x in p],col,w)
    def oval(self,p,rx,ry,col,edge=INK,w=1.5,angle=0):self.c.oval(self.pt(p),rx,ry,col,edge,w,angle*self.sign)
    def disk(self,p,r,col,edge=INK,w=1.5):self.oval(p,r,r,col,edge,w)


def shape(c,points,fill,edge=INK,w=2.):
    curve(c,points,fill,edge,w)


def stroke(c,points,col,w=1.3):
    path=[points[0]]
    for j in range(1,len(points),3):path.extend(bezier(path[-1],*points[j:j+3],n=14)[1:])
    c.line(path,col,w)


def tail_path(p,view):
    """One continuous tapered contour, with wave propagated toward the tip.

    The first tangent leaves the hip along the tilted torso. The lower
    curve is a broad weight-bearing belly, not a narrow waving ribbon.
    Front/quarter projections bring the tail around the flank as a coil.
    """
    f=abs(view); k=p.slump; a=math.tau*p.wave; amp=4+5*p.stride
    down=rot((0.,32.),p.lean*f*(1-.65*k))
    reach=p.thrust*12
    # Leftwards from the hips in profile; in frontal projection the tail
    # curves around the near side rather than appearing edge-on.
    xscale=.46+.54*f
    e0=(-36*xscale-reach,56-23*k-p.bob*.40)
    e1=(-129*xscale-reach,73-29*k-p.bob*.72+amp*.48*math.sin(a+.9))
    e2=(-213*xscale-reach,29-8*k-p.bob*.80+amp*math.sin(a+2.1))
    # Match derivatives at the seams; the tip curls back up into a point.
    v0=(-43*xscale,17-7*k);v1=(-49*xscale,-4+amp*.35*math.cos(a+.9))
    pts=bezier((0.,-7.),add((0.,-7.),down),sub(e0,v0),e0,n=30)
    pts+=bezier(e0,add(e0,v0),sub(e1,v1),e1,n=36)[1:]
    pts+=bezier(e1,add(e1,v1),(-218*xscale-reach,64-19*k-p.bob*.8+amp*.5*math.sin(a+2.8)),e2,n=30)[1:]
    # Stable lengthwise material coordinates along the authored body.
    radii=[track(j/(len(pts)-1),[(0,22),(.18,29),(.37,32),(.57,28),(.75,19),(.88,10),(1,.18)]) for j in range(len(pts))]
    normals=[perp(unit(sub(pts[min(j+1,len(pts)-1)],pts[max(0,j-1)]))) for j in range(len(pts))]
    return pts,normals,radii


def tail(c,p,view):
    pts,normals,radii=tail_path(p,view); n=len(pts)
    def uv(i,v):return add(pts[i],mul(normals[i],radii[i]*v))
    def strip(a,b,i0=0,i1=None):
        ids=range(i0,n if i1 is None else i1+1)
        return [uv(i,a) for i in ids]+[uv(i,b) for i in reversed(ids)]
    # Strong uninterrupted dark silhouette; paint the belly and bands in
    # strip coordinates, so no marks drift outside the animated contour.
    c.poly(strip(1,-1),SKIN,INK,2.7)
    c.poly(strip(1,.68),SKIN_D,None)
    c.poly(strip(-.28,-1),BELLY,None)
    c.poly(strip(-.83,-1),BELLY_D,None)
    c.line([uv(i,-.33) for i in range(1,n-1)],RED_D,1.15)
    c.line([uv(i,-.50) for i in range(3,n-4)],BELLY_L,1.75)
    # Irregular ember saddles wrap over the back and taper down the flank.
    # Each has a dark red boundary, warmer center and a smaller ember chip.
    for j,i in enumerate((8,20,32,44,56,68,80,89)):
        if i+5>=n:continue
        width=(7 if j%3==0 else 5) if i<75 else 4
        left=max(1,i-width); right=min(n-2,i+width)
        c.poly([uv(left,1),uv(i-2,.72),uv(i-3,.32),uv(i+1,-.19 if j%2==0 else -.06),
                uv(i+5,.13),uv(i+3,.58),uv(right,1)],RED_D,None)
        c.poly([uv(left+1,.97),uv(i-2,.68),uv(i-1,.31),uv(i+1,-.10 if j%2==0 else .04),
                uv(i+3,.23),uv(i+2,.69),uv(right-1,.97)],RED,None)
        c.poly([uv(i-2,.71),uv(i-1,.4),uv(i+1,.18),uv(i+2,.50),uv(i+1,.80)],EMBER,None)
        if i<75:c.poly([uv(i-1,.52),uv(i,.35),uv(i+1,.48),uv(i,.66)],EMBER_L,None)
    # Belly scutes wrap toward the ventral edge, instead of painted dots.
    for j in range(5,n-5,5):
        c.line([uv(j,-.29),uv(j+1,-.53),uv(j+1,-.77),uv(j,-.99)],BELLY_D,1.25)
        if j<n-15:c.line([uv(j+2,-.42),uv(j+2,-.64)],BELLY_L,.85)
    # A little fine-scale texture only on the thick portion.
    for j in range(12,74,6):
        for offset,v in ((0,.30),(3,.52)):
            i=j+offset;c.line([uv(i-1,v+.10),uv(i,v),uv(i+1,v+.10)],SKIN_L,.95)
    # Restore the outer edge over every interior material.
    c.line([uv(i,1) for i in range(n)],INK,2.1)
    c.line([uv(i,-1) for i in range(n)],INK,2.1)


def torso(c,f):
    # Chest wider than waist, an S-shaped spine and broad tail root.
    w=1.0-.10*f
    def P(x,y):return (x*w,y)
    def sh(ps,col,ed=INK,l=2.):shape(c,[P(*q) for q in ps],col,ed,l)
    sh([(-21,9),(-25,-6),(-25,-22),(-21,-34),(-25,-46),(-34,-53),(-32,-66),
        (-31,-77),(-16,-82),(-11,-82),(-8,-87),(8,-87),(13,-82),
        (29,-79),(35,-68),(31,-56),(30,-43),(21,-36),(20,-26),
        (19,-13),(25,-1),(22,9),(8,15),(-12,14),(-21,9)],SKIN)
    # Continuous pale throat/belly, offset toward the visible ventral side.
    x=8*f
    sh([(x-9,-84),(x-16,-71),(x-18,-57),(x-14,-44),
        (x-18,-31),(x-15,-15),(x-15,2),(x-12,10),(x+8,14),(x+14,7),
        (x+16,-7),(x+13,-22),(x+16,-34),(x+19,-48),(x+19,-66),(x+10,-79),
        (x+7,-85),(x-5,-86),(x-9,-84)],BELLY,None)
    for y,r in ((-65,12),(-49,16),(-34,14),(-19,13),(-3,13)):
        c.line([P(x-r,y-3),P(x-4,y+2),P(x+5,y+3),P(x+r,y-3)],BELLY_D,1.55)
    c.line([P(x-5,-73),P(x-9,-40),P(x-7,-13),P(x-4,5)],BELLY_L,1.6)
    sh([(-27,-67),(-34,-56),(-26,-45),(-23,-32),(-24,-20),(-24,-10),(-21,-2),
        (-17,-12),(-13,-23),(-18,-36),(-24,-50),(-23,-59),(-27,-67)],RED,None)
    c.poly([P(-25,-60),P(-20,-52),P(-23,-43),P(-28,-48)],EMBER,None)
    # Short dorsal plate at the lower back, organically flowing into tail.
    c.line([P(-22,-27),P(-24,-17),P(-22,-7)],SKIN_L,2.)


def chest_armor(c,f):
    w=1.-.12*f
    def P(x,y):return (x*w+3*f,y)
    def poly(ps,col,ed=INK,l=1.8):c.poly([P(*q) for q in ps],col,ed,l)
    # Separate fitted, beveled breastplate plates, with darker inset edges.
    for s in (-1,1):
        poly([(s*x,y) for x,y in [(0,-68),(16,-76),(27,-66),(25,-49),(14,-40),(2,-47)]],GOLD_D)
        poly([(s*x,y) for x,y in [(2,-66),(15,-72),(23,-64),(21,-52),(13,-45),(3,-50)]],GOLD,None)
        poly([(s*x,y) for x,y in [(2,-66),(15,-72),(23,-64),(13,-61),(6,-56)]],GOLD_L,None)
        c.line([P(s*14,-70),P(s*23,-64),P(s*21,-52)],GOLD_L,1.5)
    poly([(-9,-72),(0,-81),(9,-72),(8,-53),(0,-43),(-8,-53)],GOLD_D)
    poly([(-6,-71),(0,-77),(6,-71),(5,-55),(0,-49),(-5,-55)],GOLD)
    poly([(-4,-70),(0,-75),(4,-70),(0,-64)],EMBER_L,RED_D,1.1)
    # Two leather shoulder straps follow actual chest curvature.
    for s in (-1,1):
        c.line([P(s*20,-73),P(s*28,-79),P(s*31,-74)],GOLD_D,5.1)
        c.line([P(s*20,-73),P(s*28,-79),P(s*31,-74)],GOLD,2.)


def belt(c,f):
    w=1.-.10*f
    def P(x,y):return (x*w,y)
    c.poly([P(-24,-15),P(-5,-7),P(24,-18),P(26,-9),P(-5,3),P(-26,-6)],GOLD_D,INK,1.7)
    c.poly([P(-22,-13),P(-5,-5),P(22,-15),P(23,-10),P(-5,0),P(-23,-7)],GOLD,None)
    c.line([P(-20,-11),P(-5,-4),P(20,-13)],GOLD_L,1.4)
    x=8*f
    c.poly([(x-10,-9),(x,-17),(x+11,-7),(x,5)],GOLD,INK,1.55)
    c.poly([(x-5,-8),(x,-12),(x+6,-7),(x,0)],RED_D,INK,1.)
    c.poly([(x-3,-8),(x,-11),(x+3,-8),(x,-5)],RED,None)


def sash(c):
    # Cloth tab suspended by the actual belt clasp, not fused to tail.
    shape(c,[(-12,-1),(-10,8),(-15,21),(-11,36),(-5,47),(0,55),(4,51),
             (11,42),(15,16),(12,-1),(8,-7),(-7,-7),(-12,-1)],RED_D,INK,2.)
    shape(c,[(-8,2),(-6,10),(-11,23),(-7,36),(-3,44),(0,49),(3,45),
             (7,32),(11,12),(8,2),(5,-3),(-4,-3),(-8,2)],RED,None)
    c.line([(-8,7),(-9,24),(-5,37),(0,49),(5,38),(9,14),(8,5)],GOLD,1.6)
    c.poly([(-4,25),(0,20),(4,25),(0,30)],GOLD_L,None)
    c.poly([(-3,34),(0,31),(3,34),(0,37)],GOLD,None)


def shoulder(c,far):
    col=GOLD_D if far else GOLD
    shape(c,[(-23,6),(-26,-8),(-16,-17),(-1,-18),(13,-19),(27,-11),(26,2),
             (24,8),(19,14),(10,15),(-2,13),(-12,10),(-23,6)],col,INK,2.)
    shape(c,[(-19,1),(-19,-9),(-10,-13),(0,-13),(12,-14),(20,-9),(21,1),
             (13,3),(4,3),(-3,3),(-11,0),(-16,1),(-19,1)],GOLD_L if not far else GOLD,None)
    c.poly([(-21,6),(-3,11),(12,14),(25,8),(21,15),(8,20),(-11,15)],GOLD_D,INK,1.3)
    c.line([(-19,7),(-2,12),(10,15),(22,10)],GOLD,1.6)
    c.disk((1,-8),3.3,GOLD_D,INK,1.0);c.disk((0,-9),1.6,GOLD_L,None)
    c.line([(-15,-1),(-9,2),(0,7),(9,3),(16,0)],GOLD_D,1.15)
    c.poly([(-4,1),(0,-2),(4,1),(0,5)],GOLD_L,None)


def bracer(c,far):
    # Local +y is toward the wrist, as for the common limb painter.
    c.poly([(-10,13),(-12,20),(-9,34),(9,34),(12,20),(10,13),(0,7)],GOLD_D,INK,1.7)
    c.poly([(-8,14),(0,10),(8,14),(9,21),(6,31),(-6,31),(-9,21)],GOLD,None)
    c.poly([(-7,14),(0,10),(7,14),(0,21)],GOLD_L,None)
    c.line([(-8,30),(8,30)],GOLD_L,1.5)
    c.line([(-9,20),(0,24),(9,20)],GOLD_D,1.2)


def hand(c,grasp,far):
    fill=SKIN_D if far else SKIN
    # Digit bases and palm stay attached. Finger bends produce hooked claw
    # shapes, with actual ivory tips instead of disconnected triangular rays.
    for j,x in enumerate((-9,0,9)):
        L=(17,24,19)[j]; tx=x*(1+.48*(1-grasp))+3*grasp; y=10+L*(1-.35*grasp)
        shape(c,[(x-3,5),(x-4,11),(tx-5,y-6),(tx-3,y),
                 (tx-1,y+3),(tx+4,y+2),(tx+4,y-3),(tx+3,y-9),(x+4,10),(x+3,5),
                 (x+1,3),(x-2,3),(x-3,5)],fill,INK,1.5)
        shape(c,[(tx-3,y-3),(tx-1,y-6),(tx+4,y-5),(tx+5,y-1),
                 (tx+7,y+4),(tx+3,y+10),(tx+1,y+12),(tx+2,y+6),(tx-1,y+4),
                 (tx-4,y+2),(tx-4,y),(tx-4,y-2),(tx-3,y-3)],HORN,INK,1.25)
        c.line([(tx-2,y-2),(tx+1,y+2)],HORN_D,.9)
    shape(c,[(-7,-5),(-11,-1),(-13,2),(-16,8),(-20,10),(-20,15),(-17,17),
             (-12,16),(-11,12),(-8,11),(-3,17),(8,15),(11,10),
             (13,5),(9,-1),(6,-5),(1,-8),(-3,-8),(-7,-5)],fill,INK,1.9)
    c.poly([(-5,0),(6,0),(8,7),(2,12),(-5,10)],SKIN_L if not far else SKIN,None)
    c.poly([(-14,10),(-19,11),(-23,17),(-19,16),(-16,13)],HORN,INK,1.2)
    c.poly([(-5,2),(1,-1),(4,2),(1,5)],RED,None)


def crest(c,small=False):
    # Scalloped swept fin: broad membrane and three real support rays.
    s=.76 if small else 1.
    def P(x,y):return (x*s,y*s)
    def sh(ps,col,ed=INK,w=2.):shape(c,[P(*q) for q in ps],col,ed,w)
    sh([(5,6),(-4,-12),(-30,-23),(-52,-28),(-44,-18),(-37,-10),(-39,-6),
        (-47,-7),(-54,-2),(-63,9),(-50,5),(-43,11),(-45,17),
        (-51,22),(-55,28),(-57,35),(-42,29),(-26,36),(-21,39),
        (-13,34),(-5,21),(5,6)],RED_D if small else RED)
    sh([(0,5),(-9,-9),(-29,-18),(-45,-23),(-36,-12),(-27,-6),(-28,0),
        (-37,2),(-46,2),(-56,7),(-41,9),(-32,16),(-35,22),
        (-41,26),(-46,29),(-50,31),(-31,26),(-18,30),(-11,31),
        (-6,21),(-2,9),(0,5)],EMBER,None)
    for x,y in ((-52,-28),(-63,9),(-57,35)):
        stroke(c,[P(0,6),P(x*.30,y*.35),P(x*.72,y*.88),P(x,y)],RED_D,2.)
    c.line([P(-44,-20),P(-31,-12),P(-25,-4)],EMBER_L,1.8)
    c.line([P(-51,9),P(-38,12),P(-29,18)],EMBER_L,1.7)
    c.line([P(-45,28),P(-30,27),P(-23,31)],EMBER_L,1.5)


def horn(c,far):
    shape(c,[(-7,3),(-8,-6),(-7,-13),(-17,-29),(-11,-27),(-1,-20),(5,-12),
             (10,-4),(10,3),(6,6),(3,9),(-3,8),(-7,3)],HORN_D if far else HORN,INK,1.8)
    shape(c,[(-5,1),(-6,-7),(-7,-12),(-14,-25),(-6,-19),(0,-12),(3,-4),
             (6,0),(4,5),(-1,5),(-4,5),(-6,3),(-5,1)],HORN if far else BELLY_L,None)
    c.line([(-4,-9),(1,-11),(5,-8)],HORN_D,1.3)


def neck(c,f):
    shape(c,[(-14,8),(-16,-3),(-18,-17),(-13,-23),(-7,-29),(7,-29),(13,-23),
             (18,-14),(17,1),(15,8),(8,13),(-9,13),(-14,8)],SKIN,INK,1.8)
    x=5*f
    shape(c,[(x-7,10),(x-8,0),(x-9,-13),(x-6,-23),(x-3,-27),(x+7,-27),(x+9,-18),
             (x+11,-9),(x+9,2),(x+8,10),(x+3,13),(x-5,12),(x-7,10)],BELLY,None)
    for y in (-17,-7,3):c.line([(x-7,y),(x,y+3),(x+8,y)],BELLY_D,1.1)


def skull(c,f,blink):
    # Matched front/profile landmarks produce a genuinely drawn quarter
    # face. The muzzle projects from the skull instead of turning a flat
    # face sideways. Front has two almond eyes; profile has one.
    def P(a,b):return mix(a,b,f)
    front=[(-23,0),(-29,-10),(-28,-26),(-19,-35),(0,-40),(20,-36),(29,-27),
           (31,-16),(28,-5),(25,1),(21,9),(10,11),(0,11),(-13,10),(-23,0)]
    side=[(-25,0),(-30,-10),(-25,-27),(-15,-35),(2,-38),(17,-32),(24,-22),
          (37,-16),(45,-10),(46,-3),(41,4),(29,5),(13,3),(-12,10),(-25,0)]
    outline=[P(a,b) for a,b in zip(front,side)]
    # Sample a continuous silhouette without imposing arbitrary depth.
    c.poly(outline,SKIN,INK,2.5)
    c.poly([P((-24,-15),(-25,-15)),P((-20,-30),(-17,-30)),P((-7,-33),(0,-33)),
            P((-1,-18),(4,-22)),P((-15,-6),(-15,-6)),P((-20,0),(-23,0))],SKIN_D,None)
    # Fire-colored eyebrow and facial markings.
    if f<.9:
        c.poly([(-23+7*f,-20),(-13+10*f,-30),(-5+13*f,-22),(-9+12*f,-10),(-20+8*f,-12)],RED,None)
        c.poly([(-22+7*f,-20),(-13+10*f,-27),(-8+13*f,-22),(-14+10*f,-17)],EMBER,None)
    c.poly([(3+2*f,-25),(11+3*f,-33),(23-4*f,-27),(24-4*f,-13),(16+7*f,-11),(6+4*f,-16)],RED,None)
    c.poly([(8+2*f,-25),(12+3*f,-30),(18+2*f,-25),(16+4*f,-20)],EMBER,None)
    # Cream upper lip is the underside of the snout, not a painted grin.
    a=[(-23,0),(-18,-7),(-10,-10),(0,-11),(10,-10),(18,-7),(23,0),(20,7),(9,10),(-9,10),(-20,6),(-23,0)]
    b=[(-16,1),(-11,-5),(3,-9),(18,-9),(30,-11),(42,-10),(45,-5),(41,1),(29,5),(12,5),(-9,8),(-16,1)]
    c.poly([P(x,y) for x,y in zip(a,b)],BELLY,INK,1.25)
    c.line([P((-17,-3),(-9,-2)),P((-7,-8),(9,-6)),P((8,-8),(28,-7)),P((19,-3),(41,-7))],BELLY_L,1.5)
    eyes=[(-13+25*f,-20,8.8)] if f>.9 else [(-13+15*f,-20,8.5-3*f),(13+9*f,-20,8.5)]
    for x,y,r in eyes:
        # Almond shape, narrow pupil, heavy upper lid and expressive brow.
        c.poly([(x-r-2,y-1),(x-3,y-7),(x+r+2,y-3),(x+r,y+2),(x-1,y+6),(x-r,y+3)],DEEP,None)
        if blink>.7:c.line([(x-r,y),(x,y+2),(x+r,y-1)],INK,2.)
        else:
            shape(c,[(x-r,y),(x-5,y-5),(x+2,y-6),(x+r,y-2),
                     (x+5,y+4),(x-2,y+5),(x-r,y)],EYE,INK,1.25)
            c.oval((x+2*f,y-1),2.1,4.7,DEEP,None)
            c.disk((x-1+2*f,y-3),1.35,BELLY_L,None)
        c.line([(x-r-1,y-4),(x-4,y-7),(x+3,y-7),(x+r+2,y-4)],SKIN_D,2.4)
    for x,y in ((-7+39*f,-5),(7+32*f,-5)):
        c.oval((x,y),2.2,1.45,DEEP,None,angle=-20)
    c.line([(-19+8*f,-11),(-21+8*f,-4),(-17+8*f,1)],SKIN_D,1.35)
    c.line([(-14+8*f,-9),(-15+8*f,-3)],SKIN_D,1.2)


def jaw(c,f):
    # Hinge is at the back of the mouth. The cream lower mandible rotates
    # as one part; its roof is not a static dark disk behind the jaw.
    if f>.6:
        end=40+11*f
        shape(c,[(0,0),(14,3),(end-8,1),(end,0),(end+1,4),(end-5,10),(end-13,11),
                 (end-23,13),(6,14),(-2,9),(-7,5),(-5,1),(0,0)],BELLY,INK,1.9)
        c.poly([(1,1),(15,3),(end-6,1),(end,1),(end-6,5),(10,7)],MOUTH,None)
        c.line([(4,10),(17,12),(end-9,8)],BELLY_D,1.25)
        c.poly([(end-11,2),(end-10,-4),(end-6,2)],HORN,INK,.85)
    else:
        shape(c,[(-23,0),(-18,0),(-7,4),(0,4),(8,4),(18,0),(23,0),
                 (25,9),(12,15),(0,15),(-12,15),(-25,9),(-23,0)],BELLY,INK,1.9)
        c.poly([(-20,1),(-7,3),(7,3),(20,1),(15,5),(-15,5)],MOUTH,None)
        c.line([(-13,10),(0,13),(13,10)],BELLY_D,1.15)


def upper_fangs(c,f):
    if f>.6:
        for x,h in ((15,9),(32,6)):
            c.poly([(x-3,0),(x+3,0),(x+1,h),(x-1,h+1)],HORN,INK,1.)
    else:
        for x in (-13,13):c.poly([(x-3,0),(x+3,0),(x,8)],HORN,INK,1.)


def view_frame(q,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    sign=1 if yaw>=0 else -1; f=abs(math.sin(math.radians(yaw)))
    hip=(CX+sign*f*19*q.thrust,211+q.bob)
    tilt=q.lean*f
    def world(v):return (hip[0]+sign*v[0],hip[1]+v[1])
    def body(x,y):return world(rot((x,y),tilt))
    def part(name,at,paint,key=None,angle=0):
        with c.part(name,at=at,degrees=angle*sign,key=(name,sign,key) if key is not None else None):
            if not c.cached:paint(Paint(c,sign))
    # The tail is a single changing raster. Its centerline already includes
    # the body tangent, so do not rotate it a second time.
    part('tail',hip,lambda d:tail(d,q,f))
    def arm(side,far):
        # Stable named sides. In profile the far shoulder is forward of
        # the near shoulder; both hands follow the returned, clamped IK tip.
        x=side*(27-12*f)+8*f
        root=body(x,-69)
        if f<.1:
            gx=side*(40+12*max(0,q.reach));gy=-22-18*max(0,q.reach)
        elif far:
            gx=40+34*max(0,q.reach)+18*min(0,q.reach); gy=-33-18*max(0,q.reach)
        else:
            gx=-17+99*max(0,q.reach)+12*min(0,q.reach); gy=-3-46*max(0,q.reach)-20*abs(min(0,q.reach))
        gx+=5*q.stride*math.sin(math.tau*q.wave+(math.pi if far else 0))
        if q.slump:gy+=12*q.slump
        goal=body(gx,gy)
        bend=(-1 if f>.1 else side)*sign
        elbow,wrist=two_bone_ik_points(root,goal,*ARM_LENGTHS,bend=bend,fold_margin=4.,extension_margin=1.)
        name='arm_far' if far else 'arm_near'
        fill=SKIN_D if far else SKIN;light=SKIN if far else SKIN_L
        limb_segment(c,name+'_upper',root,elbow,12.,8.,fill,light,INK)
        limb_segment(c,name+'_fore',elbow,wrist,9.,6.,fill,light,INK)
        def bone_angle(a,b):return math.degrees(math.atan2(-(b[0]-a[0]),b[1]-a[1]))/sign
        a=bone_angle(elbow,wrist); g=round(q.claw*8)/8
        part(name+'_bracer',elbow,lambda d:bracer(d,far),far,a)
        part(name+'_hand',wrist,lambda d:hand(d,g,far),(g,far),a-8*max(0,q.reach))
        part(name+'_pauldron',root,lambda d:shoulder(d,far),far,tilt*.65+bone_angle(root,elbow)*.30)
        return root,elbow,wrist
    far_side,near_side=1,-1
    arm(far_side,True)
    part('torso',hip,lambda d:torso(d,f),round(f,4),tilt)
    part('chest_armor',hip,lambda d:chest_armor(d,f),round(f,4),tilt)
    part('belt',hip,lambda d:belt(d,f),round(f,4),tilt)
    part('sash',body(8*f,0),sash,'sash',tilt*.26+10*q.stride*math.sin(math.tau*q.wave+.5))
    n=body(4*f,-83);part('neck',n,lambda d:neck(d,f),round(f,4),tilt)
    h=body(9*f,-108);ha=tilt+q.head*f
    def hp(x,y):return add(h,(sign*rot((x,y),ha)[0],rot((x,y),ha)[1]))
    # Both fins are independent. They fan out during the threat, and fold
    # along the neck on recovery. Distinct front-facing wings use mirrored
    # local geometry rather than a compressed side sprite.
    hood=q.hood
    if f<.9:
        with c.part('crest_far',at=hp(17-7*f,-12),degrees=(ha-10-12*hood)*sign,key=('crest_far',sign,round(f,4))):
            if not c.cached:crest(Paint(c,-sign),f>.1)
    else:part('crest_far',hp(-9,-15),lambda d:crest(d,True),'far',ha-12-9*hood)
    part('crest_near',hp(-19+5*f,-9),lambda d:crest(d,False),'near',ha+12-21*hood)
    if f<.1:
        with c.part('horn_far',at=hp(10,-31),degrees=ha*sign,key=('horn_front_far',sign)):
            if not c.cached:horn(Paint(c,-sign),False)
    else:part('horn_far',hp(10+5*f,-31),lambda d:horn(d,True),'far',ha+15)
    part('horn_near',hp(-9+14*f,-32),lambda d:horn(d,False),'near',ha-8 if f>.1 else ha)
    # The jaw pivot is near the cheek; a front view opens by lowering the
    # projected mandible (the hinge rotates into depth).
    if f>.6:
        j=hp(-10,2); part('jaw',j,lambda d:jaw(d,f),round(f,4),ha+q.jaw*f)
    else:
        j=hp(0,3+q.jaw*.24);part('jaw',j,lambda d:jaw(d,f),round(f,4),ha)
    if q.jaw>5:part('fangs',hp(0,3),lambda d:upper_fangs(d,f),round(f,4),ha)
    bl=round(q.blink*5)/5
    part('head',h,lambda d:skull(d,f,bl),(round(f,4),bl),ha)
    # Small bronze ear cuff and pendant on the visible fin base.
    def pendant(d):
        d.oval((0,0),4.6,6.1,GOLD_D,INK,1.4);d.oval((0,0),2.2,3.6,SKIN_D,None)
        d.line([(-2,-4),(2,-4)],GOLD_L,1.2)
        d.poly([(-2,6),(2,6),(5,17),(0,21),(-5,17)],GOLD,INK,1.1)
        d.line([(-1,9),(-2,16)],GOLD_L,1.)
    part('earring',hp(-20+6*f,-1),pendant,'earring',ha*.22+4*math.sin(math.tau*q.time))
    arm(near_side,False)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    return view_frame(pose(base,i,n),yaw)

render_frame=_render_frame
TRACK_PARENTS={'torso':'tail','chest_armor':'torso','belt':'torso','sash':'belt','neck':'torso','head':'neck',
               'jaw':'head','fangs':'head','crest_far':'head','crest_near':'head','horn_far':'head','horn_near':'head','earring':'head'}
for name in ('arm_far','arm_near'):
    TRACK_PARENTS.update({name+'_upper':'torso',name+'_fore':name+'_upper',name+'_bracer':name+'_fore',
                          name+'_hand':name+'_fore',name+'_pauldron':name+'_upper'})
keep_distinct(TARGET_NAME,*sorted(set(TRACK_PARENTS)|set(TRACK_PARENTS.values())))


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transform,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transform,out_dir,tween_rows=TWEENS)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
