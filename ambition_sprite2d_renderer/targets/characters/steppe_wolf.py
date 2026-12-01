"""The Steppe Wolf: the blue wolf of the Steppe.

In the founding story of the Mongols, their first ancestor was a blue-grey
wolf. This one is that colour: a lean grey-blue wolf with a dark saddle on
its back, a pale belly and throat, long legs, a low brush of a tail, tall
ears and amber eyes.

It is fast. Its walk is a long lope. When it sees you its ears go up and
it growls. Its windup is a crouch, the hackles up and the lips back; its
strike is a lunge, the body stretched long and the jaws snapping shut at
the end of it. A hit makes it yelp; at its death it falls on its side.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_steppe_kit as H
from . import _stage_kit as S
from . import _quadruped_contours as Q
from ...authoring.rig import add, rotate_point
from ...authoring.surface_gait import sample_step

TARGET_NAME = "steppe_wolf"
FRAME_SIZE = (128, 96)
ROWS = K.ENEMY_ROWS
GROUND = 92.0

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Steppe Wolf", "Quadruped", "Standard", "Medium", "Walk", ["history", "steppe", "wolf", "beast"],
    "The blue-grey wolf of the Mongol founding story, on the Steppe of the History dimension. It lopes fast, crouches "
    "with its hackles up, and lunges with its jaws open.",
)

FUR = (128, 144, 172, 255)
FUR_SHADE = (88, 100, 132, 255)
FUR_DARK = (62, 68, 94, 255)
FUR_LIGHT = (208, 214, 226, 255)
EYE = (246, 184, 56, 255)
NOSE = (34, 30, 38, 255)


def _render_frame(anim: str, i: int, n: int):
    t = K.phase(i, n, anim in K.LOOPS)
    c = math.tau*t
    f = K.Frame(FRAME_SIZE)
    # Profile rest landmarks. Hip and shoulder move independently, so the
    # back can round in anticipation and lengthen through the leap.
    hip = (37., 54.)
    sh = (76., 51.)
    pitch, jaw, ear, tail, hackle, fade = 0., 0., 0., 0., 0., 1.
    eye = 'open'
    # hind far, front far, hind near, front near: feet are authored in frame
    # space, not as a displacement of the moving shoulder.
    feet = [(42.,89.),(72.,89.),(33.,89.),(82.,89.)]
    angles = [0.]*4
    if anim == 'idle':
        sh = add(sh,(0,.8*math.sin(c)))
        pitch = 3*math.sin(c+.4)
        tail = 7*math.sin(c-1.)
        ear = -5*math.sin(c*2)
        eye = 'shut' if i==4 else 'open'
    elif anim == 'walk':
        hip = add(hip,(0,1.8*math.cos(2*c+.6)))
        sh = add(sh,(1.5*math.sin(c),1.6*math.cos(2*c-.6)))
        pitch = -2+5*math.sin(2*c-.8)
        tail = -9+9*math.sin(c-.8)
        for j,(offset,base) in enumerate(zip((.5,.06,0,.56),feet)):
            x,lift,angle=sample_step(t+offset,base[0],10.5 if j%2 else 9.,7.5 if j%2 else 8.5)
            feet[j]=(x,89-lift);angles[j]=-angle*2
        jaw=.13
    elif anim == 'notice':
        pitch = [0,-15,-23,-14][i];ear=-10;tail=-14
        sh=add(sh,(0,-[0,2,3,1][i]));eye='wide'
    elif anim == 'windup':
        hip=(33,59+1.0*math.sin(c));sh=(67,62+1.5*math.sin(c))
        feet=[(45,89),(77,89),(30,89),(88,89)]
        pitch=8; jaw=.48+.08*math.sin(c);ear=24;tail=-12;hackle=1;eye='narrow'
    elif anim == 'attack_side':
        # compress -> push -> suspended extension -> bite -> catch -> settle
        hip=[(33,59),(36,48),(41,44),(45,47),(42,57),(37,54)][i]
        sh=[(67,62),(74,49),(83,46),(82,50),(80,60),(76,51)][i]
        feet=[[(45,89),(77,89),(30,89),(88,89)],
              [(35,83),(96,74),(20,88),(90,69)],
              [(26,72),(100,65),(19,75),(108,70)],
              [(35,73),(99,79),(26,77),(105,83)],
              [(48,89),(84,89),(37,84),(94,89)],
              [(42,89),(72,89),(33,89),(82,89)]][i]
        angles=[[0,0,0,0],[-24,-20,-32,-25],[-20,-24,-30,-20],[-12,8,-12,4],[0,0,-12,0],[0,0,0,0]][i]
        pitch=[8,-9,-5,9,14,0][i];jaw=[.5,.92,1.,.05,.12,0][i]
        tail=[-12,-29,-24,-10,8,0][i];ear=24;hackle=.75;eye='narrow'
    elif anim == 'hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-5*k,1*k));sh=add(sh,(-6*k,3*k))
        pitch=-20*k;jaw=.32;ear=32;tail=-4;eye='shut'
    elif anim == 'death':
        u=min(1.,t*1.4);hip=add(hip,(-3*u,17*u));sh=add(sh,(-2*u,19*u))
        feet=[(42+8*u,89),(72+13*u,89),(33-11*u,89),(82+12*u,89)]
        angles=[-18*u,-20*u,-25*u,-20*u];pitch=22*u;jaw=.2;ear=28;tail=-7;eye='shut';fade=1-max(0,t-.72)/.28

    # Body-local rest drawing coordinates map between the two spine landmarks.
    def B(p):
        x,y=p; a=(x-37)/39
        return (x+(hip[0]-37)*(1-a)+(sh[0]-76)*a,
                y+(hip[1]-54)*(1-a)+(sh[1]-51)*a)
    def body(points,color,solid=True):
        f.poly([B(p) for p in Q.path(points)],color,body=solid)
    def leg(index, root, hind, near):
        colour=FUR if near else FUR_SHADE
        light=FUR_LIGHT if near else K.shade(FUR_SHADE,1.15)
        pitch0=angles[index]
        joint,ankle,foot=Q.articulated(root,feet[index],(13.8,15.8) if hind else (14.5,17.),(4.8,9.) if hind else (1.,5.),1 if hind else -1,pitch0)
        # Hind thigh is broad and tapers to the distinct rear hock. Foreleg
        # has a long, slim radius with a slight carpal bend, not a bent tube.
        widths=(6.7,3.4,1.75,1.9) if hind else (4.9,2.65,1.8,1.9)
        f.poly(Q.sweep([root,joint,ankle,foot],widths),colour)
        if near:
            f.ink(Q.path([root,add(root,(-2,4)),add(joint,(-1,-3)),joint]),1.15,FUR_SHADE)
            f.ink([add(ankle,(.7,0)),add(foot,(.6,-1.5))],1.1,light)
        def P(points):return [add(foot,rotate_point(p,pitch0)) for p in points]
        paw=Q.path([(-3,-2),(-2.8,-4),(1.5,-4),(3,-2.7),(6,-2.5),(7,.1),(5.2,1.7),(2,2),(-1.2,2),(-3,1.5),(-4,.5),(-3.6,-.8),(-3,-2)])
        f.poly(P(paw),colour)
        for x in (2.8,4.8):f.ink(P([(x,-.4),(x+.4,1.5)]),.65,FUR_DARK)
        if near:f.ink(P([(5.1,1.1),(6.4,1.2)]),.65,light)
    leg(0,B((42,58)),True,False);leg(1,B((72,57)),False,False)
    # Bushy tail droops below the rump. Its changing curve is attached to
    # the hip and tapered rather than a string of blunt segments.
    tr=B((30,49))
    def T(pts):return [add(tr,rotate_point((p[0]*.85,p[1]*.88),tail)) for p in pts]
    tail_path=[(1,-3),(-5,-5),(-10,0),(-14,7),(-19,12),(-21,19),(-24,27),(-19,24),(-12,21),(-10,15),(-7,9),(-2,5),(3,5),(4,2),(3,-1),(1,-3)]
    f.poly(T(Q.path(tail_path)),FUR_SHADE)
    f.poly(T(Q.path([(-2,1),(-8,2),(-12,8),(-16,14),(-19,19),(-21,22),(-24,27),(-17,22),(-12,19),(-9,12),(-6,6),(-4,4),(-2,1)])),FUR,body=False)
    # Long loin, tucked abdomen and heavy furry neck with irregular tufts.
    body([(27,48),(36,43),(49,46),(62,44),(68,41),(72,38),(80,40),(87,40),(90,49),(86,59),(84,65),(78,70),(71,68),(61,60),(54,61),(48,65),(39,68),(30,66),(26,58),(24,54),(25,50),(27,48)],FUR)
    body([(29,50),(42,44),(56,49),(67,45),(71,43),(74,40),(79,40),(85,42),(87,44),(86,47),(76,45),(72,50),(66,51),(53,55),(47,50),(29,50)],FUR_DARK,False)
    body([(28,61),(38,67),(43,62),(51,60),(61,56),(65,58),(73,63),(78,66),(82,63),(85,59),(82,68),(77,71),(71,68),(60,60),(55,62),(48,65),(38,68),(31,66),(28,61)],FUR_LIGHT,False)
    body([(28,52),(30,47),(38,47),(41,50),(38,53),(33,57),(29,60),(27,58),(26,55),(28,52)],K.shade(FUR,1.15),False)
    if hackle:
        f.poly([B(p) for p in [(55,46),(61,40-4*hackle),(64,43),(68,37-3*hackle),(71,41),(76,35-4*hackle),(81,42),(74,47)]],FUR_DARK)
    leg(2,B((35,56)),True,True);leg(3,B((78,55)),False,True)
    # Neck and head articulate together about the shoulder; jaw rotates
    # separately about the cheek. No polygon fills the open mouth.
    anchor=B((83,47));hp=S.Pen(f,(0,0),pitch,anchor)
    Q.paint(hp,[(-12,-6),(-5,-12),(3,-14),(9,-10),(12,-6),(9,1),(7,7),(4,13),(-3,18),(-10,17),(-6,12),(-12,13),(-10,7),(-15,9),(-15,-1),(-12,-6)],FUR)
    Q.paint(hp,[(-6,-7),(-6,-11),(-4,-12),(0,-11),(4,-8),(7,-2),(6,5),(3,12),(-4,15),(-8,14),(-3,6),(-8,4),(-6,-7)],FUR_LIGHT,False)
    # swept ear pair, with an inner triangular fur rim
    for off,col in ((4,FUR_SHADE),(-3,FUR)):
        pivot=hp.at(off,-9)
        ep=S.Pen(f,(0,0),pitch+ear,pivot)
        Q.paint(ep,[(-3,2),(-6,-4),(-5,-9),(-2,-12),(1,-9),(4,-5),(5,1),(3,4),(-1,4),(-3,2)],col)
        Q.paint(ep,[(-2,0),(-4,-5),(-3,-7),(-2,-8),(0,-6),(2,-4),(2,0),(1,2),(-1,2),(-2,0)],FUR_DARK,False)
    jaw_p=hp.at(7,-.5);jp=S.Pen(f,(0,0),pitch+36*jaw,jaw_p)
    Q.paint(jp,[(-3,0),(1,-1),(10,-.3),(20,-.5),(21,.5),(20,2.5),(18,3),(11,5),(4,6),(-1,5),(-4,3),(-4,1),(-3,0)],FUR_LIGHT)
    if jaw>.18:
        for x in (8,14):jp.poly([(x,0),(x+1.7,0),(x+.8,-2.4)],(244,238,220,255))
    Q.paint(hp,[(-1,-10),(4,-14),(12,-13),(16,-8),(19,-5),(23,-5),(28,-5),(32,-5),(33,-1),(31,1),(25,2),(18,2),(12,4),(4,6),(-1,3),(-4,0),(-4,-7),(-2,-10),(-1,-10)],FUR)
    Q.paint(hp,[(9,-2),(15,-4),(20,-2),(27,-3),(30,-3),(32,-1),(31,1),(24,2),(17,2),(12,4),(8,5),(5,4),(6,1),(7,-.5),(8,-1),(9,-2)],FUR_LIGHT,False)
    hp.ellipse(31,-3,2.8,2.3,NOSE)
    hp.ink([(12,2),(22,1.5),(30,1.1)],.7,FUR_DARK)
    if jaw>.18:hp.poly([(23,1),(25,1),(23.5,5)],(248,241,225,255))
    if eye=='shut':hp.ink([(9,-6),(13,-5)],1.1,NOSE)
    else:
        hp.poly([(8,-7),(14,-6.4),(12.4,-4),(9,-4.6)],NOSE,body=False)
        hp.ellipse(11.5,-5.5,1.65,1.25 if eye!='wide' else 1.5,EYE,body=False)
        hp.dot(12,-5.5,.65,NOSE)
        hp.ink([(7.5,-8),(11,-7.4),(14,-6.8)],1.0,FUR_DARK)
    hp.ink([(4,1),(2,5),(-1,6)],.8,FUR_SHADE)
    if anim=='notice' and i in (1,2):H.alarm_mark(f,100,15)
    return f.finish(outline=(35,38,52,255),width=1.05,fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
