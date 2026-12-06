"""Periodic environmental motion in the shared logical-pixel VFX space.

A cycle is sampled on [0, 1). Falling particles recycle only while invisible;
all other motion is periodic without reseeding. The fountains use ballistic
paths with a stationary source and landing surface, not a scaling plume.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
import random

from .fx_motion import Effect, Point, RGB, polar
from .material_bursts import LiquidMaterial, LiquidSurface, mix
from .rig import smoothstep

TAU = math.tau
WATER = LiquidMaterial((25, 81, 119), (50, 158, 207), (149, 232, 249), (244, 255, 255))


@dataclass(frozen=True)
class Jet:
    reach: float
    height: float
    width: float
    offset: float
    phase: float


JETS = (
    Jet(-30., 58., 1.6, -1.8, .12), Jet(34., 56., 1.7, 1.8, .61),
    Jet(-45., 36., 2.2, -2.6, .37), Jet(44., 40., 2.1, 2.6, .83),
    Jet(-12., 76., 2.0, -.8, .28), Jet(15., 71., 2.1, .8, .76),
)


def jet_point(origin: Point, jet: Jet, u: float, phase: float) -> Point:
    """Parabolic flight with restrained travelling disturbances on the jet."""
    # The envelope vanishes at the vent and landing: these two points
    # never slide as the flow animates.
    bow = 4*u*(1-u)
    wave = TAU*(2*phase-2.0*u+jet.phase)
    return (origin[0]+jet.offset+jet.reach*u+1.35*bow*math.sin(wave),
            origin[1]-jet.height*bow+.9*bow*math.sin(wave+.6))


def _envelope(u: float, enter: float = .12, exit: float = .16) -> float:
    return smoothstep(u/enter)*smoothstep((1-u)/exit)


def paint_water_fountain(c: Effect, p: float, origin: Point) -> None:
    """Six coherent jets, moving caustic highlights, spray and impact ripples."""
    p %= 1.
    # A thin, shared receiving surface (not an authored basin or shadow).
    # Its gently uneven perimeter joins the six impact sites without turning
    # each landing into an independent circular splash marker.
    pool=[]
    for i in range(96):
        a=TAU*i/96
        r=1+.027*math.sin(7*a+TAU*p)+.018*math.sin(11*a-TAU*2*p)
        pool.append((origin[0]+52*r*math.cos(a),origin[1]+3.3*r*math.sin(a)+1.1))
    c.poly(pool,(48,134,176),.35)
    c.arc((origin[0],origin[1]+1.1),51.,.08,2.96,.72,WATER.light,.53,aspect=.064)
    # Each impact has its own concentric waves, superimposed on this surface.
    for j, jet in enumerate(JETS):
        landing = jet_point(origin, jet, 1., p)
        for k in range(3):
            age = (p*2+k/3+jet.phase) % 1.
            a = _envelope(age, .14, .4)*.68
            c.arc(landing, 2+6.4*age, .25, 2.6, 1.15-.65*age,
                  WATER.light, a, aspect=.35, core=WATER.shine)
            c.arc(landing, 2+6.4*age, 3.35, 2.5, .8,
                  WATER.middle, a*.66, aspect=.35)
        c.ellipse((landing[0],landing[1]-.3),2.3,.92,WATER.middle,.33)
    # Two depth groups avoid a flat bundle at the centre, but the streams
    # within each group share the liquid material and actual surface folds.
    for group in (JETS[:2], JETS[2:]):
        surface=LiquidSurface(c)
        for jet in group:
            us=[i/64 for i in range(65)]
            pts=[jet_point(origin,jet,u,p) for u in us]
            widths=[jet.width*(.77+.23*math.sin(math.pi*u))*(1-.49*u)
                    *(1+.12*math.sin(TAU*(2*p-2*u+jet.phase))) for u in us]
            surface.ribbon(pts,widths)
            for k in range(5):
                u=(2*p+k/5+jet.phase)%1.
                end=min(1.,u+.12)
                if end-u>.015:
                    surface.fold([jet_point(origin,jet,u+(end-u)*i/8,p) for i in range(9)],
                                 .85,.73*_envelope(u,.09,.12))
        surface.finish(WATER,.89 if group==JETS[2:] else .69)
    # Individual water packets travel down the same curves, and little
    # droplets detach near their crests. None is teleported while visible.
    drops=LiquidSurface(c)
    for j,jet in enumerate(JETS):
        for k in range(5):
            u=(p*2+k/5+jet.phase)%1.
            a=_envelope(u,.09,.16)
            x,y=jet_point(origin,jet,u,p)
            vx=jet.reach
            vy=-4*jet.height*(1-2*u)
            angle=math.atan2(vy,vx)
            # Highlights slide along the curved water column.
            c.ribbon([polar((x,y),angle,-1.8), (x,y), polar((x,y),angle,1.8)],
                     [.05,.62,.05], WATER.shine,.82*a)
        for k in range(3):
            age=(2*p+k/3+jet.phase+.11)%1.
            # Droplets leave the arc near its crown and follow a separate
            # parabola with the same downhill direction as their parent.
            x,y=jet_point(origin,jet,.46,p)
            dx=jet.reach*(.14+.22*(k+1)/3)
            dy=jet.height*.63
            pos=(x+dx*age,y-8*age+dy*age*age)
            r=(.74+.28*k)*_envelope(age,.12,.30)
            drops.drop(pos,r*1.45,r,math.atan2(-8+2*dy*age,dx),taper=.24)
        # Secondary ballistic splashes from the landing contact.
        landing=jet_point(origin,jet,1.,p)
        for k in range(3):
            age=(3*p+k/3+jet.phase)%1.
            dx=(2.7+1.9*k)*(1 if jet.reach>0 else -1)*age
            dy=-(5+2*k)*4*age*(1-age)
            r=.78*_envelope(age,.10,.30)
            drops.drop((landing[0]+dx,landing[1]+dy),r,r*1.4,.1)
    drops.finish(WATER,.83)
    c.ellipse((origin[0],origin[1]-.6),4.7,1.85,WATER.middle,.75)
    c.arc(origin,5.4,3.2,2.7,.9,WATER.light,.65,aspect=.40)


@dataclass(frozen=True)
class Drifter:
    offset: float
    x: float
    sway: float
    drift: float
    size: float
    angle: float
    turns: int
    color: int
    kind: int


@lru_cache(maxsize=32)
def drifters(seed: int, count: int, *, snow: bool) -> tuple[Drifter, ...]:
    rng=random.Random(seed)
    # Stratified birth phases keep the patch populated even at a cycle seam.
    return tuple(Drifter((i+rng.uniform(.12,.88))/count,
                         rng.uniform(-32,32) if not snow else rng.uniform(-42,42),
                         rng.uniform(4,11) if not snow else rng.uniform(1.5,6.5),
                         rng.uniform(-7,10) if not snow else rng.uniform(5,16),
                         rng.uniform(.65,1.32),rng.uniform(0,TAU),
                         rng.choice((-2,-1,1,2)),rng.randrange(5),rng.randrange(3))
                 for i in range(count))


def drift_state(origin: Point, part: Drifter, p: float, *, snow: bool):
    """Downward path with a smooth invisible recycling window."""
    # The nearer, larger flakes and heavier leaves cross the patch faster.
    passes=2 if part.size>1.13 else 1
    u=(p*passes+part.offset)%1.
    sway=part.sway*math.sin(TAU*(2*u)+part.angle)
    x=origin[0]+part.x+part.drift*(u-.5)+sway
    y=origin[1]-45+90*u
    if not snow:
        y+=2.6*math.sin(TAU*2*u+part.angle)
    opacity=_envelope(u,.14,.18)
    return (x,y),u,opacity


LEAF_COLORS=((218,66,34),(242,131,41),(246,190,59),(191,96,42),(220,162,73))


def _leaf(c: Effect, center: Point, length: float, turn: float, tilt: float,
          kind: int, color: RGB, opacity: float) -> None:
    """A leaf's projected blade, central midrib, stem and branching veins."""
    if opacity<=.003:
        return
    # Local coordinates are in fractions of blade length. Maple and oak
    # share the same projection and venation but not their outline.
    if kind==0:  # maple: serrated lobes, narrow base
        side=[(-.34,.08),(-.28,.24),(-.04,.48),(-.09,.30),(.12,.39),(.07,.19),
              (.24,.25),(.18,.10),(.47,0.)]
    elif kind==1:  # oak: rounded alternating lobes
        side=[(-.39,.0),(-.32,.16),(-.23,.22),(-.15,.14),(-.04,.29),(.05,.26),
              (.12,.14),(.23,.22),(.32,.17),(.44,0.)]
    else:  # elliptical leaf, finely scalloped margin
        side=[(-.40+.88*i/20,.27*math.sin(math.pi*i/20)**.72*(1-.08*(i%2)))
              for i in range(21)]
    face=math.copysign(max(.10,abs(math.cos(tilt))),math.cos(tilt))
    co,si=math.cos(turn),math.sin(turn)
    def at(u,v):
        # Slight arch in the midrib and signed foreshortening of the vane.
        x=length*u
        y=length*(v*face+.035*math.sin(math.pi*(u+.45))*math.sin(tilt))
        return center[0]+co*x-si*y,center[1]+si*x+co*y
    top=[at(u,v) for u,v in side]
    bottom=[at(u,-v*.88) for u,v in side]
    spine=[at(u,0.) for u,_ in side]
    edge=mix(color,(65,34,27),.65)
    sun=mix(color,(255,219,119),.30 if face>0 else .12)
    shade=mix(color,(94,53,34),.25 if face>0 else .44)
    outline=top+bottom[::-1]
    c.poly(top+spine[::-1],sun,opacity)
    c.poly(bottom+spine[::-1],shade,opacity)
    c.line(outline+[outline[0]],edge,.50,opacity*.84)
    c.line([at(-.59,0),at(-.34,0),at(.43,0)],mix(edge,(255,212,126),.34),.64,opacity)
    if abs(face)>.24:
        for u in (-.26,-.07,.12,.27):
            for sign in (-1,1):
                v=sign*.23*math.sin(math.pi*(u+.44)/.88)**.5
                c.line([at(u-.07,0),at(u+.09,v*.67),at(u+.12,v)],edge,.36,opacity*.56)


