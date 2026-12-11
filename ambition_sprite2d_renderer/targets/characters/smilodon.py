"""The Smilodon: the sabre-toothed cat of Ice Age America.

A big, heavy cat, built more like a bear than a lion: thick forelegs and a
deep chest, shoulders higher than its hips, and a short bobbed tail. Its
coat is a plain tawny with faint dapples and a pale belly. Two long flat
sabres come down out of its upper jaw, past its chin.

It is a pouncer. It pads about and swishes its stub of a tail. When it sees
you it lifts its head and shows its sabres. Its windup is a crouch: low on
its belly, its rump wiggles and its ears go flat. Its strike is the pounce:
a long leap, forepaws out, its jaw open wider than any cat's, and it lands
on you. A hit makes it snarl and flinch; at its death its legs fold and it
lies down.
"""

from __future__ import annotations

from pathlib import Path
from typing import List

from . import _art_cast_kit as K
from . import _history_americas_kit as A

from . import _wild_cat_scene as V
from ._wild_cat_scene import at, segment, INK

TARGET_NAME = "smilodon"
FRAME_SIZE = (192, 128)
ROWS = V.pounce_rows(85, 10)
GROUND = 122.0
ACTOR_METADATA = A.enemy_metadata(
    TARGET_NAME, "Smilodon", "beringia", "Quadruped", "Large", "Heavy", "Walk", ["cat", "sabre", "pounce"],
    "The sabre-toothed cat of the History dimension's Ice Age Americas: a heavy tawny cat with two long sabres. It "
    "crouches low with its rump wiggling, then pounces a long way with its jaw open wide.",
)


TAN='#c18c55'; SH='#90613d'; PALE='#e7c797'; CREAM='#f2e1bb'; MANE='#a16c42'; TOOTH='#fff0d3'
REST = V.Rest(
    centre=86., scale=1.12, hind=(-24,-34),
    front=(19,-48), neck=(35,-53), feet=((-30,-2),(27,-2),(-23,0),(18,0)),
    fore_bones=(23,23), hind_bones=(15,14), hock=9,
    stride=10, lift=6, crouch=18,
    stretch=.09, fold=17, reach=29,
    air=1.35,
    phases=(0.5, 0.7, 0, 0.2),
)


def _body(c,p):
    # High mobile shoulder blades, short rounded rump, extremely deep chest.
    # The low flank and raised withers are deliberately not jaguar geometry.
    d='M -41 -35 C -44 -48 -33 -55 -21 -53 C -12 -53 -6 -47 3 -52 C 13 -64 24 -69 34 -62 C 46 -61 47 -47 42 -36 C 39 -25 29 -17 18 -18 C 10 -20 4 -28 -8 -28 Q -24 -22 -36 -28Z'
    c.path(d,TAN,INK,1.6)
    with c.clip(d):
        c.path('M -43 -35 Q -31 -28 -19 -34 Q -3 -34 6 -26 Q 23 -26 38 -39 L 48 -16 H -45Z',CREAM)
        c.path('M -39 -42 C -30 -52 -20 -48 -10 -46 Q 3 -45 13 -57 Q 25 -69 37 -57 L 29 -51 Q 13 -53 6 -44 Q -10 -40 -27 -43Z',PALE)
        c.path('M 7 -51 Q 23 -65 34 -52 C 38 -40 30 -23 20 -20 L 12 -24 Q 25 -39 7 -51Z',MANE)
        c.path('M -40 -35 Q -38 -48 -23 -47 Q -10 -41 -15 -31 Q -25 -22 -36 -28Z',SH)
        for x,y,r in [(-31,-45,2),(-23,-39,2.4),(-13,-44,2.2),(-5,-36,2.4),(6,-45,1.7),(-28,-30,1.8)]:c.ellipse(x,y,r,1.45,'#a7794e')
    c.line('M 5 -51 Q 19 -48 22 -37 Q 20 -29 17 -25',SH,1.3)
    c.line('M -32 -44 Q -20 -45 -17 -34', '#724b33',.9)


