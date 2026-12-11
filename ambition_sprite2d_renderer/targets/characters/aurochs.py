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

TARGET_NAME = "aurochs"
FRAME_SIZE = (192, 160)
ROWS = [row for row in K.ENEMY_ROWS if row[0] not in ("windup", "attack_side")]
ROWS.append(("attack_side", 20, 100))
DRIVE_FRAMES = (0, 1, 2, 3, 4, 4, 4, 4, 5, 5, 5, 5)
GROUND = 154.0

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, "Aurochs", "crescent", "Quadruped", "Large", "Heavy", "Walk", ["ox", "horns", "charge"],
    "The wild ox of the History dimension's Fertile Crescent, before anyone tamed it: a huge black bull with long "
    "ivory horns. It lowers its horns and paws the ground, then charges and tosses its horns up.",
)
ACTOR_METADATA["animation_bindings"]["action.melee.primary"] = {
    "animation": "attack_side",
    "events": [
        {"t": 9 / 20, "event": "hitbox_active_start", "source": "aurochs.horns"},
        {"t": 11 / 20, "event": "hitbox_active_end", "source": "aurochs.horns"},
    ],
}

COAT = (58, 40, 34, 255)
COAT_LIGHT = (100, 70, 54, 255)
COAT_SHADE = (44, 30, 27, 255)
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
    if anim == "attack_side":
        if i < 8:
            anim, i, n = "windup", i % 4, 4
        else:
            anim, i, n = "drive", DRIVE_FRAMES[i - 8], 6
    t=K.phase(i,n,anim in K.LOOPS);c=math.tau*t
    f=K.Frame(FRAME_SIZE)
    hip=(58.,100.); sh=(117.,94.)
    pitch=0.; tail=0.; snort=0.; fade=1.; eye='open'
    head_shift=(0.,0.)
    feet=[(66,149),(108,149),(48,149),(128,149)]
    angles=[0.]*4
    if anim=='idle':
        sh=add(sh,(0,1.1*math.sin(c)));pitch=8+4*math.sin(c-.5);tail=7*math.sin(c-1.5);eye='shut' if i==4 else 'open'
    elif anim=='walk':
        # Slow four-beat walk: left hind, left front, right hind, right
        # front. Keep three hooves on the ground through the walk cycle.
        hip=[(58,99),(59,100),(60,101),(59,100),(58,99),(59,100),(60,101),(59,100)][i]
        sh=[(117,94),(119,93),(118,96),(117,95),(116,94),(119,93),(118,96),(117,95)][i]
        feet=[[(77,149),(111,149),(37,143),(133,149)],
              [(72,149),(107,149),(52,149),(128,149)],
              [(67,149),(102,149),(65,149),(126,141)],
              [(62,149),(98,149),(59,149),(140,149)],
              [(59,141),(94,149),(54,149),(135,149)],
              [(77,149),(89,149),(49,149),(130,149)],
              [(72,149),(103,141),(44,149),(125,149)],
              [(68,149),(118,149),(39,149),(120,149)]][i]
        angles=[[0,0,-24,0],[0,0,0,0],[0,0,0,-25],[0,0,0,0],[-24,0,0,0],[0,0,0,0],[0,-25,0,0],[0,0,0,0]][i]
        pitch=[6,9,14,9,6,9,14,9][i];tail=8*math.sin(c-.7)
    elif anim=='notice':
        pitch=[8,-9,-20,-10][i];sh=add(sh,(0,-[0,1,3,2][i]));tail=-15;snort=[0,.4,.8,.3][i];eye='wide'
    elif anim=='windup':
        # Rear legs load under the pelvis; far forehoof braces while the
        # near one lifts, curls and scrapes back. The neck reaches down.
        hip=[(54,102),(52,104),(51,104),(54,102)][i]
        sh=[(112,102),(110,104),(110,105),(112,103)][i]
        pitch=[27,31,33,27][i];head_shift=(-2,4);tail=18;eye='narrow';snort=.45+.25*math.sin(c)
        feet=[(65,149),(119,149),(43,149),[(137,149),(142,136),(116,138),(108,149)][i]]
        angles[3]=[0,-26,-44,0][i]
    elif anim=='drive':
        # A drive from the rear hooves, shoulder surge with head low, then
        # toss against a planted foreleg and visibly compress on recovery.
        hip=[(54,102),(58,95),(66,93),(68,96),(64,105),(58,100)][i]
        sh=[(112,103),(119,99),(125,97),(125,90),(121,105),(117,94)][i]
        feet=[[(65,149),(119,149),(43,149),(108,149)],
              [(53,149),(132,132),(36,149),(146,139)],
              [(45,141),(138,143),(47,149),(151,149)],
              [(64,141),(132,149),(55,149),(146,149)],
              [(74,149),(120,141),(57,149),(134,149)],
              [(66,149),(108,149),(48,149),(128,149)]][i]
        angles=[[0,0,0,0],[0,-35,16,-24],[18,-15,0,0],[15,0,0,0],[0,-25,0,0],[0,0,0,0]][i]
        pitch=[29,27,17,-29,-9,8][i];head_shift=[(-2,4),(0,4),(-4,2),(0,-3),(0,2),(0,0)][i];tail=[18,27,31,24,12,0][i];snort=[.6,.8,.65,.25,.05,0][i];eye='narrow'
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-5*k,1*k));sh=add(sh,(-7*k,2*k));pitch=-25*k;tail=18;eye='shut';head_shift=(-2*k,0)
    elif anim=='death':
        u=min(1.,t*1.3);hip=add(hip,(-2*u,25*u));sh=add(sh,(-5*u,21*u));pitch=10*u;eye='shut';tail=-75*u;fade=1-max(0.,t-.72)/.28
        feet=[(66+13*u,149),(108+20*u,149),(48-12*u,149),(128+13*u,149)];angles=[-24*u,-24*u,-30*u,-28*u]
    def B(p):
        x,y=p;a=(x-58)/59
        return (x+(hip[0]-58)*(1-a)+(sh[0]-117)*a,y+(hip[1]-100)*(1-a)+(sh[1]-94)*a)
    def body(points,col,solid=True):f.poly([B(p) for p in Q.path(points)],col,body=solid)
    def leg(j,root,hind,near):
        a=angles[j];col=COAT if near else COAT_SHADE
        knee,ankle,foot=Q.articulated(root,feet[j],(20.,21.) if hind else (21.5,24.),(5.,11.) if hind else (2.,8.),1 if hind else -1,a)
        widths=(11.3,5.8,2.9,3.8) if hind else (14.0,7.0,3.5,4.)
        f.poly(Q.sweep([root,knee,ankle,foot],widths),col)
        if near:
            f.ink(Q.path([root,add(root,(-4,7)),add(knee,(-3,-5)),knee]),1.6,COAT_SHADE)
            f.ink([add(ankle,(1.3,1)),add(foot,(1.,-3))],1.3,COAT_LIGHT)
        def P(pts):return [add(foot,rotate_point(p,a)) for p in pts]
        f.poly(P(Q.path([(-4,-3),(-3,-5),(1,-5),(4,-3),(6,-2),(7,1),(6,3),(3,3),(-2,3),(-5,3),(-6,2),(-5,-1),(-4,-3)])),HOOF)
        f.ink(P([(1,-1),(2,3)]),1.05,COAT_LIGHT if near else COAT_SHADE)
        if near:f.ink(P([(-4,1),(-1,1),(0,1)]),.8,COAT_LIGHT)
    leg(0,B((62,100)),True,False);leg(1,B((110,98)),False,False)
    tr=B((42,83));tp=S.Pen(f,(0,0),tail,tr)
    # Slender muscular tail and dark, tapered tuft.
    Q.paint(tp,[(1,-2),(-7,-3),(-9,6),(-8,14),(-7,23),(-11,33),(-13,37),(-16,42),(-14,49),(-12,52),(-7,49),(-4,45),(-5,40),(-6,35),(-3,26),(-3,15),(-2,7),(4,3),(1,-2)],COAT)
    Q.paint(tp,[(-13,36),(-18,42),(-17,46),(-14,52),(-10,50),(-7,48),(-6,44),(-5,41),(-8,38),(-13,36)],COAT_SHADE,False)
    # Front-loaded wild bull: thick withers transition continuously into
    # the neck and deep brisket; the flank rises toward a compact pelvis.
    body([(39,77),(44,66),(57,66),(72,69),(85,69),(98,59),(108,49),(116,43),(128,46),(136,54),(147,62),(150,74),(147,90),(151,103),(141,116),(133,120),(115,124),(102,120),(88,116),(73,112),(61,115),(54,117),(44,111),(34,105),(31,87),(32,82),(36,79),(39,77)],COAT)
    body([(39,80),(43,72),(55,69),(65,73),(69,77),(70,85),(62,92),(54,99),(50,104),(45,111),(38,108),(34,102),(33,89),(35,83),(37,81),(39,80)],K.shade(COAT,1.12),False)
    body([(39,104),(49,113),(59,110),(72,111),(88,114),(97,115),(108,113),(115,103),(127,99),(140,91),(147,86),(149,101),(141,115),(132,120),(115,124),(102,120),(88,116),(71,112),(61,115),(48,115),(42,111),(39,104)],COAT_SHADE,False)
    body([(87,73),(98,61),(112,45),(124,48),(135,51),(140,63),(140,73),(137,80),(129,81),(122,88),(118,96),(116,105),(111,113),(106,109),(104,97),(107,87),(101,79),(94,75),(87,73)],COAT_LIGHT,False)
    f.ink([B(p) for p in Q.path([(40,75),(53,65),(70,74),(85,68),(99,60),(110,45),(124,48)])],1.8,STRIPE)
    leg(2,B((55,100)),True,True);leg(3,B((123,96)),False,True)
    anchor=add(B((133,77)),head_shift);hp=S.Pen(f,(0,0),pitch,anchor)
    # Horns taper along a swept curve. Far horn sits behind the skull;
    # both remain attached to their own brow locations during the toss.
    def horn(pen,near):
        col=HORN if near else HORN_SHADE
        Q.paint(pen,[(0,3),(-5,-1),(-3,-6),(1,-8),(9,-11),(16,-8),(23,-12),(29,-16),(34,-21),(36,-29),(38,-18),(33,-8),(27,-4),(19,2),(7,6),(0,3)],col)
        Q.paint(pen,[(31,-15),(34,-19),(35,-23),(36,-29),(38,-20),(35,-13),(33,-8),(33,-12),(31,-13),(31,-15)],HORN_TIP,False)
        pen.ink(Q.path([(4,-3),(10,-5),(18,-4),(27,-10)]),1.1,HORN_SHADE if near else COAT_LIGHT)
    horn(S.Pen(f,(0,0),pitch-32,hp.at(6,-14)),False)
    # A broad muscular neck stays fixed at the shoulder end. The hanging
    # dewlap follows the turning head but does not rotate the whole hump.
    a=B((119,51));b=B((127,115))
    f.poly(Q.path([a,B((133,49)),hp.at(-9,-17),hp.at(4,-13),hp.at(14,-10),hp.at(15,2),hp.at(17,10),hp.at(17,22),hp.at(11,30),hp.at(1,34),hp.at(-6,31),B((139,114)),b,B((113,113)),B((108,96)),B((114,82)),B((111,71)),B((111,59)),a]),COAT)
    Q.paint(hp,[(-14,5),(-9,9),(-3,14),(4,18),(10,17),(15,15),(17,18),(15,27),(9,32),(1,34),(-6,31),(-9,21),(-11,17),(-14,14),(-15,9),(-14,5)],COAT_SHADE,False)
    # Ear attached behind the brow with a dark inner fold.
    Q.paint(hp,[(0,-5),(-4,-9),(-12,-10),(-16,-5),(-17,1),(-9,3),(-3,0),(0,-1),(1,-3),(0,-5)],COAT_LIGHT)
    Q.paint(hp,[(-4,-4),(-8,-7),(-13,-7),(-14,-4),(-11,-1),(-7,-1),(-4,-4)],COAT_SHADE,False)
    Q.paint(hp,[(3,-12),(10,-17),(18,-11),(22,-5),(25,3),(26,10),(29,14),(34,18),(32,24),(27,26),(18,26),(11,23),(7,18),(3,11),(0,2),(3,-12)],COAT)
    Q.paint(hp,[(18,10),(23,9),(28,12),(30,15),(34,18),(32,24),(27,26),(18,26),(14,21),(15,17),(16,13),(17,11),(18,10)],MUZZLE,False)
    Q.paint(hp,[(17,10),(20,11),(22,14),(22,16),(20,18),(18,18),(16,16),(16,14),(16,11),(17,10)],K.shade(MUZZLE,.83),False)
    hp.ellipse(28,16,2.8,1.85,NOSTRIL,body=False)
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
