"""The Aurochs: the wild ox of the Fertile Crescent, before anyone tamed it.

A huge black bull with a high hump of muscle over its shoulders and a pale
stripe along its spine (the eel stripe of the aurochs). Its muzzle is pale,
and its long horns are the colour of old ivory, dark at the tips: they
sweep out and forward and up, the horns that the painters of the caves
drew. A tuft at the end of its tail.

It is heavy and slow until it is not. It grazes and swishes its tail. When
it sees you it lifts its head and snorts. Its windup lowers its horns at
you and paws the ground with a forefoot, and the dust flies; its strike is
the charge: it rushes forward head down and tosses its horns up. A hit
jerks its head back; at its death its forelegs fold and it goes down.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_ancient_kit as H
from . import _stage_kit as S
from . import _quadruped_contours as Q
from ...authoring.rig import add, rotate_point
from ...authoring.surface_gait import sample_step

TARGET_NAME = "aurochs"
FRAME_SIZE = (192, 160)
ROWS = K.ENEMY_ROWS
GROUND = 154.0

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, "Aurochs", "crescent", "Quadruped", "Large", "Heavy", "Walk", ["ox", "horns", "charge"],
    "The wild ox of the History dimension's Fertile Crescent, before anyone tamed it: a huge black bull with long "
    "ivory horns. It lowers its horns and paws the ground, then charges and tosses its horns up.",
)

COAT = (58, 40, 34, 255)
COAT_LIGHT = (100, 70, 54, 255)
COAT_SHADE = (36, 26, 24, 255)
STRIPE = (204, 170, 118, 255)
MUZZLE = (214, 194, 162, 255)
HORN = (238, 226, 196, 255)
HORN_SHADE = (190, 172, 136, 255)
HORN_TIP = (54, 44, 40, 255)
HOOF = (44, 36, 34, 255)
NOSTRIL = (40, 22, 22, 255)
EYE = (226, 140, 40, 255)
STEAM = (240, 236, 230, 255)


def _render_frame(anim: str, i: int, n: int):
    t=K.phase(i,n,anim in K.LOOPS);c=math.tau*t
    f=K.Frame(FRAME_SIZE)
    hip=(58.,100.); sh=(117.,94.)
    pitch=0.; tail=0.; snort=0.; fade=1.; eye='open'
    # Cloven hooves stay at a fixed ground height when bearing weight. The
    # front and rear hooves have different knee/hock construction.
    feet=[(64,149),(112,149),(53,149),(126,149)]
    angles=[0.]*4
    if anim=='idle':
        sh=add(sh,(0,1.1*math.sin(c)));pitch=5+5*math.sin(c-.5);tail=8*math.sin(c-1.5);eye='shut' if i==4 else 'open'
    elif anim=='walk':
        hip=add(hip,(0,1.2*math.sin(2*c+.6)));sh=add(sh,(0,1.2*math.cos(2*c)))
        pitch=4+4*math.sin(2*c-.7);tail=6*math.sin(c)
        # Four staggered hoof contacts; the bull does not move as two pairs
        # with identical trajectories.
        for j,(offset,base) in enumerate(zip((.5,.23,0,.73),feet)):
            x,lift,a=sample_step(t+offset,base[0],11. if j%2 else 9.,5.8 if j%2 else 6.8)
            feet[j]=(x,149-lift);angles[j]=-3*a
    elif anim=='notice':
        pitch=[5,-10,-20,-12][i];sh=add(sh,(0,-[0,1,3,2][i]));tail=-15;snort=[0,.4,.8,.3][i];eye='wide'
    elif anim=='windup':
        # Lean onto the far foreleg and deliberately paw with the near hoof.
        hip=(54,101);sh=(111,101);pitch=23;tail=18;eye='narrow';snort=.45+.25*math.sin(c)
        feet=[(65,149),(119,149),(45,149),[(128,149),(137,140),(116,137),(111,149)][i]]
        angles[3]=[0,-21,-36,12][i]
    elif anim=='attack_side':
        # Load the hindquarters, drive through the shoulder, then lift the
        # horns and follow through with the near forehoof catching the mass.
        hip=[(54,101),(59,96),(67,94),(69,95),(63,102),(58,100)][i]
        sh=[(111,101),(119,96),(127,95),(127,91),(124,100),(117,94)][i]
        feet=[[(65,149),(119,149),(45,149),(111,149)],
              [(51,143),(136,132),(40,149),(149,137)],
              [(47,139),(142,134),(49,144),(157,143)],
              [(68,140),(135,149),(53,149),(149,149)],
              [(72,149),(122,144),(59,149),(137,149)],
              [(64,149),(112,149),(53,149),(126,149)]][i]
        angles=[[0,0,0,0],[-18,-23,-12,-35],[-24,-18,-19,-20],[-14,0,0,0],[0,-13,0,0],[0,0,0,0]][i]
        pitch=[23,20,11,-24,-10,4][i];tail=[18,21,24,23,13,0][i];snort=[.6,.8,.65,.25,.05,0][i];eye='narrow'
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-5*k,1*k));sh=add(sh,(-7*k,2*k));pitch=-25*k;tail=18;eye='shut'
    elif anim=='death':
        u=min(1.,t*1.3);hip=add(hip,(-2*u,25*u));sh=add(sh,(-5*u,21*u));pitch=10*u;eye='shut';tail=-75*u;fade=1-max(0.,t-.72)/.28
        feet=[(64+13*u,149),(112+20*u,149),(53-12*u,149),(126+13*u,149)];angles=[-24*u,-24*u,-30*u,-28*u]
    def B(p):
        x,y=p;a=(x-58)/59
        return (x+(hip[0]-58)*(1-a)+(sh[0]-117)*a,y+(hip[1]-100)*(1-a)+(sh[1]-94)*a)
    def body(points,col,solid=True):f.poly([B(p) for p in Q.path(points)],col,body=solid)
    def leg(j,root,hind,near):
        a=angles[j];col=COAT if near else COAT_SHADE
        knee,ankle,foot=Q.articulated(root,feet[j],(20.,21.) if hind else (21.5,24.),(5.,11.) if hind else (2.,8.),1 if hind else -1,a)
        widths=(11.5,5.6,2.9,3.8) if hind else (9.8,5.6,3.1,4.)
        f.poly(Q.sweep([root,knee,ankle,foot],widths),col)
        if near:
            f.ink(Q.path([root,add(root,(-4,7)),add(knee,(-3,-5)),knee]),1.6,COAT_SHADE)
            f.ink([add(ankle,(1.3,1)),add(foot,(1.,-3))],1.3,COAT_LIGHT)
        def P(pts):return [add(foot,rotate_point(p,a)) for p in pts]
        f.poly(P(Q.path([(-4,-3),(-3,-5),(1,-5),(4,-3),(6,-2),(7,1),(6,3),(3,3),(-2,3),(-5,3),(-6,2),(-5,-1),(-4,-3)])),HOOF)
        f.ink(P([(1,-1),(2,3)]),1.05,COAT_LIGHT if near else COAT_SHADE)
        if near:f.ink(P([(-4,1),(-1,1),(0,1)]),.8,COAT_LIGHT)
    leg(0,B((62,103)),True,False);leg(1,B((112,98)),False,False)
    tr=B((42,83));tp=S.Pen(f,(0,0),tail,tr)
    # Slender muscular tail and dark, tapered tuft.
    Q.paint(tp,[(1,-2),(-7,-3),(-9,6),(-8,14),(-7,23),(-11,33),(-13,37),(-16,42),(-14,49),(-12,52),(-7,49),(-4,45),(-5,40),(-6,35),(-3,26),(-3,15),(-2,7),(4,3),(1,-2)],COAT)
    Q.paint(tp,[(-13,36),(-18,42),(-17,46),(-14,52),(-10,50),(-7,48),(-6,44),(-5,41),(-8,38),(-13,36)],COAT_SHADE,False)
    # Strong withers, level back and deep barrel. The shoulder and rump
    # have shaped planes, not decorative straight ribs.
    body([(39,80),(48,69),(65,72),(82,70),(98,68),(103,55),(117,56),(130,57),(139,68),(143,83),(147,101),(139,114),(127,119),(115,124),(92,119),(83,118),(66,119),(53,121),(44,113),(34,104),(31,89),(39,80)],COAT)
    body([(39,83),(43,77),(57,75),(66,77),(71,82),(67,90),(60,96),(54,101),(46,106),(43,111),(35,105),(34,91),(39,83)],K.shade(COAT,1.16),False)
    body([(42,108),(56,117),(70,111),(82,113),(94,113),(109,115),(119,106),(130,103),(139,94),(142,85),(145,102),(139,115),(127,119),(115,123),(94,119),(83,118),(62,119),(49,120),(42,108)],COAT_SHADE,False)
    body([(88,74),(99,69),(107,57),(118,58),(129,57),(137,69),(137,80),(129,81),(121,77),(116,82),(111,88),(108,99),(108,106),(102,100),(101,89),(104,81),(99,74),(94,74),(88,74)],COAT_LIGHT,False)
    # Narrow pale eel stripe, following the convex back.
    f.ink([B(p) for p in Q.path([(41,78),(58,70),(70,75),(83,70),(99,67),(105,57),(118,58)])],1.8,STRIPE)
    leg(2,B((55,101)),True,True);leg(3,B((123,96)),False,True)
    anchor=B((129,78));hp=S.Pen(f,(0,0),pitch,anchor)
    # Horns taper along a swept curve. Far horn sits behind the skull;
    # both remain attached to their own brow locations during the toss.
    def horn(pen,near):
        col=HORN if near else HORN_SHADE
        Q.paint(pen,[(0,2),(-3,-2),(-3,-5),(1,-7),(8,-10),(13,-8),(19,-10),(27,-13),(28,-20),(31,-28),(31,-17),(28,-8),(23,-3),(15,2),(7,4),(0,2)],col)
        Q.paint(pen,[(26,-11),(29,-16),(29,-22),(31,-28),(31,-19),(29,-12),(28,-9),(29,-10),(27,-10),(26,-11)],HORN_TIP,False)
        pen.ink(Q.path([(4,-3),(10,-5),(18,-4),(23,-8)]),1.1,HORN_SHADE if near else COAT_LIGHT)
    horn(S.Pen(f,(0,0),pitch-32,hp.at(6,-14)),False)
    # Neck, loose dewlap and long bovine skull. Horn bases remain on the
    # head instead of visually floating over the coat.
    Q.paint(hp,[(-15,-13),(-6,-18),(1,-14),(9,-12),(14,-9),(16,3),(18,12),(17,22),(11,30),(3,33),(-3,29),(-8,22),(-11,18),(-13,11),(-15,3),(-16,-5),(-15,-10),(-15,-13),(-15,-13)],COAT)
    Q.paint(hp,[(-13,6),(-7,7),(-3,14),(4,18),(10,17),(15,15),(17,18),(15,27),(9,32),(3,33),(-3,30),(-7,21),(-10,16),(-13,12),(-14,9),(-13,6)],COAT_SHADE,False)
    # Ear attached behind the brow with a dark inner fold.
    Q.paint(hp,[(0,-5),(-4,-9),(-12,-10),(-16,-5),(-17,1),(-9,3),(-3,0),(0,-1),(1,-3),(0,-5)],COAT_LIGHT)
    Q.paint(hp,[(-4,-4),(-8,-7),(-13,-7),(-14,-4),(-11,-1),(-7,-1),(-4,-4)],COAT_SHADE,False)
    Q.paint(hp,[(3,-12),(9,-16),(18,-10),(21,-4),(24,3),(26,8),(28,15),(31,20),(29,24),(24,25),(17,25),(11,22),(7,16),(3,11),(0,2),(3,-12)],COAT)
    Q.paint(hp,[(18,9),(23,8),(28,12),(29,16),(33,20),(29,24),(25,25),(18,25),(14,20),(16,16),(16,13),(17,11),(18,9)],MUZZLE,False)
    Q.paint(hp,[(17,10),(20,11),(22,14),(22,16),(20,18),(18,18),(16,16),(16,14),(16,11),(17,10)],K.shade(MUZZLE,.83),False)
    hp.ellipse(26,16,2.5,1.75,NOSTRIL,body=False)
    hp.ink(Q.path([(18,22),(20,23),(25,23),(27,22)]),1.2,NOSTRIL)
    # Short forelock along the horn roots and deep brow.
    Q.paint(hp,[(1,-13),(7,-18),(13,-17),(17,-13),(20,-9),(20,-4),(17,-2),(15,-7),(10,-4),(9,-3),(7,-7),(5,-9),(1,-13)],COAT_LIGHT,False)
    if eye=='shut':hp.ink([(12,0),(18,1)],1.5,NOSTRIL)
    else:
        hp.poly([(11,-2),(18,-1),(17,3),(13,2)],NOSTRIL,body=False)
        hp.ellipse(15.2,.3,2.0,1.5 if eye!='wide' else 2.1,EYE,body=False);hp.dot(15.8,.3,.8,NOSTRIL)
        hp.ink([(10,-3),(14,-3),(18,-2)],1.35,COAT_SHADE)
    horn(S.Pen(f,(0,0),pitch+3,hp.at(2,-9)),True)
    if snort>.1:
        x,y=hp.at(29,17)
        for k in range(2):
            r=2.3+2*snort+k*.6
            f.ellipse(min(185-r,x+4+k*5),y+1+k*1.8,r,r*.65,K.alpha(STEAM,.6*snort),body=False)
    if anim=='notice' and i in (1,2):H.alarm_mark(f,150,28)
    return f.finish(outline=(36,26,24,255),width=1.35,fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