def _leg(c,fore,near,root,joint,end,foot,claw,paw_angle=0.):
    # Smilodon has exceptionally massive forequarters, thick wrists, and
    # comparatively short rear limbs. Build the shoulders and heavy paws
    # into the same curved outline instead of drawing a biped-like arm.
    q=V.LimbAxes(root,joint,end,foot,fore,paw_angle)
    u,l,k,a,f,h=q.u,q.l,q.k,q.a,q.f,q.h
    col=TAN if near else '#91673f'; sh=SH if near else '#674a34'
    if fore:
        d=(f'M {u(-.49,-6)} C {u(-.37,-16)} {u(.12,-19)} {u(.55,-13)} '
           f'Q {u(.85,-9)} {k(-8.1)} C {l(.28,-8.8)} {l(.71,-6.4)} {a(-6.3)} '
           f'Q {f(-9,-6)} {f(-9,-2)} Q {f(-8,0)} {f(-3,0)} L {f(11,0)} '
           f'Q {f(16,0)} {f(14,-4)} Q {f(10,-8)} {a(7.1)} '
           f'C {l(.66,7.0)} {l(.22,8.2)} {k(9)} Q {u(.50,15)} {u(.12,17)} '
           f'Q {u(-.55,15)} {u(-.49,-6)}Z')
    else:
        d=(f'M {u(-.38,-7)} C {u(-.48,-15)} {u(.13,-16)} {u(.52,-11)} '
           f'Q {u(.86,-7.3)} {k(-6.8)} Q {l(.54,-6.5)} {a(-4.9)} '
           f'Q {h(.5,-4.7)} {f(-7,-4)} Q {f(-9,0)} {f(-2,0)} L {f(9,0)} '
           f'Q {f(14,0)} {f(12,-4)} Q {f(8,-7)} {h(.65,5.2)} Q {h(.2,4.4)} {a(5.1)} '
           f'Q {l(.45,6.5)} {k(7.8)} Q {u(.53,12.3)} {u(.16,15)} Q {u(-.48,12)} {u(-.38,-7)}Z')
    c.path(d,col,INK,1.5)
    with c.clip(d):
        c.path(f'M {u(-.47,-9)} Q {u(.13,-17)} {u(.7,-11)} Q {k(-5)} {l(.63,-4.3)} Q {a(-3)} {f(-5,-4)} L {f(-10,0)} L {a(-10)} L {k(-15)}Z',sh)
        if near:
            c.path(f'M {u(-.32,4)} Q {u(.17,14)} {u(.57,9.5)} Q {k(4.5)} {l(.73,3.5)} L {a(2)} Q {l(.27,.5)} {k(0)} Q {u(.39,4)} {u(-.32,4)}Z',PALE)
            c.path(f'M {f(-8,-3)} Q {f(1,-4)} {f(14,-3)} L {f(15,2)} L {f(-10,2)}Z',SH)
    if near:c.line(f'M {u(-.25,-11)} Q {u(.16,-15)} {u(.60,-9)}',SH,1.15)
    c.line(f'M {f(4,-4)} L {f(5,-.5)} M {f(9,-4)} L {f(10,-.5)}',sh,.9)
    if claw:c.path(f'M {f(11,-3)} L {f(17,-2)} L {f(14,0)}Z',TOOTH,INK,.6)


