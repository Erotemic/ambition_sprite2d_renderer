"""The Clouded Leopard of the History dimension: the Formosan clouded leopard of Taiwan.

The clouded leopard (Neofelis nebulosa) lives in the forests of South and
Southeast Asia. Its island form, the Formosan clouded leopard, lived in the
mountain forests of Taiwan, the homeland of the Austronesian peoples; it is
now gone from the wild. It is a mid-sized cat with short strong legs and a
very long, thick tail with dark rings, which balances it in the trees. Its
grey-tan coat has large blotches, each with a dark edge and a darker middle:
the "clouds". It has dark stripes on its neck and spots on its head and
legs. For its size its upper canines are the longest of any cat alive.

It walks low and smooth, its long tail held low with the tip curled up.
When it sees you its ears go up and its tail goes still. Its windup is a
crouch: very low, the rump up, the tail tip twitching. Its strike is the
pounce: it leaps at you with its forepaws out and its jaws wide, and lands.
A hit makes it flatten its ears and snarl; at its death it lies down and
fades.

The frame is 224 by 128 px: the body box is 80 by 40 world units, and the
leopard faces right.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from . import _art_cast_kit as K

from . import _wild_cat_scene as V
from ._wild_cat_scene import at, segment, INK

TARGET_NAME = "clouded_leopard"
FRAME_SIZE = (224, 128)
ROWS = V.pounce_rows(55, 8)
GROUND = 121.0

ACTOR_METADATA = K.enemy_metadata(
    TARGET_NAME, "Clouded Leopard", "Quadruped", "Large", "Medium", "Walk", ["cat", "leopard", "pounce", "beast"],
    "The Formosan clouded leopard of the History dimension's Taiwan room: a grey-tan cat with large dark-edged blotches "
    "(the clouds), short strong legs, a very long thick ringed tail and long upper canines. It crouches very low with its "
    "tail tip twitching, then pounces at you with its forepaws out.",
)
ACTOR_METADATA["tags"] = ["enemy", "history", "taiwan"]


COAT='#bba887'; SHADE='#8c775f'; LIGHT='#d8c6a1'; BELLY='#ede2ca'; RIM='#443b34'; CLOUD='#82705b'
REST = V.Rest(
    centre=116., scale=.96, hind=(-27,-30),
    front=(27,-33), neck=(38,-38), feet=((-33,-2),(33,-2),(-25,0),(25,0)),
    fore_bones=(14,17), hind_bones=(15,13), hock=7,
    stride=9, lift=5, crouch=11,
    stretch=.08, fold=16, reach=26,
    air=1.1,
    phases=(0.5, 0.7, 0, 0.2),
)


def _body(c,p):
    # Arboreal cat: very low shoulders, compressed chest, small pelvis and
    # flexible long torso. Large cloud-shaped patches are individual curves.
    d='M -45 -30 C -47 -39 -37 -48 -26 -46 C -15 -47 -7 -42 6 -43 C 22 -46 34 -50 43 -43 Q 51 -34 44 -25 Q 36 -19 27 -17 C 14 -21 7 -21 -7 -19 C -20 -17 -33 -18 -41 -23Z'
    c.path(d,COAT,INK,1.45)
    with c.clip(d):
        c.path('M -45 -28 Q -32 -26 -22 -31 Q -8 -27 1 -24 Q 17 -23 29 -25 Q 40 -27 47 -35 L 53 -12 H -49Z',BELLY)
        c.path('M -45 -35 Q -35 -48 -23 -44 Q -4 -39 14 -44 Q 33 -50 43 -41 L 31 -38 Q 6 -34 -12 -37 Q -28 -42 -39 -33Z',LIGHT)
        clouds=[
          ('M -42 -41 C -36 -48 -30 -47 -25 -44 Q -21 -44 -22 -38 Q -20 -35 -27 -33 Q -32 -31 -35 -34 L -39 -33Z','M -36 -39 Q -30 -43 -26 -42 L -27 -37 Q -32 -34 -36 -36Z'),
          ('M -21 -45 Q -14 -47 -12 -44 Q -5 -46 -2 -41 L -4 -37 Q 0 -34 -7 -31 Q -13 -29 -15 -34 L -21 -35Z','M -17 -41 Q -10 -43 -6 -39 Q -5 -36 -10 -34 L -18 -36Z'),
          ('M 0 -41 C 7 -47 11 -45 16 -45 Q 24 -44 23 -40 L 19 -38 Q 22 -33 14 -32 Q 9 -30 5 -34Z','M 5 -40 Q 10 -43 16 -41 L 17 -37 Q 12 -34 6 -36Z'),
          ('M 23 -46 Q 35 -49 41 -42 Q 39 -36 34 -34 Q 25 -33 22 -38Z','M 27 -44 Q 34 -46 37 -41 Q 35 -37 29 -37 L 26 -40Z'),
          ('M -37 -31 Q -30 -35 -24 -31 L -21 -31 Q -15 -28 -16 -23 Q -23 -17 -29 -20 L -32 -22 L -35 -23Z','M -31 -29 Q -24 -31 -20 -27 Q -20 -23 -26 -22 L -31 -25Z'),
          ('M -13 -30 Q -7 -34 -2 -31 L 3 -32 Q 10 -27 9 -24 Q 8 -20 3 -20 L -3 -22 Q -7 -18 -11 -23Z','M -7 -28 Q -1 -30 4 -27 Q 6 -24 0 -22 L -7 -24Z'),
          ('M 12 -29 Q 20 -35 29 -30 Q 32 -24 27 -21 Q 19 -19 14 -23Z','M 16 -28 Q 22 -31 26 -27 L 25 -24 L 20 -23Z'),
        ]
        for edge,inside in clouds:
            c.path(edge,RIM);c.path(inside,CLOUD)
        c.path('M 36 -42 Q 37 -36 43 -29 L 41 -25 Q 34 -31 33 -39Z',RIM)
        c.path('M 42 -43 Q 44 -37 48 -32 L 46 -28 Q 40 -34 39 -39Z',RIM)
    c.line('M -36 -39 Q -27 -42 -22 -35',SHADE,.8)


def _leg(c,fore,near,root,joint,end,foot,claw,paw_angle=0.):
    # Short arboreal limbs and oversized flexible paws. The hock bends
    # deeply on the hind leg; long toe pads give the climber its footing.
    q=V.LimbAxes(root,joint,end,foot,fore,paw_angle)
    u,l,k,a,f,h=q.u,q.l,q.k,q.a,q.f,q.h
    col=COAT if near else '#8d7d66'; sh=SHADE if near else '#695a48'
    if fore:
        d=(f'M {u(-.42,-5)} C {u(-.22,-11)} {u(.38,-10)} {u(.72,-6.4)} '
           f'Q {k(-5.5)} {l(.21,-5.5)} Q {l(.67,-4.5)} {a(-4.4)} '
           f'Q {f(-7,-5)} {f(-7,-2)} Q {f(-6,0)} {f(-2,0)} L {f(10,0)} '
           f'Q {f(14,0)} {f(12,-4)} Q {f(8,-6.5)} {a(4.8)} '
           f'Q {l(.45,5.0)} {k(6)} Q {u(.36,10.1)} {u(-.12,10.4)} Q {u(-.52,4)} {u(-.42,-5)}Z')
    else:
        d=(f'M {u(-.36,-5)} C {u(-.46,-14)} {u(.16,-15)} {u(.60,-10)} '
           f'Q {u(.93,-6.6)} {k(-6)} Q {l(.51,-6.2)} {a(-4.7)} '
           f'Q {h(.45,-4.9)} {f(-7,-4)} Q {f(-8,0)} {f(-2,0)} L {f(10,0)} '
           f'Q {f(14,-.5)} {f(12,-4)} Q {f(7,-7)} {h(.55,4.7)} Q {h(.26,4.3)} {a(4.5)} '
           f'Q {l(.50,5.5)} {k(7)} Q {u(.44,13)} {u(.12,13.8)} Q {u(-.5,8)} {u(-.36,-5)}Z')
    c.path(d,col,INK,1.25)
    with c.clip(d):
        c.path(f'M {u(-.33,-8)} Q {u(.4,-13)} {k(-5)} Q {l(.65,-3.8)} {f(-4,-4)} L {f(-8,-1)} L {a(-8)} L {k(-10)}Z',sh)
        if near:
            with segment(c,root,joint):
                c.path('M -10 7 Q -2 -7 7 6 Q 11 20 5 35 Q -4 44 -9 29Z',RIM)
                c.path('M -6 11 Q 0 4 3 12 Q 5 21 1 29 L -5 29Z',CLOUD)
                c.path('M -7 53 Q -2 45 3 53 Q 6 59 2 69 Q -3 71 -6 63Z',RIM)
                c.ellipse(3,82,1.8,7,RIM)
            with segment(c,joint,end):
                for x,y,rx,ry in [(1,20,2.1,8),(-2,49,1.75,9),(2,77,1.65,6)]:c.ellipse(x,y,rx,ry,RIM)
        c.path(f'M {f(-7,-3)} Q {f(3,-5)} {f(13,-4)} L {f(14,2)} L {f(-9,2)}Z',BELLY if near else '#ac9b7c')
    if near:c.line(f'M {u(-.15,-7)} Q {u(.21,-11)} {u(.53,-7)}',SHADE,.9)
    c.line(f'M {f(3,-3.5)} L {f(4,-.5)} M {f(8,-3.5)} L {f(9,-.5)}',sh,.8)
    if claw:c.path(f'M {f(10,-3)} L {f(16,-2)} L {f(13,0)}Z',BELLY,INK,.55)


def _head(c,p):
    # Flat, long skull and proportionately large canines; almond eyes, small
    # rounded ears and broken dark cheek bands. Lower than the other cats.
    with c.group('scale(.90 .92)'):
        ear=-18*max(0.,-p.ears)
        with c.group(f"translate(-5 -10) rotate({ear}) scale(0.632 0.608)"):
            c.path('M -5 4 Q -10 -4 -5 -10 Q 1 -13 6 -6 L 4 3Z',SHADE,INK,1.1)
            c.path('M -4 -1 Q -5 -7 0 -8 L 3 -3Z',RIM)
        with at(c,(-6,5),p.jaw*44):
            c.path('M -7 -2 Q 5 1 14 -1 L 29 0 Q 31 3 25 7 Q 12 10 -2 8 L -7 4Z',BELLY,INK,1.15)
            if p.jaw>.16:c.path('M 19 0 L 22 -4 L 24 0Z','#fff4dc',INK,.55)
        d='M -22 -3 C -24 -13 -15 -18 -5 -17 C 5 -18 14 -13 19 -9 L 22 -5 Q 28 -5 30 -2 L 29 3 Q 26 7 18 6 L 10 6 Q 3 10 -7 10 C -16 10 -21 5 -22 -3Z'
        c.path(d,COAT,INK,1.45)
        with c.clip(d):
            c.path('M -22 -9 Q -11 -18 0 -15 Q 13 -14 19 -8 L 10 -10 Q -1 -12 -9 -7Z',LIGHT)
            c.path('M -22 0 Q -12 -3 -6 0 Q 6 7 17 1 L 32 3 L 30 12 H -24Z',BELLY)
            c.path('M -23 -7 Q -16 -11 -8 -8 L -11 -5 Q -17 -5 -23 -3Z',RIM)
            c.path('M -23 -1 Q -15 -3 -8 1 L -11 3 Q -18 1 -23 3Z',RIM)
            c.path('M -20 5 Q -14 3 -5 7 L -8 11 Q -15 11 -20 8Z',RIM)
        with c.group(f"translate(-14 -10) rotate({ear}) scale(0.735 0.712)"):
            c.path('M -6 5 C -10 1 -10 -7 -5 -10 Q 1 -13 5 -8 Q 8 -4 4 3Z',COAT,INK,1.2)
            c.path('M -5 0 Q -7 -7 -2 -8 Q 3 -9 3 -4 L 0 1Z',RIM)
            c.path('M -3 -2 L -1 -6 L 1 -4Z',BELLY)
        c.path('M 8 -1 Q 14 -5 22 -4 Q 29 -3 29 1 Q 28 5 20 6 Q 12 8 7 4Z',BELLY)
        c.path('M 23 -5 Q 28 -6 31 -2 L 29 1 L 25 2 L 21 -2Z','#674a43',INK,.7)
        c.line('M 26 2 L 26 4 Q 21 6 14 4',RIM,.9)
        c.path('M 20 4 Q 23 3 25 5 Q 25 11 20 15 Q 21 9 20 4Z','#f9edcf',INK,.75)
        c.path('M -1 -8 Q 7 -12 17 -8 L 13 -3 Q 5 0 1 -4Z',BELLY)
        if p.eyes=='shut':c.line('M 1 -7 Q 7 -4 14 -7',RIM,1.4)
        else:
            brow=-13 if p.eyes=='wide' else -9 if p.eyes=='narrow' else -11
            c.path(f'M 0 -7 Q 8 {brow} 16 -7 Q 11 -3 5 -4Z','#a9b77c',RIM,1.1)
            c.ellipse(10.5,-6.7,1.65,2.05,RIM);c.ellipse(11.2,-7.6,.55,.6,'#f5ecd1')
            c.path('M -2 -9 Q 6 -13 17 -8 L 16 -7 Q 7 -10 0 -6Z',RIM)
        for x,y,rx,ry in [(-6,-12,1.4,1.4),(1,-14,1.65,1.05),(6,-12,1.4,1.15),(-5,-4,1.35,1.4),(1,0,1.25,1.0)]:c.ellipse(x,y,rx,ry,RIM)
        for x,y in [(13,0),(16,2),(19,1)]:c.ellipse(x,y,.55,.55,RIM)
        c.line('M 16 2 Q 6 1 -3 -1 M 16 4 Q 6 7 -3 5','#f7edd6',.65)


def _tail(c,p):
    # Exceptional tail length and thickness; the taper is modest.
    t=8*p.swish-8*p.tail_up+1.3*min(0.,p.tilt)
    d=f'M -39 -43 C -56 -48 -72 {-27+t*.4} -85 {-25+t*.6} C -94 {-21+t*.9} -99 {-31+t} -96 {-42+t} Q -97 {-48+t} -102 {-47+t} Q -108 {-41+t} -104 {-30+t} C -101 {-17+t*.9} -94 {-11+t*.8} -83 {-14+t*.6} C -67 {-15+t*.4} -53 -36 -38 -32Z'
    c.path(d,COAT,INK,1.35)
    with c.clip(d):
        center=f'M -39 -38 C -57 -43 -69 {-21+t*.4} -83 {-20+t*.6} C -96 {-17+t*.9} -104 {-30+t} -99 {-44+t}'
        c.dash(center,RIM,16.,'5 7.5 4 8.2')
        c.path(f'M -109 {-50+t} L -93 {-50+t} L -94 {-39+t} Q -101 {-34+t} -107 {-39+t}Z',RIM)
        c.line(f'M -43 -40 C -56 -42 -68 {-25+t*.4} -79 {-24+t*.6}',LIGHT,1.)

def _tune(p,anim,i,n):
    if anim=='walk':p.head=1.;p.tail_up=.07
    if anim=='windup':p.head=2.;p.tilt=0.
    if anim=='attack_side':p.air*=1.2


def _render_frame(anim,i,n):
    return V.render(FRAME_SIZE,GROUND,REST,_body,_head,_leg,_tail,*V.pounce_sample(anim,i,n),tune=_tune)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
