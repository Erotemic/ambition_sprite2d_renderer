"""The Cave Lion: the great lion of the Ice Age, with no mane.

The lions that the painters of the caves drew had no manes: a big pale
cat, sandy grey, with faint stripes on its flanks and a long tail with a
dark tuft. A broad head with small round ears, a pale muzzle, whiskers and
amber eyes. It is longer and heavier than a lion of today.

It pounces. It walks with its head low and its shoulders rolling. When it
sees you it lifts its head and its ears go up. Its windup is the crouch of
a cat: belly to the ground, the hips up and wiggling, the tail tip
twitching. Its strike is the pounce: it leaps forward with its forepaws
out and its claws open, and lands. A hit makes it flinch and snarl; at its
death it rolls on its side.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_africa_kit as H

from . import _wild_cat_scene as V
from ._wild_cat_scene import at, segment, INK

TARGET_NAME = "cave_lion"
FRAME_SIZE = (192, 128)
ROWS = V.pounce_rows(80, 9)
GROUND = 120.0

ACTOR_METADATA = H.enemy_metadata(
    TARGET_NAME, "Cave Lion", "ice_age", "Quadruped", "Large", "Heavy", "Walk", ["lion", "cat", "beast", "pounce"],
    "The great maneless lion of the Ice Age in the History dimension, as the cave painters drew it: a big pale cat with "
    "faint stripes and a tufted tail. It crouches with its hips wiggling, then pounces with its claws out.",
)


COAT='#bd9868'; SHADE='#94734e'; LIGHT='#d7b787'; PALE='#e9d4af'; FUR='#8b694a'; TIP='#614837'
REST = V.Rest(
    centre=94., scale=.99, hind=(-30,-44),
    front=(27,-49), neck=(41,-56), feet=((-37,-2),(31,-2),(-27,0),(37,0)),
    fore_bones=(23,24), hind_bones=(23,18), hock=12,
    stride=13, lift=8, crouch=15,
    stretch=.12, fold=21, reach=27,
    air=1.45,
    phases=(0.5, 0.83, 0, 0.33),
)


def _body(c,p):
    # Long-legged, athletic Pleistocene lion with thick neck fur rather
    # than a modern male lion's circular mane. Higher belly and long flank.
    d='M -46 -48 C -47 -59 -36 -65 -23 -61 C -9 -57 1 -57 12 -63 C 20 -68 32 -69 43 -61 L 48 -54 L 52 -50 L 47 -44 L 51 -40 L 43 -34 L 42 -29 Q 31 -20 17 -25 Q 6 -31 -5 -35 Q -20 -30 -34 -32 C -43 -33 -46 -39 -46 -48Z'
    c.path(d,COAT,INK,1.5)
    with c.clip(d):
        c.path('M -48 -36 Q -32 -30 -18 -37 Q -4 -39 7 -33 Q 29 -28 47 -41 L 54 -20 H -50Z',PALE)
        c.path('M -44 -53 Q -34 -63 -23 -57 Q -5 -53 13 -59 Q 27 -68 40 -60 L 32 -55 Q 13 -52 5 -45 Q -17 -51 -30 -48Z',LIGHT)
        c.path('M 16 -60 Q 31 -65 42 -57 L 48 -53 L 41 -51 L 48 -45 L 40 -42 L 43 -37 Q 35 -27 22 -27 L 14 -30 Q 30 -43 16 -60Z',FUR)
        c.path('M -46 -46 Q -33 -57 -22 -48 Q -17 -40 -22 -33 Q -40 -31 -46 -46Z',SHADE)
        # Subtle broken flank markings, not tiger-like uniform stripes.
        for d0 in ['M -27 -59 Q -24 -51 -29 -47 L -27 -42 Q -34 -47 -31 -53Z','M -12 -56 Q -8 -50 -12 -44 L -10 -41 Q -17 -44 -15 -51Z','M 4 -58 Q 5 -51 1 -47 L 4 -42 Q -3 -47 0 -54Z']:
            c.path(d0,'#b7976e')
    c.line('M -36 -50 Q -24 -52 -21 -41',SHADE,1)
    c.line('M 17 -57 Q 29 -48 26 -38',TIP,1.05)


def _leg(c,fore,near,root,joint,end,foot,claw,paw_angle=0.):
    # Long weight-bearing limbs, lean lower legs and strong shoulders.
    # The lion's taper is more pronounced than the tiger's or jaguar's.
    q=V.LimbAxes(root,joint,end,foot,fore,paw_angle)
    u,l,k,a,f,h=q.u,q.l,q.k,q.a,q.f,q.h
    col=COAT if near else '#947656'; sh=SHADE if near else '#6f543c'
    if fore:
        d=(f'M {u(-.44,-6)} C {u(-.25,-12)} {u(.17,-12)} {u(.52,-8.7)} '
           f'Q {u(.83,-5.5)} {k(-5.6)} C {l(.28,-5.3)} {l(.67,-3.6)} {a(-4.1)} '
           f'Q {f(-5,-5)} {f(-6,-2)} Q {f(-5,0)} {f(-1,0)} L {f(8,0)} '
           f'Q {f(12,-.5)} {f(10,-4)} Q {f(7,-7)} {a(4.3)} '
           f'C {l(.72,4.0)} {l(.32,4.9)} {k(5.8)} Q {u(.55,9.3)} {u(.20,12)} '
           f'Q {u(-.43,12)} {u(-.44,-6)}Z')
    else:
        d=(f'M {u(-.37,-7)} C {u(-.52,-15)} {u(.13,-16)} {u(.51,-10.3)} '
           f'Q {u(.89,-7)} {k(-6.0)} C {l(.30,-6.7)} {l(.72,-4.7)} {a(-4.3)} '
           f'Q {h(.4,-3.8)} {f(-5,-4)} Q {f(-7,0)} {f(-1,0)} L {f(8,0)} '
           f'Q {f(12,-.5)} {f(10,-4)} Q {f(7,-8)} {h(.68,3.8)} Q {h(.26,4.0)} {a(4.3)} '
           f'C {l(.64,5)} {l(.24,5.8)} {k(6.6)} Q {u(.55,11)} {u(.13,14)} Q {u(-.5,13)} {u(-.37,-7)}Z')
    c.path(d,col,INK,1.35)
    with c.clip(d):
        c.path(f'M {u(-.41,-8)} Q {u(.16,-14)} {u(.72,-8)} Q {k(-3)} {l(.67,-3.0)} Q {a(-2.5)} {f(-3,-4)} L {f(-7,-1)} L {l(.6,-9)} L {u(-.45,-18)}Z',sh)
        if near:
            c.path(f'M {u(-.3,1)} Q {u(.19,10)} {u(.6,5.4)} Q {k(2)} {l(.66,2)} L {a(1)} Q {l(.28,0)} {k(-1)} Q {u(.38,2)} {u(-.3,1)}Z',LIGHT)
            c.path(f'M {f(-4,-4)} Q {f(3,-5)} {f(11,-4)} L {f(12,2)} L {f(-7,2)}Z',PALE)
    if near:c.line(f'M {u(-.19,-9)} Q {u(.22,-12)} {u(.65,-7)}',SHADE,1.1)
    c.line(f'M {f(3,-3)} L {f(4,-.5)} M {f(7,-3)} L {f(8,-.5)}',sh,.85)
    if claw:c.path(f'M {f(8,-3)} L {f(14,-2)} L {f(11,0)}Z','#f8edd4',INK,.55)


def _head(c,p):
    # Long sloping lion forehead and a heavy square muzzle; a short shaggy
    # cheek and neck ruff, not a modern male lion's mane.
    with c.group('scale(.92 .93)'):
        ear=-16*max(0.,-p.ears)
        with c.group(f"translate(-3 -13) rotate({ear}) scale(0.680 0.640)"):
            c.path('M -6 4 Q -11 -3 -6 -10 Q 1 -13 6 -7 L 5 3Z',SHADE,INK,1.2)
            c.path('M -4 1 Q -6 -7 -1 -8 L 3 -4Z',TIP)
        with at(c,(-5,6),p.jaw*46):
            c.path('M -10 -2 Q 2 1 12 0 L 29 0 Q 30 5 22 8 Q 10 12 -5 9 L -10 5Z',PALE,INK,1.2)
            c.path('M -4 4 Q 7 9 22 5 Q 12 12 -3 9Z','#c5aa82')
            if p.jaw>.15:c.path('M 19 0 L 22 -5 L 24 0Z','#fff1d9',INK,.55)
        d='M -22 -7 L -17 -12 Q -10 -20 -1 -19 Q 9 -20 15 -13 Q 20 -9 21 -6 L 28 -5 Q 32 -4 31 0 L 28 6 Q 24 9 16 8 Q 8 13 0 13 L -3 17 L -7 13 L -16 15 L -13 11 L -23 12 L -19 6 L -26 4Z'
        c.path(d,COAT,INK,1.5)
        with c.clip(d):
            c.path('M -22 2 L -13 -3 L -9 1 L -3 -1 Q 4 6 15 1 L 33 4 L 32 20 H -27Z',PALE)
            c.path('M -20 -9 Q -11 -19 0 -17 Q 12 -16 17 -11 Q 8 -13 1 -8 L -7 -10 L -15 -4Z',LIGHT)
            c.path('M -25 1 L -18 -3 L -13 3 L -9 1 L -10 7 L -4 9 L -10 14 L -16 16 L -13 11 L -24 12Z',FUR)
            c.path('M -19 -7 Q -13 -11 -7 -6 L -11 2Z',SHADE)
        with c.group(f"translate(-14 -12) rotate({ear}) scale(0.790 0.750)"):
            c.path('M -7 5 C -11 1 -10 -7 -6 -10 Q -1 -14 5 -9 Q 8 -5 6 2Z',COAT,INK,1.2)
            c.path('M -5 1 Q -8 -7 -3 -9 Q 2 -10 3 -5 L 1 1Z',TIP)
            c.path('M -4 -1 Q -3 -7 0 -6 L 1 -2Z',PALE)
        c.path('M 8 -1 Q 14 -7 23 -6 Q 30 -6 30 0 Q 30 5 24 7 Q 15 9 8 5Z',PALE)
        c.path('M 24 -6 Q 29 -7 32 -3 L 30 0 L 26 2 L 22 -1 L 21 -4Z','#513a31',INK,.7)
        c.path('M 24 -5 L 29 -5 L 27 -3Z','#a27e65')
        c.line('M 27 2 L 27 5 Q 21 7 15 5',INK,.85)
        if p.jaw>.1:c.path('M 22 5 L 26 5 Q 25 11 21 13 Q 22 9 22 5Z','#fff4df',INK,.6)
        c.path('M -1 -9 Q 7 -14 16 -9 L 14 -3 Q 6 0 0 -5Z',PALE)
        if p.eyes=='shut':c.line('M 1 -7 Q 7 -4 14 -7',INK,1.4)
        else:
            brow=-14 if p.eyes=='wide' else -10 if p.eyes=='narrow' else -12
            c.path(f'M 1 -7 Q 8 {brow} 16 -7 Q 12 -2 6 -4Z','#bda05b',INK,1.1)
            c.ellipse(11,-6.8,1.7,2.2,INK);c.ellipse(11.5,-7.8,.6,.6,'#fff3d6')
            c.path('M -1 -9 Q 7 -14 17 -8 L 16 -7 Q 7 -10 1 -6Z',FUR)
        for x,y in [(14,1),(17,3),(20,0),(22,3)]:c.ellipse(x,y,.6,.6,TIP)
        c.line('M 16 2 Q 5 0 -4 -3 M 17 4 Q 5 7 -3 5','#f6e7cf',.75)


def _tail(c,p):
    t=9*p.swish-8*p.tail_up+1.3*min(0.,p.tilt)-12*p.fold
    d=f'M -42 -56 C -57 -56 -60 -39 -65 {-28+t*.4} Q -70 {-17+t*.9} -74 {-20+t} L -76 {-16+t} Q -68 {-10+t*.9} -61 {-25+t*.4} C -55 -39 -53 -48 -41 -49Z'
    c.path(d,COAT,INK,1.35)
    with c.clip(d):
        c.line(f'M -44 -54 Q -55 -51 -61 {-32+t*.3}',LIGHT,.85)
    with at(c,(-74,-19+t),-20):
        c.path('M 1 -4 Q -4 -7 -7 -2 L -8 0 L -10 1 L -7 4 Q -3 7 2 4 L 5 0Z',TIP,INK,1.)
        c.path('M -7 1 Q -3 -2 1 -2 L -1 2Z',SHADE)

def _tune(p,anim,i,n):
    if anim=='walk':p.head=1.+p.head*.2
    if anim=='windup':p.tilt=5.


def _render_frame(anim,i,n):
    return V.render(FRAME_SIZE,GROUND,REST,_body,_head,_leg,_tail,*V.pounce_sample(anim,i,n),tune=_tune)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
