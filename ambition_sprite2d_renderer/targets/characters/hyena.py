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
from ...authoring.rig import add, rotate_point, smooth_track

TARGET_NAME = "hyena"
FRAME_SIZE = (128, 96)
BITE_FRAMES = 14
BITE_CONTACT = (6, 7)
BITE_KEYS = (0, 4, 5, 6, 7, 9, 13)
ROWS = [('attack_side', BITE_FRAMES, 70) if row == 'attack_side' else (row, count, ms)
        for row, count, ms in K.ENEMY_ROWS if row != 'windup']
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
MUZZLE = (89, 65, 49, 255)
NOSE = (30, 22, 20, 255)
EYE = (232, 176, 60, 255)
TOOTH = (250, 244, 228, 255)


def _render_frame(anim: str, i: int, n: int, *, sample_attack: bool = False):
    t=K.phase(i,n,anim in K.LOOPS); c=math.tau*t
    f=K.Frame(FRAME_SIZE)
    hip=(37.,61.); sh=(75.,48.)
    jaw=.16; pitch=0.; ear=0.; tail=0.; mane=0.; fade=1.; eye='open'
    arch=0.; head_shift=(0.,0.)
    feet=[(43,88),(70,88),(31,88),(83,88)]
    angles=[0.]*4
    if anim=='idle':
        sh=add(sh,(1.2*math.sin(c),.9*math.sin(c*2)))
        jaw=.20+.32*max(0,math.sin(c*2));pitch=-4+6*math.sin(c*2);ear=5*math.sin(c)
        head_shift=(-1.,1.4*math.sin(c*2)); tail=3*math.sin(c-1.)
    elif anim=='walk':
        # Loping with a long load on the leading shoulder. The shorter rear
        # limbs take quick, staggered steps rather than matching the front.
        hip=[(37,61),(39,59),(40,60),(37,63),(36,62),(39,59),(40,61),(36,63)][i]
        sh=[(75,47),(77,45),(79,49),(76,52),(73,50),(77,45),(79,48),(75,52)][i]
        arch=[0,-1,1,2,0,-1,1,2][i]
        feet=[[(49,88),(61,88),(27,83),(93,80)],
              [(42,88),(66,78),(34,79),(94,88)],
              [(35,88),(78,75),(43,88),(88,88)],
              [(29,82),(88,82),(43,88),(77,88)],
              [(34,77),(91,88),(37,88),(66,86)],
              [(43,83),(81,88),(28,84),(74,77)],
              [(48,88),(72,88),(35,79),(88,75)],
              [(48,88),(63,88),(42,88),(94,81)]][i]
        angles=[[0,0,13,-17],[0,-20,-15,0],[0,-22,0,0],[18,-9,0,0],
                [-12,0,0,18],[-8,0,20,-18],[0,0,-14,-20],[0,0,0,-10]][i]
        pitch=[-4,-2,8,13,4,-4,6,12][i]; head_shift=[(0,-1),(0,-2),(1,1),(1,3),(0,1),(0,-2),(1,1),(1,2)][i];tail=8*math.sin(c-1.2);jaw=.25
    elif anim=='notice':
        pitch=[-4,-14,-19,-8][i];sh=add(sh,(0,-[0,2,4,2][i]));jaw=[.18,.5,.65,.35][i];ear=-7;eye='wide';tail=-15
    elif anim=='attack_side':
        def track(values):
            return smooth_track(i,list(zip(BITE_KEYS,values)))
        def points(values):
            return tuple(track(axis) for axis in zip(*values))
        hip=points([hip,(34,64),(37,62),(42,59),(43,61),(40,63),hip])
        sh=points([sh,(68,52),(76,48),(80,50),(80,55),(76,54),sh])
        foot_poses=[feet,[(44,88),(69,88),(30,88),(86,88)],
                  [(38,88),(83,78),(25,88),(92,79)],[(33,88),(89,78),(28,88),(98,88)],
                  [(40,81),(89,88),(33,87),(98,88)],[(46,88),(76,83),(36,88),(88,88)],feet]
        feet=[points(values) for values in zip(*foot_poses)]
        angles=[track(values) for values in zip(*[(0,0,0,0),(0,0,0,0),(0,-20,0,-18),
                                                 (0,-22,0,0),(14,0,11,0),(0,-11,0,0),(0,0,0,0)])]
        arch=track([0,-1,-1,1,3,1,0])
        head_shift=points([(0,0),(-5,-2),(-1,-2),(2,1),(2,3),(0,2),(0,0)])
        pitch=track([0,-10,-13,4,13,9,0])
        jaw=track([.16,.78,1,.43,.03,.12,.16])
        tail=track([0,-13,-18,-21,-6,8,0])
        mane=track([0,1,1,.8,.6,.25,0])
        ear=track([0,20,24,24,19,8,0])
        eye='narrow' if i<10 else 'open'
    elif anim=='hit':
        k=math.sin(math.pi*(i+1)/(n+1));hip=add(hip,(-4*k,1*k));sh=add(sh,(-6*k,2*k));pitch=-20*k;ear=28;jaw=.48;eye='shut';head_shift=(-3*k,-1*k)
    elif anim=='death':
        u=min(1,t*1.4);hip=add(hip,(-1*u,12*u));sh=add(sh,(-3*u,16*u));feet=[(43+9*u,88),(66+15*u,88),(31-9*u,88),(84+13*u,88)];angles=[-12*u,-25*u,-18*u,-20*u];pitch=10*u;ear=28;jaw=.22;eye='shut';fade=1-max(0,t-.72)/.28;tail=-21*u

    def B(p):
        x,y=p;a=(x-37)/38
        return (x+(hip[0]-37)*(1-a)+(sh[0]-75)*a,y+(hip[1]-61)*(1-a)+(sh[1]-48)*a+arch*math.sin(math.pi*max(0,min(1,a))))
    head=add(B((84,48)),head_shift)
    hp=S.Pen(f,(0,0),pitch,head)
    jp=S.Pen(f,(0,0),pitch+37*jaw,hp.at(7,1))
    if sample_attack:
        return [hp.at(11,-7),hp.at(25,-5),hp.at(29,-1),
                hp.at(28,4),jp.at(19,4),jp.at(9,7),hp.at(9,8)]
    def body(pts,col,solid=True):f.poly([B(p) for p in Q.path(pts)],col,body=solid)
    def leg(j,root,hind,near):
        col=COAT if near else COAT_SHADE
        a=angles[j]
        knee,ankle,foot=Q.articulated(root,feet[j],(11.5,12.) if hind else (16.5,18.5),(3.5,7.) if hind else (1.5,4.5),1 if hind else -1,a)
        # Sloping shoulders and barrel-like forearm; short, narrow rear hock.
        widths=(5.6,3.1,1.7,2.0) if hind else (8.4,4.5,2.5,2.8)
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
    # Round small rump, steep back into thick withers, long sloping chest.
    # The belly is deeply tucked ahead of the small pelvis. The massive
    # shoulder continues into the proximal foreleg rather than floating.
    body([(26,60),(28,55),(33,54),(39,56),(47,55),(55,47),(62,39),(67,32),(76,32),(83,34),(90,37),(94,46),(93,55),(92,67),(86,73),(78,74),(71,73),(64,66),(57,64),(50,65),(45,69),(41,75),(32,73),(26,70),(23,65),(23,63),(25,61),(26,60)],COAT)
    body([(26,62),(31,65),(36,65),(43,63),(50,60),(56,60),(63,62),(73,67),(81,63),(88,58),(91,58),(90,65),(86,73),(78,74),(72,73),(64,66),(57,64),(50,66),(42,74),(32,73),(26,69),(26,62)],COAT_LIGHT,False)
    body([(28,58),(33,55),(39,56),(43,59),(42,63),(37,67),(33,70),(28,70),(25,65),(25,62),(26,60),(27,59),(28,58)],COAT_SHADE,False)
    # Broad, irregular mane anchored to the neck. A few directional tufts
    # interrupt its crest, not dozens of separate triangles.
    body([(35,55),(43,52),(48,52),(54,47),(58,43),(60,37),(63,35),(63,31-2*mane),(66,33),(70,28-3*mane),(71,31),(74,29-2*mane),(77,31),(81,30),(83,33),(87,34),(91,39),(93,45),(90,50),(84,44),(80,42),(74,43),(69,43),(64,45),(55,48),(45,54),(39,55),(35,55)],MANE)
    for x,y,rx,ry in [(33,60,1.8,1.5),(38,64,1.5,2),(42,58,1.8,1.4),(47,60,2,1.8),(51,55,1.4,1.9),(54,63,1.8,1.4),(60,56,2.2,1.6),(64,50,1.4,1.9),(66,61,1.8,1.6),(69,48,2.3,1.6),(73,56,1.9,2.1),(80,49,1.8,2.1),(80,62,2.0,1.5),(87,58,1.6,2.1),(74,65,1.4,1.2),(36,69,1.4,1.1),(46,68,1.3,1.5)]:
        f.ellipse(*B((x,y)),rx,ry,SPOT,body=False)
    leg(2,B((34,62)),True,True);leg(3,B((80,54)),False,True)
    # The neck is a thick, forward-projecting wedge. The head sits lower
    # than the top of the mane, not perched on the withers like the wolf.
    a=B((73,34));b=B((85,69))
    f.poly(Q.path([a,B((84,31)),hp.at(-5,-13),hp.at(2,-11),hp.at(9,-8),hp.at(12,2),hp.at(8,9),hp.at(3,16),B((91,69)),b,B((76,74)),B((69,66)),B((69,58)),B((68,48)),B((70,40)),a]),COAT)
    Q.paint(hp,[(-12,1),(-8,-1),(-2,5),(4,7),(1,11),(-5,15),(-9,16),(-12,12),(-13,6),(-12,1)],COAT_LIGHT,False)
    for offset,col in ((4,COAT_SHADE),(-3,COAT)):
        ep=S.Pen(f,(0,0),pitch+ear,hp.at(offset,-9))
        Q.paint(ep,[(-4,2),(-8,-3),(-7,-11),(-1,-12),(5,-12),(7,-6),(6,-1),(4,3),(-1,4),(-4,2)],col)
        Q.paint(ep,[(-2,1),(-5,-2),(-4,-7),(-1,-8),(2,-8),(3,-4),(2,0),(1,2),(-1,2),(-2,1)],MUZZLE,False)
    Q.paint(jp,[(-4,0),(1,-1),(9,-1),(17,-1),(20,0),(21,2),(19,4),(12,7),(4,8),(-2,5),(-5,3),(-5,1),(-4,0)],COAT_SHADE)
    Q.paint(jp,[(8,0),(13,-1),(17,-1),(19,0),(21,1),(20,3),(18,4),(14,5),(11,5),(8,4),(7,3),(7,1),(8,0)],MUZZLE,False)
    if jaw>.36:
        for x in (8,12,16):jp.poly([(x,0),(x+1.8,0),(x+.8,-2.4)],TOOTH)
    Q.paint(hp,[(-5,-8),(0,-15),(9,-15),(14,-10),(16,-5),(21,-5),(25,-5),(28,-4),(29,1),(26,5),(21,7),(16,6),(12,9),(6,9),(-1,8),(-6,4),(-7,-2),(-7,-5),(-5,-8)],COAT)
    Q.paint(hp,[(13,-6),(18,-5),(22,-5),(25,-5),(29,-4),(29,1),(26,5),(22,7),(17,6),(13,7),(10,4),(10,-3),(13,-6)],MUZZLE,False)
    hp.ellipse(26.8,-1.5,3.0,2.6,NOSE)
    hp.ink(Q.path([(17,-3),(20,-4),(23,-3),(24,-2)]),.85,COAT_SHADE)
    hp.ink([(14,5),(20,5),(25,4)],.75,NOSE)
    if jaw>.36:
        for x in (18,22,25):hp.poly([(x,5),(x+1.8,5),(x+.8,8.4 if x==22 else 7.1)],TOOTH)
    hp.ellipse(1,0,1.4,1.1,SPOT,body=False);hp.ellipse(4,3,1.1,1.3,SPOT,body=False)
    if eye=='shut':hp.ink([(7,-6),(12,-5)],1.1,NOSE)
    else:
        hp.poly([(6,-7),(13,-6),(11.8,-3),(8,-4)],NOSE,body=False)
        hp.ellipse(10,-5.2,1.6,1.2 if eye!='wide' else 1.6,EYE,body=False);hp.dot(10.5,-5.2,.75,NOSE)
        hp.ink([(5,-8),(9,-7.5),(13,-6.5)],1.1,SPOT)
    if anim=='notice' and i in (1,2):H.alarm_mark(f,99,15)
    return f.finish(outline=(48,35,28,255),width=1.05,fade=fade)


def render(out_dir: str | Path, **opts) -> List[Path]:
    frames=[{'poly':[]} for _ in range(BITE_FRAMES)]
    for i in BITE_CONTACT:
        frames[i]['poly']=_render_frame('attack_side',i,BITE_FRAMES,sample_attack=True)
    xs,ys=zip(*(point for frame in frames for point in frame['poly']))
    shape={'frames':frames,'poly':[(min(xs),min(ys)),(max(xs),min(ys)),
                                   (max(xs),max(ys)),(min(xs),max(ys))]}
    return K.render_target(TARGET_NAME,ROWS,_render_frame,FRAME_SIZE,ACTOR_METADATA,
                           out_dir,attack_hitboxes={'attack_side':shape},**opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
