"""The Element of Surprise: a living piece of folded comic-book art.

It hides as a thing that nobody looks at twice: a carton, a present or a cake
(one target each). Its lid goes up now and then, and two eyes look out. When it
sees somebody it jumps out, small and in full color. Its strike is the surprise:
the folds go tight and pale, and then it is almost twice as large. On defeat it
folds itself back into its box and puts up a flag.

An asymmetric origami trickster. Its accordion folds and ribbon limbs change
shape; they are not rigid bones. The burst is art, not a new hitbox.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
import math
from pathlib import Path

from PIL import ImageEnhance

from . import _art_cast_kit as K
from ...authoring.common_draw import Canvas
from ...authoring.rig import (
    add, ellipse_points, frame_phase as phase, lerp_tuple as mix, mul, perp,
    rotate_point as rot, smooth_track as track, smoothstep, sub, unit, vec as polar,
)
from ...core.curves import bezier_segments
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'surprise_elemental'
FRAME_SIZE = (390, 320)
CX, CY = 165., 160.
#: The box of the body, about the creature that floats. A thing it hides as
#: stands on the bottom of it.
BODY_BOX = (CX-42, CY-42, CX+42, CY+52)
#: The creature's size when it floats, when it is tight, and when it strikes.
SMALL, TIGHT, BIG = .64, .50, 1.10
WINDUP, ACTIVE, RECOVER = .38, .19, .76
TOTAL = WINDUP + ACTIVE + RECOVER
A, B = WINDUP / TOTAL, (WINDUP + ACTIVE) / TOTAL
CONTACT_START = .41 / TOTAL
# The visual reveal outlasts the damage window, without extending recovery.
REVEAL_HOLD_S = .30
HOLD_END = B + REVEAL_HOLD_S / TOTAL
# `idle` is the hiding place. `fight_idle` is the row for a body near its foe.
ROWS = [('idle', 44, 70), ('fight_idle', 20, 65), ('walk', 20, 50), ('run', 20, 40),
        ('notice', 13, 40), ('windup', 13, 34), ('attack_side', 41, 33),
        ('hit', 9, 55), ('death', 34, 55), ('death_idle', 1, 200)]
LOOPS = {'idle', 'fight_idle', 'walk', 'run'}
TRAITS = ['enemy', 'art', 'elemental', 'paper', 'surprise', 'floating']
ACTOR_METADATA = K.enemy_metadata(TARGET_NAME, 'Surprise Elemental', 'Floating',
    'Floating', 'Light', 'Fly', TRAITS,
    'A folded paper trickster in loud printed colors. It hides as an ordinary box, a present or a cake, jumps out small, and swells into a theatrical pop-up creature when it strikes.')
ACTOR_METADATA['tags'] = TRAITS
ACTOR_METADATA['actions'] = {'default_preset': 'surprise_elemental_pop'}
ACTOR_METADATA['gameplay_description'] = 'Hides as a thing on the shelf. It jumps out, draws its folds tight and pale, then unfolds to almost twice its size with a diving swipe. Confetti is visual only.'
ACTOR_METADATA['animation_bindings'].update({
    'locomotion.run': {'animation': 'run', 'events': []},
    'action.melee.primary': {'animation': 'attack_side', 'events': [
        {'t': CONTACT_START, 'event': 'hitbox_active_start', 'source': 'surprise_elemental.pop'},
        {'t': B, 'event': 'hitbox_active_end', 'source': 'surprise_elemental.pop'},
    ]},
})
INK = K.INK
VIOLET = K.VIOLET
PURPLE = K.VIOLET_DARK
CYAN = K.CYAN
CORAL = (255, 115, 129, 255)
WHITE = K.WHITE


@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    open: float = 0.
    coil: float = 0.
    strike: float = 0.
    move: float = 0.
    alarm: float = 0.
    hurt: float = 0.
    scatter: float = 0.
    death: float = 0.
    size: float = SMALL
    #: The hiding place: is it drawn, how far its lid is up, and the eyes in it.
    box: float = 0.
    lid: float = 0.
    peek: float = 0.
    shake: float = 0.
    hop: float = 0.
    flag: float = 0.
    ink: float = .92
    turn: float = 0.
    #: How far the creature is down in its box: 1 is all of it.
    down: float = 0.


def pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    p = math.tau * (t % 1.)
    k = lambda *keys: track(t, list(keys))
    if anim == 'idle':
        # Nothing at all, and then two eyes under the lid.
        up = k((0,0),(.50,0),(.57,1),(.80,1),(.85,0),(1,0))
        return Pose(p, size=0., box=1., lid=.30*up, peek=up, shake=.35*math.sin(math.pi*min(1.,max(0.,(t-.44)/.06))))
    if anim == 'fight_idle': return Pose(p, open=.22+.05*math.sin(p))
    if anim in ('walk', 'run'): return Pose(p, open=.14, move=.65 if anim == 'walk' else 1.)
    if anim == 'notice':
        # The box jumps, the lid flies off, and it is out.
        return Pose(p, size=k((0,0),(.28,.12),(.55,.92),(.75,.60),(1,SMALL)), open=k((0,0),(.3,0),(.55,.9),(.8,.15),(1,.22)),
                    alarm=k((0,1),(.7,1),(1,.3)), down=k((0,1),(.28,.9),(.6,0),(1,0)),
                    box=k((0,1),(.62,1),(.86,0),(1,0)), lid=k((0,0),(.2,.1),(.36,1),(1,1)), shake=max(0.,1-t/.3), hop=16*math.sin(math.pi*min(1.,t/.34)),
                    scatter=k((0,0),(.3,0),(1,1)))
    if anim == 'windup':
        c = k((0,0),(.8,1),(1,1))
        return Pose(coil=c, alarm=.12*t, open=.22*(1-c), size=SMALL+(TIGHT-SMALL)*c, ink=.92-.70*c)
    if anim == 'attack_side':
        c = k((0,0),(.8*A,1),(A-.012,1),(A+.013,0),(1,0))
        return Pose(cycle=0.,
            open=k((0,.22),(.8*A,0),(A-.012,0),(A+.013,1),(HOLD_END,1),(1,.22)), coil=c,
            size=k((0,SMALL),(.8*A,TIGHT),(A-.012,TIGHT),(A+.016,BIG+.08),(A+.07,BIG),(HOLD_END,BIG),(1,SMALL)),
            ink=k((0,.92),(.8*A,.22),(A-.012,.22),(A+.013,1.10),(HOLD_END,1.10),(1,.92)),
            # Recoil from the hit while the paper fans and expression remain
            # open. The gameplay event boundaries A and B stay unchanged.
            strike=k((0,0),(A-.012,0),(A+.013,1),(B,1),(B+.14,0),(1,0)),
            alarm=k((0,0),(A-.012,.12),(A+.013,1),(HOLD_END,1),(1,0)),
            scatter=k((0,0),(A,0),(A+.025,.12),(B,.4),(.92,1),(1,1)))
    if anim == 'hit':
        h = math.sin(math.pi*t)
        return Pose(p, open=.22+.35*h, hurt=h, size=SMALL-.08*h)
    if anim in ('death', 'death_idle'):
        if anim == 'death_idle': t = 1.
        # One more surprise, for itself. It goes round and down into its box,
        # the lid shuts, and a flag comes out.
        gone = k((0,0),(.16,0),(.46,1),(1,1))
        return Pose(size=k((0,SMALL),(.09,.98),(.18,.86),(.44,.10),(.47,0),(1,0)), open=k((0,.2),(.09,1),(.2,.9),(.44,0),(1,0)),
                    alarm=1., down=gone, turn=640*gone*gone, scatter=k((0,0),(.05,.05),(.6,1),(1,1)),
                    box=smoothstep((t-.10)/.10), lid=k((0,1),(.44,1),(.50,0),(.72,0),(.78,.42),(1,.42)),
                    hop=9*math.sin(math.pi*min(1.,max(0.,(t-.50)/.12))), shake=max(0.,1-abs(t-.68)/.05), flag=k((0,0),(.74,0),(.86,1),(1,1)))
    raise ValueError(anim)


def _path(start, curves):
    return bezier_segments(start, curves, samples=12)


#: The weight of the lines: a small creature has thinner ones.
_PEN = [1.]


def _fill(f, P, points, fill, edge=INK, width=2.):
    f.poly([P(*p) for p in points], fill, edge, width*_PEN[0])


def _line(f, P, points, color, width=1.5):
    f.line([P(*p) for p in points], color, width*_PEN[0])


# Material colors: saturated printed ink on ivory stock. The pale strips are
# paper edges, not emitted light. Keep the fold shadows in the same ink family.
TEAL = (23, 142, 169, 255)
NAVY = (36, 60, 119, 255)
BERRY = (157, 34, 105, 255)
ROSE = (244, 89, 155, 255)
SUN = (255, 200, 60, 255)
OCHRE = (189, 104, 45, 255)
IVORY = (255, 245, 219, 255)
IVORY_SHADOW = (217, 190, 185, 255)
LILAC = (166, 139, 187, 255)


def _fold(f, P, corners, light, dark, *, ridge=.42):
    """A folded paper flap with two planes and an exposed paper edge.

    Corners run from the base, via the outer tip and return edge, to the base.
    The ridge is attached to both planes; there are no detached decorative rays.
    """
    a, tip, b, root = corners
    crease = mix(a, b, ridge)
    _fill(f,P,[a,tip,b,root],light)
    _fill(f,P,[a,tip,crease,root],dark,None)
    _line(f,P,[tip,crease,root],INK,1.15)
    _line(f,P,[tip,b],K.shade(light,1.48),1.65)
    # A second folded-back sliver adds depth at the free tip. Keep it within
    # the existing face rather than adding disconnected decorative shapes.
    v=mix(tip,b,.26); w=mix(tip,crease,.21)
    _fill(f,P,[tip,v,w],K.shade(light,1.22),None)


def _opening_fold(f,P,o,closed,opened,light,dark,flutter=0.,coil=0.):
    corners=[mix(a,b,o) for a,b in zip(closed,opened)]
    root=corners[-1]
    # Draw in the fold during anticipation, and gently flex its free edge
    # during idle. The base stays attached to the paper body.
    a,tip,b,_=corners
    tip=add(mix(tip,root,.46*coil),(flutter,flutter*.65))
    b=add(mix(b,root,.22*coil),(flutter*.42,flutter*.25))
    _fold(f,P,[a,tip,b,root],light,dark)


def _ribbon(f,P,points,widths,light,dark):
    """A connected accordion strip; cross-sections follow the ribbon tangent."""
    edges=[]
    for j,(p,w) in enumerate(zip(points,widths)):
        tangent=sub(points[min(j+1,len(points)-1)],points[max(0,j-1)])
        normal=perp(unit(tangent))
        edges.append((add(p,mul(normal,-w)),add(p,mul(normal,w))))
    _fill(f,P,[a for a,b in edges]+[b for a,b in reversed(edges)],dark)
    for j,((a,b),(c,d)) in enumerate(zip(edges,edges[1:])):
        tone=light if j%2==0 else dark
        _fill(f,P,[a,c,d,b],tone,None)
        _line(f,P,[a,b],INK,1.4)
        _line(f,P,[a,c],K.shade(tone,1.45),1.1)
        if j%2==0:
            _fill(f,P,[mix(a,b,.65),mix(c,d,.65),d,b],K.shade(tone,.83),None)
    _line(f,P,[a for a,b in edges],INK,1.7)
    _line(f,P,[b for a,b in edges],INK,1.7)


def _hand(f,P,center,size,angle,far=False):
    def H(x,y):
        u,v=rot((x*size,y*size),angle)
        return P(center[0]+u,center[1]+v)
    # A three-fingered cut-paper hand, with a folded thumb and palm crease.
    outline=_path((-12,-10),[
        ((-5,-15),(3,-14),(9,-19)),
        ((15,-26),(19,-22),(17,-15)),
        ((17,-12),(10,-7),(11,-7)),
        ((22,-14),(31,-14),(30,-8)),
        ((29,-3),(20,-1),(16,0)),
        ((25,0),(34,3),(30,8)),
        ((28,13),(18,9),(13,8)),
        ((18,15),(20,20),(14,21)),
        ((8,21),(4,14),(-1,12)),
        ((-8,12),(-13,7),(-12,-10))])
    _fill(f,H,outline,IVORY_SHADOW if far else IVORY,INK,2.)
    _fill(f,H,[(-12,-10),(-2,-12),(4,-3),(-1,12),(-8,10),(-12,4)],LILAC if far else IVORY_SHADOW,None)
    _line(f,H,[(-2,-12),(4,-3),(-1,12)],LILAC,1.3)
    _line(f,H,[(4,-3),(11,-7)],LILAC,1.15)
    _line(f,H,[(4,-3),(13,8)],LILAC,1.15)
    _line(f,H,[(16,-16),(20,-20)],IVORY,1.2)


def _face(f,P,q):
    o,c=q.open,q.coil
    # One expressive mask, stretching as its folds release. No faceplate.
    sx=.88+.16*o-.08*c; sy=.86+.25*o-.07*c
    def H(x,y): return P(5+x*sx,-8+y*sy-9*o+3*c)
    contour=_path((-31,-24),[
        ((-26,-39),(-9,-46),(9,-39)),
        ((24,-38),(36,-27),(37,-11)),
        ((43,1),(39,16),(26,26)),
        ((15,39),(-1,42),(-16,33)),
        ((-34,24),(-44,10),(-39,-7)),
        ((-37,-14),(-35,-19),(-31,-24))])
    _fill(f,H,contour,IVORY,INK,2.6)
    # Shadow on the turned-back plane, following the silhouette.
    shade=_path((-31,-24),[
        ((-37,-12),(-44,1),(-38,14)),
        ((-32,28),(-24,34),(-16,33)),
        ((-17,23),(-23,15),(-23,5)),
        ((-27,-7),(-24,-19),(-19,-26)),
        ((-21,-33),(-26,-32),(-31,-24))])
    _fill(f,H,shade,IVORY_SHADOW,None)
    _line(f,H,[(-29,-26),(-17,-32),(3,-34)],WHITE,1.7)
    # Half open it still smiles.
    wide=max(o*smoothstep((o-.25)/.45),.52*q.alarm,.30*q.hurt)
    blink=1.0
    if q.cycle:
        blink=1.-.93*max(0.,1.-abs((q.cycle/math.tau)-.76)/.065)
    # Far eye is smaller. The eyes use a continuous lid opening and separate
    # irises, so the surprise is readable even before the large silhouette.
    for ex,ey,rx in [(-9,-9,9.1),(19,-9,10.2)]:
        ry=(3.7+10.7*wide)*max(.12,blink)*(1-.22*c)
        pts = ellipse_points((ex, ey), (rx, ry), samples=36)
        _fill(f,H,pts,WHITE,INK,1.9)
        if ry>1.3:
            pupil=rx*(.58-.18*wide)
            pr=ry*(.84-.12*wide)
            _fill(f, H, ellipse_points((ex + 2.1, ey), (pupil, pr), samples=28), INK, None)
            _fill(f, H, ellipse_points((ex + 2.1, ey - pr * .38), (1.3, 1.35), samples=16), WHITE, None)
        brow=_path((ex-rx-1,ey-ry-3-6*wide),[((ex-5,ey-ry-6-9*wide),(ex+3,ey-ry-5-7*wide),(ex+rx,ey-ry-3-2*wide))])
        _line(f,H,brow,INK,3.1)
    # Tiny folded nose and two print-colored cheek accents.
    _fill(f,H,[(7,-4),(12,8),(4,7)],IVORY_SHADOW,None)
    _line(f,H,[(7,-4),(12,8),(7,7)],LILAC,1.0)
    for ex in (-22,29):
        _fill(f,H,[(ex-3,8),(ex+3,9),(ex+2,12),(ex-4,11)],(239,158,160,255),None)
    # A closed, slightly smug smile expands into a comic O-shaped shout.
    if wide<.10:
        _line(f,H,_path((-2,15),[((6,21),(17,20),(24,13))]),INK,2.3)
        _line(f,H,[(21,12),(25,14)],INK,1.4)
    else:
        x,y=10.,19.
        rx=5+10*wide; ry=2+13*wide
        mouth=_path((x-rx,y-1),[
            ((x-rx,y-ry),(x+rx*.68,y-ry*1.15),(x+rx,y-2)),
            ((x+rx*1.05,y+ry*.62),(x+rx*.4,y+ry),(x-1,y+ry)),
            ((x-rx*.78,y+ry*.93),(x-rx,y+ry*.3),(x-rx,y-1))])
        _fill(f,H,mouth,INK,None)
        if wide>.32:
            _fill(f,H,[(x-rx*.71,y-ry*.59),(x+rx*.65,y-ry*.62),(x+rx*.61,y-ry*.22),(x-rx*.65,y-ry*.22)],WHITE,None)
            _fill(f,H,_path((x-rx*.51,y+ry*.70),[((x-rx*.30,y+ry*.27),(x+rx*.35,y+ry*.22),(x+rx*.53,y+ry*.69)),((x+rx*.15,y+ry*.91),(x-rx*.24,y+ry*.91),(x-rx*.51,y+ry*.70))]),CORAL,None)


# The hiding places. Each is drawn about the middle of its foot. The dark in
# it is on `back`, behind the creature.

CARD, CARD_D, CARD_L = (204,158,98,255), (160,112,66,255), (232,196,140,255)
GAP = (30,22,38,255)


def _quad(f, X, x0, y0, x1, y1, fill, edge=INK, width=2.4):
    f.poly([X(x0,y0),X(x1,y0),X(x1,y1),X(x0,y1)], fill, edge, width)


def _peep(f, X, x, y, q):
    """Two eyes in the dark under a lid. They look one way, then the other."""
    if q.peek < .3: return
    t=q.cycle/math.tau
    look=-2.4 if t<.68 else 2.4
    for ex in (-9,9):
        f.oval(X(x+ex,y),6.2,5.4*q.peek,WHITE,None)
        f.oval(X(x+ex+look,y+.4),2.7,3.1*q.peek,INK,None)


def _flag(f, X, y, k):
    if k < .05: return
    f.line([X(4,y+6),X(9,y-34*k)],CARD_D,3.2)
    f.poly([X(9,y-34*k),X(36*k+9,y-29*k),X(31*k+9,y-12*k),X(7,y-15*k)],WHITE,INK,2.)
    if k > .8:
        f.line([X(22,y-28*k),X(21,y-21*k)],INK,3.); f.oval(X(20.4,y-17*k),1.7,1.7,INK,None)


def _carton(f, back, X, q):
    """A carton with holes for breath. Its two flaps go up."""
    w,h,l=39,62,q.lid
    _quad(f,X,-w,-h,w,0,CARD)
    _quad(f,X,w-13,-h+2,w-1.4,-1.4,CARD_D,None)
    _quad(f,X,-w+1.4,-h+1.4,-w+5,-1.4,CARD_L,None)
    _quad(f,X,-6,-h+1.4,6,-h+26,CARD_L,None)
    _quad(f,X,-w+9,-20,-w+27,-8,WHITE,CARD_D,1.4)
    for x in (-w+12,-w+17,-w+22): f.line([X(x,-17),X(x,-11)],INK,1.3)
    for x in (-15,0,15): f.oval(X(x,-h+34),3.6,3.6,GAP,None)
    if l > .02:
        # The mouth of the box, and a flap on each side.
        rise=min(1.,l*2.2)*15
        _quad(back,X,-w,-h-rise,w,-h+1,GAP)
        _peep(back,X,0,-h-rise*.46,q)
        a=math.radians(8+min(1.,l)*118)
        for side in (-1,1):
            base=(side*w,-h-(rise if l<.5 else rise*(1-l)))
            tip=(base[0]-side*w*math.cos(a),base[1]-w*math.sin(a)*.8)
            f.poly([X(*base),X(*tip),X(tip[0],tip[1]-6),X(base[0],base[1]-6)],CARD_L if side<0 else CARD,INK,2.2)
    else:
        _quad(f,X,-w-1,-h-6,w+1,-h,CARD_L); _quad(f,X,-6,-h-6,6,-h,WHITE,None)
    _flag(f,X,-h,q.flag)


def _bow(f, X, y, tilt=0.):
    for side in (-1,1):
        f.poly([X(0,y),X(side*9,y-15),X(side*24,y-16+tilt*side),X(side*21,y-3),X(side*8,y+1)],ROSE,INK,2.2)
        f.poly([X(side*4,y-2),X(side*12,y-10),X(side*18,y-10),X(side*15,y-4)],BERRY,None)
    f.oval(X(0,y-3),5.6,5.2,ROSE,INK,2.)


def _present(f, back, X, q):
    """A present in spotted paper. Its lid goes up in one piece."""
    w,h,l=37,50,q.lid
    _quad(f,X,-w,-h,w,0,TEAL)
    _quad(f,X,w-12,-h+1.4,w-1.4,-1.4,NAVY,None)
    for x,y in ((-27,-36),(-18,-14),(14,-32),(-26,-20),(15,-10)): f.oval(X(x,y),3.2,3.2,SUN,None)
    _quad(f,X,-6,-h,6,0,ROSE,None); f.line([X(-6,-h),X(-6,0)],BERRY,1.6); f.line([X(6,-h),X(6,0)],BERRY,1.6)
    rise=l*46
    if l > .02:
        _quad(back,X,-w+2,-h-min(rise,17),w-2,-h+1,GAP); _peep(back,X,0,-h-min(rise,17)*.5,q)
    def L(x,y):
        u,v=rot((x,y),-26*max(0.,l-.35)); return X(u-58*max(0.,l-.35),v-h-rise)
    _quad(f,L,-w-4,-14,w+4,0,CYAN); _quad(f,L,-6,-13,6,-1,ROSE,None); _bow(f,L,-14)
    _flag(f,X,-h,q.flag)


def _cake(f, back, X, q):
    """A birthday cake with one candle. The top layer goes up."""
    w,l=36,q.lid
    f.poly([X(-w-8,-5),X(w+8,-5),X(w+2,0),X(-w-2,0)],WHITE,INK,2.2)
    _quad(f,X,-w,-32,w,-5,(236,178,120,255))
    _quad(f,X,-w,-20,w,-15,CORAL,None)
    rise=l*40
    if l > .02:
        _quad(back,X,-w+3,-32-min(rise,17),w-3,-31,GAP); _peep(back,X,0,-32-min(rise,17)*.5,q)
    def L(x,y):
        u,v=rot((x,y),24*max(0.,l-.35)); return X(u+58*max(0.,l-.35),v-32-rise)
    _quad(f,L,-w,-22,w,0,(236,178,120,255))
    icing=[(-w-2,-28),(w+2,-28),(w+2,-13),(w-7,-8),(w-14,-15),(w-23,-7),(w-33,-14),(-1,-6),(-11,-14),(-20,-8),(-28,-14),(-w-2,-10)]
    f.poly([L(*p) for p in icing],IVORY,INK,2.2)
    for j,x in enumerate((-26,-14,14,26)): f.oval(L(x,-29),4.,4.,(ROSE,SUN)[j%2],INK,1.6)
    _quad(f,L,-3,-50,3,-28,CYAN); f.line([L(-3,-36),L(3,-41)],WHITE,2.)
    # The flame moves all the time, also when nobody looks.
    s=q.cycle*6
    dx,dy=1.8*math.sin(s),1.6*math.sin(s*1.0+1.1)
    f.poly([L(-4.5,-54),L(dx,-67-dy),L(4.5,-54),L(0,-50)],SUN,INK,1.8); f.poly([L(-2,-54),L(dx*.6,-60-dy),L(2,-54),L(0,-51.5)],WHITE,None)
    _flag(f,X,-32,q.flag)


FORMS = {'carton': _carton, 'present': _present, 'cake': _cake}


def _hide(f, back, q, form):
    foot=BODY_BOX[3]-q.hop
    tilt=7*q.shake*math.sin(q.cycle*9+.6)
    grow=min(1.,q.box)
    def X(x,y):
        u,v=rot((x*grow,y*grow),tilt); return CX+u,foot+v
    FORMS[form](f,back,X,q)


def render_frame(anim, i, n, form='carton'):
    """The dark of the hiding place, the creature, and the front of the place."""
    q=pose(anim,i,n)
    f,back=Canvas(FRAME_SIZE),Canvas(FRAME_SIZE)
    if q.box > .02:
        _hide(f,back,q,form)
    im=back.finish()
    if q.size > .03:
        im.alpha_composite(_creature(anim,q))
    im.alpha_composite(f.finish())
    return im


def _creature(anim,q):
    f=Canvas(FRAME_SIZE)
    _PEN[0]=.62+.38*q.size
    o,c,h=q.open,q.coil,q.strike
    flow=math.sin(q.cycle); flow2=math.cos(q.cycle)
    z=q.size
    cx=CX+5*q.move+10*h-10*c-7*q.hurt
    cy=CY+3.*flow*(1-q.box)+8*c-7*h
    # It comes up out of the mouth of its box, and goes down into it.
    cy=mix((cy,0.),(BODY_BOX[3]-58-92*z*(1-q.down)-q.hop,0.),smoothstep(q.box))[0]
    tilt=7*q.move+3.5*flow-18*c+7*h-15*q.hurt+q.turn
    def P(x,y):
        u,v=rot((z*x*(1+.09*c),z*y*(1-.13*c)),tilt)
        return (cx+u,cy+v)

    # Trailing folded ribbon: a tapering S made of two broad printed planes.
    tx=-9-13*o-10*q.move+4*flow
    tail=_path((-27,26),[
        ((-50,51),(-20,70),(tx-13,74)),
        ((tx+6,80),(tx-18,92),(tx-25,98)),
        ((tx+7,95),(tx+19,79),(tx+4,65)),
        ((-5,48),(10,42),(7,26))])
    _fill(f,P,tail,NAVY)
    _fill(f,P,_path((-27,26),[((-50,51),(-20,70),(tx-13,74)),((tx+6,80),(tx-18,92),(tx-25,98)),((tx-7,87),(tx+4,76),(tx-3,66)),((-32,55),(-20,45),(-8,32))]),CYAN,None)
    _line(f,P,_path((-22,36),[((-37,54),(-14,64),(tx+1,70)),((tx+8,80),(tx-6,88),(tx-18,93))]),K.shade(CYAN,1.55),1.6)

    # Far arm unfurls from a folded side panel, behind the paper mantle.
    far_closed=[(-20,5),(-37,8),(-43,20),(-35,27),(-38,31)]
    far_open=[(-25,8),(-44,-10),(-55,-1),(-70,-21),(-78,-32)]
    far=[mix(a,b,o) for a,b in zip(far_closed,far_open)]
    _ribbon(f,P,far,[10,8,10,8,7],TEAL,NAVY)
    _hand(f,P,far[-1],.22+.60*o,150+28*o,True)

    # Main folded stock, not a radial star. The broad faces form an origami
    # mantle that opens into five individually hinged paper fans.
    body=[(-47,-15),(-34,-45),(-12,-54),(22,-44),(43,-23),(44,12),(28,40),(-8,57),(-36,39),(-52,9)]
    expanded=[(-53,-11),(-42,-42),(-16,-49),(29,-39),(49,-17),(48,17),(30,45),(-6,61),(-42,40),(-61,8)]
    shell=[mix(a,b,o) for a,b in zip(body,expanded)]
    _fill(f,P,shell,NAVY,INK,2.8)
    _fill(f,P,[shell[0],shell[1],shell[2],(0,-8),(-17,24),shell[-2],shell[-1]],TEAL,None)
    _fill(f,P,[shell[2],shell[3],shell[4],(23,8),(1,18),(0,-8)],VIOLET,None)
    _fill(f,P,[shell[-2],(-17,24),(1,18),(23,8),shell[5],shell[6],shell[7]],BERRY,None)
    _line(f,P,[shell[1],shell[2],(0,-8)],K.shade(TEAL,1.55),2.)

    # Large, asymmetric paper fan with a recurved crest; each flap hinges
    # from its resting shape into a single, connected open silhouette.
    folds=[
        ([(-42,-20),(-44,-46),(-9,-35),(-16,8)], [(-42,-17),(-86,-59),(-39,-54),(-15,10)], CYAN,NAVY),
        ([(-32,-32),(-18,-68),(8,-41),(-2,-10)], [(-32,-28),(-51,-100),(11,-56),(1,-7)], VIOLET,PURPLE),
        ([(-4,-40),(20,-58),(36,-30),(10,-12)], [(-6,-42),(17,-100),(47,-52),(13,-10)], SUN,OCHRE),
        ([(20,-31),(46,-31),(49,-1),(21,7)], [(27,-35),(76,-65),(61,-17),(22,9)], ROSE,BERRY),
        ([(-44,4),(-56,24),(-25,37),(-16,17)], [(-46,3),(-89,19),(-48,52),(-12,23)], ROSE,BERRY),
        ([(-27,28),(-30,53),(5,56),(4,28)], [(-30,28),(-51,77),(9,64),(7,26)], SUN,OCHRE),
    ]
    for j,(closed,opened,light,dark) in enumerate(folds):
        flutter=1.4*math.sin(q.cycle+j*.93)*(1-o)
        _opening_fold(f,P,o,closed,opened,light,dark,flutter,c)
    # Front fold below the mask is a single cream-paper edge and blue reverse.
    _fill(f,P,[(-42,15),(-18,35),(8,43),(30,25),(21,49),(-8,58),(-35,39)],TEAL)
    _fill(f,P,[(-42,15),(-18,35),(8,43),(-8,52),(-35,39)],CYAN,None)
    _line(f,P,[(-42,15),(-18,35),(8,43),(30,25)],IVORY,1.8)

    # Near arm opens outward as the face opens, from the bottom of the mask
    # so it never covers the eyes. A full-width paper strip visibly unfolds.
    near_closed=[(24,22),(39-4*c,25),(43-8*c,33-5*c),
                 (38-10*c,40-14*c),(31-7*c,45-24*c)]
    # The hand retracts into a lower open-arm pose during the held reveal;
    # full extension is reserved for the strike, not the lingering display.
    if anim == 'attack_side':
        near_open=[(25,23),(46+5*h,39-5*h),(53+12*h,33-18*h),
                   (71+12*h,39-11*h),(88+29*h,32-13*h)]
    else:
        near_open=[(25,23),(51,34),(65,15),(83,28),(105+12*h,13+6*h)]
    near=[mix(a,b,o) for a,b in zip(near_closed,near_open)]
    _ribbon(f,P,near,[11,10,11,10,8],ROSE,BERRY)
    _hand(f,P,near[-1],.28+.72*o,-20-9*h-38*c)
    _face(f,P,q)

    # A handful of paper chips with motion tied to the unfolding. These are
    # visual accents, not collision geometry. Use a short, strong ink swoosh.
    if 0<q.scatter<1:
        u=q.scatter; life=math.sin(math.pi*u)**.7
        for j,(a,r,col) in enumerate([(-144,98,CYAN),(-109,116,SUN),(-66,111,ROSE),(-32,120,SUN),(15,125,CYAN),(59,105,ROSE),(128,100,SUN)]):
            x,y=polar(54+(r-54)*u,a); y+=22*u*u
            size=(4.0+2.0*(j%3))*life
            pts=[add((x,y),rot(v,a+130*u)) for v in [(-size,-size*.42),(size*.8,-size*.42),(size,size*.42),(-size*.65,size*.65)]]
            _fill(f,P,pts,col,INK,.8)
        if h>.18:
            # Accent the moving hand without placing rays ahead of the hitbox.
            # The parallel tapered strokes follow the direction of extension.
            for j,(dx,dy) in enumerate(((0,-26),(8,-33),(-4,28))):
                x=near[-1][0]+dx; y=near[-1][1]+dy
                extent=(12+5*(j%2))*h
                _fill(f,P,[(x-extent,y+2),(x+3,y-1),(x-extent*.36,y-3)],IVORY if j==0 else SUN,None)
    im=f.finish()
    # The color goes out of the paper as the folds get tight, and all of it
    # comes back with the strike.
    alpha=im.getchannel('A')
    im=ImageEnhance.Color(im).enhance(q.ink)
    im.putalpha(alpha)
    return im


def _body_metrics(w,h):
    return body_metrics_for_box(BODY_BOX,w,h)


def _target(name, form, title):
    meta=copy.deepcopy(ACTOR_METADATA)
    meta['actor'].update(character_id=name, display_name=title)

    def render(out_dir: str | Path, **opts):
        outputs=build_sheet(target=name,rows=ROWS,render_fn=lambda anim,i,n: render_frame(anim,i,n,form),
            out_dir=Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False,
            actor_metadata=meta,body_metrics_fn=_body_metrics,
            animation_key_map={row:row for row,_,_ in ROWS})
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')]
    return {'render': render, 'actor_metadata': meta}


#: One target for each thing that it hides as.
TARGETS = {
    TARGET_NAME: _target(TARGET_NAME, 'carton', 'Surprise Elemental'),
    'surprise_elemental_present': _target('surprise_elemental_present', 'present', 'Surprise Elemental'),
    'surprise_elemental_cake': _target('surprise_elemental_cake', 'cake', 'Surprise Elemental'),
}