def paint_falling_leaves(c: Effect, p: float, origin: Point, *, seed: int=720,
                         palette: tuple[RGB,...]=LEAF_COLORS) -> None:
    p%=1.
    for part in sorted(drifters(seed,18,snow=False),key=lambda part:part.size):
        pt,u,a=drift_state(origin,part,p,snow=False)
        turn=part.angle+TAU*part.turns*u+.54*math.sin(TAU*2*u+part.angle)
        tilt=TAU*2*u+part.angle*.72
        _leaf(c,pt,13.3*part.size,turn,tilt,part.kind,palette[part.color%len(palette)],a)


def _snowflake(c: Effect, pos: Point, radius: float, phase: float, opacity: float) -> None:
    """Hexagonal ice crystal: six equal arms with paired branchlets."""
    for i in range(6):
        ang=phase+i*TAU/6
        tip=polar(pos,ang,radius)
        c.line([pos,tip],(100,168,204),.95,opacity*.75)
        c.line([pos,tip],(235,251,255),.46,opacity)
        for u in (.47,.72):
            node=polar(pos,ang,radius*u)
            for side in (-1,1):
                end=polar(node,ang+side*math.pi/3,radius*(.26 if u<.5 else .19))
                c.line([node,end],(208,240,255),.54,opacity)
    c.ellipse(pos,.66,.66,(245,255,255),opacity)


