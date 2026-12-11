"""The Jaguar: the great cat of the forests of the Americas (the History dimension).

A stocky, strong cat with a broad head and a deep chest. Its coat is gold
with black rosettes (a broken ring round a deeper gold), a pale belly and
throat, and a long tail with black rings at its end. Its eyes are gold.

It is a pouncer. It pads and swishes its long tail. When it sees you its
ears go up and it bares its teeth. Its windup is a crouch: low, its rump
wiggles, its ears go flat and its tail lashes. Its strike is the pounce: a
long leap with its forepaws out and its jaws open, and it lands on you. A
hit makes it flinch; at its death its legs fold and it lies down.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_americas_kit as A

from . import _wild_cat_scene as V
from ._wild_cat_scene import at, segment, INK

TARGET_NAME = "jaguar"
FRAME_SIZE = (160, 128)
ROWS = V.pounce_rows(60, 9)
GROUND = 122.0
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Jaguar", "first_maize", "Quadruped", "Large", "Medium", "Walk", ["cat", "jaguar", "pounce"],
    "The jaguar of the History dimension's Americas: a stocky gold cat with black rosettes. It crouches low with its "
    "tail lashing, then pounces a long way with its forepaws out.",
)


GOLD='#dfaa4d'; DARK='#a97035'; SHADE='#b88140'; LIGHT='#efc471'; IVORY='#f4e5ca'; BLACK='#3a2b26'
REST = V.Rest(
    centre=75., scale=.87, hind=(-23,-36),
    front=(24,-39), neck=(40,-47), feet=((-30,-2),(33,-2),(-24,0),(26,0)),
    fore_bones=(17,19), hind_bones=(16,15), hock=9,
    stride=11, lift=6, crouch=14,
    stretch=.11, fold=21, reach=27,
    air=1.25,
    phases=(0.5, 0.75, 0, 0.25),
)


def _rosette(c,x,y,rx,ry,angle,core=True):
    with c.group(f'translate({x} {y}) rotate({angle}) scale({rx} {ry})'):
        c.path('M -1 -.1 C -1 -.52 -.72 -.96 -.2 -.98 L .10 -.72 Q .70 -1 1 -.38 L .75 .02 Q 1 .54 .35 .91 L -.10 .76 Q -.6 1 -.92 .44Z',BLACK)
        c.path('M -.55 -.22 Q -.31 -.65 .23 -.52 Q .56 -.47 .55 .06 Q .45 .52 -.08 .56 Q -.6 .44 -.55 -.22Z',SHADE)
        if core:
            c.ellipse(.03,-.08,.19,.23,BLACK)
            if rx>4.6:c.ellipse(.28,.18,.13,.14,BLACK)
        c.path('M -.98 .24 L -.48 .08 L -.37 .33 L -.80 .51Z',GOLD)


def _body(c,p):
    # Compact, deep-chested ambush cat; high rounded haunch, broad neck,
    # pronounced shoulder blade and short tucked flank.
    d='M -40 -37 C -42 -49 -33 -57 -20 -55 C -8 -55 -4 -50 8 -51 C 17 -52 24 -60 33 -57 C 44 -56 45 -47 43 -36 C 39 -25 33 -21 23 -19 C 12 -23 5 -26 -5 -25 C -16 -21 -29 -23 -36 -29 Z'
    c.path(d,GOLD,INK,1.5)
    with c.clip(d):
        c.path('M -45 -33 C -30 -29 -21 -34 -8 -30 C 4 -26 9 -28 22 -26 Q 40 -32 46 -46 L 46 -12 H -45Z',IVORY)
        c.path('M -40 -39 C -34 -57 -18 -53 -6 -49 C 8 -46 18 -51 25 -55 Q 36 -59 41 -52 L 37 -46 C 20 -46 15 -40 6 -42 Q -21 -49 -31 -40Z',LIGHT)
        c.path('M -41 -38 C -36 -26 -26 -24 -15 -28 C -9 -33 -12 -40 -20 -43 Q -30 -45 -41 -38Z',SHADE)
        c.path('M 16 -48 Q 27 -56 37 -48 Q 39 -33 27 -24 L 17 -27 Q 30 -37 16 -48Z',SHADE)
        for x,y,rx,ry,a in [(-32,-47,3.9,3,15),(-20,-49,4.8,3.6,-20),(-8,-46,4.4,3.5,15),(5,-46,4.9,3.7,-8),(19,-50,4.7,3.2,10),(32,-50,3.7,3.3,-25),(-35,-36,3.4,3.8,20),(-24,-38,5.0,4,30),(-10,-36,4.7,4.4,-16),(4,-36,5.3,4,12),(18,-39,4.5,4.5,-19),(32,-37,4,3.8,20),(-18,-28,4,2.8,10),(-3,-27,3.7,2.6,-25),(10,-28,4.1,2.8,4),(28,-28,3.5,2.8,40)]:
            _rosette(c,x,y,rx,ry,a)
    c.line('M 18 -51 Q 31 -46 27 -36', '#94602d',1.15)
    c.line('M -34 -41 Q -17 -46 -18 -33', '#94602d',.85)


def _leg(c,fore,near,root,joint,end,foot,claw,paw_angle=0.):
    # Compact, thick upper limbs with broad padded paws. The contour follows
    # the actual elbow or forward knee and raised hock as one flowing curve.
    q=V.LimbAxes(root,joint,end,foot,fore,paw_angle)
    u,l,k,a,f,h=q.u,q.l,q.k,q.a,q.f,q.h
    col=GOLD if near else '#a47a44'; sh=SHADE if near else '#805a35'
    if fore:
        d=(f'M {u(-.46,-6)} C {u(-.35,-12)} {u(.27,-12)} {u(.6,-8)} '
           f'Q {u(.9,-6)} {k(-5.7)} C {l(.35,-5.4)} {l(.75,-4.5)} {a(-4.6)} '
           f'Q {f(-6,-5)} {f(-6,-2)} Q {f(-6,0)} {f(-2,0)} L {f(8,0)} '
           f'Q {f(13,-1)} {f(11,-4)} Q {f(8,-7)} {a(4.9)} '
           f'C {l(.7,5.0)} {l(.25,5.4)} {k(6.7)} Q {u(.65,9.5)} {u(.30,12)} '
           f'Q {u(-.30,13)} {u(-.46,-6)}Z')
    else:
        d=(f'M {u(-.35,-6)} C {u(-.5,-15)} {u(.24,-16)} {u(.57,-11)} '
           f'Q {u(.93,-7)} {k(-6)} C {l(.32,-6.2)} {l(.78,-5.4)} {a(-4.6)} '
           f'Q {h(.52,-4.2)} {f(-6,-4)} Q {f(-8,0)} {f(-2,0)} L {f(8,0)} '
           f'Q {f(12,-1)} {f(10,-4)} Q {f(7,-8)} {h(.74,4.4)} Q {h(.32,4.3)} {a(4.7)} '
           f'C {l(.72,5.8)} {l(.25,6.3)} {k(7.5)} Q {u(.55,13)} {u(.22,15)} '
           f'Q {u(-.46,13)} {u(-.35,-6)}Z')
    c.path(d,col,INK,1.35)
    with c.clip(d):
        c.path(f'M {u(-.4,-8)} Q {u(.25,-15)} {u(.72,-8)} Q {k(-2)} {l(.75,-3)} L {f(-6,-3)} L {f(-8,-8)} L {a(-8)} L {k(-10)}Z',sh)
        if near:
            c.path(f'M {u(-.3,2)} Q {u(.15,11)} {u(.7,5)} Q {k(2)} {l(.83,2)} L {a(0)} Q {l(.3,-1)} {k(-1)} Q {u(.3,3)} {u(-.3,2)}Z',LIGHT)
            with segment(c,root,joint):
                for x,y,rx,ry,angle in [(-4,7,3.3,11,-16),(5,28,3.2,10,25),(-2,54,2.5,9,12),(3,80,1.9,7,-5)]:
                    _rosette(c,x,y,rx,ry,angle,rx>2.5)
            with segment(c,joint,end):
                for x,y,rx,ry in [(2,18,1.75,7),(-1,42,1.8,8),(2,73,1.4,6),(-2,91,1.1,4)]:c.ellipse(x,y,rx,ry,BLACK)
        c.path(f'M {f(-6,-3)} Q {f(1,-5)} {f(11,-4)} L {f(13,2)} L {f(-9,2)}Z',IVORY if near else '#c39c68')
    if near:
        c.line(f'M {u(-.2,-8)} Q {u(.2,-11)} {u(.58,-7)}',DARK,1.1)
    c.line(f'M {f(3,-3)} Q {f(5,-2)} {f(4,-.5)} M {f(8,-3)} L {f(9,-.5)}',sh,.85)
    if claw:c.path(f'M {f(8,-3)} L {f(14,-2)} L {f(11,0)}Z',IVORY,INK,.55)


def _head(c,p):
    # Deep square skull; the top of the muzzle is nearly level with the eye.
    # A jaguar has round, low ears and a broad cheek/jaw, not a pointed snout.
    with c.group('scale(.90 .95)'):
        ear=-18*max(0.,-p.ears)+5*max(0.,p.ears)
        with c.group(f"translate(-3 -12) rotate({ear}) scale(0.680 0.640)"):
            c.path('M -5 4 C -9 0 -10 -9 -5 -11 C 1 -14 7 -9 5 -3 L 2 4Z',DARK,INK,1.3)
            c.path('M -5 -2 Q -6 -8 -2 -9 Q 2 -10 2 -4Z','#f1d099')
        with at(c,(-5,5),p.jaw*42):
            c.path('M -8 -1 Q 0 1 8 0 L 24 0 Q 27 3 22 7 C 15 11 1 12 -6 7Z',IVORY,INK,1.25)
            c.path('M 0 4 Q 9 8 20 4 L 17 8 Q 6 11 0 7Z','#c6aa80')
            if p.jaw>.18:
                c.path('M 16 0 L 18 -4 Q 20 -5 21 0Z','#fff5dc',INK,.55)
        d='M -19 1 C -23 -10 -14 -20 -3 -19 Q 8 -19 12 -13 Q 15 -10 16 -7 C 23 -8 26 -5 26 -1 L 24 4 Q 20 8 12 7 Q 7 8 0 6 L -7 11 Q -15 10 -19 1Z'
        c.path(d,GOLD,INK,1.5)
        with c.clip(d):
            c.path('M -20 -9 Q -12 -19 -2 -17 Q 8 -16 13 -9 Q 3 -12 -4 -7 Q -12 -5 -16 2Z',LIGHT)
            c.path('M -22 0 Q -16 -2 -11 2 Q -5 8 1 4 L 8 7 L -7 13 L -20 9Z',IVORY)
            c.path('M -16 1 Q -7 -4 -2 2 L -9 7Z',SHADE)
        with c.group(f"translate(-12 -10) rotate({ear}) scale(0.790 0.750)"):
            c.path('M -7 5 C -11 0 -11 -7 -6 -11 C -1 -15 7 -11 8 -6 Q 9 -1 4 4Z',GOLD,INK,1.25)
            c.path('M -6 0 Q -9 -6 -4 -9 Q 1 -11 4 -6 L 2 0Z','#78513a')
            c.path('M -5 -1 Q -3 -6 0 -7 L 1 -2Z',IVORY)
        # Wide muzzle pad, nose leather and a short philtrum.
        c.path('M 8 -1 Q 13 -6 20 -5 Q 25 -4 24 1 Q 25 5 18 6 Q 13 8 6 4 Q 3 1 8 -1Z',IVORY)
        c.path('M 18 -6 Q 23 -7 27 -3 L 25 0 L 21 2 Q 18 0 17 -3Z','#493331',INK,.65)
        c.line('M 21 2 L 21 4 Q 16 6 11 5',INK,.9)
        c.path('M 19 -5 L 24 -4 L 22 -3Z','#a17b6a')
        if p.jaw>.12:
            c.path('M 18 4 L 22 4 Q 21 10 18 13 Q 18 8 18 4Z','#fff5dc',INK,.6)
        # A pale eye rim and low, strong supraorbital bar.
        c.path('M -2 -8 Q 5 -12 13 -7 L 10 -2 Q 4 0 -1 -4Z',IVORY)
        if p.eyes=='shut':
            c.line('M 0 -6 Q 5 -3 11 -6',BLACK,1.4)
        else:
            top=-10 if p.eyes=='wide' else -6.5 if p.eyes=='narrow' else -8.1
            c.path(f'M 0 -6 Q 5 {top-3} 12 -6 Q 7 -1 2 -3Z','#eec55e',BLACK,1.05)
            c.ellipse(7.9,-5.8,1.8,2.4,BLACK)
            c.ellipse(8.6,-6.8,.56,.6,'#fff4cf')
            c.path('M -2 -8 Q 4 -12 13 -7 L 12 -6 Q 5 -9 0 -5Z' if p.eyes!='narrow' else 'M -2 -7 Q 4 -10 13 -7 L 12 -5 Q 4 -7 0 -5Z',BLACK)
        for x,y,rx,ry in [(-7,-6,1.8,1.55),(-2,-14,1.7,1.25),(5,-15,1.45,1.1),(-11,1,1.8,1.6),(-5,3,1.5,1.2),(2,-1,1.2,1.1)]:
            c.ellipse(x,y,rx,ry,BLACK)
        for x,y in [(11,1),(15,0),(13,3),(17,3)]:c.ellipse(x,y,.55,.55,BLACK)
        c.line('M 13 2 Q 4 0 -3 -3 M 14 4 Q 5 5 -3 4','#f9f1dc',.65)


def _tail(c,p):
    t=8*p.swish-10*p.tail_up-11*p.fold
    d=f'M -34 -50 C -48 -55 -55 -42 -60 {-32+t*.4} Q -66 {-21+t*.9} -71 {-25+t} Q -75 {-28+t} -75 {-23+t} Q -73 {-15+t} -64 {-18+t} C -53 {-23+t*.5} -51 -43 -35 -42Z'
    c.path(d,GOLD,INK,1.35)
    with c.clip(d):
        center=f'M -34 -46 C -48 -49 -54 -39 -59 {-29+t*.4} Q -66 {-18+t*.9} -71 {-25+t}'
        c.dash(center,BLACK,11.5,'3.0 5.0 4.2 6.0')
        c.path(f'M -77 {-30+t} Q -71 {-23+t} -68 {-21+t} L -70 {-13+t} L -78 {-16+t}Z',BLACK)
        c.line(f'M -41 -48 C -51 -46 -55 -37 -58 {-30+t*.4}',LIGHT,.8)

def _render_frame(anim,i,n):
    return V.render(FRAME_SIZE,GROUND,REST,_body,_head,_leg,_tail,*V.pounce_sample(anim,i,n))


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
