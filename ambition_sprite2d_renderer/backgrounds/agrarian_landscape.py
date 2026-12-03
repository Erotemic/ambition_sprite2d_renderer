"""Reusable, panel-relative agricultural landscape geometry.

A palette describes materials, not a particular historical location. Terrain,
water and its banks, crops and their rooted ground, and roof/wall assemblies
are each painted on a common depth plane. All placements and scale choices
remain deterministic and within the repeating panel's horizontal shoulders.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Callable, Literal

import numpy as np

from .artkit import Art, RGB, mix, scale, smoothstep
from .fantasy_landscape import LandscapeBrush, oak
from .forest_grove import _leaf, _profile
from .parts import cumulus


@dataclass(frozen=True)
class LandPalette:
    earth: RGB
    green: RGB
    rock: RGB
    water: RGB
    air: RGB


@dataclass(frozen=True)
class BuildingPalette:
    wall: RGB
    roof: RGB
    timber: RGB
    aperture: RGB


def finish(art: Art, b: LandscapeBrush, tag: str) -> np.ndarray:
    layer = art.blank()
    b.composite(layer)
    art.grain(layer, tag, .8)
    return layer


def sky(art: Art, top: RGB, mid: RGB, low: RGB, ground: RGB,
        cloud: RGB, shadow: RGB, *, coverage: float = .45) -> np.ndarray:
    """A landmark-free sky with a neutral low horizon and bounded cloud banks."""
    layer = art.opaque(art.ramp([(0., scale(top, .86)), (.28, top), (.47, mid),
                                (.60, low), (.77, mix(low, ground, .66)), (1., ground)]))
    edge = smoothstep(.035, .16, art.u) * smoothstep(.965, .84, art.u)
    # Disjoint elevations and different spatial frequencies make the cloud
    # silhouette less like a single horizontal curtain.
    for j, (center, half, cells, strength) in enumerate(((.34, .095, 8., .68),
                                                         (.46, .067, 6., .35))):
        clouds = cumulus(art, ('agrarian cloud banks', j), center, half, cells,
                         coverage if j == 0 else min(.59, coverage+.08), cloud, shadow)
        clouds[:, :, 3] *= edge * strength
        layer = art.over(layer, clouds)
    art.grain(layer, 'agrarian sky', .7)
    return layer


def ground(b: LandscapeBrush, base: float, amplitude: float, phase: float,
           colors: tuple[RGB, ...]) -> Callable[[float], float]:
    """Layered continuous ground with flat, identical tile shoulders."""
    def surface(x):
        return _profile(np.clip((x-.045)/.91, 0., 1.), base, amplitude, phase)
    xs = np.linspace(0., 1., 321)
    for depth, col in zip((0., .014, .043, .095), colors):
        b.polygon(list(zip(xs, surface(xs)+depth)) + [(1., 1.), (0., 1.)], col)
    return surface


def cultivated_terrain(art: Art, p: LandPalette, *, relief: float,
                       terraces: bool = False, chalk: bool = False) -> np.ndarray:
    """Wide rolling fields or terraced slopes. Field strips follow the land."""
    b = LandscapeBrush(art)
    rng = art.rand('cultivated ground')
    # Broad, softly contoured distant slopes, distinct from the agricultural
    # strips. Chalk appears as exposures, not white mountain silhouettes.
    distant = mix(p.green, p.air, .46) if chalk else mix(p.rock, p.air, .32)
    ground(b, .535, relief*.68, 1.4, (distant,scale(distant,.96),scale(distant,.91),distant))
    middle = mix(p.green,p.air,.23)
    ground(b, .581, relief*.55, 3.8, (middle,scale(middle,.96),scale(middle,.91),middle))
    g = ground(b, .614, relief*.29, .8,
               (p.green, mix(p.green,p.earth,.14), mix(p.green,p.earth,.37), p.earth))
    # Distinctly bounded agricultural plots. Low-relief country uses more
    # rectilinear hedged strips, whereas upland terraces use actual risers.
    groups = ((.045,.29),(.34,.58),(.64,.95))
    for i,(lo,hi) in enumerate(groups):
        for j in range(4 if terraces else 3):
            x0=lo+.006*j; x1=hi-.009*j
            xs=np.linspace(x0,x1,45)
            ys=g(xs)+.009+.017*j+(.006 if i%2 else 0.)
            if terraces:
                riser= .009 + .002*(j%2)
                c=mix(p.rock,p.earth,.23+j*.11)
                b.polygon(list(zip(xs,ys))+list(zip(xs,ys+riser))[::-1],c)
                b.line(list(zip(xs,ys)),.002,scale(c,1.18))
                b.line(list(zip(xs,ys+riser)),.0016,scale(c,.74))
                for k in range(3,len(xs)-2,4):
                    b.line([(xs[k],ys[k]+.002),(xs[k]+.002,ys[k]+riser-.001)],.001,scale(c,.78))
            else:
                c=mix(p.green,p.earth,.20+.14*j+.08*(i%2))
                b.polygon(list(zip(xs,ys))+list(zip(xs,ys+.011))[::-1],c)
                b.line(list(zip(xs,ys+.010)),.002,scale(p.green,.84))
            # Short marks depict crop rows and drainage furrows, staying
            # within each field rather than cutting across its boundary.
            for k in range(2,len(xs)-2,2):
                xx=xs[k];yy=ys[k]-.004
                b.line([(xx,yy),(xx+.003,yy-.004)],.001,scale(p.green,rng.uniform(.88,1.16)))
        if chalk:
            for x in (lo+.025, hi-.030):
                y=float(g(x))+.022
                b.line([(x-.009,y+.022),(x+.002,y+.005),(x+.014,y-.007)],.004,mix(p.rock,p.earth,.18))
    # Sparse distant hedgerow crowns ground the scene without a named site.
    if chalk:
        for x,h in ((.13,.045),(.25,.037),(.48,.051),(.55,.035),(.79,.048),(.86,.041)):
            yy=.579+float(g(x)-.614)*.6
            oak(b,rng,x,yy,h,h*.085,(125,114,83),scale(p.green,.79),detail=0)
    return finish(art,b,'field grain')


def river_plain(art: Art, p: LandPalette, *, narrow: bool = False) -> np.ndarray:
    """Connected floodplain, water and bank on one card. No baked settlement."""
    b=LandscapeBrush(art); rng=art.rand('river bank')
    ground(b,.55,.04,1.3,(mix(p.rock,p.air,.38),mix(p.earth,p.air,.32),
                           mix(p.earth,p.air,.22),p.earth))
    # Low levees on the far bank, with fields interleaved behind the water.
    for lo,hi,dy in ((.06,.27,.003),(.32,.53,-.006),(.62,.89,.005)):
        xs=np.linspace(lo,hi,60)
        ys=.577+dy+.003*np.sin(math.tau*xs)
        b.polygon(list(zip(xs,ys))+list(zip(xs,ys+.014))[::-1],mix(p.green,p.earth,.40))
        for x in np.linspace(lo+.008,hi-.008,20):
            yy=.577+dy+.003*math.sin(math.tau*x)
            b.line([(x,yy+.002),(x+.004,yy+.011)],.0012,scale(p.green,.83))
    xs=np.linspace(0.,1.,321)
    top=.598+.008*np.sin(math.tau*xs)*np.sin(math.pi*xs)**2
    bottom=top+(.030 if narrow else .062)+.007*np.sin(math.tau*2*xs)*np.sin(math.pi*xs)**2
    b.polygon(list(zip(xs,top-.005))+list(zip(xs,bottom+.010))[::-1],scale(p.earth,.89))
    b.polygon(list(zip(xs,top))+list(zip(xs,bottom))[::-1],p.water)
    center=top+(bottom-top)*.42
    b.polygon(list(zip(xs,center))+list(zip(xs,bottom))[::-1],mix(p.water,p.air,.10))
    b.line(list(zip(xs,top+.002)),.002,mix(p.water,p.air,.33))
    for _ in range(95):
        x=rng.uniform(.035,.93); w=rng.uniform(.008,.033)
        y=float(np.interp(x,xs,top))+rng.uniform(.007,.023 if narrow else .052)
        b.line([(x,y),(x+w,y)],rng.uniform(.0008,.0018),mix(p.water,p.air,rng.uniform(.08,.37)))
    b.polygon(list(zip(xs,bottom))+[(1.,1.),(0.,1.)],p.green)
    b.line(list(zip(xs,bottom+.002)),.005,mix(p.green,p.earth,.24))
    for lo,hi in ((.06,.28),(.34,.59),(.68,.94)):
        xplot=np.linspace(lo,hi,65); bank=np.interp(xplot,xs,bottom)
        for d in (.012,.027,.047,.075):
            b.line(list(zip(xplot,bank+d)),.003,mix(p.green,p.earth,.35+d*3))
    # Seedbed markings stay on the bank, never across the water.
    for _ in range(110):
        x=rng.uniform(.035,.955); y=float(np.interp(x,xs,bottom))+rng.uniform(.008,.065)
        b.line([(x,y),(x+.004,y-.003)],.001,scale(p.green,rng.uniform(.78,1.18)))
    return finish(art,b,'river grain')


def cut_bank(art: Art, p: LandPalette) -> np.ndarray:
    """Loess-like incised escarpments with distinct erosion gullies."""
    b=LandscapeBrush(art);rng=art.rand('cut bank')
    ground(b,.584,.054,1.4,(mix(p.rock,p.air,.27),p.rock,p.earth,scale(p.earth,.89)))
    ground(b,.64,.028,3.3,(p.green,scale(p.green,.92),p.earth,scale(p.earth,.9)))
    for x,w,h in ((.17,.21,.115),(.43,.14,.088),(.70,.27,.137),(.88,.10,.075)):
        y=.61; top=y-h
        pts=[(x-w/2,y),(x-w*.42,top+.020),(x-w*.27,top),
             (x+w*.10,top+.006),(x+w*.40,top+.025),(x+w/2,y)]
        b.polygon(pts,p.rock)
        # Varied taper, angle and erosion depth; keep facets inside the rock.
        for k in range(5):
            t=(k+.5)/5; xx=x-w*.30+t*w*.60
            ridge=top+.023+rng.uniform(.002,.035)
            end=y-rng.uniform(.001,.020); drift=rng.uniform(-.012,.013)
            b.polygon([(xx-.008,ridge+.013),(xx,ridge),(xx+drift+.009,end),
                       (xx+drift-.005,end)],scale(p.rock,rng.uniform(.73,.87)))
            b.line([(xx-.009,ridge+.015),(xx+drift-.006,end-.003)],.002,scale(p.rock,1.12))
        for d in (.035,.055,.081):
            if top+d<y-.007:
                for lo,hi in ((-.30,-.08),(.04,.30)):
                    b.line([(x+w*lo,top+d),(x+w*(lo+hi)/2,top+d+.003),(x+w*hi,top+d+.007)],.0015,scale(p.rock,.91))
        b.line([(x-w*.38,top+.021),(x-w*.27,top+.001),(x+w*.10,top+.007)],.002,scale(p.rock,1.13))
    return finish(art,b,'loess grain')


def house(b: LandscapeBrush, rng, x: float, y: float, w: float, h: float,
          p: BuildingPalette, *, form: Literal['longhouse', 'adobe', 'brick', 'rammed_earth']) -> None:
    """Parameterized elevation: longhouse, adobe, fired brick or rammed earth."""
    l,r=x-w/2,x+w/2; top=y-h
    wall=scale(p.wall,rng.uniform(.91,1.08));roof=scale(p.roof,rng.uniform(.90,1.08))
    pitched=form in ('longhouse','rammed_earth')
    roof_y=top+h*.42 if pitched else top+.006
    b.polygon([(l,roof_y),(r,roof_y),(r,y),(l,y)],wall)
    b.polygon([(r-w*.07,roof_y),(r,roof_y),(r,y),(r-w*.07,y)],scale(wall,.83))
    if form=='brick':
        for j in range(1,max(2,int(h/.010))):
            yy=top+j*.010
            if yy>=y:break
            b.line([(l+.002,yy),(r-.002,yy)],.001,scale(wall,.78))
            for k in range(1,max(2,int(w/.021))):
                xx=l+k*.021+(.010 if j%2 else 0.)
                if xx<r-.002:b.line([(xx,yy),(xx,min(yy+.010,y))],.0009,scale(wall,.82))
    elif form=='rammed_earth':
        for yy in np.arange(roof_y+.015,y-.002,.014):
            b.line([(l+.002,yy),(r-.002,yy)],.001,scale(wall,.88))
    elif form=='longhouse':
        for xx in np.linspace(l+.009,r-.009,5):
            b.line([(xx,roof_y),(xx,y)],.003,p.timber)
        for yy in np.arange(roof_y+.01,y-.01,.007):
            b.line([(l+.004,yy),(r-.004,yy)],.001,scale(wall,.87))
    else:
        for _ in range(10):
            xx=rng.uniform(l+.003,r-.008); yy=rng.uniform(top+.014,y-.007)
            b.line([(xx,yy),(xx+.005,yy+.001)],.0009,scale(wall,.88))
    if pitched:
        # Long side elevation: an extended ridge, not a row of identical
        # front-gable houses. For courtyard buildings use a lower hipped roof.
        ridge=w*(.29 if form=='longhouse' else .23)
        eave=.008 if form=='longhouse' else .012
        roof_bottom=roof_y+.004
        b.polygon([(l-eave,roof_bottom),(x-ridge,top),(x+ridge,top),(r+eave,roof_bottom)],roof)
        b.polygon([(x+ridge,top),(r+eave,roof_bottom),(x+ridge*.60,roof_bottom)],scale(roof,.85))
        for t in np.linspace(.16,.90,7):
            yy=top+(roof_bottom-top)*t; half=ridge+(w/2+eave-ridge)*t
            b.line([(x-half,yy),(x+half,yy)],.0014,scale(roof,1.08))
        b.line([(x-ridge,top),(x+ridge,top)],.003,scale(roof,.85))
        b.line([(l-eave,roof_bottom),(r+eave,roof_bottom)],.003,scale(roof,.72))
        if form=='longhouse':
            for xx in np.linspace(l,r,28):
                start=x+(xx-x)*ridge/(w/2)
                b.line([(start,top+.004),(xx,roof_bottom-.002)],.0009,scale(roof,.86))
            b.line([(l+.008,roof_bottom+.002),(r-.008,roof_bottom+.002)],.004,p.timber)
        else:
            # Painted wood eaves and short roof tile courses, without an
            # invented monumental or ceremonial structure.
            b.line([(l-eave,roof_bottom+.001),(r+eave,roof_bottom+.001)],.003,p.timber)
    else:
        b.line([(l-.002,top),(r+.002,top)],.005,scale(wall,1.10))
        for xx in np.linspace(l+.012,r-.012,5):
            b.line([(xx,top+.006),(xx,top+.011)],.003,scale(p.timber,.9))
        if form=='brick':
            b.line([(l+.003,top+.013),(r-.003,top+.013)],.003,scale(wall,.85))
    doorw=w*.18; doorh=(y-roof_y)*.70
    b.polygon([(x-doorw/2,y),(x-doorw/2,y-doorh),(x+doorw/2,y-doorh),(x+doorw/2,y)],p.aperture)
    b.line([(x-doorw/2,y),(x-doorw/2,y-doorh),(x+doorw/2,y-doorh)],.003,p.timber)
    b.line([(x+doorw/2,y-doorh),(x+doorw/2,y)],.002,scale(wall,1.1))
    b.line([(x-doorw*.68,y-.002),(x+doorw*.68,y-.002)],.003,scale(wall,.78))
    for xx in (x-w*.27,x+w*.27):
        wy=roof_y+(y-roof_y)*.30
        b.polygon([(xx-.006,wy),(xx+.006,wy),(xx+.006,wy+.011),(xx-.006,wy+.011)],p.aperture)
        b.line([(xx-.008,wy+.012),(xx+.008,wy+.012)],.002,scale(wall,1.12))


def settlement(art: Art, land: LandPalette, materials: BuildingPalette, *, form: Literal['longhouse', 'adobe', 'brick', 'rammed_earth']) -> np.ndarray:
    b=LandscapeBrush(art);rng=art.rand(('village',form))
    g=ground(b,.643,.014,2.,(land.earth,mix(land.earth,land.green,.45),land.green,scale(land.earth,.91)))
    # Differentiated clusters with open gaps. All silhouettes remain inside
    # the repeat shoulders. Buildings can be combined with other terrain.
    if form=='longhouse':
        placements=((.18,.22,.115),(.44,.16,.10),(.77,.26,.137))
    elif form=='brick':
        placements=((.14,.14,.14),(.26,.12,.108),(.48,.16,.16),(.73,.18,.135),(.86,.11,.10))
    elif form=='adobe':
        placements=((.14,.14,.10),(.25,.10,.077),(.51,.20,.133),(.76,.12,.106),(.85,.10,.085))
    else:
        placements=((.16,.16,.12),(.29,.11,.087),(.54,.20,.133),(.82,.18,.104))
    for x,w,h in placements:
        foot=float(g(x))+.009
        house(b,rng,x,foot,w,h,materials,form=form)
    # Low yard edges are not walkable geometry; intentional gaps make clusters.
    for x0,x1 in ((.065,.20),(.41,.52),(.68,.91)):
        yy=float(g((x0+x1)/2))+.016
        b.line([(x0,yy),(x1,yy)],.006,scale(materials.wall,.86))
        b.line([(x0,yy-.002),(x1,yy-.002)],.0017,scale(materials.wall,1.12))
    # Inset storage jars, grouped by courtyard. Not unique landmarks.
    for x in (.32,.37,.64,.93):
        y=float(g(x))+.008;w=rng.uniform(.005,.009);h=rng.uniform(.015,.023)
        c=mix(materials.wall,materials.roof,.5)
        b.ellipse(x,y-h*.38,w,h*.52,scale(c,.90))
        b.ellipse(x-w*.17,y-h*.43,w*.55,h*.35,scale(c,1.15))
        b.ellipse(x,y-h*.86,w*.52,h*.12,materials.aperture)
        b.line([(x-w*.40,y-h*.77),(x+w*.40,y-h*.77)],.0017,scale(c,1.12))
    return finish(art,b,'settlement grain')


@dataclass(frozen=True)
class Crop:
    leaf: RGB
    seed: RGB
    height: float
    form: Literal['wheat', 'millet', 'maize']


def stalk(b: LandscapeBrush, rng, x: float, y: float, h: float, crop: Crop) -> None:
    lean=rng.uniform(-.016,.016); head=(x+lean,y-h)
    b.line([(x,y),(x+lean*.3,y-h*.48),head],.0016 if crop.form!='maize' else .0027,scale(crop.leaf,.82))
    for j,side in ((1,-1),(2,1),(3,-1),(4,1)):
        t=.19+j*.12; px=x+lean*t*t;py=y-h*t
        length=h*(.34 if crop.form=='maize' else .23)*rng.uniform(.8,1.2)
        _leaf(b,px,py,-math.pi*.5+side*.98,length,length*(.115 if crop.form=='maize' else .055),crop.leaf,scale(crop.leaf,1.15))
    if crop.form=='maize':
        # Husk and silk originate at an upper node; tassels are at the tip.
        ex=x+lean*.65;ey=y-h*.59
        _leaf(b,ex,ey,-.65,h*.23,h*.034,crop.leaf,scale(crop.leaf,1.16))
        b.ellipse(ex+h*.10,ey-h*.075,h*.023,h*.057,scale(crop.seed,.91))
        for dx in (-.018,-.009,0.,.009,.018):b.line([head,(head[0]+dx,head[1]-.012)],.0012,crop.seed)
    elif crop.form=='millet':
        for i in range(6):
            b.ellipse(head[0]+rng.uniform(-.003,.003),head[1]+i*.003,.0038,.0045,scale(crop.seed,rng.uniform(.88,1.12)))
    else:
        for i in range(5):
            for side in (-1,1):
                b.ellipse(head[0]+side*.0024,head[1]+i*.004,.0022,.0038,crop.seed)
                b.line([(head[0]+side*.002,head[1]+i*.004),(head[0]+side*.005,head[1]+i*.004-.007)],.0008,scale(crop.seed,1.1))


def crop_field(art: Art, p: LandPalette, crop: Crop) -> np.ndarray:
    b=LandscapeBrush(art);rng=art.rand(('crop rows',crop.form))
    g=ground(b,.649,.012,1.9,(p.earth,scale(p.earth,.95),p.green,scale(p.earth,.90)))
    for x0,x1 in ((.06,.26),(.31,.57),(.63,.94)):
        for row in range(2):
            for x in np.linspace(x0,x1,15 if crop.form=='maize' else 24):
                x+=rng.uniform(-.002,.002);h=crop.height*rng.uniform(.77,1.13)*(1. if row else .77)
                stalk(b,rng,x,float(g(x))+.003+row*.020,h,crop)
        b.line([(x0,float(g(x0))+.031),(x1,float(g(x1))+.031)],.0028,scale(p.earth,.80))
    return finish(art,b,'crop grain')


def palm_grove(art: Art, p: LandPalette, trunk: RGB, frond: RGB) -> np.ndarray:
    b=LandscapeBrush(art);rng=art.rand('date palm grove')
    g=ground(b,.652,.016,.7,(p.earth,p.green,scale(p.green,.9),p.earth))
    for x,h in ((.13,.21),(.29,.17),(.53,.25),(.75,.21),(.87,.15)):
        y=float(g(x))+.008;lean=rng.uniform(-.027,.027);top=(x+lean,y-h*.8)
        b.line([(x,y),(x+lean*.27,y-h*.43),top],.010,trunk)
        for t in np.linspace(.06,.93,13):
            xx=x+lean*t*t; yy=y-h*.8*t
            b.line([(xx-.004,yy),(xx+.005,yy-.003)],.0016,scale(trunk,.75))
        for j in range(9):
            a=-math.pi+.25+j*(math.pi-.5)/8;dx,dy=math.cos(a),math.sin(a);L=h*rng.uniform(.27,.43)
            def pt(t):return (top[0]+dx*L*t,top[1]+L*(dy*t+.48*t*t))
            b.line([pt(t) for t in np.linspace(0,1,10)],.0018,scale(frond,1.13))
            for t in np.linspace(.14,.94,8):
                px,py=pt(t)
                for side in (-1,1):
                    _leaf(b,px,py,a+side*.65,L*.25*(1-t*.6),L*.035,scale(frond,rng.uniform(.8,1.15)))
        for j in range(4):b.ellipse(top[0]+rng.uniform(-.010,.010),top[1]+.009,.0035,.005,(143,96,50))
    return finish(art,b,'palm grain')