def paint_snow_flurries(c: Effect, p: float, origin: Point, *, seed: int=721) -> None:
    p%=1.
    for i,part in enumerate(sorted(drifters(seed,46,snow=True),key=lambda part:part.size)):
        pt,u,a=drift_state(origin,part,p,snow=True)
        if i>=35:
            _snowflake(c,pt,3.0*part.size,part.angle+TAU*part.turns*u*.5,a*.92)
        else:
            # Smaller distant flakes are flecks of ice, not glowing stars.
            r=.64+part.size*.80
            c.ellipse(pt,r,r*.84,(155,205,231),a*.65)
            c.ellipse((pt[0]-.22,pt[1]-.22),r*.61,r*.58,(250,255,255),a*.90)


@dataclass(frozen=True)
class Firefly:
    x: float
    y: float
    rx: float
    ry: float
    phase: float
    cycles: int
    size: float
    blink_phase: float


@lru_cache(maxsize=16)
def fireflies(seed: int=722) -> tuple[Firefly,...]:
    rng=random.Random(seed)
    return tuple(Firefly(rng.uniform(-39,39),rng.uniform(-39,39),
                         rng.uniform(4,11),rng.uniform(3,10),rng.random(),
                         rng.choice((1,2)),rng.uniform(.72,1.26),rng.random())
                 for _ in range(16))


