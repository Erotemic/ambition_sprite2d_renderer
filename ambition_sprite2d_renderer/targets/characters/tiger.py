"""The Tiger: a Bengal tiger of the plains and the reed beds of South Asia.

A big orange cat with black stripes, a white belly, white cheeks and a
white chin, round ears with a white spot on the back of each, and a long
ringed tail with a black tip. Its eyes are amber.

It walks low and slow, the shoulders rolling. When it sees you its ears
go up and its tail stops. Its windup is a crouch: the belly near the
ground, the rear up, the tail lashing. Its strike is the pounce: it leaps
at you with its forepaws out and its claws open, and lands. A hit makes
it flatten its ears and snarl; at its death it lies down on its side.
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_asia_kit as A

from . import _wild_cat_scene as V
from ._wild_cat_scene import at, segment, INK

TARGET_NAME = "tiger"
FRAME_SIZE = (192, 128)
ROWS = V.pounce_rows(80, 10)
GROUND = 122.0

ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Tiger", "Quadruped", "Large", "Heavy", "Walk", ["tiger", "cat", "pounce", "beast"],
    "A Bengal tiger of the South Asia floor of the History dimension: orange with black stripes and a white chin. "
    "It stalks low, crouches with its tail lashing, and pounces with its forepaws out.",
    "south_asia",
)


ORANGE='#df8339'; RUST='#b56330'; LIGHT='#f5af60'; WHITE='#fff0da'; BLACK='#332a29'; FAR='#a56132'
REST = V.Rest(
    centre=95., scale=.96, hind=(-29,-43),
    front=(29,-46), neck=(43,-52), feet=((-35,-2),(38,-2),(-27,0),(27,0)),
    fore_bones=(21,24), hind_bones=(21,18), hock=11,
    stride=13, lift=8, crouch=16,
    stretch=.09, fold=24, reach=25,
    air=1.45,
    phases=(0.48, 0.77, 0, 0.25),
)


def _body(c,p):
    # Long, flexible back and heavy rib cage. Scapula peaks higher during the
    # stance, while the belly rises distinctly towards the hindquarters.
    roll=1.7*math.sin(2*math.pi*(p.walk or 0))
    d=f'M -47 -43 C -48 -54 -37 -63 -24 -60 C -12 -58 2 -55 14 -58 C 22 {-62-roll} 33 {-66-roll} 43 -59 C 52 -55 53 -43 47 -34 C 40 -24 27 -20 14 -23 C -1 -26 -11 -31 -22 -30 C -36 -26 -47 -32 -47 -43Z'
    c.path(d,ORANGE,INK,1.5)
    with c.clip(d):
        c.path('M -50 -34 C -28 -30 -22 -37 -4 -30 C 17 -25 35 -29 49 -40 L 55 -17 H -50Z',WHITE)
        c.path('M -48 -49 Q -32 -62 -16 -56 Q 3 -52 17 -57 Q 33 -65 45 -56 L 34 -50 Q 18 -53 6 -47 Q -15 -50 -32 -49Z',LIGHT)
        c.path('M 22 -55 Q 43 -58 47 -44 Q 44 -29 30 -23 L 18 -24 Q 35 -36 22 -55Z',RUST)
        # Each stripe is an authored tapered fork or hook, not a repeated bar.
        for d0 in [
            'M -48 -60 L -40 -60 Q -35 -46 -41 -39 L -35 -34 Q -46 -36 -48 -46Z',
            'M -35 -64 L -29 -63 Q -25 -54 -29 -48 L -23 -38 L -28 -41 Q -34 -49 -35 -64Z',
            'M -21 -62 L -14 -61 Q -12 -48 -18 -43 L -15 -35 Q -23 -40 -24 -47 L -29 -44 Q -24 -51 -21 -62Z',
            'M -8 -59 L -1 -60 Q 3 -48 -3 -43 L -1 -32 Q -9 -37 -9 -47 L -15 -42 Q -11 -49 -8 -59Z',
            'M 7 -61 L 14 -63 Q 20 -51 12 -44 Q 8 -38 12 -29 Q 4 -34 5 -45 L 0 -40 Q 1 -48 7 -61Z',
            'M 22 -65 L 29 -67 Q 33 -54 25 -49 Q 22 -42 28 -34 Q 18 -38 18 -46 L 13 -44 Q 18 -52 22 -65Z',
            'M 36 -66 L 42 -63 Q 48 -52 39 -44 L 43 -36 Q 34 -37 33 -44 Q 37 -52 36 -66Z',
            'M 52 -53 Q 43 -47 45 -42 L 52 -39Z',
            'M -38 -28 Q -33 -38 -27 -33 L -22 -27Z',
            'M 6 -23 Q 9 -31 15 -33 Q 20 -32 21 -23Z',
        ]:c.path(d0,BLACK)
    c.line('M 21 -51 Q 31 -45 29 -36',RUST,1.2)


def _leg(c,fore,near,root,joint,end,foot,claw,paw_angle=0.):
    # The tiger has a long upper arm, thick flexed shoulder, pronounced
    # wrist and broad white-toed paw. The hind thigh is deep and muscular.
    q=V.LimbAxes(root,joint,end,foot,fore,paw_angle)
    u,l,k,a,f,h=q.u,q.l,q.k,q.a,q.f,q.h
    col=ORANGE if near else FAR; dark=BLACK if near else '#674531'
    if fore:
        d=(f'M {u(-.50,-5)} C {u(-.25,-13)} {u(.16,-15)} {u(.54,-10)} '
           f'Q {u(.86,-6.9)} {k(-6.4)} C {l(.30,-6.0)} {l(.73,-4.5)} {a(-5.2)} '
           f'Q {f(-7,-5)} {f(-7,-2)} Q {f(-6,0)} {f(-2,0)} L {f(10,0)} '
           f'Q {f(15,-.5)} {f(13,-4)} Q {f(10,-8)} {a(5.7)} '
           f'C {l(.65,5.3)} {l(.21,6.3)} {k(7.1)} Q {u(.50,12)} {u(.15,14)} '
           f'C {u(-.12,15)} {u(-.52,8)} {u(-.50,-5)}Z')
    else:
        d=(f'M {u(-.33,-8)} C {u(-.5,-17)} {u(.11,-19)} {u(.48,-14)} '
           f'Q {u(.83,-8.1)} {k(-7.3)} C {l(.28,-7.5)} {l(.72,-6)} {a(-5.2)} '
           f'Q {h(.5,-4.8)} {f(-7,-4)} Q {f(-8,0)} {f(-2,0)} L {f(9,0)} '
           f'Q {f(14,-1)} {f(12,-4)} Q {f(9,-7)} {h(.7,5.2)} Q {h(.3,4.5)} {a(5.4)} '
           f'C {l(.7,6)} {l(.28,7)} {k(8.5)} Q {u(.55,14.5)} {u(.18,18)} '
           f'Q {u(-.5,16)} {u(-.33,-8)}Z')
    c.path(d,col,INK,1.45)
    with c.clip(d):
        c.path(f'M {u(-.5,-8)} Q {u(.2,-18)} {u(.77,-9)} Q {k(-4)} {l(.6,-4)} Q {a(-4)} {f(-5,-4)} L {f(-10,-1)} L {l(.4,-12)} L {u(-.4,-22)}Z',RUST if near else '#80522e')
        if near:
            c.path(f'M {u(-.22,5)} Q {u(.1,12)} {u(.47,9)} Q {k(4)} {l(.67,3)} L {a(1)} Q {l(.27,0)} {k(0)} Q {u(.38,2)} {u(-.22,5)}Z',LIGHT)
        with segment(c,root,joint):
            for stripe in (['M -16 12 Q -4 33 15 12 L 11 24 Q 0 42 -12 30Z','M -13 42 Q -3 57 13 40 L 10 55 Q -1 69 -9 57Z','M -8 72 Q -2 81 8 68 L 7 82 Q -2 90 -6 83Z'] if fore else ['M -19 0 Q -8 22 14 11 L 16 20 Q -6 31 -16 17Z','M -16 31 Q -3 49 12 30 L 12 44 Q -3 60 -12 47Z','M -9 61 Q -1 77 9 57 L 9 72 Q 0 86 -7 75Z']):c.path(stripe,dark)
        with segment(c,joint,end):
            for stripe in ['M -8 10 Q -1 21 8 8 L 8 22 Q -1 33 -7 24Z','M -7 44 Q 0 56 7 43 L 7 58 Q 0 66 -6 58Z','M -6 79 Q 0 86 6 77 L 6 90 Q 0 97 -6 91Z']:c.path(stripe,dark)
        if not fore:
            with segment(c,end,(foot[0],foot[1]-4)):
                c.path('M -6 32 Q 0 49 6 29 L 6 55 Q 0 66 -6 57Z',dark)
        c.path(f'M {f(-7,-4)} Q {f(2,-6)} {f(14,-5)} L {f(16,2)} L {f(-9,2)}Z',WHITE if near else '#b89369')
    if near:c.line(f'M {u(-.26,-8)} Q {u(.17,-12)} {u(.56,-8)}',RUST,1.05)
    c.line(f'M {f(3,-4)} L {f(4,-.6)} M {f(8,-4)} L {f(9,-.6)}',dark,.85)
    if claw:c.path(f'M {f(10,-3)} L {f(16,-2)} L {f(13,0)}Z',WHITE,INK,.55)


def _head(c,p):
    # Tiger: rounded tall brow, white supraorbital patches, cheek ruff,
    # broad whisker pads and strong tapered face stripes.
    with c.group('scale(.93 .94)'):
        ear=-20*max(0.,-p.ears)+5*max(0.,p.ears)
        with c.group(f"translate(0 -14) rotate({ear}) scale(0.680 0.640)"):
            c.path('M -6 4 C -11 -4 -8 -13 -2 -13 Q 7 -14 8 -5 L 5 4Z',RUST,INK,1.2)
            c.path('M -5 0 Q -7 -9 -1 -10 Q 3 -10 4 -6 L 2 0Z',BLACK)
            c.ellipse(0,-5,2.2,2.0,WHITE)
        with at(c,(-5,6),p.jaw*48):
            c.path('M -9 -2 Q 1 1 11 0 L 28 0 Q 29 5 20 9 Q 8 12 -5 9Z',WHITE,INK,1.2)
            c.path('M -2 5 Q 11 10 23 5 L 18 9 Q 6 12 -2 8Z','#dcc6a8')
            if p.jaw>.18:c.path('M 19 0 L 22 -5 L 24 0Z',WHITE,INK,.55)
        d='M -21 -4 Q -21 -16 -10 -20 Q 1 -23 10 -17 Q 16 -14 18 -7 Q 25 -7 29 -3 L 29 1 Q 26 7 20 8 L 11 8 Q 6 13 0 13 L -4 17 L -8 13 L -15 16 L -13 11 L -22 12 L -18 6 L -24 4Z'
        c.path(d,ORANGE,INK,1.6)
        with c.clip(d):
            c.path('M -23 0 L -14 -3 L -8 0 L -1 -2 Q 8 6 18 0 L 31 5 L 30 20 H -25Z',WHITE)
            c.path('M -19 -9 Q -13 -20 -3 -19 Q 10 -19 15 -11 L 7 -12 Q 1 -16 -7 -10 L -13 -5Z',LIGHT)
            for stripe in [
                'M -23 -14 L -15 -17 Q -13 -11 -7 -7 L -12 -7 Q -19 -8 -23 -14Z',
                'M -10 -22 L -3 -22 Q -5 -14 1 -9 L -5 -11Z',
                'M 5 -22 L 12 -18 L 10 -11 Q 6 -13 5 -22Z',
                'M -23 -4 Q -15 -4 -9 2 L -15 2 L -21 -1Z',
                'M -25 5 Q -15 4 -6 9 L -10 10 Q -19 10 -25 5Z',
                'M -19 13 Q -10 11 -4 13 L -7 17Z',
            ]:c.path(stripe,BLACK)
        with c.group(f"translate(-13 -13) rotate({ear}) scale(0.790 0.750)"):
            c.path('M -7 5 C -12 -1 -11 -9 -5 -12 C 0 -15 7 -11 8 -6 Q 10 0 5 4Z',ORANGE,INK,1.25)
            c.path('M -6 0 C -9 -5 -6 -9 -2 -10 Q 4 -11 5 -5 L 3 0Z',BLACK)
            c.path('M -5 -3 Q -1 -9 3 -6 L 1 -1Z',WHITE)
        c.path('M 7 -1 Q 12 -7 20 -6 Q 27 -6 28 0 Q 27 7 20 7 L 14 8 Q 6 7 4 3Z',WHITE)
        c.path('M 21 -6 Q 26 -7 30 -4 L 28 0 L 24 2 L 20 0 L 18 -3Z','#77514a',BLACK,.75)
        c.path('M 21 -5 L 27 -5 L 24 -3Z','#b98678')
        c.line('M 24 2 L 24 5 Q 17 7 12 5',BLACK,.95)
        if p.jaw>.1:
            c.path('M 21 5 L 25 5 Q 24 11 20 14 Q 21 9 21 5Z','#fff9e8',BLACK,.55)
        c.path('M -1 -9 Q 6 -15 15 -9 L 13 -4 Q 7 -2 0 -5Z',WHITE)
        if p.eyes=='shut':c.line('M 0 -7 Q 7 -4 13 -7',BLACK,1.4)
        else:
            brow=-14 if p.eyes=='wide' else -10 if p.eyes=='narrow' else -12
            c.path(f'M 0 -8 Q 7 {brow} 15 -7 Q 10 -3 5 -4Z','#ecc36a',BLACK,1.1)
            c.ellipse(9.8,-7.2,1.75,2.3,BLACK);c.ellipse(10.4,-8.1,.6,.6,WHITE)
            c.path('M -2 -9 Q 6 -14 16 -8 L 15 -7 Q 7 -10 0 -6Z',BLACK)
        for x,y in [(11,1),(15,0),(13,4),(19,3)]:c.ellipse(x,y,.6,.6,BLACK)
        c.line('M 15 2 Q 4 1 -5 -2 M 15 4 Q 4 6 -5 5', '#fff9e9',.75)


def _tail(c,p):
    t=9*p.swish-13*p.tail_up
    d=f'M -42 -53 C -58 -56 -64 -45 -73 {-37+t*.3} Q -81 {-31+t*.75} -85 {-39+t} Q -88 {-44+t} -91 {-41+t} Q -92 {-33+t} -85 {-28+t} Q -78 {-24+t} -69 {-31+t*.3} C -60 -38 -55 -47 -41 -44Z'
    c.path(d,ORANGE,INK,1.4)
    with c.clip(d):
        center=f'M -42 -49 C -55 -52 -63 -42 -72 {-34+t*.3} Q -84 {-23+t*.75} -88 {-40+t}'
        c.dash(center,BLACK,12.,'4.0 6.2 3.0 6.9')
        c.path(f'M -94 {-46+t} L -86 {-46+t} L -80 {-35+t} L -84 {-29+t} L -95 {-31+t}Z',BLACK)
        c.line(f'M -49 -51 Q -60 -48 -66 {-40+t*.2}',LIGHT,1.)

def _tune(p,anim,i,n):
    if anim=='walk':p.head=2.+p.head*.3
    if anim=='attack_side':p.reach=min(1.,p.reach*1.1)


def _render_frame(anim,i,n):
    return V.render(FRAME_SIZE,GROUND,REST,_body,_head,_leg,_tail,*V.pounce_sample(anim,i,n),tune=_tune)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
