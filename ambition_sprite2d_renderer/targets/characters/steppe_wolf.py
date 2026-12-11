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

TARGET_NAME = "steppe_wolf"
FRAME_SIZE = (128, 96)
ROWS = [row for row in K.ENEMY_ROWS if row[0] not in ("windup", "attack_side")]
ROWS.append(("attack_side", 14, 60))
LUNGE_FRAMES = (1, 2, 3, 3, 4, 4, 5, 5)
GROUND = 92.0

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Steppe Wolf", "Quadruped", "Standard", "Medium", "Walk", ["history", "steppe", "wolf", "beast"],
    "The blue-grey wolf of the Mongol founding story, on the Steppe of the History dimension. It lopes fast, crouches "
    "with its hackles up, and lunges with its jaws open.",
)
ACTOR_METADATA["animation_bindings"]["action.melee.primary"] = {
    "animation": "attack_side",
    "events": [
        {"t": 6 / 14, "event": "hitbox_active_start", "source": "steppe_wolf.jaws"},
        {"t": 8 / 14, "event": "hitbox_active_end", "source": "steppe_wolf.jaws"},
    ],
}

FUR = (128, 144, 172, 255)
FUR_SHADE = (88, 100, 132, 255)
FUR_DARK = (62, 68, 94, 255)
FUR_LIGHT = (208, 214, 226, 255)
EYE = (246, 184, 56, 255)
NOSE = (34, 30, 38, 255)


