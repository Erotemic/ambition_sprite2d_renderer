"""The Hyena: a spotted hyena of the savanna of the Cradle, laughing.

A sandy hyena with dark spots, a back that slopes down from high shoulders
to low hips, a short bristly mane along its neck and back, a heavy neck, a
big head with a dark muzzle, round ears and a short tail with a black tip.
Its mouth is open in a grin, and it laughs: "hee hee hee".

It is fast. Its walk is a rocking lope, head low. When it sees you its ears
go up and it giggles. Its windup is a crouch, the mane up and the jaws
wide; its strike is a lunge and a bite. A hit makes it yelp; at its death
it falls on its side.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_africa_kit as H
from . import _stage_kit as S
from . import _quadruped_contours as Q
from ...authoring.rig import add, rotate_point
from ...authoring.surface_gait import sample_step

TARGET_NAME = "hyena"
FRAME_SIZE = (128, 96)
ROWS = K.ENEMY_ROWS
GROUND = 91.0

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, "Hyena", "cradle", "Quadruped", "Standard", "Medium", "Walk", ["hyena", "beast", "laugh"],
    "A spotted hyena of the savanna of the Cradle in the History dimension: sandy, spotted, with a sloping back and a "
    "grin. It lopes fast and laughs; it crouches with its mane up, then lunges and bites.",
)

COAT = (204, 170, 112, 255)
COAT_SHADE = (160, 126, 80, 255)
COAT_LIGHT = (232, 212, 166, 255)
SPOT = (92, 64, 42, 255)
MANE = (96, 70, 48, 255)
MUZZLE = (58, 42, 34, 255)
NOSE = (30, 22, 20, 255)
EYE = (232, 176, 60, 255)
TOOTH = (250, 244, 228, 255)


def _render_frame(anim: str, i: int, n: int):
    t=K.phase(i,n,anim in K.LOOPS); c=math.tau*t
    f=K.Frame(FRAME_SIZE)
    hip=(37.,61.); sh=(75.,48.)
    jaw=.14; pitch=0.; ear=0.; tail=0.; mane=0.; fade=1.; eye='open'
    feet=[(42,88),(70,88),(33,88),(81,88)]
    angles=[0.]*4
    if anim=='idle':
        sh=add(sh,(0,.7*math.sin(c*2)));jaw=.18+.20*max(0,math.sin(c*2));pitch=-4*math.sin(c*2);ear=4*math.sin(c)
    elif anim=='walk':
        # Long forelegs lead the rocking, sloping back; shorter hind legs
        # catch up. The head bobs opposite the loaded shoulder.
        hip=add(hip,(0,1.4*math.sin(c*2+.8)));sh=add(sh,(0,2.4*math.cos(c*2)))
        pitch=5*math.cos(c*2+1.1);tail=9*math.sin(c);jaw=.2
        for j,(offset,base) in enumerate(zip((.58,.10,.08,.60),feet)):
            x,lift,a=sample_step(t+offset,base[0],7.5 if not j%2 else 10.,6 if not j%2 else 8.)
            feet[j]=(x,88-lift);angles[j]=-2*a
    elif anim=='notice':
        pitch=[1,-11,-19,-10][i];sh=add(sh,(0,-[0,2,4,2][i]));jaw=[.18,.5,.65,.35][i];ear=-7;eye='wide';tail=-15
    elif anim=='windup':
        hip=(33,63);sh=(67,58+1.0*math.sin(c));feet=[(44,88),(77,88),(30,88),(85,88)]
        pitch=8;jaw=.7+.08*math.sin(c);mane=1;ear=18;tail=-16;eye='narrow'
    elif anim=='attack_side':
        # A low, shoulder-driven snapping rush, distinct from the wolf's
        # fully suspended leap. The rear paw pushes while the front catches.
        hip=[(33,63),(36,58),(42,55),(46,57),(42,63),(37,61)][i]
        sh=[(67,58),(75,48),(83,46),(82,51),(79,57),(75,48)][i]
        feet=[[(44,88),(77,88),(30,88),(85,88)],
              [(36,88),(94,78),(23,88),(92,72)],
              [(34,80),(100,75),(25,85),(106,77)],
              [(42,80),(90,88),(34,87),(96,88)],
              [(46,88),(76,84),(36,88),(88,88)],
              [(42,88),(70,88),(33,88),(81,88)]][i]
        angles=[[0,0,0,0],[-15,-18,-18,-22],[-16,-14,-20,-10],[-12,0,-10,0],[0,-12,0,0],[0,0,0,0]][i]
        pitch=[8,-6,-2,12,17,0][i];jaw=[.7,.95,1.,.03,.18,.14][i];tail=[-16,-20,-23,-3,13,0][i];mane=.8;ear=24;eye='narrow'
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-4*k,1*k));sh=add(sh,(-6*k,2*k));pitch=-20*k;ear=28;jaw=.48;eye='shut'
    elif anim=='death':
        u=min(1,t*1.4);hip=add(hip,(-1*u,12*u));sh=add(sh,(-3*u,16*u));feet=[(42+9*u,88),(70+15*u,88),(33-10*u,88),(81+13*u,88)];angles=[-22*u,-25*u,-18*u,-20*u];pitch=10*u;ear=28;jaw=.22;eye='shut';fade=1-max(0,t-.72)/.28

    def B(p):
        x,y=p;a=(x-37)/38
        return (x+(hip[0]-37)*(1-a)+(sh[0]-75)*a,y+(hip[1]-61)*(1-a)+(sh[1]-48)*a)
    def body(pts,col,solid=True):f.poly([B(p) for p in Q.path(pts)],col,body=solid)
    def leg(j,root,hind,near):
        col=COAT if near else COAT_SHADE
        a=angles[j]
        knee,ankle,foot=Q.articulated(root,feet[j],(11.5,12.) if hind else (16.,17.8),(3.5,7.) if hind else (1.5,4.5),1 if hind else -1,a)
        # Sloping shoulders and barrel-like forearm; short, narrow rear hock.
        widths=(5.8,3.4,1.8,2.2) if hind else (6.4,3.6,2.3,2.6)
        f.poly(Q.sweep([root,knee,ankle,foot],widths),col)
        if near:
            f.ink(Q.path([root,add(root,(-2,3)),add(knee,(-2,-3)),knee]),1.,COAT_SHADE)
            mid=((root[0]+knee[0])/2,(root[1]+knee[1])/2)
            f.ellipse(*mid,1.3,1.6,SPOT,body=False)
        def P(pts):return [add(foot,rotate_point(p,a)) for p in pts]
        f.poly(P(Q.path([(-4,-2),(-3,-4),(0,-4),(2,-3),(5,-3),(7,-1),(6,1),(5,2),(0,2),(-3,2),(-5,1),(-5,-1),(-4,-2)])),MUZZLE if near else SPOT)
        for x in (2,4.3):f.ink(P([(x,-.6),(x+.5,1.6)]),.75,NOSE)
    leg(0,B((41,63)),True,False);leg(1,B((70,56)),False,False)
    tr=B((29,55));tp=S.Pen(f,(0,0),tail,tr)
    Q.paint(tp,[(1,-2),(-5,-4),(-8,1),(-10,5),(-14,8),(-15,13),(-13,20),(-9,19),(-6,15),(-5,10),(-4,5),(0,4),(2,3),(3,1),(2,-1),(1,-2)],MANE)
    Q.paint(tp,[(1,-1),(-5,-2),(-7,1),(-9,5),(-10,7),(-9,8),(-6,8),(-3,4),(-1,4),(1,3),(3,1),(3,0),(1,-1)],COAT,False)
    # The high withers and falling back are the species' defining outline.
    body([(27,58),(34,54),(44,55),(51,51),(61,46),(66,38),(74,37),(82,37),(87,41),(88,49),(91,57),(85,66),(79,69),(71,72),(62,68),(57,67),(48,68),(42,75),(34,73),(28,71),(23,64),(27,58)],COAT)
    body([(28,61),(31,65),(35,66),(41,65),(46,64),(53,62),(57,61),(67,61),(75,65),(81,62),(80,68),(74,72),(69,69),(62,68),(58,66),(54,68),(43,74),(34,74),(30,71),(27,67),(26,64),(28,61)],COAT_LIGHT,False)
    body([(29,59),(33,55),(39,57),(42,61),(39,64),(34,69),(30,70),(27,65),(26,61),(29,59)],COAT_SHADE,False)
    # Irregular crest, rather than a row of identical disconnected triangles.
    body([(36,56),(42,51),(51,51),(54,47),(59,44),(61,39-3*mane),(64,38-3*mane),(64,34-3*mane),(70,37),(71,33-4*mane),(74,34),(75,30-3*mane),(79,35),(83,37),(87,41),(87,45),(79,42),(74,44),(68,45),(54,50),(45,54),(36,56)],MANE)
    for x,y,rx,ry in [(33,60,1.8,1.5),(38,64,1.5,2),(42,58,1.8,1.4),(47,60,2,1.8),(51,55,1.4,1.9),(54,63,1.8,1.4),(60,56,2.2,1.6),(64,50,1.4,1.9),(66,61,1.8,1.6),(71,47,2.0,1.4),(73,56,1.9,2.1),(79,51,1.5,1.8),(79,62,1.8,1.5),(36,69,1.4,1.1),(46,68,1.3,1.5)]:
        f.ellipse(*B((x,y)),rx,ry,SPOT,body=False)
    leg(2,B((34,62)),True,True);leg(3,B((77,54)),False,True)
    head=B((84,44));hp=S.Pen(f,(0,0),pitch,head)
    # Powerful neck and cheek, rounded ears; the muzzle is blunt, dark,
    # and much broader than the wolf's long narrow snout.
    Q.paint(hp,[(-14,-5),(-9,-9),(-5,-12),(2,-12),(9,-11),(10,-5),(10,3),(7,10),(2,14),(-8,19),(-13,14),(-13,6),(-14,-5)],COAT)
    Q.paint(hp,[(-12,1),(-8,-1),(-2,5),(4,7),(1,11),(-5,15),(-9,16),(-12,12),(-13,6),(-12,1)],COAT_LIGHT,False)
    for offset,col in ((4,COAT_SHADE),(-3,COAT)):
        ep=S.Pen(f,(0,0),pitch+ear,hp.at(offset,-9))
        Q.paint(ep,[(-4,2),(-8,-3),(-6,-10),(-1,-11),(4,-11),(6,-6),(5,-1),(4,3),(-1,4),(-4,2)],col)
        Q.paint(ep,[(-2,1),(-5,-2),(-4,-7),(-1,-8),(2,-8),(3,-4),(2,0),(1,2),(-1,2),(-2,1)],MUZZLE,False)
    jp=S.Pen(f,(0,0),pitch+37*jaw,hp.at(7,1))
    Q.paint(jp,[(-4,0),(1,-1),(9,-1),(17,-1),(20,0),(21,2),(19,4),(12,7),(4,8),(-2,5),(-5,3),(-5,1),(-4,0)],COAT_SHADE)
    Q.paint(jp,[(8,0),(13,-1),(17,-1),(19,0),(21,1),(20,3),(18,4),(14,5),(11,5),(8,4),(7,3),(7,1),(8,0)],MUZZLE,False)
    if jaw>.22:
        for x in (8,12,16):jp.poly([(x,0),(x+1.8,0),(x+.8,-2.4)],TOOTH)
    Q.paint(hp,[(-3,-10),(3,-15),(10,-13),(15,-8),(17,-4),(24,-5),(27,-3),(30,-1),(29,3),(26,4),(18,5),(14,7),(8,6),(1,8),(-4,4),(-5,-2),(-5,-5),(-4,-8),(-3,-10)],COAT)
    Q.paint(hp,[(13,-6),(18,-4),(22,-5),(27,-3),(30,-2),(29,2),(26,4),(21,4),(17,6),(13,6),(9,3),(10,-3),(13,-6)],MUZZLE,False)
    hp.ellipse(28,-2,2.8,2.1,NOSE)
    hp.ink([(14,4),(21,3),(26,3)],.75,NOSE)
    if jaw>.22:
        for x in (18,22,25):hp.poly([(x,3),(x+2,3),(x+.8,6.1 if x==22 else 5.1)],TOOTH)
    hp.ellipse(1,0,1.4,1.1,SPOT,body=False);hp.ellipse(4,3,1.1,1.3,SPOT,body=False)
    if eye=='shut':hp.ink([(7,-6),(12,-5)],1.1,NOSE)
    else:
        hp.poly([(6,-7),(13,-6),(11.8,-3),(8,-4)],NOSE,body=False)
        hp.ellipse(10,-5.2,1.6,1.2 if eye!='wide' else 1.6,EYE,body=False);hp.dot(10.5,-5.2,.75,NOSE)
        hp.ink([(5,-8),(9,-7.5),(13,-6.5)],1.1,SPOT)
    if anim=='notice' and i in (1,2):H.alarm_mark(f,99,15)
    return f.finish(outline=(48,35,28,255),width=1.05,fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