def _head(c,p):
    # A tall forehead and massive cheek muscles, reduced chin, and narrow
    # bladelike sabres; the fangs stay with the upper jaw through the attack.
    with c.group('scale(.94 .98)'):
        ear=-21*max(0.,-p.ears)
        with c.group(f"translate(-5 -16) rotate({ear}) scale(0.646 0.582)"):
            c.path('M -5 4 Q -9 -4 -5 -10 Q 1 -13 5 -7 L 4 3Z',SH,INK,1.15)
            c.path('M -3 1 Q -5 -7 -1 -8 L 2 -4Z',CREAM)
        with at(c,(-9,6),p.jaw*55):
            c.path('M -7 -3 Q 5 1 15 -1 L 31 0 Q 32 4 26 7 Q 12 11 -4 8Z',CREAM,INK,1.25)
            c.path('M 5 3 Q 19 7 27 3 L 24 7 Q 10 10 3 7Z',SH)
            if p.jaw>.14:c.path('M 22 0 L 24 -5 L 26 0Z',TOOTH,INK,.5)
        d='M -24 1 C -26 -10 -18 -21 -7 -23 Q 3 -25 10 -19 Q 15 -16 17 -10 L 19 -6 Q 25 -7 28 -2 L 27 3 Q 24 7 17 7 L 9 7 Q 4 12 -4 14 Q -16 14 -22 7Z'
        c.path(d,TAN,INK,1.6)
        with c.clip(d):
            c.path('M -24 -9 Q -16 -23 -5 -22 Q 9 -23 15 -12 L 7 -13 Q -1 -16 -8 -8 L -17 0Z',PALE)
            c.path('M -24 1 Q -16 -6 -10 0 Q -6 7 4 10 Q -7 16 -17 10Z',SH)
            c.path('M -21 6 Q -16 5 -12 7 L -13 9 L -8 8 L -2 13 Q -11 17 -20 10Z',CREAM)
        with c.group(f"translate(-16 -15) rotate({ear}) scale(0.750 0.682)"):
            c.path('M -7 5 C -11 0 -10 -7 -5 -10 Q 0 -14 6 -9 Q 9 -3 5 3Z',TAN,INK,1.3)
            c.path('M -5 1 Q -8 -6 -3 -8 Q 3 -10 3 -4 L 1 0Z',SH)
            c.path('M -4 -2 L -1 -6 L 1 -3Z',CREAM)
        # Far tooth, overlapped by the cheek pad, then near blade.
        c.path('M 20 4 Q 24 3 25 8 C 24 18 20 26 15 30 Q 19 20 18 9Z','#d4c3a0',INK,.8)
        c.path('M 6 -2 Q 13 -7 21 -6 Q 27 -6 28 -1 Q 28 5 21 7 Q 13 8 6 5Z',CREAM)
        c.path('M 15 4 Q 20 3 22 7 C 22 17 19 27 11 34 Q 15 24 14 15 Q 13 8 15 4Z',TOOTH,INK,1.1)
        c.path('M 16 7 Q 18 7 18 12 Q 18 20 14 26 Q 16 15 16 7Z','#fff6dd')
        c.path('M 21 -7 Q 26 -8 29 -4 L 27 0 L 23 2 L 19 -1 L 18 -4Z','#513b33',INK,.75)
        c.line('M 24 2 L 24 4 L 21 5',INK,.8)
        c.path('M -3 -10 Q 5 -16 14 -10 L 12 -4 Q 4 0 -1 -5Z',CREAM)
        if p.eyes=='shut':c.line('M -1 -8 Q 5 -4 12 -8',INK,1.4)
        else:
            brow=-16 if p.eyes=='wide' else -11 if p.eyes=='narrow' else -14
            c.path(f'M -2 -9 Q 5 {brow} 14 -8 Q 9 -3 3 -5Z','#d9b55b',INK,1.15)
            c.ellipse(8.5,-8.0,1.75,2.35,INK);c.ellipse(9.1,-9.0,.57,.65,'#fff1d4')
            c.path('M -4 -11 Q 4 -16 15 -9 L 14 -8 Q 5 -12 -1 -7Z',SH)
        for x,y in [(10,1),(14,0),(17,2)]:c.ellipse(x,y,.55,.55,SH)
        c.line('M 13 1 Q 4 0 -5 -3 M 13 3 Q 3 6 -4 5','#f9e8cc',.65)


def _tail(c,p):
    y=-39+5*p.swish-5*p.tail_up
    d=f'M -37 -46 Q -45 -52 -50 {y-7} Q -54 {y-2} -51 {y+2} Q -46 {y+6} -41 {y+1} L -38 {y-2}Z'
    c.path(d,TAN,INK,1.4)
    with c.clip(d):
        c.path(f'M -54 {y-2} Q -47 {y} -43 {y-5} L -39 {y-1} Q -47 {y+9} -54 {y+4}Z',SH)
        c.line(f'M -49 {y-5} Q -45 {y-7} -40 {y-6}',PALE,1.)

def _tune(p,anim,i,n):
    if anim=='notice':p.jaw=min(1.,p.jaw*2.4)
    if anim=='attack_side':
        p.air *= .55
        p.reach *= .72
        if i in (2,3):
            p.head += 17.0
            p.jaw = .35 if i == 2 else .08


def _render_frame(anim,i,n):
    return V.render(FRAME_SIZE,GROUND,REST,_body,_head,_leg,_tail,*V.pounce_sample(anim,i,n),tune=_tune)


def render(out_dir: str | Path, **opts) -> List[Path]:
    return K.render_target(TARGET_NAME, ROWS, _render_frame, FRAME_SIZE, ACTOR_METADATA, out_dir, **opts)


TARGETS = {TARGET_NAME: {"render": render, "actor_metadata": ACTOR_METADATA}}