def firefly_state(origin: Point, fly: Firefly, p: float):
    a=TAU*(p*fly.cycles+fly.phase)
    x=origin[0]+fly.x+fly.rx*math.cos(a)+2.5*math.sin(2*a+.6)
    y=origin[1]+fly.y+fly.ry*math.sin(a)+1.8*math.cos(2*a-.4)
    dx=-fly.rx*math.sin(a)+5*math.cos(2*a+.6)
    dy=fly.ry*math.cos(a)-3.6*math.sin(2*a-.4)
    # Broad flash with a soft onset and a slower dim tail. Different insects
    # have different phases and integer rates so the whole scene loops.
    blink=(p*(1+fly.cycles)+fly.blink_phase)%1.
    light=smoothstep(blink/.17)*smoothstep((1-blink)/.52)
    return (x,y),math.atan2(dy,dx),light


def paint_firefly_swarm(c: Effect, p: float, origin: Point, *, seed: int=722) -> None:
    p%=1.
    poses=[(fly,*firefly_state(origin,fly,p)) for fly in fireflies(seed)]
    # Emission is a local glow centred on the abdomen, not a star trail or a
    # background wash. Smaller insects are intentionally less bright.
    for fly,pt,turn,light in poses:
        tail=polar(pt,turn+math.pi,1.1*fly.size)
        c.glow(tail,8.1*fly.size,(168,235,77),.50*light)
        c.glow(tail,3.9*fly.size,(229,255,141),.53*light)
    for fly,pt,turn,light in poses:
        s=fly.size
        head=polar(pt,turn,1.28*s)
        tail=polar(pt,turn+math.pi,1.05*s)
        # Two narrow wings beat in antiphase, visible as moving pale ellipses
        # and a dark elongated body with a luminous rear segment.
        wing_open=.48+.52*abs(math.sin(TAU*(9*p+fly.phase)))
        for side in (-1,1):
            wing=polar(pt,turn+side*math.pi/2,1.2*s*wing_open)
            wing_angle=turn+side*(.60+.49*wing_open)
            # The wing rotates about the thorax, with its long dimension
            # oblique to the body's travel direction.
            outline=[]
            for j in range(20):
                a=TAU*j/20
                dx,dy=1.52*s*math.cos(a),.64*s*math.sin(a)
                outline.append((wing[0]+dx*math.cos(wing_angle)-dy*math.sin(wing_angle),
                                wing[1]+dx*math.sin(wing_angle)+dy*math.cos(wing_angle)))
            c.poly(outline,(180,213,156),.32+.26*light)
        c.line([tail,head],(62,78,37),1.9*s,.94)
        c.ellipse(head,.82*s,.82*s,(82,96,42),.94)
        c.ellipse(tail,1.31*s,1.17*s,mix((86,104,44),(223,255,110),light),.97)
        c.ellipse(tail,.71*s,.64*s,(255,255,208),.86*light)