def _render_frame(anim: str, i: int, n: int):
    if anim == "attack_side":
        if i < 6:
            anim, i, n = "windup", min(i, 3), 4
        else:
            anim, i, n = "lunge", LUNGE_FRAMES[i - 6], 6
    t = K.phase(i, n, anim in K.LOOPS)
    c = math.tau*t
    f = K.Frame(FRAME_SIZE)
    # A wolf carries its ribcage ahead of a narrow, elastic loin. Animate
    # the pelvis, withers, lumbar arch and head as separate landmarks.
    hip=(37.,54.); sh=(76.,51.)
    pitch=jaw=ear=tail=hackle=arch=0.; fade=1.; eye='open'
    head_shift=(0.,0.)
    feet=[(40,89),(70,89),(29,89),(83,89)]
    angles=[0.]*4
    if anim=='idle':
        sh=add(sh,(0,.9*math.sin(c))); arch=.6*math.sin(c)
        pitch=-4+3*math.sin(c+.4);tail=4+5*math.sin(c-1.);ear=-5*math.sin(c*2)
        eye='shut' if i==4 else 'open'
    elif anim=='walk':
        # Eight stride drawings: opposite diagonal contacts, then the
        # gathering and extension of the loin. Each foot has its own track.
        hip=[(38,54),(39,50),(36,49),(33,53),(36,55),(39,51),(36,50),(33,54)][i]
        sh=[(77,51),(79,49),(77,51),(73,54),(77,52),(79,49),(76,50),(73,53)][i]
        arch=[0,-1,-3,-4,0,-1,-3,-4][i]
        feet=[[(50,89),(66,89),(22,83),(91,78)],
              [(43,89),(59,89),(28,74),(96,81)],
              [(33,89),(67,77),(39,78),(92,89)],
              [(27,82),(82,80),(49,89),(83,89)],
              [(23,76),(91,89),(48,89),(67,89)],
              [(29,78),(85,89),(39,89),(61,82)],
              [(40,83),(75,89),(29,89),(72,76)],
              [(49,89),(68,89),(23,86),(83,77)]][i]
        angles=[[0,0,25,-18],[0,0,-19,-8],[0,-24,-20,0],[23,-16,0,0],
                [-23,0,0,0],[-15,0,0,18],[-10,0,0,-24],[0,0,20,-20]][i]
        pitch=[-1,1,6,3,-2,1,6,2][i];tail=[-7,-12,-8,2,-6,-12,-9,2][i];jaw=.08
    elif anim=='notice':
        pitch=[-4,-14,-22,-12][i];ear=-9;tail=-12
        sh=add(sh,(0,-[0,2,3,1][i]));head_shift=(0,-1);eye='wide'
    elif anim=='windup':
        hip=[(34,60),(33,61),(32,62),(33,60)][i]
        sh=[(69,59),(67,60),(66,61),(68,60)][i]
        feet=[(43,89),(76,89),(22,89),(89,89)]
        arch=-5;head_shift=(3,2);pitch=9;jaw=.46+.10*math.sin(c);ear=29;tail=-7;hackle=1;eye='narrow'
    elif anim=='lunge':
        # Loaded hocks, toe-off, flying extension, front-paw catch,
        # compressed landing, and neutral stance. Rear feet are behind
        # the pelvis at takeoff, not both hanging under the chest.
        hip=[(33,61),(35,49),(39,42),(43,47),(42,60),(37,54)][i]
        sh=[(68,60),(77,48),(81,43),(80,51),(77,62),(76,51)][i]
        arch=[-5,-1,3,1,-4,0][i]
        feet=[[(43,89),(76,89),(22,89),(89,89)],
              [(26,83),(99,63),(15,88),(109,63)],
              [(18,61),(110,56),(12,67),(116,62)],
              [(34,68),(95,82),(27,75),(98,89)],
              [(49,89),(79,89),(36,85),(93,89)],
              [(40,89),(70,89),(29,89),(83,89)]][i]
        angles=[[0,0,0,0],[30,-35,40,-27],[24,-23,27,-24],[20,5,28,0],
                [0,0,15,0],[0,0,0,0]][i]
        pitch=[9,-7,-6,10,15,-4][i];jaw=[.48,.95,1.,.02,.12,0][i]
        head_shift=[(3,2),(2,-1),(1,-1),(2,0),(0,1),(0,0)][i]
        tail=[-7,-27,-37,-16,3,4][i];ear=27;hackle=.7;eye='narrow'
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-3*k,2*k));sh=add(sh,(-7*k,3*k))
        arch=-2*k;pitch=-20*k;jaw=.32;ear=32;tail=-4;eye='shut';head_shift=(-2*k,0)
    elif anim=='death':
        u=min(1.,t*1.4);hip=add(hip,(-3*u,17*u));sh=add(sh,(-2*u,19*u))
        feet=[(40+8*u,89),(70+13*u,89),(29-8*u,89),(83+12*u,89)]
        angles=[-12*u,-20*u,-18*u,-20*u];pitch=21*u;jaw=.2;ear=28;tail=9*u;eye='shut';fade=1-max(0,t-.72)/.28

    # Body-local rest drawing coordinates map between the two spine landmarks.
    def B(p):
        x,y=p; a=(x-37)/39
        return (x+(hip[0]-37)*(1-a)+(sh[0]-76)*a,
                y+(hip[1]-54)*(1-a)+(sh[1]-51)*a+arch*math.sin(math.pi*max(0,min(1,a))))
    def body(points,color,solid=True):
        f.poly([B(p) for p in Q.path(points)],color,body=solid)
    def leg(index, root, hind, near):
        colour=FUR if near else FUR_SHADE
        light=FUR_LIGHT if near else K.shade(FUR_SHADE,1.15)
        pitch0=angles[index]
        joint,ankle,foot=Q.articulated(root,feet[index],(15.,16.) if hind else (14.,18.5),(4.,8.) if hind else (1.,5.),1 if hind else -1,pitch0)
        # Hind thigh is broad and tapers to the distinct rear hock. Foreleg
        # has a long, slim radius with a slight carpal bend, not a bent tube.
        widths=(7.4,3.0,1.5,1.8) if hind else (5.8,2.3,1.55,1.85)
        f.poly(Q.sweep([root,joint,ankle,foot],widths),colour)
        if near:
            f.ink(Q.path([root,add(root,(-2,4)),add(joint,(-1,-3)),joint]),1.15,FUR_SHADE)
            f.ink([add(ankle,(.7,0)),add(foot,(.6,-1.5))],1.1,light)
        def P(points):return [add(foot,rotate_point(p,pitch0)) for p in points]
        paw=Q.path([(-3,-2),(-2.8,-4),(1.5,-4),(3,-2.7),(6,-2.5),(7,.1),(5.2,1.7),(2,2),(-1.2,2),(-3,1.5),(-4,.5),(-3.6,-.8),(-3,-2)])
        f.poly(P(paw),colour)
        for x in (2.8,4.8):f.ink(P([(x,-.4),(x+.4,1.5)]),.65,FUR_DARK)
        if near:f.ink(P([(5.1,1.1),(6.4,1.2)]),.65,light)
    leg(0,B((40,54)),True,False);leg(1,B((73,55)),False,False)
    # Bushy tail droops below the rump. Its changing curve is attached to
    # the hip and tapered rather than a string of blunt segments.
    tr=B((30,46))
    def T(pts):return [add(tr,rotate_point((p[0]*(.61 if anim=="death" else .71),p[1]*(.60 if anim=="death" else .72)),tail)) for p in pts]
    f.poly(T(Q.path([(2,-3),(-4,-5),(-9,-2),(-13,5),(-18,9),(-21,14),(-22,19),(-25,25),(-26,28),(-29,31),(-23,30),(-17,27),(-13,22),(-8,13),(-7,7),(-1,4),(4,4),(5,0),(2,-3)])),FUR_SHADE)
    f.poly(T(Q.path([(-1,0),(-7,1),(-13,6),(-16,13),(-20,19),(-22,25),(-26,29),(-18,24),(-13,20),(-9,12),(-6,5),(-4,2),(-1,0)])),FUR,body=False)
    # The brisket is deep; the lumbar waist sharply tucks into a rounded
    # pelvis. Broad color masses describe fur flow rather than patchwork.
    body([(27,49),(29,43),(36,41),(44,43),(55,44),(62,44),(69,39),(74,34),(84,35),(89,39),(92,47),(89,56),(85,63),(81,69),(74,72),(68,66),(63,61),(59,57),(54,58),(47,62),(42,67),(35,67),(29,64),(25,58),(26,53),(26,51),(26,50),(27,49)],FUR)
    body([(28,49),(31,43),(38,43),(45,45),(55,47),(62,45),(69,41),(75,35),(83,36),(88,39),(89,42),(86,47),(79,44),(74,48),(70,52),(61,52),(55,50),(46,52),(38,48),(33,49),(28,49),(28,49)],FUR_DARK,False)
    body([(28,59),(35,65),(40,63),(46,60),(54,55),(59,54),(64,60),(72,63),(77,65),(83,58),(87,58),(86,65),(80,71),(74,72),(68,66),(60,58),(56,60),(47,63),(42,67),(34,68),(28,65),(28,59)],FUR_LIGHT,False)
    body([(28,51),(30,46),(36,45),(41,49),(45,53),(39,54),(34,60),(31,63),(27,60),(26,56),(27,53),(27,52),(28,51)],K.shade(FUR,1.12),False)
    if hackle:
        f.poly([B(p) for p in [(55,46),(61,40-4*hackle),(64,43),(68,37-3*hackle),(71,41),(76,35-4*hackle),(81,42),(74,47)]],FUR_DARK)
    leg(2,B((34,54)),True,True);leg(3,B((79,55)),False,True)
    # Neck and head articulate together about the shoulder; jaw rotates
    # separately about the cheek. No polygon fills the open mouth.
    anchor=add(B((82,43)),head_shift);hp=S.Pen(f,(0,0),pitch,anchor)
    # Ruff bridges the deforming shoulder and separately rotating skull.
    # Its points at the throat follow the head; the withers stay attached.
    a=B((70,38));b=B((84,60));d=hp.at(4,7)
    f.poly(Q.path([a,B((76,33)),hp.at(-7,-13),hp.at(1,-11),hp.at(7,-7),hp.at(9,0),d,hp.at(-2,10),B((87,60)),b,B((77,70)),B((68,58)),B((69,52)),B((68,46)),B((69,42)),a]),FUR)
    Q.paint(hp,[(-9,-4),(-5,-7),(-2,-7),(2,-4),(5,1),(4,7),(-1,10),(-3,13),(-8,14),(-11,14),(-8,8),(-10,5),(-9,-4)],FUR_LIGHT,False)
    # swept ear pair, with an inner triangular fur rim
    for off,col in ((4,FUR_SHADE),(-3,FUR)):
        pivot=hp.at(off,-9)
        ep=S.Pen(f,(0,0),pitch+ear,pivot)
        Q.paint(ep,[(-3,2),(-6,-4),(-5,-10),(-4,-13),(1,-10),(5,-6),(5,1),(3,4),(-1,4),(-3,2)],col)
        Q.paint(ep,[(-2,0),(-4,-5),(-3,-8),(-3,-9.5),(0,-7),(2,-4),(2,0),(1,2),(-1,2),(-2,0)],FUR_DARK,False)
    jaw_p=hp.at(7,-.5);jp=S.Pen(f,(0,0),pitch+36*jaw,jaw_p)
    Q.paint(jp,[(-3,0),(1,-1),(10,-.3),(20,-.5),(21,.5),(20,2.5),(18,3),(11,5),(4,6),(-1,5),(-4,3),(-4,1),(-3,0)],FUR_LIGHT)
    if jaw>.18:
        for x in (8,14):jp.poly([(x,0),(x+1.7,0),(x+.8,-2.4)],(244,238,220,255))
    Q.paint(hp,[(-1,-10),(4,-14),(11,-14),(15,-9),(17,-6),(22,-5),(26,-5),(30,-5),(33,-4),(33,-1),(31,2),(26,2),(19,3),(12,6),(5,7),(-1,4),(-5,0),(-4,-7),(-1,-10)],FUR)
    Q.paint(hp,[(9,-2),(15,-4),(20,-2),(27,-3),(30,-3),(32,-1),(31,1),(24,2),(17,2),(12,4),(8,5),(5,4),(6,1),(7,-.5),(8,-1),(9,-2)],FUR_LIGHT,False)
    hp.ellipse(31,-3,2.8,2.3,NOSE)
    hp.ink(Q.path([(12,4),(18,3),(25,2),(30,1.5)]),.7,FUR_DARK)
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
