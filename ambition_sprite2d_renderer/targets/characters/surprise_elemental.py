"""The Element of Surprise: a living piece of folded comic-book art.

It floats about, small and pale, and is easy to miss. When it sees somebody the
color comes into it. Its strike is the surprise: the folds go tight, and then it
is almost twice as large. On defeat it folds itself into a note that flutters to
the floor.

`surprise_elemental_box` is the same one in a carton, for a second meeting: its
lid goes up now and then, and two eyes look out.

It is a jester of folded paper: a mask of one creased sheet with half-shut eyes,
a crest of five leaves in the order of the rainbow, a pleated ruff, and a
streamer for a tail. Its arms are accordion folds that stretch; they are not
rigid bones. One heavy line goes round the figure. The burst is art, not a new
hitbox.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
import math
from pathlib import Path

from PIL import Image, ImageEnhance, ImageFilter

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
FRAME_SIZE = (390, 390)
CX, CY = 165., 226.
#: The box of the body, about the creature that floats. Its carton stands
#: on the bottom of it.
BODY_BOX = (CX-42, CY-42, CX+42, CY+52)
#: The creature's size when nobody is there, near its foe, when it is tight, and
#: when it strikes.
QUIET, SMALL, TIGHT, BIG = .52, .64, .50, 1.10
WINDUP, ACTIVE, RECOVER = .38, .19, .76
TOTAL = WINDUP + ACTIVE + RECOVER
A, B = WINDUP / TOTAL, (WINDUP + ACTIVE) / TOTAL
CONTACT_START = .41 / TOTAL
# The visual reveal outlasts the damage window, without extending recovery.
REVEAL_HOLD_S = .30
HOLD_END = B + REVEAL_HOLD_S / TOTAL
# `perch` is the row for a flyer that keeps still, and `fly` for one that moves.
# `fight_idle` is the row for a body near its foe.
ROWS = [('idle', 44, 70), ('perch', 44, 70), ('fight_idle', 20, 65), ('fly', 20, 50), ('walk', 20, 50), ('run', 20, 40),
        ('notice', 13, 40), ('windup', 13, 34), ('attack_side', 41, 33), ('attack_down', 41, 33),
        ('hit', 9, 55), ('death', 34, 55), ('death_idle', 1, 200)]
LOOPS = {'idle', 'perch', 'fight_idle', 'fly', 'walk', 'run'}
TRAITS = ['enemy', 'art', 'elemental', 'paper', 'surprise', 'floating']
ACTOR_METADATA = K.enemy_metadata(TARGET_NAME, 'Surprise Elemental', 'Floating',
    'Floating', 'Light', 'Fly', TRAITS,
    'A folded paper trickster in loud printed colors. It floats about small and pale, and swells into a theatrical pop-up creature when it strikes.')
ACTOR_METADATA['tags'] = TRAITS
ACTOR_METADATA['actions'] = {'default_preset': 'surprise_elemental_pop'}
ACTOR_METADATA['gameplay_description'] = 'Floats about, easy to miss. It draws its folds tight and pale, then unfolds to almost twice its size with a diving swipe. Confetti is visual only.'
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
    #: The note it ends as, and how far the note is on its way to the floor.
    note: float = 0.
    fall: float = 0.
    ink: float = .92
    turn: float = 0.
    #: How far the creature is down in its box: 1 is all of it.
    down: float = 0.


def pose(anim, i, n, boxed=False):
    t = phase(i, n, anim in LOOPS)
    p = math.tau * (t % 1.)
    k = lambda *keys: track(t, list(keys))
    if anim in ('idle', 'perch') and boxed:
        # Nothing at all, and then two eyes under the lid.
        up = k((0,0),(.50,0),(.57,1),(.80,1),(.85,0),(1,0))
        return Pose(p, size=0., box=1., lid=.30*up, peek=up, shake=.35*math.sin(math.pi*min(1.,max(0.,(t-.44)/.06))))
    if anim in ('idle', 'perch'): return Pose(p, open=.03, size=QUIET, ink=.26)
    if anim == 'fight_idle': return Pose(p, open=.22+.05*math.sin(p))
    if anim in ('fly', 'walk', 'run'): return Pose(p, open=.12, move=1. if anim == 'run' else .65, size=.58, ink=.70)
    if anim == 'notice' and boxed:
        # The box jumps, the lid flies off, and it is out.
        return Pose(p, size=k((0,0),(.28,.12),(.55,.92),(.75,.60),(1,SMALL)), open=k((0,0),(.3,0),(.55,.9),(.8,.15),(1,.22)),
                    alarm=k((0,1),(.7,1),(1,.3)), down=k((0,1),(.28,.9),(.6,0),(1,0)),
                    box=k((0,1),(.62,1),(.86,0),(1,0)), lid=k((0,0),(.2,.1),(.36,1),(1,1)), shake=max(0.,1-t/.3), hop=16*math.sin(math.pi*min(1.,t/.34)),
                    scatter=k((0,0),(.3,0),(1,1)))
    if anim == 'notice':
        # It sees you: every fold stands up, and the color comes in.
        return Pose(p, size=k((0,QUIET),(.35,.80),(.7,.60),(1,SMALL)), open=k((0,.03),(.35,.62),(.75,.12),(1,.22)),
                    alarm=k((0,0),(.25,1),(.7,1),(1,.2)), ink=k((0,.26),(.4,1),(1,.92)))
    if anim == 'windup':
        c = k((0,0),(.8,1),(1,1))
        return Pose(coil=c, alarm=.12*t, open=.22*(1-c), size=SMALL+(TIGHT-SMALL)*c, ink=.92-.70*c)
    if anim in ('attack_side', 'attack_down'):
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
        if not boxed:
            # One more surprise, for itself. It goes round and round, and is a
            # note that comes down from side to side.
            return Pose(size=k((0,SMALL),(.09,.98),(.18,.84),(.42,.12),(.45,0),(1,0)), open=k((0,.2),(.09,1),(.2,.9),(.42,0),(1,0)),
                        alarm=1., turn=640*k((0,0),(.16,0),(.42,1),(1,1))**2, scatter=k((0,0),(.05,.05),(.6,1),(1,1)), note=smoothstep((t-.38)/.06), fall=max(0.,min(1.,(t-.44)/.42)))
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


def _spike(f, P, root, angle, length, width, light, dark, bend=0.):
    """One folded leaf of the crest: two planes about a ridge, and a pale edge
    on the side of the light."""
    along,side=polar(1.,angle),polar(1.,angle+90)
    at=lambda u,v: (root[0]+along[0]*u*length+side[0]*(v*width+bend*u*u), root[1]+along[1]*u*length+side[1]*(v*width+bend*u*u))
    left,right,tip,foot,mid=at(.42,-.62),at(.42,.62),at(1,0),at(0,0),at(.46,.06)
    _fill(f,P,[at(0,-.40),left,tip,right,at(0,.40)],light,INK,1.7)
    _fill(f,P,[foot,mid,tip,right,at(0,.40)],dark,None)
    _line(f,P,[foot,mid,tip],INK,1.1)
    _line(f,P,[at(.06,-.36),at(.42,-.52),at(.90,-.05)],K.shade(light,1.55),1.7)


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


def _hand(f,P,center,size,angle,spread=1.,far=False):
    """A paper mitt with three fat fingers and a thumb."""
    def H(x,y):
        u,v=rot((x*size,y*size),angle)
        return P(center[0]+u,center[1]+v)
    zoom=math.dist(H(0,0),H(1,0))
    skin,shade=(IVORY_SHADOW,LILAC) if far else (IVORY,IVORY_SHADOW)
    tips=[polar(25.5,a*spread) for a in (-36,-1,34)]+[polar(20.,-64-38*spread)]
    roots=[(5,-6),(7,0),(5,6),(-1,-6)]
    for grow,color in ((4.6,INK),(0.,skin)):
        for (x,y),(rx,ry) in zip(tips,roots):
            f.line([H(rx,ry),H(x,y)],color,(8.6+grow)*zoom)
        f.oval(H(0,0),(10.6+grow/2)*zoom,(11.2+grow/2)*zoom,color,None)
    f.oval(H(-3,4),6.4*zoom,5.4*zoom,shade,None)
    # The cuff is one more fold.
    _fill(f,H,[(-15,-10),(-7,-12),(-6,12),(-15,10)],SUN if not far else OCHRE,INK,1.8)


def _face(f,P,q):
    """A mask of one folded sheet: a ridge from the brow to the chin, a dark
    side and a bright side. Its jaw drops when it opens."""
    o,c=q.open,q.coil
    wide=max(o*smoothstep((o-.25)/.45),.55*q.alarm,.45*q.hurt)
    drop=19*wide; tall=5*wide
    def H(x,y): return P(4+x*(1-.07*c),-12+y*(1-.08*c))
    top,chin=(2,-41-tall),(5,33+drop)
    rim=[(-25,-37-tall),top,(29,-37-tall),(40,-16),(36,8+drop*.4),(22,26+drop*.85),chin,(-14,25+drop*.85),(-31,7+drop*.4),(-35,-15)]
    _fill(f,H,rim,IVORY,INK,2.2)
    ridge=[top,(-4,-20),(-1,4),chin]
    _fill(f,H,[*ridge,*rim[7:],rim[0]],IVORY_SHADOW,None)
    # The folded corners of the sheet.
    _fill(f,H,[rim[2],rim[3],(24,-27-tall)],WHITE,None)
    _fill(f,H,[rim[4],rim[5],(23,9+drop*.5)],(246,206,190,255),None)
    _fill(f,H,[rim[7],rim[8],(-19,8+drop*.5)],(206,150,160,255),None)
    _line(f,H,[top,(-4,-20)],LILAC,1.3)
    t=q.cycle/math.tau
    blink=1.-max(0.,1.-abs(t-.76)/.05) if q.cycle and wide < .3 else 1.
    # A sly half lid at rest. The lids go right up for a surprise.
    lid=max(.0,(.52-.62*wide+.30*c)) if blink > .4 else .98
    for k,(ex,rx) in enumerate(((-15,10.2),(17,12.6))):
        ey,ry=-9-3*wide,11.4+5.6*wide
        rx+=1.6*wide
        ball=ellipse_points((ex,ey),(rx,ry),samples=40)
        _fill(f,H,ball,WHITE,INK,2.1)
        small=1-.36*wide
        px,py=ex+3.0*(1-wide)+.6,ey+1.6*(1-wide)
        _fill(f,H,ellipse_points((px,py),(6.6*small,7.6*small),samples=30),VIOLET,None)
        _fill(f,H,ellipse_points((px+.4,py),(4.4*small,5.6*small),samples=26),INK,None)
        _fill(f,H,ellipse_points((px-1.6,py-2.8*small),(1.9,2.1),samples=16),WHITE,None)
        if lid > .03:
            # The lid is a flap of the crest's violet, lower at the nose.
            line=ey-ry+2*ry*lid
            inner=1 if k==0 else -1
            cover=[pt for pt in ball if pt[1] < line+inner*(pt[0]-ex)*.20]
            if len(cover) > 2:
                cover.sort(key=lambda pt: math.atan2(pt[1]-ey,pt[0]-ex) if pt[1]<ey or pt[0]>ex else math.atan2(pt[1]-ey,pt[0]-ex)-math.tau)
                _fill(f,H,cover,(150,118,204,255),INK,1.9)
        lift=ry+6+9*wide-3*c
        slant=(3.2-5.5*wide)*(1 if k==0 else -1)
        _line(f,H,[(ex-rx*.85,ey-lift-slant*.6),(ex,ey-lift-2.4-2*wide),(ex+rx*.85,ey-lift+slant*.6)],INK,3.6)
    # The mouth: a long sly grin, or a shout with paper-cut teeth.
    if wide < .12:
        _line(f,H,_path((-13,13),[((-4,22),(17,23),(29,8))]),INK,2.7)
        _line(f,H,[(26,5),(31,8),(31,12)],INK,2.0)
        _fill(f,H,[(6,19.4),(13,19.0),(10,24.6)],WHITE,INK,1.3)
    else:
        x,y=6.,15+drop*.42
        rx,ry=11+7*wide,4+15*wide
        jaw=_path((x-rx,y-ry*.55),[((x-rx*.3,y-ry*.95),(x+rx*.5,y-ry*.95),(x+rx,y-ry*.55)),((x+rx*1.12,y+ry*.5),(x+rx*.6,y+ry),(x,y+ry)),((x-rx*.6,y+ry),(x-rx*1.12,y+ry*.5),(x-rx,y-ry*.55))])
        _fill(f,H,jaw,INK,INK,2.)
        if wide > .3:
            _fill(f,H,_path((x-rx*.62,y+ry*.62),[((x-rx*.3,y+ry*.12),(x+rx*.35,y+ry*.12),(x+rx*.62,y+ry*.62)),((x+rx*.3,y+ry*.96),(x-rx*.3,y+ry*.96),(x-rx*.62,y+ry*.62))]),ROSE,None)
        teeth=[]
        for j in range(6):
            a=x-rx*.86+j*rx*1.72/5
            teeth.append((a,y-ry*.62-ry*.16*math.sin(math.pi*j/5)))
            if j<5: teeth.append((a+rx*.172,y-ry*.62+ry*.40*(1+.25*math.sin(math.pi*(j+.5)/5))))
        _fill(f,H,teeth,WHITE,None)


def _ruff(f,P,o,c,flow,front):
    """The pleated collar. Its back half is behind the head."""
    rx,ry=30+20*o-5*c,9+9*o
    n=10
    edge=[]
    for j in range(n+1):
        a=math.pi*(j/n)+(0. if front else math.pi)
        reach=1.0 if j%2==0 else .86
        edge.append((3+rx*reach*math.cos(a),25+5*o+(ry*reach*math.sin(a))+1.2*math.sin(flow+j)*o))
    hub=lambda j: (3+rx*.34*math.cos(math.pi*(j/n)+(0. if front else math.pi)),22+4*o)
    for j in range(n):
        color=(SUN,ROSE)[j%2]
        _fill(f,P,[hub(j),edge[j],edge[j+1],hub(j+1)],color,INK if front else None,1.0)
    _line(f,P,edge,INK,1.9)
    if front:
        _line(f,P,[(x,y-1.6) for x,y in edge[1:-1]],IVORY,1.2)


def _streamer(f,P,start,q,flow):
    """The tail: a paper streamer that zigzags to a forked end."""
    n=6
    points=[]
    for j in range(n+1):
        u=j/n
        points.append((start[0]+(9.5-5*u)*(1 if j%2 else -1)*(1-.25*q.coil)+(13*math.sin(flow-u*3.8)-16*q.move-5*q.open)*u, start[1]+58*u*(1-.34*q.coil)))
    w=lambda j: 8.2-5.0*j/n
    for j in range(n-1,-1,-1):
        a,b=points[j],points[j+1]
        color=CYAN if j%2==0 else NAVY
        _fill(f,P,[(a[0],a[1]-w(j)),(b[0],b[1]-w(j+1)),(b[0],b[1]+w(j+1)),(a[0],a[1]+w(j))],color,INK,1.5)
        if j%2==0: _line(f,P,[(a[0],a[1]-w(j)+1.8),(b[0],b[1]-w(j+1)+1.8)],K.shade(CYAN,1.5),1.3)


# The carton. It is drawn about the middle of its foot. The dark in it is on
# `back`, behind the creature.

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


def _note(f, q):
    """The folded note. It rocks as it falls, and lies flat."""
    u=q.fall
    swing=math.sin(u*math.tau*1.5)*(1-u)
    at=(CX+30*swing, CY+(BODY_BOX[3]-5-CY)*u)
    flat=1-.72*smoothstep((u-.86)/.14)
    def X(x,y):
        a,b=rot((x*q.note,y*q.note*flat),-26*swing); return at[0]+a,at[1]+b
    f.poly([X(-15,-11),X(15,-11),X(15,11),X(-15,11)],IVORY,INK,2.2)
    f.poly([X(-15,-11),X(0,2),X(15,-11)],SUN,INK,1.8)
    f.poly([X(7,11),X(15,3),X(15,11)],ROSE,INK,1.4)


def _hide(f, back, q):
    foot=BODY_BOX[3]-q.hop
    tilt=7*q.shake*math.sin(q.cycle*9+.6)
    grow=min(1.,q.box)
    def X(x,y):
        u,v=rot((x*grow,y*grow),tilt); return CX+u,foot+v
    _carton(f,back,X,q)


def render_frame(anim, i, n, boxed=False):
    """The dark in the carton, the creature, and the front of the carton."""
    q=pose(anim,i,n,boxed)
    f,back=Canvas(FRAME_SIZE),Canvas(FRAME_SIZE)
    if q.box > .02:
        _hide(f,back,q)
    if q.note > .02:
        _note(f,q)
    im=back.finish()
    if q.size > .03:
        im.alpha_composite(_creature(anim,q))
    im.alpha_composite(f.finish())
    return im


def _outline(f, z):
    """One heavy line about the whole figure, under it. The lines inside are
    thinner, so it reads as one shape."""
    reach=f.s*(.45+1.3*z)
    soft=f.image.getchannel('A').filter(ImageFilter.GaussianBlur(reach)).point(lambda a: min(255,max(0,(a-26)*9)))
    under=Image.new('RGBA',f.image.size,INK); under.putalpha(soft)
    under.alpha_composite(f.image)
    f.image.paste(under)


def _creature(anim,q):
    f=Canvas(FRAME_SIZE)
    _PEN[0]=.62+.38*q.size
    o,c,h=q.open,q.coil,q.strike
    flow=math.sin(q.cycle); flow2=math.cos(q.cycle)
    z=q.size
    drop = anim == 'attack_down'
    cx=CX+5*q.move+10*h-10*c-7*q.hurt
    cy=CY+3.*flow*(1-q.box)+8*c-7*h
    # It comes up out of the mouth of its box, and goes down into it.
    cy=mix((cy,0.),(BODY_BOX[3]-58-92*z*(1-q.down)-q.hop,0.),smoothstep(q.box))[0]
    tilt=7*q.move+3.5*flow-18*c+7*h-15*q.hurt+q.turn
    if drop:
        # Rise as the folds close. Both hands open below the mask.
        cx,cy,tilt=CX,CY-14*c-8*h,0.
    def P(x,y):
        u,v=rot((z*x*(1+.09*c),z*y*(1-.13*c)),tilt)
        return (cx+u,cy+v)

    # From the back: the tail, the far arm, the crest, the back of the ruff.
    _streamer(f,P,(1,50+4*o),q,q.cycle)
    far_closed=[(-14,32),(-27,37),(-34,30),(-30,40),(-38,42)]
    far_open=[(-18,28),(-38,18),(-46,-2),(-62,-8),(-74,-30)]
    if drop:
        far_closed=[(-14,32),(-39,24),(-30,12),(-42,8),(-38,0)]
        far_open=[(-18,28),(-46,49),(-29,45+18*h),(-42,57+23*h),(-21,60+38*h)]
    far=[mix(a,b,o) for a,b in zip(far_closed,far_open)]
    _ribbon(f,P,far,[8,8,9,8,6],TEAL,NAVY)
    _hand(f,P,far[-1],.62+.34*o,(250-146*o if drop else 206+28*o),.86+.24*o,True)
    # The crest is a fan in the order of the rainbow. The short leaves between
    # the long ones are seen when it opens.
    for j,(a,b,color,dark) in enumerate(((-152,-160,ROSE,BERRY),(-121,-124,SUN,OCHRE),(-88,-88,CORAL,(176,56,92,255)),(-55,-52,CYAN,TEAL),(-24,-16,VIOLET,PURPLE))):
        if j<4 and o>.35:
            mid=(b+(-124,-88,-52,-16)[j])/2
            _spike(f,P,(4,-14),mid,52+34*smoothstep((o-.35)/.4),20,NAVY,PURPLE,2*flow)
    for j,(a,b,color,dark) in enumerate(((-150,-162,VIOLET,PURPLE),(-24,-14,ROSE,BERRY),(-120,-126,TEAL,NAVY),(-54,-50,CORAL,(184,52,84,255)),(-87,-88,SUN,OCHRE))):
        shut=(56,54,66,63,72)[j]; full=(92,88,112,106,122)[j]
        length=(shut+(full-shut)*o)*(1-.20*c)
        turn=a+(b-a)*o+2.2*math.sin(q.cycle+j*1.3)*(1-.6*o)-7*q.move
        # The folds lie back when it is tight.
        turn+=(-100-turn)*.42*c
        _spike(f,P,(3,-12),turn,length,25+13*o,color,dark,(3*math.sin(q.cycle+j)-9*q.move)*(1-o))
    _ruff(f,P,o,c,q.cycle,False)

    # The coat: one kite of two planes, and a button.
    hem=57+3*o
    _fill(f,P,[(-17,26),(22,26),(19,41),(2,hem),(-15,41)],TEAL,INK,2.)
    _fill(f,P,[(3,26),(22,26),(19,41),(2,hem)],NAVY,None)
    _line(f,P,[(3,30),(2,hem)],INK,1.2)
    _fill(f,P,[(3,38),(8,43),(3,48),(-2,43)],SUN,INK,1.4)

    near_closed=[(20,33),(33,38-3*c),(38-5*c,28),(33-6*c,37-4*c),(41-12*c,40-8*c)]
    # The hand draws back for the held reveal. It is at full reach only in the
    # strike.
    if q.strike or q.scatter:
        near_open=[(22,31),(44+4*h,41-6*h),(54+11*h,28-10*h),(70+13*h,41-14*h),(88+25*h,31-12*h)]
    else:
        near_open=[(22,31),(44,42),(56,22),(74,32),(92+12*h,14)]
    if drop:
        near_closed=[(-x,y) for x,y in far_closed]
        near_open=[(-x,y) for x,y in far_open]
    near=[mix(a,b,o) for a,b in zip(near_closed,near_open)]
    _ribbon(f,P,near,[8,9,10,9,7],ROSE,BERRY)
    _ruff(f,P,o,c,q.cycle,True)
    _face(f,P,q)
    _hand(f,P,near[-1],.62+.46*o,(-70+146*o if drop else -14-6*h-26*c),.86+.19*o)

    # A handful of paper chips with motion tied to the unfolding. These are
    # visual accents, not collision geometry. Use a short, strong ink swoosh.
    if 0<q.scatter<1:
        u=q.scatter; life=math.sin(math.pi*u)**.7
        for j,(a,r,col) in enumerate([(-144,98,CYAN),(-109,116,SUN),(-66,111,ROSE),(-32,120,SUN),(15,125,CYAN),(59,105,ROSE),(128,100,SUN)]):
            x,y=polar(54+(r-54)*u,a); y+=22*u*u
            size=(4.0+2.0*(j%3))*life
            pts=[add((x,y),rot(v,a+130*u)) for v in [(-size,-size*.42),(size*.8,-size*.42),(size,size*.42),(-size*.65,size*.65)]]
            _fill(f,P,pts,col,INK,.8)
        if h>.18 and drop:
            for side in (-1,1):
                x,y=side*56,near[-1][1]
                _fill(f,P,[(x-3,y-24*h),(x+2,y-17*h),(x,y+4)],SUN,None)
        elif h>.18:
            # Accent the moving hand without placing rays ahead of the hitbox.
            # The parallel tapered strokes follow the direction of extension.
            for j,(dx,dy) in enumerate(((0,-26),(8,-33),(-4,28))):
                x=near[-1][0]+dx; y=near[-1][1]+dy
                extent=(12+5*(j%2))*h
                _fill(f,P,[(x-extent,y+2),(x+3,y-1),(x-extent*.36,y-3)],IVORY if j==0 else SUN,None)
    _outline(f,z)
    im=f.finish()
    # The color goes out of the paper as the folds get tight, and all of it
    # comes back with the strike.
    alpha=im.getchannel('A')
    im=ImageEnhance.Color(im).enhance(q.ink)
    im.putalpha(alpha)
    return im


def _body_metrics(w,h):
    return body_metrics_for_box(BODY_BOX,w,h)


def _target(name, boxed, title):
    meta=copy.deepcopy(ACTOR_METADATA)
    meta['actor'].update(character_id=name, display_name=title)

    def render(out_dir: str | Path, **opts):
        outputs=build_sheet(target=name,rows=ROWS,render_fn=lambda anim,i,n: render_frame(anim,i,n,boxed),
            out_dir=Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False,
            actor_metadata=meta,body_metrics_fn=_body_metrics,
            animation_key_map={row:row for row,_,_ in ROWS})
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')]
    return {'render': render, 'actor_metadata': meta}


TARGETS = {
    TARGET_NAME: _target(TARGET_NAME, False, 'Surprise Elemental'),
    'surprise_elemental_box': _target('surprise_elemental_box', True, 'A Box'),
}
